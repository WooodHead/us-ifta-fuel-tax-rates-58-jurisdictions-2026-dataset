# North America 58-Jurisdiction IFTA Fuel Tax Rates, 5-State Weight-Distance Taxes & Diesel Arbitrage Dataset (2026)

An open, MIT-licensed 2026 dataset covering **IFTA diesel, gasoline, CNG, and LNG fuel tax rates across all 58 North American member jurisdictions (48 contiguous U.S. states + 10 Canadian provinces)**, **3 mandatory IFTA surcharge states (IN, VA, KY)**, **5 separate U.S. weight-distance highway tax schedules (OR, NY HUT, KY KYU, NM WDT, CT HUT)**, and **interstate pre-tax diesel pump benchmarks**.

Every table ships as plain-text CSV (`RFC 4180`) and UTF-8 JSON and is verified with a zero-dependency Python 3 CLI (`scripts/analyze_ifta.py --self-test`).

- **IFTA Coverage:** All 48 contiguous U.S. states + 10 Canadian provinces (58 total jurisdictions; excludes non-IFTA AK, HI, DC, YT, NT, NU)
- **Weight-Distance Coverage:** Complete 2026 GVW bracket tables (29 brackets) for Oregon, New York, Kentucky, New Mexico, and Connecticut
- **Effective Year:** 2026
- **Currency & Units:** USD per U.S. gallon (Canadian provinces converted using quarterly Bank of Canada rates; metric constants `1.60934 km/mi` and `3.78541 L/US gal`)
- **Formats:** CSV and JSON
- **License:** [MIT](LICENSE)

---

## Repository Contents

| Path | Records | Description |
| :--- | ---: | :--- |
| `data/ifta-58-jurisdictions-2026.csv` | 58 | All 48 U.S. states + 10 Canadian provinces with 2026 diesel, gasoline, CNG, and LNG base rates, IN/VA/KY surcharges, all-in diesel rate, IFTA diesel tax per 1,000 miles at 6.5 MPG, 80,000-lb weight-distance rate per mile, combined highway tax per 1,000 miles, sample retail pump prices, and filing notes |
| `data/us-5-state-weight-distance-tax-brackets-2026.csv` | 29 | Full 2026 GVW weight brackets (`18,001` to `105,500` lbs), per-mile rates, filing cadences, NY Thruway / OR diesel rules, and official state portal URLs for OR, NY, KY, NM, and CT |
| `data/us-diesel-corridor-arbitrage-benchmarks-2026.csv` | 15 | Retail diesel pump prices vs. true pre-tax diesel cost (`Pump Price - Base IFTA Diesel Tax`) across 15 major U.S. and Canadian freight jurisdictions |
| `data/ifta-58-jurisdictions-and-weight-tax-2026.json` | Combined | Unified UTF-8 JSON with summary statistics, 2026 quarterly filing deadlines, all 58 jurisdictions, 29 weight-distance brackets, 15 diesel corridor benchmarks, Southwest sample return, and verified primary source links |
| `scripts/analyze_ifta.py` | CLI + module | Zero-dependency Python 3 validator and calculator (`--self-test`, `--jurisdiction`, `--rank`, `--quarterly-return`, `--fuel-arbitrage`, `--weight-tax`) |

---

## 2026 Benchmark Highlights

Across all 58 North American IFTA jurisdictions in 2026:

- **58-Jurisdiction Base Diesel Average:** `$0.3634/gal` (median `$0.3190/gal`)
- **48 U.S. States Base Diesel Average:** `$0.3464/gal` (`$0.3562/gal` including IN/VA/KY surcharges; median `$0.3100/gal`)
- **10 Canadian Provinces Diesel Average:** `$0.4450/US-gal eq.` (median `$0.4145/US-gal eq.`), roughly `28%` above the U.S. base mean
- **U.S. Reference Retail Diesel Average:** `$3.78/gal` (corridor samples spanning `$3.39` in TX to `$4.85` in CA)
- **Three Mandatory Surcharge States:** Indiana (`$0.210/gal`), Virginia (`$0.148/gal`), and Kentucky (`$0.112/gal` diesel / `$0.048/gal` gasoline) bill surcharges on **100% of taxable gallons burned in-state**, never netted against fuel purchased at the pump.

### Table 1: Top 10 Highest Combined State Highway Tax Burdens per 1,000 Miles (80,000 lbs GVW, 6.50 MPG)

When combining IFTA diesel fuel taxes (base + surcharge) with separate non-IFTA weight-distance taxes at `80,000 lbs` and `6.50 MPG` (`153.85 gal / 1,000 mi`), **Connecticut** and **Oregon** surpass **California**:

| Rank | Jurisdiction | Base Diesel | IFTA Surcharge | IFTA / 1,000 mi | Weight-Distance (80k lbs) | Combined / 1,000 mi | Combined / Mile |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | **Connecticut (CT)** | `$0.5240` | `$0.0000` | `$80.62` | `$0.15500/mi` (`$155.00`) | **`$235.62`** | `$0.2356` |
| 2 | **Oregon (OR)** | `$0.0000` | `$0.0000` | `$0.00` | `$0.22860/mi` (`$228.60`) | **`$228.60`** | `$0.2286` |
| 3 | **California (CA)** | `$0.9960` | `$0.0000` | `$153.23` | `$0.00000/mi` (`$0.00`) | **`$153.23`** | `$0.1532` |
| 4 | **British Columbia (BC)** | `$0.8710` | `$0.0000` | `$134.00` | `$0.00000/mi` (`$0.00`) | **`$134.00`** | `$0.1340` |
| 5 | **Indiana (IN)** | `$0.5900` | `$0.2100` | `$123.08` | `$0.00000/mi` (`$0.00`) | **`$123.08`** | `$0.1231` |
| 6 | **Illinois (IL)** | `$0.7790` | `$0.0000` | `$119.85` | `$0.00000/mi` (`$0.00`) | **`$119.85`** | `$0.1199` |
| 7 | **Pennsylvania (PA)** | `$0.7410` | `$0.0000` | `$114.00` | `$0.00000/mi` (`$0.00`) | **`$114.00`** | `$0.1140` |
| 8 | **New York Non-Thruway (NY)** | `$0.4155` | `$0.0000` | `$63.92` | `$0.04200/mi` (`$42.00`) | **`$105.92`** | `$0.1059` |
| 9 | **Quebec (QC)** | `$0.5510` | `$0.0000` | `$84.77` | `$0.00000/mi` (`$0.00`) | **`$84.77`** | `$0.0848` |
| 10 | **Kentucky (KY)** | `$0.2460` | `$0.1120` | `$55.08` | `$0.02850/mi` (`$28.50`) | **`$83.58`** | `$0.0836` |

*Note: New York State Thruway toll miles are exempt from NY HUT weight tax but remain fully taxable for IFTA. Oregon weight-mile carriers buy diesel ex-tax (`$0.000/gal` IFTA diesel) and report miles separately on Oregon Weight-Mile Tax Table A.*

### Table 2: Core Quarterly IFTA & Pre-Tax Diesel Arbitrage Formulas

```text
1. Fleet MPG (IFTA 2-decimal rule)
   Fleet MPG = round(Total Fleet Miles / Total Tax-Paid Gallons, 2)

2. Per-Jurisdiction Settlement
   Taxable Gallons     = round(Taxable Miles / Fleet MPG, 2)
   Net Taxable Gallons = Taxable Gallons - Tax-Paid Gallons
   Base Tax Due / (Cr) = round(Net Taxable Gallons * Base Fuel Tax Rate, 2)
   Surcharge Due       = round(Taxable Gallons * Surcharge Rate, 2)   # IN, VA, KY only
   Line Total          = Base Tax Due + Surcharge Due

3. Interstate Pre-Tax Diesel Arbitrage
   True Pre-Tax Cost   = (Retail Pump Price - Fuel Card Discount) - State Base IFTA Diesel Tax
   # Never subtract IN/VA/KY surcharges (not collected at the pump); keep OR deduction at $0.000.
```

---

## Quick Start (Python 3, Zero Dependencies)

```bash
# 1. Verify all 58 jurisdictions, 29 weight-distance brackets, and worked filing examples
python3 scripts/analyze_ifta.py --self-test

# 2. Rank top 12 North American jurisdictions by combined highway tax per 1,000 miles (80k lbs, 6.5 MPG)
python3 scripts/analyze_ifta.py --rank --sort-by combined_1000mi_80k --limit 12

# 3. Inspect a single jurisdiction (e.g. Indiana surcharge or New York HUT brackets)
python3 scripts/analyze_ifta.py --jurisdiction IN
python3 scripts/analyze_ifta.py --jurisdiction NY

# 4. Run the default 5-state Southwest quarterly IFTA return (CA, NV, AZ, NM, TX -> 5.33 MPG, $28.59 due)
python3 scripts/analyze_ifta.py --quarterly-return

# 5. Calculate custom quarterly IFTA return across any member states
python3 scripts/analyze_ifta.py --quarterly-return --quarter 3Q2026 \
  --trips "IN:1625:250,KY:1300:200,VA:1300:200,OH:1300:200,PA:975:150"

# 6. Rank corridor diesel stops by true pre-tax cost (optional card discount after second colon)
python3 scripts/analyze_ifta.py --fuel-arbitrage \
  --stops "CA:4.85,AZ:3.69,NM:3.58,TX:3.39,IN:3.82,PA:4.19:0.30" --gallons 150 --mpg 6.5

# 7. Calculate 5-state weight-distance taxes (OR, NY with Thruway deduction, KY, NM, CT)
python3 scripts/analyze_ifta.py --weight-tax --gvw 80000 \
  --or-miles 420 --ny-miles 680 --ny-thruway-exempt 210 --ky-miles 540 --nm-miles 550 --ct-miles 190
```

