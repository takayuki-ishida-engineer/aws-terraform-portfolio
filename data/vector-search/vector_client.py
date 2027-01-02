"""Client between an application and the vector index: split text, store vectors, find passages. (Design node "Embedding / RAG client".)

It works with the two selectable stores, an OpenSearch Serverless vector collection and Elasticsearch, and brings no model of
its own: `embed` is a function of the caller, because no model provider is chosen. `send(method, path, body)` signs and sends
the request to the one approved endpoint. Neither function nor endpoint can be changed by a document or a question.

Rules
  - The index belongs to one model and one vector length. Another model means a new index, never a silent change.
  - A document carries the audience that may read it. A question without an audience is refused, and the store filters by it
    before it ranks. The caller takes the audience from the verified token, never from the question.
  - Passages are text of others. They are returned as data with their source. An application that hands them to a model puts
    them into the data part of its request and gives that request no rights (docs/data-services.md).
"""
import hashlib
import json
import math

DIALECTS = ("opensearch", "elasticsearch")
PAGE = 1000


class VectorError(Exception):
    pass


def need(condition, reason):
    if not condition:
        raise VectorError(reason)


def split(text, size=1200, overlap=150):
    """Pieces of at most `size` characters that end at a paragraph or sentence where possible."""
    need(0 <= overlap < size // 2, "split:SIZE")
    pieces, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            window = text[start:end]
            cut = max(window.rfind("\n\n"), window.rfind(". ") + 1, window.rfind("\n"))
            end = start + cut if cut > size // 2 else end
        if piece := text[start:end].strip():
            pieces.append(piece)
        start = end if end == len(text) else max(end - overlap, start + 1)
    return pieces


def written(answer, count):
    """A bulk answer counts only if it says that nothing failed and names every line."""
    return isinstance(answer, dict) and answer.get("errors") is False and isinstance(answer.get("items"), list) and len(answer["items"]) == count


class VectorIndex:
    def __init__(self, send, embed, *, dialect, index, model, dimension):
        need(dialect in DIALECTS and isinstance(dimension, int) and 1 <= dimension <= 4096, "index:CONTRACT")
        self.send, self.embed, self.dialect, self.index, self.model, self.dimension = send, embed, dialect, index, model, dimension

    # --- Index ---
    def mapping(self):
        """Fields of the index. Terraform creates it in Elasticsearch (elastic_stack_config); in a collection the client does."""
        vector = ({"type": "knn_vector", "dimension": self.dimension, "method": {"engine": "faiss", "name": "hnsw", "space_type": "l2"}} if self.dialect == "opensearch"
                  else {"type": "dense_vector", "dims": self.dimension, "index": True, "similarity": "cosine"})
        return {"_meta": {"embedding_model": self.model}, "properties": {
            "embedding": vector, "text": {"type": "text"}, "source": {"type": "keyword"}, "source_sha256": {"type": "keyword"}, "part": {"type": "integer"}, "audience": {"type": "keyword"}}}

    def prepare(self):
        """Create the index or prove that the existing one fits this model. A difference stops the client."""
        found = self.send("GET", f"/{self.index}/_mapping", None)
        if found is None:
            need(self.dialect == "opensearch", "index:MISSING")
            self.send("PUT", f"/{self.index}", {"settings": {"index.knn": True}, "mappings": self.mapping()})
            found = self.send("GET", f"/{self.index}/_mapping", None)
        have = found[self.index]["mappings"]
        fields = have.get("properties", {})
        vector = fields.get("embedding", {})
        need(have.get("_meta", {}).get("embedding_model") == self.model, "index:OTHER_MODEL")
        need(vector.get("dimension", vector.get("dims")) == self.dimension, "index:OTHER_DIMENSION")
        need(all(fields.get(name, {}).get("type") == field["type"] for name, field in self.mapping()["properties"].items()), "index:OTHER_FIELDS")

    def vectors(self, texts):
        rows = self.embed(texts)
        need(len(rows) == len(texts) and all(len(row) == self.dimension and all(math.isfinite(value) for value in row) for row in rows), "embed:SHAPE")
        lengths = [math.sqrt(sum(value * value for value in row)) for row in rows]
        need(all(length > 0 for length in lengths), "embed:EMPTY")
        return [[value / length for value in row] for row, length in zip(rows, lengths)]  # same order for l2 and cosine

    # --- Documents ---
    def store(self, source, text, audience):
        """Write one document. The same text is written once; a new text replaces the old one after it is complete."""
        need(isinstance(audience, (list, tuple)) and audience and all(isinstance(name, str) and name for name in audience), "store:AUDIENCE")
        digest = hashlib.sha256(json.dumps([self.model, sorted(audience), text]).encode()).hexdigest()
        old = self.parts(source)
        pieces = split(text)
        need(pieces, "store:EMPTY")
        if {row["_source"]["source_sha256"] for row in old} == {digest} and len(old) == len(pieces):
            return {"source": source, "written": 0, "removed": 0}
        lines = []
        for number, (piece, vector) in enumerate(zip(pieces, self.vectors(pieces))):
            lines += [{"index": {}}, {"embedding": vector, "text": piece, "source": source, "source_sha256": digest, "part": number, "audience": sorted(audience)}]
        answer = self.send("POST", f"/{self.index}/_bulk", lines)
        if not written(answer, len(pieces)):  # the old document stays
            rows = answer.get("items") if isinstance(answer, dict) else None
            need(isinstance(rows, list) and rows, "store:UNREADABLE_ANSWER")
            self.remove([row["index"]["_id"] for row in rows if row.get("index", {}).get("status") == 201])
            raise VectorError("store:PARTIAL_WRITE_REMOVED")
        self.remove([row["_id"] for row in old])
        return {"source": source, "written": len(pieces), "removed": len(old)}

    def parts(self, source):
        """Every stored part of the document, page by page. A part that the answer leaves out would stay readable, so the count must fit."""
        rows, after = [], {}
        while True:
            hits = self.send("POST", f"/{self.index}/_search", {
                "size": PAGE, "_source": ["source_sha256"], "query": {"term": {"source": source}}, "track_total_hits": True,
                "sort": [{"source_sha256": "asc"}, {"part": "asc"}], **after})["hits"]
            rows += hits["hits"]
            if len(hits["hits"]) < PAGE:
                break
            after = {"search_after": hits["hits"][-1]["sort"]}
        need(hits["total"] == {"value": len(rows), "relation": "eq"}, "parts:INCOMPLETE")
        return rows

    def remove(self, names):
        for start in range(0, len(names), PAGE):
            lines = [{"delete": {"_id": name}} for name in names[start:start + PAGE]]
            need(written(self.send("POST", f"/{self.index}/_bulk", lines), len(lines)), "remove:INCOMPLETE")

    # --- Questions ---
    def find(self, question, audience, count=5):
        """The best passages that this audience may read."""
        need(isinstance(audience, (list, tuple)) and audience, "find:AUDIENCE")
        need(isinstance(question, str) and 0 < len(question) <= 2000 and 1 <= count <= 20, "find:QUESTION")
        allowed, vector = {"terms": {"audience": sorted(audience)}}, self.vectors([question])[0]
        body = {"size": count, "_source": ["text", "source", "part", "audience"]}
        if self.dialect == "opensearch":
            body["query"] = {"knn": {"embedding": {"vector": vector, "k": count, "filter": allowed}}}
        else:
            body["knn"] = {"field": "embedding", "query_vector": vector, "k": count, "num_candidates": count * 10, "filter": allowed}
        rows = self.send("POST", f"/{self.index}/_search", body)["hits"]["hits"]
        # The filter of the store is the rule. A row outside it means a wrong index or store: nothing is returned.
        need(all(set(row["_source"]["audience"]) & set(audience) for row in rows), "find:FILTER_BROKEN")
        return [{"text": row["_source"]["text"], "source": row["_source"]["source"], "part": row["_source"]["part"], "score": row["_score"], "trust": "untrusted text"} for row in rows]
