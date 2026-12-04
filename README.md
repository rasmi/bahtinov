# bahtinov

A parametric Bahtinov focus mask, tuned for the **Astro-Physics 92mm f/6.65
Stowaway** (612 mm focal length, 112 mm dew shield). There are two builds:

1. **A 3D-printed one-piece mask** (Prusa MK4S). It slips over the dew shield
   and three nylon thumbscrews hold it in place.
2. **A CNC-cut aluminium plate** (Nomad 3). It is held by three nylon spacers
   that grip the dew shield, in the style of the Apertura Bright Focus Mask.

The plate geometry is the same in both. The design follows the principles in
High Point's
[Building a Better Focus Mask](https://www.highpointscientific.com/astronomy-hub/post/building-a-better-focus-mask):

* The grating is sized to this telescope's focal length.
* No hardware sits in the light path.
* The X spikes are deliberately brightened.
* The material is rigid, with a black finish.

[DESIGN.md](DESIGN.md) has the reasoning, the optics, a diffraction simulation,
and fabrication notes.

![Plate drawing](output/stowaway92/plate_drawing.png)

| One-piece print (sky side) | One-piece print (collar side) | Aluminium plate |
|---|---|---|
| ![](output/stowaway92/onepiece_render.png) | ![](output/stowaway92/onepiece_render_collar.png) | ![](output/stowaway92/plate_render.png) |

The simulated star through the mask, from 300 µm inside focus to 300 µm
outside:

![Simulated focus series](output/stowaway92/sim_focus_series.png)

## Files (`output/stowaway92/`)

| File | Use |
|---|---|
| `onepiece_print.stl` | **Print this first.** Plate and collar in one part. Print it as oriented, front face down, with no supports. |
| `onepiece_print.step` | The same part, for editing in CAD. |
| `plate_cnc.dxf` | **Nomad 3.** True arcs, in mm. Layers: `GRATING`, `STANDOFF_SLOTS`, `OUTLINE` (cut in that order). |
| `plate_cnc.svg` | The same plate as a real-size SVG, for Carbide Create or Inkscape. |
| `plate_cnc.step` | The aluminium plate as a 1.6 mm solid, for Fusion or Carbide Create Pro. |
| `plate_print_test.stl` | The CNC plate at 2.4 mm. Print it to test the fit and spacer positions before cutting metal. |
| `plate_drawing.png` | Dimensioned front view. |
| `summary.json` | Every parameter and derived number from the last build. |

## Key numbers

* **Half grating:** 3.40 mm pitch (1.70 mm slot and 1.70 mm bar), Bahtinov factor 180.
* **Quarter gratings:** 2.55 mm pitch (1.275 mm slot and bar), ±18°.
* **Pattern:** 96 mm diameter over the 92 mm clear aperture, 47% open.
* **Focus sensitivity:** the centre spike moves about 7.5 µm per 100 µm of
  defocus (simulated). The critical focus zone at f/6.65 is ±59 µm.

## Hardware

* **One-piece print:** 3 × M4 × 16 nylon thumbscrews and 3 × M4 hex nuts (they
  drop into the traps in the bosses). Optional: thin self-adhesive felt inside
  the collar.
* **Aluminium plate:** 3 × M4 nylon round spacers (Ø8 mm, about 15 mm long),
  3 × M4 × 20 nylon screws, and 3 × M4 nylon nuts.

## Rebuild or customise

```
pip install -r generator/requirements.txt
python generator/build.py configs/stowaway92.toml          # CAD + drawings, about 10 s
python generator/build.py configs/stowaway92.toml --sim    # + diffraction simulation, about 5 min
```

All dimensions live in [`configs/stowaway92.toml`](configs/stowaway92.toml).
**Measure your dew shield's OD with calipers** and update `shield_od` before
printing.
