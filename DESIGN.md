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
| Keep hardware out of the grating | Moved the hardware slots onto the pattern angles. This cost them a "slightly less optimal clamping angle". | There is no hardware at all. The mask is a cap that fits one dew shield, and the grating stops 2 mm outside the 92 mm clear aperture, so nothing but the grating is in the light path. |
| Bright, high-contrast X spikes that reach "nearly as far as the central bar" | Not stated | The two quarter gratings get a finer pitch than the half grating. This makes the X spikes about 1.2 to 1.7 times brighter (section 3.2). |
| Rigid, flat and well finished | Aluminium, black finish | The CNC version is cut into the face of the existing aluminium dust cap. The printed version is 2.4 mm thick, and its collar stiffens the rim. |
| Doesn't mark the telescope | Nylon bolts and standoffs | No metal touches the tube. Both versions grip with felt: the printed cap is lined like the AP cap, and the dust cap keeps its own. |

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
| Printed cap | Ø120.7 mm, 12.4 mm tall, 115.5 mm bore lined with 1 mm felt (copied from the AP dust cap) |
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

### 3.5 Measuring focus from a photo

`generator/focus_offset.py` measures the offset in section 3.3 from a real
frame. It finds the three spikes, takes the spike's centre in 8-pixel steps on
both sides of the star, and fits a straight line to each. Saturated pixels and
the dark gaps between diffraction orders are skipped. The distance from the
centre line to the X crossing is then converted to defocus with the formula in
section 3.3.

**Accuracy.** `generator/tools/check_focus_offset.py` runs it on simulated
8-bit frames with a saturated core, noise and a rotated camera. At 0, 30 and
100 µm of defocus the offset came back within 0.05 px of the true value, and at
300 µm within 0.2 px. On the real frame below, fitting different stretches of
the spikes moved the answer by about 0.1 px, so the tool never claims better
than that. At 3.76 µm per pixel, 0.1 px is about 5 µm of defocus.

**First real frame** (`examples/star_64125.png`, pixels unedited, metadata
removed):

| star | offset | defocus at 4.42 µm per pixel |
|---|---|---|
| bright star, core saturated | 0.02 ± 0.10 px | 1 ± 6 µm |
| fainter star near (1387, 1123) | 0.21 ± 0.18 px | 12 ± 11 µm |

Both are well inside the ±59 µm critical focus zone, so the frame is in focus.

The X spikes sit at 17.99° and 17.95° from the centre spike; the design is 18°.

