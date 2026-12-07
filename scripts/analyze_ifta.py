#!/usr/bin/env python3
"""Zero-dependency Python 3 validator and calculator for 2026 North America IFTA
fuel tax rates (58 jurisdictions), 5-state weight-distance taxes, and interstate
pre-tax diesel fuel arbitrage.

Usage examples:
  python3 scripts/analyze_ifta.py --self-test
  python3 scripts/analyze_ifta.py --jurisdiction IN
  python3 scripts/analyze_ifta.py --rank --sort-by combined_1000mi_80k --limit 12
  python3 scripts/analyze_ifta.py --quarterly-return
  python3 scripts/analyze_ifta.py --fuel-arbitrage --stops "CA:4.85,AZ:3.69,NM:3.58,TX:3.39,IN:3.82"
  python3 scripts/analyze_ifta.py --weight-tax --gvw 80000 --or-miles 420 --ny-miles 680 --ny-thruway-exempt 210 --ky-miles 540 --nm-miles 550 --ct-miles 190
"""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import statistics
import sys
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
IFTA_CSV = DATA_DIR / "ifta-58-jurisdictions-2026.csv"
WDT_CSV = DATA_DIR / "us-5-state-weight-distance-tax-brackets-2026.csv"
ARBITRAGE_CSV = DATA_DIR / "us-diesel-corridor-arbitrage-benchmarks-2026.csv"
COMBINED_JSON = DATA_DIR / "ifta-58-jurisdictions-and-weight-tax-2026.json"

KM_PER_MILE = 1.60934
LITERS_PER_US_GALLON = 3.78541


def round2(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def round3(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))


def load_jurisdictions() -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    with IFTA_CSV.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            code = row["code"].strip().upper()
            rows[code] = {
                "code": code,
                "name": row["name"],
                "country": row["country"],
                "diesel_rate_usd_gal": float(row["diesel_rate_usd_gal"]),
                "gasoline_rate_usd_gal": float(row["gasoline_rate_usd_gal"]),
                "cng_rate_usd_gal": float(row["cng_rate_usd_gal"]),
                "lng_rate_usd_gal": float(row["lng_rate_usd_gal"]),
                "diesel_surcharge_usd_gal": float(row["diesel_surcharge_usd_gal"]),
                "gasoline_surcharge_usd_gal": float(row["gasoline_surcharge_usd_gal"]),
                "all_in_diesel_rate_usd_gal": float(row["all_in_diesel_rate_usd_gal"]),
                "ifta_diesel_tax_per_1000mi_6_5mpg_usd": float(
                    row["ifta_diesel_tax_per_1000mi_6_5mpg_usd"]
                ),
                "has_weight_distance_tax": row["has_weight_distance_tax"].lower() == "true",
                "weight_distance_rate_80k_usd_mi": float(row["weight_distance_rate_80k_usd_mi"]),
                "combined_tax_per_1000mi_80k_6_5mpg_usd": float(
                    row["combined_tax_per_1000mi_80k_6_5mpg_usd"]
                ),
                "sample_pump_price_usd_gal": (
                    float(row["sample_pump_price_usd_gal"])
                    if row["sample_pump_price_usd_gal"].strip()
                    else None
                ),
                "notes": row["notes"],
            }
    return rows


def load_weight_brackets() -> list[dict[str, Any]]:
    brackets: list[dict[str, Any]] = []
    with WDT_CSV.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            brackets.append(
                {
                    "state_code": row["state_code"].strip().upper(),
                    "state_name": row["state_name"],
                    "program_name": row["program_name"],
                    "filing_cadence": row["filing_cadence"],
                    "gvw_min_lbs": int(row["gvw_min_lbs"]),
                    "gvw_max_lbs": int(row["gvw_max_lbs"]),
                    "rate_per_mile_usd": float(row["rate_per_mile_usd"]),
                    "ifta_diesel_exempt": row["ifta_diesel_exempt"].lower() == "true",
                    "toll_exemption": row["toll_exemption"],
                    "portal": row["portal"],
                    "official_url": row["official_url"],
                }
            )
    return brackets


