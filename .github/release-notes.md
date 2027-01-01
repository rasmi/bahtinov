A Bahtinov focus mask for the Astro-Physics 92mm f/6.65 Stowaway. It is a cap
that slides onto the dew shield, with no screws. The printed cap has been made,
fits the telescope, and has been used on a real star.

## 3D-printed cap

| File | Use |
|---|---|
| `fit_test_ring.stl` | Optional quick print to check the fit first. |
| `cap_print.stl` | The cap. Print it front face down, with no supports. |
| `cap_print.step` | The same part, for editing in CAD. |
| `cap_print_MK4S_HF04_PETG_0.15.gcode` | Ready to print on a Prusa MK4S with the HF0.4 nozzle, in PETG. About 2 h 13 min. This is the file the finished cap was printed from. |
| `cap_print_MK4S_HF04_PETG_0.15_SPEED.gcode` | The same layers, printed faster. About 1 h 10 min. |
| `cap_print_MK4S_HF04_PETG_0.20_SPEED.gcode` | The fastest. About 53 min. |

Line the collar with 9 mm wide self-adhesive velvet tape, about 362 mm in total.

## CNC'd dust cap

**Not machined yet.** These files fit the newer, 17 mm tall AP dust cap. The
older cap is shorter and needs a different fixture, so measure yours first.

| File | Use |
|---|---|
| `dustcap_cnc.dxf`, `dustcap_cnc.svg` | The grating to cut through the cap's face, in mm, centred on the cap. |
| `dustcap_cnc_fixture.stl` | Printed puck that supports the face while it is cut. |

`drawing.png` is a dimensioned front view. [DESIGN.md](https://github.com/rasmi/bahtinov/blob/main/DESIGN.md)
covers the optics, the fit and the fabrication steps.
