"""Generate the animated PNG sequence of life-cycle NPV components per plan (NB05 Task 2.2 layout).

Run from the repo root with the project venv:
    uv run --no-sync python helpers/make_npv_lifecycle_seq.py [--tag scenario_ctt_bike_18_7]

Reads results/<tag>/05_appraisal/05_niba_pathway_trajectories.csv (+ 04 pathways for the
adaptive status label), writes 40 frames to figures/<tag>/npv_lifecycle_seq/.

Styling (2026-11-28): Inter font, ink #222222, shared slightly-darker pastel palette,
corner titles ("Life-cycle NPV components per plan" left / "Year X" right + progress bar),
ylim [-100, raised top], CAPEX/OPEX segment labels, adaptive status label under the plan
name, legend hides all-zero components.
"""
import argparse
import glob
import os
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch, Rectangle

ROOT = Path(__file__).resolve().parents[1]

INK = "#222222"
for cand in [ROOT / "helpers" / "fonts",
             Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "tectonic/fonts/inter"]:
    if not cand.is_dir():
        continue
    for f in glob.glob(str(cand / "**/*.ttf"), recursive=True):
        if "Regular" in f or "Variable.ttf" in f:
            try:
                font_manager.fontManager.addfont(f)
            except Exception:
                pass
    if any("Inter" in f.name for f in font_manager.fontManager.ttflist):
        break
