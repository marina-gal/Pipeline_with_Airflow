#!/usr/bin/env python3
"""Exploratory analysis for a source Excel file (no transformations).

This script reports:
- Sheet names
- Row/column counts per sheet
- Column names per sheet
- Columns with missing values per sheet
- Unique values for the `currency` column (if present)

Usage:
  python automation/excel_exploratory_analysis.py
  python automation/excel_exploratory_analysis.py --input /ruta/a/archivo.xlsx
"""

from __future__ import annotations

import argparse
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Explore an Excel file before building transformation rules"
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("test_transform_pipeline.xlsx"),
        help="Path to .xlsx input file (default: test_transform_pipeline.xlsx)",
    )
    return parser.parse_args()



def main() -> None:
    args = parse_args()

    import pandas as pd

    if not args.input.exists():
        raise FileNotFoundError(f"Input file not found: {args.input}")

    xls = pd.ExcelFile(args.input)

    print("=== EXPLORATORY ANALYSIS (NO TRANSFORMS) ===")
    print(f"Input file: {args.input}")
    print("\n[1] Sheet names")
    for idx, sheet_name in enumerate(xls.sheet_names, start=1):
        print(f"  {idx}. {sheet_name}")

    print("\n[2] Sheet-level profiling")
    for sheet_name in xls.sheet_names:
        df = xls.parse(sheet_name)

        print("\n----------------------------------------")
        print(f"Sheet: {sheet_name}")
        print(f"Rows: {len(df)}")
        print(f"Columns: {len(df.columns)}")

        print("\nColumns:")
        for col in df.columns:
            print(f"  - {col}")

        missing_counts = df.isna().sum()
        missing_counts = missing_counts[missing_counts > 0].sort_values(ascending=False)

        print("\nColumns with missing values:")
        if missing_counts.empty:
            print("  - None")
        else:
            for col_name, missing_count in missing_counts.items():
                pct = (missing_count / len(df) * 100) if len(df) else 0
                print(f"  - {col_name}: {missing_count} missing ({pct:.2f}%)")

        print("\nUnique values in `currency` column:")
        if "currency" not in df.columns:
            print("  - Column `currency` not found in this sheet")
        else:
            unique_values = (
                df["currency"].dropna().astype(str).str.strip().replace("", pd.NA).dropna().unique()
            )
            if len(unique_values) == 0:
                print("  - No non-empty values")
            else:
                for value in sorted(unique_values):
                    print(f"  - {value}")


if __name__ == "__main__":
    main()
