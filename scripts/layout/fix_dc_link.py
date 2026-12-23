#!/usr/bin/env python3
"""DC link of the power board, applied once after fix_power_path.py.

- C209/C309/C409 (electrolytic) go. Three ceramics 10u 100V 2220 per phase take over the PWM ripple.
- C207/C307/C407 stay as bulk capacitors, each damped by 1R (R215/R315/R415) between its minus pad and GNDPWR.
- Two ceramics stand beside the electrolytic, the third one between the FETs below C204/C304/C404, mirrored, so
  that both +BATT pads meet at the high-side drains.
- H106 stays where it is but gets the land of H104/H107 (screw head only), which makes room for C312.

    python3 scripts/layout/fix_dc_link.py
"""
import math
import os
import re
import shutil
import tempfile

import pcbnew
from fix_switch_nodes import PCB, need
from kl import MM, Board, Checker, rect

ROOT = os.path.dirname(PCB)
RLIB = next(p for p in ('/usr/share/kicad/footprints/Resistor_SMD.pretty',
                        os.path.join(os.environ.get('KICAD10_FOOTPRINT_DIR', ''), 'Resistor_SMD.pretty'))
            if os.path.isdir(p))
# One pattern for all phases, repeated with the phase pitch: electrolytic, resistor centred below it, two
# ceramics side by side below that, GNDPWR up, +BATT down. The third ceramic stands in the centre column between
# the FETs, right below C?04 and turned round (+BATT up). In phase B both move up by 0.3 mm, clear of H106.
PITCH_Y = 26.4
PHASES = {p: i * PITCH_Y for i, p in enumerate('234')}
CAPS, RES, DAMP, POURS = {}, {}, {}, []              # pin 1 is +BATT (C) or the minus pad of the electrolytic (R)
for _p, _d in PHASES.items():
    CAPS[f'C{_p}10'] = (304.95, 81.1 + _d, 90)
    CAPS[f'C{_p}11'] = (310.9, 81.1 + _d, 90)
    RES[f'R{_p}15'] = (307.3, 75.35 + _d, 180)
    DAMP[_p] = [(x, y + _d) for x, y in ((305.0, 67.4), (308.9, 67.4), (308.9, 73.7), (310.9, 73.7), (310.9, 76.7),
                                         (305.8, 76.7), (305.8, 73.5), (305.0, 73.5))]
    POURS.append(('GNDPWR', f'C{_p}10 C{_p}11', rect(301.7, 76.8 + _d, 313.8, 80.1 + _d)))
UP = {'2': 0, '3': -.3, '4': 0}
for _p, _d in PHASES.items():
    _y = 80.62 + _d + UP[_p]
    CAPS[f'C{_p}12'] = (327.6, _y, 270)
    POURS.append(('GNDPWR', f'C{_p}12', rect(324.5, _y + .38, 330.7, _y + 4.58)))
# silkscreen texts that would sit on new parts: position, angle
REFS = {}
for _p, _d in PHASES.items():
    REFS[f'C{_p}07'] = (307.3, 65.5 + _d, 0)
    REFS[f'C{_p}04'] = (327.6, 73.16 + _d + UP[_p], 0)
    REFS[f'Q{_p}01'] = (324.15, 80.2 + _d, 90)
# via rows relative to the part centre, between its pads (C) or beside the ground pad (R); 1.8 mm apart in x,
# so the planes close between them
ROW = (-1.8, 0, 1.8)
VIAS = []
for _x, _y, _r in CAPS.values():
    if _r == 90:
        VIAS += [('+BATT', _x + k, _y + 1.0) for k in ROW] + [('GNDPWR', _x + k, _y - 1.1) for k in (-.9, .9)]
    else:
        VIAS += [(n, _x + k, _y + dy) for n, dy in (('+BATT', -1.07), ('GNDPWR', 1.08)) for k in (-1.8, -.6, .6, 1.8)]
VIAS += [('+BATT', CAPS[c][0] + k, CAPS[c][1] - .05) for c in CAPS if c[2:] in ('10', '11') for k in ROW]
# the ground vias above C304 would end up in its pad
C304_OLD = [(327.1, 95.61), (328.1, 95.61), (329.1, 95.61)]
C304_NEW = [(x, 95.45, .6, .3) for x in (327.0, 327.75, 328.5, 329.25)]
VIAS += [('GNDPWR', 302.9, y + dy) for _, y, _ in RES.values() for dy in (.3, 1.3)]


def inpoly(x, y, pts):
    c = False
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def symbols():
    """reference of phase A -> symbol uuid"""
    s = open(os.path.join(ROOT, 'phase.kicad_sch')).read()
    out = {}
    for m in re.finditer(r'\n\t\(symbol\n[\s\S]*?\n\t\)', s):
        out[re.search(r'"Reference" "([^"]*)"', m[0])[1]] = re.search(r'\n\t\t\(uuid "([^"]*)"', m[0])[1]
    return out


