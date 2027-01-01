"""Flatten PrusaSlicer system presets (printer + print + filament) into one .ini.

Usage: uv run generator/tools/prusa_profile_ini.py <PrusaResearch.ini> <out.ini>
Then:  prusa-slicer --load out.ini --export-gcode -o cap.gcode output/stowaway92/cap_print.stl

PrusaResearch.ini ships with PrusaSlicer (share/PrusaSlicer/profiles/). Overrides used for
the cap: 3 perimeters, 20% infill, no supports, no brim. binary_gcode was set to 0 for a
plain .gcode file.
"""
import sys, re
path, out = sys.argv[1], sys.argv[2]
secs = {}; cur = None
for line in open(path, encoding='utf-8'):
    line = line.rstrip('\n')
    m = re.match(r'^\[(.+)\]\s*$', line)
    if m:
        cur = m.group(1); secs[cur] = {}; continue
    if cur is None or not line.strip() or line.lstrip().startswith('#'):
        continue
    if '=' in line:
        k, v = line.split('=', 1); secs[cur][k.strip()] = v.strip()
def resolve(kind, name):
    s = secs[f'{kind}:{name}']; o = {}
    for p in [x.strip() for x in s.get('inherits', '').split(';') if x.strip()]:
        o.update(resolve(kind, p))
    o.update({k: v for k, v in s.items() if k != 'inherits'})
    return o
PRINTER = "Original Prusa MK4S HF0.4 nozzle"
PRINT = "0.15mm STRUCTURAL @MK4S 0.4"
FIL = "Generic PETG @MK4S HF0.4"
cfg = {}
for kind, name in (("printer", PRINTER), ("print", PRINT), ("filament", FIL)):
    r = resolve(kind, name)
    for k in ("compatible_printers_condition", "compatible_prints_condition", "compatible_printers",
              "compatible_prints", "renamed_from", "alias", "filament_vendor_dummy"):
        r.pop(k, None)
    cfg.update(r)
cfg.update({
    "printer_settings_id": PRINTER, "print_settings_id": PRINT, "filament_settings_id": FIL,
    "perimeters": "3", "fill_density": "20%", "support_material": "0",
    "support_material_auto": "0", "brim_width": "0", "binary_gcode": "0",
})
with open(out, "w") as f:
    for k, v in cfg.items():
        f.write(f"{k} = {v}\n")
print(len(cfg), "keys")
