"""Repeated names and one within-state shuffle, without inferring intent."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)


def analyze(cand: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for st, d in cand.groupby("state"):
        d = d[d.cand_name.str.len() > 0]

        groups = d.groupby(["seat_id", "cand_name"])
        maxcl = groups.size().groupby(level=0).max()
        different = (
            d.father_name.replace("", np.nan)
            .groupby([d.seat_id, d.cand_name])
            .nunique()
            .groupby(level=0)
            .max()
            >= 2
        )
        s = pd.DataFrame({"dup_any": maxcl >= 2, "namesake": different, "maxcl": maxcl})
        # chance baseline: shuffle names across seats within state
        names = d.cand_name.to_numpy(dtype=object).copy()
        RNG.shuffle(names)
        dperm = d.assign(nm=names)
        exp = dperm.duplicated(["seat_id", "nm"]).groupby(dperm.seat_id).any().mean()
        rows.append(
            {
                "state": st,
                "seats": len(s),
                "pct_same_name": round(100 * s.dup_any.mean(), 1),
                "pct_state_shuffle": round(100 * exp, 1),
                "pct_namesake_diff_father": round(100 * s.namesake.mean(), 1),
                "pct_3plus_same_name": round(100 * (s.maxcl >= 3).mean(), 1),
                "max_cluster": int(s.maxcl.max()),
            }
        )
    return pd.DataFrame(rows)


def main(cand_path, outdir):
    res = analyze(pd.read_csv(cand_path, low_memory=False))
    res.to_csv(Path(outdir) / "namesakes.csv", index=False)
    print(res.to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cand", default="tables/candidates.csv.gz")
    ap.add_argument("--outdir", default="tables")
    a = ap.parse_args()
    main(a.cand, a.outdir)
