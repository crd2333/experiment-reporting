#!/usr/bin/env python3
"""Inline local styles, scripts, and media in a static HTML report."""

import argparse
import base64
import hashlib
import json
import mimetypes
import os
import re
from dataclasses import dataclass
from fnmatch import fnmatchcase
from functools import partial
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


MEDIA_ATTRS = ("src", "poster", "href", "data-src", "data-poster")
JS_TYPES = {"", "module", "text/javascript", "application/javascript",
            "text/ecmascript", "application/ecmascript"}
JSON_STRINGS = re.compile(r'"(?:\\.|[^"\\])*"')
JS_TOKENS = re.compile(r'''//[^\r\n]*|/\*[\s\S]*?\*/
    | (?:^|(?<=[(=,:!&|?;\[\n]))[ \t]*/(?![/*])
        (?:\\.|\[(?:\\.|[^\]\\\r\n])*\]|[^/\\\[\r\n])+/[a-z]*
    | "(?:\\[\s\S]|[^"\\\r\n])*" | '(?:\\[\s\S]|[^'\\\r\n])*'
    | `(?:\\[\s\S]|[^`\\])*`''', re.VERBOSE)
JS_ESCAPE = re.compile(r'''\\(u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|[/\\'"`])''')
PROPERTY_VALUE = re.compile(r"\s*:")
MARKER = "__INLINE_ASSET__:"
BOOTSTRAP = r'''<script>
(() => {
  const assets = JSON.parse(document.getElementById('__inline_assets__').textContent);
  const attrs = ['src', 'poster', 'href', 'data-src', 'data-poster'];
  const selector = attrs.map(attr => `[data-inline-${attr}]`).join(',') + ',script[type]';
  function url(key) {
    const hash = key.indexOf('#');
    return hash < 0 ? assets[key] : assets[key.slice(0, hash)] + key.slice(hash);
  }
  globalThis.__inlineAsset = marker => url(marker.slice('__INLINE_ASSET__:'.length));
  function hydrate(el) {
    if (el.tagName === 'SCRIPT' && el.type.trim().toLowerCase() === 'application/json') {
      const text = el.textContent;
      const resolved = text.replace(/"__INLINE_ASSET__:a\d+(?:#(?:\\.|[^"\\])*)?"/g,
        token => JSON.stringify(globalThis.__inlineAsset(JSON.parse(token)) ?? JSON.parse(token)));
      if (resolved !== text) el.textContent = resolved;
    }
    for (const attr of attrs) {
      const marker = `data-inline-${attr}`;
      if (!el.hasAttribute(marker)) continue;
      el.setAttribute(attr, url(el.getAttribute(marker)));
      el.removeAttribute(marker);
    }
  }
  function scan(node) {
    if (node.matches?.(selector)) hydrate(node);
    if (node.tagName === 'TEMPLATE') scan(node.content);
    node.querySelectorAll?.(selector).forEach(hydrate);
    node.querySelectorAll?.('template').forEach(t => scan(t.content));
  }
  scan(document);
  // Hydrate parser-added nodes at the microtask checkpoint before the next script.
  new MutationObserver(records => {
    for (const {target, addedNodes} of records) {
      if (target.tagName === 'SCRIPT') hydrate(target);
      addedNodes.forEach(scan);
    }
  }).observe(document, {childList: true, subtree: true});
})();
</script>'''


@dataclass
class Asset:
    path: str
    kind: str
    mime: str
    data: bytes
    key: str = ""
    references: int = 0
    scripted: bool = False

    @property
    def shared(self):
        return self.scripted or self.references > 1

    def data_url(self):
        return f"data:{self.mime};base64,{base64.b64encode(self.data).decode('ascii')}"


