import io
import json
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from insta_archive.api import ApiError, read_account
from insta_archive.cli import main


def make_zip(path):
    post = {"title": "Caf\u00c3\u00a9 <b>", "media": [
        {"uri": "media/posts/a.jpg", "creation_timestamp": 1600000000},
        {"uri": "../outside.jpg", "creation_timestamp": 1600000000},
        {"uri": "media/posts/b.mp4", "creation_timestamp": 1600000001},
    ]}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("your_instagram_activity/media/posts_1.json", json.dumps([post]))
        z.writestr("your_instagram_activity/messages/x/message_1.json",
                   json.dumps({"uri": "media/posts/private.jpg", "creation_timestamp": 1}))
        for name in ("a.jpg", "b.mp4", "private.jpg"):
            z.writestr(f"media/posts/{name}", b"data")


class ExportTests(unittest.TestCase):
    def test_archive_is_built_once_and_safely(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, out = Path(tmp, "e.zip"), Path(tmp, "out")
            make_zip(source)
            for expected in ("Saved 2, already present 0", "Saved 0, already present 2"):
                buffer = io.StringIO()
                with redirect_stdout(buffer):
                    self.assertEqual(main(["export", str(source), "-o", str(out)]), 0)
                self.assertIn(expected, buffer.getvalue())
            self.assertEqual(len(list(out.glob("Images/*"))), 1)
            self.assertEqual(len(list(out.glob("Videos/*"))), 1)
            page = (out / "index.html").read_text("utf-8")
            self.assertIn("Café &lt;b&gt;", page)
            self.assertFalse(Path(tmp, "outside.jpg").exists())

    def test_bad_zip_reports_error(self):
        with tempfile.NamedTemporaryFile(suffix=".zip") as f, redirect_stderr(io.StringIO()):
            self.assertEqual(main(["export", f.name]), 1)


class ApiTests(unittest.TestCase):
    post = {"id": "1", "timestamp": "2026-01-02T03:04:05+0000", "children": {"data": [
        {"id": "2", "media_type": "IMAGE", "media_url": "https://cdn.example/a.jpg?x=1"},
        {"id": "3", "media_type": "VIDEO"}]}}

    def test_albums_and_missing_urls(self):
        items = list(read_account("t", fetch=lambda url: {"data": [self.post]}))
        self.assertEqual([(m.key, m.suffix) for m in items], [("2", ".jpg")])

    def test_token_is_not_sent_elsewhere(self):
        page = {"data": [], "paging": {"next": "https://evil.example/next"}}
        with self.assertRaises(ApiError):
            list(read_account("t", fetch=lambda url: page))


if __name__ == "__main__":
    unittest.main()
