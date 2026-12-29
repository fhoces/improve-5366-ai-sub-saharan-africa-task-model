"""Task-based model of AI and productivity by sector and country, as stated in Box 1 and Box 2 of the paper,
with the high-adoption scenario of section 5 as stated changes of its inputs.

Our code, written from the paper. It was never run on the authors' data: their sector values, scenario settings and
country list are not printed.
"""
import os

import numpy as np
import pandas as pd

COLUMNS = {
    "occupations.csv": ["isco08_code", "aioe", "caioe"],
    "employment.csv": ["country_iso3", "sector", "isco08_code", "employment"],
    "sectors.csv": ["sector", "sector_group", "task_cost_saving", "labor_share"],
    "adoption.csv": ["country_iso3", "sector", "adoption_rate"],
    "output.csv": ["country_iso3", "sector", "gross_output"],
    "countries.csv": ["country_iso3", "country_name", "region", "gdp", "gdp_weight", "capital_income_share"],
    "scenarios.csv": ["channel", "sector_rule", "parameter", "operation", "value"],
}
CHANNELS = ("broader_exposure", "faster_adoption", "agricultural_productivity")
SECTOR_RULES = ("all", "agriculture", "nonagriculture", "low_exposure", "low_exposure_nonagri", "exposed")
PARAMETERS = ("adoption_rate", "task_cost_saving", "exposure", "adoption_allowed")
OPERATIONS = ("set", "set_at_least", "multiply", "add")


def load_inputs(folder):
    data, notes = {}, []
    for name, cols in COLUMNS.items():
        path = os.path.join(folder, name)
        if not os.path.exists(path):
            raise SystemExit(f"STOP: input file missing: {name} (expected columns: {', '.join(cols)})")
        df = pd.read_csv(path, dtype={"isco08_code": str, "sector": str, "country_iso3": str})
        missing = [c for c in cols if c not in df.columns]
        if missing:
            raise SystemExit(f"STOP: {name} lacks columns {missing}")
        data[name[:-4]] = df[cols].copy()
    sc = data["scenarios"]
    bad = sc[~sc.channel.isin(CHANNELS) | ~sc.sector_rule.isin(SECTOR_RULES)
             | ~sc.parameter.isin(PARAMETERS) | ~sc.operation.isin(OPERATIONS)]
    if len(bad):
        raise SystemExit(f"STOP: scenarios.csv has unknown codes in rows {list(bad.index)}")
    return data, notes


def weighted_median(values, weights):
    v = np.asarray(values, float)
    w = np.asarray(weights, float)
    order = np.argsort(v)
    v, w = v[order], w[order]
    cw = np.cumsum(w)
    half = cw[-1] / 2.0
    i = np.searchsorted(cw, half)
    if np.isclose(cw[i], half) and i + 1 < len(v):
        return (v[i] + v[i + 1]) / 2.0
    return v[i]


def region_countries(data, s):
    c = data["countries"]
    return set(c.loc[c.region == s["region_code"], "country_iso3"])


def clean_employment(data, s, checks):
    emp = data["employment"].copy()
    blank = emp.employment.isna().sum()
    checks.append(("employment cells blank", int(blank), s["blank_employment"]))
    if s["blank_employment"] == "drop":
        emp = emp[emp.employment.notna()]
    else:
        emp["employment"] = emp.employment.fillna(0.0)
    return emp


def classify_occupations(data, emp, s):
    """Box 1: low exposure below the median AIOE; high exposure split at the median C-AIOE."""
    occ = data["occupations"].copy()
    if s["aioe_median_weighting"] == "unweighted":
        m_aioe = occ.aioe.median()
    else:
        ssa = region_countries(data, s)
        w = emp[emp.country_iso3.isin(ssa)].groupby("isco08_code").employment.sum()
        o = occ.set_index("isco08_code").join(w.rename("w"), how="inner")
        m_aioe = weighted_median(o.aioe, o.w)
    above = (lambda x, t: x > t) if s["at_median"] == "low" else (lambda x, t: x >= t)
    occ["high_exposure"] = above(occ.aioe, m_aioe)
    pool = occ[occ.high_exposure] if s["caioe_median_pool"] == "high_exposure" else occ
    m_caioe = pool.caioe.median()
    occ["exposure_class"] = np.where(~occ.high_exposure, "low",
                                     np.where(above(occ.caioe, m_caioe), "high_complementarity", "low_complementarity"))
    return occ, m_aioe, m_caioe


