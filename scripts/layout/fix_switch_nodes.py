#!/usr/bin/env python3
"""Switch nodes and +3.3VA of the power board, applied once after fix_terminals.py.

Per phase: the gate parts of the second high-side FET stand upright next to each
other, so the switch node pour on the top runs through between the two FET
pairs; the low-side gate pair on Inner 1 moves up, which makes room for more
vias from the high-side source pins to the switch node on Inner 2 and the bottom.
+3.3VA to U202 runs on the top; on the bottom only the bridges below the sense
lines of the shunt and below I_B are left.

    python3 scripts/layout/fix_switch_nodes.py
"""
import os
import shutil
import tempfile

import pcbnew
from kl import MM, Board, L

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PCB = os.path.join(ROOT, 'jacobi.kicad_pcb')
PHASES = {'a': (2, 0.0), 'b': (3, 26.4), 'c': (4, 52.8)}     # sheet, number of the parts, y offset

# coordinates of phase a
R_GATE, R_PULL = (332.94, 73.4), (331.38, 73.4)               # R209, R213
HO_VIA = (333.85, 72.1)
SOURCE_VIAS = ([(x, 74.6) for x in (317.4, 318.3, 320.6, 321.5, 322.4, 323.3)] + [(321.9, 75.53), (322.85, 75.53)]
               + [(x, 74.6) for x in (334.9, 335.8, 338.1, 339.0, 339.9, 340.8)]
               + [(x, 73.7) for x in (338.1, 339.0, 339.9, 340.8)])
LO_PATH = [(311.0, 72.5), (311.4, 72.9), (318.1, 72.9), (318.95, 72.05), (319.93, 72.05), (320.78, 72.9),
           (324.2, 72.9), (324.6, 72.5), (324.6, 67.06)]
VSS_PATH = [(310.2, 73.3), (310.6, 73.7), (325.6, 73.7), (326.0, 73.3), (326.0, 68.66)]
TONGUE = [(323.95, 59.3), (331.25, 59.3), (331.25, 69.2), (331.05, 69.4), (331.05, 70.6),
          (330.4, 71.0), (330.4, 71.56), (323.95, 71.56)]
CAP_VIA, CAP_VIAS = (330.95, 70.66), [(330.75, 69.85), (330.75, 70.5)]     # ground of C204, clear of the switch node


def at(p, x, y):
    return abs(p.x / 1e6 - x) < 0.002 and abs(p.y / 1e6 - y) < 0.002


def need(hits, n, what):
    if len(hits) != n:
        raise SystemExit(f'{what}: {len(hits)} found, {n} expected, nothing written')
    return hits


