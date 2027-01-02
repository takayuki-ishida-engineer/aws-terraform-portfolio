"""The client against a small store in memory, once per dialect. No network, no model."""
import unittest

import vector_client as client

WORDS = ("red", "green", "blue")


def embed(texts):
    return [[1.0 + text.count(word) for word in WORDS] for text in texts]


class Store:
    """Keeps documents, honours the audience filter and ranks by the inner product. `broken` ignores the filter."""

    def __init__(self, mapping=None, broken=False, refuse=None):
        self.mapping, self.rows, self.broken, self.refuse, self.number = mapping, {}, broken, refuse, 0
        self.answers, self.hidden = {}, 0  # a fixed bulk answer per kind of line, and the parts that a search leaves out

    def __call__(self, method, path, body):
        name, _, action = path.strip("/").partition("/")
        if method == "GET":
            return None if self.mapping is None else {name: {"mappings": self.mapping}}
        if method == "PUT":
            self.mapping = body["mappings"]
            return {}
        if action == "_bulk":
            items, kind = [], "delete" if "delete" in body[0] else "index"
            if kind in self.answers:
                return self.answers[kind]
            for line in body:
                if "delete" in line:
                    self.rows.pop(line["delete"]["_id"])
                    items.append({"delete": {"_id": line["delete"]["_id"], "status": 200}})
                elif "embedding" in line:
                    self.number += 1
                    failed = self.refuse is not None and line["part"] == self.refuse
                    items.append({"index": {"_id": str(self.number), "status": 400 if failed else 201}})
                    if not failed:
                        self.rows[str(self.number)] = line
            return {"errors": any(row[kind]["status"] >= 300 for row in items), "items": items}
        knn = body.get("knn") or body.get("query", {}).get("knn", {}).get("embedding")
        if knn is None:
            found = [{"_id": key, "_source": row, "sort": [row["source_sha256"], row["part"]]} for key, row in self.rows.items() if row["source"] == body["query"]["term"]["source"]]
            page = sorted((row for row in found if row["sort"] > body.get("search_after", [])), key=lambda row: row["sort"])
            return {"hits": {"total": {"value": len(found), "relation": "eq"}, "hits": page[self.hidden:][:body["size"]]}}
        vector, allowed = knn.get("vector") or knn["query_vector"], knn["filter"]["terms"]["audience"]
        rows = [{"_id": key, "_score": sum(a * b for a, b in zip(vector, row["embedding"])), "_source": row} for key, row in self.rows.items() if self.broken or set(row["audience"]) & set(allowed)]
        return {"hits": {"hits": sorted(rows, key=lambda row: -row["_score"])[:body["size"]]}}


def index(store, dialect="opensearch", **changes):
    return client.VectorIndex(store, embed, **{"dialect": dialect, "index": "ai-docs-v1", "model": "model-1", "dimension": 3, **changes})


