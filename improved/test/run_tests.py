"""Tests. python3 test/run_tests.py [--code <code folder>]  (exit 1 on any failure)

1. Hand case: three Sub-Saharan countries and one other, three sectors, four occupations; every expected number worked
   out by hand below.
2. The Box 2 formula on values printed by Acemoglu (2024), the source footnote 4 of the paper says it follows.
3. Made-up files from test/make_fake.py: an independent loop over the files recomputes every country's TFP, and the bars
   must add up.
Printed targets appear only here, never in code/.
"""
import argparse
import importlib
import os
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []
LINES = []


def check(name, got, want, tol=1e-6):
    ok = abs(got - want) <= tol
    LINES.append(f"{'PASS' if ok else 'FAIL'}  {name}: ours {got:.6f}, expected {want:.6f}")
    if not ok:
        FAILS.append(name)


def write(folder, files):
    os.makedirs(folder, exist_ok=True)
    for name, text in files.items():
        with open(os.path.join(folder, name), "w") as f:
            f.write(text.strip() + "\n")


HAND = {
    "occupations.csv": """isco08_code,aioe,caioe
11,2.0,1.0
24,1.5,-1.0
61,-1.0,0.0
92,-2.0,0.5""",
    "employment.csv": """country_iso3,sector,isco08_code,employment
XAA,A,61,80
XAA,A,92,20
XAA,C,24,30
XAA,C,92,70
XAA,K,11,60
XAA,K,24,20
XAA,K,92,20
XAA,K,61,
XAB,A,61,90
XAB,A,11,10
XAB,C,24,60
XAB,C,61,40
XAB,K,11,50
XAB,K,92,50
XAC,A,61,100
XAC,C,11,20
XAC,C,92,80
XAC,K,24,90
XAC,K,92,10
XZZ,A,61,50
XZZ,C,24,50
XZZ,C,92,50
XZZ,K,11,100""",
    "sectors.csv": """sector,sector_group,task_cost_saving,labor_share
A,agriculture,0.10,0.5
C,industry,0.30,0.6
K,services,0.40,0.7""",
    "adoption.csv": """country_iso3,sector,adoption_rate
XAA,,0.05
XAA,K,0.10
XAB,,0.08
XAC,,0.02
XZZ,,0.20""",
    "output.csv": """country_iso3,sector,gross_output
XAA,A,40
XAA,C,50
XAA,K,60
XAB,A,20
XAB,C,30
XAB,K,40
XAC,A,100
XAC,C,150
XAC,K,100
XZZ,A,100
XZZ,C,500
XZZ,K,900""",
    "countries.csv": """country_iso3,country_name,region,gdp,gdp_weight,capital_income_share
XAA,A land,SSA,100,100,0.5
XAB,B land,SSA,50,300,0.4
XAC,C land,SSA,200,100,0.3
XZZ,Z land,EUR,1000,1000,0.4""",
    "scenarios.csv": """channel,sector_rule,parameter,operation,value
broader_exposure,low_exposure_nonagri,adoption_allowed,set,1
broader_exposure,low_exposure_nonagri,exposure,multiply,1.5
faster_adoption,all,adoption_rate,set_at_least,0.2
agricultural_productivity,agriculture,adoption_allowed,set,1
agricultural_productivity,agriculture,task_cost_saving,multiply,2""",
}
# Hand arithmetic. Median AIOE over 4 occupations = (1.5 - 1.0)/2 = 0.25: 11 and 24 high exposure.
# Median C-AIOE among them = 0: 11 high complementarity, 24 low complementarity. Exposure = share in 11 or 24.
# Blank cell XAA,K,61 dropped. Exposure: XAA A 0, C .3, K .8; XAB A .1, C .6, K .5; XAC A 0, C .2, K .9.
# Low exposure (< .5): XAA A,C; XAB A; XAC A,C. Domar: XAA .4 .5 .6; XAB .4 .6 .8; XAC .5 .75 .5.
# Current: XAA K .6*.8*.10*.4 = .0192; XAB C .6*.6*.08*.3 + K .8*.5*.08*.4 = .02144; XAC K .5*.9*.02*.4 = .0036.
CUR = {"XAA": 1.92, "XAB": 2.144, "XAC": 0.36}
# + broader: XAA C .5*.45*.05*.3 = .003375; XAC C .75*.3*.02*.3 = .00135.
# + faster (adoption >= .2): XAA .6*.8*.2*.4 + .5*.45*.2*.3 = .0519; XAB .6*.6*.2*.3 + .8*.5*.2*.4 = .0536;
#   XAC .5*.9*.2*.4 + .75*.3*.2*.3 = .0495.
# + agriculture (saving .2): XAB A .4*.1*.2*.2 = .0016; XAA and XAC agriculture have exposure 0.
CONS = {"XAA": 5.19, "XAB": 5.52, "XAC": 4.95}
SK = {"XAA": 0.5, "XAB": 0.4, "XAC": 0.3}
W = {"XAA": 100, "XAB": 300, "XAC": 100}


