"""3D models (STEP) for the parts in footprints/jacobi.pretty that have no KiCad library model.

Run: python3 scripts/3d/models.py [function ...]   (needs cadquery and ezdxf; no name = all models)
Output: 3dmodels/jacobi.3dshapes/*.step

KiCad model frame: origin = footprint origin, Z = 0 on the board top, mm,
+Y of the model = -Y of the footprint (KiCad flips Y between the 2D and 3D view).
Every dimension below comes from the datasheet named in the function.
"""
import sys
from pathlib import Path
import cadquery as cq

OUT = Path(__file__).resolve().parents[2] / '3dmodels' / 'jacobi.3dshapes'

TIN = cq.Color(0.82, 0.82, 0.80)
COPPER = cq.Color(0.80, 0.50, 0.25)
MOLD = cq.Color(0.10, 0.10, 0.10)
ALLOY = cq.Color(0.45, 0.42, 0.38)
STEEL = cq.Color(0.60, 0.62, 0.65)
FERRITE = cq.Color(0.28, 0.28, 0.30)
CERAMIC = cq.Color(0.35, 0.28, 0.20)
GOLD = cq.Color(0.85, 0.68, 0.30)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def save(asm, name):
    OUT.mkdir(parents=True, exist_ok=True)
    asm.export(str(OUT / f'{name}.step'))
    print('wrote', OUT / f'{name}.step')


def terminal_m3():
    """XFCN TT34086077-0910, datasheets/screw_terminal_m3.pdf.

    U-shaped strip 1.2 mm thick. Front view: 8.6 mm outside, 9.1 mm from top to the
    pin tips, top 2.7 mm thick with the riveted washer, M3-6H. Side view: flank 7.7 mm
    wide, 6 mm high at the outer edges (seating plane), 5.1 mm between the pins,
    two pins 1.2 mm wide on 5 mm. Footprint: flanks along footprint Y at +-3.7 mm,
    pins at X +-2.5 mm.
    """
    t, w, d, h = 1.2, 7.7, 8.6, 6.0            # strip, flank width (X), outside depth (Y), height
    tip = 9.1 - h                               # pin length below the seating plane
    strip = None
    for s in (-1, 1):                           # flanks
        y0 = s * d / 2 - (t if s > 0 else 0)
        f = box(-w / 2, w / 2, y0, y0 + t, 0, h)
        f = f.cut(box(-2.5 + 0.6, 2.5 - 0.6, y0 - 1, y0 + t + 1, 0, h - 5.1))   # gap between the pins
        for px in (-2.5, 2.5):                  # pins with round tips
            pin = box(px - 0.6, px + 0.6, y0, y0 + t, -tip + 0.6, 0.01)
            pin = pin.union(cq.Workplane('XZ').center(px, -tip + 0.6).circle(0.6).extrude(-t).translate((0, y0, 0)))
            f = f.union(pin)
        strip = f if strip is None else strip.union(f)
    top = box(-w / 2, w / 2, -d / 2, d / 2, h - t, h)
    strip = strip.union(top)
    strip = strip.edges('|X and >Z').fillet(1.5)                # outer bends
    washer = box(-2.5, 2.5, -d / 2 + t, d / 2 - t, h - 2.7, h - t)
    hole = cq.Workplane('XY').circle(1.25).extrude(10).translate((0, 0, -1))   # M3 core
    strip, washer = strip.cut(hole), washer.cut(hole)
    asm = cq.Assembly(name='TT34086077-0910')
    asm.add(strip, name='strip', color=TIN)
    asm.add(washer, name='washer', color=STEEL)
    save(asm, 'Terminal_M3_XFCN_TT34086077-0910')


def shunt_3920():
    """Yezhan DSLR-M/K-5 (3920), Yezhan DSLR datasheet (LCSC): W 10.0, A 2.2
    (terminal), C 5.1 (width), H 0.5 mm. Flat alloy strip, copper terminals at both ends.
    The height of the alloy element is not given separately; H is used for the whole part.
    """
    L, A, C, H = 10.0, 2.2, 5.1, 0.5
    asm = cq.Assembly(name='DSLR-5_3920')
    for s in (-1, 1):
        x0 = s * L / 2 if s < 0 else L / 2 - A
        asm.add(box(x0, x0 + A, -C / 2, C / 2, 0, H), name=f'term{s}', color=TIN)
    asm.add(box(-L / 2 + A, L / 2 - A, -C / 2, C / 2, 0, H), name='element', color=ALLOY)
    save(asm, 'R_Shunt_Yezhan_DSLR-5_3920')