def main():
    B = Board(PCB)
    tracks = list(B.b.GetTracks())

    def lines(net, ly, cond=lambda t: True):
        return [t for t in tracks if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == net
                and t.GetLayer() == L[ly] and cond(t)]

    def via(net, x, y):
        return need([t for t in tracks if t.GetClass() == 'PCB_VIA' and t.GetNetname() == net
                     and at(t.GetPosition(), x, y)], 1, f'{net} via')

    kill = []
    for ph, (n, dy) in PHASES.items():
        def s(pts):
            return [(x, y + dy) for x, y in pts]
        ho, lo, vss = (f'/power/phase_{ph}/{k}' for k in ('HO', 'LO', 'VSS'))
        gate, sw = f'Net-(Q{n}03-G)', f'Net-(Q{n}02-D)'

        # gate parts of the second high-side FET
        kill += via(ho, 330.0, 72.1 + dy)
        kill += need(lines(ho, 'F', lambda t: t.GetStart().x > MM(329)), 3, f'{ho} top')
        kill += need(lines(gate, 'F'), 3, gate)
        for ref, (x, y) in ((f'R{n}09', R_GATE), (f'R{n}13', R_PULL)):
            label = B.fp(ref).Reference().GetPosition()
            f = B.place(ref, x, y + dy, 90)
            f.Reference().SetPosition(label)
            f.Reference().SetTextAngleDegrees(0)
        gx, gy, g = B.pad(f'R{n}09', 1)
        hx, hy, _ = B.pad(f'R{n}09', 2)
        px, py, _ = B.pad(f'R{n}13', 1)
        assert g == gate and gy > hy
        B.track(gate, 'F', [(gx, gy), (gx, 75.375 + dy), (gx + 0.485, 75.86 + dy), (334.4, 75.86 + dy)], 0.5, chamfer=0)
        B.track(gate, 'F', [(px, py), (gx, gy)], 0.5, chamfer=0)
        B.track(ho, 'I2', s([(330.0, 72.1), HO_VIA]), 0.5, chamfer=0)
        B.via(ho, HO_VIA[0], HO_VIA[1] + dy)
        B.track(ho, 'F', [(HO_VIA[0], HO_VIA[1] + dy), (HO_VIA[0] - 0.475, hy), (hx, hy)], 0.5, chamfer=0)

        # low-side gate pair, then the vias at the high-side source pins
        for net, path, x in ((lo, LO_PATH, 311.0), (vss, VSS_PATH, 310.2)):
            old = [t for t in lines(net, 'I1') if min(t.GetStart().x, t.GetEnd().x) > MM(310.1)
                   and not (net == lo and t.GetStart().x < MM(310.9))]
            old = need(old, 5, f'{net} Inner 1')
            top = min(min(t.GetStart().y, t.GetEnd().y) for t in old
                      if abs(t.GetStart().x - MM(x)) < 2000 and abs(t.GetEnd().x - MM(x)) < 2000) / 1e6
            kill += old
            B.track(net, 'I1', [(x, top)] + s(path), 0.5, chamfer=0)
        for x, y in SOURCE_VIAS:
            B.via(sw, x, y + dy, 0.8, 0.4)

        kill += via('GNDPWR', CAP_VIA[0], CAP_VIA[1] + dy)
        for x, y in CAP_VIAS:
            B.via('GNDPWR', x, y + dy)
        z = need([z for z in B.b.Zones() if z.GetNetname() == 'GNDPWR' and z.IsOnLayer(L['F'])
                  and at(z.Outline().CVertex(0), 323.95, 59.3 + dy) or z.GetNetname() == 'GNDPWR'
                  and at(z.Outline().CVertex(2), 331.25, 71.56 + dy)], 1, f'source tongue {ph}')[0]
        ol = z.Outline()
        ol.RemoveAllContours()
        ol.NewOutline()
        for x, y in s(TONGUE):
            ol.Append(MM(x), MM(y))

    # +3.3VA to U202, and the thermistor line passing below it
    kill += need(lines('+3.3VA', 'B', lambda t: min(t.GetStart().y, t.GetEnd().y) < MM(90.15)
                       and max(t.GetStart().y, t.GetEnd().y) < MM(90.3)), 2, '+3.3VA bottom')
    B.track('+3.3VA', 'B', [(351.7, 90.2), (351.7, 88.6)], 0.4, lock=False, chamfer=0)     # below I_B
    B.track('+3.3VA', 'F', [(351.7, 88.6), (351.7, 74.0), (351.6, 73.9)], 0.4, lock=False, chamfer=0)
    for x, y in ((351.7, 88.6), (351.6, 73.9)):
        B.via('+3.3VA', x, y, lock=False)
    B.track('+3.3VA', 'B', [(351.6, 73.9), (351.6, 65.2)], 0.4, lock=False, chamfer=0)
    th = 'Net-(J104-Pin_8)'
    kill += need(lines(th, 'F', lambda t: t.GetLength() > MM(11) and t.GetStart().y == t.GetEnd().y
                       and at(t.GetStart(), 351.0, 84.8)), 1, th)
    B.track(th, 'B', [(351.0, 84.8), (352.7, 84.8)], 0.2, lock=False, chamfer=0)
    B.track(th, 'F', [(352.7, 84.8), (362.3, 84.8)], 0.2, lock=False, chamfer=0)
    for x in (351.0, 352.7):
        B.via(th, x, 84.8, lock=False)

    for t in kill:
        B.b.Delete(t)
    B.fill()
    with tempfile.TemporaryDirectory() as tmp:      # not in ROOT: saving would rewrite jacobi.kicad_pro
        out = os.path.join(tmp, 'out.kicad_pcb')
        B.save(out)
        shutil.copy(out, PCB)


if __name__ == '__main__':
    main()
