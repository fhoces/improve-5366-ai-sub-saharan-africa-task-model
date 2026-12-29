"""Every choice the paper leaves open, as one named switch with its place in the paper.

Change a switch from the command line: python3 code/run_all.py <inputs> --set region_statistic=median
"""

SWITCHES = [
    dict(name="region_statistic", value="gdp_weighted_mean", options="gdp_weighted_mean|median",
         place="Text p. 26 says median; Figures 10, 11 and Box Figure 3.1 (p. 11, 12, 28) say GDP-weighted average",
         reason="Two figure labels against one word of the text; the bars of Figure 18 add up, as weighted means of sequential increments do"),
    dict(name="gdp_weight_column", value="gdp_weight", options="any numeric column of countries.csv",
         place="Figures 10, 11, Box Figure 3.1", reason="Which GDP (market rates or PPP) is not stated"),
    dict(name="decomposition", value="sequential", options="sequential|one_at_a_time",
         place="Figure 18 panel 1 (p. 26), Box Figure 3.1 (p. 28)",
         reason="The channel bars add up to the consolidated scenario"),
    dict(name="channel_order", value="broader_exposure,faster_adoption,agricultural_productivity",
         options="any order of the three channels", place="Figure 18 panel 1 (p. 26)", reason="Order of the bars"),
    dict(name="aioe_median_weighting", value="unweighted", options="unweighted|employment",
         place="Box 1 (p. 8)", reason="The box says only 'the median AIOE index'"),
    dict(name="at_median", value="low", options="low|high",
         place="Box 1 (p. 8)", reason="An occupation exactly at the median AIOE (or C-AIOE) score: the box does not say on which side; "
         "with an odd number of occupation codes one code sits at the median. Our choice: low (strictly above the median is high)"),
    dict(name="caioe_median_pool", value="high_exposure", options="high_exposure|all",
         place="Box 1 (p. 8)", reason="High-exposure occupations are sorted at the median C-AIOE"),
    dict(name="exposed_classes", value="both_high", options="both_high|high_complementarity|low_complementarity",
         place="Box 1 (p. 8), Box 2 (p. 12)", reason="Exposure is defined by the AIOE threshold"),
    dict(name="low_exposure_sector_threshold", value=0.5, options="number in (0, 1)",
         place="Box 1 (p. 8): 'predominantly low-exposure sectors'",
         reason="Our choice: most employment in low-exposure occupations. The class is fixed under current conditions and not redone after a channel raises exposure"),
    dict(name="low_exposure_scope", value="by_country", options="by_country|pooled",
         place="Box 1 (p. 8), p. 21", reason="The data are by country"),
    dict(name="no_adoption_low_exposure_baseline", value=True, options="True|False",
         place="p. 21: current conditions assume no adoption in low-exposure sectors", reason="Stated"),
    dict(name="saving_is_labor_cost", value=False, options="True|False",
         place="Box 2 (p. 12) task-level cost savings; p. 21 'commonly assumed saving'; footnote 4 (p. 11) follows Acemoglu (2024)",
         reason="Box 2 names task-level cost savings; True multiplies by the sector labor share as Acemoglu does"),
    dict(name="agriculture_group", value="agriculture", options="a value of sectors.csv sector_group",
         place="section 5.C (p. 22)", reason="Marks agriculture for the agricultural channel"),
    dict(name="region_code", value="SSA", options="a value of countries.csv region",
         place="Figures 10, 18", reason="The country list is not printed"),
    dict(name="blank_employment", value="drop", options="drop|zero",
         place="ILO data (Box 1, p. 8)", reason="Blank cells carry no employment; counted in out/checks.txt"),
]


def defaults():
    return {s["name"]: s["value"] for s in SWITCHES}


def parse_value(name, text):
    base = defaults()[name]
    if isinstance(base, bool):
        if text not in ("True", "False", "true", "false"):
            raise SystemExit(f"switch {name}: expected True or False, got {text}")
        return text.lower() == "true"
    if isinstance(base, float):
        return float(text)
    return text


def resolve(overrides):
    s = defaults()
    for item in overrides or []:
        if "=" not in item:
            raise SystemExit(f"--set expects name=value, got {item}")
        k, v = item.split("=", 1)
        if k not in s:
            raise SystemExit(f"unknown switch {k}; known: {', '.join(s)}")
        s[k] = parse_value(k, v)
    allowed = {"region_statistic": {"gdp_weighted_mean", "median"},
               "decomposition": {"sequential", "one_at_a_time"},
               "aioe_median_weighting": {"unweighted", "employment"},
               "caioe_median_pool": {"high_exposure", "all"},
               "at_median": {"low", "high"},
               "exposed_classes": {"both_high", "high_complementarity", "low_complementarity"},
               "low_exposure_scope": {"by_country", "pooled"},
               "blank_employment": {"drop", "zero"}}
    for k, ok in allowed.items():
        if s[k] not in ok:
            raise SystemExit(f"switch {k}={s[k]} not in {sorted(ok)}")
    return s