def wmean(d):
    return sum(d[k] * W[k] for k in d) / sum(W.values())


def test_hand(model, settings, tmp):
    folder = os.path.join(tmp, "hand")
    write(folder, HAND)
    data, _ = model.load_inputs(folder)
    r = model.run_model(data, settings.resolve([]))
    pc = r["per_country"]
    for c in CUR:
        check(f"hand current TFP {c}", pc.loc[c, "tfp:current_conditions"], CUR[c])
        check(f"hand consolidated TFP {c}", pc.loc[c, f"tfp:{r['consolidated']}"], CONS[c])
        check(f"hand consolidated GDP {c}", pc.loc[c, f"gdp:{r['consolidated']}"], CONS[c] / (1 - SK[c]))
    b = r["bars"].set_index(["measure", "bar"]).value
    check("hand bar current, weighted mean", b[("tfp", "current_conditions")], wmean(CUR))  # 1.7424
    check("hand bar broader exposure", b[("tfp", "broader_exposure")], 0.0945)
    check("hand bar faster adoption", b[("tfp", "faster_adoption")], 3.4071)
    check("hand bar agricultural productivity", b[("tfp", "agricultural_productivity")], 0.096)
    check("hand bar consolidated TFP", b[("tfp", "consolidated")], wmean(CONS))  # 5.34
    gdp = {c: CONS[c] / (1 - SK[c]) for c in CONS}
    check("hand bar consolidated GDP", b[("gdp", "consolidated")], wmean(gdp))
    check("hand bar capital accumulation", b[("gdp", "capital_accumulation")], wmean(gdp) - wmean(CONS))
    # median switch
    rm = model.run_model(data, settings.resolve(["region_statistic=median"]))
    bm = rm["bars"].set_index(["measure", "bar"]).value
    check("hand median current", bm[("tfp", "current_conditions")], 1.92)
    check("hand median consolidated", bm[("tfp", "consolidated")], 5.19)
    # one channel at a time: faster adoption alone = (3.84 + 3*5.36 + 3.6)/5 - 1.7424
    ro = model.run_model(data, settings.resolve(["decomposition=one_at_a_time"]))
    bo = ro["bars"].set_index(["measure", "bar"]).value
    check("hand one-at-a-time faster adoption", bo[("tfp", "faster_adoption")], 2.9616)
    check("hand one-at-a-time agriculture", bo[("tfp", "agricultural_productivity")], 0.0384)
    check("hand one-at-a-time consolidated unchanged", bo[("tfp", "consolidated")], 5.34)
    blank = [v for n, v, _ in r["checks"] if n == "employment cells blank"][0]
    check("hand blank employment cells counted", blank, 1)
    # added at the second check: the low-exposure class is fixed under current conditions; a channel that raises
    # exposure above the threshold (XAA C: 0.3 x 2 = 0.6) must not reclassify the sector
    sc2 = data["scenarios"].copy()
    sc2.loc[sc2.parameter == "exposure", "value"] = 2.0
    st = model.apply_channels(r["cells"], sc2, ["broader_exposure"])
    # low at current conditions: XAA A, C; XAB A; XAC A, C; XZZ A = 6 cells
    check("hand low-exposure class kept after exposure is raised", float(st.low_exposure.sum()), 6.0)
    # added at the second check: an occupation exactly at the median AIOE is low exposure unless at_median=high
    occ3 = {"occupations": pd.DataFrame({"isco08_code": ["11", "24", "92"], "aioe": [1.0, 0.0, -1.0], "caioe": [0.0, 0.0, 0.0]})}
    for sw, want in (("low", 1.0), ("high", 2.0)):
        o, _, _ = model.classify_occupations(occ3, None, settings.resolve([f"at_median={sw}"]))
        check(f"hand occupation at the median, at_median={sw}: high-exposure count", float(o.high_exposure.sum()), want)


