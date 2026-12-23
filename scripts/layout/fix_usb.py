#!/usr/bin/env python3
"""Move the USB socket J602 to the place its datasheet asks for, run once after fix_licence.py.

datasheets/ubs-c-connector.pdf: board edge 5.79 mm in front of the pegs, so the socket stands 0.49 mm over the edge.
It was 1.06 mm too far in. The tracks leave the pads straight, so they only get longer.

    python3 scripts/layout/fix_usb.py
"""
import os
import shutil
import tempfile

import pcbnew
from fix_switch_nodes import PCB
from kl import MM, Board

EDGE, PEG = 180.25, 5.79            # board edge (x), distance to the pegs
PAD_X = 188.545                     # where the tracks started


def main():
    B = Board(PCB)
    b, f = B.b, B.fp('J602')
    pegs = [p.GetPosition().x for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH]
    dx = MM(EDGE + PEG) - pegs[0]
    if abs(dx) < MM(.05):
        raise SystemExit('already moved')
    f.Move(pcbnew.VECTOR2I(dx, 0))
    # silkscreen: the line across the opening is off the board now, the two beside it end before the edge
    edge = MM(EDGE + .5)
    for g in list(f.GraphicalItems()):
        if g.GetLayer() != pcbnew.F_SilkS or g.GetClass() != 'PCB_SHAPE':
            continue
        s, e = g.GetStart(), g.GetEnd()
        if max(s.x, e.x) < edge:
            f.Delete(g)
        elif e.x < edge:
            g.SetEnd(pcbnew.VECTOR2I(edge, e.y))
        elif s.x < edge:
            g.SetStart(pcbnew.VECTOR2I(edge, s.y))
    n = 0
    names = {p.GetNetname() for p in f.Pads() if p.GetNumber() != 'SH'}
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA' or t.GetLayer() != pcbnew.F_Cu or t.GetNetname() not in names:
            continue
        for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            p = get()
            if abs(p.x - MM(PAD_X)) < 2000 and MM(119.5) < p.y < MM(127.5):
                put(pcbnew.VECTOR2I(p.x + dx, p.y))
                n += 1
    print(f'J602 moved by {pcbnew.ToMM(dx):.2f} mm, {n} track ends')
    B.fill()
    with tempfile.TemporaryDirectory() as tmp:      # not in ROOT: saving would rewrite jacobi.kicad_pro
        out = os.path.join(tmp, 'out.kicad_pcb')
        B.save(out)
        shutil.copy(out, PCB)


if __name__ == '__main__':
    main()
