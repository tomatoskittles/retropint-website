#!/usr/bin/env python3
"""
Fetch the latest YouTube Community Posts for @retropint and save to data/posts.json.
Uses only Python's standard library so it runs with zero dependencies in GitHub Actions.
"""

import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone

CHANNEL_POSTS_URL = "https://www.youtube.com/@retropint/posts"
OUTPUT_PATH = os.path.join("data", "posts.json")
MAX_POSTS = 4


def fetch_html(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def extract_initial_data(html: str) -> dict:
    match = re.search(r"var ytInitialData = ({.*?});</script>", html, re.DOTALL)
    if not match:
        raise ValueError("Could not locate ytInitialData in YouTube response")
    return json.loads(match.group(1))


def find_backstage_posts(obj, out: list) -> None:
    if isinstance(obj, dict):
        if "backstagePostRenderer" in obj:
            out.append(obj["backstagePostRenderer"])
        for val in obj.values():
            find_backstage_posts(val, out)
    elif isinstance(obj, list):
        for item in obj:
            find_backstage_posts(item, out)


def runs_to_text(field: dict) -> str:
    if not isinstance(field, dict):
        return ""
    if "simpleText" in field:
        return str(field["simpleText"])
    return "".join(r.get("text", "") for r in field.get("runs", []))


def pick_best_thumbnail(thumbs: list) -> str:
    if not thumbs:
        return ""
    # Prefer the first thumbnail >= 640px wide to avoid huge multi-megabyte downloads
    chosen = thumbs[-1]
    for t in thumbs:
        if t.get("width", 0) >= 640:
            chosen = t
            break
    best = chosen.get("url", "")
    if best.startswith("//"):
        best = "https:" + best
    return best


def parse_post(renderer: dict) -> dict | None:
    post_id = renderer.get("postId")
    if not post_id:
        return None

    text = runs_to_text(renderer.get("contentText", {})).strip()
    published = runs_to_text(renderer.get("publishedTimeText", {})).strip()
    likes = runs_to_text(renderer.get("voteCount", {})).strip()

    image_url = ""
    image_count = 0
    poll_options = []
    video_title = ""

    att = renderer.get("backstageAttachment", {})
    if isinstance(att, dict):
        if "backstageImageRenderer" in att:
            thumbs = (
                att["backstageImageRenderer"]
                .get("image", {})
                .get("thumbnails", [])
            )
            image_url = pick_best_thumbnail(thumbs)
            image_count = 1 if image_url else 0
        elif "postMultiImageRenderer" in att:
            imgs = att["postMultiImageRenderer"].get("images", [])
            image_count = len(imgs)
            if imgs:
                thumbs = (
                    imgs[0]
                    .get("backstageImageRenderer", {})
                    .get("image", {})
                    .get("thumbnails", [])
                )
                image_url = pick_best_thumbnail(thumbs)
        elif "videoRenderer" in att:
            vid = att["videoRenderer"]
            thumbs = vid.get("thumbnail", {}).get("thumbnails", [])
            image_url = pick_best_thumbnail(thumbs)
            video_title = runs_to_text(vid.get("title", {})).strip()
        elif "pollRenderer" in att:
            choices = att["pollRenderer"].get("choices", [])
            poll_options = [runs_to_text(c.get("text", "")).strip() for c in choices]
            poll_options = [o for o in poll_options if o]

    return {
        "id": post_id,
        "url": f"https://www.youtube.com/post/{post_id}",
        "published": published,
        "text": text,
        "image": image_url,
        "imageCount": image_count,
        "videoTitle": video_title,
        "pollOptions": poll_options,
        "likes": likes,
    }


def main() -> int:
    try:
        html = fetch_html(CHANNEL_POSTS_URL)
        data = extract_initial_data(html)
    except Exception as exc:
        print(f"Warning: failed to fetch YouTube posts: {exc}", file=sys.stderr)
        return 0  # Do not fail workflow or overwrite existing data

    raw_posts = []
    find_backstage_posts(data, raw_posts)

    seen = set()
    posts = []
    for raw in raw_posts:
        parsed = parse_post(raw)
        if not parsed or parsed["id"] in seen:
            continue
        seen.add(parsed["id"])
        posts.append(parsed)
        if len(posts) >= MAX_POSTS:
            break

    if not posts:
        print("Warning: no posts parsed; keeping existing data/posts.json", file=sys.stderr)
        return 0

    # Only update the file if post content actually changed (avoids noisy commits)
    existing_posts = None
    if os.path.exists(OUTPUT_PATH):
        try:
            with open(OUTPUT_PATH, "r", encoding="utf-8") as f:
                existing_posts = json.load(f).get("posts")
        except Exception:
            existing_posts = None

    if existing_posts == posts:
        print("No changes to YouTube posts.")
        return 0

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    payload = {
        "channelUrl": CHANNEL_POSTS_URL,
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "posts": posts,
    }
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"Updated {OUTPUT_PATH} with {len(posts)} posts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
