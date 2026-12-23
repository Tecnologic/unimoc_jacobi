"""Turn the four-pin M3 terminals J105-J109 on the routed board (after rev 0.3).

    python3 scripts/layout/fix_terminals.py      (from the repository root, needs KiCad 10)

The terminals have four pins that stand out 1.5 mm below the board. The aluminium
block under the board (67 x 79.5 mm, right edge 32 mm from H106, so x = 292.55 to
359.55) must not touch them: the terminals are turned by 90 degrees and moved
outwards. The tracks and pours around them follow, and signal tracks that cut
the large pours (+BATT at J105, GNDPWR at J109, analog ground on Inner 1) move to
places where they do not.

This patch works on the routed board, because build.py would drop the wiring fixed
by hand in 53fe4d6. It stops without writing if something it wants to replace is
not there, so it cannot be applied twice.
"""
import os
import shutil
import tempfile

import pcbnew

from kl import Board, L, MM, rect

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PCB = os.path.join(ROOT, 'jacobi.kicad_pcb')
BLOCK = (292.55, 359.55)
PIN = 0.6                    # half of the 1.2 mm pin

TERMINALS = {'J105': (288.4, 77.4), 'J109': (288.4, 111.7),
             'J106': (364.1, 73.4), 'J107': (364.1, 97.75), 'J108': (364.1, 123.5)}

