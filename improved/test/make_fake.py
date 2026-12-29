"""Made-up input files that look like the real ones: same file names and columns, ISIC Rev.4 sections as sectors,
ISCO-08 sub-major groups as occupations, blank employment cells, a few missing cells, and one country with no output row.
Every value is a random draw. No value printed in the paper is used here.

python3 test/make_fake.py <folder> [--seed N]
"""
import argparse
import os

import numpy as np
import pandas as pd

ISIC = list("ABCDEFGHIJKLMNOPQRSTU")
GROUP = {"A": "agriculture", **{k: "industry" for k in "BCDEF"}}
ISCO2 = ["01", "02", "03", "11", "12", "13", "14", "21", "22", "23", "24", "25", "26", "31", "32", "33", "34", "35",
         "41", "42", "43", "44", "51", "52", "53", "54", "61", "62", "63", "71", "72", "73", "74", "75", "81", "82",
         "83", "91", "92", "93", "94", "95", "96"]
REGIONS = {"SSA": 45, "EUR": 20, "WHD": 12, "APD": 10, "MCD": 8}


def main(folder, seed=1):
    rng = np.random.default_rng(seed)
    os.makedirs(folder, exist_ok=True)
    countries = []
    k = 0
    for reg, n in REGIONS.items():
        for _ in range(n):
            code = "X" + chr(65 + k // 26) + chr(65 + k % 26)
            k += 1
            countries.append(dict(country_iso3=code, country_name=f"Country {code}", region=reg))
    c = pd.DataFrame(countries)
    # occupations: information-heavy groups drawn higher on the made-up AIOE scale
    major = np.array([int(x[0]) for x in ISCO2])
    occ = pd.DataFrame(dict(isco08_code=ISCO2,
                            aioe=rng.normal(np.where(major <= 4, 0.6, -0.6) + np.where(major == 0, 0.3, 0), 0.5).round(4),
                            caioe=rng.normal(np.where(major <= 3, 0.4, -0.2), 0.6).round(4)))
    sectors = pd.DataFrame(dict(sector=ISIC, sector_group=[GROUP.get(s, "services") for s in ISIC],
                                task_cost_saving=rng.uniform(0.05, 0.38, len(ISIC)).round(4),
                                labor_share=rng.uniform(0.3, 0.8, len(ISIC)).round(4)))
    emp_rows, out_rows, adopt_rows = [], [], []
    gdp, gdpw, sk = [], [], []
    for _, ct in c.iterrows():
        poor = ct.region == "SSA"
        va_share = rng.dirichlet(np.where(np.array(ISIC) == "A", 6.0 if poor else 1.0, 1.0))
        size = rng.lognormal(3.5 if poor else 6.0, 1.0)
        va = va_share * size
        gdp.append(va.sum())
        gdpw.append(va.sum() * rng.uniform(1.0, 2.5 if poor else 1.3))
        sk.append(rng.uniform(0.28, 0.62))
        for j, sec in enumerate(ISIC):
            if sec in "TU" and rng.random() < 0.5:
                continue  # small sections missing in some countries
            out_rows.append(dict(country_iso3=ct.country_iso3, sector=sec,
                                 gross_output=round(va[j] * rng.uniform(1.2, 2.6), 4)))
            tilt = np.where(major >= 6, 3.0, 1.0) if sec == "A" else np.where(major <= 4, 2.0, 1.0)
            emp = rng.dirichlet(tilt * 0.6) * rng.lognormal(4, 1)
            for o, e in zip(ISCO2, emp):
                if e < 0.02:
                    continue
                val = round(float(e), 3)
                emp_rows.append(dict(country_iso3=ct.country_iso3, sector=sec, isco08_code=o,
                                     employment=np.nan if rng.random() < 0.05 else val))
        adopt_rows.append(dict(country_iso3=ct.country_iso3, sector="",
                               adoption_rate=round(rng.uniform(0.02, 0.12) if poor else rng.uniform(0.1, 0.35), 4)))
        for sec in rng.choice(ISIC, 2, replace=False):
            adopt_rows.append(dict(country_iso3=ct.country_iso3, sector=sec,
                                   adoption_rate=round(rng.uniform(0.01, 0.2), 4)))
    c["gdp"], c["gdp_weight"], c["capital_income_share"] = np.round(gdp, 4), np.round(gdpw, 4), np.round(sk, 4)
    out = pd.DataFrame(out_rows)
    out = out[out.country_iso3 != c.loc[c.region == "SSA", "country_iso3"].iloc[-1]]  # one country lacks output data
    scen = pd.DataFrame([
        dict(channel="broader_exposure", sector_rule="low_exposure_nonagri", parameter="adoption_allowed", operation="set", value=1),
        dict(channel="broader_exposure", sector_rule="low_exposure_nonagri", parameter="exposure", operation="multiply",
             value=round(rng.uniform(1.2, 1.9), 3)),
        dict(channel="faster_adoption", sector_rule="all", parameter="adoption_rate", operation="set_at_least",
             value=round(rng.uniform(0.2, 0.5), 3)),
        dict(channel="agricultural_productivity", sector_rule="agriculture", parameter="adoption_allowed", operation="set", value=1),
        dict(channel="agricultural_productivity", sector_rule="agriculture", parameter="task_cost_saving",
             operation="multiply", value=round(rng.uniform(1.5, 4.0), 3)),
    ])
    occ.to_csv(os.path.join(folder, "occupations.csv"), index=False)
    pd.DataFrame(emp_rows).to_csv(os.path.join(folder, "employment.csv"), index=False)
    sectors.to_csv(os.path.join(folder, "sectors.csv"), index=False)
    pd.DataFrame(adopt_rows).to_csv(os.path.join(folder, "adoption.csv"), index=False)
    out.to_csv(os.path.join(folder, "output.csv"), index=False)
    c.to_csv(os.path.join(folder, "countries.csv"), index=False)
    scen.to_csv(os.path.join(folder, "scenarios.csv"), index=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder")
    p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    main(a.folder, a.seed)
