"""Draw an assembly plan (Bestueckungsplan) for each board, one A4 page per board.

    python3 scripts/layout/assembly.py      (from the repository root, needs KiCad 10)

Output: production/assembly/jacobi_<board>_bestueckung.pdf and both pages in
production/assembly/jacobi_bestueckung.pdf. Each page shows the board from the
top with every part body, its pads (pad 1 of polarised parts in red) and its
reference, parts on the bottom side dashed, and below a parts list to tick off.
"""
import collections
import datetime
import math
import os
import re
import sys

import cairo
import pcbnew

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'production', 'assembly')
SPLIT_X = pcbnew.FromMM(274.0)       # logic board left, power board right
MM = 72 / 25.4
PAGE_W, PAGE_H, MARGIN = 210.0, 297.0, 8.0

# fill colours per reference prefix
COLOURS = {
    'R': (0.99, 0.93, 0.74), 'TH': (0.99, 0.93, 0.74), 'FB': (0.86, 0.86, 0.86),
    'C': (0.80, 0.90, 0.99), 'L': (0.86, 0.80, 0.97), 'D': (0.99, 0.84, 0.80),
    'U': (0.80, 0.95, 0.82), 'Q': (0.80, 0.95, 0.82), 'X': (0.80, 0.95, 0.82),
    'J': (0.92, 0.92, 0.92), 'P': (0.92, 0.92, 0.92), 'JP': (0.92, 0.92, 0.92),
}
LEGEND = [('R', 'Widerstand'), ('C', 'Kondensator'), ('L', 'Induktivität'), ('D', 'Diode / LED'),
          ('U', 'IC / Transistor / Quarz'), ('J', 'Stecker / Sonstiges')]
POLAR = ('D', 'U', 'Q', 'X', 'J', 'P')
ORDER = ['U', 'Q', 'X', 'D', 'L', 'FB', 'C', 'R', 'TH', 'J', 'P', 'JP']


def mm(v):
    return v / 1e6


def prefix(ref):
    return re.match(r'[A-Z]+', ref).group(0)


def not_assembled(f):
    """Mounting holes, net ties and the housing outline are not parts to place."""
    return (f.GetAttributes() & pcbnew.FP_EXCLUDE_FROM_BOM) or prefix(f.GetReference()) in ('H', 'N')


def package(fpname):
    n = re.sub(r'_\d+Metric.*', '', fpname)
    n = re.sub(r'^(R|C|L|LED|D)_', '', n)
    n = n.replace('_HandSoldering', '').replace('_ThermalVias-1', '')
    n = n.replace('Oscillator_SMD_Abracon_', '').replace('USB_C_Receptacle_', 'USB-C ')
    n = n.replace('R_Shunt_Yezhan_', '').replace('_Kelvin', '').replace('Terminal_M3_XFCN_', 'M3 ')
    n = re.sub(r'_P\d.*', '', n) if n.startswith(('JST', 'Pin', 'SolderJumper', 'SOIC', 'TSSOP', 'MSOP', 'LQFP')) else n
    n = re.sub(r'^([A-Z]+-\d+)_[\d.]+x[\d.]+mm', r'\1', n)
    n = re.sub(r'S\dB-PH-K_', '', n).replace('Taiyo-Yuden_', '').replace('ASE-4Pin_', 'ASE ')
    n = re.sub(r'USB-C .*', 'USB-C', n).replace('PinHeader', 'Stiftl.').replace('PinSocket', 'Buchsenl.')
    n = n.replace('SolderJumper-2', 'Lötbrücke').replace('Shunt ', '')
    return n.replace('_', ' ')


