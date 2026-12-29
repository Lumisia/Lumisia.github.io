"""티스토리 최신 글을 수집하고, 실패하면 직전 Pages 배포의 목록을 복원한다."""

import argparse
import json
import time
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from http.client import HTTPException
from pathlib import Path

RSS_URL = "https://lumisia.tistory.com/rss"
RETRY_DELAYS = (2, 4, 8)
LIMIT = 5


def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def validate(posts):
    if not isinstance(posts, list) or not 1 <= len(posts) <= LIMIT:
        raise ValueError("Empty or invalid post list")
    for post in posts:
        if not isinstance(post, dict) or not all(
            isinstance(post.get(key), str) and post[key].strip() for key in ("title", "link", "date")
        ):
            raise ValueError("Incomplete blog post")
        if not post["link"].startswith("https://lumisia.tistory.com/"):
            raise ValueError("Unexpected blog link")
    return posts


def fetch_posts():
    items = ET.fromstring(download(RSS_URL)).findall("./channel/item")
    posts = []
    for item in items[:LIMIT]:
        published = parsedate_to_datetime(item.findtext("pubDate", "").strip())
        posts.append({
            "title": item.findtext("title", "").strip(),
            "link": item.findtext("link", "").strip(),
            "date": published.strftime("%Y.%m.%d"),
        })
    return validate(posts)


def load_posts(backup_url):
    attempts = len(RETRY_DELAYS) + 1
    for attempt in range(1, attempts + 1):
        try:
            posts = fetch_posts()
        except (OSError, HTTPException, ET.ParseError, ValueError, LookupError, OverflowError) as exc:
            print(f"RSS attempt {attempt}/{attempts} failed: {type(exc).__name__} {exc}")
            if attempt < attempts:
                time.sleep(RETRY_DELAYS[attempt - 1])
        else:
            print(f"Fetched {len(posts)} posts on attempt {attempt}")
            return posts

    try:
        posts = validate(json.loads(download(backup_url)))
    except (OSError, HTTPException, ValueError) as exc:
        raise RuntimeError("No valid blog snapshot. Stopping before Pages deployment.") from exc
    print(f"::warning::RSS unavailable. Restored {len(posts)} posts from the last deployment.")
    return posts


def refresh(target, backup_url):
    posts = load_posts(backup_url)
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(posts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup_url", help="URL of blog-posts.json on the live portfolio")
    args = parser.parse_args()
    refresh(Path("data/posts.json"), args.backup_url)
