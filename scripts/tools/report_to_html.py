"""Markdown report -> printable HTML (then Edge prints it to PDF)."""
import sys
from pathlib import Path

import markdown

src, out = Path(sys.argv[1]), Path(sys.argv[2])
body = markdown.markdown(src.read_text(encoding="utf-8"), extensions=["tables", "fenced_code", "sane_lists"])
css = """
@page { size: A4; margin: 16mm 15mm 16mm 15mm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10pt; line-height: 1.42; color: #1a1a1a; }
h1 { font-size: 19pt; margin: 0 0 4pt; color: #12263a; }
h2 { font-size: 13.5pt; margin: 16pt 0 6pt; color: #12263a; border-bottom: 1.5px solid #c9d3de; padding-bottom: 2pt;
     page-break-after: avoid; }
h3 { font-size: 11pt; margin: 11pt 0 4pt; color: #24425f; page-break-after: avoid; }
p, li { margin: 3pt 0; }
ul, ol { margin: 3pt 0 3pt 18pt; padding: 0; }
table { border-collapse: collapse; margin: 6pt 0 8pt; width: 100%; font-size: 9pt; page-break-inside: avoid; }
th, td { border: 1px solid #c9d3de; padding: 3pt 6pt; text-align: left; vertical-align: top; }
th { background: #eef2f6; }
tr:nth-child(even) td { background: #fafbfc; }
code { font-family: Consolas, monospace; font-size: 8.8pt; background: #f2f4f6; padding: 0 2pt; border-radius: 2px; }
hr { border: 0; border-top: 1px solid #d5dde5; margin: 10pt 0; }
strong { color: #0d1b2a; }
"""
html = f"<!doctype html><html><head><meta charset='utf-8'><title>MetriCrash project report</title><style>{css}</style></head><body>{body}</body></html>"
out.write_text(html, encoding="utf-8")
print("html:", out)
