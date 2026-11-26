"""DORA's case: a chubby cat-eared blob that holds the Waveshare ESP32-C6-LCD-1.69 and the speaker.

Run:  python case/case.py      (needs:  pip install manifold3d numpy)
Writes case/stl/*.stl, already rotated for printing, plus case/stl/preview/*.stl for renders.

Coordinates while modelling: X right, Y up, Z toward the viewer. The front face is z = 0 and the
body goes back into -z. The board is held portrait, USB-C on the left. The side buttons stay covered.

Parts
  face      front shell: screen window, ears, heart speaker grille, board pocket, 4 holes for M3 heat-set inserts in its rim
  body      back shell: room for the parts and cables, 4 posts behind the board, the USB-C tunnel,
            the flat (tilted) bottom it stands on, and a tail. Closed with 4 x M3x8 screws from the back.
  inlays    inner ears, for a second colour (load together with face.stl as one object)
"""

import math
from pathlib import Path

import numpy as np
from manifold3d import CrossSection as CS
from manifold3d import JoinType
from manifold3d import Manifold as M
from manifold3d import OpType, set_min_circular_angle, set_min_circular_edge_length

set_min_circular_angle(4)
set_min_circular_edge_length(0.25)

# ---------------------------------------------------------------- measurements (mm)
# Board, from Waveshare's drawing. "measured" = not on the drawing, taken from a real board with calipers.
BOARD_W, BOARD_H = 30.0, 37.12      # portrait: 30 wide, 37.12 tall
GLASS_W, GLASS_H = 27.97, 32.63
GLASS_TOP_GAP = 0.5                 # measured: board top edge -> glass top edge (the glass sits toward the top)
STACK = 5.5                         # measured: glass front -> PCB back at the mounting holes
PARTS_H = 2.4                       # tallest part on the back of the PCB (measured 7.6 from the glass = 2.1, + margin)
HOLES = [(-13.0, -15.0), (13.0, -15.0), (-13.0, 14.04), (13.0, 14.04)]   # mounting holes (29 x 26 apart)
USB_Y = -0.76                       # USB-C centre, left edge

SPK_W, SPK_H = 15.0, 11.0           # speaker KBE-1511B: 15 x 11 (thickness must be < 4 mm)
SPK_Y = -28.0                       # speaker centre, below the screen
SPK_CLR = 1.0                       # pocket is this much bigger (0.4 was just too tight)

INSERT_D, INSERT_L = 4.2, 4.0       # M3 heat-set insert: hole size, insert length (max 5). For inserts 5 mm across
INSERT_OD = 5.0                     # insert outside diameter: sizes the relief for the plastic it pushes up
SCREW_D, HEAD_D = 3.4, 6.0          # M3 clearance + head counterbore. Screws: 4 x M3x8
SCREW_GRIP = 4.0                    # body material under the screw head (M3x8 -> 4 mm into the insert)

# ---------------------------------------------------------------- design
CLR = 0.2                           # board clearance per side
FPC_CLR = 1.0                       # the display's flex cable wraps around the board's bottom edge
BEZEL = 1.0                         # window is this much smaller than the glass, per side
FW = 1.6                            # front wall
POST_GAP = 0.5                      # air between the posts and the board: any pressure on the board turns the display off
LAYER = 0.2                         # print layer height: the face's depth is rounded up to it, so the slicer can't round it down
W, Y_TOP, Y_BOT = 50.0, 23.5, -37.5 # body width and height
RC, RE = 11.0, 3.0                  # corner radius (front view), front edge rounding
DEPTH_TOP, DEPTH_BOT = 21.0, 34.0   # body depth at the head and at the bottom (it's bottom-heavy)
TILT = 12.0                         # leans back this many degrees, so the face looks up at you
Y_FLOOR = Y_BOT + 1.0               # where the floor cuts the front

PCB_BACK = -(FW + STACK)
# face/body split plane. The gap is made here, not in the posts: their tips must lie on the print bed
SPLIT = -math.ceil((POST_GAP - PCB_BACK) / LAYER - 1e-6) * LAYER
USB_Z = PCB_BACK + 0.5              # USB-C centre: about the PCB's middle
USB_T, USB_W = 10.0, 14.0           # USB-C tunnel: fits plugs with a moulded grip up to ~9.5 x 13.5
SCREWS = [(-19.8, 15.0), (19.8, 15.0), (-16.5, -25.0), (16.5, -25.0)]   # inserts sit in the face's solid rim, >= 2 mm wall all round

OUT = Path(__file__).resolve().parent / "stl"


# ---------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def rrect(w, h, r):
    r = min(r, w / 2 - 0.01, h / 2 - 0.01)
    return CS.square((w - 2 * r, h - 2 * r), True).offset(r, circular_segments=48)