def test_acemoglu(model, settings, tmp):
    """Acemoglu (2024), NBER WP 32487: 20% of tasks exposed, 23% profitably adopted, 14.4% overall cost savings
    give 0.66% TFP over ten years; capital share 0.43 gives GDP 1.16% (PDF pages 6 and 36 of NBER WP 32487)."""
    folder = os.path.join(tmp, "acemoglu")
    write(folder, {
        "occupations.csv": "isco08_code,aioe,caioe\n11,1,0\n92,-1,0",
        "employment.csv": "country_iso3,sector,isco08_code,employment\nUSA,X,11,20\nUSA,X,92,80",
        "sectors.csv": "sector,sector_group,task_cost_saving,labor_share\nX,all,0.144,1",
        "adoption.csv": "country_iso3,sector,adoption_rate\nUSA,,0.23",
        "output.csv": "country_iso3,sector,gross_output\nUSA,X,1",
        "countries.csv": "country_iso3,country_name,region,gdp,gdp_weight,capital_income_share\nUSA,US,US,1,1,0.43",
        "scenarios.csv": "channel,sector_rule,parameter,operation,value\nfaster_adoption,all,adoption_rate,multiply,1",
    })
    data, _ = model.load_inputs(folder)
    r = model.run_model(data, settings.resolve(["region_code=US", "no_adoption_low_exposure_baseline=False"]))
    b = r["bars"].set_index(["measure", "bar"]).value
    for m, target in (("tfp", 0.66), ("gdp", 1.16)):
        got = b[(m, "current_conditions")]
        ok = abs(got / target - 1) <= 0.04 and round(got, 2) == target
        LINES.append(f"{'PASS' if ok else 'FAIL'}  Acemoglu printed values, {m}: ours {got:.4f}, printed {target} "
                     f"(within 4 percent and rounds to the printed digits)")
        if not ok:
            FAILS.append(f"acemoglu {m}")