**Pixel size.** The frame came straight from a Pegasus Astro SmartEye. Its
Sony IMX533 sensor has 3008 × 3008 pixels of 3.76 µm, and its display is
2560 × 2560 ([manual](https://cdn.shopify.com/s/files/1/0870/6775/4807/files/SmartEye_Manual_ea0991f2-ee22-4d3b-af07-0c264dea40d1.pdf)).
The saved PNG is also 2560 × 2560, so it is either the full sensor scaled down
(3.76 × 3008 / 2560 = **4.42 µm** per pixel) or a 3.76 µm crop. The manual
doesn't say, but the spikes do. The first diffraction order should land
180 × wavelength from the star, and on the fainter stars it spans about 15.5 to
28 px. At 4.42 µm that is 380–690 nm, ordinary visible light. At 3.76 µm it
would be 325–585 nm, with no red at all. So use `--pixel-um 4.42` for
SmartEye PNGs. Its raw FIT files should be full size, so 3.76 is right if they
are 3008 pixels wide.

**Limits.**

* The sign says which side the centre spike is on, not which way to turn the
  focuser. That depends on how the camera and mask are turned. Move the focuser
  a little, measure again, and keep going if the offset shrank.
* Faint stars only show the first few diffraction orders. If the spikes aren't
  clear beyond about 60 px from the star, the tool says so instead of guessing.

## 4. Mechanical design: a cap, no screws

Both versions are caps. They slide onto the dew shield like the dust cap does,
and nothing needs tightening.

### 4.1 Printed cap (start here)

**A copy of the AP dust cap's fit.** AP lists the dew shield tube as 112 mm
OD, but a cap grips the larger black end ring at the front of the shield. We
couldn't measure that ring, but the AP dust cap is known to fit it. So the
printed cap copies the dust cap's inside: a 115.5 mm bore (the cap's measured
bare-metal ID) lined with the same kind of felt, about 1 mm thick uncompressed
including its adhesive. Felt to felt that leaves about 113.5 mm, matching the
AP cap's roughly 114 mm.

* The plate is 2.4 mm thick and the collar is 10 mm deep with a 2.6 mm wall.
  That is plenty for a cap that only goes on while focusing, and keeps it flat
  for carrying. The outside is Ø120.7 mm.
* Line the bore with a strip of 1 mm self-adhesive felt, about 9 mm wide and
  363 mm long (π × 115.5), butted end to end.
* A 1 mm lead-in chamfer at the open end helps it start on.
* The outer front edge is rounded (1.5 mm radius) like the AP cap. This only
  removes material, so the size and height don't change. It sits on the bed
  edge, so the first couple of layers step in slightly; that prints fine.
* Print it front face down, as exported. It needs no supports.

**First print (4 Dec 2026).** Black PETG on a Prusa MK4S, 0.15mm STRUCTURAL
(`gcode/cap_print_MK4S_HF04_PETG_0.15.gcode`), 2 h 13 min. Measured with
calipers:

| | Design | Printed |
|---|---|---|
| Bore (inside diameter, no felt) | 115.5 | 115.0 |
| Outside diameter | 120.7 | 120.0 |
| Collar wall | 2.6 | 2.5 |
| Total height | 12.4 | 12.3 |
| Insertable depth | 10.0 | 9.9 |

The diameters came out about 0.5% small, which is normal PETG shrinkage. With
1 mm felt the free opening is about 113.0 mm, so the fit on the ~114–114.5 mm
end ring will be snug to tight: firmer than the AP cap. Try the bare cap on the
shield first; if 1 mm felt is too tight, use 0.5–0.8 mm felt. A reprint scaled
by about 100.5% would bring the bore to 115.5 mm.

**Liner fitted (5 Dec 2026).** What worked on this print:

* Material: self-adhesive **velvet** tape, not felt
  ([Amazon B09PZWL4KN](https://www.amazon.com/dp/B09PZWL4KN)). Its texture
  closely matches the AP cap's liner. AP's backing is more like a thin canvas;
  this tape's backing is thinner. Real felt tape was also tried on the bench
  and judged too thick, and it feels quite different from the stock liner.
* Width **9 mm**. The 9.9 mm insertable depth less the 1 mm lead-in chamfer
  at the open end leaves 9 mm of straight wall, so a 9 mm strip sits flat
  without riding up onto the chamfer.
* Length: one **18 × 181 mm** piece, cut in half lengthwise into two
  **9 × 181 mm** strips, laid end to end. The 362 mm total filled the 115.0 mm
  bore's circumference (π × 115.0 ≈ 361 mm) exactly.

**Fit verdict.** On the scope it's basically a perfect fit: slightly snugger
than the AP cap, but still easy to put on and take off. **Don't change the
functional sizing.** The 115.5 mm design bore printed at 115.0 mm in PETG, and
with the velvet liner that is right. Keep the bore as it is; don't scale the
print up to cancel the shrinkage.

**Ideas for a v2 (looks only, fit unchanged):**

* **Collar height (optional).** The cap sits a little shorter than the dew
  shield's retaining ring. That's intentional here, to keep it thin for
  carrying, but adding about 2 mm to `collar_height` would line it up with the
  ring for anyone who prefers the look.
* **Bigger front edge radius.** 1.5 mm reads small; about 2.5 mm
  (`front_edge_radius`), close to the most the 2.4 mm face allows.
* **No inner lead-in chamfer.** Drop the 1 mm chamfer inside the open end so
  the liner runs right to the edge, like AP's. Then cut the strips to the full
  insertable depth (about 10 mm) instead of 9 mm.
* **Small outer chamfer on the open rim**, like AP's cap has on the outside of
  its rim edge.
* **Seam.** Use PrusaSlicer's scarf seam, or put the seam where the
  orientation notch goes, so the vertical seam stripe on the collar disappears.

**Check the fit before printing the full cap.** Print `fit_test_ring.stl`,
the same collar with only a narrow front flange. Put the felt in and try it on
the shield. If it's loose or tight, change `felt_bore_diameter` by a few tenths
of a millimetre (printed bores often come out 0.1–0.2 mm small), rebuild, and
print `cap_print.stl`.

**The ribbed alternative.** Setting `grip = "ribs"` replaces the felt with 12
flexible ribs sized from `shield_od`. That's now set to the ring's estimated
114 mm, which is a guess, and the ribs are sensitive to a few tenths of a
millimetre. Use the test ring, and tune `rib_interference` (larger is tighter).

### 4.2 CNC from the existing dust cap

The AP dust cap already fits the dew shield perfectly, so its skirt becomes the
mount and the Nomad only cuts the grating through its flat face. That leaves
the cap's fit, felt and finish untouched.

The grating (Ø96 mm) needs a flat face at least that wide; the measured cap's
face is flat and unmarked across its full 115 mm.

**There are two AP cap versions.** The measurements below are from the newer
Stowaway cap (17.0 mm tall), which stays as the dust cap. The spare cap that
will be machined is the older Stowaway cap, which is shorter (about the height
of the printed cap, ~12 mm). Its measurements are still to come; it will get
its own `[dust_cap]` values and fixture height, and both versions stay in the
project.

**Measured on the newer cap (4 Dec 2026, calipers):**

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

The face is flat and unmarked. The felt is about 1 mm thick uncompressed,
including its adhesive, and the cap's free opening is about 114 mm. That is
about 2 mm more than AP's listed 112 mm dew shield OD, because the cap grips
the black end ring rather than the tube. These values are in the `[dust_cap]`
section of the config.

**Fixture.** `dustcap_cnc_fixture.stl` is a printed puck that fills the cap.
It is 113.7 mm across, so it slides in against the felt without crushing it,
and 15.0 mm tall: 0.5 mm taller than the inside depth, so the face rests on the puck and
the skirt rim hangs just clear of the spoilboard. The puck supports the face
everywhere, so the thin bars don't chatter or bend as they're cut free.

## 5. Fabrication notes

### 5.1 Prusa MK4S

* Use PETG or ASA in matte black. PLA works, but it softens in a hot car and
  any ribs are less springy.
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
3. **Zero Z on top of the face.** Cut 2.7 mm deep: the 2.5 mm face plus 0.2 mm
   into the puck, which is sacrificial.
4. **Tool.** A 1/32″ (0.79 mm) square end mill, cutting the `GRATING` layer as
   inside contours. The 1.275 mm slots need a tool under about 1 mm, and it has
   to cut 2.7 mm deep, so check that its flute (cutting) length is at least
   3 mm. If it's shorter, use a longer-reach 1/32″ or a 1 mm end mill. Start from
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

Edit `configs/stowaway92.toml`, then run the commands below. The README covers the
rest, including other telescopes.

```
uv run build       # CAD files, drawing and previews, about 10 s
uv run check       # can it be made, and will it fit?
uv run simulate    # diffraction simulation, about 5 min
```

The printed cap's fit comes from the dust cap's measured bore
(`felt_bore_diameter`), not from AP's 112 mm tube diameter.
