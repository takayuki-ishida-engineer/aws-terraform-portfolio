"""Offline tests of the two image locks: runtime and add-on images never mix, and only an approved image is rendered."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import addon_values  # noqa: E402
from common import ADDON_IMAGE_PURPOSES, IMAGE_PURPOSES, ROOT, image_lock, parse  # noqa: E402
from validate import verify_image_lock  # noqa: E402

RUNTIME, ADDONS = (parse((ROOT / "kubernetes" / name).read_text(encoding="utf-8")) for name in ("images.lock.json", "addon-images.lock.json"))
DIGESTS = {item["purpose"]: item["digest"] for item in ADDONS["images"]}


class AddonImageTests(unittest.TestCase):
    def refused(self, lock, addons):
        for check in (image_lock, verify_image_lock):
            with self.subTest(check.__name__), self.assertRaises(ValueError):
                check(copy.deepcopy(lock), addons=addons)

    def test_each_lock_holds_its_own_images(self):
        for check in (image_lock, verify_image_lock):
            self.assertEqual(set(check()), set(IMAGE_PURPOSES))
            self.assertEqual(set(check(addons=True)), set(ADDON_IMAGE_PURPOSES))

    def test_an_image_of_the_other_lock_is_refused(self):
        for own, other, addons in ((RUNTIME, ADDONS, False), (ADDONS, RUNTIME, True)):
            self.refused(own | {"images": [*own["images"], other["images"][0]]}, addons)

    def test_a_runtime_image_cannot_be_left_out(self):
        self.refused(RUNTIME | {"images": RUNTIME["images"][1:]}, False)

    def test_an_unapproved_image_is_never_rendered(self):
        for addon in addon_values.ADDONS:
            with self.subTest(addon), self.assertRaisesRegex(ValueError, "image is not approved"):
                addon_values.fill(addon, "dev", "acme", "000000000000", approvals={})
        with self.assertRaisesRegex(ValueError, "image is not approved"):
            addon_values.fill("policy-controller", "dev", "acme", "000000000000", approvals={"policy-controller": "sha256:" + "0" * 64})

    def test_an_approved_image_is_rendered_by_digest(self):
        text = addon_values.fill("cert-manager", "dev", "acme", "000000000000", approvals=DIGESTS)
        self.assertIn("000000000000.dkr.ecr.ca-central-1.amazonaws.com/acme-dev-ecr-cert-manager-controller", text)
        self.assertIn(DIGESTS["cert-manager-controller"], text)
        self.assertNotIn("${image_", text)


if __name__ == "__main__":
    unittest.main()
