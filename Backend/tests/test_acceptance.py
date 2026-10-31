"""Acceptance tests for FreightX AI v2. They call the RUNNING API (default http://127.0.0.1:8010), so start the backend first.
Run:  python -m Backend.tests.test_acceptance            (exit code 1 if any test fails)"""
import os, sys, math, json, random, string
import requests

BASE = os.environ.get("FX_BASE", "http://127.0.0.1:8010"); S = requests.Session(); RESULTS = []
LINEAGE_KEY = "multi-factor econometric modeling across UN Comtrade, World Bank, Baltic Exchange"

def call(m, p, tok=None, **k):
    return S.request(m, BASE + p, headers={"Authorization": "Bearer " + tok} if tok else {}, timeout=180, **k)

def test(name):
    def deco(fn):
        try: fn(); RESULTS.append((name, True, "")); print("PASS", name)
        except AssertionError as e: RESULTS.append((name, False, str(e))); print("FAIL", name, "->", e)
        except Exception as e: RESULTS.append((name, False, repr(e))); print("ERROR", name, "->", repr(e))
        return fn
    return deco

email = "acc_%s@example.com" % "".join(random.choices(string.ascii_lowercase, k=8))
tok = call("POST", "/auth/register", json={"full_name": "Acceptance Tester", "email": email, "password": "Abcdef12"}).json()["access_token"]
BASEIN = {"origin": "Indonesia", "destination": "Paradip", "distance_nm": 2900, "cargo_type": "Thermal coal", "tonnage": 60000, "vessel_type": "Supramax", "transport_mode": "Bulk carrier (sea)", "shipment_month": "2024-10", "bdi": 1650, "usd_inr": 83.5, "charter_type": "Voyage charter", "annual_volume_t": 360000}
def predict(**kw):
    r = call("POST", "/predict", tok, json=dict(BASEIN, **kw)); return r
def ok(**kw):
    r = predict(**kw); assert r.status_code == 200, (r.status_code, r.text[:200]); return r.json()

# fetch the dataset-consistent market values for the sample so the sample is not flagged as a manual override
ctx = call("GET", "/context", tok, params={"origin": "Indonesia", "destination": "Paradip", "cargo_type": "Thermal coal", "month": "2024-10"}).json()
BASEIN["bdi"], BASEIN["usd_inr"] = ctx["display"]["bdi"]["value"], ctx["display"]["usd_inr"]["value"]

@test("1. sample shipment: total = unrounded rate x quantity, units and currency stated")
def _():
    r = ok(); assert abs(r["predicted_total_usd"] - r["rate_exact"] * 60000) < 1.0, (r["predicted_total_usd"], r["rate_exact"] * 60000)
    assert r["predicted_rate_usd_per_tonne"] == round(r["rate_exact"], 2); assert r["currency"] == "USD" and "tonne" in r["units"]["rate"]
    assert r["lower_usd_per_tonne"] <= r["rate_exact"] <= r["upper_usd_per_tonne"]; assert "x" in r["calculation"] and "USD" not in "" and str(round(r["rate_exact"], 4)) in r["calculation"]
    for o in r["recommendation"]["options"]: assert abs(o["total_exact"] - o["rate_exact"] * 60000) < 1e-6

@test("2. container and multimodal modes are rejected, never silently priced as dry bulk")
def _():
    for m in ("Container (sea)", "Multimodal (sea + rail)"):
        r = predict(transport_mode=m); assert r.status_code == 422 and "not supported" in r.json()["detail"], r.text[:200]
    opts = call("GET", "/meta/options", tok).json()["modes"]; assert [m["supported"] for m in opts] == [True, False, False]

@test("3. vessel-port infeasibility is flagged or rejected; infeasible options are never recommended")
def _():
    r = ok(destination="Haldia", tonnage=50000, vessel_type="Supramax", annual_volume_t=300000); cap = [o for o in r["recommendation"]["options"] if o["vessel"] == "Capesize"]
    assert cap and all(not o["feasible"] and "cannot call" in o["reason"] for o in cap) and r["recommendation"]["best"]["feasible"]
    r = ok(destination="Chennai / Ennore", tonnage=60000); assert [o for o in r["recommendation"]["options"] if o["vessel"] == "Capesize" and o["feasible"]] == []
    r = predict(destination="Haldia", tonnage=400000); assert r.status_code == 422

