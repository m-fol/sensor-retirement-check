import argparse
from itertools import permutations
from pathlib import Path
import numpy as np
import pandas as pd


def read_fold(folder, method):
    path = Path(folder) / "decisions.csv"
    d = pd.read_csv(path if path.exists() else str(path) + ".gz")
    d = d[d.run_id.str.startswith(method + "|")]
    esc = d.pivot_table(index="alert_id", columns="run_id", values="escalate", aggfunc="first")
    return d, esc


def run_name(method, inp, order, seed):
    return f"{method}|{inp}|{order}|s{seed}"


def one_fold(folder, args):
    d, esc = read_fold(folder, args.method)
    ref = d[d.run_id == run_name(args.method, args.full, "stored", 0)].set_index("alert_id")
    esc = esc.reindex(ref.index)
    y = ref.is_con.to_numpy().astype(bool)
    out = {k: [] for k in ["own_recall_full", "own_recall_reduced", "own_precision_full", "own_precision_reduced",
                           "recall_all_full", "recall_all_reduced", "lost", "never_seen", "gain", "seed"]}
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
            runs = {k: [] for k in out if k not in ("own_recall_full", "own_precision_full", "recall_all_full", "seed")}
            for inp in args.reduced:
                name_r = run_name(args.method, inp, order, seed)
                if name_r not in esc:
                    continue
                r_in = esc[name_r].notna().to_numpy()
                r_esc = esc[name_r].fillna(False).astype(bool).to_numpy()
                lost = kept & ~r_esc
                runs["own_recall_reduced"].append((r_esc & y).sum() / (r_in & y).sum())
                runs["own_precision_reduced"].append((r_esc & y).sum() / max(r_esc.sum(), 1))
                runs["recall_all_reduced"].append((r_esc & y).sum() / y.sum())
                runs["lost"].append(lost.sum() / kept.sum())
                runs["never_seen"].append((lost & ~r_in).sum() / kept.sum())
                runs["gain"].append((~f_esc & r_esc & y).sum() / kept.sum())
            if not runs["lost"]:
                continue
            for k, v in runs.items():
                out[k].append(np.mean(v))
            out["own_recall_full"].append(kept.sum() / (f_in & y).sum())
            out["own_precision_full"].append(kept.sum() / max(f_esc.sum(), 1))
            out["recall_all_full"].append(kept.sum() / y.sum())
        for p, q in permutations(range(args.seeds), 2):
            a, b = run_name(args.method, args.full, order, p), run_name(args.method, args.full, order, q)
            if a in esc and b in esc:
                x = esc[a].fillna(False).astype(bool).to_numpy() & y
                z = esc[b].fillna(False).astype(bool).to_numpy()
                if x.sum():
                    out["seed"].append((x & ~z).sum() / x.sum())
    return {k: np.mean(v) for k, v in out.items() if v}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folders", nargs="+")
    ap.add_argument("--method", default="petrov_no_gates")
    ap.add_argument("--full", default="both")
    ap.add_argument("--reduced", nargs="+", default=["snpp", "noaa20"])
    ap.add_argument("--orders", nargs="+", default=["stored", "shuffled"])
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--out")
    args = ap.parse_args()
    rows = [one_fold(f, args) for f in args.folders]
    table = pd.DataFrame(rows).mean() * 100
    table["seen_flipped"] = table["lost"] - table["never_seen"]
    table = table.round(1)
    print(table.to_string())
    if args.out:
        table.to_csv(args.out, header=["percent"])


main()