def dfn5x6_ncep6080ag():
    """NCE NCEP6080AG, DFN5X6-8L, datasheets/NCEP6080AG.pdf page 6 (nominal values):
    D 5.02 (along the pin rows), E 6.05, A 0.95, A3 0.254, b 0.40, e 1.27, L 0.635,
    k 1.29, D1 4.01. Placed on footprint jacobi:LFPAK56_ThermalVias-1: pins 1-4
    (S, S, S, G) at footprint X -2.835, Y -1.905 ... +1.905, drain to +X.
    """
    D, E, A, A3, b, e, L, k, D1 = 5.02, 6.05, 0.95, 0.254, 0.40, 1.27, 0.635, 1.29, 4.01
    xs = -E / 2
    metal = None
    for i in range(4):                          # pin 1 at footprint Y -1.905 = model Y +1.905
        y = 1.5 * e - i * e
        p = box(xs, xs + L, y - b / 2, y + b / 2, 0, A3)
        metal = p if metal is None else metal.union(p)
    metal = metal.union(box(xs + L + k, E / 2, -D1 / 2, D1 / 2, 0, A3))     # drain pad and tabs
    mold = box(-E / 2, E / 2, -D / 2, D / 2, 0, A).cut(metal)
    mold = mold.cut(cq.Workplane('XY').circle(0.3).extrude(0.1).translate((xs + 0.7, 1.5 * e, A - 0.05)))  # pin 1 dot
    asm = cq.Assembly(name='NCEP6080AG')
    asm.add(mold, name='mold', color=MOLD)
    asm.add(metal, name='leadframe', color=TIN)
    save(asm, 'DFN5x6-8L_NCEP6080AG')


def usb_c_hro():
    """HRO TYPE-C-31-M-12, datasheets/ubs-c-connector.pdf (J602).

    Shell 8.94 x 3.16 (opening 8.34 x 2.56), top at 3.26, 7.35 long, contacts 0.40 longer.
    16 contacts 0.20 wide, legs 8.64 apart at 2.60 and 6.77 from the front, 0.80 and 1.10
    wide, 1.01 below the board top, pegs d 0.50, 5.78 apart at 6.28 from the front.
    Front at footprint Y +3.65 (leg holes at +1.05 and -3.13). Not dimensioned, taken from
    the picture: tongue 6.7 wide, 4.5 long, depth of the opening 6.2, pegs 0.6 long.
    """
    front, top = -3.65, 3.26
    zc = top - 3.16 / 2

    def slot(w, h, y0, y1):                     # rounded profile along Y
        return cq.Workplane('XZ', origin=(0, y0, zc)).slot2D(w, h).extrude(-(y1 - y0))
    shell = slot(8.94, 3.16, front, front + 7.35).cut(slot(8.34, 2.56, front - 1, front + 6.2))
    for s in (-1, 1):
        for d, w in ((2.60, 0.80), (6.77, 1.10)):
            y = front + d
            shell = shell.union(box(s * 4.32 - 0.15, s * 4.32 + 0.15, y - w / 2, y + w / 2, -1.01, zc))
    tongue = box(-3.35, 3.35, front + 1.7, front + 6.3, zc - 0.35, zc + 0.35)
    for x in (-2.89, 2.89):
        tongue = tongue.union(cq.Workplane('XY').center(x, front + 6.28).circle(0.25).extrude(0.8).translate((0, 0, -0.6)))
    pins = None
    for x in (0.25, 0.75, 1.25, 1.75, 2.275, 2.525, 3.075, 3.325):
        for s in (-1, 1):
            c = box(s * x - 0.10, s * x + 0.10, front + 7.0, front + 7.75, 0, 0.15)
            pins = c if pins is None else pins.union(c)
    asm = cq.Assembly(name='TYPE-C-31-M-12')
    asm.add(shell, name='shell', color=TIN)
    asm.add(tongue, name='tongue', color=MOLD)
    asm.add(pins, name='contacts', color=GOLD)
    save(asm, 'USB_C_Receptacle_HRO_TYPE-C-31-M-12')