def main():
    B = Board(PCB)
    b, tm, sym = B.b, pcbnew.ToMM, symbols()
    ceramic = B.fp('C204')
    names = [f'{n} C{p}{k}' for p in '234' for n, k in (('+BATT', '09'), ('GNDPWR', '09'), ('GNDPWR', '07'))]
    old = [need([z for z in b.Zones() if z.GetZoneName() == n], 1, f'zone {n}')[0] for n in names]
    for z in old:
        b.Delete(z)
    for p in '234':
        b.Delete(B.fp(f'C{p}09'))

    h = B.fp('H106')
    n = B.fp('H104').Duplicate(False).Cast()
    n.SetReference('H106')
    n.SetPath(h.GetPath())
    n.SetLocked(h.IsLocked())
    n.SetPosition(h.GetPosition())
    b.Delete(h)
    b.Add(n)
    B.fp('C304').Move(pcbnew.VECTOR2I(0, MM(UP['3'])))

    def add(ref, f, x, y, rot, nets):
        src = B.fp(f'C{ref[1]}04')
        sheet = src.GetPath().AsString().rsplit('/', 1)[0]
        f.SetReference(ref)
        f.SetPath(pcbnew.KIID_PATH(f'{sheet}/{sym[ref[0] + "2" + ref[2:]]}'))
        f.SetSheetname(src.GetSheetname())
        f.SetSheetfile(src.GetSheetfile())
        f.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        f.SetOrientationDegrees(rot)
        f.Reference().SetPosition(f.GetPosition())
        f.Reference().SetTextAngleDegrees(90 if (ref[0] == 'C') == (rot == 180) else 0)
        b.Add(f)
        for p in f.Pads():
            p.SetNet(nets[int(p.GetNumber()) - 1])
    for ref, (x, y, r) in CAPS.items():
        add(ref, ceramic.Duplicate(False).Cast(), x, y, r, (B.net('+BATT'), B.net('GNDPWR')))
    for ref, (x, y, r) in RES.items():
        n = pcbnew.NETINFO_ITEM(b, f'Net-(C{ref[1]}07-Pad2)')
        b.Add(n)
        f = pcbnew.FootprintLoad(RLIB, 'R_2512_6332Metric')
        f.SetFPID(pcbnew.LIB_ID('Resistor_SMD', 'R_2512_6332Metric'))
        f.SetValue('1R 2W')
        f.SetField('Part#', 'CRM2512-FX-1R00ELF')
        f.GetField('Part#').SetVisible(False)
        add(ref, f, x, y, r, (n, B.net('GNDPWR')))
        next(p for p in B.fp(f'C{ref[1]}07').Pads() if p.GetNumber() == '2').SetNet(n)
        B.zone(n.GetNetname(), ['F'], DAMP[ref[1]], prio=6, name=f'damping {ref}')
    for net, name, pts in POURS:
        B.zone(net, ['F'], pts, prio=5, clr=0.5 if net == '+BATT' else 0.3, name=f'{net} {name}')

    # vias that end up in a new pad or below the damping pours
    new = [p for r in (*CAPS, *RES) for p in B.fp(r).Pads()]
    gone = 0
    for t in list(b.GetTracks()):
        if t.GetClass() != 'PCB_VIA' or t.GetNetname() not in ('+BATT', 'GNDPWR'):
            continue
        x, y = tm(t.GetPosition().x), tm(t.GetPosition().y)
        hit = any(q.GetLeft() - m < t.GetPosition().x < q.GetRight() + m
                  and q.GetTop() - m < t.GetPosition().y < q.GetBottom() + m
                  for q, m in ((p.GetBoundingBox(), MM(.5 if p.GetNet().GetNetname() == t.GetNetname() else .75))
                               for p in new))
        foreign = any(inpoly(x, y, pts) and net != t.GetNetname() for net, _, pts in POURS)
        feed = any(301.7 < x < 313.9 and 80.2 < y - d < 85 for d in PHASES.values())   # replaced by VIAS
        lost = any(math.hypot(x - u, y - v) < .05 for u, v in C304_OLD)
        if hit or lost or feed or foreign or any(inpoly(x, y, d) for d in DAMP.values()):
            b.Delete(t)
            gone += 1
    ck = Checker(B)
    for net, x, y in VIAS:
        if not ck.ok(x, y, .4, net, clr=.3, drill=.2, hole=.3, same_pad_gap=.1):
            raise SystemExit(f'no room for the {net} via at {x:.2f}, {y:.2f}')
        B.via(net, x, y, .8, .4, lock=False)
        ck.add_via(x, y, .4, .2, net)
    for x, y, d, dr in C304_NEW:
        if not ck.ok(x, y, d / 2, 'GNDPWR', clr=.2, drill=dr / 2, hole=.25, same_pad_gap=.01):
            raise SystemExit(f'no room for the GNDPWR via at {x:.2f}, {y:.2f}')
        B.via('GNDPWR', x, y, d, dr, lock=False)
        ck.add_via(x, y, d / 2, dr / 2, 'GNDPWR')
    print(gone, 'old vias removed')
    for ref, (x, y, a) in REFS.items():
        B.fp(ref).Reference().SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        B.fp(ref).Reference().SetTextAngleDegrees(a)
    B.fill()
    with tempfile.TemporaryDirectory() as tmp:      # not in ROOT: saving would rewrite jacobi.kicad_pro
        out = os.path.join(tmp, 'out.kicad_pcb')
        B.save(out)
        shutil.copy(out, PCB)


if __name__ == '__main__':
    main()