def sector_exposure(emp, occ, s):
    exposed = {"both_high": ("high_complementarity", "low_complementarity"),
               "high_complementarity": ("high_complementarity",),
               "low_complementarity": ("low_complementarity",)}[s["exposed_classes"]]
    e = emp.merge(occ[["isco08_code", "exposure_class"]], on="isco08_code", how="left", validate="many_to_one")
    unknown = e.exposure_class.isna().sum()
    e["exposed_emp"] = np.where(e.exposure_class.isin(exposed), e.employment, 0.0)
    g = e.groupby(["country_iso3", "sector"], as_index=False)[["employment", "exposed_emp"]].sum()
    g["exposure"] = np.where(g.employment > 0, g.exposed_emp / g.employment.where(g.employment > 0, 1.0), 0.0)
    return g[["country_iso3", "sector", "employment", "exposure"]], int(unknown)


def merge_adoption(cells, adoption):
    """Sector-specific rows win; a blank sector applies to every sector of the country."""
    spec = adoption[adoption.sector.notna() & (adoption.sector != "")]
    gen = adoption[adoption.sector.isna() | (adoption.sector == "")][["country_iso3", "adoption_rate"]]
    out = cells.merge(spec, on=["country_iso3", "sector"], how="left", validate="many_to_one")
    out = out.merge(gen.rename(columns={"adoption_rate": "adoption_country"}), on="country_iso3",
                    how="left", validate="many_to_one")
    out["adoption_rate"] = out.adoption_rate.fillna(out.adoption_country)
    return out.drop(columns="adoption_country")


def build_cells(data, s, checks):
    """One row per country and sector of the region with every input of the Box 2 sum."""
    emp = clean_employment(data, s, checks)
    occ, m_aioe, m_caioe = classify_occupations(data, emp, s)
    checks.append(("median AIOE threshold", round(float(m_aioe), 6), s["aioe_median_weighting"]))
    checks.append(("median C-AIOE threshold", round(float(m_caioe), 6), s["caioe_median_pool"]))
    expo, unknown = sector_exposure(emp, occ, s)
    checks.append(("employment rows with an occupation not in occupations.csv", unknown, "counted as not exposed"))
    ctry = data["countries"]
    cells = expo.merge(data["output"], on=["country_iso3", "sector"], how="inner", validate="one_to_one")
    cells = cells.merge(ctry[["country_iso3", "region", "gdp", s["gdp_weight_column"], "capital_income_share"]],
                        on="country_iso3", how="inner", validate="many_to_one")
    cells = cells.merge(data["sectors"], on="sector", how="left", validate="many_to_one")
    cells = merge_adoption(cells, data["adoption"])
    cells["domar_weight"] = cells.gross_output / cells.gdp
    cells["is_agriculture"] = cells.sector_group == s["agriculture_group"]
    thr = s["low_exposure_sector_threshold"]
    if s["low_exposure_scope"] == "by_country":
        cells["low_exposure"] = cells.exposure < thr
    else:
        ssa = cells[cells.region == s["region_code"]]
        pooled = ssa.assign(x=ssa.exposure * ssa.employment).groupby("sector")[["x", "employment"]].sum()
        share = (pooled.x / pooled.employment).rename("pooled_exposure")
        cells = cells.merge(share, left_on="sector", right_index=True, how="left")
        cells["low_exposure"] = cells.pooled_exposure < thr
    need = ["exposure", "adoption_rate", "task_cost_saving", "domar_weight", "capital_income_share"]
    if s["saving_is_labor_cost"]:
        need.append("labor_share")
    incomplete = cells[cells[need].isna().any(axis=1)]
    checks.append(("country-sector cells dropped for a missing input", len(incomplete),
                   ", ".join(sorted(incomplete.country_iso3.unique()))[:200] or "none"))
    cells = cells.drop(incomplete.index)
    cells["adoption_allowed"] = 1.0
    if s["no_adoption_low_exposure_baseline"]:
        cells.loc[cells.low_exposure, "adoption_allowed"] = 0.0
    return cells.reset_index(drop=True)


def sector_mask(cells, rule):
    agri, low = cells.is_agriculture, cells.low_exposure
    return {"all": pd.Series(True, index=cells.index), "agriculture": agri, "nonagriculture": ~agri,
            "low_exposure": low, "low_exposure_nonagri": low & ~agri, "exposed": ~low}[rule]