def inductor_smnr8040():
    """SXN SMNR8040, datasheets/SMNR8040-331MT.pdf page 2, Fig. 2 (L502): A 8.0, B 8.0,
    C 4.0 max (used as height), D 4.0 between the terminals, E 6.3 terminal width.
    Drum core with resin between the flanges; flange thickness and corner notches are
    not dimensioned, taken from the picture.
    """
    A, B, C, D, E = 8.0, 8.0, 4.0, 4.0, 6.3
    t = 0.05
    fl = lambda z0, z1: box(-A / 2, A / 2, -B / 2, B / 2, z0, z1).edges('|Z').chamfer(0.8)
    core = fl(t, 1.1).union(fl(C - 1.0, C))
    resin = cq.Workplane('XY').circle(3.7).extrude(C - 1.0 - 1.1).translate((0, 0, 1.1))
    term = None
    for s in (-1, 1):
        x0, x1 = sorted((s * D / 2, s * A / 2))
        p = box(x0, x1, -E / 2, E / 2, 0, t)
        term = p if term is None else term.union(p)
    asm = cq.Assembly(name='SMNR8040')
    asm.add(core, name='core', color=FERRITE)
    asm.add(resin, name='resin', color=MOLD)
    asm.add(term, name='terminals', color=TIN)
    save(asm, 'L_SXN_SMNR8040')


def oscillator_sg310():
    """Epson SG-310 (Q33310F70051500), datasheets/Epson Q33310F70051500.pdf (X601):
    3.2 x 2.5 x 1.05, pads 0.9 x 0.7 at +-1.1 / +-0.8, pin 1 at footprint -X, +Y.
    The lid (2.8 x 2.1 x 0.2) is not dimensioned, taken from the picture.
    """
    body = box(-1.6, 1.6, -1.25, 1.25, 0.02, 0.85).edges('|Z').chamfer(0.15)
    lid = box(-1.4, 1.4, -1.05, 1.05, 0.85, 1.05).edges('|Z').fillet(0.3)
    lid = lid.cut(cq.Workplane('XY').circle(0.15).extrude(0.1).translate((-1.0, -0.65, 1.02)))   # pin 1 mark
    pads = None
    for x in (-1.1, 1.1):
        for y in (-0.8, 0.8):
            p = box(x - 0.45, x + 0.45, y - 0.35, y + 0.35, 0, 0.02)
            pads = p if pads is None else pads.union(p)
    asm = cq.Assembly(name='SG-310')
    asm.add(body, name='body', color=CERAMIC)
    asm.add(lid, name='lid', color=TIN)
    asm.add(pads, name='pads', color=GOLD)
    save(asm, 'Oscillator_Epson_SG-310_3.2x2.5mm')


def optocoupler_tlp291():
    """Toshiba TLP291, package 11-3C1, datasheets/TLP291.pdf page 1 (U1102): body
    4.55 x 2.6, 2.1 high, 0.1 above the board, 7.0 over the leads, leads 0.38 x 0.15
    on 1.27 mm, foot 0.5 min (0.6 used). Pin 1 at footprint -X, -Y.
    """
    X, Y, H, st, W, b, c, foot = 4.55, 2.6, 2.1, 0.1, 7.0, 0.38, 0.15, 0.6
    zl = 1.1                                    # height where the leads leave the body, from the picture
    lo = cq.Workplane('XY', origin=(0, 0, zl)).rect(X, Y).extrude(-(zl - st), taper=6)
    hi = cq.Workplane('XY', origin=(0, 0, zl)).rect(X, Y).extrude(H - zl, taper=6)
    mold = lo.union(hi)
    mold = mold.cut(cq.Workplane('XY').circle(0.3).extrude(0.1).translate((-1.55, 0.6, H - 0.05)))   # pin 1 mark
    leads = None
    for s in (-1, 1):
        for y in (-0.635, 0.635):
            tip, knee = s * W / 2, s * (W / 2 - foot)
            for xa, xb, z0, z1 in ((tip, knee, 0, c), (knee, knee + s * c, 0, zl + c / 2),
                                   (knee + s * c, s * (X / 2 - 0.1), zl - c / 2, zl + c / 2)):
                p = box(min(xa, xb), max(xa, xb), y - b / 2, y + b / 2, z0, z1)
                leads = p if leads is None else leads.union(p)
    asm = cq.Assembly(name='TLP291')
    asm.add(mold, name='mold', color=MOLD)
    asm.add(leads, name='leads', color=TIN)
    save(asm, 'SO-4_Toshiba_TLP291')