def slab(cs, z0, z1):
    return M.extrude(cs, z1 - z0).translate((0, 0, z0))


def torus(R, r):
    return M.revolve(CS.circle(r, 24).translate((R, 0)), 72)


def along_x(m):     # turn something extruded along +z to point along +x
    return m.rotate((0, 90, 0))


def cavity(x0, x1, y0, y1, depth, roof):
    """A pocket behind the split plane with a 45-degree roof, so it prints without supports."""
    front = box(x0, x1, y0, y1, SPLIT - depth, SPLIT + 0.01)
    i = min(roof, (x1 - x0) / 2 - 0.5, (y1 - y0) / 2 - 0.5)
    back = box(x0 + i, x1 - i, y0 + i, y1 - i, SPLIT - depth - i, SPLIT - depth - i + 0.01)
    return M.batch_hull([front, back])


def floor_cut(m):
    t = math.radians(TILT)
    n = (0.0, math.cos(t), math.sin(t))     # world "up", seen from the tilted body
    return m.trim_by_plane(n, Y_FLOOR * math.cos(t))


def back_surface(body, x, y):
    """z where a line through the body at x, y leaves its back."""
    probe = box(x - 0.05, x + 0.05, y - 0.05, y + 0.05, -80, 10)
    return (body ^ probe).bounding_box()[2]


def heart(px, py, s=5.6):
    x, y = px / s, py / s + 0.1
    return (x * x + y * y - 1) ** 3 - x * x * y ** 3 <= 0


# ---------------------------------------------------------------- shapes
def body_solid():
    cx, cy_t, cy_b = W / 2 - RC, Y_TOP - RC, Y_BOT + RC
    tor = torus(RC - RE, RE)
    front = [tor.translate((sx * cx, cy, -RE)) for sx in (-1, 1) for cy in (cy_t, cy_b)]
    rt = 9.0   # back of the head: smaller spheres, so it domes
    top_back = [M.sphere(rt, 48).translate((sx * (W / 2 - rt - 1), Y_TOP - rt - 1, -(DEPTH_TOP - rt))) for sx in (-1, 1)]
    rb = 12.0
    bot_back = [M.sphere(rb, 48).translate((sx * (W / 2 - rb), Y_BOT + rb, -(DEPTH_BOT - rb))) for sx in (-1, 1)]
    mid_back = [M.sphere(rt, 48).translate((sx * (W / 2 - rt), cy_b, -(DEPTH_TOP - rt))) for sx in (-1, 1)]
    return floor_cut(M.batch_hull(front + top_back + bot_back + mid_back))


def ear_tri(r, pts, z0, z1):
    cs = CS.batch_hull([CS.circle(r, 32).translate(p) for p in pts])
    return slab(cs, z0, z1)


EAR_PTS = [(-7.5, 0.0), (7.5, 0.0), (0.5, 13.0)]
EAR_INNER = [(-3.8, 2.0), (3.8, 2.0), (0.4, 9.2)]


def place_ear(m, side):
    return m.rotate((0, 0, -side * 22)).translate((side * 14.0, Y_TOP - 4.5, 0))


def ears():
    r, d = 2.5, -SPLIT
    out = []
    for side in (-1, 1):
        balls = [M.sphere(r, 32).translate((px, py, z)) for px, py in EAR_PTS for z in (-r, -(d - r))]
        out.append(place_ear(M.batch_hull(balls), side))
    return M.batch_boolean(out, OpType.Add)


def inlay_shapes(depth=0.6):
    parts = []
    for side in (-1, 1):
        parts.append(place_ear(ear_tri(1.3, EAR_INNER, -depth, 0), side))
    return parts


def window():
    gx0, gx1 = -GLASS_W / 2, GLASS_W / 2
    gy1 = BOARD_H / 2 - GLASS_TOP_GAP
    gy0 = gy1 - GLASS_H
    w, h = GLASS_W - 2 * BEZEL, GLASS_H - 2 * BEZEL
    cy = (gy0 + gy1) / 2
    inner = slab(rrect(w, h, 4.0), -FW - 0.2, -0.9)
    outer = slab(rrect(w + 2.0, h + 2.0, 5.0), 0.1, 0.11)
    return M.batch_hull([inner, outer]).translate((0, cy, 0)), (gx0, gx1, gy0, gy1)


def board_pocket():
    return box(-BOARD_W / 2 - CLR, BOARD_W / 2 + CLR, -BOARD_H / 2 - CLR - FPC_CLR, BOARD_H / 2 + CLR, SPLIT - 1, -FW)


def usb_slot():
    # the plug's grip has to slide ~10 mm through the side wall to reach the port, so the tunnel is the grip's size;
    # it straddles the split, so in both halves it's an open groove (no overhang)
    s = slab(rrect(USB_T, USB_W, 3.5), 0, 40)
    return s.rotate((0, -90, 0)).translate((-BOARD_W / 2 + 2.0, USB_Y, USB_Z))   # points out to the left; starts inside the cavity (no sliver)