---

## Interactive Calculators & Companion Tools

For browser-local ELD and fuel-card CSV merging, printable CPA filing packets, interactive rate filtering, and related transport or trade calculators:

- **[FleetTax Desk](https://fleettax.windseed.app/)** — Browser-local IFTA quarterly return calculator, 58-jurisdiction rate directory, 5-state weight-distance tax estimator, and pre-tax diesel stop ranker.
  - [58-Jurisdiction 2026 IFTA Rate Matrix](https://fleettax.windseed.app/rates) — Filter all 48 U.S. states and 10 Canadian provinces across diesel, gasoline, CNG, LNG, and surcharges.
  - [2026 North America 58-Jurisdiction IFTA Research Report](https://fleettax.windseed.app/guides/us-58-jurisdiction-ifta-diesel-tax-rates-2026-research-report) — Full statistical breakdown, worked Southwest and surcharge case studies, and audit checklist.
  - [How to Find the Cheapest Diesel After IFTA Fuel Tax](https://fleettax.windseed.app/guides/cheapest-diesel-after-ifta-tax) — Pre-tax pump math, fuel-card discount stacking, and the four arbitrage exceptions.
  - [The 5 U.S. Weight-Distance Taxes Outside IFTA](https://fleettax.windseed.app/guides/five-state-weight-distance-taxes-guide) — OR Weight-Mile, NY HUT, KY KYU, NM WDT, and CT HUT rules and portals.
  - [2026 IFTA Quarterly Filing Deadlines & Interest Rules](https://fleettax.windseed.app/guides/ifta-quarterly-deadlines-2026) — Exact 2026 statutory due dates and late-filing penalty rules.
- **[EVCharge Desk](https://evcharge.windseed.app/)** — U.S. 51-state electric vehicle charging cost, Level 2 home charger ROI, and 5-year EV vs. gas comparison workbench.
- **[TradeProfit Desk](https://tradeprofit.windseed.app/)** — Cross-border landed cost, freight density, and import margin calculators for shippers and sellers.
- **[WindSeed Web Tools Directory](https://windseed.app/web-tools)** — Full directory of browser-local logistics, energy, finance, and developer calculators.

---

## Primary Official Sources

- [IFTA, Inc. — Official Quarterly Tax Rate Matrix](https://www.iftach.org/taxmatrix4/)
- [IFTA, Inc. — Quarterly Rate Matrix Data Download](https://www.iftach.org/taxmatrix4/TaxDownload.php)
- [California CDTFA — Diesel Fuel Tax Program & Rates](https://www.cdtfa.ca.gov/taxes-and-fees/diesel-fuel-tax.htm)
- [Indiana DOR — Motor Carrier Services (IFTA & Surcharge)](https://www.in.gov/dor/motor-carrier-services/)
- [Ontario Ministry of Finance — International Fuel Tax Agreement](https://www.ontario.ca/document/international-fuel-tax-agreement)
- [Alberta Tax and Revenue Administration — IFTA Program](https://www.alberta.ca/international-fuel-tax-agreement)
- [Oregon ODOT — Weight-Mile Tax Forms & Rate Tables](https://www.oregon.gov/ODOT/MCT/Pages/FormsandTables.aspx)
- [New York DTF — Highway Use Tax (HUT)](https://www.tax.ny.gov/bus/hut/huidx.htm)
- [Kentucky KYTC — Weight Distance Tax (KYU)](https://drive.ky.gov/Motor-Carriers/Pages/KYU.aspx)
- [New Mexico TRD — Weight-Distance Tax](https://www.tax.newmexico.gov/businesses/weight-distance-tax/)
- [Connecticut DRS — Highway Use Fee (HUT)](https://portal.ct.gov/drs/taxes/highway-use-fee/highway-use-fee)

---

## Disclaimer

Tax rates in this repository are compiled as an open 2026 reference dataset for analysis, budgeting, and route modeling. Always verify active quarterly base rates, surcharge updates, and Bank of Canada exchange rates directly against [IFTA, Inc.](https://www.iftach.org/taxmatrix4/) and your base jurisdiction's official filing portal before submitting statutory returns.
