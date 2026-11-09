"""Architecture diagram of the ambient BAS operator (paper Fig. 1)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

OUT = Path(__file__).resolve().parent / "figures"
INK, MUTED = "#0b0b0b", "#52514e"
BLUE, BLUE_L = "#2a78d6", "#dce9f9"
ORANGE_L, AQUA_L, GRAY_L, YEL_L = "#fde3d6", "#d4f1e6", "#efeeea", "#fcefd0"


def box(ax, x, y, w, h, title, lines=(), fc=GRAY_L, ec="#8a8984", tsize=8.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.012", fc=fc, ec=ec, lw=0.9))
    ax.text(x + w / 2, y + h - 0.022, title, ha="center", va="top", fontsize=tsize, weight="bold", color=INK)
    for i, s in enumerate(lines):
        ax.text(x + w / 2, y + h - 0.058 - i * 0.031, s, ha="center", va="top", fontsize=6.6, color=MUTED)


def arrow(ax, p, q, text=None, color=MUTED, rad=0.0, off=(0, 0.012), ls="-", style="-|>"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=9, lw=1.0, color=color,
                                 connectionstyle=f"arc3,rad={rad}", linestyle=ls))
    if text:
        ax.text((p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], text, ha="center", fontsize=6.3, color=MUTED)


def main():
    fig = plt.figure(figsize=(7.4, 4.3))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    # ---- outer frame: EmuBAS
    ax.add_patch(FancyBboxPatch((0.01, 0.02), 0.27, 0.93, boxstyle="round,pad=0.005,rounding_size=0.015", fc="white", ec="#c3c2b7", lw=0.8))
    ax.text(0.145, 0.935, "Emulated building (EmuBAS)", ha="center", fontsize=8, weight="bold", color=INK)
    box(ax, 0.03, 0.76, 0.23, 0.14, "People (simulated)", ["occupant free-text messages", "facility-manager requests"], fc=YEL_L)
    box(ax, 0.03, 0.47, 0.23, 0.23, "Outer space (real world)", ["sensor errors, occupancy", "labelled faults (truth)", "PMV/PPD -> complaints", "BAS sequences on observed data"], fc=GRAY_L)
    box(ax, 0.03, 0.27, 0.23, 0.16, "Inner space: EnergyPlus", ["DOE large office, 16 zones", "4 AHUs, chillers, boiler", "5-min lock-step"], fc=GRAY_L)
    box(ax, 0.03, 0.06, 0.23, 0.16, "Maintenance crew", ["repairs if work order names", "the faulty equipment;", "feedback to the agent"], fc=YEL_L)
    # ---- attention gate
    box(ax, 0.34, 0.50, 0.22, 0.39, "Attention gate (always on)",
        ["normal-behaviour models", "(70 GBRT residual monitors)", "expert rules (APAR-style)", "alarm onsets, DR / price", "messages (always salient)",
         "07:00 / 19:00 reviews", "self-scheduled follow-ups", "batching, cooldown,", "own-override suppression"], fc=AQUA_L, ec="#1baf7a")
    # ---- LLM operator
    box(ax, 0.62, 0.50, 0.36, 0.39, "Ambient LLM operator",
        ["system prompt: goals, operating policy,", "building card, sequence of operations", "new messages + events + technician feedback",
         "working memory: cases, own actions, work orders", "ReAct tool loop (≤10 turns)", "", "", ""], fc=BLUE_L, ec=BLUE)
    ax.text(0.80, 0.66, "GLM-5.3-Flash / Qwen3.6-27B (local, open weights)", ha="center", fontsize=6.4, color=BLUE, style="italic")
    # ---- tools and envelope
    box(ax, 0.81, 0.26, 0.17, 0.19, "Read tools", ["overview, zone, equipment", "points, trends", "anomalies, alarms"], fc=GRAY_L)
    box(ax, 0.62, 0.26, 0.17, 0.19, "Act tools", ["set-point offsets / overrides", "work orders", "replies, notify manager", "notes, follow-ups"], fc=ORANGE_L, ec="#eb6834")
    box(ax, 0.34, 0.06, 0.22, 0.34, "Safety envelope", ["allowed points only", "fixed bounds", "<= 12 h expiry", "write budget per wake-up", "priority-10 overrides", "rejections returned", "to the agent", "replies routed to people"], fc=GRAY_L)
    # ---- arrows
    arrow(ax, (0.26, 0.60), (0.34, 0.60), "telemetry,\nalarms, grid", off=(0, 0.012))
    arrow(ax, (0.26, 0.83), (0.34, 0.83), "messages /\nreplies", off=(0, 0.012), style="<|-|>")
    arrow(ax, (0.145, 0.47), (0.145, 0.43), style="<|-|>", color="#8a8984")
    arrow(ax, (0.56, 0.70), (0.62, 0.70), "wake-up\n+ batch", off=(0, 0.015))
    arrow(ax, (0.705, 0.50), (0.705, 0.45))
    arrow(ax, (0.895, 0.50), (0.895, 0.45))
    arrow(ax, (0.62, 0.33), (0.56, 0.33))
    arrow(ax, (0.34, 0.39), (0.26, 0.49), "set points", off=(0.045, -0.005))
    arrow(ax, (0.34, 0.13), (0.26, 0.13), "work orders", off=(0, 0.01))
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / "fig_arch.pdf")
    fig.savefig(OUT / "fig_arch.png", dpi=300)


if __name__ == "__main__":
    main()
