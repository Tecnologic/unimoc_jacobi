#!/usr/bin/env python3
"""Battery to phase terminal path of the power board, applied once after fix_switch_nodes.py.

- +BATT gets a second bus on the bottom, left of the FETs, in parallel to the plane on Inner 2.
- Shunt and terminal of each phase are on one line: J106 and J108 move to their shunts; J107 sits between
  the two fixed connectors, so R301 moves up to it, with U302, C305 and their wiring.
- Part number of the electrolytic capacitors.

    python3 scripts/layout/fix_power_path.py
"""
import os
import shutil
import tempfile

import pcbnew
from fix_switch_nodes import PCB, at, need
from kl import MM, Board, L

DY = -3.35                                           # R301: y 101.1 -> 97.75, the line of J107
TERMINALS = {'J106': (364.1, 74.4), 'J108': (364.1, 125.5)}
TEXTS = {'J108 PHASE C': (353.5, 130.5), 'J104 ADC': (350.1, 82.9)}
GROUP = ('R301', 'U302', 'C305')
ELCO = 'GYA1J560MCQ1GS'
TH = 'Net-(J104-Pin_8)'

ZONES = {
    '+BATT terminal B': [(284.6, 72.2), (293.0, 72.2), (293.0, 72.7), (313.9, 72.7), (313.9, 90.5), (312.8, 90.5),
                         (312.8, 103.5), (313.9, 103.5), (313.9, 116.9), (312.8, 116.9), (312.8, 129.9),
                         (313.9, 129.9), (313.9, 137.7), (296.5, 137.7), (296.5, 81.5), (293.0, 81.5),
                         (293.0, 82.6), (284.6, 82.6)],
    'PHASE a': [(352.95, 70.3), (359.9, 70.3), (359.9, 69.2), (368.0, 69.2), (368.0, 79.9), (358.4, 79.9),
                (358.4, 79.1), (352.95, 79.1)],
    'PHASE b': [(352.95, 94.15), (358.4, 94.15), (358.4, 92.45), (368.0, 92.45), (368.0, 103.05), (358.4, 103.05),
                (358.4, 104.6), (356.2, 104.6), (356.2, 101.3), (352.95, 101.3)],
    'PHASE c': [(352.95, 121.9), (358.4, 121.9), (358.4, 120.2), (368.0, 120.2), (368.0, 130.8), (358.4, 130.8),
                (358.4, 129.0), (352.95, 129.0)],
}
SW_B = [(313.3, 91.06), (344.6, 91.06), (344.6, 94.15), (348.3, 94.15), (348.3, 101.25), (344.6, 101.25),
        (344.6, 103.31), (313.3, 103.31)]
# net, layer, start, end of tracks that are replaced
OLD = [
    ('/power/I_B', 'F', (349.3, 89.7), (349.5, 89.5)), ('/power/I_B', 'F', (349.325, 90.638), (349.3, 90.6)),
    ('/power/I_B', 'F', (349.3, 90.6), (349.3, 89.7)), ('/power/I_B', 'F', (349.5, 89.5), (363.5, 89.5)),
    ('/power/I_C', 'I2', (349.9, 113.5), (349.9, 97.9)), ('/power/I_C', 'I2', (349.9, 97.9), (351.5, 96.3)),
    ('/power/I_C', 'I2', (351.5, 96.3), (353.3, 96.3)), ('/power/I_C', 'I2', (353.3, 96.3), (357.8, 91.8)),
    ('/power/VSENSE_A', 'B', (357.7, 83.0), (357.7, 85.0)), ('/power/VSENSE_A', 'B', (357.7, 85.0), (352.41, 90.29)),
    ('/power/VSENSE_A', 'B', (352.41, 90.29), (352.41, 104.89)),
    ('+3.3VA', 'F', (351.7, 88.6), (351.7, 74.0)), ('+3.3VA', 'F', (351.8, 113.9), (351.8, 98.7)),
    ('+3.3VA', 'F', (353.3, 91.2), (353.3, 91.1)), ('+3.3VA', 'F', (353.3, 91.1), (352.875, 90.64)),
    ('+3.3VA', 'F', (353.7, 91.6), (353.3, 91.2)), ('+3.3VA', 'B', (351.7, 90.2), (351.7, 98.6)),
    ('+3.3VA', 'B', (351.7, 98.6), (351.8, 98.7)), ('+3.3VA', 'B', (351.7, 90.2), (351.7, 88.6)),
    (TH, 'F', (324.9, 85.9), (349.9, 85.9)), (TH, 'F', (349.9, 85.9), (351.0, 84.8)),
    (TH, 'F', (324.95, 85.86), (347.6, 85.86)), (TH, 'F', (324.55, 86.26), (324.95, 85.86)),
    (TH, 'F', (324.55, 87.435), (324.55, 86.26)), (TH, 'B', (351.0, 84.8), (352.7, 84.8)),
]
OLD_VIAS = [('+3.3VA', 351.7, 88.6), (TH, 351.0, 84.8), (TH, 352.7, 84.8)]
NEW = [
    ('/power/I_B', 'F', 0.2, [(349.325, 87.288), (349.325, 86.35), (349.525, 86.15), (356.1, 86.15), (358.0, 88.05),
                              (358.0, 89.1), (358.4, 89.5), (363.5, 89.5)]),
    ('/power/I_C', 'I2', 0.2, [(349.9, 113.5), (349.9, 94.0), (350.9, 93.0), (356.6, 93.0), (357.8, 91.8)]),
    ('/power/VSENSE_A', 'B', 0.2, [(357.7, 83.0), (357.7, 87.5), (352.41, 92.79), (352.41, 104.89)]),
    ('+3.3VA', 'F', 0.4, [(351.7, 83.9), (351.7, 74.0)]),
    ('+3.3VA', 'F', 0.4, [(351.8, 113.9), (351.8, 95.35)]),
    ('+3.3VA', 'F', 0.4, [(353.7, 91.6), (352.875, 90.775), (352.875, 87.288)]),
    ('+3.3VA', 'B', 0.4, [(351.7, 83.9), (351.7, 95.25), (351.8, 95.35)]),
    (TH, 'F', 0.2, [(324.9, 85.9), (347.2, 85.9), (348.3, 84.8), (352.7, 84.8)]),
]