class Assets:
    def __init__(self, base, exclude):
        self.base = base
        self.exclude = exclude
        self.by_path = {}
        self.by_hash = {}
        self.missing = set()
        self.media_count = 0

    def find(self, ref, kind=None):
        try:
            url = urlsplit(ref.strip())
        except ValueError:  # JavaScript strings need not be valid URLs.
            return None, ""
        if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
            return None, ""
        path = Path(os.path.abspath(self.base / unquote(url.path)))
        mime = ""
        if kind is None:
            mime, _ = mimetypes.guess_type(path.name)
            kind = (mime or "").partition("/")[0]
            if kind not in ("image", "video"):
                return None, ""
        if (path, kind) not in self.by_path:
            relative = Path(os.path.relpath(path, self.base)).as_posix()
            asset = None
            if not any(fnmatchcase(relative, g) or fnmatchcase(path.name, g) for g in self.exclude):
                if path.is_file():
                    data = path.read_bytes()
                    group = "media" if mime else kind
                    digest = (group, hashlib.sha256(data).digest())
                    if digest not in self.by_hash:
                        asset = Asset(relative, kind, mime, data)
                        if mime:
                            self.media_count += 1
                            asset.key = f"a{self.media_count}"
                        self.by_hash[digest] = asset
                    asset = self.by_hash[digest]
                else:
                    self.missing.add(relative)
            self.by_path[path, kind] = asset
        asset = self.by_path[path, kind]
        if asset:
            asset.references += 1
        return asset, f"#{url.fragment}" if url.fragment else ""


def tag_html(tag, attrs):
    fields = [f' {name}="{escape(value)}"' if value is not None else f" {name}"
              for name, value in attrs]
    return f"<{tag}{''.join(fields)}>"


def media_tag(tag, attrs, refs):
    for name, (asset, fragment) in refs.items():
        if asset.shared:
            del attrs[name]
            attrs[f"data-inline-{name}"] = asset.key + fragment
        else:
            attrs[name] = asset.data_url() + fragment
    return tag_html(tag, attrs.items())


def escape_close(text, tag):
    return re.sub(f"</({tag})", r"<\\/\1", text, flags=re.IGNORECASE)


