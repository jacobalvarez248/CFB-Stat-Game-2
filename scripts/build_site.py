"""Render the standalone site from the Excel snapshot. Never modify the source workbook."""
import argparse
import datetime
import json
import math
import re
from pathlib import Path
from urllib.parse import quote
from openpyxl import load_workbook
from recap_gallery import render_gallery

ROOT = Path(__file__).resolve().parents[1]
FIELDS = [
    "Player", "Week", "Role", "Pick", "Team", "Opponent", "Score",
    "Passing Yards", "Rushing Yards", "Receiving Yards",
    "Passing TDs", "Rushing TDs", "Receiving TDs", "Other TD's",
    "Tackles", "Interceptions", "Fumbles Recovered",
]
ROLES = {"Passing", "Rushing", "Receiving", "Defensive"}
WEEKS = {f"Week {i}" for i in range(1,17)} | {"Bowls"}
REPO = "jacobalvarez248/CFB-Stat-Game-2"

def clean(v):
    return v.strip() if isinstance(v, str) else v

def numeric(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)

def load_data(path):
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        raw = list(wb["Info"].values)
        index = {name: i for i,name in enumerate(raw[1]) if name is not None}
        # Excel's row 2 is the source column header.
        missing = set(FIELDS)-set(index)
        if missing:
            raise ValueError(f"Info is missing required columns: {sorted(missing)}")
        rows, pending = [], 0
        for row in raw[2:]:
            if not row[index["Player"]] or not row[index["Week"]] or not row[index["Role"]]:
                continue
            r = [clean(row[index[name]]) for name in FIELDS]
            if r[1] not in WEEKS or r[2] not in ROLES:
                raise ValueError(f"Unexpected week or role: {r[:3]}")
            if not numeric(r[6]):
                pending += 1
                continue
            rows.append(r)
        if not rows:
            raise ValueError("No scored selections found")
        past = [list(r[:4]) for r in list(wb["Past Winners"].values)[2:] if numeric(r[0]) and numeric(r[1]) and r[2] and numeric(r[3])]
        logos = {}
        for r in list(wb["Logos"].values)[2:]:
            if r[0] and isinstance(r[1],str) and r[1].startswith(("http://", "https://")):
                logos[str(r[0]).strip()] = r[1].replace("http://","https://",1)
        # Recaps belong to the copied repository, not the original.
        recaps = []
        for path in (ROOT/"assets"/"recaps").glob("*.pdf"):
            m = re.match(r"^(Week \d+|Bowls)\b",path.name,re.I)
            if m:
                week = m.group(1).title()
                if week in WEEKS:
                    recaps.append({"week":week,"url":f"https://raw.githubusercontent.com/{REPO}/main/assets/recaps/{quote(path.name)}"})
        # For a local preview without the PDF bytes, use its verified manifest.
        if not recaps and (ROOT/"site"/"recaps.json").exists():
            recaps = json.loads((ROOT/"site"/"recaps.json").read_text())
        return {"fields":FIELDS,"rows":rows,"past":past,"logos":logos,"recaps":recaps,"pending":pending}
    finally:
        wb.close()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="docs", help="Output directory")
    args = parser.parse_args()
    data = load_data(ROOT/"Stat Upload.xlsx")
    template = (ROOT/"site"/"index.template.html").read_text(encoding="utf-8")
    if template.count("__STAT_GAME_DATA__") != 1:
        raise ValueError("Expected exactly one data placeholder")
    output = ROOT/args.output
    output.mkdir(parents=True,exist_ok=True)
    data["headerPhotos"] = []
    data["gallery"] = render_gallery(ROOT/"assets"/"recaps", output, REPO, data["headerPhotos"])
    print(f"Extracted {len(data['headerPhotos'])} individual masthead photos.")
    print(f"Rendered {len(data['gallery'])} collage pages.")
    text = json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace("</","<\\/")
    (output/"index.html").write_text(template.replace("__STAT_GAME_DATA__",text),encoding="utf-8")
    (output/".nojekyll").touch()
    print(f"Rendered {len(data['rows'])} scored selections, {len(set(r[0] for r in data['rows']))} contestants, {len(data['recaps'])} recaps; {data['pending']} pending scores.")
if __name__=="__main__":
    main()
