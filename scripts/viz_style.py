"""One chart style for the whole project.

Every figure imports from here, so the charts read as one set rather than as
whatever matplotlib defaulted to that day. Colours come from a validated
palette: the categorical slots are ordered so that adjacent pairs stay apart
for colourblind readers, so take them in order and do not reshuffle.

Usage:
    from viz_style import setup, PALETTE, save
    setup()
    fig, ax = plt.subplots()
    ...
    save(fig, "monthly_revenue")
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt

FIGURES_DIR = Path(__file__).resolve().parents[1] / "outputs" / "figures"

# Categorical slots, in order. Slot 1 is the default single-series colour.
PALETTE = {
    "light": ["#2a78d6", "#eb6834", "#1baf7a", "#eda100",
              "#e87ba4", "#008300", "#4a3aa7", "#e34948"],
    "dark": ["#3987e5", "#d95926", "#199e70", "#c98500",
             "#d55181", "#008300", "#9085e9", "#e66767"],
}

# One hue, light to dark, for magnitude.
SEQUENTIAL = {
    "light": ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#2a78d6", "#256abf", "#184f95"],
    "dark": ["#104281", "#184f95", "#256abf", "#2a78d6", "#3987e5", "#5598e7", "#86b6ef"],
}

INK = {
    "light": {"surface": "#fcfcfb", "primary": "#0b0b0b", "secondary": "#52514e",
              "muted": "#898781", "grid": "#e1e0d9", "axis": "#c3c2b7"},
    "dark": {"surface": "#1a1a19", "primary": "#ffffff", "secondary": "#c3c2b7",
             "muted": "#898781", "grid": "#2c2c2a", "axis": "#383835"},
}

_mode = "light"


def setup(mode="light"):
    """Apply the project chart style. Call once before plotting."""
    global _mode
    _mode = mode
    ink = INK[mode]

    mpl.rcParams.update({
        "figure.facecolor": ink["surface"],
        "axes.facecolor": ink["surface"],
        "savefig.facecolor": ink["surface"],
        "savefig.dpi": 160,
        "savefig.bbox": "tight",

        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "system-ui", "DejaVu Sans"],
        "font.size": 10,

        "axes.titlesize": 13,
        "axes.titleweight": "600",
        "axes.titlecolor": ink["primary"],
        "axes.titlelocation": "left",
        # Roomy enough that annotate() can sit between the title and the axes.
        "axes.titlepad": 30,
        "axes.labelsize": 10,
        "axes.labelcolor": ink["secondary"],

        # Recessive chrome: no box round the plot, hairline horizontal grid only.
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": True,
        "axes.edgecolor": ink["axis"],
        "axes.linewidth": 1.0,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "grid.color": ink["grid"],
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,

        "xtick.color": ink["muted"],
        "ytick.color": ink["muted"],
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "xtick.major.size": 0,
        "ytick.major.size": 0,

        "lines.linewidth": 2.0,
        "lines.markersize": 5,

        "legend.frameon": False,
        "legend.fontsize": 9,
        "legend.labelcolor": ink["secondary"],
    })


def colors():
    return PALETTE[_mode]


def sequential():
    return SEQUENTIAL[_mode]


def ink():
    return INK[_mode]


def annotate(ax, text, y=1.02):
    """A subtitle under the title, for the one sentence the chart is making."""
    ax.text(0, y, text, transform=ax.transAxes, ha="left", va="bottom",
            fontsize=9.5, color=INK[_mode]["secondary"])


def save(fig, name, close=False):
    """Write the figure to outputs/figures/.

    Leaves the figure open by default so a notebook still renders it inline;
    pass close=True from a script that is only producing files.
    """
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    path = FIGURES_DIR / f"{name}.png"
    fig.savefig(path)
    if close:
        plt.close(fig)
    return path