def lookup_weight_rate(
    state_code: str, gvw_lbs: int, brackets: list[dict[str, Any]]
) -> float:
    code = state_code.upper()
    state_rows = [b for b in brackets if b["state_code"] == code]
    if not state_rows:
        return 0.0
    min_gvw = min(b["gvw_min_lbs"] for b in state_rows)
    if gvw_lbs < min_gvw:
        return 0.0
    for b in state_rows:
        if b["gvw_min_lbs"] <= gvw_lbs <= b["gvw_max_lbs"]:
            return float(b["rate_per_mile_usd"])
    # Above highest modeled bracket uses top bracket rate
    top = max(state_rows, key=lambda b: b["gvw_max_lbs"])
    return float(top["rate_per_mile_usd"])


def calculate_quarterly_return(
    trips: list[dict[str, Any]],
    jurisdictions: dict[str, dict[str, Any]],
    fuel_type: str = "diesel",
    quarter: str = "4Q2026",
) -> dict[str, Any]:
    fuel_type = fuel_type.lower()
    if fuel_type not in {"diesel", "gasoline", "cng", "lng"}:
        raise ValueError(f"Unsupported fuel type: {fuel_type}")

    rate_key = f"{fuel_type}_rate_usd_gal"
    surcharge_key = (
        "gasoline_surcharge_usd_gal" if fuel_type == "gasoline" else "diesel_surcharge_usd_gal"
    )

    clean = [t for t in trips if t["state_code"].upper() in jurisdictions]
    total_miles = round2(sum(max(0.0, float(t["total_miles"])) for t in clean))
    total_paid_gal = round2(sum(max(0.0, float(t["tax_paid_gallons"])) for t in clean))
    # Official IFTA standard: fleet average MPG rounded to 2 decimal places
    fleet_mpg = round2(total_miles / total_paid_gal) if total_miles > 0 and total_paid_gal > 0 else 0.0

    rows = []
    total_taxable_miles = 0.0
    total_taxable_gal = 0.0
    total_base_tax = 0.0
    total_surcharges = 0.0
    total_owed = 0.0
    total_credits = 0.0
    weight_tax_states: list[str] = []

    for t in clean:
        code = t["state_code"].upper()
        meta = jurisdictions[code]
        miles = round2(max(0.0, float(t["total_miles"])))
        taxable_miles = round2(
            min(miles, max(0.0, float(t.get("taxable_miles", miles))))
        )
        paid_gal = round2(max(0.0, float(t["tax_paid_gallons"])))
        base_rate = float(meta[rate_key])
        surcharge_rate = float(meta[surcharge_key])

        taxable_gal = round2(taxable_miles / fleet_mpg) if fleet_mpg > 0 else 0.0
        net_gal = round2(taxable_gal - paid_gal)
        base_tax_due = round2(net_gal * base_rate)
        # IN / VA / KY surcharges apply to 100% of taxable gallons burned in-state
        surcharge_due = round2(taxable_gal * surcharge_rate) if surcharge_rate > 0 else 0.0
        line_total = round2(base_tax_due + surcharge_due)

        total_taxable_miles = round2(total_taxable_miles + taxable_miles)
        total_taxable_gal = round2(total_taxable_gal + taxable_gal)
        total_base_tax = round2(total_base_tax + base_tax_due)
        total_surcharges = round2(total_surcharges + surcharge_due)
        if line_total > 0:
            total_owed = round2(total_owed + line_total)
        elif line_total < 0:
            total_credits = round2(total_credits + abs(line_total))
        if meta["has_weight_distance_tax"] and miles > 0:
            weight_tax_states.append(code)

        rows.append(
            {
                "state_code": code,
                "state_name": meta["name"],
                "country": meta["country"],
                "total_miles": miles,
                "taxable_miles": taxable_miles,
                "taxable_gallons": taxable_gal,
                "tax_paid_gallons": paid_gal,
                "net_taxable_gallons": net_gal,
                "base_rate": base_rate,
                "surcharge_rate": surcharge_rate,
                "base_tax_due": base_tax_due,
                "surcharge_due": surcharge_due,
                "total_tax_due": line_total,
            }
        )

    net_balance_due = round2(total_base_tax + total_surcharges)
    return {
        "quarter": quarter,
        "fuel_type": fuel_type,
        "fleet_mpg": fleet_mpg,
        "total_miles": total_miles,
        "total_taxable_miles": total_taxable_miles,
        "total_tax_paid_gallons": total_paid_gal,
        "total_taxable_gallons": total_taxable_gal,
        "total_base_tax": total_base_tax,
        "total_surcharges": total_surcharges,
        "total_owed": total_owed,
        "total_credits": total_credits,
        "net_balance_due": net_balance_due,
        "separate_weight_tax_states": sorted(set(weight_tax_states)),
        "rows": rows,
    }


