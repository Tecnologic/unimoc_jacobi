"""3D models (STEP) for the parts in footprints/jacobi.pretty that have no KiCad library model.

Run: python3 scripts/3d/models.py   (needs cadquery: pip install cadquery)
Output: 3dmodels/jacobi.3dshapes/*.step

KiCad model frame: origin = footprint origin, Z = 0 on the board top, mm,
+Y of the model = -Y of the footprint (KiCad flips Y between the 2D and 3D view).
Every dimension below comes from the datasheet named in the function.
"""
from pathlib import Path
import cadquery as cq

OUT = Path(__file__).resolve().parents[2] / '3dmodels' / 'jacobi.3dshapes'

TIN = cq.Color(0.82, 0.82, 0.80)
COPPER = cq.Color(0.80, 0.50, 0.25)
MOLD = cq.Color(0.10, 0.10, 0.10)
ALLOY = cq.Color(0.45, 0.42, 0.38)
STEEL = cq.Color(0.60, 0.62, 0.65)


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


if __name__ == '__main__':
    terminal_m3()
    shunt_3920()
    dfn5x6_ncep6080ag()
    enclosure()
    cooler_block()
