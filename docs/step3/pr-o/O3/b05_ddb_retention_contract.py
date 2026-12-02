"""O3 draft approval and audit item rules."""
import re
import unittest


def append_only(*, operation, key_present, condition, ttl_enabled, valid_until, as_of):
    if operation != "PutItem" or key_present or condition != "attribute_not_exists(PK)":
        raise ValueError("append only")
    if ttl_enabled is not False:
        raise ValueError("no item TTL")
    return as_of < valid_until


def reconcile_incremental_export(*, expected_table, actual_table, start, end, event_items, exported):
    """Reconcile final item images against a complete, independent immutable event inventory."""
    if (not isinstance(expected_table, str) or not re.fullmatch(r"fixture-dev-[a-z0-9-]+", expected_table)
            or actual_table != expected_table or type(start) is not int or type(end) is not int or start >= end):
        raise ValueError("export scope or window")
    if not isinstance(event_items, list) or not isinstance(exported, list):
        raise ValueError("export inventory")
    sequence_keys, latest = set(), {}
    for event in event_items:
        if not isinstance(event, dict) or set(event) != {"item", "event", "sequence", "at", "image_sha256"}:
            raise ValueError("export event shape")
        name, event_id, seq, at, image = (event[k] for k in ("item", "event", "sequence", "at", "image_sha256"))
        if (not isinstance(name, str) or not isinstance(event_id, str) or not name or not event_id
                or type(seq) is not int or seq < 1 or type(at) is not int
                or (image is not None and (not isinstance(image, str) or not re.fullmatch("[a-f0-9]{64}", image)))
                or (name, seq) in sequence_keys or event_id in sequence_keys):
            raise ValueError("export event identity")
        sequence_keys.update(((name, seq), event_id))
        if start <= at < end:
            previous = latest.get(name)
            if previous is None or (at, seq) > previous[0]:
                latest[name] = ((at, seq), image)
    actual = {}
    for row in exported:
        if (not isinstance(row, dict) or set(row) != {"item", "image_sha256"}
                or not isinstance(row["item"], str) or row["item"] in actual):
            raise ValueError("export duplicate or shape")
        actual[row["item"]] = row["image_sha256"]
    if actual != {name: entry[1] for name, entry in latest.items()}:
        raise ValueError("export missing or mismatched result")
    return {"items": len(actual), "scope": "SYNTHETIC_READBACK"}


class Draft(unittest.TestCase):
    def decide(self, **changes):
        return append_only(**({"operation": "PutItem", "key_present": False,
                               "condition": "attribute_not_exists(PK)", "ttl_enabled": False,
                               "valid_until": 100, "as_of": 99} | changes))

    def test_O3_B05_01(self):
        self.assertTrue(self.decide())

    def test_O3_B05_02(self):
        for change in ({"key_present": True}, {"operation": "UpdateItem"}, {"operation": "DeleteItem"},
                       {"condition": None}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "append only"):
                self.decide(**change)

    def test_O3_B05_03(self):
        with self.assertRaisesRegex(ValueError, "no item TTL"):
            self.decide(ttl_enabled=True)

    def test_O3_B05_04(self):
        self.assertFalse(self.decide(as_of=100))


    def test_OP_12_AUD35_inventory_window_and_last_item_image(self):
        def event(item, seq, at, image):
            return {"item": item, "event": f"{item}-{seq}", "sequence": seq, "at": at, "image_sha256": image}

        intake = [
            event("one", 3, 20, "c" * 64), event("one", 1, 10, "a" * 64),
            event("one", 2, 10, "b" * 64), event("deleted", 2, 15, None),
            event("outside", 1, 9, "d" * 64),
        ]
        rows = [{"item": "one", "image_sha256": "b" * 64}, {"item": "deleted", "image_sha256": None}]

        def read(events, results):
            return reconcile_incremental_export(expected_table="fixture-dev-audit", actual_table="fixture-dev-audit",
                                                start=10, end=20, event_items=events, exported=results)

        self.assertEqual(read(intake, rows), {"items": 2, "scope": "SYNTHETIC_READBACK"})
        for events, results, reason in (
            (intake, rows[:1], "missing or mismatched"),
            (intake, [rows[0] | {"image_sha256": "a" * 64}, rows[1]], "missing or mismatched"),
            (intake, rows + [rows[0]], "duplicate"),
            (intake + [intake[0]], rows, "event identity"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                read(events, results)
