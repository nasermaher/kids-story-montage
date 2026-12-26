"""مولّد رسومات كتاب السوروبان بـ Blender.

الموضوع ثابت في كل صفحة (العدد)، والأشكال والألوان والتوزيع تتغيّر مع رقم الطبعة.
الصور بلا نصوص: أعلى الصفحة متروك فارغًا للنص (يُركّب في archive-rawi).

    pip install bpy        # أو: blender -b -P generate.py -- --edition 1
    python generate.py --edition 1                 # كل الصفحات 300dpi
    python generate.py --edition 2 --pages 3,7 --dpi 80
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

W, H = 29.7, 21.0  # A4 بالعرض (وحدة = سم)

PALETTES = [  # خلفية، إطار السوروبان، خرزة العدّ، ألوان الأشكال
    ('#cfe9f7', '#b9773f', '#ffb000', ['#ff6b6b', '#4dabf7', '#51cf66', '#cc5de8']),
    ('#fde3ea', '#5c8d89', '#ff6f59', ['#f06595', '#20c997', '#845ef7', '#ff922b']),
    ('#e6f4d9', '#8a5fb0', '#ff8c1a', ['#e8590c', '#1c7ed6', '#e64980', '#fab005']),
    ('#fff0cf', '#3f72af', '#e8453c', ['#2b8a3e', '#d6336c', '#1098ad', '#f76707']),
    ('#e9e4fb', '#c0504d', '#12b886', ['#4263eb', '#f59f00', '#ae3ec9', '#f03e3e']),
]

_mats = {}


def lin(c):
    v = int(c, 16) / 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def mat(color, rough=0.55):
    if color not in _mats:
        m = bpy.data.materials.new(color)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        rgb = (lin(color[1:3]), lin(color[3:5]), lin(color[5:7]), 1)
        b.inputs['Base Color'].default_value = rgb
        b.inputs['Roughness'].default_value = rough
        m.diffuse_color = rgb
        _mats[color] = m
    return _mats[color]


def link(obj, color, parent=None, smooth=True):
    obj.data.materials.clear()
    obj.data.materials.append(mat(color))
    if smooth and obj.type == 'MESH':
        obj.data.shade_smooth()
    if parent:
        obj.parent = parent
    return obj


def sphere(p, s, color, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=p)
    o = bpy.context.object
    o.scale = s if isinstance(s, tuple) else (s, s, s)
    return link(o, color, parent)


def cone(p, r1, r2, depth, color, parent=None, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=p, rotation=rot)
    return link(bpy.context.object, color, parent, smooth=False)


def box(p, size, color, parent=None, bevel=0.15):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new('b', 'BEVEL')
    b.width, b.segments = bevel, 3
    return link(o, color, parent, smooth=False)


def torus(p, R, r, color, parent=None):
    bpy.ops.mesh.primitive_torus_add(location=p, major_radius=R, minor_radius=r, major_segments=48)
    return link(bpy.context.object, color, parent)


def slab(points, depth, color, parent=None, p=(0, 0, 0)):
    """مضلّع مبثوق بحواف ناعمة."""
    n = len(points)
    verts = [(x, y, 0) for x, y in points] + [(x, y, depth) for x, y in points]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    me = bpy.data.meshes.new('slab')
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new('slab', me)
    bpy.context.collection.objects.link(o)
    o.location = p
    b = o.modifiers.new('b', 'BEVEL')
    b.width, b.segments, b.limit_method = 0.08, 2, 'ANGLE'
    return link(o, color, parent, smooth=False)


def empty(p, scale=1.0, angle=0.0):
    o = bpy.data.objects.new('g', None)
    bpy.context.collection.objects.link(o)
    o.location, o.scale, o.rotation_euler = p, (scale,) * 3, (0, 0, angle)
    return o


def eyes(g, x, y, z, gap=0.28, size=0.15):
    for sx in (-gap, gap):
        sphere((x + sx, y, z), size, '#ffffff', g)
        sphere((x + sx, y - 0.01, z + size * 0.8), size * 0.55, '#222222', g)


# ───── الأشكال: كلها تقريبًا داخل نصف قطر 1، ووجهها للأعلى (+Z) ─────
def star(g, c, c2):
    pts = [((1.1 if i % 2 == 0 else 0.52) * math.cos(math.pi / 2 + i * math.pi / 5),
            (1.1 if i % 2 == 0 else 0.52) * math.sin(math.pi / 2 + i * math.pi / 5)) for i in range(10)]
    slab(pts, 0.5, c, g)
    eyes(g, 0, 0.05, 0.55)


def heart(g, c, c2):
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        pts.append((16 * math.sin(t) ** 3 / 16,
                    (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16 + 0.1))
    slab(pts[::-1], 0.5, c, g)
    eyes(g, 0, 0.15, 0.55)


def apple(g, c, c2):
    sphere((-0.25, 0, 0.6), (0.72, 0.85, 0.6), c, g)
    sphere((0.25, 0, 0.6), (0.72, 0.85, 0.6), c, g)
    box((0, 0.95, 0.6), (0.14, 0.45, 0.14), '#7a4a21', g, 0.05)
    sphere((0.35, 1.0, 0.6), (0.34, 0.18, 0.08), '#37b24d', g)


def fish(g, c, c2):
    sphere((0.15, 0, 0.5), (0.9, 0.62, 0.5), c, g)
    slab([(-0.6, 0), (-1.25, 0.6), (-1.25, -0.6)], 0.3, c2, g, (0, 0, 0.3))
    sphere((0.0, 0, 0.95), (0.22, 0.3, 0.1), c2, g)
    eyes(g, 0.62, 0.15, 0.85, gap=0.0, size=0.17)


def flower(g, c, c2):
    for i in range(6):
        a = i * math.pi / 3
        sphere((0.62 * math.cos(a), 0.62 * math.sin(a), 0.3), (0.45, 0.45, 0.22), c, g)
    sphere((0, 0, 0.45), (0.48, 0.48, 0.35), '#ffd43b', g)
    eyes(g, 0, 0.05, 0.75, gap=0.16, size=0.09)


def balloon(g, c, c2):
    sphere((0, 0.25, 0.6), (0.72, 0.9, 0.6), c, g)
    cone((0, -0.72, 0.6), 0.2, 0.02, 0.22, c, g, rot=(-math.pi / 2, 0, 0))
    for i in range(6):
        sphere((0.1 * math.sin(i * 1.8), -0.9 - i * 0.09, 0.5), 0.05, '#495057', g)


def duck(g, c, c2):
    sphere((-0.15, -0.3, 0.5), (0.9, 0.65, 0.5), '#ffd43b', g)
    sphere((0.4, 0.5, 0.7), 0.55, '#ffd43b', g)
    sphere((0.98, 0.45, 0.7), (0.3, 0.17, 0.17), '#f76707', g)
    sphere((-0.3, -0.3, 0.95), (0.42, 0.28, 0.14), c, g)
    eyes(g, 0.5, 0.65, 1.2, gap=0.0, size=0.14)


def block(g, c, c2):
    box((0, 0, 0.7), (1.45, 1.45, 1.3), c, g, 0.22)
    torus((0, 0, 1.38), 0.42, 0.1, c2, g)


def mushroom(g, c, c2):
    box((0, -0.45, 0.3), (0.65, 0.95, 0.55), '#fff3d6', g, 0.25)
    pts = [(1.05 * math.cos(math.pi * i / 24), 0.8 * math.sin(math.pi * i / 24)) for i in range(25)]
    slab(pts, 0.7, c, g, (0, 0, 0.1))
    for x, y, r in ((-0.5, 0.25, 0.17), (0.05, 0.5, 0.2), (0.55, 0.22, 0.14)):
        sphere((x, y, 0.82), (r, r, 0.07), '#ffffff', g)


def ball(g, c, c2):
    sphere((0, 0, 0.9), 0.9, c, g)
    torus((0, 0, 0.9), 0.9, 0.09, c2, g)
    sphere((0, 0, 1.75), (0.28, 0.28, 0.1), '#ffffff', g)


def carrot(g, c, c2):
    cone((0, -0.2, 0.4), 0.02, 0.45, 1.6, '#ff7a1a', g, rot=(-math.pi / 2, 0, 0))
    for x in (-0.25, 0, 0.25):
        sphere((x, 0.87 - abs(x) * 0.3, 0.4), (0.13, 0.36, 0.13), '#37b24d', g)
    eyes(g, 0, 0.2, 0.82, gap=0.14, size=0.09)


def butterfly(g, c, c2):
    for sx in (-1, 1):
        sphere((0.55 * sx, 0.35, 0.2), (0.55, 0.52, 0.15), c, g)
        sphere((0.45 * sx, -0.5, 0.2), (0.42, 0.4, 0.15), c2, g)
        sphere((0.58 * sx, 0.38, 0.37), 0.14, '#ffffff', g)
        sphere((0.22 * sx, 1.05, 0.3), 0.09, '#343a40', g)
    sphere((0, -0.05, 0.35), (0.18, 0.85, 0.25), '#343a40', g)


SHAPES = [star, fish, apple, balloon, duck, heart, block, flower, mushroom, butterfly, ball, carrot]


# ───── السوروبان: 3 أعمدة، والعمود الأيمن هو الآحاد ─────
def bead(p, color, style, parent):
    if style == 'round':
        return sphere(p, (0.95, 0.5, 0.5), color, parent)
    if style == 'oval':
        return box(p, (1.8, 0.92, 0.8), color, parent, 0.4)
    g = empty(p)
    g.parent = parent
    for s in (-1, 1):  # مخروطان متقابلان = الخرزة اليابانية
        cone((0, s * 0.25, 0), 0.98, 0.35, 0.5, color, g, rot=(s * -math.pi / 2, 0, 0))
    return g


def soroban(p, value, frame, accent, style, scale=1.0):
    g = empty(p, scale)
    for x, y, w, h in ((0, 5.3, 8.6, 1.5), (0, -4.7, 8.6, 0.8), (-3.95, 0.3, 0.7, 9.4), (3.95, 0.3, 0.7, 9.4)):
        box((x, y, 0.55), (w, h, 1.1), frame, g, 0.25)
    box((0, 0.3, 0.05), (7.6, 9.4, 0.1), '#fff7e6', g, 0.02)
    beam = 2.0
    box((0, beam, 0.75), (7.6, 0.4, 0.5), '#4a3426', g, 0.08)
    for r, x in enumerate((-2.3, 0, 2.3)):
        v = value if r == 2 else 0
        box((x, 0.3, 0.6), (0.16, 9.2, 0.16), '#8d99a6', g, 0.04)
        up = v >= 5  # العلوية تُحسب حين تلمس الجسر (تنزل)
        bead((x, beam + 0.7 if up else 4.05, 0.65), accent if up else '#e9d8bd', style, g)
        for i in range(4):  # السفلية تُحسب حين تلمس الجسر (ترتفع)
            on = i < v % 5
            y = beam - 0.7 - i if on else -3.8 + (3 - i)
            bead((x, y, 0.65), accent if on else '#e9d8bd', style, g)
    eyes(g, 0, 5.4, 1.2, gap=0.9, size=0.34)
    for i in range(9):  # ابتسامة
        a = math.pi * (1.2 + 0.6 * i / 8)
        sphere((0.62 * math.cos(a), 5.35 + 0.5 * math.sin(a), 1.15), 0.09, '#222222', g)


def positions(n, rng):
    """أماكن n شكلًا في النصف الأيسر، بصفوف يسهل عدّها."""
    rows = {1: [1], 2: [2], 3: [3], 4: [2, 2], 5: [3, 2], 6: [3, 3], 7: [4, 3], 8: [4, 4], 9: [3, 3, 3]}[n]
    if rng.random() < 0.5:
        rows = rows[::-1]
    out = []
    for r, k in enumerate(rows):
        y = -2.8 + ((len(rows) - 1) / 2 - r) * 4.0
        step = min(4.4, 13.0 / k)
        for i in range(k):
            out.append((-7.2 + (i - (k - 1) / 2) * step + rng.uniform(-0.15, 0.15), y + rng.uniform(-0.35, 0.35)))
    return out


def reset(bg):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=200)
    link(bpy.context.object, bg, smooth=False).name = 'ground'
    cam = bpy.data.cameras.new('c')
    cam.type, cam.ortho_scale = 'ORTHO', W
    co = bpy.data.objects.new('c', cam)
    tilt = math.radians(14)  # ميل خفيف يعطي إحساس المجسّم
    co.location, co.rotation_euler = (0, -40 * math.sin(tilt), 40 * math.cos(tilt)), (tilt, 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    sun = bpy.data.lights.new('s', 'SUN')
    sun.energy, sun.angle = 2.2, math.radians(25)
    so = bpy.data.objects.new('s', sun)
    so.rotation_euler = (math.radians(-28), math.radians(-32), 0)
    sc.collection.objects.link(so)
    sc.world = bpy.data.worlds.new('w')
    sc.world.use_nodes = True
    back = sc.world.node_tree.nodes['Background']
    back.inputs['Color'].default_value = (1, 1, 1, 1)
    back.inputs['Strength'].default_value = 0.55
    sc.view_settings.view_transform = 'Standard'
    return sc


def to_colouring(sc):
    """نسخة التلوين: أسطح بيضاء وحدود سوداء (Freestyle)."""
    white = bpy.data.materials.new('white')
    white.use_nodes = True
    nt = white.node_tree
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (1, 1, 1, 1)
    black = nt.nodes.new('ShaderNodeEmission')
    black.inputs['Color'].default_value = (0.01, 0.01, 0.01, 1)
    out = nt.nodes['Material Output']
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    dark = white.copy()  # لبؤبؤ العين والابتسامة
    dnt = dark.node_tree
    dnt.links.new(next(n for n in dnt.nodes if n.type == 'EMISSION' and n.inputs['Color'].default_value[0] < 0.5).outputs[0],
                  dnt.nodes['Material Output'].inputs['Surface'])
    for o in sc.objects:
        if o.type == 'MESH':
            is_dark = o.data.materials[0].name == '#222222'
            o.data.materials[0] = dark if is_dark else white
    bpy.data.objects['ground'].hide_render = True
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
    sc.render.film_transparent = False
    sc.render.use_freestyle = True
    sc.render.line_thickness = max(1.0, sc.render.resolution_x / 700)
    fs = bpy.context.view_layer.freestyle_settings
    fs.crease_angle = math.radians(120)
    ls = fs.linesets[0] if fs.linesets else fs.linesets.new('l')
    if not ls.linestyle:
        ls.linestyle = bpy.data.linestyles.new('ls')
    ls.select_silhouette = ls.select_border = ls.select_crease = True
    ls.select_external_contour = True
    ls.linestyle.color = (0, 0, 0)


def build(page, edition):
    """يبني مشهد الصفحة. page: 'cover' أو رقم 0..9."""
    rng = random.Random(f'{edition}-{page}')
    bg, frame, accent, colors = PALETTES[(edition + (0 if page == 'cover' else page)) % len(PALETTES)]
    style = ('bicone', 'round', 'oval')[(edition - 1) % 3]
    sc = reset(bg)

    def place(kind, x, y, s):
        c, c2 = rng.sample(colors, 2)
        kind(empty((x, y, 0), s, rng.uniform(-0.2, 0.2)), c, c2)

    if page == 'cover':
        soroban((0, -2.2, 0), 5, frame, accent, style, 1.15)
        kinds = rng.sample(SHAPES, 8)
        for i, kind in enumerate(kinds):
            side, row = (-1 if i < 4 else 1), i % 4
            place(kind, side * (8.2 + (row % 2) * 3.2), 2.2 - row * 3.4, 1.35)
        return sc

    soroban((7.6, -2.3, 0), page, frame, accent, style, 1.1)
    # كل صفحة شكل مختلف، ونفس الصفحة تأخذ شكلًا جديدًا في كل طبعة (12 طبعة قبل التكرار)
    kind = SHAPES[(page + 5 * (edition - 1)) % len(SHAPES)]
    if page == 0:  # الصفر: طبق فارغ
        torus((-7.2, -2.8, 0.3), 4.2, 0.35, colors[edition % len(colors)])
    else:
        c, c2 = rng.sample(colors, 2)
        size = 1.75 if page <= 3 else 1.5
        for x, y in positions(page, rng):
            kind(empty((x, y, 0), size, rng.uniform(-0.2, 0.2)), c, c2)
    return sc


def render(sc, path, dpi, samples):
    r = sc.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = round(W / 2.54 * dpi), round(H / 2.54 * dpi)
    r.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--edition', type=int, default=1, help='رقم الطبعة: كل رقم أشكال جديدة')
    ap.add_argument('--pages', default='cover,0,1,2,3,4,5,6,7,8,9')
    ap.add_argument('--dpi', type=int, default=300)
    ap.add_argument('--samples', type=int, default=24)
    ap.add_argument('--no-colouring', action='store_true', help='بلا نسخة التلوين')
    ap.add_argument('--out', default=str(Path(__file__).parent / 'out'))
    a = ap.parse_args(argv)
    out = Path(a.out).resolve() / f'edition-{a.edition}'
    out.mkdir(parents=True, exist_ok=True)
    for token in a.pages.split(','):
        page = token if token == 'cover' else int(token)
        if page != 'cover' and not 0 <= page <= 9:
            ap.error(f'صفحة غير معروفة: {token} (المتاح cover و0..9)')
        name = 'cover' if page == 'cover' else f'number-{page}'
        render(build(page, a.edition), out / f'{name}.png', a.dpi, a.samples)
        if not a.no_colouring:
            sc = build(page, a.edition)
            sc.render.resolution_x = round(W / 2.54 * a.dpi)
            to_colouring(sc)
            render(sc, out / f'{name}-colouring.png', a.dpi, 8)


if __name__ == '__main__':
    main()
