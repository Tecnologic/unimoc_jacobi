#!/usr/bin/env python3
"""Licence, repository and open source hardware gear on the silkscreen of both boards.

All on top on the logic board. The power board has no room there for the address: it goes to the bottom,
left of the aluminium block.

Run once after fix_dc_link.py. Only silkscreen graphics, no copper is touched.

    python3 scripts/layout/fix_licence.py
"""
import os
import shutil
import tempfile

import pcbnew
from fix_dc_link import RLIB
from fix_switch_nodes import PCB
from kl import MM

SYMBOLS = os.path.join(os.path.dirname(RLIB), 'Symbol.pretty')
GEARS = [(199.75 - 4.75, 124.6, 4.7), (343.35, 61.6, 3.7)]     # centre x, y, height
# text, left edge, centre y, height, width of a character, greatest text width
TEXTS = [('CERN-OHL-P-2.0', 198.2, 122.9, 1.0, 1.0, 14.6),
         ('github.com/Tecnologic/', 198.2, 124.55, 1.0, .75, 14.6),
         ('unimoc_jacobi', 198.2, 126.2, 1.0, .75, 14.6),
         ('CERN-OHL-P-2.0', 352.6, 134.5, 1.0, .63, 9.2)]
BOTTOM = [('github.com/', -1), ('Tecnologic/', 0), ('unimoc_jacobi', 1)]   # upright, with the line number
BX, BY, PITCH = 288.4, 90.4, 1.8


def main():
    b = pcbnew.LoadBoard(PCB)
    if any(d.GetClass() == 'PCB_TEXT' and d.GetText() == TEXTS[0][0] for d in b.GetDrawings()):
        raise SystemExit('already there')
    gear = pcbnew.FootprintLoad(SYMBOLS, 'OSHW-Symbol_6.7x6mm_SilkScreen')
    src = next(g for g in gear.GraphicalItems() if g.GetClass() == 'PCB_SHAPE' and g.GetLayer() == pcbnew.F_SilkS)
    line = src.GetPolyShape().Outline(0)
    pts = [(line.CPoint(i).x, line.CPoint(i).y) for i in range(line.PointCount())]
    xs, ys = zip(*pts)
    cx, cy, h = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(ys) - min(ys)
    for x, y, size in GEARS:
        k = MM(size) / h
        poly = pcbnew.SHAPE_POLY_SET()
        poly.NewOutline()
        for px, py in pts:
            poly.Append(int(MM(x) + (px - cx) * k), int(MM(y) + (py - cy) * k))
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_POLY)
        s.SetPolyShape(poly)
        s.SetFilled(True)
        s.SetWidth(0)
        s.SetLayer(pcbnew.F_SilkS)
        b.Add(s)
    for text, x, y, hgt, wid, most in TEXTS:
        t = pcbnew.PCB_TEXT(b)
        t.SetText(text)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(MM(wid), MM(hgt)))
        t.SetTextThickness(MM(.15))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
        t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        w = pcbnew.ToMM(t.GetBoundingBox().GetWidth())
        print(f'{text}: {w:.1f} mm wide')
        if w > most:
            raise SystemExit('too wide')
        b.Add(t)
    for text, n in BOTTOM:
        t = pcbnew.PCB_TEXT(b)
        t.SetText(text)
        t.SetLayer(pcbnew.B_SilkS)
        t.SetMirrored(True)
        t.SetTextSize(pcbnew.VECTOR2I(MM(1), MM(1)))
        t.SetTextThickness(MM(.15))
        t.SetTextAngleDegrees(90)
        t.SetPosition(pcbnew.VECTOR2I(MM(BX + n * PITCH), MM(BY)))
        b.Add(t)
    with tempfile.TemporaryDirectory() as tmp:      # not in ROOT: saving would rewrite jacobi.kicad_pro
        out = os.path.join(tmp, 'out.kicad_pcb')
        pcbnew.SaveBoard(out, b)
        shutil.copy(out, PCB)


if __name__ == '__main__':
    main()
