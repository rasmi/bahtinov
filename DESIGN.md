# Design notes: Bahtinov mask for the AP 92mm f/6.65 Stowaway

This explains why the mask looks the way it does. The numbers come from
`configs/stowaway92.toml`; `output/stowaway92/summary.json` has the computed
values from the last build.

## 1. What we kept from the Apertura Bright Focus Mask

High Point's article
([Building a Better Focus Mask](https://www.highpointscientific.com/astronomy-hub/post/building-a-better-focus-mask))
gives the design goals but not the dimensions. Here is each goal and how this
design meets it.

| Apertura goal | What they did | What we do |
|---|---|---|
| Size the pattern for the telescope | Bar sizes from data on many scopes, in four size bands (60–90 mm, 90–150 mm, …) | One scope, so the grating is computed from its 612 mm focal length (section 3). |
| Keep hardware out of the grating | Moved the hardware slots onto the pattern angles. This cost them a "slightly less optimal clamping angle". | There is no hardware at all. The mask is a cap that fits one 112 mm dew shield, and the grating stops 2 mm outside the 92 mm clear aperture, so nothing but the grating is in the light path. |
| Bright, high-contrast X spikes that reach "nearly as far as the central bar" | Not stated | The two quarter gratings get a finer pitch than the half grating. This makes the X spikes about 1.2 to 1.7 times brighter (section 3.2). |
| Rigid, flat and well finished | Aluminium, black finish | The CNC version is cut into the face of the existing aluminium dust cap. The printed version is 2.4 mm thick, and its collar stiffens the rim. |
| Doesn't mark the telescope | Nylon bolts and standoffs | No metal touches the tube. The printed cap grips with soft plastic ribs, and the dust cap keeps its own felt lining. |

Three further choices are specific to this scope:

* **Full, unobstructed aperture.** A refractor has no secondary mirror, so the
  grating runs right across the centre.
* **Thin dividers.** They are 2.6 mm (between the halves) and 2.2 mm (between
  the quarters). Opaque area is lost light, and the divider edges make the
  faint horizontal line through the star.
* **Quarter slots tilt toward their quarter's diagonal.** Both tilt directions
  give an X, but this one is 38% more sensitive to focus (section 3.3).

## 2. Key numbers

| | |
|---|---|
| Focal length / aperture | 612 mm / 92 mm (f/6.65) |
| Pattern diameter | 96 mm (aperture + 2 × 2 mm margin) |
| Half grating | pitch 3.40 mm: 1.70 mm slot / 1.70 mm bar (Bahtinov factor 180) |
| Quarter gratings | pitch 2.55 mm: 1.275 mm slot / 1.275 mm bar (BF 240), ±18° |
| Open area | 47% of the clear aperture |
| Printed cap | Ø118 mm, 12.4 mm tall, 112.8 mm bore with 12 grip ribs to Ø111.7 mm |
| CNC | grating cut through the face of the existing AP dust cap |

## 3. Optics

### 3.1 Grating pitch (Bahtinov factor)

The rule of thumb is `BF = f / s`, where `s` is one slot plus one bar. Keep BF
at 150 or more, ideally around 200
([Skylabs NZ: focusing masks](https://skylabsnz.github.io/blog/blog/focusing-masks)).
For f = 612 mm, that means `s` between 3.1 and 4.1 mm. We use BF = 180
(s = 3.40 mm) for the half grating. This keeps the smallest feature at 1.7 mm,
which is easy for both machines.

The pitch decides how far the spike light spreads, not how sensitive the mask
is. The m-th diffraction order of a grating lands at `m·λ·f/s` from the star.
A finer pitch pushes the light further out.

### 3.2 Balancing the spikes (quarter pitch ratio 0.75)

The half grating has twice the area of each quarter, so in a classic mask the
centre spike is about twice as bright as each X arm. A spike's brightness at
distance `u` from the star works out to about `A / (s² · u³)`, where `A` is the
area of its grating:

* The odd order `m` carries a share of the power proportional to `A / m²`.
* In white light that power is spread over a stretch of spike proportional to
  `m / s`.
* At distance `u`, the order is `m = u·s/(λ·f)`.

Equal brightness would need `s_quarter = s_half / √2` (ratio 0.71). We use
0.75, which keeps the quarter slots at 1.275 mm. Measured in the simulation as
X-arm ÷ centre-spike brightness:

| quarter pitch ratio | 0.1–0.4 mm from star | 0.4–0.8 mm | 0.8–1.4 mm |
|---|---|---|---|
| 1.00 (classic) | 0.48 | 0.44 | 0.40 |
| 0.75 (this design) | 0.82 | 0.68 | 0.49 |
| 0.71 | 0.82 | 0.75 | 0.56 |

To get the classic mask back, set `quarter_pitch_ratio = 1.0`.

### 3.3 Focus sensitivity and tilt direction

Defocus the camera by δ and the image from each part of the aperture moves
sideways by `δ·c/f`, where `c` is the centroid of that part. A spike moves only
when that shift has a component along the slots. The centroid of a half or a
quarter disc sits `4R/3π` from the centre. Working through the geometry gives
the centre spike's distance from the X crossing:

```
offset = (4R / 3π) · (δ / f) · (2 + tan θ) = (2 / 3π) · (δ / N) · (2 + tan θ)
```

This holds when the quarter slots tilt toward their quarter's diagonal, as they
do here. Tilt them the other way and `+tan θ` becomes `−tan θ`.

| | offset per 100 µm of defocus |
|---|---|
| Geometric prediction (actual open-area centroids) | 7.66 µm |
| Diffraction simulation, each grating measured separately | 7.46 µm |
| The same mask with the quarters tilted the wrong way | 5.53 µm |

The critical focus zone at f/6.65 is ±2.44·λ·N² ≈ ±59 µm (λ = 550 nm). At its
edge the centre spike is 4.4 µm off, about 1.2 pixels at 3.76 µm. You can see
that by eye on a zoomed, stretched frame. Software that fits the spikes, such
as SharpCap Pro's Bahtinov focus assistant or Bahtinov Grabber, reads it much
more reliably.

The angle sets how sensitive the mask is and how readable the pattern is.
From 10° to 30°, sensitivity only rises from 7.2 to 8.5 µm per 100 µm. Smaller
angles bring the X arms close to the centre spike, which makes small offsets
easier to see, as Apertura notes. At 18° the X arms are still clearly
separated from the centre spike near the star.

### 3.4 The simulation

`generator/simulate.py` calculates the star image through the mask:

* Fraunhofer (far-field) diffraction, 450–650 nm in 4 nm steps, flat spectrum
  (a mono camera with an L filter).
* A quadratic defocus phase and a Gaussian blur for 2.5″ seeing.
* Binned to 3.76 µm pixels.

`output/stowaway92/sim_focus_series.png` shows the result at −300, −100, 0,
+100 and +300 µm. The sign of "inside" and "outside" focus depends on how the
camera is oriented, so judge by symmetry: the centre spike is centred in the X
at focus.

## 4. Mechanical design: a cap, no screws

Both versions are caps. They slide onto the dew shield like the dust cap does,
and nothing needs tightening.

### 4.1 Printed cap (start here)

* The plate is 2.4 mm thick and the collar is 10 mm deep with a 2.6 mm wall. That is plenty
  for a cap that only goes on while focusing, and keeps it flat for carrying.
* The bore is 112.8 mm: the 112 mm shield plus 0.4 mm clearance on each side.
  The gap keeps the walls from rubbing.
* Twelve vertical ribs inside the bore reach in to Ø111.7 mm, so each one
  squeezes the shield by 0.15 mm. Ribs flex, so they give a firm,
  even grip that tolerates normal print variation. A plain tight bore would be
  either too loose or impossible to push on.
* A 2 mm lead-in chamfer at the open end tapers the rib tops so the cap starts
  on easily. The ribs stop 1 mm short of the plate, so the shield's rim seats
  flat against it.
* Print it front face down, as exported. It needs no supports.

**Tune the fit before printing the full cap.** Print `fit_test_ring.stl`: the
same collar and ribs, 10 mm deep, about 15 minutes. Then:

* Too loose: raise `rib_interference` (for example 0.15 → 0.25).
* Too tight: lower it (0.15 → 0.08).
* Rebuild, and print `cap_print.stl`.

Every printer and filament comes out a little different, so this one test
print is worth it.

### 4.2 CNC from the existing dust cap

The AP dust cap already fits the dew shield perfectly, so its skirt becomes the
mount and the Nomad only cuts the grating through its flat face. That leaves
the cap's fit, felt and finish untouched.

**Measure the cap first.** The `[dust_cap]` values in the config are
placeholders until then:

* inside diameter of the skirt (`cap_inner_diameter`)
* outside diameter (`cap_outer_diameter`)
* depth from the rim to the inside of the face (`cap_inner_depth`)
* thickness of the face (`cap_face_thickness`)
* whether the face is flat, or has a logo, step or lip that the grating would
  cross

The grating (Ø96 mm) only needs a flat face at least that wide.

**Measured on the spare cap (4 Dec 2026, calipers):**

| | mm |
|---|---|
| Outer diameter | 118.85 |
| Inner diameter, bare metal (felt excluded) | 115.5 |
| Inner diameter, jaws pressed into the felt | 115.0 |
| Inner diameter, felt to felt (not squashed) | about 114 |
| Skirt wall thickness (excluding felt) | 1.5 |
| Skirt wall plus unsquashed felt | 2.2 |
| Total cap height | 17.0 |
| Inside depth (rim to the inside of the face) | 14.5 |
| Face thickness (17.0 − 14.5) | 2.5 |

The face is flat and unmarked. The felt is about 0.5–0.7 mm thick, and the
cap's free opening measures about 114 mm. That is about 2 mm more than AP's
listed 112 mm dew shield OD, so the shield itself should be measured before
printing the cap. These are not yet applied to the
`[dust_cap]` config values, which are still the placeholders.

**Fixture.** `dustcap_cnc_fixture.stl` is a printed puck that fills the cap.
It is 0.5 mm taller than the inside depth, so the face rests on the puck and
the skirt rim hangs just clear of the spoilboard. The puck supports the face
everywhere, so the thin bars don't chatter or bend as they're cut free.

## 5. Fabrication notes

### 5.1 Prusa MK4S

* Use PETG or ASA in matte black. PLA works, but it softens in a hot car and
  its ribs are less springy.
* 0.4 mm nozzle, 0.2 mm layers. Keep PrusaSlicer's default Arachne perimeters
  so the 1.275 mm bars print as solid walls.
* Keep elephant-foot compensation on, so the first layer doesn't narrow the
  slots. Check that a 1.2 mm drill bit or feeler gauge passes through the slots.
* The cap is Ø118 mm and fits the bed easily.

### 5.2 Nomad 3: machining the dust cap

1. **Set up.** Tape the puck to the spoilboard with double-sided tape, then put
   tape on top of the puck and press the cap down onto it, face up. Tape on
   the face's underside holds every bar while it's cut.
2. **Zero XY on the cap's centre.** Jog the tool to the left and right edges of
   the cap and take the midpoint for X, then do the same for Y. The DXF and SVG
   are centred on the origin. The `REFERENCE` layer has the cap's outer circle,
   for checking the position. Don't cut that layer. The grating's rotation
   doesn't matter.
3. **Zero Z on top of the face.** Cut through to the face thickness plus about
   0.2 mm. The puck's top is sacrificial.
4. **Tool.** A 1/32″ (0.79 mm) square end mill, cutting the `GRATING` layer as
   inside contours. The 1.275 mm slots need a tool under about 1 mm. Start from
   Carbide Create's built-in aluminium values with shallow passes, and test on
   scrap first.
5. **Finish.** Deburr with a fine abrasive pad and blow the chips out of the
   felt. If the cap's finish is glossy or bare inside the slots, touch the slot
   walls with matte black paint. Bright slot edges lower the contrast.
6. **Acute corners.** Where a tilted slot meets the quarter divider, the cutter
   leaves a little material in the sharp tip of the slot. That doesn't affect
   the result.

You give up the dust cap as a dust cap. A printed solid cap, or the printed
mask with tape over it, can take its place.

## 6. Adapting it

Edit `configs/stowaway92.toml`, or copy it for another scope, then run:

```
pip install -r generator/requirements.txt
python generator/build.py configs/stowaway92.toml          # CAD, about 10 s
python generator/build.py configs/stowaway92.toml --sim    # + simulation, about 5 min
```

Measure your dew shield's real OD with calipers before printing. AP lists it as
112 mm, and the printed collar follows from that number.
