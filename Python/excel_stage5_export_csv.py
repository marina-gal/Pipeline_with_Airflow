#!/usr/bin/env python3
"""Stage 5: final CSV export from prepared files.

Reads prepared files from A/B/C folders and exports CSVs split by configured columns.
UNKNOWN is intentionally skipped for manual review.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage 5 final CSV export")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("automation/pipeline_config.example.json"),
        help="Path to config JSON (uses csv_exports section)",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("output"),
        help="Root output folder containing A/B/C prepared files",
    )
    return parser.parse_args()



def normalize_col_name(col: object) -> str:
    return str(col).strip().upper().replace(" ", "_")



def sanitize_filename(text: str) -> str:
    cleaned = text.strip().replace(" ", "_")
    return re.sub(r"[^A-Za-z0-9._-]", "", cleaned)



def read_excel_safe(path: Path):
    import pandas as pd

    try:
        return pd.read_excel(path)
    except Exception as exc:
        raise RuntimeError(f"No se pudo leer {path}. Detalle: {exc}") from exc



def build_csv_name(template: str, mapping: dict[str, str], remove_spaces: bool) -> str:
    name = template.format(**mapping)
    if remove_spaces:
        name = name.replace(" ", "")
    name = sanitize_filename(name)
    if not name.lower().endswith(".csv"):
        name = f"{name}.csv"
    return name



def export_file_by_groups(prepared_file: Path, folder_key: str, csv_cfg: dict, output_root: Path) -> None:
    if not prepared_file.exists():
        print(f"\n[{folder_key}] SKIPPED: prepared file not found -> {prepared_file}")
        return

    df = read_excel_safe(prepared_file)
    df.columns = [normalize_col_name(c) for c in df.columns]

    split_cols = csv_cfg.get("split_by_columns", ["country", "status"])
    split_cols = [normalize_col_name(c) for c in split_cols]

    for col in split_cols:
        if col not in df.columns:
            raise ValueError(f"[{folder_key}] split column not found in prepared file: {col}")

    template = csv_cfg.get("file_name_template", "{folder}_{country}_{status}.csv")
    remove_spaces = bool(csv_cfg.get("remove_spaces_in_names", True))

    out_dir = output_root / folder_key / "csv"
    out_dir.mkdir(parents=True, exist_ok=True)

    groups = list(df.groupby(split_cols, dropna=False))
    exported_count = 0
    exported_rows_total = 0
    paths: list[Path] = []

    for key_values, chunk in groups:
        if not isinstance(key_values, tuple):
            key_values = (key_values,)

        mapping = {k.lower(): str(v) for k, v in zip(split_cols, key_values)}
        mapping["folder"] = folder_key

        # Also expose uppercase keys in case user template uses uppercase placeholders.
        mapping.update({k.upper(): v for k, v in mapping.items()})

        file_name = build_csv_name(template, mapping, remove_spaces)
        out_file = out_dir / file_name

        chunk.to_csv(out_file, index=False)
        exported_count += 1
        exported_rows_total += len(chunk)
        paths.append(out_file)

    # Final row-sum validation for this prepared file.
    input_rows = len(df)
    sum_ok = exported_rows_total == input_rows

    print(f"\n[{folder_key}] CSV Export Summary")
    print(f"- Prepared file read: {prepared_file}")
    print(f"- Split columns used: {split_cols}")
    print(f"- Groups detected: {len(groups)}")
    print(f"- CSVs created: {exported_count}")
    print(f"- Output folder: {out_dir}")
    print(f"- Rows in prepared: {input_rows}")
    print(f"- Sum rows exported in CSVs: {exported_rows_total}")
    print(f"- Row-sum validation OK: {sum_ok}")
    print("- Output files:")
    for path in paths:
        print(f"  - {path}")



def main() -> None:
    args = parse_args()

    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    csv_cfg = cfg.get("csv_exports", {})

    file_map = {
        "A": args.output_root / "A" / "A_prepared.xlsx",
        "B": args.output_root / "B" / "B_prepared.xlsx",
        "C": args.output_root / "C" / "C_prepared.xlsx",
    }

    print("=== STAGE 5: FINAL CSV EXPORT ===")
    print(f"Using config: {args.config}")
    print(f"Using output root: {args.output_root}")

    for folder_key, prepared_file in file_map.items():
        export_file_by_groups(prepared_file, folder_key, csv_cfg, args.output_root)

    print("\n[UNKNOWN] Manual review")
    print("- UNKNOWN is intentionally not exported to CSV in Stage 5.")
    print(f"- Review file (if exists): {args.output_root / 'UNKNOWN' / 'UNKNOWN_review.xlsx'}")


if __name__ == "__main__":
    main()
