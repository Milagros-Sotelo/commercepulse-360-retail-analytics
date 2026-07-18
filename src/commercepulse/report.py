from __future__ import annotations

from html import escape

import pandas as pd


def recommendations(kpis: dict[str, float], campaigns: pd.DataFrame, products: pd.DataFrame, inventory: pd.DataFrame, experiments: pd.DataFrame) -> list[dict[str, str]]:
    actions: list[dict[str, str]] = []
    low_margin = products.loc[(products["revenue"] > products["revenue"].median()) & (products["margin_pct"] < .12)].head(5)
    if not low_margin.empty:
        actions.append({
            "finding": f"{len(low_margin)} high-volume products show margin below 12% in the priority sample.",
            "impact": "Revenue growth may be masking value destruction.",
            "recommendation": "Review pricing, discount depth and supplier cost before increasing promotion pressure.",
            "confidence": "High: calculated from transactional line-level economics.",
            "limitation": "Synthetic portfolio data; validate elasticity on production data.",
        })
    weak_campaigns = campaigns.loc[campaigns["margin_after_ad_spend"] < 0]
    if not weak_campaigns.empty:
        actions.append({
            "finding": f"{len(weak_campaigns)} campaigns have negative margin after media spend.",
            "impact": "Attributed revenue does not cover product margin and acquisition investment.",
            "recommendation": "Pause the weakest cells and reallocate budget toward profitable campaigns.",
            "confidence": "Medium: attribution is observational and not causal.",
            "limitation": "Last-touch attribution can over- or under-credit channels.",
        })
    stockouts = inventory.loc[inventory["stockout_rate"] > .10]
    if not stockouts.empty:
        actions.append({
            "finding": f"{len(stockouts)} products exceed a 10% stockout rate.",
            "impact": "Availability constraints can suppress conversion and create lost demand.",
            "recommendation": "Prioritize replenishment for products with high margin and sustained demand.",
            "confidence": "High: based on repeated inventory snapshots.",
            "limitation": "Lost sales are inferred; no causal claim is made.",
        })
    winners = experiments.loc[experiments["recommendation"].str.contains("rollout", case=False, na=False)]
    if not winners.empty:
        actions.append({
            "finding": f"{len(winners)} experiment(s) meet statistical, commercial and guardrail criteria.",
            "impact": "Controlled rollout may improve conversion without a material return-rate penalty.",
            "recommendation": "Roll out gradually and keep a holdout while monitoring guardrails.",
            "confidence": "Medium-high: randomized evidence with synthetic assignment.",
            "limitation": "External validity should be reassessed on real traffic.",
        })
    if not actions:
        actions.append({
            "finding": "No single issue crossed the configured decision thresholds.",
            "impact": "Broad performance is stable under this generated scenario.",
            "recommendation": "Continue monitoring campaign profitability, retention and stock availability.",
            "confidence": "Medium.",
            "limitation": "Thresholds are configurable and should reflect business context.",
        })
    return actions


def render_html(kpis: dict[str, float], actions: list[dict[str, str]]) -> str:
    kpi_cards = "".join(
        f"<article><small>{escape(name.replace('_', ' ').title())}</small><strong>{value:,.2f}</strong></article>"
        for name, value in kpis.items()
    )
    action_cards = "".join(
        "<article>" + "".join(f"<p><b>{escape(key.title())}:</b> {escape(value)}</p>" for key, value in action.items()) + "</article>"
        for action in actions
    )
    return f"""<!doctype html><html lang='en'><head><meta charset='utf-8'><title>CommercePulse 360 Executive Report</title>
<style>body{{font-family:Arial,sans-serif;margin:0;background:#f5f3ee;color:#173f3a}}main{{max-width:1100px;margin:auto;padding:48px}}h1{{font-size:52px;letter-spacing:-2px}}.kpis{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}article{{background:white;padding:20px;border-radius:14px;margin-bottom:12px}}small{{display:block;color:#72827e;text-transform:uppercase}}strong{{font-size:28px}}p{{line-height:1.55}}</style></head>
<body><main><p>01 · LUMA HOME MARKET</p><h1>CommercePulse 360<br>Executive Report</h1><section class='kpis'>{kpi_cards}</section><h2>Decisions Recommended</h2>{action_cards}<p><em>All results are based on reproducible synthetic data. Observational findings are not expressed as causal claims.</em></p></main></body></html>"""