def calculate_fuel_arbitrage(
    stops: list[dict[str, Any]],
    jurisdictions: dict[str, dict[str, Any]],
    gallons_per_fill: float = 150.0,
    annual_miles: float = 110000.0,
    fleet_mpg: float = 6.5,
) -> dict[str, Any]:
    annual_gallons = round2(annual_miles / fleet_mpg)
    enriched = []
    for stop in stops:
        code = stop["state_code"].upper()
        if code not in jurisdictions:
            raise ValueError(f"Unknown jurisdiction: {code}")
        meta = jurisdictions[code]
        pump = round3(max(0.0, float(stop["pump_price_usd_gal"])))
        discount = round3(max(0.0, float(stop.get("card_discount_usd_gal", 0.0))))
        net_pump = round3(max(0.0, pump - discount))
        # Subtract ONLY pump-collected IFTA base diesel tax (never IN/VA/KY surcharge; OR = $0.000)
        base_tax = float(meta["diesel_rate_usd_gal"])
        pre_tax = round3(max(0.0, net_pump - base_tax))
        enriched.append(
            {
                "state_code": code,
                "state_name": meta["name"],
                "label": stop.get("label") or f"{code} Stop",
                "pump_price_usd_gal": pump,
                "card_discount_usd_gal": discount,
                "net_pump_price_usd_gal": net_pump,
                "ifta_base_diesel_tax_usd_gal": base_tax,
                "has_surcharge": meta["diesel_surcharge_usd_gal"] > 0,
                "pre_tax_net_usd_gal": pre_tax,
            }
        )

    enriched.sort(key=lambda s: s["pre_tax_net_usd_gal"])
    best_price = enriched[0]["pre_tax_net_usd_gal"] if enriched else 0.0
    ranked = []
    for rank, s in enumerate(enriched, start=1):
        delta = round3(s["pre_tax_net_usd_gal"] - best_price)
        ranked.append(
            {
                **s,
                "rank": rank,
                "delta_vs_best_usd_gal": delta,
                "extra_cost_per_fill_usd": round2(delta * gallons_per_fill),
            }
        )

    max_spread = (
        round3(ranked[-1]["pre_tax_net_usd_gal"] - ranked[0]["pre_tax_net_usd_gal"])
        if ranked
        else 0.0
    )
    return {
        "gallons_per_fill": gallons_per_fill,
        "annual_miles": annual_miles,
        "fleet_mpg": fleet_mpg,
        "annual_gallons": annual_gallons,
        "best_stop": ranked[0] if ranked else None,
        "worst_stop": ranked[-1] if ranked else None,
        "max_spread_usd_gal": max_spread,
        "savings_per_fill_usd": round2(max_spread * gallons_per_fill),
        "projected_annual_savings_usd": round2(max_spread * annual_gallons),
        "stops": ranked,
    }


def calculate_weight_distance_taxes(
    gvw_lbs: int,
    miles_by_state: dict[str, float],
    ny_thruway_exempt_miles: float,
    brackets: list[dict[str, Any]],
) -> dict[str, Any]:
    ny_total = max(0.0, float(miles_by_state.get("NY", 0.0)))
    ny_exempt = min(ny_total, max(0.0, float(ny_thruway_exempt_miles)))
    taxable_map = {
        "OR": round2(max(0.0, float(miles_by_state.get("OR", 0.0)))),
        "NY": round2(ny_total - ny_exempt),
        "KY": round2(max(0.0, float(miles_by_state.get("KY", 0.0)))),
        "NM": round2(max(0.0, float(miles_by_state.get("NM", 0.0)))),
        "CT": round2(max(0.0, float(miles_by_state.get("CT", 0.0)))),
    }

    lines = []
    total_tax = 0.0
    total_miles = 0.0
    for code in ("OR", "NY", "KY", "NM", "CT"):
        rate = lookup_weight_rate(code, gvw_lbs, brackets)
        miles = taxable_map[code]
        due = round2(miles * rate) if rate > 0 and miles > 0 else 0.0
        total_miles = round2(total_miles + miles)
        total_tax = round2(total_tax + due)
        sample = next(b for b in brackets if b["state_code"] == code)
        lines.append(
            {
                "state_code": code,
                "state_name": sample["state_name"],
                "program_name": sample["program_name"],
                "filing_cadence": sample["filing_cadence"],
                "taxable_miles": miles,
                "rate_per_mile_usd": rate,
                "tax_due_usd": due,
            }
        )

    return {
        "gvw_lbs": gvw_lbs,
        "ny_thruway_exempt_miles": round2(ny_exempt),
        "total_taxable_miles": total_miles,
        "total_weight_tax_due_usd": total_tax,
        "lines": lines,
    }