def body_cavities():
    """One pocket behind the split: the outline is merged in 2D first, then given a stepped 45-degree
    roof (each 0.25 mm step is inset 0.25 mm). Separate pockets with their own roofs left thin
    knife-edge ridges hanging where they met, which the slicer flags as floating regions."""
    by0 = -BOARD_H / 2 - CLR - FPC_CLR
    by1 = BOARD_H / 2 + CLR

    def rect(x0, x1, y0, y1):
        return CS.square((x1 - x0, y1 - y0)).translate((x0, y0))

    outline = CS.batch_boolean([
        rect(-BOARD_W / 2 - CLR, BOARD_W / 2 + 0.8, by0, by1),   # parts; a little extra room on the right
        rect(-21.0, -BOARD_W / 2, by0, -3.0),                    # speaker plug + cable on the left
        rect(-12.2, -9.0, SPK_Y - 1.5, by0 + 0.5),               # speaker cable: up from the face's notch
    ], OpType.Add)
    depth = PARTS_H + 1.8                              # flat part: the tallest parts + 1.6 mm for cables
    step, roof = 0.25, 4.0
    slabs = [slab(outline, SPLIT - depth, SPLIT + 0.01)]
    for k in range(1, int(roof / step) + 1):
        cs = outline.offset(-k * step, JoinType.Miter)
        if cs.area() < 0.01:
            break
        z1 = SPLIT - depth - (k - 1) * step + 0.01
        slabs.append(slab(cs, z1 - step - 0.01, z1))
    return [M.batch_boolean(slabs, OpType.Add)]


def speaker_pocket():
    p = slab(rrect(SPK_W + SPK_CLR, SPK_H + SPK_CLR, 1.0), SPLIT - 1, -1.2).translate((0, SPK_Y, 0))
    # cable notch: from the speaker's left side (USB-C side), at its middle, out toward the body
    p = p + box(-12.2, 0, SPK_Y - 1.5, SPK_Y + 1.5, SPLIT - 1, -1.2)
    grille = []
    pitch = 2.1
    for i in range(-4, 5):
        for j in range(-4, 5):
            x = i * pitch + (pitch / 2 if j % 2 else 0)
            y = j * pitch * 0.866
            if heart(x, y) and heart(x * 1.25, y * 1.25):
                grille.append(M.cylinder(2.0, 0.75, circular_segments=20).translate((x, SPK_Y + y, -1.5)))
    return p, grille


def tail(body):
    path = [(-2, -31), (5, -30), (11, -26.5), (14.5, -20), (15, -13), (13, -7.5), (8.5, -5.5), (5, -8),
            (6, -11.5), (9, -11)]
    radii = np.linspace(3.6, 2.4, len(path))
    balls = []
    for (x, y), r in zip(path, radii):
        z = back_surface(body, x, y)
        balls.append(M.sphere(r, 32).translate((x, y, z + r * 0.45)))
    segs = [M.batch_hull([a, b]) for a, b in zip(balls, balls[1:])]
    return floor_cut(M.batch_boolean(segs, OpType.Add))


# ---------------------------------------------------------------- parts
def build():
    assert INSERT_L + 0.5 <= -SPLIT - 1.5, "insert too long for the face rim: max ~5 mm"
    body = body_solid()
    win, glass = window()

    # face
    face = body.trim_by_plane((0, 0, 1), SPLIT) + ears()
    spk, grille = speaker_pocket()
    cuts = [win, board_pocket(), spk, usb_slot()] + grille + inlay_shapes()
    for x, y in SCREWS:
        cuts.append(M.cylinder(INSERT_L + 0.5 + 0.01, INSERT_D / 2, circular_segments=40).translate((x, y, SPLIT - 0.01)))
        # relief at the mouth: the plastic the hot insert pushes up lands here, not on the split face
        cuts.append(M.cylinder(0.5 + 0.01, INSERT_OD / 2 + 0.4, circular_segments=48).translate((x, y, SPLIT - 0.01)))
    face = face - M.batch_boolean(cuts, OpType.Add)

    # body
    back = body.trim_by_plane((0, 0, -1), -SPLIT) + tail(body)
    cuts = body_cavities() + [usb_slot()]
    for x, y in SCREWS:
        cuts.append(M.cylinder(60, SCREW_D / 2, circular_segments=32).translate((x, y, SPLIT - 60 + 0.01)))
        cuts.append(M.cylinder(60, HEAD_D / 2, circular_segments=40).translate((x, y, SPLIT - SCREW_GRIP - 60)))
    back = back - M.batch_boolean(cuts, OpType.Add)
    posts = [M.cylinder(PARTS_H + 6.0, 1.8, circular_segments=32).translate((x, y, SPLIT - PARTS_H - 6.0)) for x, y in HOLES]
    back = back + (M.batch_boolean(posts, OpType.Add) ^ body.trim_by_plane((0, 0, -1), -SPLIT))

    inlays = M.batch_boolean(inlay_shapes(), OpType.Add)
    return dict(face=face, body=back, inlays=inlays, glass=glass)


