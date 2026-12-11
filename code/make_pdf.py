"""Convert WRITEUP.md (simple subset of Markdown) to WRITEUP.html for printing to PDF.
Usage: python make_pdf.py <in.md> <out.html>"""
import html
import re
import sys

src, dst = sys.argv[1], sys.argv[2]
lines = open(src, encoding="utf-8").read().splitlines()


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
    return t


out, i = [], 0
while i < len(lines):
    ln = lines[i]
    if not ln.strip():
        i += 1
        continue
    if ln.startswith("# "):
        out.append(f"<h1>{inline(ln[2:])}</h1>")
    elif ln.startswith("## "):
        out.append(f"<h2>{inline(ln[3:])}</h2>")
    elif ln.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            rows.append([c.strip() for c in lines[i].strip("|").split("|")])
            i += 1
        head, body = rows[0], [r for r in rows[2:]]
        out.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>"
                   + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
                   + "</table>")
        continue
    elif ln.startswith("- "):
        items = []
        while i < len(lines) and lines[i].startswith("- "):
            items.append(lines[i][2:])
            i += 1
        out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
        continue
    elif re.match(r"\d+\. ", ln):
        items = []
        while i < len(lines) and re.match(r"\d+\. ", lines[i]):
            items.append(re.sub(r"^\d+\. ", "", lines[i]))
            i += 1
        out.append("<ol>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ol>")
        continue
    else:
        out.append(f"<p>{inline(ln)}</p>")
    i += 1

css = """
@page { size: A4; margin: 11mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 8.3pt; line-height: 1.32; color: #111; }
h1 { font-size: 12.5pt; margin: 0 0 3px; }
h2 { font-size: 9.6pt; margin: 7px 0 2px; border-bottom: 1px solid #ccc; }
p { margin: 2px 0 3px; }
ol, ul { margin: 2px 0; padding-left: 16px; } li { margin-bottom: 2px; }
table { border-collapse: collapse; margin: 3px 0; }
th, td { border: 1px solid #bbb; padding: 1px 6px; text-align: left; }
th { background: #eee; }
"""
open(dst, "w", encoding="utf-8").write(
    f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{css}</style></head><body>"
    + "\n".join(out) + "</body></html>")
