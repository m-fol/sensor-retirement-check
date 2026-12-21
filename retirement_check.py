import argparse
from itertools import permutations
from pathlib import Path
import numpy as np
import pandas as pd

PAIRS = [("own_recall_full", "own_recall_reduced"), ("own_precision_full", "own_precision_reduced"), ("recall_all_full", "recall_all_reduced")]


def ratio(a, b):
    return a / b if b > 0 else np.nan


def run_name(method, inp, order, seed):
    return f"{method}|{inp}|{order}|s{seed}"


def one_fold(folder, args, counts):
    path = Path(folder) / "decisions.csv"
    d = pd.read_csv(path if path.exists() else str(path) + ".gz")
    d = d[d.run_id.str.startswith(args.method + "|")]
    esc = d.pivot_table(index="alert_id", columns="run_id", values="escalate", aggfunc="first")
    ref = d[d.run_id == run_name(args.method, args.full, "stored", 0)].set_index("alert_id")
    esc = esc.reindex(ref.index)
    labelled = "is_con" in ref
    y = ref.is_con.to_numpy().astype(bool) if labelled else np.ones(len(ref), bool)
    out = {}
    pool = []

    def add(key, value):
        out.setdefault(key, []).append(value)

    for order in args.orders:
        for seed in range(args.seeds):
            name = run_name(args.method, args.full, order, seed)
            if name not in esc:
                continue
            f_esc = esc[name].fillna(False).astype(bool).to_numpy()
            f_in = esc[name].notna().to_numpy()
            kept = f_esc & y
            if not kept.sum():
                continue
            runs = {}
            for inp in args.reduced:
                name_r = run_name(args.method, inp, order, seed)
                if name_r not in esc:
                    continue
                r_in = esc[name_r].notna().to_numpy()
                r_esc = esc[name_r].fillna(False).astype(bool).to_numpy()
                lost = kept & ~r_esc
                values = {"lost": lost.sum() / kept.sum(), "never_seen": (lost & ~r_in).sum() / kept.sum(),
                          "gain": (~f_esc & r_esc & y).sum() / kept.sum()}
                if labelled:
                    values["own_recall_reduced"] = ratio((r_esc & y).sum(), (r_in & y).sum())
                    values["own_precision_reduced"] = ratio((r_esc & y).sum(), r_esc.sum())
                    values["recall_all_reduced"] = ratio((r_esc & y).sum(), y.sum())
                for k, v in values.items():
                    runs.setdefault(k, []).append(v)
                if counts is not None:
                    pool.append(pd.DataFrame({"count": counts.reindex(ref.index).to_numpy()[kept], "lost": lost[kept], "never": (lost & ~r_in)[kept]}))
            if not runs:
                continue
            for k, v in runs.items():
                add(k, np.nanmean(v) if not np.all(np.isnan(v)) else np.nan)
            if labelled:
                add("own_recall_full", ratio(kept.sum(), (f_in & y).sum()))
                add("own_precision_full", ratio(kept.sum(), f_esc.sum()))
                add("recall_all_full", ratio(kept.sum(), y.sum()))
        for p, q in permutations(range(args.seeds), 2):
            a, b = run_name(args.method, args.full, order, p), run_name(args.method, args.full, order, q)
            if a in esc and b in esc:
                x = esc[a].fillna(False).astype(bool).to_numpy() & y
                z = esc[b].fillna(False).astype(bool).to_numpy()
                if x.sum():
                    add("seed", (x & ~z).sum() / x.sum())
    row = {k: np.nanmean(v) if not np.all(np.isnan(v)) else np.nan for k, v in out.items()}
    return row, pool


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folders", nargs="+")
    ap.add_argument("--method", default="petrov_no_gates")
    ap.add_argument("--full", default="both")
    ap.add_argument("--reduced", nargs="+", default=["snpp", "noaa20"])
    ap.add_argument("--orders", nargs="+", default=["stored", "shuffled"])
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--alerts")
    ap.add_argument("--count-col", default="viirs_count")
    ap.add_argument("--out")
    args = ap.parse_args()
    counts = None
    if args.alerts:
        t = pd.read_csv(args.alerts, usecols=["alert_id", args.count_col]).drop_duplicates("alert_id")
        counts = t.set_index("alert_id")[args.count_col]
    rows, pool = [], []
    for f in args.folders:
        row, p = one_fold(f, args, counts)
        rows.append(row)
        pool += p
    table = pd.DataFrame(rows)
    result = {}
    for a, b in PAIRS:
        if a in table and b in table:
            keep = table[a].notna() & table[b].notna()
            result[a], result[b] = table.loc[keep, a].mean(), table.loc[keep, b].mean()
    for k in ("lost", "never_seen", "gain", "seed"):
        result[k] = table[k].mean()
    result = pd.Series(result) * 100
    result["seen_flipped"] = result["lost"] - result["never_seen"]
    result = result.round(1)
    print(result.to_string())
    if args.out:
        result.to_csv(args.out, header=["percent"])
    if pool:
        f = pd.concat(pool, ignore_index=True)
        f["detections"] = pd.cut(f["count"], [0, 1, 2, 4, 1e9], labels=["1", "2", "3-4", "5+"])
        g = f.groupby("detections", observed=True)
        t = pd.DataFrame({"share of escalations %": g.size() / len(f) * 100, "lost %": g.lost.mean() * 100,
                          "of lost, never seen %": f[f.lost].groupby("detections", observed=True).never.mean() * 100}).round(1)
        print()
        print(t.to_string())


main()
