# bahtinov

A parametric Bahtinov focus mask, tuned for the **Astro-Physics 92mm f/6.65
Stowaway** (612 mm focal length, 112 mm dew shield). It is a **cap**: it slides
onto the dew shield like a dust cap, with no screws. There are two builds:

1. **3D-printed cap** (Prusa MK4S). Flexible ribs inside the collar grip the dew
   shield. A quick test ring lets you tune the fit first.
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

## Files (`output/stowaway92/`)

| File | Use |
|---|---|
| `fit_test_ring.stl` | **Print this first** (about 15 min). The same collar and ribs as the cap. Check the grip on the dew shield, then tune `rib_interference`. |
| `cap_print.stl` | The printed mask cap. Print it as oriented, front face down, with no supports. |
| `cap_print.step` | The same part, for editing in CAD. |
| `dustcap_cnc.dxf` | **Nomad 3.** The grating to cut through the dust cap's face. True arcs, in mm, centred on the cap. Layers: `GRATING` (cut) and `REFERENCE` (setup only). |
| `dustcap_cnc.svg` | The same, as a real-size SVG for Carbide Create. |
| `dustcap_cnc_fixture.stl` | Printed puck that fills the dust cap and supports its face while it's cut. |
| `drawing.png` | Dimensioned front view. |
| `summary.json` | Every parameter and derived number from the last build. |

**The dust cap dimensions in the config are placeholders.** Measure the cap
and update `[dust_cap]` in [`configs/stowaway92.toml`](configs/stowaway92.toml)
before printing the fixture.

## Key numbers

* **Half grating:** 3.40 mm pitch (1.70 mm slot and 1.70 mm bar), Bahtinov factor 180.
* **Quarter gratings:** 2.55 mm pitch (1.275 mm slot and bar), ±18°.
* **Pattern:** 96 mm diameter over the 92 mm clear aperture, 47% open.
* **Printed cap:** 112.8 mm bore with 12 grip ribs reaching in to 111.7 mm.
* **Focus sensitivity:** the centre spike moves about 7.5 µm per 100 µm of
  defocus (simulated). The critical focus zone at f/6.65 is ±59 µm.

## Rebuild or customise

```
pip install -r generator/requirements.txt
python generator/build.py configs/stowaway92.toml          # CAD + drawings, about 10 s
python generator/build.py configs/stowaway92.toml --sim    # + diffraction simulation, about 5 min
```

All dimensions live in [`configs/stowaway92.toml`](configs/stowaway92.toml).
**Measure your dew shield's OD with calipers** and update `shield_od` before
printing.