def independent_tfp(folder, settings_d, channels):
    """A second, loop-based version of Box 1 and Box 2, read straight from the files."""
    occ = pd.read_csv(os.path.join(folder, "occupations.csv"), dtype={"isco08_code": str})
    emp = pd.read_csv(os.path.join(folder, "employment.csv"), dtype={"isco08_code": str}).dropna(subset=["employment"])
    sec = pd.read_csv(os.path.join(folder, "sectors.csv")).set_index("sector")
    ad = pd.read_csv(os.path.join(folder, "adoption.csv"))
    out = pd.read_csv(os.path.join(folder, "output.csv"))
    ctry = pd.read_csv(os.path.join(folder, "countries.csv")).set_index("country_iso3")
    sc = pd.read_csv(os.path.join(folder, "scenarios.csv"))
    m1 = float(np.median(occ.aioe))
    high = occ[occ.aioe > m1]
    exposed = set(high.isco08_code)
    tot, ex = {}, {}
    for row in emp.itertuples():
        key = (row.country_iso3, row.sector)
        tot[key] = tot.get(key, 0.0) + row.employment
        if row.isco08_code in exposed:
            ex[key] = ex.get(key, 0.0) + row.employment
    rate = {}
    for row in ad.itertuples():
        if isinstance(row.sector, str) and row.sector:
            rate[(row.country_iso3, row.sector)] = row.adoption_rate
    general = {r.country_iso3: r.adoption_rate for r in ad.itertuples() if not isinstance(r.sector, str)}
    res = {}
    for row in out.itertuples():
        key = (row.country_iso3, row.sector)
        if key not in tot or tot[key] <= 0:
            continue
        e = ex.get(key, 0.0) / tot[key]
        a = rate.get(key, general.get(row.country_iso3))
        sav = sec.loc[row.sector, "task_cost_saving"]
        agri = sec.loc[row.sector, "sector_group"] == "agriculture"
        low = e < settings_d["low_exposure_sector_threshold"]
        allowed = 0.0 if low else 1.0
        for ch in channels:
            for r in sc[sc.channel == ch].itertuples():
                hit = {"all": True, "agriculture": agri, "low_exposure_nonagri": low and not agri}[r.sector_rule]
                if not hit:
                    continue
                if r.parameter == "adoption_allowed":
                    allowed = r.value
                elif r.parameter == "exposure":
                    e = min(1.0, e * r.value)
                elif r.parameter == "adoption_rate":
                    a = min(1.0, max(a, r.value))
                elif r.parameter == "task_cost_saving":
                    sav = sav * r.value
        lam = row.gross_output / ctry.loc[row.country_iso3, "gdp"]
        res[row.country_iso3] = res.get(row.country_iso3, 0.0) + 100 * lam * e * a * allowed * sav
    return res


def test_fake(model, settings, tmp):
    sys.path.insert(0, HERE)
    import make_fake
    folder = os.path.join(tmp, "fake")
    make_fake.main(folder, seed=7)
    s = settings.resolve([])
    data, _ = model.load_inputs(folder)
    r = model.run_model(data, s)
    pc = r["per_country"]
    order = s["channel_order"].split(",")
    for label, chans in (("current_conditions", []), (r["consolidated"], order)):
        ind = independent_tfp(folder, s, chans)
        worst = max(abs(pc.loc[c, f"tfp:{label}"] - v) for c, v in ind.items())
        check(f"made-up files, independent loop, largest gap over countries ({label[:20]})", worst, 0.0, tol=1e-9)
    b = r["bars"].set_index(["measure", "bar"]).value
    parts = sum(b[("tfp", k)] for k in ["current_conditions"] + order)
    check("made-up files, bars add to consolidated", parts, b[("tfp", "consolidated")])
    ssa = pd.read_csv(os.path.join(folder, "countries.csv"))
    ssa = ssa[ssa.region == "SSA"]
    w = ssa.set_index("country_iso3").gdp_weight
    reg = pc[pc.region == "SSA"]
    check("made-up files, weighted mean by hand", b[("tfp", "consolidated")],
          float((reg[f"tfp:{r['consolidated']}"] * w.reindex(reg.index)).sum() / w.reindex(reg.index).sum()))
    check("made-up files, one country without output is left out", len(reg), len(ssa) - 1)
    sk = ssa.set_index("country_iso3").capital_income_share.reindex(reg.index)
    gap = float((reg[f"gdp:{r['consolidated']}"] * (1 - sk) - reg[f"tfp:{r['consolidated']}"]).abs().max())
    check("made-up files, GDP x (1 - sK) equals TFP", gap, 0.0, tol=1e-9)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--code", default=os.path.join(os.path.dirname(HERE), "code"))
    a = p.parse_args()
    sys.path.insert(0, os.path.abspath(a.code))
    model = importlib.import_module("model")
    settings = importlib.import_module("settings")
    with tempfile.TemporaryDirectory() as tmp:
        for t in (test_hand, test_acemoglu, test_fake):
            try:
                t(model, settings, tmp)
            except Exception as e:  # a crash is a failure
                LINES.append(f"FAIL  {t.__name__} crashed: {type(e).__name__}: {e}")
                FAILS.append(t.__name__)
    print("\n".join(LINES))
    print(f"{len(FAILS)} failed" if FAILS else "all passed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