class Board:
    def __init__(self, board, power):
        self.fps = []
        for f in board.GetFootprints():
            xs = [p.GetPosition().x for p in f.Pads()] or [f.GetPosition().x]
            if (sum(xs) // len(xs) >= SPLIT_X) == power:
                self.fps.append(f)
        self.edges = [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts
                      and (d.GetBoundingBox().GetCenter().x >= SPLIT_X) == power]
        boxes = [d.GetBoundingBox() for d in self.edges]
        self.x0, self.y0 = mm(min(b.GetLeft() for b in boxes)), mm(min(b.GetTop() for b in boxes))
        self.w = mm(max(b.GetRight() for b in boxes)) - self.x0
        self.h = mm(max(b.GetBottom() for b in boxes)) - self.y0


def path_shape(ctx, s):
    """Add one PCB_SHAPE as a path (board coordinates in mm)."""
    t = s.GetShape()
    if t == pcbnew.SHAPE_T_SEGMENT:
        ctx.move_to(mm(s.GetStart().x), mm(s.GetStart().y))
        ctx.line_to(mm(s.GetEnd().x), mm(s.GetEnd().y))
    elif t == pcbnew.SHAPE_T_RECTANGLE:
        pts = s.GetRectCorners()
        ctx.move_to(mm(pts[0].x), mm(pts[0].y))
        for p in list(pts)[1:]:
            ctx.line_to(mm(p.x), mm(p.y))
        ctx.close_path()
    elif t == pcbnew.SHAPE_T_CIRCLE:
        ctx.new_sub_path()
        ctx.arc(mm(s.GetCenter().x), mm(s.GetCenter().y), mm(s.GetRadius()), 0, 2 * math.pi)
    elif t == pcbnew.SHAPE_T_ARC:
        c = s.GetCenter()
        cx, cy, r = mm(c.x), mm(c.y), mm(s.GetRadius())
        ang = [math.atan2(mm(p.y) - cy, mm(p.x) - cx) for p in (s.GetStart(), s.GetArcMid(), s.GetEnd())]
        a0, am, a1 = ang
        cw = (am - a0) % (2 * math.pi) < (a1 - a0) % (2 * math.pi)
        ctx.new_sub_path()
        (ctx.arc if cw else ctx.arc_negative)(cx, cy, r, a0, a1)
    elif t == pcbnew.SHAPE_T_POLY:
        path_polyset(ctx, s.GetPolyShape())


def path_polyset(ctx, ps):
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        for k in range(o.PointCount()):
            p = o.CPoint(k)
            (ctx.line_to if k else ctx.move_to)(mm(p.x), mm(p.y))
        ctx.close_path()


def body_box(f, fab):
    """Bounding box of the part body: fab outline, else courtyard, else pads."""
    for layer in (fab, pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd):
        items = [i for i in f.GraphicalItems() if i.GetLayer() == layer and i.GetClass() == 'PCB_SHAPE']
        if items:
            boxes = [i.GetBoundingBox() for i in items]
            break
    else:
        boxes = [p.GetBoundingBox() for p in f.Pads()]
    x0, y0 = mm(min(b.GetLeft() for b in boxes)), mm(min(b.GetTop() for b in boxes))
    x1, y1 = mm(max(b.GetRight() for b in boxes)), mm(max(b.GetBottom() for b in boxes))
    return x0, y0, x1, y1


def draw_text(ctx, text, x, y, size, rot=False, colour=(0, 0, 0), halo=True, bold=True):
    ctx.save()
    ctx.select_font_face('DejaVu Sans', cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    e = ctx.text_extents(text)
    ctx.translate(x, y)
    if rot:
        ctx.rotate(-math.pi / 2)
    ctx.move_to(-e.x_advance / 2, size * 0.36)
    ctx.text_path(text)
    if halo:
        ctx.set_source_rgba(1, 1, 1, 0.85)
        ctx.set_line_width(size * 0.22)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
    ctx.set_source_rgb(*colour)
    ctx.fill()
    ctx.restore()


def text_width(ctx, text, size, bold=True):
    ctx.select_font_face('DejaVu Sans', cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    return ctx.text_extents(text).x_advance


def draw_board(ctx, brd, scale):
    """Draw the board with ctx already translated to its top left corner on the page."""
    ctx.save()
    ctx.scale(scale, scale)
    ctx.translate(-brd.x0, -brd.y0)
    lw = 1 / scale                                   # 1 mm on paper -> board units
    # board outline
    ctx.set_source_rgb(0.97, 0.98, 0.95)
    for d in brd.edges:
        path_shape(ctx, d)
    ctx.set_source_rgb(0, 0, 0)
    ctx.set_line_width(0.35 * lw)
    ctx.stroke()

    labels = []
    for bottom in (True, False):                     # bottom side first, top side over it
        for f in brd.fps:
            if f.IsFlipped() != bottom:
                continue
            ref = f.GetReference()
            fab = pcbnew.B_Fab if bottom else pcbnew.F_Fab
            skip = not_assembled(f)
            pre = prefix(ref)
            body = body_box(f, fab)
            if not skip:
                fill = COLOURS.get(pre, (0.92, 0.92, 0.92))
                ctx.rectangle(body[0], body[1], body[2] - body[0], body[3] - body[1])
                ctx.set_source_rgba(*fill, 0.35 if bottom else 0.9)
                ctx.fill()
            # pads
            layer = pcbnew.B_Cu if bottom else pcbnew.F_Cu
            polar = pre in POLAR and not skip and len({p.GetNumber() for p in f.Pads()}) > 1
            pin1 = []
            for p in f.Pads():
                if not p.IsOnLayer(layer) and not p.IsOnLayer(pcbnew.F_Cu):
                    continue
                path_polyset(ctx, p.GetEffectivePolygon(layer if p.IsOnLayer(layer) else pcbnew.F_Cu))
                first = polar and p.GetNumber() in ('1', 'A1')
                if skip:
                    ctx.set_source_rgb(0.85, 0.85, 0.85)
                elif first:
                    ctx.set_source_rgb(0.85, 0.05, 0.05)
                    pin1.append(p.GetPosition())
                else:
                    ctx.set_source_rgba(0.55, 0.55, 0.55, 0.5 if bottom else 1)
                ctx.fill()
            # fab outline
            for i in f.GraphicalItems():
                if i.GetLayer() == fab and i.GetClass() == 'PCB_SHAPE':
                    path_shape(ctx, i)
            ctx.set_source_rgb(*((0.1, 0.25, 0.75) if bottom else (0, 0, 0)))
            ctx.set_line_width((0.18 if bottom else 0.22) * lw)
            if bottom:
                ctx.set_dash([1.0 * lw, 0.7 * lw])
            ctx.stroke()
            ctx.set_dash([])
            for c in pin1[:1]:                       # a dot so pin 1 shows on fine pitch parts too
                ctx.new_sub_path()
                ctx.arc(mm(c.x), mm(c.y), 0.55 * lw, 0, 2 * math.pi)
                ctx.set_source_rgb(0.85, 0.05, 0.05)
                ctx.fill_preserve()
                ctx.set_source_rgb(1, 1, 1)
                ctx.set_line_width(0.12 * lw)
                ctx.stroke()
            if not skip:
                labels.append((f, body, bottom))
    ctx.restore()

    # labels in page units, so the font size is in mm on paper
    for f, body, bottom in labels:
        ref = f.GetReference()
        text = ref + (' (unten)' if bottom else '')
        bw, bh = (body[2] - body[0]) * scale, (body[3] - body[1]) * scale
        cx = ((body[0] + body[2]) / 2 - brd.x0) * scale
        cy = ((body[1] + body[3]) / 2 - brd.y0) * scale
        rot = bh > bw * 1.15
        long_, short = (bh, bw) if rot else (bw, bh)
        size = min(short * 0.62, 2.6)
        size = min(size, long_ * 0.92 / max(text_width(ctx, text, 1.0), 1e-3))
        size = max(size, 1.5)
        value = f.GetValue()
        two = short > 2 * size * 1.25 + 0.6 and not bottom
        vsize = min(size * 0.8, long_ * 0.9 / max(text_width(ctx, value, 1.0, False), 1e-3))
        colour = (0.1, 0.25, 0.75) if bottom else (0, 0, 0)
        if two and vsize >= 1.0:
            off = size * 0.62
            dx, dy = (-off, 0) if rot else (0, -off)
            draw_text(ctx, text, cx + dx, cy + dy, size, rot, colour)
            draw_text(ctx, value, cx - dx, cy - dy, vsize, rot, (0.25, 0.25, 0.25), bold=False)
        else:
            draw_text(ctx, text, cx, cy, size, rot, colour)


def bom(brd):
    g = collections.defaultdict(list)
    for f in brd.fps:
        if not_assembled(f):
            continue
        key = (f.GetValue(), package(f.GetFPID().GetLibItemName().wx_str()), f.IsFlipped())
        g[key].append(f.GetReference())

    def natural(r):
        return (ORDER.index(prefix(r)) if prefix(r) in ORDER else 99, int(re.sub(r'\D', '', r) or 0))

    rows = [(sorted(refs, key=natural), val, pkg, bot) for (val, pkg, bot), refs in g.items()]
    rows.sort(key=lambda r: (natural(r[0][0])[0], r[2], r[1]))
    return rows


def balance(heights, cols):
    """Smallest column height that fits the rows, filled in order, into cols columns."""
    def fits(limit):
        n, y = 1, 0
        for h in heights:
            if y + h > limit + 0.01:
                n, y = n + 1, 0
            y += h
        return n <= cols
    lo, hi = max(heights), sum(heights)
    while hi - lo > 0.05:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if fits(mid) else (mid, hi)
    return hi


def wrap(ctx, words, width, size):
    lines, cur = [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if cur and text_width(ctx, t, size, False) > width:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + [cur]


def page(ctx, brd, title, subtitle, rev):
    ctx.save()
    ctx.scale(MM, MM)
    # header
    draw_text_left(ctx, title, MARGIN, MARGIN + 4.5, 6.0, bold=True)
    draw_text_left(ctx, subtitle, MARGIN, MARGIN + 9.8, 3.0)
    right = f'Jacobi {rev}   {datetime.date.today().isoformat()}'
    draw_text_right(ctx, right, PAGE_W - MARGIN, MARGIN + 4.5, 3.0)
    n_parts = sum(len(r[0]) for r in bom(brd))
    draw_text_right(ctx, f'{n_parts} Teile, {len(bom(brd))} Positionen', PAGE_W - MARGIN, MARGIN + 9.8, 3.0)
    ctx.set_line_width(0.3)
    ctx.move_to(MARGIN, MARGIN + 12.5)
    ctx.line_to(PAGE_W - MARGIN, MARGIN + 12.5)
    ctx.stroke()

    # parts list layout first, the board takes the rest of the page
    rows = bom(brd)
    fs, lh = 2.25, 2.7
    legend_h = 8.5
    top = MARGIN + 15
    avail_w = PAGE_W - 2 * MARGIN
    best = None
    for cols, widths in ((2, [3.4, 6, 23, 19]), (3, [3.2, 5.2, 19, 12.5])):   # tick, qty, value, package
        col_w = (avail_w - 4 * (cols - 1)) / cols
        ref_w = col_w - sum(widths) - 1
        cells = [(refs, val, pkg, bot, wrap(ctx, refs, ref_w, fs)) for refs, val, pkg, bot in rows]
        per_col = balance([len(c[4]) * lh + 0.5 for c in cells], cols) + lh + 2.4
        avail_h = PAGE_H - MARGIN - legend_h - per_col - 4.5 - top - 6
        scale = min(avail_w / brd.w, avail_h / brd.h)
        if best is None or scale > best[0] + 0.01:
            best = (scale, cols, widths, col_w, ref_w, cells, per_col)
    scale, cols, widths, col_w, ref_w, cells, per_col = best
    bom_top = top + brd.h * scale + 9
    ox = MARGIN + (avail_w - brd.w * scale) / 2
    ctx.save()
    ctx.translate(ox, top)
    draw_board(ctx, brd, scale)
    ctx.restore()
    draw_text_right(ctx, f'Ansicht von oben, Maßstab {scale:.2f}:1', PAGE_W - MARGIN, top + brd.h * scale + 3.2, 2.4,
                    bold=False)

    # parts list
    y0 = bom_top
    draw_text_left(ctx, 'Stückliste', MARGIN, y0, 3.4, bold=True)
    y0 += 2.0
    col, y = 0, y0 + lh
    heads = ['', 'Stk', 'Wert', 'Bauform', 'Bauteile']

    def header(x, y):
        xx = x
        for w, h in zip(widths + [ref_w], heads):
            draw_text_left(ctx, h, xx, y, fs, bold=True)
            xx += w
        ctx.set_line_width(0.2)
        ctx.move_to(x, y + 0.9)
        ctx.line_to(x + col_w, y + 0.9)
        ctx.stroke()

    x = MARGIN
    header(x, y)
    y += lh + 0.4
    limit = y0 + per_col
    for i, (refs, val, pkg, bot, lines) in enumerate(cells):
        h = len(lines) * lh + 0.5
        if y - lh + h > limit + 0.01 and col < cols - 1:
            col += 1
            x = MARGIN + col * (col_w + 4)
            y = y0 + lh
            header(x, y)
            y += lh + 0.4
        if i % 2:
            ctx.set_source_rgb(0.94, 0.95, 0.97)
            ctx.rectangle(x, y - lh + 0.55, col_w, h)
            ctx.fill()
        ctx.set_source_rgb(0, 0, 0)
        ctx.set_line_width(0.18)
        ctx.rectangle(x + 0.3, y - fs * 0.75, fs * 0.85, fs * 0.85)
        ctx.stroke()
        xx = x + widths[0]
        sw = COLOURS.get(prefix(refs[0]), (0.92, 0.92, 0.92))
        draw_text_left(ctx, str(len(refs)), xx, y, fs, bold=True)
        xx += widths[1]
        draw_text_left(ctx, fit(ctx, val, widths[2] - 0.8, fs), xx, y, fs, bold=True)
        xx += widths[2]
        pk = pkg + (' unten' if bot else '')
        draw_text_left(ctx, fit(ctx, pk, widths[3] - 0.8, fs), xx, y, fs,
                       colour=(0.1, 0.25, 0.75) if bot else (0, 0, 0))
        xx += widths[3]
        ctx.set_source_rgb(*sw)
        ctx.rectangle(xx - 0.9, y - lh + 0.9, 0.6, h - 0.8)
        ctx.fill()
        for k, ln in enumerate(lines):
            draw_text_left(ctx, ln, xx, y + k * lh, fs)
        y += h

    # legend
    ly = PAGE_H - MARGIN - 1.5
    lx = MARGIN
    for pre, name in LEGEND:
        ctx.set_source_rgb(*COLOURS[pre])
        ctx.rectangle(lx, ly - 2.2, 3.2, 2.6)
        ctx.fill_preserve()
        ctx.set_source_rgb(0, 0, 0)
        ctx.set_line_width(0.15)
        ctx.stroke()
        draw_text_left(ctx, name, lx + 4.2, ly, 2.3)
        lx += 5.5 + text_width(ctx, name, 2.3, False) + 3
    ly -= 3.6
    ctx.set_source_rgb(0.85, 0.05, 0.05)
    ctx.rectangle(MARGIN, ly - 2.2, 3.2, 2.6)
    ctx.fill()
    t = 'Pin 1 / Anode-Kathode: Pad 1 rot (bei Dioden ist Pad 1 die Kathode)'
    draw_text_left(ctx, t, MARGIN + 4.2, ly, 2.3)
    lx = MARGIN + 4.2 + text_width(ctx, t, 2.3, False) + 6
    ctx.set_source_rgb(0.1, 0.25, 0.75)
    ctx.set_line_width(0.25)
    ctx.set_dash([1.0, 0.7])
    ctx.rectangle(lx, ly - 2.2, 3.2, 2.6)
    ctx.stroke()
    ctx.set_dash([])
    draw_text_left(ctx, 'gestrichelt / blau: Bauteil auf der Unterseite', lx + 4.2, ly, 2.3)
    ctx.restore()


def fit(ctx, text, width, size):
    while text and text_width(ctx, text, size) > width:
        text = text[:-2] + '…'
        if len(text) <= 2:
            break
    return text


def draw_text_left(ctx, text, x, y, size, bold=False, colour=(0, 0, 0)):
    ctx.select_font_face('DejaVu Sans', cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    ctx.set_source_rgb(*colour)
    ctx.move_to(x, y)
    ctx.show_text(text)


def draw_text_right(ctx, text, x, y, size, bold=False):
    draw_text_left(ctx, text, x - text_width(ctx, text, size, bold), y, size, bold)


def main():
    board = pcbnew.LoadBoard(os.path.join(ROOT, 'jacobi.kicad_pcb'))
    rev = board.GetTitleBlock().GetRevision() or ''
    os.makedirs(OUT, exist_ok=True)
    boards = [('logic', 'Bestückungsplan Logikplatine', 'STM32H743, Versorgung, CAN, USB, Hall/Temp-Eingänge', False),
              ('power', 'Bestückungsplan Leistungsplatine', 'B6-Brücke, Gatetreiber, Strommessung, Anschlüsse', True)]
    both = cairo.PDFSurface(os.path.join(OUT, 'jacobi_bestueckung.pdf'), PAGE_W * MM, PAGE_H * MM)
    bctx = cairo.Context(both)
    for name, title, sub, power in boards:
        brd = Board(board, power)
        path = os.path.join(OUT, f'jacobi_{name}_bestueckung.pdf')
        s = cairo.PDFSurface(path, PAGE_W * MM, PAGE_H * MM)
        ctx = cairo.Context(s)
        page(ctx, brd, title, sub, rev)
        s.finish()
        page(bctx, brd, title, sub, rev)
        bctx.show_page()
        print(path)
    both.finish()


if __name__ == '__main__':
    sys.exit(main())
