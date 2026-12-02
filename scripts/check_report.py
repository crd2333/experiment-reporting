#!/usr/bin/env python3
"""Check static local HTML links and resources; does not execute JavaScript."""

import argparse
import json
import os
import re
from collections import deque
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


PLACEHOLDER = re.compile(r"\{\{[A-Z0-9_]+\}\}")
WINDOWS_PATH = re.compile(r"^[a-zA-Z]:[/\\]|^\\\\")


def video_key(ref):
    url = urlsplit(ref)
    if not (url.scheme or url.netloc):
        url = url._replace(path=os.path.normpath(unquote(url.path)))
    return url


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.refs = []
        self.duplicates = []
        self.placeholders = set()
        self.links = []
        self.video_count = 0
        self.video_sources = set()
        self.feed(text)
        self.close()

    def handle_data(self, data):
        self.placeholders.update(PLACEHOLDER.findall(data))

    def handle_starttag(self, tag, attrs):
        for _, value in attrs:
            if value:
                self.handle_data(value)
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "video":
            self.video_count += 1
            if attrs.get("src"):
                self.video_sources.add(video_key(attrs["src"]))
        if tag == "source" and attrs.get("src"):
            if Path(unquote(urlsplit(attrs["src"]).path)).suffix.lower() in (".mp4", ".webm", ".mov", ".m4v"):
                self.video_sources.add(video_key(attrs["src"]))
        anchor = attrs.get("id")
        if anchor:
            if anchor in self.ids:
                self.duplicates.append(anchor)
            self.ids.add(anchor)
        if tag == "a" and attrs.get("name"):
            self.ids.add(attrs["name"])
        for attr in ("href", "src", "poster", "data-src", "data-poster"):
            value = attrs.get(attr)
            if value:
                self.refs.append(value)


def check(entry):
    pending = deque([Path(os.path.abspath(entry))])
    pages = {}
    checked = set()
    errors = []
    warnings = []
    references = 0

    def load(path):
        if path not in pages:
            pages[path] = Page(path.read_text(encoding="utf-8"))
        return pages[path]

    while pending:
        path = pending.popleft()
        if path in checked:
            continue
        checked.add(path)
        if not path.is_file():
            errors.append(f"Missing HTML: {path}")
            continue
        page = load(path)
        for anchor in page.duplicates:
            errors.append(f"{path}: duplicate id {anchor!r}")
        for placeholder in sorted(page.placeholders):
            errors.append(f"{path}: leftover template placeholder {placeholder}")
        if page.video_count > 25:
            warnings.append(f"{path}: {page.video_count} <video> tags; consider pagination or stitched boards")
        for link in dict.fromkeys(page.links):
            url = urlsplit(link)
            if url.scheme != "data" and unquote(url.path).lower().endswith((".txt", ".json", ".log")):
                warnings.append(f"{path}: raw file link {link!r}; consider an inline collapsible display")
            if video_key(link) in page.video_sources:
                warnings.append(f"{path}: redundant video link {link!r}; the video is already embedded")
        for ref in page.refs:
            url = urlsplit(ref)
            local_path = unquote(url.path)
            if (url.scheme == "file" or WINDOWS_PATH.match(unquote(ref.lstrip()))
                    or (not url.scheme and not url.netloc and local_path.startswith("/"))):
                references += 1
                errors.append(f"{path}: root-relative or absolute local path {ref!r}; use a relative path")
                continue
            if url.scheme or url.netloc:
                continue  # External URLs, data URLs, etc. are not fetched.
            references += 1
            target = Path(os.path.abspath(path.parent / local_path))
            if not url.path:
                target = path
            if not target.exists():
                errors.append(f"{path}: missing resource {ref!r}")
                continue
            if target.is_file() and target.suffix.lower() in (".html", ".htm"):
                pending.append(target)
                if url.fragment and unquote(url.fragment) not in load(target).ids:
                    errors.append(f"{path}: missing anchor {ref!r}")
    return {"html_files": len(checked), "local_references": references, "errors": errors, "warnings": warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entry", type=Path, help="Report entry HTML file")
    args = parser.parse_args()
    result = check(args.entry)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
