"""
Rewrites ROW 1 (series descriptions) of the Bloomberg workbook from input/series_dictionary.csv.

Only the row-1 cells of columns whose row-2 ticker is in the dictionary are changed. The edit is
made directly in the sheet XML, so everything else in the file (data, tickers, styles, the
Bloomberg add-in pane) is left byte-for-byte untouched. A timestamped backup is written to
../old/ before any change.

Label written in row 1:  "<name> [<family>, <unit>(, <GICS sector>)]" + " (TO CONFIRM)" if needed

    python scripts/update_excel_labels.py                      # ../Data Dashboard.xlsx
    python scripts/update_excel_labels.py "path/to/export.xlsx"
"""

from __future__ import annotations

import csv
import datetime as dt
import re
import shutil
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import openpyxl
from openpyxl.utils import column_index_from_string, get_column_letter

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_XLSX = ROOT.parent / "Data Dashboard.xlsx"
DICTIONARY = ROOT / "input" / "series_dictionary.csv"


def label(row: dict) -> str:
    parts = [row["family"], row["unit"]] + ([row["sector"]] if row["sector"] else [])
    text = f"{row['name']} [{', '.join(parts)}]"
    return text + (" (TO CONFIRM)" if row["status"] == "to confirm" else "")


def sheet_files(z: zipfile.ZipFile) -> dict[str, str]:
    """Sheet name -> path of its XML part inside the xlsx."""
    wb = z.read("xl/workbook.xml").decode("utf-8")
    rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8")
    targets = dict(re.findall(r'<Relationship[^>]*Id="([^"]+)"[^>]*Target="([^"]+)"', rels))
    targets.update({k: v for v, k in re.findall(r'<Relationship[^>]*Target="([^"]+)"[^>]*Id="([^"]+)"', rels)})
    out = {}
    for name, rid in re.findall(r'<sheet[^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', wb):
        t = targets[rid].lstrip("/")
        out[name.replace("&amp;", "&")] = t if t.startswith("xl/") else "xl/" + t
    return out


def rewrite_row1(xml: str, labels_by_col: dict[str, str]) -> tuple[str, int]:
    m = re.search(r'<row[^>]*\br="1"[^>]*>.*?</row>', xml, flags=re.S)
    if not m:
        return xml, 0
    row = m.group(0)
    count = 0

    def repl(c: re.Match) -> str:
        nonlocal count
        ref = c.group(1)
        col = re.match(r"[A-Z]+", ref).group(0)
        if col not in labels_by_col:
            return c.group(0)
        style = re.search(r'\bs="(\d+)"', c.group(0))
        s_attr = f' s="{style.group(1)}"' if style else ""
        count += 1
        return f'<c r="{ref}"{s_attr} t="inlineStr"><is><t>{escape(labels_by_col[col])}</t></is></c>'

    new_row = re.sub(r'<c r="([A-Z]+1)"(?:[^>]*/>|[^>]*>.*?</c>)', repl, row, flags=re.S)

    # Row-1 cells that did not exist at all (empty description) are created, in column order.
    present = set(re.findall(r'<c r="([A-Z]+)1"', new_row))
    missing = [c for c in labels_by_col if c not in present]
    if missing:
        open_tag = re.match(r"<row[^>]*>", new_row).group(0)
        cells = re.findall(r'<c r="[A-Z]+1"(?:[^>]*/>|[^>]*>.*?</c>)', new_row, flags=re.S)
        cells += [f'<c r="{c}1" t="inlineStr"><is><t>{escape(labels_by_col[c])}</t></is></c>' for c in missing]
        cells.sort(key=lambda x: column_index_from_string(re.match(r'<c r="([A-Z]+)', x).group(1)))
        new_row = open_tag + "".join(cells) + "</row>"
        count += len(missing)
    return xml[: m.start()] + new_row + xml[m.end():], count


def main(xlsx: Path) -> None:
    with open(DICTIONARY, newline="", encoding="utf-8") as f:
        entries = {(r["sheet"], r["ticker"]): r for r in csv.DictReader(f)}

    backup_dir = xlsx.parent / "old"
    backup_dir.mkdir(exist_ok=True)
    backup = backup_dir / f"{xlsx.stem}_backup_{dt.datetime.now():%Y%m%d_%H%M%S}.xlsx"
    shutil.copy2(xlsx, backup)
    print(f"Backup -> {backup}")

    # Column letter -> new label, per sheet, from the row-2 tickers.
    wb = openpyxl.load_workbook(xlsx, read_only=True)
    plan: dict[str, dict[str, str]] = {}
    for ws in wb.worksheets:
        tickers = next(ws.iter_rows(min_row=2, max_row=2, values_only=True))
        plan[ws.title] = {get_column_letter(j + 1): label(entries[(ws.title, t)])
                          for j, t in enumerate(tickers) if (ws.title, t) in entries}
    wb.close()

    tmp = xlsx.with_suffix(".tmp.xlsx")
    with zipfile.ZipFile(xlsx) as zin, zipfile.ZipFile(tmp, "w") as zout:
        parts = sheet_files(zin)
        targets = {parts[name]: name for name in plan if name in parts}
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename in targets:
                name = targets[item.filename]
                xml, n = rewrite_row1(data.decode("utf-8"), plan[name])
                data = xml.encode("utf-8")
                print(f"{name:<14} {n} row-1 labels rewritten")
            zout.writestr(item, data)
    tmp.replace(xlsx)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_XLSX)