def run_self_test() -> int:
    jurisdictions = load_jurisdictions()
    brackets = load_weight_brackets()
    combined = json.loads(COMBINED_JSON.read_text(encoding="utf-8"))

    # 1. Jurisdiction count and US/CA split
    assert len(jurisdictions) == 58, f"Expected 58 jurisdictions, got {len(jurisdictions)}"
    us_rows = [j for j in jurisdictions.values() if j["country"] == "US"]
    ca_rows = [j for j in jurisdictions.values() if j["country"] == "CA"]
    assert len(us_rows) == 48, f"Expected 48 US states, got {len(us_rows)}"
    assert len(ca_rows) == 10, f"Expected 10 CA provinces, got {len(ca_rows)}"
    assert len(combined["jurisdictions"]) == 58

    # 2. Verify CSV <-> JSON parity for all 58 jurisdictions
    for item in combined["jurisdictions"]:
        csv_row = jurisdictions[item["code"]]
        for key in (
            "diesel_rate_usd_gal",
            "gasoline_rate_usd_gal",
            "cng_rate_usd_gal",
            "lng_rate_usd_gal",
            "diesel_surcharge_usd_gal",
            "gasoline_surcharge_usd_gal",
            "all_in_diesel_rate_usd_gal",
            "weight_distance_rate_80k_usd_mi",
            "combined_tax_per_1000mi_80k_6_5mpg_usd",
        ):
            assert abs(csv_row[key] - item[key]) < 1e-6, f"Mismatch on {item['code']}.{key}"

    # 3. Verify 3 surcharge states & 5 weight-distance states
    surcharge_codes = {j["code"] for j in jurisdictions.values() if j["diesel_surcharge_usd_gal"] > 0}
    assert surcharge_codes == {"IN", "KY", "VA"}, f"Unexpected surcharge states: {surcharge_codes}"
    assert abs(jurisdictions["IN"]["diesel_surcharge_usd_gal"] - 0.210) < 1e-6
    assert abs(jurisdictions["VA"]["diesel_surcharge_usd_gal"] - 0.148) < 1e-6
    assert abs(jurisdictions["KY"]["diesel_surcharge_usd_gal"] - 0.112) < 1e-6

    wdt_codes = {j["code"] for j in jurisdictions.values() if j["has_weight_distance_tax"]}
    assert wdt_codes == {"CT", "KY", "NM", "NY", "OR"}, f"Unexpected WDT states: {wdt_codes}"
    assert {b["state_code"] for b in brackets} == {"CT", "KY", "NM", "NY", "OR"}
    assert len(brackets) == 29, f"Expected 29 GVW brackets across 5 states, got {len(brackets)}"

    # Verify 80,000-lb bracket lookups
    assert abs(lookup_weight_rate("OR", 80000, brackets) - 0.2286) < 1e-6
    assert abs(lookup_weight_rate("NY", 80000, brackets) - 0.0420) < 1e-6
    assert abs(lookup_weight_rate("KY", 80000, brackets) - 0.0285) < 1e-6
    assert abs(lookup_weight_rate("NM", 80000, brackets) - 0.04378) < 1e-6
    assert abs(lookup_weight_rate("CT", 80000, brackets) - 0.1550) < 1e-6
    assert lookup_weight_rate("KY", 59999, brackets) == 0.0
    assert lookup_weight_rate("NY", 18000, brackets) == 0.0
    assert abs(lookup_weight_rate("CT", 90000, brackets) - 0.1750) < 1e-6

    # 4. Verify summary statistics
    mean_58 = round(statistics.mean(j["diesel_rate_usd_gal"] for j in jurisdictions.values()), 4)
    median_58 = round(statistics.median(j["diesel_rate_usd_gal"] for j in jurisdictions.values()), 4)
    assert abs(mean_58 - 0.3634) < 1e-4, f"Expected 0.3634 mean, got {mean_58}"
    assert abs(median_58 - 0.3190) < 1e-4, f"Expected 0.3190 median, got {median_58}"
    assert abs(jurisdictions["CT"]["combined_tax_per_1000mi_80k_6_5mpg_usd"] - 235.62) < 1e-2
    assert abs(jurisdictions["OR"]["combined_tax_per_1000mi_80k_6_5mpg_usd"] - 228.60) < 1e-2
    assert abs(jurisdictions["CA"]["combined_tax_per_1000mi_80k_6_5mpg_usd"] - 153.23) < 1e-2

    # 5. Verify 5-state Southwest quarterly IFTA return (4,240 mi / 795 gal -> 5.33 MPG -> $28.59 due)
    sw_res = calculate_quarterly_return(
        combined["sample_southwest_quarterly_return"]["trips"],
        jurisdictions,
        fuel_type="diesel",
        quarter="4Q2026",
    )
    assert sw_res["fleet_mpg"] == 5.33, f"Expected 5.33 MPG, got {sw_res['fleet_mpg']}"
    assert sw_res["net_balance_due"] == 28.59, f"Expected $28.59 net due, got {sw_res['net_balance_due']}"
    assert sw_res["separate_weight_tax_states"] == ["NM"]

    # 6. Verify 3-surcharge-state zero-base case ($104.50 mandatory surcharges)
    surcharge_trips = [
        {"state_code": "IN", "total_miles": 1625, "tax_paid_gallons": 250},
        {"state_code": "KY", "total_miles": 1300, "tax_paid_gallons": 200},
        {"state_code": "VA", "total_miles": 1300, "tax_paid_gallons": 200},
        {"state_code": "OH", "total_miles": 1300, "tax_paid_gallons": 200},
        {"state_code": "PA", "total_miles": 975, "tax_paid_gallons": 150},
    ]
    sc_res = calculate_quarterly_return(surcharge_trips, jurisdictions, "diesel", "3Q2026")
    assert sc_res["fleet_mpg"] == 6.50
    assert sc_res["total_base_tax"] == 0.0
    assert sc_res["total_surcharges"] == 104.50
    assert sc_res["net_balance_due"] == 104.50

    # 7. Verify 5-state weight-distance tax calculation (with NY Thruway exemption)
    wdt_res = calculate_weight_distance_taxes(
        gvw_lbs=80000,
        miles_by_state={"OR": 420, "NY": 680, "KY": 540, "NM": 550, "CT": 190},
        ny_thruway_exempt_miles=210,
        brackets=brackets,
    )
    # OR 420*0.2286=96.01, NY (680-210)*0.042=19.74, KY 540*0.0285=15.39, NM 550*0.04378=24.08, CT 190*0.155=29.45 -> 184.67
    assert wdt_res["total_weight_tax_due_usd"] == 184.67, (
        f"Expected $184.67 weight tax, got {wdt_res['total_weight_tax_due_usd']}"
    )

    # 8. Verify pre-tax diesel arbitrage (TX beats IN, NM, AZ, CA; IN beats NM & AZ)
    arb_res = calculate_fuel_arbitrage(
        [
            {"state_code": "CA", "label": "Bakersfield Pilot", "pump_price_usd_gal": 4.85},
            {"state_code": "AZ", "label": "Kingman Love's", "pump_price_usd_gal": 3.69},
            {"state_code": "NM", "label": "Gallup Flying J", "pump_price_usd_gal": 3.58},
            {"state_code": "TX", "label": "Amarillo TA", "pump_price_usd_gal": 3.39},
            {"state_code": "IN", "label": "Gary Petro", "pump_price_usd_gal": 3.82},
        ],
        jurisdictions,
        gallons_per_fill=150,
        annual_miles=110000,
        fleet_mpg=6.5,
    )
    order = [s["state_code"] for s in arb_res["stops"]]
    assert order == ["TX", "IN", "NM", "AZ", "CA"], f"Unexpected arbitrage order: {order}"
    assert arb_res["best_stop"]["pre_tax_net_usd_gal"] == 3.19
    assert arb_res["stops"][1]["pre_tax_net_usd_gal"] == 3.23  # IN ($3.82 - $0.590 base ONLY)
    assert arb_res["max_spread_usd_gal"] == 0.664
    assert arb_res["savings_per_fill_usd"] == 99.60

    # 9. Verify corridor arbitrage CSV row count
    with ARBITRAGE_CSV.open("r", encoding="utf-8", newline="") as f:
        arb_csv_rows = list(csv.DictReader(f))
    assert len(arb_csv_rows) == 15

    print(
        "SELF-TEST PASSED: 58 jurisdictions (48 US + 10 CA), 3 surcharge states (IN/VA/KY), "
        "5 weight-distance states (29 GVW brackets), 15 corridor diesel benchmarks, "
        "quarterly IFTA ($28.59 & $104.50), weight-distance ($184.67), and fuel arbitrage ($0.664/gal spread) verified."
    )
    return 0