def main():
    B = Board(PCB)
    tracks = list(B.b.GetTracks())
    lines = [t for t in tracks if t.GetClass() == 'PCB_TRACK']
    vias = [t for t in tracks if t.GetClass() == 'PCB_VIA']
    kill = [need([t for t in lines if t.GetNetname() == net and t.GetLayer() == L[ly]
                  and (at(t.GetStart(), *a) and at(t.GetEnd(), *c) or at(t.GetStart(), *c) and at(t.GetEnd(), *a))],
                 1, f'{net} {ly} {a} {c}')[0] for net, ly, a, c in OLD]
    kill += [need([t for t in vias if t.GetNetname() == n and at(t.GetPosition(), x, y)], 1, f'{n} via')[0]
             for n, x, y in OLD_VIAS]
    gone = {t.m_Uuid.AsString() for t in kill}

    # wiring that moves with the shunt
    def inside(p, x1, y1, x2, y2):
        return MM(x1) <= p.x <= MM(x2) and MM(y1) <= p.y <= MM(y2)

    def moves(t):
        n = t.GetNetname()
        if t.m_Uuid.AsString() in gone:
            return False
        a, c = t.GetStart(), t.GetEnd()
        if n == 'Net-(U302--)':
            return True
        if n == '/power/PHASE_B':
            return inside(a, 349, 94, 358, 103.5) and inside(c, 349, 94, 358, 103.5)
        if n == 'Net-(Q302-D)':
            return t.GetClass() == 'PCB_VIA' and inside(a, 342, 98, 344, 104)
        if n in ('GND', '+3.3VA'):
            return any(inside(a, *r) and inside(c, *r) for r in ((348.8, 89.9, 352.95, 98.9), (354.3, 90.5, 355.2, 90.7)))
        return False
    group = [t for t in tracks if moves(t)]
    need([t for t in group if t.GetClass() == 'PCB_VIA'], 21 + 12 + 4 + 2, 'vias at the shunt')
    old_gnd = need([t for t in vias if t.GetNetname() == 'GND' and at(t.GetPosition(), 353.5, 86.5)], 1, 'GND via')[0]
    zones = {n: need([z for z in B.b.Zones() if z.GetZoneName() == n], 1, f'zone {n}')[0] for n in ZONES}
    sw = need([z for z in B.b.Zones() if z.GetNetname() == 'Net-(Q302-D)'], 1, 'switch node B')[0]

    d = pcbnew.VECTOR2I(0, MM(DY))
    for t in group:
        t.Move(d)
    for ref in GROUP:
        B.fp(ref).Move(d)
    for ref, (x, y) in TERMINALS.items():
        B.place(ref, x, y)
    old_gnd.SetPosition(pcbnew.VECTOR2I(MM(354.0), MM(85.45)))
    for t in kill:
        B.b.Delete(t)
    for net, ly, w, pts in NEW:
        B.track(net, ly, pts, w, lock=False, chamfer=0)
    B.via('+3.3VA', 351.7, 83.9, lock=False)
    for z, pts in [(zones[n], p) for n, p in ZONES.items()] + [(sw, SW_B)]:
        ol = z.Outline()
        ol.RemoveAllContours()
        ol.NewOutline()
        for x, y in pts:
            ol.Append(MM(x), MM(y))
    for t in B.b.GetDrawings():
        if t.GetClass() == 'PCB_TEXT' and t.GetText() in TEXTS and t.GetLayer() == pcbnew.F_SilkS:
            x, y = TEXTS[t.GetText()]
            t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    for n in (2, 3, 4):
        for k in ('07', '09'):
            B.fp(f'C{n}{k}').SetField('Part#', ELCO)
    B.fill()
    with tempfile.TemporaryDirectory() as tmp:      # not in ROOT: saving would rewrite jacobi.kicad_pro
        out = os.path.join(tmp, 'out.kicad_pcb')
        B.save(out)
        shutil.copy(out, PCB)


if __name__ == '__main__':
    main()
