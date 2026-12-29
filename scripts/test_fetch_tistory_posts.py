"""Run with python -m unittest discover -s scripts -p test_fetch_tistory_posts.py."""

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch
from urllib.error import URLError

import fetch_tistory_posts as blog


BACKUP = "https://lumisia.github.io/blog-posts.json"
LAST = [{"title": "이전 글", "link": "https://lumisia.tistory.com/1", "date": "2026.12.20"}]


def feed():
    items = "".join(
        f"<item><title>글 {i}</title><link>https://lumisia.tistory.com/{i}</link>"
        "<pubDate>Mon, 21 Dec 2026 12:00:00 +0900</pubDate></item>"
        for i in range(9, 3, -1)
    )
    return io.BytesIO(f"<rss><channel>{items}</channel></rss>".encode())


class FetchPostsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "posts.json"
        self.path.write_text("[]", encoding="utf-8")
        self.request = self.enterContext(patch.object(blog.urllib.request, "urlopen"))
        self.sleep = self.enterContext(patch.object(blog.time, "sleep"))
        self.log = self.enterContext(patch("builtins.print"))

    def test_first_success_keeps_latest_five_in_feed_order(self):
        self.request.return_value = feed()
        blog.refresh(self.path, BACKUP)
        posts = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual([p["title"] for p in posts], [f"글 {n}" for n in range(9, 4, -1)])
        self.assertEqual(posts[0]["date"], "2026.12.21")
        self.assertEqual(self.request.call_count, 1)
        self.sleep.assert_not_called()

    def test_third_retry_can_recover_without_using_backup(self):
        self.request.side_effect = [
            URLError("timed out"), io.BytesIO(b"<rss>"), io.BytesIO(b"<rss><channel/></rss>"), feed()
        ]
        blog.refresh(self.path, BACKUP)
        self.assertEqual(self.request.call_count, 4)
        for args, kwargs in self.request.call_args_list:
            self.assertEqual(args[0].full_url, blog.RSS_URL)
            self.assertEqual(kwargs["timeout"], 30)
        self.assertEqual(self.sleep.call_args_list, [call(2), call(4), call(8)])
        self.assertIn("글 9", self.path.read_text(encoding="utf-8"))

    def test_exhausted_retries_restore_last_published_list_on_fresh_checkout(self):
        self.request.side_effect = [TimeoutError()] * 4 + [io.BytesIO(json.dumps(LAST).encode())]
        blog.refresh(self.path, BACKUP)
        self.assertEqual(self.request.call_count, 5)
        self.assertIn("::warning::", self.log.call_args.args[0])
        self.assertEqual(self.request.call_args.args[0].full_url, BACKUP)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), LAST)

    def test_incomplete_item_does_not_replace_a_valid_list(self):
        rss = b"<rss><channel><item><title>Incomplete</title></item></channel></rss>"
        self.request.side_effect = [io.BytesIO(rss) for _ in range(4)] + [URLError("offline")]
        self.path.write_text(json.dumps(LAST), encoding="utf-8")
        with self.assertRaises(RuntimeError):
            blog.refresh(self.path, BACKUP)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), LAST)

    def test_no_usable_backup_prevents_empty_deploy(self):
        for bad in (b"[]", b'{"error":"not found"}', b"[{}]", b"not json", URLError("offline")):
            with self.subTest(backup=bad):
                self.request.side_effect = [TimeoutError()] * 4 + [
                    io.BytesIO(bad) if isinstance(bad, bytes) else bad
                ]
                with self.assertRaises(RuntimeError):
                    blog.refresh(self.path, BACKUP)
                self.assertEqual(self.path.read_text(encoding="utf-8"), "[]")
