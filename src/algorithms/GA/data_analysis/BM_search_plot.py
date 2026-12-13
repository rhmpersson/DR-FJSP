
# -*- coding: utf-8 -*-
"""
Analyze benchmark GA runs:
- mean / std / min / best gap per instance
- boxplot of final makespan by instance
"""

from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


# ----------------------------
# Config
# ----------------------------

RUN_DIR = Path(r"C:\Users\ex-robin.persson\MT\results\tuning\summaries\2026-05-07\ga_Crossover_param_search_no_mac_wac_op_run_7")  # adjust
OUT_DIR = Path(r"C:\Users\ex-robin.persson\MT\results\tuning\analysis")
OUT_DIR.mkdir(parents=True, exist_ok=True)

RESULTS_FILE = RUN_DIR / "results.parquet"
HISTORY_FILE = RUN_DIR / "history.parquet"

OBJECTIVE_COL = "best_makespan"      # adjust if your column is "makespan" or "best_mk"
INSTANCE_COL = "instance"
SEED_COL = "seed"


# ----------------------------
# Load
# ----------------------------

results = pd.read_parquet(RESULTS_FILE)

print(results.columns)


# ----------------------------
# Column fallback handling
# ----------------------------

if OBJECTIVE_COL not in results.columns:
    candidates = ["makespan", "best_mk", "best_makespan", "final_best_makespan", "best_f"]
    found = [c for c in candidates if c in results.columns]

    if not found:
        raise ValueError(
            f"No makespan column found. Available columns:\n{list(results.columns)}"
        )

    OBJECTIVE_COL = found[0]
    print(f"Using objective column: {OBJECTIVE_COL}")


# ----------------------------
# Summary per instance
# ----------------------------

summary = (
    results
    .groupby(INSTANCE_COL)[OBJECTIVE_COL]
    .agg(
        n_runs="count",
        mean_makespan="mean",
        std_makespan="std",
        min_makespan="min",
        max_makespan="max",
        median_makespan="median",
    )
    .reset_index()
)

summary["range"] = summary["max_makespan"] - summary["min_makespan"]

summary = summary.sort_values(INSTANCE_COL)

print(summary)

summary.to_csv(OUT_DIR / "makespan_summary_by_instance.csv", index=False)
summary.to_latex(
    OUT_DIR / "makespan_summary_by_instance.tex",
    index=False,
    float_format="%.2f",
)

means = results.groupby(INSTANCE_COL)[OBJECTIVE_COL].mean().reset_index()
# ----------------------------
# Boxplot: final makespan per instance
# ----------------------------

plt.figure(figsize=(10, 5))
means = results.groupby(INSTANCE_COL)[OBJECTIVE_COL].mean()
mins = results.groupby(INSTANCE_COL)[OBJECTIVE_COL].min()

ax=sns.boxplot(
    data=results,
    x=INSTANCE_COL,
    y=OBJECTIVE_COL,
)

sns.stripplot(
    data=results,
    x=INSTANCE_COL,
    y=OBJECTIVE_COL,
    color="black",
    alpha=0.45,
    size=3,
    jitter=True,
)

# Add labels
for i, (inst, mean_val) in enumerate(means.items()):
    ax.text(
        i,
        mean_val,
        f"{mean_val:.1f}",   # format as needed
        ha="center",
        va="bottom",
        fontsize=10,
        color="red",
        fontweight="bold"
    )
for i, (inst, min_val) in enumerate(mins.items()):
    ax.text(
        i,
        min_val,
        f"{min_val:.1f}",   # format as needed
        ha="center",
        va="bottom",
        fontsize=10,
        color="red",
        fontweight="bold"
    )    
plt.xlabel("Instance")
plt.ylabel("Final best makespan")
plt.xticks(rotation=45, ha="right")
plt.tight_layout()

plt.savefig(OUT_DIR / "boxplot_final_makespan_by_instance.png", dpi=300)
plt.savefig(OUT_DIR / "boxplot_final_makespan_by_instance.pdf")
plt.show()


# ----------------------------
# Optional: convergence curves from history
# ----------------------------

if HISTORY_FILE.exists():
    history = pd.read_parquet(HISTORY_FILE)

    print(history.columns)

    y_col = None
    for c in ["best_makespan", "best_mk", "best_f"]:
        if c in history.columns:
            y_col = c
            break

    x_col = None
    for c in ["n_eval", "eval", "gen", "generation"]:
        if c in history.columns:
            x_col = c
            break

    if y_col is not None and x_col is not None:
        plt.figure(figsize=(10, 5))

        sns.lineplot(
            data=history,
            x=x_col,
            y=y_col,
            hue=INSTANCE_COL,
            estimator="median",
            errorbar=("pi", 50),   # interquartile interval
        )

        plt.xlabel(x_col)
        plt.ylabel("Best makespan")
        plt.tight_layout()

        plt.savefig(OUT_DIR / "convergence_median_by_instance.png", dpi=300)
        plt.savefig(OUT_DIR / "convergence_median_by_instance.pdf")
        plt.show()
    else:
        print("Could not infer convergence columns.")