# -*- coding: utf-8 -*-
"""
Created on Sat May 23 14:45:49 2026

@author: ex-robin.persson
"""

import pandas as pd
import numpy as np
from config import  TUNING_RUNS_DIR, TUNING_SUMMARIES_DIR
import seaborn as sns
import matplotlib.pyplot as plt
from matplotlib.ticker import AutoMinorLocator

def extract_checkpoints(run_df, checkpoints):
    out = []
    for c in checkpoints:
        idx = (run_df["eval_frac"] - c).abs().idxmin()
        row = run_df.loc[idx]
        row = row.copy()
        row["checkpoint"] = c
        out.append(row)
    return pd.DataFrame(out)
# Settings
sns.set_theme(
    context="paper",
    style="whitegrid",
    palette="colorblind",
    font="serif",
    rc={
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "font.size": 9,
        "axes.labelsize": 9,
        "axes.titlesize": 10,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.fontsize": 8,
        "legend.title_fontsize": 8,
        "axes.linewidth": 0.8,
        "grid.linewidth": 0.5,
        "lines.linewidth": 1.5,
        "lines.markersize": 4,
    }
)

color_palette='colorblind'

# norm = mpl.colors.Normalize(vmin=min(cx_order), vmax=max(cx_order))
# cmap = sns.color_palette("tab10", as_cmap=True)  # likely close to your plot

# palette = {v: cmap(norm(v)) for v in cx_order}
sns.set_theme(style="whitegrid")


file_date = "2026-05-23"
file_experiment = "ga_Interaction_prop_seed_NO_mac_wac_crossover_no_dup_elim_run_1"
const_pop = 25
const_pressure = 6
const_cx = 0.2
const_mut = 0.8 
path = TUNING_SUMMARIES_DIR / file_date / file_experiment
filename = path / "history.parquet"
df_his=pd.read_parquet(filename)
filename = TUNING_SUMMARIES_DIR / file_date / file_experiment/ "results.parquet"
df_res=pd.read_parquet(filename)

df_his["n_eval"] = (df_his["gen"] + 1) * df_his["pop_size"]
df_his["eval_frac"] = df_his["n_eval"] / df_his["evaluation_budget"]
df_his['lateness_base'] = df_his['best_lateness']-df_his['best_lateness_diff']
df_his['lateness_rpd'] = 100*(df_his['best_lateness_diff']-df_his['lateness_base'])/df_his['lateness_base'].abs()
checkpoints = np.array([0.01, 0.02, 0.05, 0.1, 0.25, 0.5, 0.75, 1.0])


#Dataframe for checkpoints
df_cp = (
    df_his
    .sort_values("n_eval")
    .groupby("global_run_id", group_keys=False)
    .apply(lambda g: extract_checkpoints(g, checkpoints))
)   
group_cols = ["objective_mode", "pop_size", "pressure", "cx_prob", "mut_prob"]

#Summary for results
summary = (
    df_res.groupby(group_cols)
    .agg(
        n_runs=("best_f", "size"),
        best_f_mean=("best_f", "mean"),
        best_f_median=("best_f", "median"),
        best_f_std=("best_f", "std"),
        best_f_min=("best_f", "min"),
        runtime_mean=("runtime_sec", "mean"),
        runtime_median=("runtime_sec", "median"),
    )
    .reset_index()
)

summary["score"] = (
    summary["best_f_median"]
    + 0.1 * summary["best_f_std"]
)

#Investigate instance variation
instance_summary = (
    df_res.groupby(
        ["instance", "objective_mode", "pop_size", "pressure", "cx_prob", "mut_prob"]
    )
    .agg(
        best_f_median=("best_f", "median"),
        runtime_mean=("runtime_sec", "mean"),
    )
    .reset_index()
)

param_summary = (
    instance_summary.groupby(
        ["objective_mode", "pop_size", "pressure", "cx_prob", "mut_prob"]
    )
    .agg(
        instance_best_median_mean=("best_f_median", "mean"),
        instance_best_median_std=("best_f_median", "std"),
        instance_runtime_mean=("runtime_mean", "mean"),
    )
    .reset_index()
)


# Build once to aggregate all history
plot_his = df_his.copy()