# net, layer, width, tracks to remove (layer, point, point), new polylines (layer, width, points)
REROUTE = [
    # J105: PWM_AL, PWM_AH and the +12P trunk pass between the two pin columns on Inner 1, where hardly any
    # ground current flows, so the +BATT pour on the bottom reaches all four pins
    ('/power/PWM_AL', [('B', (285.0, 92.1), (285.0, 72.0)), ('B', (285.0, 72.0), (292.95, 64.05))],
     [('B', 0.2, [(292.95, 64.05), (287.2, 69.8), (287.2, 70.6)]),
      ('I1', 0.2, [(287.2, 70.6), (287.2, 71.7), (287.55, 72.05), (287.55, 83.0), (287.1, 83.45), (287.1, 84.0)]),
      ('B', 0.2, [(287.1, 84.0), (285.0, 86.1), (285.0, 92.1)])]),
    ('/power/PWM_AH', [('B', (292.894, 64.601), (285.35, 72.145)), ('B', (285.35, 72.145), (285.35, 91.85))],
     [('B', 0.2, [(292.894, 64.601), (287.95, 69.545), (287.95, 71.2)]),
      ('I1', 0.2, [(287.95, 71.2), (287.95, 84.0)]),
      ('B', 0.2, [(287.95, 84.0), (285.35, 86.6), (285.35, 91.85)])]),
    ('+12P', [('F', (288.0, 70.5), (290.775, 70.5)), ('B', (288.0, 70.5), (288.0, 81.0)),
              ('B', (288.0, 81.0), (289.5, 82.5)), ('B', (289.5, 82.5), (294.5, 82.5)), ('B', (294.5, 82.5), (295.5, 83.5))],
     [('F', 1.0, [(289.0, 70.5), (290.775, 70.5)]),
      ('I1', 0.8, [(289.0, 70.5), (288.93, 70.57), (288.93, 83.5)]),
      ('B', 1.0, [(288.93, 83.5), (295.5, 83.5)])]),
    # J109: +12P, PWM_CL and PWM_CH between the two pin columns on the top; the bottom ground pour stays whole
    ('+12P', [('B', (291.5, 119.5), (293.9, 117.1)), ('B', (293.9, 117.1), (293.9, 108.1)),
              ('B', (293.9, 108.1), (292.0, 106.2)), ('F', (292.0, 106.2), (291.9, 106.1)),
              ('F', (291.9, 106.1), (291.9, 106.0)), ('F', (291.9, 106.0), (291.42, 104.54))],
     [('F', 0.6, [(291.2, 104.99), (288.93, 107.26)]),
      ('F', 0.8, [(288.93, 107.26), (288.93, 116.95)]),
      ('B', 1.0, [(288.93, 116.95), (291.48, 119.5), (291.5, 119.5)])]),
    ('/power/PWM_CL', [('F', (288.88, 104.54), (287.0, 106.42)), ('F', (287.0, 106.42), (287.0, 116.5)),
                       ('F', (287.0, 116.5), (288.15, 117.65)), ('F', (288.15, 117.65), (295.445, 117.65))],
     [('F', 0.2, [(288.88, 104.54), (288.58, 104.84), (288.58, 106.0), (288.0, 106.58), (288.0, 117.25),
                  (288.4, 117.65), (295.445, 117.65)])]),
    ('/power/PWM_CH', [('F', (286.34, 104.54), (286.34, 106.14)), ('F', (286.34, 106.14), (286.65, 106.45)),
                       ('F', (286.65, 106.45), (286.65, 116.65)), ('F', (286.65, 116.65), (288.0, 118.0)),
                       ('F', (288.0, 118.0), (295.3, 118.0))],
     [('F', 0.2, [(286.34, 104.54), (286.34, 105.6), (287.57, 106.83), (287.57, 117.46), (288.11, 118.0),
                  (295.3, 118.0)])]),
    # analog part: nothing left on Inner 1, the signals use the gap between the switch node and phase pours
    ('/power/I_A', [('I1', (364.8, 85.3), (363.3, 85.3)), ('I1', (363.3, 85.3), (349.7, 71.7)),
                    ('I1', (349.7, 71.7), (349.7, 65.6))],
     [('I2', 0.2, [(349.7, 65.6), (349.7, 80.0), (350.3, 80.6), (358.7, 80.6), (363.4, 85.3), (364.8, 85.3)])]),
    ('/power/I_C', [('I1', (349.8, 113.6), (361.0, 102.4)), ('I1', (361.0, 102.4), (361.0, 94.7)),
                    ('I1', (361.0, 94.7), (363.9, 91.8))],
     [('I2', 0.2, [(349.8, 113.6), (349.9, 113.5), (349.9, 97.9), (351.5, 96.3), (353.3, 96.3), (357.8, 91.8),
                   (363.9, 91.8)])]),
    ('/power/VSENSE_A', [('I1', (365.5, 103.3), (365.5, 90.8)), ('I1', (365.5, 90.8), (357.7, 83.0))],
     [('B', 0.2, [(357.7, 83.0), (357.7, 85.0), (352.41, 90.29), (352.41, 104.89), (353.42, 105.9), (362.9, 105.9),
                  (365.5, 103.3)])]),
    ('+3.3VA', [('I1', (351.8, 98.7), (351.7, 98.6)), ('I1', (351.7, 98.6), (351.7, 90.5))],
     [('B', 0.4, [(351.7, 90.2), (351.7, 98.6), (351.8, 98.7)])]),
]
# net, old position, new position, diameter, drill; old None = new via
VIAS = [('+12P', (288.0, 70.5), (289.0, 70.5), 0.8, 0.4),
        ('+12P', None, (288.93, 83.5), 0.8, 0.4),
        ('/power/PWM_AL', None, (287.2, 70.6), 0.6, 0.3),
        ('/power/PWM_AL', None, (287.1, 84.0), 0.6, 0.3),
        ('/power/PWM_AH', None, (287.95, 71.2), 0.6, 0.3),
        ('/power/PWM_AH', None, (287.95, 84.0), 0.6, 0.3),
        ('+12P', (292.0, 106.2), (288.93, 116.95), 0.8, 0.4)]
ZONES = {
    '+BATT terminal F': rect(284.6, 72.2, 302.6, 84.3),
    '+BATT terminal B': [(284.6, 72.2), (293.0, 72.2), (293.0, 72.7), (313.9, 72.7), (313.9, 81.5), (293.0, 81.5),
                         (293.0, 82.6), (284.6, 82.6)],
    'PHASE a': [(352.95, 70.3), (359.9, 70.3), (359.9, 68.1), (368.0, 68.1), (368.0, 79.1), (352.95, 79.1)],
    'PHASE b': [(352.95, 97.5), (358.4, 97.5), (358.4, 92.45), (368.0, 92.45), (368.0, 103.05), (358.4, 103.05),
                (358.4, 104.6), (352.95, 104.6)],
    'PHASE c': [(352.95, 121.9), (358.4, 121.9), (358.4, 119.2), (359.6, 119.2), (359.6, 118.2), (368.0, 118.2),
                (368.0, 128.8), (358.4, 128.8), (358.4, 129.0), (352.95, 129.0)],
}
TEXTS = {'J106 PHASE A': (None, 66.95, None), 'J109 GND': (293.6, 111.7, 90)}   # x, y, angle; None = keep

