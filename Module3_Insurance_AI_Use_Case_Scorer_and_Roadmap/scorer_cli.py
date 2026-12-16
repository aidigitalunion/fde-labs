"""Command-line scorer:  python scorer_cli.py  [--value 0.45 --feasibility 0.30 --complexity 0.10 --risk 0.15]

Writes output/ranked_use_cases.csv and prints the ranking. Use the Streamlit app (app.py) for the interactive version.
"""
import argparse
from pathlib import Path

import pandas as pd

from scoring import COLUMNS, Weights, load, score

HERE = Path(__file__).parent

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k, v in [("value", .45), ("feasibility", .30), ("complexity", .10), ("risk", .15), ("realisation", .6)]:
        ap.add_argument(f"--{k}", type=float, default=v)
    a = ap.parse_args()
    w = Weights(value=a.value, feasibility=a.feasibility, complexity=a.complexity, risk=a.risk, realisation=a.realisation)
    ranked = score(load(), w)
    (HERE / "output").mkdir(exist_ok=True)
    ranked.to_csv(HERE / "output" / "ranked_use_cases.csv", index=False)
    pd.set_option("display.width", 200, "display.max_columns", 20)
    print(ranked[COLUMNS].to_string(index=False))
    print("\nWritten: output/ranked_use_cases.csv")