plot_his["eval_pct"] = (plot_his["eval_frac"] * 100).round(1)

#%%


fig, ax = plt.subplots(
    1, 1,
    figsize=(9.5, 5),
    sharey=True
)
#Populattion pressure interaction
df_agg = (
    df_res.groupby(["seed", "pop_size", "pressure"])
      .agg(mean_rpd=("best_f", "median"))
      .reset_index()
)
df_copy = df_agg.copy()
hue_values = df_agg["pressure"].unique()
palette = dict(zip(hue_values, sns.color_palette("colorblind", len(hue_values))))

ax=sns.boxplot(
    data=df_agg,
    x="pop_size",
    y="mean_rpd",
    hue="pressure",
    palette=palette,
    showmeans=True
)

ax.set_xlabel(r"Population Size ($N$)")
ax.set_ylabel(r"Final Fitness ($\Delta L$)")
ax.grid(True, which="major", alpha=0.35)
ax.grid(True, which="minor", alpha=0.15)
ax.xaxis.set_minor_locator(AutoMinorLocator())
ax.yaxis.set_minor_locator(AutoMinorLocator())
ax.legend(
    title="Tournament\nSize ($s$)",
    loc="best",
    frameon=True,
    fancybox=True,
    edgecolor="black",
    bbox_to_anchor=(1.02, 1)
)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
plt.tight_layout()
plt.savefig(path/"figures"/"interaction_pop_tour_1_seed.pdf", bbox_inches="tight")
#Crossover pressure interaction
df_agg = (
    df_res.groupby(["seed", "cx_prob", "pressure"])
      .agg(mean_rpd=("best_f", "median"))
      .reset_index()
)
hue_values = df_agg["pressure"].unique()
palette = dict(zip(hue_values, sns.color_palette("colorblind", len(hue_values))))

fig, ax = plt.subplots(
    1, 1,
    figsize=(9.5, 5),
    sharey=True
)
ax=sns.boxplot(
    data=df_agg,
    x="cx_prob",
    y="mean_rpd",
    hue="pressure",
    palette=palette,
)
ax.set_xlabel(r"Crossover Probability ($c_p$)")
ax.set_ylabel(r"Final Fitness ($\Delta L$)")
ax.grid(True, which="major", alpha=0.35)
ax.grid(True, which="minor", alpha=0.15)
ax.xaxis.set_minor_locator(AutoMinorLocator())
ax.yaxis.set_minor_locator(AutoMinorLocator())
ax.legend(
    title="Tournament\nSize ($s$)",
    loc="best",
    frameon=True,
    fancybox=True,
    edgecolor="black",
    bbox_to_anchor=(1.02, 1)
)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
plt.tight_layout()
plt.savefig(path/"figures"/"interaction_cx_tour_1_seed.pdf", bbox_inches="tight")
#Crossover pressure interaction
df_agg = (
    df_res.groupby(["seed", "cx_prob", "pop_size"])
      .agg(mean_rpd=("best_f", "median"))
      .reset_index()
)
hue_values = df_agg["cx_prob"].unique()
palette = dict(zip(hue_values, sns.color_palette("colorblind", len(hue_values))))
fig, ax = plt.subplots(
    1, 1,
    figsize=(9.5, 5),
    sharey=True
)
ax=sns.boxplot(
    data=df_agg,
    x="pop_size",
    y="mean_rpd",
    hue="cx_prob",
    palette=palette
)
ax.set_xlabel(r"Population Size ($N$)")
ax.set_ylabel(r"Final Fitness ($\Delta L$)")
ax.grid(True, which="major", alpha=0.35)
ax.grid(True, which="minor", alpha=0.15)
ax.xaxis.set_minor_locator(AutoMinorLocator())
ax.yaxis.set_minor_locator(AutoMinorLocator())


ax.legend(
    title="Crossover\nProbability ($c_p$)",
    loc="best",
    frameon=True,
    fancybox=True,
    edgecolor="black",
    bbox_to_anchor=(1.02, 1)
)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
plt.tight_layout()
plt.savefig(path/"figures"/"interaction_pop_cx_1_seed.pdf", bbox_inches="tight")
plt.show()