@test("4. cargo larger than one vessel: multi-lifting alternative is calculated and compared")
def _():
    r = ok(tonnage=120000, vessel_type="Automatic", annual_volume_t=720000); ops = r["recommendation"]["options"]
    multi = [o for o in ops if o["multi"] and o["charter"] == "Voyage charter"]; assert {o["vessel"] for o in multi} >= {"Supramax", "Panamax"}, [o["vessel"] for o in multi]
    for o in multi: assert o["liftings"] >= 2 and o["utilisation_pct"] <= 100 and o["feasible"] and abs(o["total_exact"] - o["rate_exact"] * 120000) < 1e-3
    assert any(o["vessel"] == "Capesize" and not o["multi"] for o in ops)

@test("5. every profile ranks candidates by its configured objective")
def _():
    kw = dict(vessel_type="Automatic", tonnage=45000, annual_volume_t=270000)
    c = ok(profile="lowest_cost", **kw)["recommendation"]; feas = [o for o in c["options"] if o["feasible"]]; assert c["best"]["rate_exact"] == min(o["rate_exact"] for o in feas)
    r = ok(profile="lowest_risk", **kw)["recommendation"]; feas = [o for o in r["options"] if o["feasible"]]; cheap = min(o["rate_exact"] for o in feas)
    pool = [o for o in feas if o["rate_exact"] <= cheap * 1.25]; assert r["best"]["buyer_risk_pct"] == min(o["buyer_risk_pct"] for o in pool) and r["best"]["rate_exact"] <= cheap * 1.25
    b = ok(profile="balanced", **kw)["recommendation"]; feas = [o for o in b["options"] if o["feasible"]]; w = b["weights"]
    def sc(o, grp):
        n = lambda k: (o[k] - min(x[k] for x in grp)) / ((max(x[k] for x in grp) - min(x[k] for x in grp)) or 1)
        return w["cost"] * n("rate_exact") + w["time"] * n("transit_days") + w["risk"] * n("buyer_risk_pct")
    best = min(feas, key=lambda o: sc(o, feas)); assert (best["vessel"], best["charter"]) == (b["best"]["vessel"], b["best"]["charter"]), (best["vessel"], best["charter"], b["best"]["vessel"], b["best"]["charter"])
    assert abs(w["cost"] + w["time"] + w["risk"] - 1) < 1e-9

@test("6. badges (lowest cost / fastest / lowest risk) are only on options that really are")
def _():
    rec = ok(vessel_type="Automatic")["recommendation"]; feas = [o for o in rec["options"] if o["feasible"]]
    for key, badge in (("rate_exact", "Lowest cost"), ("transit_days", "Fastest"), ("buyer_risk_pct", "Lowest risk")):
        m = min(o[key] for o in feas)
        for o in rec["options"]:
            if badge in o["badges"]: assert o[key] == m, (badge, o["vessel"], o["charter"])
        assert any(badge in o["badges"] for o in feas)

@test("7. stale data is labelled; within-range months are not; nothing is claimed live")
def _():
    f = ok(shipment_month="2026-10", bdi=ctx["display"]["bdi"]["value"]); assert f["context"]["stale_months"] > 0 and f["context"]["live_data"] is False
    assert any(w.startswith("STALE DATA") for w in f["warnings"]) and f["context"]["latest_data_month"] == "2024-12"
    assert all(o["stale_months"] > 0 for o in f["context"]["observations"].values()) and f["context"]["observations"]["bdi"]["observed_month"] == "2024-12"
    p = ok(shipment_month="2024-06", bdi=call("GET", "/context", tok, params={"origin": "Indonesia", "destination": "Paradip", "cargo_type": "Thermal coal", "month": "2024-06"}).json()["display"]["bdi"]["value"])
    assert p["context"]["stale_months"] == 0 and p["context"]["observations"]["bdi"]["observed_month"] == "2024-05" and not any(w.startswith("STALE") for w in p["warnings"])

@test("8. interval comes from the calibrated model card, is separate from delay probability")
def _():
    r = ok(); card = call("GET", "/model/info", tok).json(); assert r["interval"]["level"] == 0.8 and r["interval"]["coverage_on_holdout"] == card["interval"]["coverage_test"]
    assert r["upper_usd_per_tonne"] > r["lower_usd_per_tonne"] and "not a probability of delay" in r["interval"]["meaning"].lower() and 0 <= r["delay"]["probability_pct"] <= 100 and "definition" in r["delay"]