def parse_trips_arg(raw: str) -> list[dict[str, Any]]:
    trips = []
    for chunk in raw.split(","):
        parts = [p.strip() for p in chunk.split(":")]
        if len(parts) not in (3, 4):
            raise ValueError(f"Invalid trip token '{chunk}'. Use CODE:MILES:GALLONS[:TAXABLE_MILES]")
        code = parts[0].upper()
        miles = float(parts[1])
        gallons = float(parts[2])
        tax_miles = float(parts[3]) if len(parts) == 4 else miles
        trips.append(
            {
                "state_code": code,
                "total_miles": miles,
                "taxable_miles": tax_miles,
                "tax_paid_gallons": gallons,
            }
        )
    return trips


def parse_stops_arg(raw: str) -> list[dict[str, Any]]:
    stops = []
    for chunk in raw.split(","):
        parts = [p.strip() for p in chunk.split(":")]
        if len(parts) not in (2, 3):
            raise ValueError(f"Invalid stop token '{chunk}'. Use CODE:PUMP_PRICE[:CARD_DISCOUNT]")
        code = parts[0].upper()
        pump = float(parts[1])
        disc = float(parts[2]) if len(parts) == 3 else 0.0
        stops.append(
            {
                "state_code": code,
                "label": f"{code} Stop",
                "pump_price_usd_gal": pump,
                "card_discount_usd_gal": disc,
            }
        )
    return stops


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="2026 North America 58-Jurisdiction IFTA Fuel Tax, Weight-Distance & Diesel Arbitrage CLI"
    )
    parser.add_argument("--self-test", action="store_true", help="Verify all 58 jurisdictions, 5 WDT states, and formulas")
    parser.add_argument("--jurisdiction", type=str, help="Inspect one 2-letter IFTA code (e.g. CA, IN, OR, ON)")
    parser.add_argument("--rank", action="store_true", help="Rank jurisdictions by diesel tax or combined highway tax")
    parser.add_argument(
        "--sort-by",
        choices=["all_in_diesel", "base_diesel", "combined_1000mi_80k"],
        default="combined_1000mi_80k",
    )
    parser.add_argument("--limit", type=int, default=15)
    parser.add_argument("--quarterly-return", action="store_true", help="Compute quarterly IFTA net tax due or credit")
    parser.add_argument("--quarter", type=str, default="4Q2026")
    parser.add_argument("--fuel", choices=["diesel", "gasoline", "cng", "lng"], default="diesel")
    parser.add_argument("--trips", type=str, help='Comma-separated CODE:MILES:GALLONS (e.g. "CA:1130:175,TX:1010:205")')
    parser.add_argument("--fuel-arbitrage", action="store_true", help="Rank stops by true pre-tax diesel cost")
    parser.add_argument("--stops", type=str, help='Comma-separated CODE:PUMP[:DISCOUNT] (e.g. "CA:4.85,TX:3.39,IN:3.82")')
    parser.add_argument("--gallons", type=float, default=150.0)
    parser.add_argument("--annual-miles", type=float, default=110000.0)
    parser.add_argument("--mpg", type=float, default=6.5)
    parser.add_argument("--weight-tax", action="store_true", help="Calculate 5-state weight-distance taxes (OR/NY/KY/NM/CT)")
    parser.add_argument("--gvw", type=int, default=80000)
    parser.add_argument("--or-miles", type=float, default=420.0)
    parser.add_argument("--ny-miles", type=float, default=680.0)
    parser.add_argument("--ny-thruway-exempt", type=float, default=210.0)
    parser.add_argument("--ky-miles", type=float, default=540.0)
    parser.add_argument("--nm-miles", type=float, default=550.0)
    parser.add_argument("--ct-miles", type=float, default=190.0)

    args = parser.parse_args(argv)
    if args.self_test:
        return run_self_test()

    jurisdictions = load_jurisdictions()
    brackets = load_weight_brackets()

    if args.jurisdiction:
        code = args.jurisdiction.strip().upper()
        if code not in jurisdictions:
            print(f"Unknown jurisdiction code: {code}", file=sys.stderr)
            return 2
        info = dict(jurisdictions[code])
        if info["has_weight_distance_tax"]:
            info["weight_distance_brackets"] = [b for b in brackets if b["state_code"] == code]
        print(json.dumps(info, indent=2))
        return 0

    if args.rank:
        key_map = {
            "all_in_diesel": "all_in_diesel_rate_usd_gal",
            "base_diesel": "diesel_rate_usd_gal",
            "combined_1000mi_80k": "combined_tax_per_1000mi_80k_6_5mpg_usd",
        }
        sort_key = key_map[args.sort_by]
        ordered = sorted(jurisdictions.values(), key=lambda j: j[sort_key], reverse=True)[: args.limit]
        print(f"Top {len(ordered)} IFTA jurisdictions by {args.sort_by}:")
        print(f"{'Rank':>4}  {'Code':<4}  {'Jurisdiction':<25} {'Base':>7} {'Surch':>7} {'All-In':>7} {'WDT/mi':>8} {'Comb/1kMi':>10}")
        for idx, j in enumerate(ordered, start=1):
            print(
                f"{idx:>4}  {j['code']:<4}  {j['name']:<25} "
                f"${j['diesel_rate_usd_gal']:>6.4f} ${j['diesel_surcharge_usd_gal']:>6.4f} "
                f"${j['all_in_diesel_rate_usd_gal']:>6.4f} ${j['weight_distance_rate_80k_usd_mi']:>7.5f} "
                f"${j['combined_tax_per_1000mi_80k_6_5mpg_usd']:>9.2f}"
            )
        return 0

    if args.quarterly_return:
        if args.trips:
            trips = parse_trips_arg(args.trips)
        else:
            combined = json.loads(COMBINED_JSON.read_text(encoding="utf-8"))
            trips = combined["sample_southwest_quarterly_return"]["trips"]
        res = calculate_quarterly_return(trips, jurisdictions, args.fuel, args.quarter)
        print(json.dumps(res, indent=2))
        return 0

    if args.fuel_arbitrage:
        if args.stops:
            stops = parse_stops_arg(args.stops)
        else:
            stops = [
                {"state_code": "CA", "label": "Bakersfield Pilot", "pump_price_usd_gal": 4.85},
                {"state_code": "AZ", "label": "Kingman Love's", "pump_price_usd_gal": 3.69},
                {"state_code": "NM", "label": "Gallup Flying J", "pump_price_usd_gal": 3.58},
                {"state_code": "TX", "label": "Amarillo TA", "pump_price_usd_gal": 3.39},
                {"state_code": "IN", "label": "Gary Petro", "pump_price_usd_gal": 3.82},
            ]
        res = calculate_fuel_arbitrage(
            stops, jurisdictions, args.gallons, args.annual_miles, args.mpg
        )
        print(json.dumps(res, indent=2))
        return 0

    if args.weight_tax:
        res = calculate_weight_distance_taxes(
            args.gvw,
            {
                "OR": args.or_miles,
                "NY": args.ny_miles,
                "KY": args.ky_miles,
                "NM": args.nm_miles,
                "CT": args.ct_miles,
            },
            args.ny_thruway_exempt,
            brackets,
        )
        print(json.dumps(res, indent=2))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
