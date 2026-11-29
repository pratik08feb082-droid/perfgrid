"""Write a Pattern to SVG (preview / CorelDRAW import) and DXF R12 (laser / CNC punch)."""

from __future__ import annotations

from .core import Pattern


def to_svg(p: Pattern, stroke: float = 0.1) -> str:
    # SVG's y axis points down, so flip y to keep the panel's origin bottom-left.
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{p.width}mm" height="{p.height}mm" '
        f'viewBox="0 0 {p.width} {p.height}">',
        f'<g fill="none" stroke="#000" stroke-width="{stroke}">',
        f'<rect x="0" y="0" width="{p.width}" height="{p.height}"/>',
    ]
    for h in p.holes:
        if p.shape == "round":
            out.append(f'<circle cx="{h.x}" cy="{round(p.height - h.y, 4)}" r="{p.size / 2}"/>')
        else:
            pts = " ".join(f"{x},{round(p.height - y, 4)}" for x, y in p.outline(h))
            out.append(f'<polygon points="{pts}"/>')
    out += ["</g>", "</svg>", ""]
    return "\n".join(out)


def _dxf_pair(code: int, value) -> str:
    return f"{code}\n{value}\n"


def to_dxf(p: Pattern) -> str:
    """Minimal ASCII DXF R12: panel outline on layer OUTLINE, holes on layer HOLES."""
    s = [_dxf_pair(0, "SECTION"), _dxf_pair(2, "ENTITIES")]

    def line(x1, y1, x2, y2, layer):
        s.extend([_dxf_pair(0, "LINE"), _dxf_pair(8, layer),
                  _dxf_pair(10, x1), _dxf_pair(20, y1), _dxf_pair(30, 0),
                  _dxf_pair(11, x2), _dxf_pair(21, y2), _dxf_pair(31, 0)])

    corners = [(0, 0), (p.width, 0), (p.width, p.height), (0, p.height)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        line(*a, *b, "OUTLINE")

    for h in p.holes:
        if p.shape == "round":
            s.extend([_dxf_pair(0, "CIRCLE"), _dxf_pair(8, "HOLES"),
                      _dxf_pair(10, h.x), _dxf_pair(20, h.y), _dxf_pair(30, 0),
                      _dxf_pair(40, p.size / 2)])
        else:
            pts = p.outline(h)
            for a, b in zip(pts, pts[1:] + pts[:1]):
                line(*a, *b, "HOLES")

    s.extend([_dxf_pair(0, "ENDSEC"), _dxf_pair(0, "EOF")])
    return "".join(s)