def apply_change(cells, row):
    m = sector_mask(cells, row.sector_rule)
    col, v = row.parameter, float(row.value)
    if row.operation == "set":
        cells.loc[m, col] = v
    elif row.operation == "set_at_least":
        cells.loc[m, col] = np.maximum(cells.loc[m, col], v)
    elif row.operation == "multiply":
        cells.loc[m, col] = cells.loc[m, col] * v
    elif row.operation == "add":
        cells.loc[m, col] = cells.loc[m, col] + v
    if col == "exposure":
        cells.loc[m, col] = cells.loc[m, col].clip(upper=1.0)
    if col == "adoption_rate":
        cells.loc[m, col] = cells.loc[m, col].clip(upper=1.0)


def apply_channels(cells, scenarios, channels):
    """Each listed channel's changes applied once, to a copy of the current-conditions inputs."""
    out = cells.copy()
    for ch in channels:
        for row in scenarios[scenarios.channel == ch].itertuples():
            apply_change(out, row)
    return out


def tfp_by_country(cells, s):
    """Box 2: dlog TFP = sum_i lambda_i x Exposure_i x AdoptionRate_i x ProductivityGains_i (in percent)."""
    gain = cells.task_cost_saving * (cells.labor_share if s["saving_is_labor_cost"] else 1.0)
    term = cells.domar_weight * cells.exposure * cells.adoption_rate * cells.adoption_allowed * gain
    return (100.0 * term).groupby(cells.country_iso3).sum()


def gdp_from_tfp(tfp, cells):
    """Box 2: dlog GDP = dlog TFP / (1 - sK)."""
    sk = cells.groupby("country_iso3").capital_income_share.first()
    return tfp / (1.0 - sk.reindex(tfp.index))


def region_stat(series, weights, s):
    x = series.dropna()
    if s["region_statistic"] == "median":
        return float(np.median(x.values))
    w = weights.reindex(x.index)
    return float((x * w).sum() / w.sum())


def run_model(data, s):
    checks = []
    cells = build_cells(data, s, checks)
    sc = data["scenarios"]
    order = [c.strip() for c in s["channel_order"].split(",")]
    if sorted(order) != sorted(CHANNELS):
        raise SystemExit(f"channel_order must list each of {CHANNELS} once")
    states = {"current_conditions": []}
    if s["decomposition"] == "sequential":
        for k in range(1, len(order) + 1):
            states["+" + "+".join(order[:k])] = order[:k]
    else:
        for ch in order:
            states["+" + ch] = [ch]
        states["+" + "+".join(order)] = order
    consolidated = "+" + "+".join(order)
    per_country = {}
    for name, chans in states.items():
        st = apply_channels(cells, sc, chans)
        tfp = tfp_by_country(st, s)
        per_country[("tfp", name)] = tfp
        per_country[("gdp", name)] = gdp_from_tfp(tfp, st)
    pc = pd.DataFrame(per_country)
    pc.columns = [f"{a}:{b}" for a, b in pc.columns]
    ctry = data["countries"].set_index("country_iso3")
    pc = pc.join(ctry[["country_name", "region"]])
    region = pc[pc.region == s["region_code"]]
    w = ctry[s["gdp_weight_column"]]
    rows = []
    for col in [c for c in pc.columns if ":" in c]:
        rows.append((col.split(":")[0], col.split(":")[1], region_stat(region[col], w, s)))
    reg = pd.DataFrame(rows, columns=["measure", "state", "value"])
    # channel bars of Figure 18 and Box Figure 3.1
    bars = []
    base = reg.set_index(["measure", "state"]).value
    for measure in ("tfp", "gdp"):
        b0 = base[(measure, "current_conditions")]
        bars.append((measure, "current_conditions", b0))
        if s["decomposition"] == "sequential":
            prev = b0
            for k in range(1, len(order) + 1):
                v = base[(measure, "+" + "+".join(order[:k]))]
                bars.append((measure, order[k - 1], v - prev))
                prev = v
        else:
            total = 0.0
            for ch in order:
                d = base[(measure, "+" + ch)] - b0
                bars.append((measure, ch, d))
                total += d
            bars.append((measure, "interaction_residual", base[(measure, consolidated)] - b0 - total))
        bars.append((measure, "consolidated", base[(measure, consolidated)]))
    bars = pd.DataFrame(bars, columns=["measure", "bar", "value"])
    gdp_c = base[("gdp", consolidated)]
    tfp_c = base[("tfp", consolidated)]
    bars = pd.concat([bars, pd.DataFrame([("gdp", "capital_accumulation", gdp_c - tfp_c)], columns=bars.columns)],
                     ignore_index=True)
    checks.append(("countries of the region with a result", int(len(region)), s["region_code"]))
    return dict(cells=cells, per_country=pc, region=reg, bars=bars, checks=checks, consolidated=consolidated)