def dummy_board(glass):
    """Rough stand-in for the board, for the preview renders only."""
    pcb = box(-BOARD_W / 2, BOARD_W / 2, -BOARD_H / 2, BOARD_H / 2, PCB_BACK, PCB_BACK + 1.0)
    gx0, gx1, gy0, gy1 = glass
    lcd = box(gx0, gx1, gy0, gy1, PCB_BACK + 1.0, -FW)
    usb = box(-BOARD_W / 2 - 0.3, -BOARD_W / 2 + 7, USB_Y - 4.45, USB_Y + 4.45, USB_Z - 1.6, USB_Z + 1.6)
    spk = slab(rrect(SPK_W, SPK_H, 2), -1.2 - 3.5, -1.2).translate((0, SPK_Y, 0))
    return pcb + usb, lcd, spk


# ---------------------------------------------------------------- output
def write_stl(m, path):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties, dtype=np.float32)[:, :3]
    f = np.asarray(mesh.tri_verts, dtype=np.int64)
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(f), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(b"DORA case".ljust(80, b" "))
        fh.write(np.uint32(len(f)).tobytes())
        fh.write(rec.tobytes())


def write_3mf(parts, path):
    """Minimal 3MF: one object per part, placed on a 180 x 180 bed."""
    import zipfile
    objs, items = [], []
    for i, (name, m, (x, y)) in enumerate(parts, start=1):
        mesh = m.to_mesh()
        v = np.asarray(mesh.vert_properties)[:, :3]
        f = np.asarray(mesh.tri_verts)
        verts = "".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in v)
        tris = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f)
        objs.append(f'<object id="{i}" name="{name}" type="model"><mesh><vertices>{verts}</vertices>'
                    f'<triangles>{tris}</triangles></mesh></object>')
        items.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x} {y} 0"/>')
    head = '<?xml version="1.0" encoding="UTF-8"?>'
    model = (head + '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources>{"".join(objs)}</resources><build>{"".join(items)}</build></model>')
    types = (head + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = (head + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


def on_bed(m):
    x0, y0, z0, x1, y1, z1 = m.bounding_box()
    return m.translate((-(x0 + x1) / 2, -(y0 + y1) / 2, -z0))


def main():
    p = build()
    face_print = p["face"].rotate((0, 180, 0))                  # front face down
    inlay_print = p["inlays"].rotate((0, 180, 0))
    x0, y0, z0, x1, y1, _ = face_print.bounding_box()
    shift = (-(x0 + x1) / 2, -(y0 + y1) / 2, -z0)               # inlays keep the face's offset
    write_stl(face_print.translate(shift), OUT / "face.stl")
    write_stl(inlay_print.translate(shift), OUT / "inlays.stl")
    body_print = on_bed(p["body"].rotate((180, 0, 0)))          # split face down, back up
    write_stl(body_print, OUT / "body.stl")
    # one plate, parts side by side (some slicers stack STLs that are opened together)
    write_3mf([("face", face_print.translate(shift), (60, 90)), ("body", body_print, (122, 90))],
              OUT / "dora_case.3mf")   # fits a 180 x 180 bed

    # preview: as assembled, tilted like it stands on the desk
    tilt = lambda m: m.rotate((-TILT, 0, 0))
    pcb, lcd, spk = dummy_board(p["glass"])
    for name, m in dict(face=p["face"], body=p["body"], inlays=p["inlays"],
                        pcb=pcb, lcd=lcd, speaker=spk).items():
        write_stl(tilt(m), OUT / "preview" / f"{name}.stl")
    for name, m in dict(face=p["face"], body=p["body"], pcb=pcb, lcd=lcd, speaker=spk).items():
        write_stl(tilt(m.trim_by_plane((1, 0, 0), 0.3)), OUT / "preview" / f"cut_x_{name}.stl")   # cut down the middle
        write_stl(tilt(m.trim_by_plane((0, -1, 0), -USB_Y)), OUT / "preview" / f"cut_y_{name}.stl")  # cut through USB-C

    for name in ("face", "body"):
        m = p[name]
        bb = m.bounding_box()
        print(f"{name:7s} {bb[3]-bb[0]:5.1f} x {bb[4]-bb[1]:5.1f} x {bb[5]-bb[2]:5.1f} mm  "
              f"vol {m.volume()/1000:5.1f} cm3  genus {m.genus()}")


if __name__ == "__main__":
    main()
