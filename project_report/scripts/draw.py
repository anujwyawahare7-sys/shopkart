"""Tiny matplotlib helpers for drawing box-and-arrow diagrams."""

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import (  # noqa: E402
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    Polygon,
    Rectangle,
)

plt.rcParams["font.family"] = "DejaVu Sans"

OUT = Path(__file__).resolve().parent.parent / "figures"
OUT.mkdir(exist_ok=True)

INK = "#1f2d3d"
BLUE = "#e8f0fb"
BLUE_EDGE = "#2c4f86"
ORANGE = "#fff1dc"
ORANGE_EDGE = "#b26a00"
GREEN = "#e6f4ea"
GREEN_EDGE = "#2e7d32"
GREY = "#f2f2f2"
GREY_EDGE = "#555555"
PURPLE = "#f1e9fb"
PURPLE_EDGE = "#5e35b1"


class Diagram:
    def __init__(self, w: float, h: float):
        self.w, self.h = w, h
        self.fig = plt.figure(figsize=(w, h))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, w)
        self.ax.set_ylim(0, h)
        self.ax.axis("off")

    # ---------- shapes ----------
    def box(self, x, y, w, h, text="", fc="white", ec=INK, lw=1.2, rounded=True, fs=9, bold=False,
            color=INK, z=3, ls="-", va="center", ha="center", pad_top=0.0):
        style = "round,pad=0,rounding_size=0.08" if rounded else "square,pad=0"
        self.ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=style, fc=fc, ec=ec, lw=lw, zorder=z, linestyle=ls))
        if text:
            if va == "top":
                self.ax.text(x + w / 2 if ha == "center" else x + 0.1, y + h - 0.08 - pad_top, text, ha=ha, va="top",
                             fontsize=fs, weight="bold" if bold else "normal", color=color, zorder=z + 1)
            else:
                self.ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
                             weight="bold" if bold else "normal", color=color, zorder=z + 1, linespacing=1.25)
        return (x, y, w, h)

    def cbox(self, cx, cy, w, h, text="", **kw):
        return self.box(cx - w / 2, cy - h / 2, w, h, text, **kw)

    def ellipse(self, cx, cy, w, h, text="", fc="white", ec=INK, fs=8.5, lw=1.1, z=3):
        self.ax.add_patch(Ellipse((cx, cy), w, h, fc=fc, ec=ec, lw=lw, zorder=z))
        if text:
            self.ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color=INK, zorder=z + 1, linespacing=1.15)
        return (cx - w / 2, cy - h / 2, w, h)

    def circle(self, cx, cy, r, text="", fc="white", ec=INK, fs=8.5, lw=1.2, z=3, bold=False):
        self.ax.add_patch(Circle((cx, cy), r, fc=fc, ec=ec, lw=lw, zorder=z))
        if text:
            self.ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color=INK, zorder=z + 1,
                         weight="bold" if bold else "normal", linespacing=1.15)
        return (cx - r, cy - r, 2 * r, 2 * r)

    def diamond(self, cx, cy, w, h, text="", fc="white", ec=INK, fs=8, z=3):
        pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
        self.ax.add_patch(Polygon(pts, closed=True, fc=fc, ec=ec, lw=1.1, zorder=z))
        if text:
            self.ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color=INK, zorder=z + 1, linespacing=1.1)
        return (cx - w / 2, cy - h / 2, w, h)

    def store(self, x, y, w, h, ident, text, fs=8.5, z=3):
        """DFD data store: open-ended rectangle with an id compartment."""
        self.ax.add_patch(Rectangle((x, y), w, h, fc=GREY, ec="none", zorder=z))
        self.ax.plot([x, x + w], [y + h, y + h], color=INK, lw=1.1, zorder=z + 1)
        self.ax.plot([x, x + w], [y, y], color=INK, lw=1.1, zorder=z + 1)
        self.ax.plot([x, x], [y, y + h], color=INK, lw=1.1, zorder=z + 1)
        self.ax.plot([x + 0.45, x + 0.45], [y, y + h], color=INK, lw=1.0, zorder=z + 1)
        self.ax.text(x + 0.225, y + h / 2, ident, ha="center", va="center", fontsize=fs, weight="bold", zorder=z + 2)
        self.ax.text(x + 0.55, y + h / 2, text, ha="left", va="center", fontsize=fs, zorder=z + 2)
        return (x, y, w, h)

    def cylinder(self, cx, cy, w, h, text="", fc=GREY, ec=INK, fs=8.5, z=3):
        e = h * 0.18
        self.ax.add_patch(Rectangle((cx - w / 2, cy - h / 2 + e / 2), w, h - e, fc=fc, ec="none", zorder=z))
        self.ax.add_patch(Ellipse((cx, cy - h / 2 + e / 2), w, e, fc=fc, ec=ec, lw=1.1, zorder=z))
        self.ax.add_patch(Rectangle((cx - w / 2, cy - h / 2 + e / 2), w, h - e, fc=fc, ec="none", zorder=z + 0.1))
        self.ax.plot([cx - w / 2, cx - w / 2], [cy - h / 2 + e / 2, cy + h / 2 - e / 2], color=ec, lw=1.1, zorder=z + 0.2)
        self.ax.plot([cx + w / 2, cx + w / 2], [cy - h / 2 + e / 2, cy + h / 2 - e / 2], color=ec, lw=1.1, zorder=z + 0.2)
        self.ax.add_patch(Ellipse((cx, cy + h / 2 - e / 2), w, e, fc=fc, ec=ec, lw=1.1, zorder=z + 0.3))
        # bottom arc in front
        from matplotlib.patches import Arc
        self.ax.add_patch(Arc((cx, cy - h / 2 + e / 2), w, e, theta1=180, theta2=360, ec=ec, lw=1.1, zorder=z + 0.3))
        if text:
            self.ax.text(cx, cy - e / 4, text, ha="center", va="center", fontsize=fs, zorder=z + 1, linespacing=1.2)
        return (cx - w / 2, cy - h / 2, w, h)

    def actor(self, cx, cy, label, fs=9):
        """Stick figure whose feet are at cy - 0.45 and head top at cy + 0.45."""
        ax = self.ax
        ax.add_patch(Circle((cx, cy + 0.33), 0.12, fc="white", ec=INK, lw=1.3, zorder=4))
        ax.plot([cx, cx], [cy + 0.21, cy - 0.12], color=INK, lw=1.3, zorder=4)
        ax.plot([cx - 0.22, cx + 0.22], [cy + 0.1, cy + 0.1], color=INK, lw=1.3, zorder=4)
        ax.plot([cx, cx - 0.17], [cy - 0.12, cy - 0.45], color=INK, lw=1.3, zorder=4)
        ax.plot([cx, cx + 0.17], [cy - 0.12, cy - 0.45], color=INK, lw=1.3, zorder=4)
        ax.text(cx, cy - 0.55, label, ha="center", va="top", fontsize=fs, weight="bold", zorder=4)

    def text(self, x, y, s, fs=8, ha="center", va="center", bold=False, color=INK, italic=False, z=6, bg=None, rot=0):
        kw = {}
        if bg:
            kw["bbox"] = dict(boxstyle="square,pad=0.08", fc=bg, ec="none")
        self.ax.text(x, y, s, fontsize=fs, ha=ha, va=va, weight="bold" if bold else "normal", color=color,
                     style="italic" if italic else "normal", zorder=z, linespacing=1.2, rotation=rot, **kw)

    # ---------- connectors ----------
    def arrow(self, p1, p2, label=None, style="-|>", ls="-", color=INK, lw=1.1, fs=7.5, rad=0.0, t=0.5,
              off=(0, 0), z=2, ms=11, label_bg="white"):
        self.ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=ms,
                                          connectionstyle=f"arc3,rad={rad}", lw=lw, color=color,
                                          linestyle=ls, zorder=z, shrinkA=0, shrinkB=0))
        if label:
            x = p1[0] + (p2[0] - p1[0]) * t + off[0]
            y = p1[1] + (p2[1] - p1[1]) * t + off[1]
            self.text(x, y, label, fs=fs, bg=label_bg)

    def path(self, pts, style="-|>", ls="-", color=INK, lw=1.1, z=2, ms=11):
        """Orthogonal/polyline connector; arrow head on the last segment only."""
        xs, ys = zip(*pts)
        if len(pts) > 2:
            self.ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, ls=ls, zorder=z, solid_capstyle="butt")
        self.arrow(pts[-2], pts[-1], style=style, ls=ls, color=color, lw=lw, z=z, ms=ms)

    def line(self, p1, p2, color=INK, lw=1.0, ls="-", z=1):
        self.ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=color, lw=lw, ls=ls, zorder=z)

    def save(self, name: str, dpi: int = 220):
        path = OUT / f"{name}.png"
        self.fig.savefig(path, dpi=dpi, facecolor="white", bbox_inches="tight", pad_inches=0.12)
        plt.close(self.fig)
        return path


