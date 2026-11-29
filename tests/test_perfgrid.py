import math

import pytest

from perfgrid import Pattern, to_dxf, to_svg
from perfgrid.cli import main


def test_holes_stay_inside_margin():
    p = Pattern(300, 200, size=4, pitch=6, margin=12)
    r = p.extent / 2
    for h in p.holes:
        assert 12 + r - 1e-6 <= h.x <= 300 - 12 - r + 1e-6
        assert 12 + r - 1e-6 <= h.y <= 200 - 12 - r + 1e-6


def test_no_overlap_between_neighbours():
    p = Pattern(120, 80, size=3, pitch=5)
    pts = [(h.x, h.y) for h in p.holes]
    closest = min(math.dist(a, b) for i, a in enumerate(pts) for b in pts[i + 1:])
    assert closest == pytest.approx(5, abs=1e-3)  # stagger keeps all neighbours at one pitch


def test_straight_grid_count():
    # 100x100, margin 10, 2 mm holes at 10 mm pitch: centres from 11 to 89 -> 8 per axis
    p = Pattern(100, 100, size=2, pitch=10, margin=10, stagger=False)
    assert len(p.holes) == 64


def test_theoretical_open_area_matches_standard_formula():
    p = Pattern(500, 500, size=3, pitch=5)
    assert p.theoretical_open_area() == pytest.approx(90.69 * (3 / 5) ** 2, rel=1e-3)
    q = Pattern(500, 500, size=3, pitch=5, stagger=False)
    assert q.theoretical_open_area() == pytest.approx(78.54 * (3 / 5) ** 2, rel=1e-3)


def test_zone_open_area_approaches_theory_on_large_panel():
    p = Pattern(1000, 1000, size=3, pitch=5, margin=0.01)
    assert p.stats()["open_area_perforated_zone_pct"] == pytest.approx(
        p.theoretical_open_area(), rel=0.02)


@pytest.mark.parametrize("shape", ["round", "square", "hex"])
def test_exports_contain_every_hole(shape):
    p = Pattern(100, 60, shape=shape, size=3, pitch=6)
    svg, dxf = to_svg(p), to_dxf(p)
    n = len(p.holes)
    if shape == "round":
        assert svg.count("<circle") == n
        assert dxf.count("CIRCLE\n") == n
    else:
        assert svg.count("<polygon") == n
        sides = 4 if shape == "square" else 6
        assert dxf.count("0\nLINE\n") == 4 + n * sides  # 4 outline edges
    assert dxf.rstrip().endswith("EOF")


def test_hex_outline_is_regular():
    p = Pattern(50, 50, shape="hex", size=4, pitch=6)
    pts = p.outline(p.holes[0])
    edges = [math.dist(a, b) for a, b in zip(pts, pts[1:] + pts[:1])]
    assert all(e == pytest.approx(4 / math.sqrt(3), abs=1e-3) for e in edges)


@pytest.mark.parametrize("shape,stagger", [
    ("round", True), ("round", False), ("square", True),
    ("square", False), ("hex", True), ("hex", False)])
def test_web_matches_actual_clearance(shape, stagger):
    """Measure the true gap between nearby holes and check the reported web matches it."""
    p = Pattern(80, 80, shape=shape, size=3, pitch=5, margin=5, stagger=stagger)
    from itertools import combinations

    def gap(a, b):
        if shape == "round":
            return math.dist((a.x, a.y), (b.x, b.y)) - p.size
        # polygons: min vertex-to-edge distance either way is enough for convex shapes
        A, B = p.outline(a), p.outline(b)

        def seg(pt, u, v):
            ux, uy = v[0] - u[0], v[1] - u[1]
            t = max(0, min(1, ((pt[0] - u[0]) * ux + (pt[1] - u[1]) * uy) / (ux * ux + uy * uy)))
            return math.dist(pt, (u[0] + t * ux, u[1] + t * uy))
        d1 = min(seg(q, u, v) for q in A for u, v in zip(B, B[1:] + B[:1]))
        d2 = min(seg(q, u, v) for q in B for u, v in zip(A, A[1:] + A[:1]))
        return min(d1, d2)

    near = [h for h in p.holes if abs(h.x - 40) < 12 and abs(h.y - 40) < 12]
    actual = min(gap(a, b) for a, b in combinations(near, 2))
    assert p.web == pytest.approx(actual, abs=1e-3)


def test_square_stagger_overlap_rejected():
    with pytest.raises(ValueError):
        Pattern(100, 100, shape="square", size=4.5, pitch=5)  # 0.866*5 = 4.33 < 4.5


@pytest.mark.parametrize("kwargs", [
    dict(size=5, pitch=5),
    dict(shape="star"),
    dict(margin=60),
    dict(size=-1),
])
def test_invalid_input_raises(kwargs):
    with pytest.raises(ValueError):
        Pattern(100, 100, **kwargs)


def test_cut_time_estimate():
    p = Pattern(100, 100, size=2, pitch=10, margin=10, stagger=False)  # 64 holes
    t = p.estimate_cut_time(feed_mm_min=1000, pierce_s=0.6)
    assert t == pytest.approx(64 * math.pi * 2 / 1000 + 64 * 0.6 / 60, rel=1e-3)


def test_cli_writes_files(tmp_path, capsys):
    out = tmp_path / "grille"
    assert main(["200", "120", "--size", "4", "--pitch", "6", "--out", str(out), "--json"]) == 0
    assert (tmp_path / "grille.svg").exists() and (tmp_path / "grille.dxf").exists()
    assert '"holes"' in capsys.readouterr().out


def test_cli_rejects_bad_input(capsys):
    assert main(["100", "100", "--size", "6", "--pitch", "5"]) == 2
    assert "error" in capsys.readouterr().err
