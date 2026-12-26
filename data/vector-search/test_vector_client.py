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

    def __call__(self, method, path, body):
        name, _, action = path.strip("/").partition("/")
        if method == "GET":
            return None if self.mapping is None else {name: {"mappings": self.mapping}}
        if method == "PUT":
            self.mapping = body["mappings"]
            return {}
        if action == "_bulk":
            items = []
            for line in body:
                if "delete" in line:
                    self.rows.pop(line["delete"]["_id"])
                elif "embedding" in line:
                    self.number += 1
                    failed = self.refuse is not None and line["part"] == self.refuse
                    items.append({"index": {"_id": str(self.number), "status": 400 if failed else 201}})
                    if not failed:
                        self.rows[str(self.number)] = line
            return {"errors": any(row["index"]["status"] != 201 for row in items), "items": items}
        knn = body.get("knn") or body.get("query", {}).get("knn", {}).get("embedding")
        if knn is None:
            return {"hits": {"hits": [{"_id": key, "_source": row} for key, row in self.rows.items() if row["source"] == body["query"]["term"]["source"]]}}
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
