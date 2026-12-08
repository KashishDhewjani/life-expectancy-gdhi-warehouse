"""Clean ONS GDHI per head data (Table 3) from the 12 regional Excel files.

Input : data/raw/gdhi/*.xlsx  (wide format: one column per year)
Output: data/clean/gdhi_per_head_long.csv (long format: one row per area per year)
"""
import glob
import os
import re

import pandas as pd

RAW_DIR = "data/raw/gdhi"
OUT_FILE = "data/clean/gdhi_per_head_long.csv"
CODE_PATTERN = r"^[ENSW]\d{8}$"


def read_table3(path):
    xls = pd.ExcelFile(path)
    sheet = None
    for name in xls.sheet_names:
        if re.fullmatch(r"table\s*3", name.strip().lower()):
            sheet = name
            break
    if sheet is None:
        raise ValueError(f"No 'Table 3' sheet in {path}. Sheets: {xls.sheet_names}")

    raw = pd.read_excel(xls, sheet_name=sheet, header=None)

    header_row = None
    for i in range(min(len(raw), 15)):
        values = raw.iloc[i].astype(str).str.strip().str.lower().tolist()
        if "lad code" in values:
            header_row = i
            break
    if header_row is None:
        raise ValueError(f"Could not find header row in {path}")

    df = raw.iloc[header_row + 1:].copy()
    df.columns = [str(c).strip().lower() for c in raw.iloc[header_row]]
    df = df.rename(columns={
        "lad code": "area_code",
        "region name": "area_name",
        "region": "itl1_region",
    })

    df = df[df["area_code"].astype(str).str.match(CODE_PATTERN)]

    year_cols = [c for c in df.columns if re.fullmatch(r"\d{4}(\.0)?", c)]
    long = df.melt(
        id_vars=["itl1_region", "area_code", "area_name"],
        value_vars=year_cols,
        var_name="year",
        value_name="gdhi_per_head",
    )
    long["year"] = long["year"].astype(float).astype(int)
    long["gdhi_per_head"] = pd.to_numeric(long["gdhi_per_head"], errors="coerce")
    return long


def main():
    files = sorted(
        f for f in glob.glob(os.path.join(RAW_DIR, "*.xlsx"))
        if not os.path.basename(f).startswith("~$")
    )
    print(f"Found {len(files)} files")

    frames = []
    for f in files:
        part = read_table3(f)
        print(f"  {os.path.basename(f)}: {part['area_code'].nunique()} areas")
        frames.append(part)

    gdhi = pd.concat(frames, ignore_index=True)
    gdhi = gdhi.sort_values(["area_code", "year"]).reset_index(drop=True)

    os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
    gdhi.to_csv(OUT_FILE, index=False)

    print("\nDone. Summary:")
    print(f"  Rows: {len(gdhi)}")
    print(f"  Local authorities: {gdhi['area_code'].nunique()}")
    print(f"  Years: {gdhi['year'].min()} to {gdhi['year'].max()}")
    print(f"  Missing GDHI values: {gdhi['gdhi_per_head'].isna().sum()}")
    print(f"  Repeated area-year keys: {gdhi.duplicated(['area_code', 'year']).sum()}")
    print(f"  Saved to {OUT_FILE}")


if __name__ == "__main__":
    main()