FONT = "Inter" if any("Inter" in f.name for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
plt.rcParams.update({
    "font.family": FONT, "text.color": INK, "axes.edgecolor": INK,
    "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.linewidth": 0.7, "font.size": 9,
})

PALETTE = {
    "Cycling time savings": "#8FB8DE", "Cycling health benefit": "#F0B27A",
    "Car time savings": "#8CC084", "Car externalities": "#AED6A5", "PT time savings": "#C39BD3",
    "CAPEX": "#C9A184", "OPEX": "#EC9A8E", "Option premium": "#B8B8B8",
    "Construction CO2": "#D9D29A", "Residual value (credit)": "#8FCFA8",
}
THIN = 1.1
Y_BOT = -100.0


def adaptive_status_by_year(pathways_summary_csv, trajectories_csv, trigger1=18070):
    """Majority-scenario adaptive status per year: '' / Threshold / Stage N lead time / built."""
    ps_ad = pd.read_csv(pathways_summary_csv)
    ps_ad = ps_ad[ps_ad.plan == "adaptive"]
    ad = pd.read_csv(trajectories_csv)
    ad = ad[ad.plan == "adaptive"]
    dec1 = pd.to_numeric(ps_ad["stage1_activation_year"], errors="coerce")
    dec2 = pd.to_numeric(ps_ad["stage2_activation_year"], errors="coerce")
    op1 = pd.to_numeric(ps_ad["stage1_scheduled_opening_year"], errors="coerce")
    op2 = pd.to_numeric(ps_ad["stage2_scheduled_opening_year"], errors="coerce")
    status = {}
    for year in range(0, 41):
        g = ad[ad.year == year]
        frac_both = (g.stage == 3).mean()
        frac_s1 = (g.stage >= 1).mean()
        frac_lead1 = ((dec1 <= year) & (op1 > year)).mean()
        frac_lead2 = ((dec2 <= year) & (op2 > year) & dec2.notna()).mean()
        bt = g.set_index("scenario")["bike_trips"]
        frac_cross = ((bt > trigger1) & (g.stage == 0)).mean()
        if frac_both >= 0.5:
            status[year] = "All stages built"
        elif frac_s1 >= 0.5 and op1.notna().mean() >= 0.5 and (op1.le(year).mean() >= 0.5):
            status[year] = "Stage 1 built"
        elif frac_lead1 >= 0.5:
            status[year] = "Stage 1 lead time"
        elif frac_lead2 >= 0.5:
            status[year] = "Stage 2 lead time"
        elif frac_cross >= 0.5:
            status[year] = "Threshold"
        else:
            status[year] = ""
    return status


DEFAULT_TAG = "latest"  # plain results/<phase> folders after cleanup


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default=DEFAULT_TAG)
    ap.add_argument("--years", default="0-40")
    args = ap.parse_args()
    tag = args.tag
    lo, hi = (int(x) for x in args.years.split("-"))
    years = list(range(lo, hi + 1))

    res_base = ROOT / "results" / ("05_appraisal" if tag == "latest" else tag / "05_appraisal")
    traj = pd.read_csv(res_base / "05_niba_pathway_trajectories.csv")
    disc = traj["discount_rate"].iloc[0]
    base_cols = ["bike_time_cost", "bike_health_cost", "car_time_cost", "car_co2_cost",
                 "car_noise_cost", "car_air_cost", "car_acc_cost", "pt_time_cost",
                 "inv_cost", "op_cost", "upfront_cost", "residual_value", "construction_co2_cost"]
    base = traj[traj.plan == "baseline"][["scenario", "year"] + base_cols]
    d = traj.merge(base, on=["scenario", "year"], suffixes=("", "_base"))
    d = d[d.plan != "baseline"].copy()
    d["car_ext"] = sum(d[c] - d[c + "_base"] for c in ["car_co2_cost", "car_noise_cost", "car_air_cost", "car_acc_cost"])
    d["disc_factor"] = 1.0 / (1 + disc) ** d["year_idx"]

    BENEFITS = {
        "Cycling time savings": lambda g: -(g["bike_time_cost"] - g["bike_time_cost_base"]),
        "Cycling health benefit": lambda g: -(g["bike_health_cost"] - g["bike_health_cost_base"]),
        "Car time savings": lambda g: -(g["car_time_cost"] - g["car_time_cost_base"]),
        "Car externalities": lambda g: -g["car_ext"],
        "PT time savings": lambda g: -(g["pt_time_cost"] - g["pt_time_cost_base"]),
    }
    COSTS = {
        "CAPEX": lambda g: -(g["inv_cost"] - g["inv_cost_base"]),
        "OPEX": lambda g: -(g["op_cost"] - g["op_cost_base"]),
        "Option premium": lambda g: -(g["upfront_cost"] - g["upfront_cost_base"]),
        "Construction CO2": lambda g: -(g["construction_co2_cost"] - g["construction_co2_cost_base"]),
        "Residual value (credit)": lambda g: (g["residual_value"] - g["residual_value_base"]),
    }
    PLANS = ["static1", "static2", "staged1", "staged2", "flexible"]
    LABELS = {"static1": "Static 1", "static2": "Static 2", "staged1": "Staged 1",
              "staged2": "Staged 2", "flexible": "Adaptive"}
    all_keys = list(BENEFITS) + list(COSTS)

    series = {}
    for name, fn in {**BENEFITS, **COSTS}.items():
        d["_v"] = fn(d) * d["disc_factor"]
        series[name] = d.groupby(["plan", "year"])["_v"].mean().unstack("year").reindex(columns=range(0, 41), fill_value=0.0).cumsum(axis=1) / 1e6
    tot = sum(series[k] for k in all_keys)

    # only legend components that are non-zero anywhere
    legend_keys = [k for k in all_keys if np.abs(series[k].values).max() > 1e-9]
    dropped = [k for k in all_keys if k not in legend_keys]
    ymax = max(float(np.abs(series[k].values).max()) for k in all_keys)
    ymax = max(ymax, float(np.abs(tot.values).max())) * 1.18
    Y_TOP = ymax

    # fixed-plan statuses: static1/2 built from Year 1 (both stages for static2);
    # staged1 = Stage 1 at Y8 then both at Y15; staged2 = Stage 1 at Y6 then both at Y25
    plan_status = {
        "static1": {y: ("Stage 1 built" if y >= 1 else "") for y in range(0, 41)},
        "static2": {y: ("All stages built" if y >= 1 else "") for y in range(0, 41)},
        "staged1": {y: ("All stages built" if y >= 15 else "Stage 1 built" if y >= 8 else "") for y in range(0, 41)},
        "staged2": {y: ("All stages built" if y >= 25 else "Stage 1 built" if y >= 6 else "") for y in range(0, 41)},
        "flexible": {},  # filled from adaptive_status_by_year below
    }
    status = adaptive_status_by_year(
        ROOT / "results" / ("04_adaptive_planning" if tag == "latest" else tag / "04_adaptive_planning") / "04_pathways_summary.csv",
        ROOT / "results" / ("04_adaptive_planning" if tag == "latest" else tag / "04_adaptive_planning") / "04_pathways_trajectories.csv",
    )
    plan_status["flexible"] = adaptive_status_by_year(
        ROOT / "results" / ("04_adaptive_planning" if tag == "latest" else tag / "04_adaptive_planning") / "04_pathways_summary.csv",
        ROOT / "results" / ("04_adaptive_planning" if tag == "latest" else tag / "04_adaptive_planning") / "04_pathways_trajectories.csv",
    )

    out = ROOT / "figures" / ("npv_lifecycle_seq" if tag == DEFAULT_TAG else tag + "_seq")
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.png"):
        f.unlink()

    ad_all = pd.read_csv(ROOT / "results" / ("04_adaptive_planning" if tag == "latest" else tag / "04_adaptive_planning") / "04_pathways_trajectories.csv")
    ad_all = ad_all[ad_all.plan == "adaptive"]
    staged_stage = {
        "static1": {y: (1 if y >= 1 else 0) for y in range(0, 41)},
        "static2": {y: (3 if y >= 1 else 0) for y in range(0, 41)},
        "staged1": {y: (3 if y >= 15 else 1 if y >= 8 else 0) for y in range(0, 41)},
        "staged2": {y: (3 if y >= 25 else 1 if y >= 6 else 0) for y in range(0, 41)},
    }
    for year in years:
        ad_y = ad_all[ad_all.year == year]
        fig, ax = plt.subplots(figsize=(11.5, 6.3))
        x = np.arange(len(PLANS))
        bp = np.zeros(len(PLANS))
        bn = np.zeros(len(PLANS))
        for name in all_keys:
            v = np.array([series[name].loc[p, year] for p in PLANS])
            pos = np.where(v >= 0, v, 0.0)
            neg = np.where(v < 0, v, 0.0)
            ax.bar(x, pos, bottom=bp, color=PALETTE[name], width=0.72, edgecolor="none")
            ax.bar(x, neg, bottom=bn, color=PALETTE[name], width=0.72, edgecolor="none")
            bp += pos
            bn += neg
        totals = bp + bn
        ax.plot(x, totals, color=INK, lw=THIN, marker="o", ms=4, zorder=5)
        for xi, t in zip(x, totals):
            ax.annotate(f"{t:.0f}", (xi, t), textcoords="offset points", xytext=(0, 5),
                        ha="center", fontsize=8, color=INK)
        # CAPEX / OPEX labels at the center of each plan's own segment, named, collision-free:
        # walk the negative stack top-down so each label sits inside its own band
        neg_stack_top = np.zeros(len(PLANS))
        for comp in ("CAPEX", "OPEX", "Option premium", "Construction CO2"):
            if comp not in legend_keys and comp not in PALETTE:
                continue
            v = np.array([series[comp].loc[p, year] for p in PLANS])
            for xi, vv in zip(x, v):
                if vv < 0:
                    neg_stack_top[xi] += vv
            if comp in ("CAPEX", "OPEX"):
                for xi, vv in zip(x, v):
                    if vv <= -4:  # tall enough to hold a label
                        centre = neg_stack_top[xi] - vv / 2  # centre of this segment within the stack
                        ax.annotate(f"{comp} {vv:.0f}", (xi, centre), ha="center", va="center",
                                    fontsize=6.5, color=INK, alpha=0.9)
        ax.axhline(0, color=INK, lw=0.6, alpha=0.55)
        ax.set_xticks(x)
        ax.set_xticklabels([LABELS[p] for p in PLANS])
        # per-plan status label in a second row genuinely BELOW the x tick labels
        # (y in axes fraction, negative = below the tick labels)
        for i, pl in enumerate(PLANS):
            sub = plan_status[pl].get(year, "")
            if sub:
                ax.text(i, -0.155, sub, transform=ax.get_xaxis_transform(),
                        ha="center", va="top", fontsize=7.5, color=INK, alpha=0.75)
        ax.set_ylabel("cumulative discounted NPV vs baseline (MCHF)")
        ax.set_ylim(Y_BOT, Y_TOP)
        ax.set_title("Life-cycle NPV components per plan", loc="left", fontsize=12,
                     color=INK, fontweight="bold", pad=14)
        ax.text(1.0, 1.02, f"Year {year}", transform=ax.transAxes, ha="right",
                va="bottom", fontsize=12, color=INK)
        # progress bar under "Year X"
        pb = fig.add_axes([0.86, 0.945, 0.115, 0.018])
        pb.add_patch(Rectangle((0, 0), 1, 1, facecolor="#E5E5E5", edgecolor="none"))
        pb.add_patch(Rectangle((0, 0), year / 40, 1, facecolor=INK, edgecolor="none"))
        pb.set_xlim(0, 1)
        pb.set_ylim(0, 1)
        pb.axis("off")
        handles = [Patch(facecolor=PALETTE[k], edgecolor="none", label=k) for k in legend_keys]
        handles.append(plt.Line2D([0], [0], color=INK, lw=THIN, marker="o", ms=4, label="Total NPV"))
        leg = ax.legend(handles=handles, fontsize=7.5, ncol=1, loc="upper left",
                        bbox_to_anchor=(1.01, 1.0), frameon=False)
        stage_cols = {0: "#B8B8B8", 1: "#E8B04B", 2: "#6FA8DC", 3: "#7FBF7F"}
        # stage trackers only for the staged plans and the adaptive mix
        y0 = 0.26
        for k, pl in enumerate(["staged1", "staged2", "flexible"]):
            tpk = fig.add_axes([0.815, y0 - k * 0.05, 0.15, 0.03])
            if pl == "flexible":
                shares_p = [float((ad_y.stage == s).mean()) for s in (0, 1, 2, 3)]
                title = "Adaptive"
            else:
                st = staged_stage[pl].get(year, 0)
                shares_p = [1.0 if st == s else 0.0 for s in (0, 1, 2, 3)]
                title = LABELS[pl]
            left = 0.0
            for s in (0, 1, 2, 3):
                if shares_p[s] > 0:
                    tpk.add_patch(Rectangle((left, 0), shares_p[s], 1, facecolor=stage_cols[s],
                                            edgecolor="white", lw=0.5))
                    left += shares_p[s]
            tpk.set_xlim(0, 1); tpk.set_ylim(0, 1); tpk.axis("off")
            tpk.set_title(title, fontsize=6.5, color=INK, loc="left", pad=1)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(axis="y", alpha=0.18, lw=0.5)
        fig.subplots_adjust(left=0.07, right=0.80, top=0.88, bottom=0.20)
        fig.savefig(out / f"npv_lifecycle_year_{year:02d}.png", dpi=110)
        plt.close(fig)
        if year % 10 == 0 or year == years[-1]:
            print("wrote year", year, "adaptive status:", repr(plan_status["flexible"].get(year)))

    print(f"done: {len(list(out.glob('*.png')))} frames in {out}")
    print(f"legend dropped (all-zero): {dropped}")
    print(f"font={FONT} ink={INK} ylim=({Y_BOT:.0f}, {Y_TOP:.0f})")


if __name__ == "__main__":
    main()
