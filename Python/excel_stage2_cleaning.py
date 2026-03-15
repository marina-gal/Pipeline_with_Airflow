#!/usr/bin/env python3
"""Stage 2 cleaning (rebuilt from zero) using pandas + openpyxl.

What this script does:
- Uppercase column names and text data.
- Detect blank cells (NaN/empty/whitespace) and mark them with red background in output Excel.
- Remove duplicated rows.
- Fill missing/blank `currency` with `EURO`.
- Fill missing/blank `c` with the mean of a configured source column (default: `currency`).
- Fill missing/blank `country` with `CHINA`.
- Apply basic dtype casting rules from config.

Usage:
  python automation/excel_stage2_cleaning.py --config automation/stage2_cleaning_config.example.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage 2 cleaning with JSON config")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("automation/stage2_cleaning_config.example.json"),
        help="Path to stage2 cleaning JSON config",
    )
    return parser.parse_args()


def normalize_col_name(col: object) -> str:
    return str(col).strip().upper().replace(" ", "_")


def blank_mask(series):
    as_text = series.astype("string")
    return series.isna() | as_text.str.strip().eq("")


def uppercase_text_values(df):
    out = df.copy()
    object_like = out.select_dtypes(include=["object", "string"]).columns
    for col in object_like:
        out[col] = out[col].astype("string").str.upper()
    return out


def safe_read_excel(path: Path, sheet_name: Any):
    import pandas as pd

    try:
        return pd.read_excel(path, sheet_name=sheet_name)
    except Exception as exc:  # friendly message for VSCode get_handle/openpyxl issues
        raise RuntimeError(
            "No se pudo leer el Excel. Verifica ruta, hoja y dependencias (pandas/openpyxl). "
            f"Detalle: {exc}"
        ) from exc


def cast_dtypes(df, dtype_rules: dict[str, str]) -> tuple[Any, dict[str, str]]:
    import pandas as pd

    out = df.copy()
    report: dict[str, str] = {}

    for raw_col, target_dtype in dtype_rules.items():
        col = normalize_col_name(raw_col)
        if col not in out.columns:
            report[col] = "SKIPPED (column not found)"
            continue

        try:
            if target_dtype.lower() in {"int", "int64", "integer"}:
                out[col] = pd.to_numeric(out[col], errors="coerce").astype("Int64")
            elif target_dtype.lower() in {"float", "float64", "double"}:
                out[col] = pd.to_numeric(out[col], errors="coerce")
            elif target_dtype.lower() in {"string", "str", "text"}:
                out[col] = out[col].astype("string")
            elif target_dtype.lower() in {"date", "datetime"}:
                out[col] = pd.to_datetime(out[col], errors="coerce")
            else:
                report[col] = f"SKIPPED (unsupported dtype: {target_dtype})"
                continue
            report[col] = f"OK ({target_dtype})"
        except Exception as exc:
            report[col] = f"ERROR ({exc})"

    return out, report


def fill_column_with_mean(df, target_col: str, mean_source_col: str) -> tuple[Any, int, float]:
    import pandas as pd

    out = df.copy()
    target = normalize_col_name(target_col)
    source = normalize_col_name(mean_source_col)

    if target not in out.columns:
        return out, 0, float("nan")

    # Attempt to compute mean from source column. If not numeric, fallback to target column numeric view.
    source_numeric = None
    if source in out.columns:
        source_numeric = pd.to_numeric(out[source], errors="coerce")

    if source_numeric is None or source_numeric.dropna().empty:
        source_numeric = pd.to_numeric(out[target], errors="coerce")

    mean_value = float(source_numeric.mean()) if not source_numeric.dropna().empty else 0.0

    target_blank = blank_mask(out[target])
    changed = int(target_blank.sum())
    out.loc[target_blank, target] = mean_value
    return out, changed, mean_value


def apply_red_fill_to_blank_cells(path: Path, sheet_name: str, blank_positions: list[tuple[int, int]]) -> None:
    from openpyxl import load_workbook
    from openpyxl.styles import PatternFill

    wb = load_workbook(path)
    ws = wb[sheet_name]
    red_fill = PatternFill(fill_type="solid", start_color="FFFF0000", end_color="FFFF0000")

    # pandas to_excel writes header on row=1, so dataframe row 0 starts at excel row 2.
    for r, c in blank_positions:
        ws.cell(row=r + 2, column=c + 1).fill = red_fill

    wb.save(path)


def main() -> None:
    args = parse_args()

    import pandas as pd
    config = json.loads(args.config.read_text(encoding="utf-8"))

    input_cfg = config.get("input", {})
    rules = config.get("custom_rules", {})
    output_cfg = config.get("output", {})

    input_path = Path(input_cfg.get("excel_path", "test_transform_pipeline.xlsx"))
    sheet_name = input_cfg.get("sheet_name", 0)
    output_path = Path(output_cfg.get("cleaned_excel_path", "output/test_transform_pipeline_cleaned.xlsx"))

    df = safe_read_excel(input_path, sheet_name)
    original_rows = len(df)

    # Track blank cells BEFORE replacements to paint them red in output file.
    blanks_initial = df.apply(blank_mask)
    blank_positions = [(int(r), int(c)) for r, c in zip(*blanks_initial.to_numpy().nonzero())]

    # 1) Uppercase columns + text data.
    df.columns = [normalize_col_name(c) for c in df.columns]
    df = uppercase_text_values(df)

    # 2) Remove duplicates.
    rows_before_dedup = len(df)
    df = df.drop_duplicates().copy()
    duplicates_removed = rows_before_dedup - len(df)

    # 3) currency missing/blank -> EURO.
    currency_col = normalize_col_name(rules.get("currency_column", "currency"))
    currency_fill = str(rules.get("currency_fill_value", "EURO")).upper()
    currency_changed = 0
    if currency_col in df.columns:
        mask = blank_mask(df[currency_col])
        currency_changed = int(mask.sum())
        df.loc[mask, currency_col] = currency_fill

    # 4) column C blank -> mean of configured source column (default: currency).
    c_col = rules.get("special_fill_column", "c")
    mean_source_col = rules.get("special_fill_source_column", "currency")
    df, c_changed, used_mean = fill_column_with_mean(df, c_col, mean_source_col)

    # 5) country missing -> CHINA.
    country_col = normalize_col_name(rules.get("country_column", "country"))
    country_fill = str(rules.get("country_fill_value", "CHINA")).upper()
    country_changed = 0
    if country_col in df.columns:
        mask = blank_mask(df[country_col])
        country_changed = int(mask.sum())
        df.loc[mask, country_col] = country_fill

    # 6) Basic dtype enforcement.
    dtype_rules = rules.get("dtype_rules", {})
    df, dtype_report = cast_dtypes(df, dtype_rules)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet_output = str(sheet_name) if isinstance(sheet_name, str) else "Sheet1"
    df.to_excel(output_path, index=False, sheet_name=sheet_output)

    # Paint original blanks in red in the output workbook.
    apply_red_fill_to_blank_cells(output_path, sheet_output, blank_positions)

    print("=== STAGE 2 CLEANING (FROM ZERO) ===")
    print(f"Input: {input_path}")
    print(f"Output: {output_path}")
    print(f"Rows before: {original_rows} | Rows after dedup: {len(df)}")
    print("\nSummary:")
    print(f"- Blank cells detected initially (painted red): {len(blank_positions)}")
    print(f"- Duplicates removed: {duplicates_removed}")
    print(f"- Currency blanks -> {currency_fill}: {currency_changed}")
    print(f"- Blank {normalize_col_name(c_col)} -> mean({normalize_col_name(mean_source_col)}): {c_changed} (mean={used_mean})")
    print(f"- Country blanks -> {country_fill}: {country_changed}")

    if dtype_rules:
        print("\nDtype casting report:")
        for col, status in dtype_report.items():
            print(f"- {col}: {status}")


if __name__ == "__main__":
    main()