from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import pandas as pd

from .analytics import (
    build_campaign_performance, build_cohorts, build_funnel, build_inventory_performance,
    build_order_mart, build_product_performance, build_rfm, executive_kpis,
)
from .config import get_profile
from .database import load_frames
from .experimentation import analyze_all_experiments
from .generator import generate
from .quality import clean_digital_events, unify_customer_identity
from .report import recommendations, render_html


def _write_frame(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)


def run(profile_name: str = "sample", seed: int = 20260717, output_dir: str | Path = "data/sample", persist_raw: bool = False, database_url: str | None = None) -> dict[str, object]:
    profile = get_profile(profile_name)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    generated = generate(profile, seed)
    quality = clean_digital_events(generated["digital_events"])
    customers = unify_customer_identity(generated["customers"])
    order_mart = build_order_mart(generated["orders"], generated["order_items"])
    funnel = build_funnel(quality.clean_events, generated["sessions"])
    cohorts = build_cohorts(order_mart)
    segments = build_rfm(customers, order_mart, generated["sessions"])
    campaigns = build_campaign_performance(order_mart, generated["campaign_spend"], generated["campaigns"])
    products = build_product_performance(generated["order_items"], generated["products"], generated["categories"])
    inventory = build_inventory_performance(generated["inventory_snapshots"], generated["products"])
    experiments = analyze_all_experiments(generated["ab_assignments"])
    kpis = executive_kpis(order_mart, customers, generated["sessions"], quality.clean_events, campaigns)
    actions = recommendations(kpis, campaigns, products, inventory, experiments)

    processed = {
        "executive_kpis": pd.DataFrame([kpis]), "funnel": funnel, "cohorts": cohorts,
        "customer_segments": segments, "campaign_performance": campaigns,
        "product_performance": products, "inventory_performance": inventory,
        "experiment_results": experiments, "quality_report": quality.report,
    }
    for name, frame in processed.items():
        _write_frame(frame, output / "processed" / f"{name}.csv")

    raw_frames = {name: value for name, value in generated.items() if isinstance(value, pd.DataFrame)}
    if persist_raw:
        for name, frame in raw_frames.items():
            _write_frame(frame, output / "raw" / f"{name}.csv")
    else:
        for name, frame in raw_frames.items():
            _write_frame(frame.head(250), output / "raw_preview" / f"{name}.csv")

    _write_frame(quality.rejected_events, output / "quality" / "rejected_digital_events.csv")
    _write_frame(quality.duplicate_events, output / "quality" / "duplicate_digital_events.csv")
    powerbi_dir = output / "powerbi"
    for name in ["executive_kpis", "funnel", "cohorts", "customer_segments", "campaign_performance", "product_performance", "inventory_performance", "experiment_results"]:
        _write_frame(processed[name], powerbi_dir / f"{name}.csv")

    report_dir = Path("reports")
    report_dir.mkdir(parents=True, exist_ok=True)
    report_payload = {"kpis": kpis, "decisions_recommended": actions, "limitations": [
        "Synthetic data is designed for portfolio demonstration.",
        "Campaign attribution is observational and does not establish causality.",
        "Experiment results require production validation before rollout.",
    ]}
    (report_dir / "executive_report.json").write_text(json.dumps(report_payload, indent=2), encoding="utf-8")
    (report_dir / "executive_report.html").write_text(render_html(kpis, actions), encoding="utf-8")

    row_counts = {name: len(frame) for name, frame in raw_frames.items()}
    manifest = {"project": "CommercePulse 360", "company": "Luma Home Market", "profile": profile_name, "seed": seed, "row_counts": row_counts, "quality": {"rejected_events": len(quality.rejected_events), "duplicate_events": len(quality.duplicate_events)}}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    if database_url:
        db_frames = {**raw_frames, **processed, "rejected_digital_events": quality.rejected_events, "duplicate_digital_events": quality.duplicate_events}
        load_frames(db_frames, database_url)
    return {"manifest": manifest, "kpis": kpis, "actions": actions}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the CommercePulse 360 analytics pipeline")
    parser.add_argument("--profile", choices=["sample", "full"], default=os.getenv("COMMERCEPULSE_PROFILE", "sample"))
    parser.add_argument("--seed", type=int, default=int(os.getenv("COMMERCEPULSE_SEED", "20260717")))
    parser.add_argument("--output", default="data/sample")
    parser.add_argument("--persist-raw", action="store_true")
    parser.add_argument("--database-url", default=os.getenv("DATABASE_URL"))
    args = parser.parse_args()
    result = run(args.profile, args.seed, args.output, args.persist_raw, args.database_url)
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()