class Report(HTMLParser):
    def __init__(self, text, assets):
        super().__init__(convert_charrefs=True)
        self.text = text
        self.assets = assets
        self.lines = [0, *(m.end() for m in re.finditer("\n", text))]
        self.edits = []
        self.deferred = []
        self.script = None
        self.first_script = None
        self.body_end = self.html_end = len(text)
        self.template_depth = 0
        self.feed(text)
        self.close()

    def index(self):
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def handle_startendtag(self, tag, attrs):
        if tag not in ("script", "template"):
            self.handle_starttag(tag, attrs)

    def handle_starttag(self, tag, attrs):
        start = self.index()
        end = start + len(self.get_starttag_text())
        attrs = dict(attrs)
        if tag == "template":
            self.template_depth += 1
        if tag == "script":
            if self.first_script is None and not self.template_depth:
                self.first_script = start
            self.script = start, end, attrs
            return
        if tag == "link" and "stylesheet" in (attrs.get("rel") or "").lower().split():
            asset, _ = self.assets.find(attrs.get("href") or "", "css")
            if asset:
                kept = [(k, attrs[k]) for k in ("media", "nonce", "title", "id") if k in attrs]
                css = escape_close(asset.data.decode("utf-8-sig"), "style")
                self.edits.append((start, end, tag_html("style", kept) + css + "</style>"))
            return
        refs = {}
        for name in MEDIA_ATTRS:
            if attrs.get(name) and (name != "href" or tag == "a"):
                asset, fragment = self.assets.find(attrs[name])
                if asset:
                    refs[name] = asset, fragment
        if refs:
            self.edits.append((start, end, partial(media_tag, tag, attrs, refs)))

    def handle_endtag(self, tag):
        end = self.index()
        if tag == "template" and self.template_depth:
            self.template_depth -= 1
        if not self.template_depth:
            if tag == "body":
                self.body_end = end
            elif tag == "html":
                self.html_end = end
        if tag != "script" or self.script is None:
            return
        start, content_start, attrs = self.script
        self.script = None
        script_type = (attrs.get("type") or "").strip().lower()
        is_json = script_type == "application/json"
        if not is_json and script_type not in JS_TYPES:
            return
        if attrs.get("src"):
            asset, _ = self.assets.find(attrs["src"], "js")
            if not asset:
                return
            source = self.rewrite_literals(asset.data.decode("utf-8-sig"), is_json)
            kept = [(k, v) for k, v in attrs.items()
                    if k not in ("src", "defer", "async", "integrity", "crossorigin", "referrerpolicy")]
            script = tag_html("script", kept) + escape_close(source, "script") + "</script>"
            if "defer" in attrs and "async" not in attrs and script_type != "module" and not self.template_depth:
                self.deferred.append(script)
                script = ""
            self.edits.append((start, self.text.index(">", end) + 1, script))
        else:
            source = self.text[content_start:end]
            rewritten = self.rewrite_literals(source, is_json)
            if rewritten != source:
                self.edits.append((content_start, end, rewritten))

    def rewrite_literals(self, source, is_json):
        def replace(match):
            token = match[0].lstrip()
            if token.startswith("/"):
                return match[0]  # Comment or regex literal.
            if token.startswith("`") and "${" in token:
                return token
            ref = token[1:-1]
            if "\\" in ref:
                if is_json:
                    ref = json.loads(token)
                else:
                    def decode(escaped):
                        value = escaped[1]
                        return chr(int(value[1:], 16)) if value[0] in "ux" else value
                    ref = JS_ESCAPE.sub(decode, ref)
            asset, fragment = self.assets.find(ref)
            if not asset:
                return token
            asset.scripted = True
            marker = json.dumps(MARKER + asset.key + fragment).replace("<", r"\u003c")
            if is_json:
                return marker
            expression = f"globalThis.__inlineAsset({marker})"
            if (PROPERTY_VALUE.match(source, match.end())
                    and source[:match.start()].rstrip().endswith(("{", ","))):
                return f"[{expression}]"
            return expression

        return (JSON_STRINGS if is_json else JS_TOKENS).sub(replace, source)

    def render(self):
        end = min(self.body_end, self.html_end)
        edits = self.edits[:]
        payloads = {asset.key: asset.data_url() for asset in self.assets.by_hash.values()
                    if asset.key and asset.shared}
        if payloads:
            start = self.first_script if self.first_script is not None else end
            data = json.dumps(payloads, separators=(",", ":"))
            block = f'<script type="application/json" id="__inline_assets__">{data}</script>\n'
            edits.append((start, start, block + BOOTSTRAP + "\n"))
        if self.deferred:
            edits.append((end, end, "\n".join(self.deferred) + "\n"))
        cursor = 0
        for start, end, replacement in sorted(edits, key=lambda edit: edit[:2]):
            yield self.text[cursor:start]
            yield replacement() if callable(replacement) else replacement
            cursor = end
        yield self.text[cursor:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entry", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--dry-run", action="store_true",
                        help="Print build estimates and raw media bytes saved by deduplication")
    parser.add_argument("--exclude", action="extend", nargs="+", default=[], metavar="GLOB")
    args = parser.parse_args()
    assets = Assets(args.entry.absolute().parent, args.exclude)
    report = Report(args.entry.read_text(encoding="utf-8"), assets)
    files = list(assets.by_hash.values())
    if args.dry_run:
        size = sum(len(part.encode("utf-8")) for part in report.render())
        by_type = dict(html=args.entry.stat().st_size, css=0, js=0, image=0, video=0)
        for asset in files:
            by_type[asset.kind] += len(asset.data)
        result = dict(
            entry=str(args.entry), unique_assets=len(files),
            total_references=sum(asset.references for asset in files),
            deduplicated_saves_bytes=sum(len(a.data) * (a.references - 1) for a in files if a.key),
            by_type=by_type,
            largest_assets=[dict(path=a.path, bytes=len(a.data))
                            for a in sorted(files, key=lambda a: -len(a.data))[:10]],
            estimated_output_mb=round(size / 1_000_000, 3),
        )
    else:
        output = args.output or args.entry.with_suffix(".inline.html")
        with output.open("w", encoding="utf-8", newline="") as file:
            file.writelines(report.render())
        result = dict(output=str(output), size_mb=round(output.stat().st_size / 1_000_000, 3),
                      unique_assets=len(files), missing_assets=sorted(assets.missing))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
