"""
Static HTML: Actual vs TimesFM vs Nexus (no context) vs Nexus (with context).

Run via CLI::

    python -m src.cli.compare --tickers AAPL --horizons-weeks 6 13
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from typing import Any, Optional

from src._paths import OUTPUT_DIR, SIMULATIONS_DIR


def _mape(actual: list[Optional[float]], pred: list[Optional[float]]) -> float:
    pairs = [
        (a, p)
        for a, p in zip(actual, pred)
        if a is not None and p is not None and abs(a) > 1e-12
    ]
    if not pairs:
        return 0.0
    return sum(abs((a - p) / a) for a, p in pairs) / len(pairs) * 100.0


def _load_groups(
    path: Path,
    *,
    validation_only: bool,
) -> dict[tuple[str, int], list[dict[str, Any]]]:
    if not path.is_file():
        return {}
    groups: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if validation_only and row.get("is_validation") not in ("True", "true", "1"):
                if "is_validation" in row:
                    continue
            groups[(row["ticker"], int(row["horizon_weeks"]))].append(row)
    return groups


def _series(rows: list[dict[str, Any]], col: str) -> tuple[list[str], list[Optional[float]]]:
    rows = sorted(rows, key=lambda r: int(r.get("step") or 0))
    dates = [str(r.get("date") or "") for r in rows]
    vals: list[Optional[float]] = []
    for r in rows:
        raw = r.get(col)
        vals.append(None if raw in (None, "") else float(raw))
    return dates, vals


def _align(vals: list[Optional[float]], length: int) -> list[Optional[float]]:
    if len(vals) >= length:
        return vals[:length]
    return vals + [None] * (length - len(vals))


def _svg_chart(
    *,
    title: str,
    dates: list[str],
    actual: list[Optional[float]],
    nexus_with_news: list[Optional[float]],
    nexus_no_news: list[Optional[float]],
    timesfm: list[Optional[float]],
    width: int = 760,
    height: int = 300,
) -> str:
    all_vals = [
        v
        for seq in (actual, nexus_with_news, nexus_no_news, timesfm)
        for v in seq
        if v is not None
    ]
    if not all_vals:
        return f'<div class="chart"><h3>{title}</h3><p class="note">No values</p></div>'

    y_min, y_max = min(all_vals), max(all_vals)
    pad = (y_max - y_min) * 0.06 or 1.0
    y_min -= pad
    y_max += pad

    margin = 52
    iw = width - margin * 2
    ih = height - margin * 2
    n = len(actual)

    def x_at(i: int) -> float:
        return margin + (i / max(n - 1, 1)) * iw

    def y_at(v: float) -> float:
        return margin + ih - ((v - y_min) / (y_max - y_min)) * ih

    def line(vals: list[Optional[float]], color: str, dash: str = "") -> str:
        pts = [f"{x_at(i):.1f},{y_at(v):.1f}" for i, v in enumerate(vals) if v is not None]
        if len(pts) < 2:
            return ""
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        return (
            f'<polyline fill="none" stroke="{color}" stroke-width="2"{dash_attr} '
            f'points="{" ".join(pts)}"/>'
        )

    y_ticks = [
        (y_at(y_min + (y_max - y_min) * (t / 4)), y_min + (y_max - y_min) * (t / 4))
        for t in range(5)
    ]
    grid = "".join(
        f'<line x1="{margin}" y1="{y:.1f}" x2="{width - margin}" y2="{y:.1f}" '
        f'stroke="#243044" stroke-width="1" />'
        for y, _ in y_ticks
    )
    y_labels = "".join(
        f'<text x="{margin - 8}" y="{y + 4:.1f}" font-size="10" fill="#8b9cb3" '
        f'text-anchor="end">{val:.1f}</text>'
        for y, val in y_ticks
    )

    news_line = line(nexus_with_news, "#8b5cf6", "6 4") if any(v is not None for v in nexus_with_news) else ""
    no_news_line = line(nexus_no_news, "#f59e0b", "4 3") if any(v is not None for v in nexus_no_news) else ""

    legends = ['<text x="60" y="68" font-size="11" fill="#e8edf5">■ actual</text>']
    x_leg = 138
    if news_line:
        legends.append(
            f'<text x="{x_leg}" y="68" font-size="11" fill="#8b5cf6">■ nexus (news)</text>'
        )
        x_leg += 118
    if no_news_line:
        legends.append(
            f'<text x="{x_leg}" y="68" font-size="11" fill="#f59e0b">■ nexus (no context)</text>'
        )
        x_leg += 130
    legends.append(f'<text x="{x_leg}" y="68" font-size="11" fill="#22c55e">■ timesfm</text>')

    return f"""
    <div class="chart">
      <h3>{title}</h3>
      <svg viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="{title}">
        <rect x="{margin}" y="{margin}" width="{iw}" height="{ih}" fill="#141a24" stroke="#334155"/>
        {grid}
        {line(actual, "#e8edf5")}
        {news_line}
        {no_news_line}
        {line(timesfm, "#22c55e")}
        {y_labels}
        <text x="{margin}" y="{height - 10}" font-size="10" fill="#8b9cb3">{dates[0] if dates else ""}</text>
        <text x="{width - margin}" y="{height - 10}" font-size="10" fill="#8b9cb3" text-anchor="end">{dates[-1] if dates else ""}</text>
        {"".join(legends)}
      </svg>
    </div>
    """


def write_comparison_html(
    *,
    timesfm_csv: Path,
    nexus_no_news_csv: Path,
    nexus_with_news_csv: Path,
    out_html: Path,
    horizons_weeks: Optional[tuple[int, ...]] = None,
    tickers: Optional[tuple[str, ...]] = None,
) -> int:
    tfm_groups = _load_groups(timesfm_csv, validation_only=False)
    no_news_groups = _load_groups(nexus_no_news_csv, validation_only=True)
    with_news_groups = _load_groups(nexus_with_news_csv, validation_only=True)

    keys = sorted(tfm_groups.keys(), key=lambda x: (x[0], x[1]))
    if tickers:
        want_t = {t.upper() for t in tickers}
        keys = [k for k in keys if k[0].upper() in want_t]
    if horizons_weeks:
        want_h = set(horizons_weeks)
        keys = [k for k in keys if k[1] in want_h]

    sections: list[str] = []
    for ticker, horizon in keys:
        g = sorted(tfm_groups[(ticker, horizon)], key=lambda r: int(r["step"]))
        dates, actual = _series(g, "actual")
        _, timesfm = _series(g, "timesfm")

        nexus_news: list[Optional[float]] = [None] * len(actual)
        if (ticker, horizon) in with_news_groups:
            _, nexus_news = _series(with_news_groups[(ticker, horizon)], "predicted")
            nexus_news = _align(nexus_news, len(actual))

        nexus_no_news: list[Optional[float]] = [None] * len(actual)
        if (ticker, horizon) in no_news_groups:
            _, nexus_no_news = _series(no_news_groups[(ticker, horizon)], "predicted")
            nexus_no_news = _align(nexus_no_news, len(actual))

        bits: list[str] = []
        if any(v is not None for v in nexus_news):
            bits.append(f"Nexus+news {_mape(actual, nexus_news):.2f}%")
        if any(v is not None for v in nexus_no_news):
            bits.append(f"Nexus no-ctx {_mape(actual, nexus_no_news):.2f}%")
        bits.append(f"TimesFM {_mape(actual, timesfm):.2f}%")
        title = f"{ticker} — {horizon}w ({' | '.join(bits)})"

        sections.append(
            _svg_chart(
                title=title,
                dates=dates,
                actual=actual,
                nexus_with_news=nexus_news,
                nexus_no_news=nexus_no_news,
                timesfm=timesfm,
            )
        )

    sub_parts = [f"TimesFM from <code>{timesfm_csv.name}</code>."]
    if no_news_groups:
        sub_parts.append(
            f"Nexus (no context) from <code>{nexus_no_news_csv.name}</code> "
            "(<code>--skip-context-llm</code> run)."
        )
    else:
        sub_parts.append(
            f"Nexus (no context) pending — run simulate with <code>--skip-context-llm</code> "
            f"→ <code>{nexus_no_news_csv.name}</code>."
        )
    if with_news_groups:
        sub_parts.append(f"Nexus (with news) from <code>{nexus_with_news_csv.name}</code>.")
    else:
        sub_parts.append(
            f"Nexus (with news) pending — run simulate (prebuilt <code>data/context/{{TICKER}}_5y.md</code>) "
            f"→ <code>{nexus_with_news_csv.name}</code>."
        )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>TimesFM vs Nexus (news / no news)</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; background: #0b1220; color: #e2e8f0; }}
    h1 {{ font-size: 1.35rem; margin-bottom: .3rem; }}
    .sub {{ color: #94a3b8; margin-top: 0; margin-bottom: 1.25rem; font-size: .92rem; max-width: 900px; }}
    .chart {{ margin-bottom: 1.25rem; max-width: 820px; background: #111827; border: 1px solid #1f2937; border-radius: 10px; padding: .75rem; }}
    .chart h3 {{ margin: 0 0 0.5rem; font-size: 1rem; color: #cbd5e1; }}
    .note {{ color: #94a3b8; font-size: 0.9rem; }}
  </style>
</head>
<body>
  <h1>Actual vs TimesFM vs Nexus (news / no news)</h1>
  <p class="sub">{" ".join(sub_parts)}</p>
  {"".join(sections) if sections else '<p class="note">No chart panels — check input CSVs.</p>'}
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html, encoding="utf-8")
    print(
        f"Wrote {out_html} ({len(sections)} panels, "
        f"no_news={'yes' if no_news_groups else 'pending'}, "
        f"with_news={'yes' if with_news_groups else 'pending'})"
    )
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Write TimesFM vs Nexus (news / no news) comparison HTML."
    )
    parser.add_argument("--timesfm-csv", type=Path, default=SIMULATIONS_DIR / "timesfm_baseline.csv")
    parser.add_argument(
        "--nexus-no-news-csv",
        type=Path,
        default=SIMULATIONS_DIR / "forecast_simulation_no_context.csv",
        help="Nexus without context (--skip-context-llm export).",
    )
    parser.add_argument(
        "--nexus-with-news-csv",
        type=Path,
        default=SIMULATIONS_DIR / "aapl_forecast_with_context.csv",
        help="Nexus with prebuilt context / news.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=OUTPUT_DIR / "timesfm_nexus_comparison.html",
    )
    parser.add_argument("--horizons-weeks", nargs="*", type=int, default=None)
    parser.add_argument("--tickers", nargs="*", default=None, help="e.g. AAPL")
    args = parser.parse_args(argv)
    horizons = tuple(args.horizons_weeks) if args.horizons_weeks else None
    tickers = tuple(t.upper() for t in args.tickers) if args.tickers else None
    return write_comparison_html(
        timesfm_csv=args.timesfm_csv,
        nexus_no_news_csv=args.nexus_no_news_csv,
        nexus_with_news_csv=args.nexus_with_news_csv,
        out_html=args.out,
        horizons_weeks=horizons,
        tickers=tickers,
    )


if __name__ == "__main__":
    raise SystemExit(main())
