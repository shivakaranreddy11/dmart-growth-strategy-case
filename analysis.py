"""Where should DMart put its next INR 500 crore? Standard library only: python3 analysis.py"""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TAX = 0.25
YEARS = 10
RAMP = (0.6, 0.8, 1.0)          # share of settled sales in a store's first three years (assumption)
DEPRECIATION_YEARS = 20         # for the non-land part of a store (assumption)
END_MULTIPLE = 8                # value of either business after year 10, times operating profit (assumption)


def rows(name):
    with open(ROOT / "data" / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


HISTORY = [{k: (v if k == "year" else float(v)) for k, v in r.items()} for r in rows("dmart_history.csv")]
FACTS = {r["key"]: float(r["value"]) for r in rows("facts.csv")}
RANGES = {r["key"]: tuple(float(r[c]) for c in ("low", "base", "high")) for r in rows("assumptions.csv")}
BASE = {k: v[1] for k, v in RANGES.items()}
NOW = HISTORY[-1]
MARGIN = NOW["ebitda_crore"] / NOW["revenue_crore"]
CAPEX_PER_SQFT = FACTS["capex_fy26"] * 10 / (NOW["area_mn_sqft"] - HISTORY[-2]["area_mn_sqft"])   # INR


NORMAL = HISTORY[1:]             # FY22 is left out of growth rates: Covid restrictions cut store visits


def growth_story():
    a, b = NORMAL[0], NORMAL[-1]
    per_bill = [r["revenue_crore"] / r["bills_crore"] for r in NORMAL]
    new_sales = FACTS["online_sales_fy26"] - FACTS["online_sales_fy25"]
    return {
        "revenue_growth_pct": 100 * (b["revenue_crore"] / a["revenue_crore"] - 1),
        "bills_growth_pct": 100 * (b["bills_crore"] / a["bills_crore"] - 1),
        "spend_per_bill": per_bill,
        "spend_per_bill_growth_pct": 100 * (per_bill[-1] / per_bill[0] - 1),
        "area_growth_pct": 100 * (b["area_mn_sqft"] / a["area_mn_sqft"] - 1),
        "sales_per_sqft_change_fy26_pct": 100 * (b["revenue_per_sqft"] / NORMAL[-2]["revenue_per_sqft"] - 1),
        "online_loss_per_100_sales": 100 * FACTS["online_loss_fy26"] / FACTS["online_sales_fy26"],
        "online_extra_loss_per_100_new_sales": 100 * (FACTS["online_loss_fy26"] - FACTS["online_loss_fy25"]) / new_sales,
        "years_500cr_lasts": FACTS["new_money"] / FACTS["online_loss_fy26"],
        "capex_per_new_store_crore": FACTS["capex_fy26"] / (NOW["stores"] - HISTORY[-2]["stores"]),
        "capex_per_new_sqft": CAPEX_PER_SQFT,
    }


def store_value(a=BASE):
    """Net value created today by each INR 100 put into new stores."""
    stock = FACTS["goods_cost_share"] * (FACTS["inventory_days"] - FACTS["payable_days"]) / 365
    full = NOW["revenue_per_sqft"] * a["new_store_productivity"] * (1 - a["cannibalisation"])
    depreciation = CAPEX_PER_SQFT * (1 - FACTS["land_share"]) / DEPRECIATION_YEARS
    value, tied_up, spent = -CAPEX_PER_SQFT, 0.0, CAPEX_PER_SQFT
    for t in range(1, YEARS + 1):
        sales = full * RAMP[min(t, len(RAMP)) - 1] * (1 + a["sales_growth"]) ** t
        profit = sales * MARGIN
        more_stock = sales * stock - tied_up
        tied_up += more_stock
        cash = profit - TAX * (profit - depreciation) - more_stock
        value += cash / (1 + a["discount_rate"]) ** t
    value += END_MULTIPLE * profit / (1 + a["discount_rate"]) ** YEARS
    return 100 * value / spent


def online_plan(end_margin, a=BASE, years_to_fix=4):
    """Margins move in a straight line from today's loss to end_margin, then hold."""
    start = -FACTS["online_loss_fy26"] / FACTS["online_sales_fy26"]
    sales, value, pot, deepest = FACTS["online_sales_fy26"], 0.0, 0.0, 0.0
    for t in range(1, YEARS + 1):
        sales *= 1 + a["online_growth"] * (1 if t <= 5 else 0.5)
        margin = start + (end_margin - start) * min(1, t / years_to_fix)
        cash = sales * margin
        cash -= TAX * max(cash, 0)
        pot += cash
        deepest = min(deepest, pot)
        value += cash / (1 + a["discount_rate"]) ** t
    value += END_MULTIPLE * sales * max(margin, 0) / (1 + a["discount_rate"]) ** YEARS
    return {"value_crore": value, "cash_needed_crore": -deepest}


def solve(f, lo, hi):
    """Bisection for a rising function."""
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
    return (lo + hi) / 2


def margin_needed(target_crore, a=BASE, years_to_fix=4):
    return solve(lambda m: online_plan(m, a, years_to_fix)["value_crore"] - target_crore, -0.05, 0.3)


def simulate(runs=5000, seed=11):
    """Draw every assumption at random between its low and high value."""
    rng = random.Random(seed)
    draws = [{k: rng.triangular(lo, hi, mid) for k, (lo, mid, hi) in RANGES.items()} for _ in range(runs)]
    stores = sorted(store_value(a) for a in draws)
    return {"stores_gain_share": sum(v > 0 for v in stores) / runs,
            "stores_middle_80pct": [stores[runs // 10], stores[9 * runs // 10]]}


def study():
    base = store_value()
    target = FACTS["new_money"] * base / 100
    return {
        "history": growth_story(),
        "stores_value_per_100": base,
        "stores_one_at_a_time": {k: [store_value({**BASE, k: v}) for v in r] for k, r in RANGES.items() if k != "online_growth"},
        "stores_simulation": simulate(),
        "online_margin_to_break_even_value": 100 * margin_needed(0),
        "online_margin_to_match_stores": 100 * margin_needed(target),
        "online_cash_needed": {f"{int(100 * m)}% margin in {y} years": online_plan(m, BASE, y)["cash_needed_crore"]
                               for m in (0.0, 0.02, 0.04) for y in (2, 3, 4)},
        "online_value_if_margin_never_improves_crore": online_plan(-FACTS["online_loss_fy26"] / FACTS["online_sales_fy26"])["value_crore"],
        "stores_funded_by_500cr": FACTS["new_money"] / growth_story()["capex_per_new_store_crore"],
    }


INK, MUTED, GRID, BLUE, GREY = "#0b0b0b", "#52514e", "#e1e0d9", "#2a78d6", "#a9a79f"


def svg(title, sub, body, h=400):
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {h}" font-family="Helvetica, Arial, sans-serif">',
                      f'<rect width="760" height="{h}" fill="#fff"/>',
                      f'<text x="40" y="34" font-size="18" font-weight="bold" fill="{INK}">{title}</text>',
                      f'<text x="40" y="56" font-size="12.5" fill="{MUTED}">{sub}</text>', *body, "</svg>"]) + "\n"


def growth_chart():
    x = lambda i: 90 + i * 150
    y = lambda v: 340 - (v - 90) * 3.4
    out = []
    for v in (100, 120, 140, 160):
        out.append(f'<line x1="90" x2="550" y1="{y(v)}" y2="{y(v)}" stroke="{GRID}"/>'
                   f'<text x="80" y="{y(v) + 4}" font-size="12" text-anchor="end" fill="{MUTED}">{v}</text>')
    out += [f'<text x="{x(i)}" y="368" font-size="12" text-anchor="middle" fill="{MUTED}">{r["year"]}</text>' for i, r in enumerate(NORMAL)]
    series = (("Customer bills", [r["bills_crore"] for r in NORMAL], GREY, "", 14),
              ("Store space", [r["area_mn_sqft"] for r in NORMAL], INK, "6 4", -4),
              ("Spend per bill", [r["revenue_crore"] / r["bills_crore"] for r in NORMAL], BLUE, "", 4))
    for name, vals, col, dash, dy in series:
        idx = [100 * v / vals[0] for v in vals]
        out.append(f'<polyline fill="none" stroke="{col}" stroke-width="2" stroke-dasharray="{dash}" points="'
                   + " ".join(f"{x(i)},{y(v):.1f}" for i, v in enumerate(idx)) + '"/>'
                   + f'<circle cx="{x(3)}" cy="{y(idx[-1]):.1f}" r="4.5" fill="{col}" stroke="#fff" stroke-width="2"/>'
                   + f'<text x="{x(3) + 12}" y="{y(idx[-1]) + dy:.1f}" font-size="13" fill="{INK}">{name}: {idx[-1] - 100:+.0f}%</text>')
    return svg("DMart is growing by adding shoppers and space, not bigger baskets",
               "Indexed to FY23 = 100. Rupee values, not adjusted for inflation. Source: DMart annual report FY26.", out)


def choice_chart(s):
    ms = [m / 2 for m in range(-4, 9)]
    vals = [100 * online_plan(m / 100)["value_crore"] / FACTS["new_money"] for m in ms]
    lo, hi = min(vals), max(vals)
    x = lambda m: 100 + (m + 2) * 96.7
    y = lambda v: 340 - (v - lo) * 250 / (hi - lo)
    base, cross = s["stores_value_per_100"], s["online_margin_to_match_stores"]
    step = 100
    out = []
    for v in range(int(lo // step) * step, int(hi) + 1, step):
        if v >= lo:
            out.append(f'<line x1="100" x2="680" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{GREY if v == 0 else GRID}"/>'
                       f'<text x="90" y="{y(v) + 4:.1f}" font-size="12" text-anchor="end" fill="{MUTED}">{v if v == 0 else format(v, '+d')}</text>')
    out += [f'<text x="{x(m)}" y="362" font-size="12" text-anchor="middle" fill="{MUTED}">{m}%</text>' for m in range(-2, 5)]
    out += [f'<line x1="100" x2="680" y1="{y(base):.1f}" y2="{y(base):.1f}" stroke="{INK}" stroke-width="2" stroke-dasharray="6 4"/>',
            f'<text x="104" y="{y(base) - 8:.1f}" font-size="13" fill="{INK}">New stores: {base:+.0f}</text>',
            f'<polyline fill="none" stroke="{BLUE}" stroke-width="2" points="' + " ".join(f"{x(m):.1f},{y(v):.1f}" for m, v in zip(ms, vals)) + '"/>',
            f'<text x="{x(2.9):.1f}" y="{y(vals[-3]) - 6:.1f}" font-size="13" text-anchor="end" fill="{INK}">DMart Ready</text>',
            f'<circle cx="{x(cross):.1f}" cy="{y(base):.1f}" r="5" fill="{BLUE}" stroke="#fff" stroke-width="2"/>',
            f'<text x="{x(cross) + 10:.1f}" y="{y(base) + 20:.1f}" font-size="13" fill="{INK}">Equal at a {cross:.1f}% margin</text>',
            f'<text x="390" y="386" font-size="12.5" text-anchor="middle" fill="{MUTED}">Online profit margin reached by year four (today: -7.5%)</text>']
    return svg("DMart Ready needs a small profit to match new stores. Today it loses 7.5%",
               "Value created per INR 100 invested, over ten years plus an end value. Base-case estimate.", out)


def tidy(v):
    if isinstance(v, dict):
        return {k: tidy(x) for k, x in v.items()}
    if isinstance(v, list):
        return [tidy(x) for x in v]
    return round(v, 2)


def main():
    s = study()
    res = ROOT / "results"
    res.mkdir(exist_ok=True)
    (res / "summary.json").write_text(json.dumps(tidy(s), indent=2) + "\n", encoding="utf-8")
    (res / "growth.svg").write_text(growth_chart(), encoding="utf-8")
    (res / "choice.svg").write_text(choice_chart(s), encoding="utf-8")
    print(json.dumps(tidy(s), indent=1))


if __name__ == "__main__":
    main()
