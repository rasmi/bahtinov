# bahtinov

A parametric Bahtinov focus mask, tuned for the **Astro-Physics 92mm f/6.65
Stowaway** (612 mm focal length). It is a **cap**: it slides
onto the dew shield like a dust cap, with no screws. There are two builds:

1. **3D-printed cap** (Prusa MK4S). Its felt-lined collar copies the inside of
   the AP dust cap, so it fits the same way. A quick test ring lets you check
   the fit first.
2. **CNC'd dust cap** (Nomad 3). The grating is cut through the face of the
   existing aluminium AP dust cap, which already fits the shield. A printed
   fixture supports the face while it's machined.

The design follows the principles in High Point's
[Building a Better Focus Mask](https://www.highpointscientific.com/astronomy-hub/post/building-a-better-focus-mask):

* The grating is sized to this telescope's focal length.
* Nothing but the grating sits in the light path.
* The X spikes are deliberately brightened.
* The material is rigid, with a black finish.

[DESIGN.md](DESIGN.md) has the reasoning, the optics, a diffraction simulation,
and fabrication notes.

![Drawing](output/stowaway92/drawing.png)

| Printed cap (sky side) | Printed cap (shield side) | Fit test ring | CNC fixture for the dust cap |
|---|---|---|---|
| ![](output/stowaway92/cap_render_front.png) | ![](output/stowaway92/cap_render_collar.png) | ![](output/stowaway92/fit_test_ring_render.png) | ![](output/stowaway92/dustcap_cnc_fixture_render.png) |

The simulated star through the mask, from 300 µm inside focus to 300 µm
outside:

![Simulated focus series](output/stowaway92/sim_focus_series.png)

A real star field through the finished mask on the Stowaway, taken with a
Pegasus Astro SmartEye:

![Real star field through the finished mask](examples/star_64125.png)

Fitting the bright star's spikes puts the centre spike within about 0.1 pixel of the
X crossing, so this frame is in focus:

![Spike fit for the real star](examples/star_64125_fit.png)

New mask ideas, simulated side by side with this one, are in
[`experimental/`](experimental/README.md), with a
[web page and blind test](https://rasmi.github.io/bahtinov/).

## Files (`output/stowaway92/`)

| File | Use |
|---|---|
| `fit_test_ring.stl` | **Print this first.** The same collar as the cap with only a narrow front flange. Add the felt, try it on the dew shield, and adjust `felt_bore_diameter` if needed. |
| `cap_print.stl` | The printed mask cap. Print it as oriented, front face down, with no supports. |
| `cap_print.step` | The same part, for editing in CAD. |
| `gcode/cap_print_MK4S_HF04_PETG_0.15.gcode` | Ready to print on an Original Prusa MK4S with the HF0.4 nozzle, in PETG. Sliced with PrusaSlicer 2.9.7: 0.15mm STRUCTURAL, Generic PETG, 3 perimeters, 20% infill, no supports. About 2 h 13 min and 34 g. The matching `.ini` has every setting. |
| `gcode/cap_print_MK4S_HF04_PETG_0.20_SPEED.gcode` | Faster version of the same print: 0.20mm SPEED @MK4S HF0.4, Generic PETG, 3 perimeters, 20% infill, no supports. About 53 min and 33 g. The matching `.ini` has every setting. |
| `gcode/cap_print_MK4S_HF04_PETG_0.15_SPEED.gcode` | Middle option: same fine 0.15 mm layers as the STRUCTURAL file, printed faster (0.15mm SPEED @MK4S HF0.4, Generic PETG, 3 perimeters, 20% infill). About 1 h 10 min and 34 g. |
| `dustcap_cnc.dxf` | **Nomad 3.** The grating to cut through the dust cap's face. True arcs, in mm, centred on the cap. Layers: `GRATING` (cut) and `REFERENCE` (setup only). |
| `dustcap_cnc.svg` | The same, as a real-size SVG for Carbide Create. |
| `dustcap_cnc_fixture.stl` | Printed puck that fills the dust cap and supports its face while it's cut. |
| `drawing.png` | Dimensioned front view. |
| `summary.json` | Every parameter and derived number from the last build. |

The dust cap dimensions in the config were measured on the spare cap. See
DESIGN.md for the full table.

## Key numbers

* **Half grating:** 3.40 mm pitch (1.70 mm slot and 1.70 mm bar), Bahtinov factor 180.
* **Quarter gratings:** 2.55 mm pitch (1.275 mm slot and bar), ±18°.
* **Pattern:** 96 mm diameter over the 92 mm clear aperture, 47% open.
* **Printed cap:** 115.5 mm bore lined with 1 mm self-adhesive felt, the same as the AP dust cap.
* **CNC:** cut 2.7 mm deep through the dust cap's 2.5 mm face. The puck is 113.7 × 15.0 mm.
* **Focus sensitivity:** the centre spike moves about 7.5 µm per 100 µm of
  defocus (simulated). The critical focus zone at f/6.65 is ±59 µm.

## Commands

Everything runs through [uv](https://docs.astral.sh/uv/getting-started/installation/),
which installs the right Python and the locked packages the first time.

| Command | What it does |
|---|---|
| `uv run build` | Rebuild the CAD files, drawing and 3D previews. About 10 s. |
| `uv run check` | Check the design: closed solids, slots and bars wide enough to make, and a bore that fits the dew shield. |
| `uv run slice` | Slice the G-code and update the print times on this page. |
| `uv run simulate` | Redo the diffraction simulation if the optics changed. About 5 min. |
| `uv run check-focus` | Test the focus tool on a real star and on simulated ones. About 30 s. |
| `uv run all` | All of the above. |
| `uv run focus star.png` | Measure focus from a photo (see below). |

## Measure focus from a photo

```
uv run focus star.png --pixel-um 4.42 --plot fit.png
```

This fits a line to each spike of the brightest star and prints how far the
centre spike is from the X crossing, in pixels and as microns of defocus. Set
`--pixel-um` to the size of one pixel in the image: 4.42 for PNGs from the
Pegasus Astro SmartEye, which scales its 3.76 µm sensor pixels down to
2560 × 2560, or the camera's own pixel size if the image isn't resized. It reads
PNG, TIFF and JPEG, and FITS with `uv run --extra fits`. A saturated core is fine. To use another star, add
`--star X,Y`. DESIGN.md section 3.5 covers accuracy and limits.

## Change the design

All dimensions live in [`configs/stowaway92.toml`](configs/stowaway92.toml).
Edit it, then repeat `uv run build` and `uv run check` until you're happy, and
push to main. GitHub Actions runs the same commands, each as its own step, and
commits whatever you left out of date. You don't have to slice or simulate first.

* **Limits.** `uv run check` uses the `[checks]` section of the config. If you
  change the fit on purpose, change `bore_diameter` there too. The printed cap's
  fit comes from the dust cap's measured bore (`felt_bore_diameter`), not from
  AP's 112 mm tube diameter.
* **PrusaSlicer.** The G-code comes from version 2.9.7 and the settings in
  `gcode/*.ini`. On Linux, `uv run slice` downloads that version by itself. On a
  Mac it uses the app in Applications, for example from
  `brew install --cask prusaslicer`. Without PrusaSlicer, or with another
  version, GitHub Actions slices again after you push.
* **Another telescope.** Copy the config, change its `name`, and run
  `uv run generator/build.py configs/<name>.toml`. Add `--sim` for the simulation.

To publish a release, update
[`.github/release-notes.md`](.github/release-notes.md), raise `version` in
`pyproject.toml`, run `uv lock`, and push to main. GitHub Actions creates the tag
and the release.
