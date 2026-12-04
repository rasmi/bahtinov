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
| Keep hardware out of the grating | Moved the hardware slots onto the pattern angles. This cost them a "slightly less optimal clamping angle". | The mask fits one 112 mm dew shield, so the grating stops 2 mm outside the 92 mm clear aperture. All hardware sits in a solid rim that is outside the light path, so we keep an even 120° clamp spacing. |
| Bright, high-contrast X spikes that reach "nearly as far as the central bar" | Not stated | The two quarter gratings get a finer pitch than the half grating. This makes the X spikes about 1.2 to 1.7 times brighter (section 3.2). |
| Rigid, flat and well finished | Aluminium, black finish | 1.6 mm 6061 aluminium plate for the Nomad 3. The printed version is 2.4 mm thick and has a collar that stiffens the rim. |
| Doesn't mark the telescope | Nylon bolts and standoffs | Nylon standoffs on the aluminium plate and nylon thumbscrews on the printed one. Either can be lined with felt. |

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
| Aluminium plate | 119.8 × 127.2 mm, 1.6 mm thick |
| Printed one-piece | Ø119 mm collar (113.0 mm bore), 22.4 mm tall, 3 × M4 thumbscrews |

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

## 4. Mechanical design

### 4.1 Printed one-piece (start here)

* The plate is 2.4 mm thick and the collar is 20 mm deep with a 3 mm wall. The
  collar bore is 113.0 mm: the 112 mm shield plus 0.5 mm clearance on each
  side. That leaves room for thin self-adhesive felt, or a slight slip fit with
  the thumbscrews doing the gripping.
* Three bosses at 120° hold M4 nylon thumbscrews. Each boss has a drop-in nut
  trap that opens at the collar's back edge: drop an M4 nut in after printing.
* The collar opening has a 1.2 mm chamfer so it slides on easily.
* Print it front face down, as exported. It needs no supports.

### 4.2 CNC aluminium plate (Apertura-style)

* Flat plate with three lobes at 120°. Each lobe has a radial slot (M4
  clearance, ±1.5 mm of travel) for a Ø8 mm nylon round spacer.
* The spacers bear on the outside of the dew shield. Loosen them, push them in
  against the shield, and tighten. This is the same grip Apertura uses, with
  the hardware kept clear of the grating.
* The same geometry comes as a 2.4 mm printable test plate,
  `plate_print_test.stl`. Print it to check the fit and spacer positions before
  cutting metal.

## 5. Fabrication notes

### 5.1 Prusa MK4S

* Use PETG or ASA in matte black. PLA works, but it softens in a hot car.
* 0.4 mm nozzle, 0.2 mm layers. Keep PrusaSlicer's default Arachne perimeters
  so the 1.275 mm bars print as solid walls.
* Keep elephant-foot compensation on, so the first layer doesn't narrow the
  slots. Check that a 1.2 mm drill bit or feeler gauge passes through the slots.
* `onepiece_print.stl` fits the bed comfortably (about 120 × 126 mm).

### 5.2 Nomad 3

* **Stock.** 6061-T6 sheet, 1.6 mm (0.063″), at least about 140 × 140 mm. The
  part is 120 × 127 mm and the Nomad 3 cuts up to 203 × 203 mm.
* **Workholding.** Double-sided tape on a flat spoilboard. Tape also holds the
  slender bars while they are cut, which clamps cannot do.
* **Tools.** A 1/32″ (0.79 mm) square end mill for the grating; the 1.275 mm
  slots need a tool under about 1 mm. A 1/8″ end mill for the standoff slots
  and the outline.
* **Order.** Cut the grating first (inside contours, layer `GRATING`), then
  `STANDOFF_SLOTS` (inside), then `OUTLINE` (outside, last). Cut through to
  about 1.7 mm.
* **Feeds.** Start from Carbide Create's built-in aluminium values for the
  tool, with shallow passes. Test on scrap first.
* **Finish.** Deburr with a fine abrasive pad, then make it matte black: black
  anodising, or a thin coat of flat black high-temperature paint. Bare
  aluminium edges inside the slots reflect light and lower the contrast.
* **Acute corners.** Where a tilted slot meets the quarter divider, the cutter
  leaves a little material in the sharp tip of the slot. That doesn't affect
  the result.

### 5.3 About the spare dew shield as stock

A dew shield is a rolled tube. A flat plate cut from a flattened curved piece
would not stay flat, and a flat mask matters for even spikes. Two better uses
for it:

1. If its inside diameter slips over the Stowaway's 112 mm OD, cut a 15–20 mm
   ring from it and use that as an aluminium collar. The flat plate attaches to
   it with three small brackets or with epoxy.
2. If it has a flat end cap or flange, that may be usable plate stock.

Otherwise, a small offcut of 1.6 mm 6061 sheet is the simplest stock.

## 6. Adapting it

Edit `configs/stowaway92.toml`, or copy it for another scope, then run:

```
pip install -r generator/requirements.txt
python generator/build.py configs/stowaway92.toml          # CAD, about 10 s
python generator/build.py configs/stowaway92.toml --sim    # + simulation, about 5 min
```

Measure your dew shield's real OD with calipers before printing. AP lists it as
112 mm, and the collar and spacer positions follow from that number.
