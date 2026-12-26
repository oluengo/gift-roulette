#!/usr/bin/env python3
"""Recompute the SHA-256 of the inline <script> in index.html and write it into the CSP meta tag.
Run after any change to the inline script:  python3 tools/update-csp.py"""
import base64, hashlib, re, pathlib, sys
p = pathlib.Path(__file__).resolve().parent.parent / "index.html"
html = p.read_text(encoding="utf-8")
scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
if len(scripts) != 1: sys.exit(f"expected exactly one inline <script>, found {len(scripts)}")
h = "sha256-" + base64.b64encode(hashlib.sha256(scripts[0].encode("utf-8")).digest()).decode()
new, n = re.subn(r"'sha256-[A-Za-z0-9+/=]+'", f"'{h}'", html, count=1)
if n != 1: sys.exit("CSP meta tag with a 'sha256-…' source not found")
p.write_text(new, encoding="utf-8")
print(h)