# outline of the footprint: silkscreen clear of the pads, courtyard = body + 0.25 mm (J107 sits between two
# connectors; the pads stand out of the courtyard by 0.45 mm and are covered by the copper clearance)
SILK = [((-0.9, -4.4), (0.9, -4.4)), ((-0.9, 4.4), (0.9, 4.4)), ((-3.95, -2.2), (-3.95, 2.2)), ((3.95, -2.2), (3.95, 2.2))]
COURTYARD = (4.1, 4.55)


def vec(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


def near(p, q):
    return abs(p.x / 1e6 - q[0]) < 0.002 and abs(p.y / 1e6 - q[1]) < 0.002


def outline(f):
    """Same silkscreen and courtyard as in footprints/jacobi.pretty."""
    for g in list(f.GraphicalItems()):
        if g.GetClass() == 'PCB_SHAPE' and g.GetLayer() in (pcbnew.F_SilkS, pcbnew.F_CrtYd):
            f.Delete(g)
    o = f.GetPosition()

    def shape(kind, a, c, layer, w):
        s = pcbnew.PCB_SHAPE(f)
        s.SetShape(kind)
        s.SetStart(o + vec(*a))
        s.SetEnd(o + vec(*c))
        s.SetLayer(layer)
        s.SetWidth(MM(w))
        f.Add(s)
    for a, c in SILK:
        shape(pcbnew.SHAPE_T_SEGMENT, a, c, pcbnew.F_SilkS, 0.12)
    x, y = COURTYARD
    shape(pcbnew.SHAPE_T_RECTANGLE, (-x, -y), (x, y), pcbnew.F_CrtYd, 0.05)


def one(hits, what):
    if len(hits) != 1:
        raise SystemExit(f'{what}: {len(hits)} found, nothing written')
    return hits[0]


def main():
    B = Board(PCB)
    tracks = list(B.b.GetTracks())
    kill = [one([t for t in tracks if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == net and t.GetLayer() == L[ly]
                 and ((near(t.GetStart(), a) and near(t.GetEnd(), c)) or (near(t.GetStart(), c) and near(t.GetEnd(), a)))],
                f'{net} {ly} {a} -> {c}')
            for net, old, _ in REROUTE for ly, a, c in old]
    vias = [(one([t for t in tracks if t.GetClass() == 'PCB_VIA' and t.GetNetname() == net and near(t.GetPosition(), a)],
                 f'{net} via {a}'), c) for net, a, c, _, _ in VIAS if a]
    zones = {n: one([z for z in B.b.Zones() if z.GetZoneName() == n], f'zone {n}') for n in ZONES}
    texts = {s: one([d for d in B.b.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetText() == s
                     and d.GetLayer() == pcbnew.F_SilkS], f'text {s}') for s in TEXTS}

    for ref, (x, y) in TERMINALS.items():
        f = B.place(ref, x, y, 0)
        outline(f)
        for p in f.Pads():
            px = p.GetPosition().x / 1e6
            gap = max(BLOCK[0] - px, px - BLOCK[1]) - PIN
            if gap < 1.0:
                raise SystemExit(f'{ref}: pin only {gap:.2f} mm from the cooling block, nothing written')
    i = 0
    for net, old, new in REROUTE:
        lock = kill[i].IsLocked()
        i += len(old)
        for ly, w, pts in new:
            B.track(net, ly, pts, w, lock=lock, chamfer=0)
    for t in kill:
        B.b.Delete(t)
    for v, (x, y) in vias:
        v.SetPosition(vec(x, y))
    for net, a, c, d, drill in VIAS:
        if a is None:
            B.via(net, c[0], c[1], d, drill)
    for n, pts in ZONES.items():
        ol = zones[n].Outline()
        ol.RemoveAllContours()
        ol.NewOutline()
        for x, y in pts:
            ol.Append(MM(x), MM(y))
    for s, (x, y, ang) in TEXTS.items():
        p = texts[s].GetPosition()
        texts[s].SetPosition(pcbnew.VECTOR2I(p.x if x is None else MM(x), MM(y)))
        if ang is not None:
            texts[s].SetTextAngleDegrees(ang)
    B.fill()
    with tempfile.TemporaryDirectory() as tmp:      # not in ROOT: saving would rewrite jacobi.kicad_pro
        out = os.path.join(tmp, 'out.kicad_pcb')
        B.save(out)
        shutil.copy(out, PCB)


if __name__ == '__main__':
    main()
