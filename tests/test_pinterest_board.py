"""Tests for pinterest_board.py. No network: HTTP calls are replaced with stubs."""
import io
import os
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import pinterest_board as pb  # noqa: E402

FIXTURE = (HERE / "fixtures" / "board.rss").read_text(encoding="utf-8")

try:
    import PIL  # noqa: F401
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


class ParseBoardTests(unittest.TestCase):
    def test_accepts_the_usual_shapes(self):
        cases = [
            "example-user/cozy-desk-ideas",
            "/example-user/cozy-desk-ideas/",
            "https://www.pinterest.com/example-user/cozy-desk-ideas/",
            "https://co.pinterest.com/example-user/cozy-desk-ideas",
            "https://www.pinterest.co.uk/example-user/cozy-desk-ideas/?invite=1",
            "www.pinterest.com/example-user/cozy-desk-ideas",
            "https://www.pinterest.com/example-user/cozy-desk-ideas.rss",
        ]
        for case in cases:
            with self.subTest(case=case):
                self.assertEqual(pb.parse_board(case), ("example-user", "cozy-desk-ideas"))

    def test_rejects_what_is_not_a_board(self):
        for case in ["example-user", "https://example.com/a/b",
                     "https://www.pinterest.com/pin/123/", "a/b/c"]:
            with self.subTest(case=case), self.assertRaises(ValueError):
                pb.parse_board(case)

    def test_feed_url(self):
        self.assertEqual(pb.feed_url("u", "b"), "https://www.pinterest.com/u/b.rss")


class ParseFeedTests(unittest.TestCase):
    def setUp(self):
        self.data = pb.parse_feed(FIXTURE)

    def test_board_info(self):
        self.assertEqual(self.data["title"], "Cozy desk ideas")
        self.assertEqual(len(self.data["pins"]), 3)

    def test_pin_fields(self):
        pin = self.data["pins"][0]
        self.assertEqual(pin["title"], "Small desk, big plants")
        self.assertEqual(pin["link"], "https://www.pinterest.com/pin/1000000000000000001/")
        self.assertEqual(pin["image"], "https://i.pinimg.com/236x/aa/bb/cc/sample-01.jpg")
        self.assertEqual(pin["image_large"], "https://i.pinimg.com/736x/aa/bb/cc/sample-01.jpg")
        self.assertEqual(pin["description"], "Small desk, big plants & a lamp. #desk")
        self.assertTrue(pin["published"].startswith("Sat, 05 Dec 2026"))

    def test_blank_title_and_missing_image(self):
        self.assertEqual(self.data["pins"][1]["title"], "")
        self.assertIsNone(self.data["pins"][2]["image"])
        self.assertIsNone(self.data["pins"][2]["image_large"])

    def test_not_rss(self):
        with self.assertRaises(ValueError):
            pb.parse_feed("<html><body>nope</body></html>")


class UpscaleTests(unittest.TestCase):
    def test_swaps_size(self):
        self.assertEqual(pb.upscale("https://i.pinimg.com/236x/a/b.jpg"),
                         "https://i.pinimg.com/736x/a/b.jpg")

    def test_leaves_other_urls_alone(self):
        self.assertEqual(pb.upscale("https://i.pinimg.com/originals/a/b.jpg"),
                         "https://i.pinimg.com/originals/a/b.jpg")
        self.assertIsNone(pb.upscale(None))


class FetchTests(unittest.TestCase):
    def test_fetch_board_parses_the_response(self):
        with mock.patch.object(pb, "_get", return_value=FIXTURE.encode()) as get:
            data = pb.fetch_board("example-user", "cozy-desk-ideas")
        get.assert_called_once_with("https://www.pinterest.com/example-user/cozy-desk-ideas.rss")
        self.assertEqual(len(data["pins"]), 3)

    def test_404_gives_a_plain_message(self):
        err = urllib.error.HTTPError("u", 404, "Not Found", {}, None)
        with mock.patch.object(pb, "_get", side_effect=err):
            with self.assertRaisesRegex(RuntimeError, "board not found"):
                pb.fetch_board("someone", "private-board")


class DownloadTests(unittest.TestCase):
    def test_falls_back_to_small_image_and_skips_pins_without_one(self):
        pins = pb.parse_feed(FIXTURE)["pins"]

        def fake_get(url):
            if "/736x/" in url and "sample-02" in url:
                raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
            return b"bytes:" + url.encode()

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(pb, "_get", side_effect=fake_get), \
                redirect_stderr(io.StringIO()) as err:
            saved = pb.download_images(pins, tmp)
            names = [os.path.basename(p) for p in saved]
            second = Path(tmp, "02.png").read_bytes()
        self.assertEqual(names, ["01.jpg", "02.png"])
        self.assertIn(b"/236x/", second)
        self.assertIn("pin 3", err.getvalue())


class MainTests(unittest.TestCase):
    def test_list_output(self):
        with mock.patch.object(pb, "_get", return_value=FIXTURE.encode()), \
                redirect_stdout(io.StringIO()) as out:
            code = pb.main(["example-user/cozy-desk-ideas"])
        self.assertEqual(code, 0)
        self.assertIn("Cozy desk ideas · 3 pins", out.getvalue())
        self.assertIn("(no title)", out.getvalue())

    def test_bad_board_returns_1(self):
        with redirect_stderr(io.StringIO()) as err:
            self.assertEqual(pb.main(["just-a-user"]), 1)
        self.assertIn("Error:", err.getvalue())


class ContactSheetTests(unittest.TestCase):
    @unittest.skipUnless(HAS_PIL, "Pillow not installed")
    def test_builds_a_grid(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for n, size in enumerate([(100, 150), (150, 100), (80, 80)], 1):
                p = os.path.join(tmp, f"{n:02d}.png")
                Image.new("RGB", size, (200, 50 * n, 100)).save(p)
                paths.append(p)
            out = pb.contact_sheet(paths, os.path.join(tmp, "sheet.png"), "Sample", columns=2, cell=100)
            with Image.open(out) as sheet:
                self.assertEqual(sheet.width, 12 + 2 * (100 + 12))
                self.assertEqual(sheet.height, 56 + 12 + 2 * (100 + 26 + 12))

    def test_missing_pillow_gives_install_hint(self):
        with mock.patch.dict(sys.modules, {"PIL": None}):
            with self.assertRaisesRegex(RuntimeError, "pip install --user Pillow"):
                pb.contact_sheet(["x.jpg"], "out.png")


if __name__ == "__main__":
    unittest.main()
