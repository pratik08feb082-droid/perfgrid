# perfgrid

Lay out perforated sheet-metal panels (speaker grilles, vents, guards) and export them
as **DXF** for laser cutting or CNC punching and **SVG** for preview or CorelDRAW import.

## Why this exists

My family runs a sheet-metal fabrication business in India: laser cutting, CNC punching,
perforation, bending and power press work. A big part of it is grilles and parts for DJ
and pro-audio speaker brands. Grille layouts are drawn in CAD/CorelDRAW, and the same
questions come up for every new size:

- How many holes fit inside the margin, and is the pattern centred?
- What open area do we get? Acoustic customers care because it affects how much sound passes through.
- Is the web between holes thick enough for the sheet we're using?
- Roughly how long will the laser take, given one pierce per hole?

`perfgrid` answers those from a single command and writes a file the machine can use.
I'm a first-year Mechatronic Engineering student (UOWD, Dubai), and this is the first tool
I'm publishing from that work.

## Install

```bash
git clone https://github.com/pratik08feb082-droid/perfgrid
cd perfgrid
pip install -e .
```

Requires Python 3.9+ and has no runtime dependencies.

## Use

```bash
# 300 x 200 mm grille, 4 mm round holes at 6 mm pitch, 60° stagger, 15 mm border
perfgrid 300 200 --size 4 --pitch 6 --margin 15 --feed 3000 --out examples/speaker_grille_300x200
```

```
                         holes: 1424
           open_area_panel_pct: 29.82
 open_area_perforated_zone_pct: 38.99
     open_area_theoretical_pct: 40.31
                        web_mm: 2.0
                 cut_length_mm: 17894.5
                       pierces: 1424
               est_cut_minutes: 17.8
```

| Option | Meaning |
|---|---|
| `--shape round\|square\|hex` | hole shape (`--size` is diameter, side, or across-flats) |
| `--size`, `--pitch` | hole size and centre-to-centre spacing, in mm |
| `--margin` | unperforated border on every edge |
| `--straight` | straight rows instead of the 60° staggered pattern |
| `--feed`, `--pierce` | laser feed (mm/min) and seconds per pierce, for a rough time estimate |
| `--json` | machine-readable stats |

From Python:

```python
from perfgrid import Pattern, to_dxf
p = Pattern(300, 200, size=4, pitch=6, margin=15)
print(p.stats()["open_area_theoretical_pct"])   # 40.31
open("grille.dxf", "w").write(to_dxf(p))
```

## Output

- **DXF R12** (ASCII): the panel outline goes on layer `OUTLINE` and holes on layer `HOLES`.
  Round holes are true `CIRCLE` entities, so CAM software can treat them as punch hits.
  Checked with `ezdxf`'s auditor, which reports zero errors.
- **SVG**: drawn in millimetres at 1:1 with the origin bottom-left, matching the DXF.
- The whole hole lattice is centred inside the margins, so staggered rows keep an exact
  half-pitch offset.

Open-area figures use the standard perforated-sheet formulas: 90.69·(d/p)² for a 60°
stagger and 78.54·(d/p)² for straight rows, with matching formulas for square and hex holes.
The cut-time estimate is only rough. It ignores acceleration and rapid moves.

## Roadmap

- [ ] Slotted holes and obround punches
- [ ] Unperforated zones (logo areas, mounting-hole keep-outs)
- [ ] Circular and rounded-rectangle panels
- [ ] Punch-hit ordering to reduce tool travel
- [ ] Optional CorelDRAW-friendly colour layers

## How I'm building it

I write this with Claude (Claude Code) as a pair programmer. I describe the shop problem,
Claude drafts code and tests, and I review the geometry and output files. The test suite
(`pytest`) covers hole containment, neighbour spacing, the open-area formulas, export
integrity and input validation.

## License

MIT
