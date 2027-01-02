# Looking for a better focusing mask

This folder is an experiment: can another mask show focus more clearly than the
Bahtinov mask? It contains new mask designs, existing ones for comparison, the
simulations used to compare them, and the results.

**Everything here is simulated. None of the new masks has been tested on a real star.**

* [Compare the masks](https://rasmi.github.io/bahtinov/)
* [Take a blind test](https://rasmi.github.io/bahtinov/?mode=test)
* [Change a mask and see the result live](https://rasmi.github.io/bahtinov/?mode=simulate)

## Results

* **The best new design is the Trifork.** It makes six arms around the star, each
  made of two lines. In focus, all six arms look the same. Out of focus, the two lines
  join in every second arm, and the joined arms make a Y. The Y points up if the focus
  is off in one direction and down if it is off in the other.
* **On fainter stars, it is easier to read than our Bahtinov.** By the formula used
  here, the change becomes visible at 16 µm out of focus, compared with 70 µm.
* **On bright stars, the two are about the same.** The Y appears close to the star, and
  that area is overexposed on a bright star.
* **The Trifork is less affected by flaws in the telescope and by moving air.** These
  can make a Bahtinov look out of focus when it isn't.
* **For the long arms of a bright star, the best design is called Dark lines.** Each arm is
  a wide band of light with two narrow dark gaps in it. In focus, the two gaps look the
  same. Out of focus, one closes and disappears, and the other opens and gets darker. It is
  simulated only, and it needs a very bright star. There are four variations. See
  [Designs for the ends of the arms](#designs-for-the-ends-of-the-arms).
* **For software, the Bahtinov is already close to the best possible.** A computer
  search over all kinds of shapes reduced the measurement error by only about 20 %.

A fainter star, showing only the center of the pattern:

![Fainter star through both masks](out/trifork_vs_bahtinov.png)

A bright star, showing the whole pattern. The bottom row is a Trifork with less slot
tilt, designed for bright stars:

![Bright star through three masks](out/field_trifork_vs_bahtinov.png)

## Masks that already exist

| Mask | How you can tell it is in focus |
|---|---|
| Hartmann and Scheiner | Two or three holes. Out of focus you see several stars; in focus, one. |
| [Bahtinov](https://en.wikipedia.org/wiki/Bahtinov_mask) (2005) | The middle line is exactly halfway between two crossing lines. |
| [Carey](https://en.wikipedia.org/wiki/Carey_mask) | Two X shapes line up. |
| [Y-mask](https://www.cloudynights.com/forums/topic/224593-better-alternative-to-bahtinov-focusing-mask/) (Chris Lord) | Like a Bahtinov, but with three bars and no slots. It lets more light through, but its lines are fainter. |
| [Tri-Bahtinov](https://github.com/cytan299/tribahtinov) | Three Bahtinov masks in one. Mainly used to align mirrors. |
| GoldFocus | A commercial mask with its own software. I couldn't find a description of its slots. |

## How these masks work

1. **Parallel slots make a line of light.** The line is at a right angle to the slots.
   When the focus is off, the line moves sideways. How far it moves depends on where
   the slots are on the mask: slots near the edge move their line the most.
2. **There is a limit to how far the lines can move.** For this telescope, two lines
   can move apart by at most 0.15 µm for each 1 µm of focus error. The Bahtinov
   reaches half of that. So a better mask has to make the movement easier to see.
3. **Some patterns can't show the direction.** If a mask looks the same after half a
   turn, its star picture is the same whether the camera is too close or too far away.
   You can't tell which way to turn the focuser. Spirals have this problem.

Small errors in the slot widths don't move the point of best focus. This is true for
every mask here.

## How the masks were compared

All masks were simulated with the same telescope (92 mm, f/6.65), camera (4.42 µm
pixels), light (400 to 700 nm) and blur from the air (2.5″ seeing). Each mask has two
scores. Lower is better.

* **By eye:** how far out of focus the star must be, in µm, before the picture clearly
  changes. "Clearly" means that some spot differs from the matching spot on the
  opposite side of the star by 25 % of the pattern's brightness. The 10 pixels around
  the star are ignored because of glare. This is a formula made for this project, not
  a measurement with people.
* **By software:** the smallest focus error, in µm, that a program could measure from
  one picture of a faint star.

For this telescope, a star within 59 µm of perfect focus still looks sharp.

### Fainter stars

| Mask | By eye | By software | Comment |
|---|---|---|---|
| **Trifork** | **16** | 0.47 | Best new design |
| Ten arms | 16 | 0.48 | Same score, but the arms are dimmer |
| Curved Trifork | 18 | 0.51 | No better than straight slots |
| Fork cross | 18 | 0.48 | Almost as good; a Y is easier to recognize |
| Y-mask (existing) | 23 | 1.22 | 41 if 16 pixels around the star are ignored |
| Five lines | 27 | 0.63 | Designed for bright stars |
| Tri-Bahtinov (existing) | 28 | 0.44 | Good, but there are 18 lines to look at |
| Scissors | 29 | 0.54 | The Trifork is made of three of these |
| Triangle | 31 | 0.45 | The triangle is very small |
| Dark lines | 36 | 0.85 | Designed for bright stars |
| 6° Bahtinov | 38 | 0.59 | Designed for bright stars |
| Zipper cross | 39 | 0.45 | |
| Arcs | 44 | 0.63 | |
| Zipper | 50 | 0.53 | |
| Long-arm Trifork | 51 | 0.87 | Designed for bright stars |
| Standard Bahtinov (equal slots, 20° tilt) | 52 | 0.48 | |
| **Our Bahtinov** | 70 | 0.50 | The mask now in use |
| Bold dark lines | 71 | 0.90 | Designed for bright stars |
| Close dark lines | over 90 | 1.14 | Designed for bright stars |
| Four dark lines | over 90 | 1.32 | Designed for bright stars |
| Vanishing lines | over 90 | 1.20 | Designed for bright stars |
| Twin lines | over 90 | 1.55 | Designed for bright stars |
| Close Carey | 77 | 1.13 | Designed for bright stars |
| Chevron | 78 | 1.14 | The pattern hardly changes |
| Carey (existing) | 79 | 1.16 | |
| Seagull | over 90 | 1.18 | Too blurry to judge |
| 3-hole Hartmann (existing) | over 90 | 35 | |
| Narrow Bahtinov | over 90 | 1.05 | Designed for bright stars |
| Four lines | over 90 | 0.98 | Designed for bright stars |
| Bead on a wire | none | 0.48 | The change is inside the ignored area |
| Bead cross | none | 0.49 | The change is inside the ignored area |
| Spiral, S-arcs, Sunburst | none | none | Can't show the direction (see point 3 above) |

### Bright stars

On a bright star the center is overexposed and the arms are hundreds of pixels long.
This table shows how far out of focus the star must be, in µm, before the picture
clearly changes. Each cell has two numbers, for two exposures, the second ten times
brighter. The columns show how strongly the faint parts of the picture were brightened
for viewing.

| Mask | Very little | Some | Strong |
|---|---|---|---|
| Our Bahtinov | 39, 47 | 32, 36 | 45, 48 |
| Trifork | 34, 34 | 29, 35 | 42, 43 |
| Tri-Bahtinov | 44, 26 | 29, 26 | 36, 41 |
| Trifork with 1.5° tilt | 51, 63 | 54, 42 | 66, 40 |

This table uses a different definition of "clearly" (15 % of full brightness), so its
numbers can't be compared with the table above. The Trifork is 3 to 28 % better than
our Bahtinov here. The tri-Bahtinov is equal or better than the Trifork in most cases.

**To get the most from a Trifork,** use a short exposure and zoom in, so that the
bright dashes next to the star are not overexposed.

## Designs for the ends of the arms

These designs are made for the way our mask is used: with a bright star, seen in a
Pegasus Astro SmartEye, looking at the long arms. Two things matter there:

* A small change of focus must make a large visible change.
* The lines to compare must be right next to each other, so that you can look at one spot.

**How large the pattern looks.** The SmartEye shows 2560 pixels across 90°
([manual](https://cdn.shopify.com/s/files/1/0870/6775/4807/files/SmartEye_Manual_ea0991f2-ee22-4d3b-af07-0c264dea40d1.pdf)),
so one pixel looks about 2 arcminutes wide. People with good eyesight can see details of
about 1 arcminute. In our [real photo](../examples/star_64125.png), the arms reach about
900 pixels from the star. These simulations go to 500 pixels.

**What our Bahtinov does.** The middle line moves sideways by the same distance along its
whole length: 0.9 pixels compared with the outer lines, for 50 µm of focus error. But the
gaps grow with distance from the star. So close to the star the movement is a large part of
the gap, and at the ends it is a small part:

| Distance from the star | Gaps in focus | Gaps at 50 µm out of focus | Difference |
|---|---|---|---|
| 60 pixels | 19.5 and 19.5 | 18.7 and 20.4 | 9 % |
| 200 pixels | 65.0 and 65.0 | 64.1 and 65.9 | 3 % |
| 360 pixels | 117.0 and 117.0 | 116.1 and 117.9 | 1.5 % |

People need a difference of about 4 % in distance to notice it, under good conditions
([study](https://www.sciencedirect.com/science/article/pii/S0042698996002027)). So with
our Bahtinov, compare the gaps as close to the star as you can see them clearly.

No slot pattern can make the lines move much further (see point 2 above). At 50 µm out of
focus, two lines can move at most 1.7 pixels apart, which looks about 4 arcminutes wide in
the SmartEye. So the same small movement has to cause a more visible change.

### Dark lines

![Dark lines mask](site/masks/dark_lines.png)

In a Bahtinov, the middle line moves between two outer lines, and one gap gets smaller
while the other gets larger. But the gaps are so wide that a small movement hardly changes
them. Dark lines has the same three parts, with almost no gaps:

* The slots on the left half turn gradually, from 2.45° at the middle to 0° at the top and
  bottom. They draw a wide band of light instead of a line.
* The slots on the right half turn from 2.55° to 5°. They draw a band on each side of the
  first one.
* Between the bands are two gaps of 0.1°, which look like two thin dark lines.

Out of focus, the middle band moves sideways. It covers one gap and opens the other. This
table shows how much darker each gap is than the light around it, 250 pixels from the star.
It is made with `uv run experimental/arms.py --dark`.

| | Left gap | Right gap |
|---|---|---|
| In focus | 33 % darker | 33 % darker |
| 20 µm out of focus | 19 % darker | 44 % darker |
| 50 µm out of focus | 7 % brighter | 59 % darker |

In the other direction, left and right are swapped. Claude looked at six pictures of this
mask at SmartEye size without the answers, 10, 20 and 30 µm out of focus, and named the
direction correctly for all six. Claude doesn't see like a person, so please try the
[blind test](https://rasmi.github.io/bahtinov/?mode=test).

Weak points:

* The light is spread over a wide band, so the arms are much dimmer than lines. It needs a
  very bright star.
* The gap angle is only 0.1°, so the slots must be cut accurately. If one half of the
  mask is turned slightly, that makes one gap wider in the upper arm and the other one
  wider in the lower arm. A focus error widens the same side in both. So compare the upper
  and lower arm to check the mask.
* The slots are 0.85 mm wide, which is narrower than in our Bahtinov.

### Variations of Dark lines

I simulated about 20 variations, and kept the four below. They change the width of the gaps, the
width of the band of light, or the number of gaps.

![Dark lines and its variations](out/dark_lines_variations.png)

This table shows how much darker (−) or brighter (+) each gap is than the light around it,
from left to right, 250 pixels from the star:

| Mask | In focus | 10 µm out | 20 µm out | 50 µm out |
|---|---|---|---|---|
| Dark lines | −33, −33 | −26, −37 | −19, −44 | +7, −59 |
| **Close dark lines** | −20, −20 | −13, −30 | +15, −37 | +30, −52 |
| Bold dark lines | −58, −58 | −51, −63 | −47, −68 | −28, −76 |
| **Four dark lines** | −16, −18, −18, −16 | −20, −10, −23, +10 | −24, −3, −28, +12 | −36, +13, −44, +21 |
| Vanishing lines | +15, +15 | +20, +11 | +28, −13 | +57, −34 |

* **Close dark lines.** The band of light is half as wide (5° instead of 10°), so it is twice
  as bright, and the two gaps are closer together. The gaps are 0.15°.
* **Bold dark lines.** The gaps are 0.4°, in a band of 6.8°. They are easy to see, but they
  differ less from each other, and neither closes after a small change.
* **Four dark lines.** Five bands come from the left and right half of the mask in turn. Out
  of focus, the first and third gap open and the second and fourth close. So each dark line
  is next to one that disappears. The whole band is 8° wide.
* **Vanishing lines.** The bands overlap by 0.03°, so there are no gaps. In focus, the light is
  almost even. Out of focus, one dark and one bright line appear.

These changes did not help:

* **A wider closed strip in the middle of the mask.** The bands move further, but their edges
  become less sharp. The difference between the gaps stays about the same, and the arms
  are dimmer.
* **Narrower slots** (0.64 mm instead of 0.85 mm). The brightest part of each arm is further
  from the star, but the difference between the two gaps stays about the same.

### The blind test

Numbers like these don't show which mask is the best for a person. In the
[blind test](https://rasmi.github.io/bahtinov/?mode=test), you bring stars into focus with the
masks you choose. It records your time and how far from perfect focus you stop. To keep it fair:

* Every mask gets the same number of stars, and the masks come in random order.
* In each round, all masks start equally far out of focus, each in a random direction.
* One practice star for each mask doesn't count. After that, you see no results until the end.
* The page doesn't show the focus position, and the knob turns slightly faster or slower for
  each star. So you have to use the star.
* All masks have the same star, exposure, noise and air movement. So a mask that gives
  dimmer arms also looks dimmer in the test.

It can't show everything: a real star moves and blurs more in bad air, and a printed mask
isn't perfect.

### Other designs

* **6° Bahtinov.** The outer lines are 6° from the middle line instead of 18°, so the gaps
  are three times smaller. A closed strip, 24 mm wide, down the middle of the mask makes the
  lines move about 20 % further. 200 pixels from the star and 50 µm out of focus, the gaps
  are 20.0 and 22.1 pixels, a difference of 10 %, compared with 3 % for our Bahtinov.
* **Five lines.** The lines are 6° apart, with four gaps next to each other. Out of focus,
  the gaps become wide, narrow, wide, narrow.
* **Twin lines.** Each long arm is two lines, right next to each other. Each of these is
  made of two thinner lines that overlap, one from the left half of the mask and one from
  the right half. In focus, the two look the same. Out of focus, one becomes thin and
  bright, and the one next to it becomes wide and dim. Further out, the dim one splits in
  two. This is a [Carey mask](https://en.wikipedia.org/wiki/Carey_mask) with very small
  angles: the arms are 3° apart, and its two X shapes differ by 0.4°.
* **Close Carey.** The same idea with the arms 16° apart and 0.6° between the X shapes. The
  change is as large, but the arms to compare are far from each other.
* **Four lines.** The lines are at equal distances, and come from the left and right half
  of the mask in turn. Out of focus in one direction, they move into two pairs. In the
  other direction, the middle two move together and the outer two move away.
* **Narrow Bahtinov.** The outer lines are 2° from the middle line instead of 18°.

![The upper arm of a bright star](out/arms.png)

This table shows how much the picture changes at 20 µm out of focus, which is a third of
the distance at which a star still looks sharp. "Gap" is how much the gaps between lines
differ on the two sides of the star, and "light" is how much the brightness of the lines
differs. Each cell shows the larger of the two. (For the Triforks, the two sides are up and
down.) It is made with `uv run experimental/arms.py`.

| Mask | 150 pixels from the star | 200 pixels | 300 pixels | 400 pixels |
|---|---|---|---|---|
| **Twin lines** | light 14 % | light 20 % | light 29 % | light 17 % |
| Close Carey | light 20 % | light 29 % | gap 38 % | gap 15 % |
| Four lines | gap 13 % | gap 13 % | gap 6 % | gap 4 % |
| Narrow Bahtinov | gap 12 % | gap 8 % | gap 5 % | gap 4 % |
| Carey (existing) | light 29 % | gap 28 % | gap 13 % | gap 11 % |
| Long-arm Trifork | gap 17 % | gap 13 % | gap 8 % | gap 4 % |
| Trifork | gap 5 % | gap 3 % | gap 2 % | gap 2 % |
| Our Bahtinov | gap 1 % | gap 1 % | gap 1 % | under 1 % |

Claude looked at six pictures of each mask at SmartEye size, without the answers. They were
15, 30 and 60 µm out of focus. It named the direction correctly for 5 with Twin lines and
5 with Four lines, and was not sure about the sixth. With our Bahtinov it could not tell.
(The angles in these two masks were up to 0.5° different from the final ones.)
Claude doesn't see like a person, so please try the
[blind test](https://rasmi.github.io/bahtinov/?mode=test).

These other designs have weak points too:

* They need a bright star. Close to the star, the lines run into each other.
* Twin lines is affected more by astigmatism in the telescope than our Bahtinov: a small
  flaw (0.03 waves) gives an error of about 12 µm, compared with 8.5 µm.
* The slots must be cut at accurate angles. In Twin lines, the slots on the left and the
  right differ by only 0.4°.
* A person who tried the simulated pictures of Twin lines could hardly see the change.

## How the design was found

1. I simulated a first set of ideas, all shown below.
2. I let a computer search for the best mask for software, starting from eight
   different masks. The error went down from 0.50 µm (our Bahtinov) to between 0.40
   and 0.44 µm. That is a small gain, so I looked for masks that are easier to read by
   eye instead. Each row below is labelled with the mask the search started from.

   ![Masks found by the computer search](out/optimizer.png)
3. The Scissors mask looked promising. When the focus is off, its two lines join at
   one end and spread apart at the other. That is easier to notice than a line that
   moves slightly.
4. Three Scissors, turned by 60° from each other, became the Trifork. I tried slot tilts from
   1.5° to 8°. Tilts of 3.5° and 4° worked best.
5. I simulated bright stars with long arms, and found that the Trifork's advantage is
   small there.

## All the new designs

Each picture shows the mask, then the star from −100 µm to +100 µm out of focus.

**Trifork.** Six sections, with slots tilted 3.5° left and right in turn.
![](out/trifork.png)

**Long-arm Trifork.** The same with a 1° tilt, so the lines stay close together further
from the star.
![](out/longfork.png)

**Ten arms.** The same with ten sections.
![](out/ten_arms.png)

**Curved Trifork.** The same with curved slots.
![](out/trifork_arcs.png)

**Dark lines and its four variations, 6° Bahtinov, Five lines, Twin lines, Close Carey, Narrow Bahtinov and Four lines.** See
[Designs for the ends of the arms](#designs-for-the-ends-of-the-arms). These pictures show
only the center of the pattern, which is not where these masks work best.
![](out/dark_lines.png)
![](out/close_dark_lines.png)
![](out/bold_dark_lines.png)
![](out/four_dark_lines.png)
![](out/vanishing_lines.png)
![](out/six_degree.png)
![](out/five_lines.png)
![](out/twin_lines.png)
![](out/close_carey.png)
![](out/narrow.png)
![](out/four_lines.png)

**Scissors.** Two halves, with slots tilted 3° in opposite directions.
![](out/scissors.png)

**Fork cross.** Two Scissors, one vertical and one horizontal.
![](out/fork_cross.png)

**Zipper.** The left half has wide slots and the right half has narrow ones. Both draw
dashes on the same line. Out of focus, the dashes no longer line up.
![](out/zipper.png)

**Zipper cross.** Two Zippers, one vertical and one horizontal.
![](out/zipper_cross.png)

**Arcs.** All slots are curved. Out of focus, the line gets thinner on one side of the
star and wider on the other. Curved slots like these are also used to
[photograph several distances at once](https://www.doi.org/10.1364/AO.38.006692).
![](out/arc.png)

**Triangle.** Three sections. Out of focus, the three lines form a small triangle.
![](out/triangle.png)

**Chevron.** V-shaped slots.
![](out/chevron.png)

**Seagull.** Slots that spread out like a fan.
![](out/seagull.png)

**Bead on a wire.** Half slots, half open. In focus, the star sits on the line. This
idea came from the computer search.
![](out/bead.png)

**Bead cross.** The same with two lines.
![](out/bead_cross.png)

**Spiral, S-arcs and Sunburst.** These don't work: the pictures for −100 µm and
+100 µm are the same.
![](out/spiral.png)
![](out/arc_s.png)
![](out/sunburst.png)

**Existing masks, for comparison:** Bahtinov, Carey, Y-mask, tri-Bahtinov and Hartmann.
![](out/known_bahtinov.png)
![](out/known_carey.png)
![](out/known_ymask.png)
![](out/known_tri_bahtinov.png)
![](out/known_hartmann3.png)

## Other tests

The first five rows show how wrong the focus reading gets when software reads the
pattern. Zero is best. The telescope flaws are each 0.03 waves, which is small.

| Cause of the error | Our Bahtinov | Trifork | Tri-Bahtinov |
|---|---|---|---|
| Telescope flaw: astigmatism | 8.5 µm | 0.0 µm | 0.0 µm |
| Telescope flaw: coma | 3.8 µm | 0.0 µm | 0.0 µm |
| Telescope flaw: trefoil | 4.6 µm | 0.9 µm | 2.3 µm |
| Telescope flaw: spherical aberration | 4.6 µm | 3.2 µm | 5.0 µm |
| Moving air, not counting its real effect on focus | 12.3 µm | 2.7 µm | 3.3 µm |
| Very faint star | 10.8 µm | 11.6 µm | 11.9 µm |

* **Moving air also changes the real focus,** by about 30 µm from moment to moment.
  This affects every mask equally. Exposures of a second or more average it out.
* **More than about 300 µm out of focus, the Trifork is confusing,** because the joined
  lines separate again. The Bahtinov still works there. Get close to focus first.

![Stars far out of focus](out/far.png)

Claude also looked at 12 simulated fainter stars per mask without knowing the answers, and named
the direction correctly for 12 of 12 with the Trifork and 9 of 12 with the Bahtinov.
This is not a test with people.

## Is the Trifork new?

I found no other mask that works this way. The most similar is the tri-Bahtinov, which
is also divided into three matching parts but is read like three separate Bahtinov masks. I
searched the web, not patents, and some pages didn't open, so it may exist somewhere.

## Files

| File | What it is |
|---|---|
| `trifork/trifork_cap_print.stl`, `.step` | The Trifork as a printable cap. It fits the telescope like the main mask. |
| `trifork/trifork_dustcap_cnc.dxf` | The Trifork slots for cutting into the AP dust cap. |
| `trifork_cad.py` | Makes those files: `uv run experimental/trifork_cad.py` |
| `masks.py` | The slot pattern of every mask. |
| `bench.py`, `score.py` | The simulation and scores for fainter stars. |
| `field.py`, `field_score.py` | The simulation and scores for bright stars. |
| `arms.py` | Measures how much the long arms change with focus. |
| `stress.py` | The other tests. |
| `optimize.py` | The computer search. |
| `figures.py` | Makes the pictures on this page. |
| `site/` | The web app. `masks.js` is the list of masks and explains how to add one. `app.js` has the list and the Compare mode, `test.js` the Test mode and `simulate.js` the Simulate mode. `sim.js` is the live simulation. I compared it with `bench.py` for seven masks: the largest difference was 0.1 % of the star's brightness for six of them, and 1.3 % for the Zipper. |

The cap has a small triangle engraved on the front. Put the cap on with the triangle in
the same place every time. If you turn the cap by 60°, the Y points the opposite way.

Example: `uv run experimental/score.py trifork bahtinov`. The search also needs
`jax`: `uv run --with jax experimental/optimize.py bahtinov 350 mask.npy`.
