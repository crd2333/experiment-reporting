#!/usr/bin/env python3
"""Render a unified text diff using the report stylesheet's HTML classes."""

import argparse
import re
from difflib import SequenceMatcher
from html import escape
from pathlib import Path


TOKENS = re.compile(
    r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff\U00020000-\U000323af]"
    r"|[A-Za-z0-9_]+|\s+|.", re.DOTALL
)


def highlight(old, new):
    old_tokens, new_tokens = TOKENS.findall(old), TOKENS.findall(new)
    before, after = [], []
    for op, i, j, k, m in SequenceMatcher(None, old_tokens, new_tokens, autojunk=False).get_opcodes():
        for parts, tokens, kind in ((before, old_tokens[i:j], "del"), (after, new_tokens[k:m], "add")):
            if tokens:
                text = escape("".join(tokens))
                parts.append(text if op == "equal" else f'<mark class="{kind}">{text}</mark>')
    return "".join(before), "".join(after)


def row(kind, old, new, sign, code):
    return (f'<div class="diff-line {kind}"><span class="diff-ln">{old}</span>'
            f'<span class="diff-ln">{new}</span><span class="diff-sign">{sign}</span>'
            f'<span class="diff-code">{code}</span></div>')


def line_range(start, end):
    size = end - start
    if size == 0:
        return f"{start},0"
    return str(start + 1) if size == 1 else f"{start + 1},{size}"


def render_diff_html(old_text: str, new_text: str, old_label: str = "Before",
                     new_label: str = "After", context: int = 3) -> str:
    if context < 0:
        raise ValueError("context must be non-negative")
    old, new = old_text.splitlines(), new_text.splitlines()
    matcher = SequenceMatcher(None, old, new, autojunk=False)
    deleted = added = 0
    rows = []
    for group in matcher.get_grouped_opcodes(context):
        old_range = line_range(group[0][1], group[-1][2])
        new_range = line_range(group[0][3], group[-1][4])
        rows.append(row("hunk", "", "", "@@", f"-{old_range} +{new_range} @@"))
        for op, i, j, k, m in group:
            left = [line.rstrip("\r\n") for line in old[i:j]]
            if op == "equal":
                rows.extend(row("ctx", i + n + 1, k + n + 1, " ", escape(line))
                            for n, line in enumerate(left))
                continue
            right = [line.rstrip("\r\n") for line in new[k:m]]
            deleted += len(left)
            added += len(right)
            before, after = list(map(escape, left)), list(map(escape, right))
            if op == "replace":
                for n, (a, b) in enumerate(zip(left, right)):
                    before[n], after[n] = highlight(a, b)
            rows.extend(row("del", i + n + 1, "", "-", line) for n, line in enumerate(before))
            rows.extend(row("add", "", k + n + 1, "+", line) for n, line in enumerate(after))
    body = "\n".join(rows) or '<div class="diff-empty">No differences.</div>'
    return (f'<div class="diff">\n<div class="diff-head"><span class="diff-title">'
            f'{escape(old_label)} → {escape(new_label)}</span><span class="diff-stat">'
            f'<span class="add">+{added}</span> <span class="del">-{deleted}</span></span></div>\n'
            f'<div class="diff-body">\n{body}\n</div>\n</div>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old_file", type=Path)
    parser.add_argument("new_file", type=Path)
    parser.add_argument("--old-label", default="Before")
    parser.add_argument("--new-label", default="After")
    parser.add_argument("--context", type=int, default=3)
    parser.add_argument("--full-page", action="store_true")
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args()
    if args.context < 0:
        parser.error("--context must be non-negative")
    with args.old_file.open(encoding="utf-8", newline="") as old, \
            args.new_file.open(encoding="utf-8", newline="") as new:
        output = render_diff_html(old.read(), new.read(), args.old_label, args.new_label, args.context)
    if args.full_page:
        output = ('<!doctype html>\n<html lang="en">\n<head><meta charset="utf-8">'
                  '<title>Text Diff</title><link rel="stylesheet" href="assets/report.css"></head>\n'
                  f'<body>\n{output}\n</body>\n</html>')
    if args.output:
        args.output.write_text(output + "\n", encoding="utf-8")
    else:
        print(output)


if __name__ == "__main__":
    main()
