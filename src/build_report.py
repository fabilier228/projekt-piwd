"""Sklada report/report.md w samodzielny report/report.html: python src/build_report.py

Znaczniki w tekscie: {{num:klucz}} - liczba z report/key_numbers.json,
{{table:nazwa}} lub {{table:nazwa:kol1,kol2}} - tabela z report/tables/nazwa.csv.
Obrazki z report/img/ sa wbudowywane (base64), wiec wynik to jeden plik.
"""
import base64
import json
import re
from pathlib import Path

import markdown
import pandas as pd

REPORT_DIR = Path(__file__).resolve().parent.parent / "report"
CSS = """body{font:15px/1.5 system-ui,sans-serif;max-width:900px;margin:2em auto;padding:0 1em;color:#191919}
h1{font-size:1.6em}h2{margin-top:1.8em;border-bottom:1px solid #ddd}img{max-width:100%}
table{border-collapse:collapse;margin:1em 0;font-size:.85em}th,td{border:1px solid #ddd;padding:3px 8px;text-align:right}
th{background:#f3f3f3}td:first-child,th:first-child{text-align:left}
pre{background:#f6f6f6;padding:.6em;overflow-x:auto;font-size:.85em}code{font-size:.9em}
em.cap{display:block;color:#666;font-size:.85em;margin-bottom:1em}"""


def fmt(v):
    if pd.isna(v):
        return ""
    a = abs(v)
    s = f"{v:,.0f}" if a >= 1000 else f"{v:.1f}" if a >= 10 else f"{v:.2f}" if a >= 1 else f"{v:.3g}"
    return s.replace(",", " ")


def table_html(name, cols):
    df = pd.read_csv(REPORT_DIR / "tables" / f"{name}.csv")
    if cols:
        df = df[cols.split(",")]
    return "\n" + df.to_html(index=False, float_format=fmt, na_rep="", border=0) + "\n"


def build():
    text = (REPORT_DIR / "report.md").read_text(encoding="utf-8")
    nums = json.loads((REPORT_DIR / "key_numbers.json").read_text(encoding="utf-8"))
    text = re.sub(r"\{\{num:(\w+)\}\}", lambda m: str(nums[m[1]]), text)
    text = re.sub(r"\{\{table:(\w+)(?::([^}]+))?\}\}", lambda m: table_html(m[1], m[2]), text)
    body = markdown.markdown(text, extensions=["tables", "fenced_code"])
    body = re.sub(r'src="img/([^"]+)"', lambda m: 'src="data:image/png;base64,' + base64.b64encode(
        (REPORT_DIR / "img" / m[1]).read_bytes()).decode() + '"', body)
    html = f'<!DOCTYPE html>\n<html lang="pl"><head><meta charset="utf-8"><title>Bustabit – raport</title>' \
           f"<style>{CSS}</style></head><body>\n{body}\n</body></html>"
    (REPORT_DIR / "report.html").write_text(html, encoding="utf-8")
    print(f"zapisano {REPORT_DIR / 'report.html'}")


if __name__ == "__main__":
    build()
