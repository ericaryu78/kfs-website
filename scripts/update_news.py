#!/usr/bin/env python3
"""네이버 블로그 RSS의 최신 글을 index.html 소식 영역에 채워 넣는다."""
import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

BLOG_ID = "koreaforensicservice"
RSS = f"https://rss.blog.naver.com/{BLOG_ID}.xml"
PAGE = Path(__file__).resolve().parent.parent / "index.html"
START, END = "<!-- blog-news:start -->", "<!-- blog-news:end -->"
COUNT = 3
KST = timezone(timedelta(hours=9))


def clean(text, limit):
    text = re.sub(r"<[^>]*>", " ", html.unescape(text or ""))
    text = " ".join(html.unescape(text).split())
    return text if len(text) <= limit else text[:limit].rstrip(" .…") + "…"


def render(xml):
    cards = []
    for item in ET.fromstring(xml).iter("item"):
        link = re.match(rf"https?://blog\.naver\.com/{BLOG_ID}/(\d+)", (item.findtext("link") or "").strip())
        title = clean(item.findtext("title"), 80)
        if not link or not title:
            continue
        date = parsedate_to_datetime(item.findtext("pubDate").strip()).astimezone(KST)
        category = clean(item.findtext("category"), 20)
        summary = clean(item.findtext("description"), 90)
        tag = f'<span class="tag">{html.escape(category)}</span>' if category else ""
        body = f"<p>{html.escape(summary)}</p>" if summary else ""
        cards.append(
            f'      <li><a href="https://blog.naver.com/{BLOG_ID}/{link[1]}">'
            f'<span class="nmeta">{tag}<time datetime="{date:%Y-%m-%d}">{date:%Y.%m.%d}</time></span>'
            f"<h3>{html.escape(title)}</h3>{body}</a></li>"
        )
        if len(cards) == COUNT:
            break
    if not cards:
        raise SystemExit("RSS에서 글을 찾지 못해 기존 소식을 그대로 둡니다.")
    return '\n    <ul class="ngrid">\n' + "\n".join(cards) + "\n    </ul>\n    "


def main():
    if len(sys.argv) > 1:
        xml = Path(sys.argv[1]).read_bytes()
    else:
        request = urllib.request.Request(RSS, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            xml = response.read()
    page = PAGE.read_text(encoding="utf-8")
    if page.count(START) != 1 or page.count(END) != 1:
        raise SystemExit("index.html에서 소식 영역 표시를 찾지 못했습니다.")
    before, rest = page.split(START)
    after = rest.split(END)[1]
    PAGE.write_text(before + START + render(xml) + END + after, encoding="utf-8")


if __name__ == "__main__":
    main()
