"""Single shared colour scheme for every plot in the project.

Import from notebooks and scripts:
    from helpers.plot_style import STAGE_COLORS, PLAN_COLORS, COMPONENT_PALETTE, INK, setup_style
    setup_style()  # registers Inter font + ink colour rcParams

Palette (2026-11-30, pale pastels, one hue per concept):
  stage 0 baseline = grey, stage 1 = amber, stage 2 = blue, stage 3 both = green
  (same hues as stages.py STATE_COLORS, pastel-ified; identical in every plot)
  plans get their own consistent pastels; NPV components use COMPONENT_PALETTE.
"""
import glob
import os
from pathlib import Path

INK = "#222222"

# stage 0..3 — same hue in every single plot (incl. the lifecycle tracker)
STAGE_COLORS = {0: "#B8B8B8", 1: "#E8B04B", 2: "#6FA8DC", 3: "#7FBF7F"}
STAGE_LABELS = {0: "Baseline", 1: "Stage 1", 2: "Stage 2", 3: "All stages"}

# plans — consistent across NB02/03/04/05 and the sequence
PLAN_COLORS = {
    "baseline": "#B8B8B8",
    "static1": "#6FA8DC",
    "static2": "#7FBF7F",
    "staged1": "#E8B04B",
    "staged2": "#A98BD4",
    "flexible": "#8FD0CE",
    "adaptive": "#8FD0CE",
}

# NPV component palette (bars in the lifecycle sequence + NB05 component plots)
COMPONENT_PALETTE = {
    "Cycling time savings": "#8FB8DE",
    "Cycling health benefit": "#F0B27A",
    "Car time savings": "#8CC084",
    "Car externalities": "#AED6A5",
    "PT time savings": "#C39BD3",
    "CAPEX": "#C9A184",
    "OPEX": "#EC9A8E",
    "Option premium": "#B8B8B8",
    "Construction CO2": "#D9D29A",
    "Residual value (credit)": "#8FCFA8",
}


def setup_style():
    """Register the vendored Inter font and the ink colour; returns font name."""
    import matplotlib
    from matplotlib import font_manager

    here = Path(__file__).resolve().parent
    for cand in [here / "fonts", Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "tectonic/fonts/inter"]:
        if not cand.is_dir():
            continue
        for f in glob.glob(str(cand / "**/*.ttf"), recursive=True):
            if "Regular" in f or "Variable.ttf" in f:
                try:
                    font_manager.fontManager.addfont(f)
                except Exception:
                    pass
    font = "Inter" if any("Inter" in f.name for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
    matplotlib.rcParams.update({
        "font.family": font,
        "text.color": INK,
        "axes.edgecolor": INK,
        "axes.labelcolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "axes.linewidth": 0.7,
    })
    return font
