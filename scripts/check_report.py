#!/usr/bin/env python3
"""Check static local HTML links and resources; does not execute JavaScript."""

import argparse
import json
import os
from collections import deque
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.refs = []
        self.duplicates = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        anchor = attrs.get("id")
        if anchor:
            if anchor in self.ids:
                self.duplicates.append(anchor)
            self.ids.add(anchor)
        if tag == "a" and attrs.get("name"):
            self.ids.add(attrs["name"])
        for attr in ("href", "src", "poster"):
            value = attrs.get(attr)
            if value:
                self.refs.append(value)


def check(entry):
    pending = deque([Path(os.path.abspath(entry))])
    pages = {}
    checked = set()
    errors = []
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
        for ref in page.refs:
            url = urlsplit(ref)
            if url.scheme or url.netloc:
                continue  # External URLs, data URLs, etc. are not fetched.
            references += 1
            target = Path(os.path.abspath(path.parent / unquote(url.path)))
            if not url.path:
                target = path
            if not target.exists():
                errors.append(f"{path}: missing resource {ref!r}")
                continue
            if target.is_file() and target.suffix.lower() in (".html", ".htm"):
                pending.append(target)
                if url.fragment and unquote(url.fragment) not in load(target).ids:
                    errors.append(f"{path}: missing anchor {ref!r}")
    return {"html_files": len(checked), "local_references": references, "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entry", type=Path, help="Report entry HTML file")
    args = parser.parse_args()
    result = check(args.entry)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
