#!/usr/bin/env python3
"""Stage 3: post-clean validation + split by category.

This script reads the cleaned Excel file from Stage 2, validates category quality,
and splits rows into A/B/C/UNKNOWN output folders.

Usage:
  python automation/excel_stage3_validate_and_split.py
  python automation/excel_stage3_validate_and_split.py --input output/test_transform_pipeline_cleaned.xlsx
"""

from __future__ import annotations

import argparse
from pathlib import Path

EXPECTED_CATEGORIES = {"A", "B", "C"}
DEFAULT_KEY_COLUMNS = ["CATEGORY", "COUNTRY", "CURRENCY"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage 3 validation and split by category")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("output/test_transform_pipeline_cleaned.xlsx"),
        help="Path to cleaned Excel file from Stage 2",
    )
    parser.add_argument(
        "--sheet",
        default=0,
        help="Sheet name or index to read (default: 0)",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("output"),
        help="Root output folder (A/B/C/UNKNOWN subfolders will be created)",
    )
    parser.add_argument(
        "--key-columns",
        nargs="*",
        default=DEFAULT_KEY_COLUMNS,
        help="Columns checked for remaining missing values",
    )
    return parser.parse_args()


def normalize_col_name(col: object) -> str:
    return str(col).strip().upper().replace(" ", "_")


def blank_mask(series):
    as_text = series.astype("string")
    return series.isna() | as_text.str.strip().eq("")


def read_excel_safe(path: Path, sheet):
    import pandas as pd

    try:
        return pd.read_excel(path, sheet_name=sheet)
    except Exception as exc:
        raise RuntimeError(
            "No se pudo leer el Excel limpio. Verifica ruta, hoja y dependencias (pandas/openpyxl). "
            f"Detalle: {exc}"
        ) from exc


def ensure_output_dirs(root: Path) -> dict[str, Path]:
    mapping = {
        "A": root / "A",
        "B": root / "B",
        "C": root / "C",
        "UNKNOWN": root / "UNKNOWN",
    }
    for folder in mapping.values():
        folder.mkdir(parents=True, exist_ok=True)
    return mapping


def save_group(df, output_file: Path) -> None:
    # Keep a single file per group in this stage (no multi-CSV split yet).
    df.to_excel(output_file, index=False)


def main() -> None:
    args = parse_args()

    sheet = int(args.sheet) if str(args.sheet).isdigit() else args.sheet
    df = read_excel_safe(args.input, sheet)

    # Normalize columns to avoid casing/spacing mismatches.
    df.columns = [normalize_col_name(c) for c in df.columns]

    category_col = "CATEGORY"
    if category_col not in df.columns:
        raise ValueError("La columna CATEGORY no existe en el archivo limpio.")

    # Normalize category values to uppercase strings for robust split.
    df[category_col] = df[category_col].astype("string").str.strip().str.upper()

    total_rows = len(df)

    # --- Validation block (before split) ---
    unique_categories = sorted([str(v) for v in df[category_col].dropna().unique()])
    counts_by_category = df[category_col].value_counts(dropna=False)

    unexpected_mask = ~df[category_col].isin(EXPECTED_CATEGORIES)
    unexpected_values = sorted([str(v) for v in df.loc[unexpected_mask, category_col].dropna().unique()])

    # Remaining missing values in key columns.
    key_columns = [normalize_col_name(c) for c in args.key_columns]
    missing_report: dict[str, int] = {}
    for col in key_columns:
        if col in df.columns:
            missing_report[col] = int(blank_mask(df[col]).sum())
        else:
            missing_report[col] = -1  # marker: column not found

    # --- Split block ---
    output_dirs = ensure_output_dirs(args.output_root)

    group_a = df[df[category_col] == "A"].copy()
    group_b = df[df[category_col] == "B"].copy()
    group_c = df[df[category_col] == "C"].copy()
    group_unknown = df[~df[category_col].isin(EXPECTED_CATEGORIES)].copy()

    save_group(group_a, output_dirs["A"] / "group_A.xlsx")
    save_group(group_b, output_dirs["B"] / "group_B.xlsx")
    save_group(group_c, output_dirs["C"] / "group_C.xlsx")
    save_group(group_unknown, output_dirs["UNKNOWN"] / "group_UNKNOWN.xlsx")

    a_rows = len(group_a)
    b_rows = len(group_b)
    c_rows = len(group_c)
    unknown_rows = len(group_unknown)
    split_sum = a_rows + b_rows + c_rows + unknown_rows

    # --- Console summary (explicit and step-by-step) ---
    print("=== STAGE 3: VALIDATION + SPLIT BY CATEGORY ===")

    # 1) input file path
    print(f"1) Input file path: {args.input}")

    # 2) sheet used
    print(f"2) Sheet used: {sheet}")

    # 3) total rows read
    print(f"3) Total rows read: {total_rows}")

    # 4) unique category values
    print(f"4) Unique values in CATEGORY: {unique_categories}")

    # Keep existing validation details (extra visibility)
    print("\nValidation details:")
    print("- Rows per CATEGORY:")
    for cat, count in counts_by_category.items():
        print(f"  - {cat}: {int(count)}")
    print(f"- Unexpected categories (outside A/B/C): {unexpected_values}")
    print("- Remaining missing values in key columns:")
    for col, missing_count in missing_report.items():
        if missing_count == -1:
            print(f"  - {col}: COLUMN NOT FOUND")
        else:
            print(f"  - {col}: {missing_count}")

    # 5) rows sent to A/B/C/UNKNOWN
    print("\n5) Rows sent per output group:")
    print(f"- A: {a_rows}")
    print(f"- B: {b_rows}")
    print(f"- C: {c_rows}")
    print(f"- UNKNOWN: {unknown_rows}")

    # 6) confirmation of folders created
    print("\n6) Output folders ensured:")
    print(f"- {output_dirs['A']}")
    print(f"- {output_dirs['B']}")
    print(f"- {output_dirs['C']}")
    print(f"- {output_dirs['UNKNOWN']}")

    # 7) confirmation of files saved
    out_a = output_dirs["A"] / "group_A.xlsx"
    out_b = output_dirs["B"] / "group_B.xlsx"
    out_c = output_dirs["C"] / "group_C.xlsx"
    out_u = output_dirs["UNKNOWN"] / "group_UNKNOWN.xlsx"
    print("\n7) Output files saved:")
    print(f"- {out_a} (exists={out_a.exists()})")
    print(f"- {out_b} (exists={out_b.exists()})")
    print(f"- {out_c} (exists={out_c.exists()})")
    print(f"- {out_u} (exists={out_u.exists()})")

    # 8) final validation split sum == input
    print("\n8) Final validation:")
    print(f"- Sum after split: {split_sum}")
    print(f"- Input rows: {total_rows}")
    print(f"- Sum matches input: {split_sum == total_rows}")


if __name__ == "__main__":
    main()
