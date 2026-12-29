"""Planted errors: each is applied to a fresh copy of code/, and test/run_tests.py must FAIL on that copy.
python3 test/planted.py   (exit 1 if any planted error passes the tests)
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(os.path.dirname(HERE), "code")

PLANTS = [
    ("P1 savings applied to unexposed tasks (exposure dropped)", "model.py",
     "cells.domar_weight * cells.exposure * cells.adoption_rate", "cells.domar_weight * cells.adoption_rate"),
    ("P2 capital share left out of GDP", "model.py",
     "return tfp / (1.0 - sk.reindex(tfp.index))", "return tfp + 0.0 * sk.reindex(tfp.index)"),
    ("P3 median and weighted average swapped", "model.py",
     'if s["region_statistic"] == "median":', 'if s["region_statistic"] != "median":'),
    ("P4 scenario changes applied twice", "model.py",
     "            apply_change(out, row)\n", "            apply_change(out, row)\n            apply_change(out, row)\n"),
    ("P5 adoption merged on sector only (wrong key)", "model.py",
     'out = cells.merge(spec, on=["country_iso3", "sector"], how="left", validate="many_to_one")',
     'out = cells.merge(spec.drop(columns="country_iso3").drop_duplicates("sector"), on="sector", how="left")'),
    ("P6 value-added share in place of the Domar weight", "model.py",
     'cells["domar_weight"] = cells.gross_output / cells.gdp',
     'cells["domar_weight"] = cells.gross_output / cells.groupby("country_iso3").gross_output.transform("sum")'),
    # added at the second check (a new agent who did not build the code)
    ("C1 GDP as TFP times (1 - sK)", "model.py",
     "return tfp / (1.0 - sk.reindex(tfp.index))", "return tfp * (1.0 - sk.reindex(tfp.index))"),
    ("C2 no-adoption rule of current conditions applied to all sectors", "model.py",
     'cells.loc[cells.low_exposure, "adoption_allowed"] = 0.0', 'cells.loc[:, "adoption_allowed"] = 0.0'),
    ("C3 channel bars one at a time while the decomposition is sequential", "model.py",
     "bars.append((measure, order[k - 1], v - prev))", "bars.append((measure, order[k - 1], v - b0))"),
    ("C4 country weights not summing to one (divided by the weight of every country)", "model.py",
     "return float((x * w).sum() / w.sum())", "return float((x * w).sum() / weights.sum())"),
    ("C5 occupation at the median counted as high exposure", "model.py",
     "(lambda x, t: x > t) if", "(lambda x, t: x >= t) if"),
    ("C6 low-exposure sector at exposure equal to the threshold", "model.py",
     'cells["low_exposure"] = cells.exposure < thr', 'cells["low_exposure"] = cells.exposure <= thr'),
    ("C7 country-wide adoption overrides the sector row", "model.py",
     'out["adoption_rate"] = out.adoption_rate.fillna(out.adoption_country)',
     'out["adoption_rate"] = out.adoption_country.fillna(out.adoption_rate)'),
    ("C8 Domar weight over the GDP weight column", "model.py",
     'cells["domar_weight"] = cells.gross_output / cells.gdp',
     'cells["domar_weight"] = cells.gross_output / cells[s["gdp_weight_column"]]'),
    ("C9 broader exposure reaches agriculture too", "model.py",
     '"low_exposure_nonagri": low & ~agri', '"low_exposure_nonagri": low'),
    ("C10 low-exposure class redone after a channel raises exposure", "model.py",
     "        cells.loc[m, col] = cells.loc[m, col].clip(upper=1.0)\n    if col == \"adoption_rate\"",
     "        cells.loc[m, col] = cells.loc[m, col].clip(upper=1.0)\n        cells[\"low_exposure\"] = cells.exposure < 0.5\n"
     "    if col == \"adoption_rate\""),
]


def main():
    bad = 0
    for label, fname, old, new in PLANTS:
        with tempfile.TemporaryDirectory() as tmp:
            code = os.path.join(tmp, "code")
            shutil.copytree(CODE, code, ignore=shutil.ignore_patterns("__pycache__"))
            path = os.path.join(code, fname)
            text = open(path).read()
            if text.count(old) != 1:
                print(f"SETUP ERROR  {label}: the text to replace occurs {text.count(old)} times")
                bad += 1
                continue
            open(path, "w").write(text.replace(old, new))
            r = subprocess.run([sys.executable, os.path.join(HERE, "run_tests.py"), "--code", code],
                               capture_output=True, text=True)
            nfail = sum(1 for line in r.stdout.splitlines() if line.startswith("FAIL"))
            caught = r.returncode != 0
            print(f"{'CAUGHT' if caught else 'MISSED'}  {label}: {nfail} test lines failed")
            bad += 0 if caught else 1
    print("every planted error caught" if bad == 0 else f"{bad} planted errors not caught")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
