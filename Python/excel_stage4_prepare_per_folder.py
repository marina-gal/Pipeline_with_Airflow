#!/usr/bin/env python3
"""Stage 4: folder-specific transforms after Stage 3 split.

Reads:
- output/A/group_A.xlsx
- output/B/group_B.xlsx
- output/C/group_C.xlsx
- output/UNKNOWN/group_UNKNOWN.xlsx

Applies configurable per-folder transforms and saves prepared files.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


DEFAULT_ALLOWED_CURRENCIES = [
    "BTC",
    "EUR",
    "USD",
    "EURO",
    "CHF",
    "PESO",
    "JPY",
    "US DOLLAR",
    "AUDD",
    "GBP",
]



def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage 4 per-folder transforms")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("automation/pipeline_config.example.json"),
        help="Path to config JSON (uses per_folder_transforms)",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("output"),
        help="Root output folder containing A/B/C/UNKNOWN",
    )
    return parser.parse_args()



def normalize_col_name(col: object) -> str:
    return str(col).strip().upper().replace(" ", "_")



def blank_mask(series):
    as_text = series.astype("string")
    return series.isna() | as_text.str.strip().eq("")



def metric_columns_1_to_30(columns: list[str]) -> list[str]:
    wanted = {f"METRIC_{i}" for i in range(1, 31)}
    return [c for c in columns if c in wanted]



def read_excel_safe(path: Path):
    import pandas as pd

    try:
        return pd.read_excel(path)
    except Exception as exc:
        raise RuntimeError(f"No se pudo leer {path}. Detalle: {exc}") from exc



def sanitize_currency_for_folder(df, folder_key: str, allowed: set[str]) -> tuple[object, int]:
    out = df.copy()
    if folder_key not in {"A", "B", "C"}:
        return out, 0

    if "CURRENCY" not in out.columns:
        return out, 0

    out["CURRENCY"] = out["CURRENCY"].astype("string").str.strip().str.upper()
    invalid_mask = ~blank_mask(out["CURRENCY"]) & ~out["CURRENCY"].isin(allowed)
    changed = int(invalid_mask.sum())
    out.loc[invalid_mask, "CURRENCY"] = "EURO"
    return out, changed



def drop_metrics_for_folder(df, folder_key: str, enabled: bool) -> tuple[object, int]:
    out = df.copy()
    if not enabled:
        return out, 0

    metrics = metric_columns_1_to_30(list(out.columns))
    out = out.drop(columns=metrics)
    return out, len(metrics)



def fill_metric_blanks_with_mean_for_c(df, folder_key: str, enabled: bool) -> tuple[object, int]:
    import pandas as pd

    out = df.copy()
    if folder_key != "C" or not enabled:
        return out, 0

    metrics = metric_columns_1_to_30(list(out.columns))
    total_filled = 0

    for col in metrics:
        numeric = pd.to_numeric(out[col], errors="coerce")
        mean_value = numeric.mean()
        if pd.isna(mean_value):
            mean_value = 0

        missing = blank_mask(out[col])
        filled = int(missing.sum())
        total_filled += filled
        out.loc[missing, col] = mean_value

    return out, total_filled



def process_folder(folder_key: str, input_file: Path, output_file: Path, per_folder_cfg: dict, allowed_currencies: set[str]) -> None:
    if not input_file.exists():
        print(f"\n[{folder_key}] SKIPPED: input file not found -> {input_file}")
        return

    df = read_excel_safe(input_file)
    # Normalize columns so rules work even if case/spacing differ.
    df.columns = [normalize_col_name(c) for c in df.columns]

    before_rows, before_cols = df.shape
    applied: list[str] = []

    df, changed_currency = sanitize_currency_for_folder(df, folder_key, allowed_currencies)
    if changed_currency > 0:
        applied.append(f"currency_invalid_to_EURO={changed_currency}")

    drop_metrics_enabled = bool(per_folder_cfg.get("drop_metrics_1_to_30", False))
    df, dropped_metrics = drop_metrics_for_folder(df, folder_key, drop_metrics_enabled)
    if dropped_metrics > 0:
        applied.append(f"metrics_dropped={dropped_metrics}")

    fill_metrics_mean_enabled = bool(per_folder_cfg.get("fill_metric_blanks_with_mean", False))
    df, filled_metric_blanks = fill_metric_blanks_with_mean_for_c(df, folder_key, fill_metrics_mean_enabled)
    if filled_metric_blanks > 0:
        applied.append(f"metric_blanks_filled_with_mean={filled_metric_blanks}")

    output_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(output_file, index=False)

    after_rows, after_cols = df.shape

    print(f"\n[{folder_key}] Summary")
    print(f"- Input file: {input_file}")
    print(f"- Shape before: {before_rows} rows x {before_cols} cols")
    print(f"- Shape after:  {after_rows} rows x {after_cols} cols")
    print(f"- Transformations applied: {applied if applied else ['none']} ")
    print(f"- Output file: {output_file}")



def main() -> None:
    args = parse_args()

    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    per_folder_transforms = cfg.get("per_folder_transforms", {})

    custom_stage4 = cfg.get("stage4_rules", {})
    allowed_currencies = {
        str(v).strip().upper() for v in custom_stage4.get("allowed_currencies", DEFAULT_ALLOWED_CURRENCIES)
    }

    file_map = {
        "A": (args.output_root / "A" / "group_A.xlsx", args.output_root / "A" / "A_prepared.xlsx"),
        "B": (args.output_root / "B" / "group_B.xlsx", args.output_root / "B" / "B_prepared.xlsx"),
        "C": (args.output_root / "C" / "group_C.xlsx", args.output_root / "C" / "C_prepared.xlsx"),
        "UNKNOWN": (
            args.output_root / "UNKNOWN" / "group_UNKNOWN.xlsx",
            args.output_root / "UNKNOWN" / "UNKNOWN_review.xlsx",
        ),
    }

    print("=== STAGE 4: PER-FOLDER PREPARATION ===")
    print(f"Using config: {args.config}")
    print(f"Using output root: {args.output_root}")

    for folder_key, (input_file, output_file) in file_map.items():
        folder_cfg = per_folder_transforms.get(folder_key, {})
        process_folder(folder_key, input_file, output_file, folder_cfg, allowed_currencies)


if __name__ == "__main__":
    main()