class VectorTests(unittest.TestCase):
    def test_passages_of_the_own_audience_only(self):
        for dialect in client.DIALECTS:
            with self.subTest(dialect=dialect):
                store = Store()
                store.mapping = index(store, dialect).mapping()
                library = index(store, dialect)
                library.prepare()
                library.store("a", "red red red", ["sales"])
                library.store("b", "red red red red", ["finance"])
                library.store("c", "blue", ["sales", "finance"])
                self.assertEqual([row["source"] for row in library.find("red", ["sales"])], ["a", "c"])
                self.assertEqual({row["trust"] for row in library.find("red", ["sales"])}, {"untrusted text"})
        with self.assertRaisesRegex(client.VectorError, "AUDIENCE"):
            library.find("red", [])

    def test_broken_filter_returns_nothing(self):
        store = Store(broken=True)
        library = index(store)
        library.prepare()
        library.store("b", "red", ["finance"])
        with self.assertRaisesRegex(client.VectorError, "FILTER_BROKEN"):
            library.find("red", ["sales"])

    def test_index_of_another_model_or_length_is_refused(self):
        store = Store()
        index(store).prepare()
        for changes, reason in (({"model": "model-2"}, "OTHER_MODEL"), ({"dimension": 4}, "OTHER_DIMENSION")):
            with self.subTest(reason=reason), self.assertRaisesRegex(client.VectorError, reason):
                index(store, **changes).prepare()
        for field, other in (("audience", {"type": "text"}), ("part", None)):
            store.mapping = index(store).mapping()
            store.mapping["properties"].pop(field)
            store.mapping["properties"].update({field: other} if other else {})
            with self.subTest(field=field), self.assertRaisesRegex(client.VectorError, "OTHER_FIELDS"):
                index(store).prepare()
        with self.assertRaisesRegex(client.VectorError, "MISSING"):
            index(Store(), "elasticsearch").prepare()

    def test_repeated_and_changed_documents(self):
        store = Store()
        library = index(store)
        library.prepare()
        self.assertEqual(library.store("a", "red", ["sales"])["written"], 1)
        self.assertEqual(library.store("a", "red", ["sales"]), {"source": "a", "written": 0, "removed": 0})
        self.assertEqual(library.store("a", "blue", ["sales"]), {"source": "a", "written": 1, "removed": 1})
        self.assertEqual([row["text"] for row in store.rows.values()], ["blue"])
        self.assertEqual(library.store("a", "blue", ["finance"])["removed"], 1)

    def test_partial_write_leaves_the_old_document(self):
        store = Store()
        library = index(store)
        library.prepare()
        library.store("a", "red", ["sales"])
        store.refuse = 1
        with self.assertRaisesRegex(client.VectorError, "PARTIAL_WRITE_REMOVED"):
            library.store("a", "red. " * 600, ["sales"])
        self.assertEqual([row["text"] for row in store.rows.values()], ["red"])

    def test_a_large_document_is_replaced_completely(self):
        store = Store()
        library = index(store)
        library.prepare()
        text = ("red " * 250 + ". ") * 2600
        count = library.store("a", text, ["sales", "finance"])["written"]
        self.assertGreater(count, 2 * client.PAGE)
        self.assertEqual(library.store("a", text, ["sales", "finance"])["written"], 0)
        self.assertEqual(library.store("a", "blue", ["finance"]), {"source": "a", "written": 1, "removed": count})
        self.assertEqual(library.find("red", ["sales"]), [])
        store.hidden = 1
        with self.assertRaisesRegex(client.VectorError, "parts:INCOMPLETE"):
            library.store("a", "green", ["finance"])
        self.assertEqual([row["text"] for row in store.rows.values()], ["blue"])

    def test_an_unclear_answer_keeps_the_old_document(self):
        store = Store()
        library = index(store)
        library.prepare()
        library.store("a", "red", ["sales"])
        for answer in (None, {}, {"error": {"type": "x"}, "status": 503}, {"errors": False, "items": []}, {"errors": None, "items": [{"index": {"_id": "9", "status": 201}}]}):
            store.answers = {"index": answer, "delete": {"errors": False, "items": [{}]}}
            with self.subTest(answer=str(answer)), self.assertRaisesRegex(client.VectorError, "store:"):
                library.store("a", "blue", ["sales"])
            self.assertEqual([row["text"] for row in store.rows.values()], ["red"])
        store.answers = {"delete": {"errors": False, "items": []}}
        with self.assertRaisesRegex(client.VectorError, "remove:INCOMPLETE"):
            library.store("a", "blue", ["sales"])

    def test_vectors_need_the_agreed_shape(self):
        for answer in ([[1.0, 2.0]], [], [[float("nan"), 1.0, 1.0]], [[0.0, 0.0, 0.0]]):
            library = client.VectorIndex(Store(), lambda texts, answer=answer: answer, dialect="opensearch", index="i", model="m", dimension=3)
            with self.subTest(answer=answer), self.assertRaises(client.VectorError):
                library.vectors(["red"])

    def test_split_keeps_every_word(self):
        text = " ".join(f"word{number}." for number in range(900))
        pieces = client.split(text)
        self.assertTrue(all(len(piece) <= 1200 for piece in pieces))
        self.assertEqual({word for piece in pieces for word in piece.split() if word.startswith("word") and word.endswith(".")} >= set(text.split()), True)


if __name__ == "__main__":
    unittest.main()