# ---------------------------------------------------------------- housing
# Stack under the power board (owner, 2026-12-23): enclosure floor, 10 mm
# aluminium block (mechanical/KühlerUNIMOC10mmAlu.dxf), power board. The block
# covers every board hole except the four enclosure holes of N101.
# Both models are attached to N101 (footprint jacobi:RND-455-00370, power board
# at (274.6, 59.5), rotation 0) and are written in that footprint's model frame.
ROOT = Path(__file__).resolve().parents[2]
PCB_T = 1.6                                  # board thickness (jacobi.kicad_pcb setup)
BLOCK_T = 10.0                               # aluminium block
N101 = (274.6, 59.5)                         # footprint position on the board
ENCL_CENTER = (51.5, 39.0)                   # enclosure centre in N101 coordinates (corner bosses 0/103 x 0/78)
BLOCK_CENTER = (326.3, 98.5)                 # block centre on the board: its three M3 holes sit on H104, H105, H107
ENCL_FLOOR = -47.5                           # inner floor of the enclosure STEP (Y axis is the height there)


def enclosure():
    """RND 455-00370, mechanical/enclosure/enclosure_rnd_455-00370.stp: X 115, Z 90,
    Y -50 (outside floor) .. 0 (rim), lid 0..5, inner floor at Y -47.5. Rotated so
    its Y becomes the board Z, the inner floor at the bottom of the block."""
    s = cq.importers.importStep(str(ROOT / 'mechanical/enclosure/enclosure_rnd_455-00370.stp'))
    z_floor = -PCB_T - BLOCK_T
    asm = cq.Assembly(name='RND_455-00370')
    for i, so in enumerate(s.solids().vals()):
        so = so.rotate((0, 0, 0), (1, 0, 0), 90).translate((ENCL_CENTER[0], -ENCL_CENTER[1], z_floor - ENCL_FLOOR))
        asm.add(cq.Workplane().add(so), name=('lid', 'box')[i] if i < 2 else f'part{i}',
                color=cq.Color(0.75, 0.76, 0.78, 0.35 if i == 0 else 1.0))
    save(asm, 'Enclosure_RND_455-00370')


def cooler_block():
    """Aluminium block 10 mm, outline and holes from mechanical/KühlerUNIMOC10mmAlu.dxf:
    67 x 80 mm, corners r 5, three holes 2.5 mm (M3 core), modelled through."""
    import ezdxf
    from ezdxf import path as dpath
    msp = ezdxf.readfile(str(ROOT / 'mechanical/KühlerUNIMOC10mmAlu.dxf')).modelspace()
    poly = next(e for e in msp if e.dxftype() == 'LWPOLYLINE')
    pts = [(v.x, v.y) for v in dpath.make_path(poly).flattening(0.02)]
    cx, cy = BLOCK_CENTER[0] - N101[0], -(BLOCK_CENTER[1] - N101[1])   # DXF y is up like the model y
    z0 = -PCB_T - BLOCK_T
    blk = cq.Workplane('XY').polyline(pts).close().extrude(BLOCK_T)
    for c in (e for e in msp if e.dxftype() == 'CIRCLE'):
        blk = blk.cut(cq.Workplane('XY').center(c.dxf.center.x, c.dxf.center.y).circle(c.dxf.radius).extrude(BLOCK_T))
    asm = cq.Assembly(name='Cooler_10mm')
    asm.add(blk.translate((cx, cy, z0)), name='block', color=cq.Color(0.70, 0.72, 0.75))
    save(asm, 'Cooler_UNIMOC_10mm_Alu')


MODELS = (terminal_m3, shunt_3920, dfn5x6_ncep6080ag, usb_c_hro, inductor_smnr8040, oscillator_sg310,
          optocoupler_tlp291, enclosure, cooler_block)

if __name__ == '__main__':
    for f in MODELS:
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]:
            f()