@test("9. explanation reconciles with the prediction and uses the selected shipment")
def _():
    r = ok(origin="Australia", distance_nm=5100, tonnage=60000, vessel_type="Capesize", cargo_type="Coking coal"); ex = r["explanation"]
    assert ex["reconciles"] and abs(ex["base_value"] + sum(c["impact"] for c in ex["contributions"]) - ex["prediction"]) < 0.005
    assert abs(ex["prediction"] - r["pick"]["rate_exact"]) < 0.01, (ex["prediction"], r["pick"]["rate_exact"])
    labels = " ".join(c["label"] for c in ex["contributions"]); assert all(x in labels for x in ("Global Price Benchmark", "Baltic Dry Index Market Volatility", "Currency Fluctuation USD/INR", "Port Congestion / Traffic Volume"))
    assert r["inputs"]["origin"] == "Australia" and r["inputs"]["vessel_type"] == "Capesize" and r["pick"]["vessel"] == "Capesize" and r["inputs"]["cargo_type"] == "Coking coal"

@test("10. five agent steps, populated from the actual run")
def _():
    t = ok()["recommendation"]["trace"]; assert len(t) == 5 and all(len(x["detail"]) > 40 for x in t)
    assert t[0]["step"].startswith("Shipment input validation") and t[4]["step"].startswith("Final recommendation") and "Paradip" in t[0]["detail"]

@test("11. constraints: budget, delay-risk limit and arrival date are applied and flagged")
def _():
    r = ok(vessel_type="Automatic", max_budget_usd_t=5); assert any("No option meets" in w for w in r["warnings"]) and all("over budget" in o["constraint_flags"] for o in r["recommendation"]["options"] if o["feasible"])
    r = ok(vessel_type="Automatic", required_arrival="2024-10-05"); assert any("after your required arrival" in f for o in r["recommendation"]["options"] for f in o["constraint_flags"])
    r = ok(vessel_type="Automatic", max_delay_risk_pct=1); assert any("delay risk above" in f for o in r["recommendation"]["options"] for f in o["constraint_flags"])
    assert predict(required_arrival="2024-09-01").status_code == 422 and predict(shipment_month="2024-13").status_code == 422

@test("12. manual overrides are flagged; out-of-range inputs are warned")
def _():
    r = ok(bdi=BASEIN["bdi"] * 1.5); assert r["overrides"] and r["overrides"][0]["field"] == "Baltic Dry Index" and any("Manual override" in w for w in r["warnings"])
    r = ok(bdi=5900); assert any("outside the range the models were trained on" in w for w in r["warnings"])

@test("13. landed view is partial, in USD, and reconciles")
def _():
    r = ok(vessel_type="Automatic", procurement_usd_t=110); l = r["landed"]; best = r["recommendation"]["best"]
    assert l["currency"] == "USD" and "NOT a full landed cost" in l["note"] and abs(l["landed_total_usd"] - (110 + best["rate_exact"]) * 60000) < 2 and l["excluded"] and l["break_even"]
    assert ok()["landed"] is None

@test("14. reports carry the data lineage footer and warnings")
def _():
    r = ok(); pdf = call("GET", "/predictions/%s/report.pdf" % r["id"], tok); csv = call("GET", "/predictions/%s/report.csv" % r["id"], tok)
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"; assert LINEAGE_KEY in csv.text and "Warnings and limitations" in csv.text and "observed" in csv.text

@test("15. RL: user-chosen profiles are excluded from learning; feedback and rewards work")
def _():
    r = ok(profile="balanced"); assert r["recommendation"]["profile_source"] == "user" and r["recommendation"]["propensity"] == 1.0 and not r["recommendation"]["exploration"]
    a = ok(profile="auto"); assert a["recommendation"]["profile_source"] == "policy"
    fb = call("POST", "/rl/feedback/" + a["id"], tok, json={"used": True, "satisfaction": 4, "actual_cost_usd_per_tonne": a["recommendation"]["best"]["rate_exact"], "actual_transit_days": a["recommendation"]["best"]["transit_days"], "delayed": False, "actual_vessel": a["recommendation"]["best"]["vessel"], "actual_charter": a["recommendation"]["best"]["charter"]})
    assert fb.status_code == 200 and fb.json()["reward"] is not None

print("\n%d passed, %d failed" % (sum(1 for r in RESULTS if r[1]), sum(1 for r in RESULTS if not r[1])))
for n, okk, m in RESULTS:
    if not okk: print(" - FAILED:", n, m)
sys.exit(0 if all(r[1] for r in RESULTS) else 1)
