# Looking for a better focusing mask

Can something beat the Bahtinov mask? This folder holds the search: what already
exists, more than a dozen new ideas, a test bench that scores them all the same way, and
what came out. **Everything here is simulated. Nothing has been tried on a real
star yet.**

[Try the masks and take the blind test](https://rasmi.github.io/bahtinov/), or
[change them yourself in the live simulator](https://rasmi.github.io/bahtinov/live.html).

## The short version

* **The Bahtinov is hard to beat on information.** An optimizer that was free to
  cut any shape got at most 20 to 25 % more focus accuracy out of a faint star.
* **The Trifork is the best new idea.** It has six arms, each a pair of lines.
  Out of focus, every other arm closes, and the closed arms form a Y that points
  up on one side of focus and down on the other.
* **How much better it is depends on the star.** On a fainter star or a short
  exposure, its picture looks lopsided at 16 µm of defocus; our Bahtinov needs
  70 µm. On a bright star with long arms the two are nearly level.
* **It reads focus more honestly.** Astigmatism, coma and turbulence fool a
  Bahtinov into a false focus reading. The Trifork's symmetry cancels most of that.

![Close up](out/trifork_vs_bahtinov.png)

The same masks as they look on a bright star in the field. The bottom row is a
variant with less tilt, made for this view:

![Bright star](out/field_trifork_vs_bahtinov.png)

## What already exists

| Mask | How you read it |
|---|---|
| Hartmann, Scheiner | Two or three holes. The star images merge at focus. |
| [Bahtinov](https://en.wikipedia.org/wiki/Bahtinov_mask) (2005) | The middle spike is centred in an X. |
| [Carey](https://en.wikipedia.org/wiki/Carey_mask) | Two X patterns with slightly different angles line up. |
| [Y-mask](https://www.cloudynights.com/forums/topic/224593-better-alternative-to-bahtinov-focusing-mask/) (Chris Lord) | Three opaque bars. Very bright, fewer and fainter spikes. |
| [Tri-Bahtinov](https://github.com/cytan299/tribahtinov) | Three Bahtinovs at 120°, mainly for collimation. |
| GoldFocus | Commercial mask with its own software. Its geometry isn't described on the pages that could be read. |

## How masks work, in three rules

1. **Each slot draws a line.** A group of parallel slots makes a spike at right
   angles to them. Out of focus by `d`, the spike from slots centred `c` mm off
   axis slides sideways by `d·c/f`. All a mask designer can choose is which lines
   to draw and which way each one slides.
2. **The slide is limited.** Two spikes can separate by at most `d/N` (N = focal
   ratio), which is 0.15 µm per µm here. The Bahtinov uses half of that. So a mask
   can't win by moving much more, only by making the movement easier to see.
3. **In focus, every mask's picture looks the same upside down.** Out of focus it
   doesn't. A mask that itself looks the same upside down therefore can't show
   which side of focus you are on. That rules out spirals and many other pretty
   patterns. It also means a badly cut slot can't shift the focus point.

## The test bench

[`bench.py`](bench.py) gives every mask the same Stowaway (92 mm f/6.65), 4.42 µm
pixels, 400 to 700 nm light and 2.5″ seeing.

* **Software**: the smallest error (µm) any program could reach on one frame of a
  faint star (500,000 photons through the bare aperture).
* **Close up**: the defocus (µm) where some part of the picture first differs from
  its upside-down twin by 25 % of the pattern's brightness. The star's core
  (10 pixels) is left out. This stands in for "visible at a glance". It is a
  formula chosen for this study, and its result depends on exposure and stretch.

Lower is better for both. The critical focus zone is ±59 µm.

| Mask | Close up | Software | Verdict |
|---|---|---|---|
| **Trifork** | **16** | 0.47 | Best overall |
| Ten arms | 16 | 0.48 | As sensitive, but light is split ten ways |
| Curved Trifork | 18 | 0.51 | No better than straight slots |
| Fork cross | 18 | 0.48 | Close second; the Y is easier to name than a corner |
| Y-mask (existing) | 23 | 1.22 | Its cue sits in the star's glare: 41 µm with a 16-pixel core left out |
| Tri-Bahtinov (existing) | 28 | 0.44 | Strong, but 18 spikes to read |
| Scissors | 29 | 0.54 | The seed of the Trifork |
| Triangle | 31 | 0.45 | Works, but the triangle is tiny |
| Zipper cross | 39 | 0.45 | |
| Arcs | 44 | 0.63 | |
| Zipper | 50 | 0.53 | |
| Long-arm Trifork (1°) | 51 | 0.87 | For bright stars only |
| Bahtinov, textbook (equal pitch, 20°) | 52 | 0.48 | |
| **Bahtinov, ours** | 70 | 0.50 | The one to beat |
| Chevron | 78 | 1.14 | Most of the movement cancels |
| Carey (existing) | 79 | 1.16 | |
| Seagull | over 90 | 1.18 | Too smeared |
| 3-hole Hartmann (existing) | over 90 | 35 | |
| Bead, Bead cross | not scored | 0.48, 0.49 | The cue is inside the excluded core |
| Spiral, S-arcs, Sunburst | never | blind | Same upside down (rule 3) |

## Bright stars with long arms

[`field.py`](field.py) simulates what you see in practice: a blown-out core and arms
hundreds of pixels long. [`field_score.py`](field_score.py) scores the displayed
picture, ignoring blown-out pixels, at several exposures and stretches. Defocus (µm)
where the picture looks lopsided, for two bright exposures and three stretches:

| Mask | nearly linear | gentle stretch | strong stretch |
|---|---|---|---|
| Bahtinov, ours | 39, 47 | 32, 36 | 45, 48 |
| Trifork | 34, 34 | 29, 35 | 42, 43 |
| Tri-Bahtinov | 44, 26 | 29, 26 | 36, 41 |
| Trifork, 1.5° tilt | 51, 63 | 54, 42 | 66, 40 |

The level used here (0.15 of full brightness) differs from the close-up measure, so
compare within a table, not between them. The Trifork's lead shrinks to between 3 %
and 28 %, and the tri-Bahtinov is as good or better in most columns. The Y forms in the
first dash of each arm, and on a bright star that dash is blown out. A smaller tilt moves the Y
outwards. By eye that looks clearer, but it doesn't score better.

**In practice:** use the Trifork with a short exposure, zoomed in, so the first ring
of dashes isn't white.

## How the design evolved

1. **Write down the rules.** Seeing each slot as one sliding line gave a way to
   invent masks on purpose.
2. **First round.** One picture per idea, below.
3. **Ask an optimizer.** [`optimize.py`](optimize.py) changes a free-form mask step by
   step to shrink the software error. From eight starting points it reached 0.40 to
   0.44 µm, against 0.50 for our Bahtinov. So no mask will be dramatically better for
   software, and the search turned to what the eye can see. It also invented a trick of
   its own: leave half the mask open, so the star becomes a bead that should sit on a
   wire.

   Each row is labelled with its starting point.

   ![Optimizer results](out/optimizer.png)
4. **Scissors stood out.** One end of its spike closes while the other opens, which
   is a change of shape, not a small shift.
5. **Three scissors at 60° made the Trifork.** With six wedges tilted in turn, the
   closing ends form a Y. Tilts from 1.5° to 8° were tried; 3.5° and 4° came out best.
6. **Full arms.** Simulating bright stars showed the limit above.

## The ideas

Each strip runs from −100 to +100 µm at the same exposure.

**Zipper.** Two pitches, one spike. The left half lights diffraction orders 1, 3, 5
and the right half fills the gap at 2. In focus the dashes line up.
![](out/zipper.png)

**Zipper cross.** Two zippers at right angles.
![](out/zipper_cross.png)

**Arcs.** All slots are arcs of radius ρ. The spike pinches at one point, which slides
along it by `d·ρ/f`, about ten times faster than a Bahtinov spike moves. The pinch is
long and soft, which cancels the gain. Curved gratings like this are known from
[multi-plane imaging](https://www.doi.org/10.1364/AO.38.006692).
![](out/arc.png)

**Scissors.** Two gratings tilted ±3°.
![](out/scissors.png)

**Fork cross.** Two scissors at right angles.
![](out/fork_cross.png)

**Triangle.** Three sectors with radial slots.
![](out/triangle.png)

**Chevron.** V-shaped slots.
![](out/chevron.png)

**Seagull.** Slots that fan out, so the spike bends into a V.
![](out/seagull.png)

**Bead on a wire, and Bead cross.** From the optimizer.
![](out/bead.png)
![](out/bead_cross.png)

**Spiral, S-arcs, Sunburst.** Blind: −100 and +100 µm look the same.
![](out/spiral.png)
![](out/arc_s.png)
![](out/sunburst.png)

**Ten arms, Curved Trifork and Long-arm Trifork.** Variations on the winner.
![](out/ten_arms.png)
![](out/trifork_arcs.png)
![](out/longfork.png)

**Trifork.**
![](out/trifork.png)

**Existing masks, for comparison.** Bahtinov, Carey, Y-mask, tri-Bahtinov, Hartmann.
![](out/known_bahtinov.png)
![](out/known_carey.png)
![](out/known_ymask.png)
![](out/known_tri_bahtinov.png)
![](out/known_hartmann3.png)

## Stress tests

From [`stress.py`](stress.py), with a program reading the close-up pattern:

| | Bahtinov, ours | Trifork | Tri-Bahtinov |
|---|---|---|---|
| False reading from 0.03 waves of astigmatism | 8.5 µm | 0.0 | 0.0 |
| ... of coma | 3.8 µm | 0.0 | 0.0 |
| ... of trefoil | 4.6 µm | 0.9 µm | 2.3 µm |
| ... of spherical aberration | 4.6 µm | 3.2 µm | 5.0 µm |
| Scatter from one instant of turbulence, beyond the air's own defocus | 12.3 µm | 2.7 µm | 3.3 µm |
| Error on a very faint star (10,000 photons) | 10.8 µm | 11.6 µm | 11.9 µm |

* The air's own defocus (about 30 µm in a single instant) affects every mask, so total
  scatter in one instant only drops from 33 to 31 µm. Expose for a second or more.
* The Trifork doesn't help software on faint stars.
* **Far from focus it gets confusing.** Beyond about 300 µm the closed arms open again.
  The Bahtinov stays readable there, so get close first.

![Far from focus](out/far.png)

As a small check, Claude read 12 random close-up frames per mask without knowing the
answers, at 15, 25 and 40 µm. It got 12 of 12 right with the Trifork and 9 of 12 with
the Bahtinov, whose three misses were all at 15 µm. That isn't a test with people. The blind test
on the web page is.

## Is it new?

Web searches turned up no mask that closes alternate arms. The nearest relative is
the tri-Bahtinov, which also has three-fold symmetry but puts three lines on each axis
and is read like three separate Bahtinovs. The searches weren't a patent search, and
some pages couldn't be opened, so treat "new" as "not found".

## Files

| File | Use |
|---|---|
| `trifork/trifork_cap_print.stl`, `.step` | The Trifork as a cap, with the same felt-lined collar as the main mask. |
| `trifork/trifork_dustcap_cnc.dxf` | The same slots for the AP dust cap. |
| `trifork_cad.py` | Builds those files: `uv run experimental/trifork_cad.py` |
| `masks.py`, `bench.py`, `score.py` | Every mask, the bench and the table above. |
| `field.py`, `field_score.py` | The bright-star view and its scores. |
| `stress.py`, `optimize.py` | Stress tests and the optimizer (which also needs `jax`). |
| `figures.py`, `site/` | The pictures and the web page. `site/sim.js` is the same simulation on the graphics card. For seven masks, its pictures match `bench.py` to within 0.1 % of the star's peak (1.3 % for the Zipper). |

The cap has a small engraved triangle on the front rim. Always fit it the same way
round: turning the mask by 60° swaps the two Ys.

Run a script with, for example, `uv run experimental/score.py trifork bahtinov`, or
`uv run --with jax experimental/optimize.py bahtinov 350 mask.npy`.