# ---------- geometry helpers ----------
def top(b):
    x, y, w, h = b
    return (x + w / 2, y + h)


def bottom(b):
    x, y, w, h = b
    return (x + w / 2, y)


def left(b, dy=0.0):
    x, y, w, h = b
    return (x, y + h / 2 + dy)


def right(b, dy=0.0):
    x, y, w, h = b
    return (x + w, y + h / 2 + dy)


def center(b):
    x, y, w, h = b
    return (x + w / 2, y + h / 2)


def edge_point(b, toward, kind="rect"):
    """Point where the ray from the centre of b toward `toward` leaves the shape."""
    cx, cy = center(b)
    _, _, w, h = b
    dx, dy = toward[0] - cx, toward[1] - cy
    if dx == 0 and dy == 0:
        return (cx, cy)
    if kind == "ellipse":
        a, bb = w / 2, h / 2
        k = 1 / math.sqrt((dx / a) ** 2 + (dy / bb) ** 2)
        return (cx + dx * k, cy + dy * k)
    if kind == "diamond":
        k = 1 / (abs(dx) / (w / 2) + abs(dy) / (h / 2))
        return (cx + dx * k, cy + dy * k)
    sx = (w / 2) / abs(dx) if dx else math.inf
    sy = (h / 2) / abs(dy) if dy else math.inf
    k = min(sx, sy)
    return (cx + dx * k, cy + dy * k)
