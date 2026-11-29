"""Hole-pattern layout for perforated sheet-metal panels (speaker grilles, vents).

All dimensions are in millimetres. The origin is the panel's bottom-left corner.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Tuple

SHAPES = ("round", "square", "hex")


@dataclass(frozen=True)
class Hole:
    x: float
    y: float


@dataclass
class Pattern:
    width: float
    height: float
    shape: str = "round"
    size: float = 3.0          # diameter (round), side (square), across-flats (hex)
    pitch: float = 5.0         # centre-to-centre distance between neighbours in a row
    margin: float = 10.0       # unperforated border on every edge
    stagger: bool = True       # 60 degree staggered rows (densest, most common for grilles)
    holes: List[Hole] = field(default_factory=list, init=False)

    def __post_init__(self) -> None:
        self.validate()
        self.holes = self._layout()

    # ------------------------------------------------------------------ checks
    def validate(self) -> None:
        if self.shape not in SHAPES:
            raise ValueError(f"shape must be one of {SHAPES}, got {self.shape!r}")
        for name in ("width", "height", "size", "pitch"):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive")
        if self.margin < 0:
            raise ValueError("margin cannot be negative")
        if self.web <= 0:
            raise ValueError(
                f"size {self.size} is too large for pitch {self.pitch} with this "
                f"shape/layout: neighbouring holes would touch or overlap"
            )
        if 2 * self.margin + self.extent >= min(self.width, self.height):
            raise ValueError("margin too large: no room left for holes")

    @property
    def extent(self) -> float:
        """Largest distance across one hole (its bounding-circle diameter)."""
        if self.shape == "round":
            return self.size
        if self.shape == "square":
            return self.size * math.sqrt(2)
        return self.size * 2 / math.sqrt(3)  # hex across corners

    @property
    def web(self) -> float:
        """Narrowest strip of metal left between two neighbouring holes."""
        p, s = self.pitch, self.size
        if self.shape == "square":
            # Axis-aligned squares: gap = max(dx, dy) - side for each neighbour.
            # In a 60-degree stagger the diagonal neighbour sits 0.866 p above.
            return (p * math.sqrt(3) / 2 if self.stagger else p) - s
        if self.shape == "hex" and not self.stagger:
            # Pointy-top hexes in straight rows meet vertex-to-vertex vertically.
            return p - self.extent
        return p - s  # round, or hex in a honeycomb (flat sides face every neighbour)

    # ------------------------------------------------------------------ layout
    def _layout(self) -> List[Hole]:
        r = self.extent / 2
        x0, x1 = self.margin + r, self.width - self.margin - r
        y0, y1 = self.margin + r, self.height - self.margin - r
        row_gap = self.pitch * math.sqrt(3) / 2 if self.stagger else self.pitch

        span_x, span_y = x1 - x0, y1 - y0

        # Build one rigid lattice (so every staggered row keeps its exact
        # half-pitch offset), then centre the whole block inside the margins.
        rows = int(math.floor(span_y / row_gap + 1e-9)) + 1
        pts: List[Tuple[float, float]] = []
        for i in range(rows):
            offset = self.pitch / 2 if (self.stagger and i % 2) else 0.0
            if offset > span_x + 1e-9:
                continue
            cols = int(math.floor((span_x - offset) / self.pitch + 1e-9)) + 1
            pts.extend((offset + j * self.pitch, i * row_gap) for j in range(cols))

        dx = x0 + (span_x - max(x for x, _ in pts)) / 2
        dy = y0 + (span_y - max(y for _, y in pts)) / 2
        return [Hole(round(x + dx, 4), round(y + dy, 4)) for x, y in pts]

    # ------------------------------------------------------------------ geometry
    def outline(self, hole: Hole) -> List[Tuple[float, float]]:
        """Polygon vertices for square/hex holes (round holes return [])."""
        if self.shape == "square":
            h = self.size / 2
            pts = [(-h, -h), (h, -h), (h, h), (-h, h)]
        elif self.shape == "hex":
            R = self.size / math.sqrt(3)  # circumradius from across-flats
            pts = [(R * math.cos(math.radians(30 + 60 * k)),
                    R * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
        else:
            return []
        return [(round(hole.x + px, 4), round(hole.y + py, 4)) for px, py in pts]

    @property
    def hole_area(self) -> float:
        if self.shape == "round":
            return math.pi * (self.size / 2) ** 2
        if self.shape == "square":
            return self.size ** 2
        return math.sqrt(3) / 2 * self.size ** 2  # hex from across-flats

    @property
    def hole_perimeter(self) -> float:
        if self.shape == "round":
            return math.pi * self.size
        if self.shape == "square":
            return 4 * self.size
        return 6 * self.size / math.sqrt(3)

    # ------------------------------------------------------------------ stats
    def stats(self) -> dict:
        n = len(self.holes)
        panel = self.width * self.height
        perf_w = self.width - 2 * self.margin
        perf_h = self.height - 2 * self.margin
        return {
            "holes": n,
            "open_area_panel_pct": round(100 * n * self.hole_area / panel, 2),
            "open_area_perforated_zone_pct": round(100 * n * self.hole_area / (perf_w * perf_h), 2),
            "open_area_theoretical_pct": round(self.theoretical_open_area(), 2),
            "web_mm": round(self.web, 3),
            "cut_length_mm": round(n * self.hole_perimeter, 1),
            "pierces": n,
        }

    def theoretical_open_area(self) -> float:
        """Open area of an infinite sheet with this pattern (standard perforation formula)."""
        cell = self.pitch ** 2 * (math.sqrt(3) / 2 if self.stagger else 1.0)
        return 100 * self.hole_area / cell

    def estimate_cut_time(self, feed_mm_min: float, pierce_s: float) -> float:
        """Rough laser time in minutes: cutting at a feed rate plus one pierce per hole."""
        if feed_mm_min <= 0 or pierce_s < 0:
            raise ValueError("feed must be positive and pierce time non-negative")
        s = self.stats()
        return s["cut_length_mm"] / feed_mm_min + s["pierces"] * pierce_s / 60
