"""One command runs all: python3 code/run_all.py <inputs folder> [--out <folder>] [--set name=value ...]

Our code, never run on the authors' data.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model  # noqa: E402
import settings  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs")
    p.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out"))
    p.add_argument("--set", action="append", default=[], help="switch override, name=value")
    a = p.parse_args(argv)
    s = settings.resolve(a.set)
    data, _ = model.load_inputs(a.inputs)
    r = model.run_model(data, s)
    os.makedirs(a.out, exist_ok=True)
    r["per_country"].to_csv(os.path.join(a.out, "country_results.csv"), float_format="%.6f")
    r["region"].to_csv(os.path.join(a.out, "region_results.csv"), index=False, float_format="%.6f")
    r["bars"].to_csv(os.path.join(a.out, "channel_bars.csv"), index=False, float_format="%.6f")
    with open(os.path.join(a.out, "choices.tsv"), "w") as f:
        f.write("switch\tvalue_used\tdefault\toptions\tplace_in_paper\treason\n")
        for sw in settings.SWITCHES:
            f.write(f"{sw['name']}\t{s[sw['name']]}\t{sw['value']}\t{sw['options']}\t{sw['place']}\t{sw['reason']}\n")
    with open(os.path.join(a.out, "run_checks.txt"), "w") as f:
        for name, value, note in r["checks"]:
            f.write(f"{name}: {value} ({note})\n")
    b = r["bars"]
    print("Our code, never run on the authors' data. Region statistic:", s["region_statistic"])
    for _, row in b.iterrows():
        print(f"  {row.measure:4s} {row.bar:26s} {row.value:9.4f}")
    return r


if __name__ == "__main__":
    main()
