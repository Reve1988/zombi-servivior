"""High-detail #153 B1 Barracks Bunk Bed miniature builder (5 sprites).

Faithful to share/design/underground/b1_bunk_bed_concept.jpg:
  - Taller 4-cubby steel headboard shelving tower at West (-X, height=0.61) holding warm amber
    tapered bedside lamp, ceramic mug & stacked cloth/books, twin-bell vintage alarm clock, and
    folded grey & olive towels
  - 4-post riveted industrial steel bunk frame w/ riveted gusset corner brackets, enclosed bulkhead
    recessed-panel footboard cabinet (+X), double-bar upper safety & back rails, vertical hooked
    4-rung steel ladder, and 2 under-bed olive storage drawers with brass pull handles
  - Both tiers feature quilted 3x4 olive mattresses, cream sheets & tilted pillows, and folded
    warm-balanced muted slate-grey foot blankets (#484E55..#5B626B, zero cyan!)
  - Fringed khaki-olive bedside runner rug in front of the drawers (-Y)

Generates 5 4x RGBA WebP sprites (544x456, logW=136, logH=114, originX=68, originY=70):
  Catalog showcase diorama (on flush 1x1 concrete quarters slab w/ right-edge #E8A848 accent wrap):
    b1_bunk_bed
  Plinth-free 4-direction in-game B1 gadget sprites (matching rotateB1LocalPt 0/+90/+180/+270 CCW):
    b1_bunk_bed_d0, b1_bunk_bed_d1, b1_bunk_bed_d2, b1_bunk_bed_d3

Strict semantic color rule (AGENTS.md 3.3):
  - Zero #5EF2FF cyan anywhere; neutral-warm materials + _neutralize_cool_world_and_fill.
"""

import math
import os
import bpy

import miniature_kit as kit
import b1_elevator_builder_153 as elev_kit
import b1_rooms_builder_153 as rooms_kit


def _track_objects(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def _set_flat_shading(objs):
    for obj in objs:
        if obj.type != "MESH" or not obj.data:
            continue
        polys = obj.data.polygons
        if len(polys) > 0:
            polys.foreach_set("use_smooth", [False] * len(polys))
        obj.data.update()


def build_bunk_materials(prefix="B1B"):
    """Neutral-warm steel, olive bedding, muted slate blanket, khaki rug, brass & lamp (0 cyan)."""
    mats = {}

    # 1. Brushed Industrial Steel (posts, rails, shelf shell, ladder, bulkhead footboard housing)
    m, nb, bsdf = kit.new_material(f"{prefix}_Steel")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.2), 0.28, 0.72), kit.hex_lin("#585F68"), kit.hex_lin("#747B84"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.588, 0.0, 0.40)
    base = nb.mix(edge, base, kit.hex_lin("#A6ADB6"), "SCREEN")
    ao = nb.ao(0.12, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.44, 0.0), base, kit.hex_lin("#1F2328"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.52)
    kit.bsdf_set(bsdf, "Metallic", 0.32)
    nb.links.new(nb.bump(nb.noise(co, 15.0, 2.0), 0.05, 0.005), bsdf.inputs["Normal"])
    mats["steel"] = m

    # 2. Deeper Charcoal Gunmetal Steel (recessed footboard panel, shelf back, post caps, gussets)
    m, nb, bsdf = kit.new_material(f"{prefix}_DarkSteel")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.2), 0.30, 0.70), kit.hex_lin("#383E46"), kit.hex_lin("#4D545E"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#7A828C"), "SCREEN")
    ao = nb.ao(0.12, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.44, 0.0), base, kit.hex_lin("#16191D"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.56)
    kit.bsdf_set(bsdf, "Metallic", 0.30)
    mats["dark_steel"] = m

    # 3. Light Steel Rivets & Clock Bells
    m, nb, bsdf = kit.new_material(f"{prefix}_Rivet")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 4.0, 2.0), 0.30, 0.70), kit.hex_lin("#7E838A"), kit.hex_lin("#A6ABB2"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.34)
    kit.bsdf_set(bsdf, "Metallic", 0.78)
    mats["rivet"] = m

    # 4. Military Olive Drawers & Quilted Mattresses
    m, nb, bsdf = kit.new_material(f"{prefix}_OliveDrawer")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.2), 0.28, 0.72), kit.hex_lin("#48523E"), kit.hex_lin("#5C684F"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.32)
    base = nb.mix(edge, base, kit.hex_lin("#7F8C70"), "SCREEN")
    ao = nb.ao(0.11, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.46, 0.0), base, kit.hex_lin("#1E231A"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.58)
    kit.bsdf_set(bsdf, "Metallic", 0.22)
    mats["olive_drawer"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_Mattress")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.2, 2.4), 0.28, 0.72), kit.hex_lin("#505A45"), kit.hex_lin("#657157"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.30)
    base = nb.mix(edge, base, kit.hex_lin("#889478"), "SCREEN")
    ao = nb.ao(0.10, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.46, 0.0), base, kit.hex_lin("#24291E"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.86)
    nb.links.new(nb.bump(nb.noise(co, 22.0, 2.0), 0.07, 0.004), bsdf.inputs["Normal"])
    mats["mattress"] = m

    # 5. Cream Cotton Sheets, Pillows & Ceramic Mug
    m, nb, bsdf = kit.new_material(f"{prefix}_CreamLinen")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.5, 2.0), 0.30, 0.70), kit.hex_lin("#C8C0AE"), kit.hex_lin("#DED7C6"))
    ao = nb.ao(0.10, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.40, 0.0), base, kit.hex_lin("#585247"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.84)
    nb.links.new(nb.bump(nb.noise(co, 26.0, 2.0), 0.04, 0.003), bsdf.inputs["Normal"])
    mats["cream_linen"] = m

    # 6. Folded Muted Slate-Grey Foot Blanket (warm-balanced slate #484E55..#5B626B, strictly 0 cyan!)
    m, nb, bsdf = kit.new_material(f"{prefix}_Blanket")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.2, 2.2), 0.28, 0.72), kit.hex_lin("#484E55"), kit.hex_lin("#5B626B"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.28)
    base = nb.mix(edge, base, kit.hex_lin("#79808A"), "SCREEN")
    ao = nb.ao(0.10, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.46, 0.0), base, kit.hex_lin("#22252A"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.88)
    nb.links.new(nb.bump(nb.noise(co, 24.0, 2.0), 0.06, 0.004), bsdf.inputs["Normal"])
    mats["blanket"] = m

    # 7. Khaki Woven Rug, Border & Folded Towels
    m, nb, bsdf = kit.new_material(f"{prefix}_RugKhaki")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 4.0, 2.4), 0.26, 0.74), kit.hex_lin("#777054"), kit.hex_lin("#8F8766"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.92)
    nb.links.new(nb.bump(nb.noise(co, 32.0, 2.0), 0.10, 0.005), bsdf.inputs["Normal"])
    mats["rug"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_RugBorder")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 4.0, 2.0), 0.30, 0.70), kit.hex_lin("#5A543E"), kit.hex_lin("#6E674E"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.92)
    mats["rug_border"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_TowelGrey")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.6, 2.0), 0.30, 0.70), kit.hex_lin("#7F817B"), kit.hex_lin("#979992"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.90)
    mats["towel_grey"] = m

    # 8. Brass Hardware (Drawer Handles, Alarm Clock) & Terracotta Book Spine
    m, nb, bsdf = kit.new_material(f"{prefix}_Brass")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.4, 2.0), 0.30, 0.70), kit.hex_lin("#B58432"), kit.hex_lin("#DCA84B"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.36)
    kit.bsdf_set(bsdf, "Metallic", 0.76)
    mats["brass"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_BookRed")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 4.0, 2.0), 0.30, 0.70), kit.hex_lin("#7E4232"), kit.hex_lin("#9B5540"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.72)
    mats["book_red"] = m

    # 9. Warm Amber Bedside Lamp Shade (Emissive glow, zero cyan)
    m, nb, bsdf = kit.new_material(f"{prefix}_LampAmber")
    kit.bsdf_set(bsdf, "Base Color", kit.hex_lin("#FFD68A"))
    kit.bsdf_set(bsdf, "Roughness", 0.40)
    kit.bsdf_set(bsdf, "Emission Color", kit.hex_lin("#FFBC54"))
    kit.bsdf_set(bsdf, "Emission Strength", 3.4)
    mats["lamp_amber"] = m

    return mats


def _build_shelving_tower(mats, parent):
    """Builds taller 4-cubby steel headboard shelving tower at West (-X, height=0.61) with props."""
    objs = []
    # Tower footprint: x in [-0.44, -0.22], y in [+0.05, +0.44], z in [0.00, 0.61]
    cx = -0.330
    cy = 0.245
    w_x = 0.220
    d_y = 0.390
    side_t = 0.022
    back_t = 0.024

    objs.append(kit.box("ShelfSideL", (side_t, d_y, 0.608), (-0.429, cy, 0.304), mat=mats["steel"], bevel=0.004, segs=2))
    objs.append(kit.box("ShelfSideR", (side_t, d_y, 0.608), (-0.231, cy, 0.304), mat=mats["steel"], bevel=0.004, segs=2))
    objs.append(kit.box("ShelfBack",  (w_x - 0.018, back_t, 0.600), (cx, 0.428, 0.300), mat=mats["dark_steel"], bevel=0.003, segs=1))

    shelf_zs = (0.014, 0.160, 0.306, 0.452, 0.598)
    for idx, sz in enumerate(shelf_zs):
        objs.append(kit.box(f"ShelfDeck_{idx}", (w_x - 0.014, d_y - 0.014, 0.020), (cx, cy - 0.004, sz), mat=mats["steel"], bevel=0.003, segs=2))
    objs.append(kit.box("ShelfTopCap", (w_x + 0.008, d_y + 0.008, 0.014), (cx, cy, 0.612), mat=mats["dark_steel"], bevel=0.003, segs=2))

    # --- Cubby 1 (Top: z_floor = 0.462): Warm Amber Bedside Lamp brought forward to front lip (y=0.105) ---
    lx, ly, lz = -0.338, 0.105, 0.462
    objs.append(kit.cyl("LampBase", r=0.032, depth=0.014, loc=(lx, ly, lz + 0.007), mat=mats["dark_steel"], verts=14))
    objs.append(kit.cyl("LampStem", r=0.010, depth=0.044, loc=(lx, ly, lz + 0.032), mat=mats["brass"], verts=10))
    # Tapered conical lamp shade
    objs.append(kit.cyl("LampShade", r=0.040, depth=0.054, loc=(lx, ly, lz + 0.074), mat=mats["lamp_amber"], verts=16))
    objs.append(kit.cyl("LampFinial", r=0.010, depth=0.010, loc=(lx, ly, lz + 0.104), mat=mats["brass"], verts=10))

    # --- Cubby 2 (z_floor = 0.316): Cream Ceramic Mug + Stacked Cloth/Books brought forward ---
    objs.append(kit.box("BookBot", (0.072, 0.090, 0.022), (-0.366, 0.112, 0.327), mat=mats["book_red"], bevel=0.003, segs=1))
    objs.append(kit.box("BookTop", (0.066, 0.084, 0.020), (-0.362, 0.115, 0.348), rot=(0.0, 0.0, 0.16), mat=mats["rug"], bevel=0.003, segs=1))
    objs.append(kit.cyl("MugBody", r=0.024, depth=0.042, loc=(-0.292, 0.102, 0.337), mat=mats["cream_linen"], verts=14))
    objs.append(kit.box("MugHandle", (0.015, 0.008, 0.026), (-0.268, 0.102, 0.337), mat=mats["cream_linen"], bevel=0.002, segs=1))

    # --- Cubby 3 (z_floor = 0.170): Twin-Bell Vintage Alarm Clock brought forward facing -Y ---
    ax, ay, az = -0.338, 0.105, 0.170
    objs.append(kit.cyl("ClockBody", r=0.036, depth=0.030, loc=(ax, ay, az + 0.042), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["brass"], verts=16))
    objs.append(kit.cyl("ClockDial", r=0.029, depth=0.006, loc=(ax, ay - 0.014, az + 0.042), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["cream_linen"], verts=16))
    objs.append(kit.cyl("ClockBellL", r=0.014, depth=0.013, loc=(ax - 0.024, ay, az + 0.076), rot=(0.0, -0.45, 0.0), mat=mats["rivet"], verts=12))
    objs.append(kit.cyl("ClockBellR", r=0.014, depth=0.013, loc=(ax + 0.024, ay, az + 0.076), rot=(0.0, 0.45, 0.0), mat=mats["rivet"], verts=12))
    objs.append(kit.box("ClockHandle", (0.030, 0.008, 0.008), (ax, ay, az + 0.085), mat=mats["brass"], bevel=0.002, segs=1))
    objs.append(kit.box("ClockLegL", (0.010, 0.010, 0.016), (ax - 0.020, ay, az + 0.008), mat=mats["brass"], bevel=0.001, segs=1))
    objs.append(kit.box("ClockLegR", (0.010, 0.010, 0.016), (ax + 0.020, ay, az + 0.008), mat=mats["brass"], bevel=0.001, segs=1))

    # --- Cubby 4 (Bottom: z_floor = 0.024): Folded Stack of Grey & Olive Towels brought forward ---
    for ti, (t_mat, t_w, t_d, t_z) in enumerate((
        ("towel_grey", 0.136, 0.132, 0.036),
        ("mattress",   0.130, 0.126, 0.058),
        ("towel_grey", 0.122, 0.118, 0.080),
    )):
        objs.append(kit.box(f"Towel_{ti}", (t_w, t_d, 0.021), (-0.338, 0.118, t_z), mat=mats[t_mat], bevel=0.006, segs=2))

    # Warm real POINT light parented to pivot right in front of top lamp cubby
    pt_data = bpy.data.lights.new("BunkLampLight", type="POINT")
    pt_data.color = (1.0, 0.68, 0.30)
    pt_data.energy = 1.05
    pt_data.shadow_soft_size = 0.055
    pt_obj = bpy.data.objects.new("BunkLampLight", pt_data)
    bpy.context.scene.collection.objects.link(pt_obj)
    pt_obj.location = (lx + 0.02, ly - 0.04, lz + 0.072)
    pt_obj.parent = parent

    _set_flat_shading(objs)
    for o in objs:
        o.parent = parent
    return objs


def _build_bunk_tier(prefix, z_bed, bed_cx, bed_cy, mats, parent):
    """Builds steel rails, 3x4 quilted olive mattress, cream sheet & pillow, and muted slate foot blanket."""
    objs = []
    # Bed interior span: x in [-0.20, +0.36] (len 0.56), y in [+0.064, +0.426] (width 0.362)
    rail_len = 0.575
    objs.append(kit.box(f"{prefix}_RailF", (rail_len, 0.024, 0.036), (bed_cx, 0.064, z_bed - 0.008), mat=mats["steel"], bevel=0.003, segs=2))
    objs.append(kit.box(f"{prefix}_RailB", (rail_len, 0.024, 0.036), (bed_cx, 0.426, z_bed - 0.008), mat=mats["steel"], bevel=0.003, segs=2))
    for rx in (-0.16, 0.00, 0.16, 0.32):
        objs.append(kit.cyl(f"{prefix}_RailRivet_{rx:.2f}", r=0.005, depth=0.005, loc=(rx, 0.051, z_bed - 0.008), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["rivet"], verts=8))

    # Base mattress pan
    objs.append(kit.box(f"{prefix}_MatBase", (0.535, 0.332, 0.032), (bed_cx, bed_cy, z_bed + 0.005), mat=mats["mattress"], bevel=0.006, segs=2))

    # 3x4 quilted olive mattress pads on top (x = -0.185 .. +0.348)
    nx, ny = 4, 3
    pad_w = 0.515 / nx
    pad_d = 0.312 / ny
    x0 = -0.178 + pad_w * 0.5
    y0 = 0.089 + pad_d * 0.5
    for ix in range(nx):
        for iy in range(ny):
            px = x0 + ix * pad_w
            py = y0 + iy * pad_d
            objs.append(
                kit.box(
                    f"{prefix}_Quilt_{ix}_{iy}",
                    (pad_w - 0.009, pad_d - 0.009, 0.018),
                    (px, py, z_bed + 0.025),
                    mat=mats["mattress"],
                    bevel=0.006,
                    segs=2,
                )
            )

    # Cream sheet at headboard end (-X) + plump tilted cream pillow
    objs.append(kit.box(f"{prefix}_Sheet", (0.155, 0.320, 0.015), (-0.114, bed_cy, z_bed + 0.030), mat=mats["cream_linen"], bevel=0.005, segs=2))
    objs.append(kit.box(f"{prefix}_Pillow", (0.102, 0.240, 0.038), (-0.132, bed_cy, z_bed + 0.049), rot=(0.0, -0.14, 0.04), mat=mats["cream_linen"], bevel=0.014, segs=3))

    # Folded warm-balanced muted slate-grey foot blanket at +X foot half
    objs.append(kit.box(f"{prefix}_BlanketTop", (0.208, 0.344, 0.022), (0.244, bed_cy, z_bed + 0.032), mat=mats["blanket"], bevel=0.008, segs=2))
    objs.append(kit.box(f"{prefix}_BlanketFoldF", (0.206, 0.018, 0.040), (0.244, 0.071, z_bed + 0.016), mat=mats["blanket"], bevel=0.006, segs=2))
    objs.append(kit.box(f"{prefix}_BlanketRim", (0.028, 0.340, 0.013), (0.146, bed_cy, z_bed + 0.039), mat=mats["blanket"], bevel=0.004, segs=2))

    _set_flat_shading(objs)
    for o in objs:
        o.parent = parent
    return objs


def _build_bunk_assembly(mats, parent):
    """Builds complete bunk bed assembly (shelves + 4 posts + gussets + bulkhead + rails + ladder + drawers + rug)."""
    objs = []
    objs.extend(_build_shelving_tower(mats, parent))

    bed_cx = 0.078
    bed_cy = 0.245

    # 4 Corner Steel Posts + Caps (left x=-0.202 height=0.56, right x=+0.358 height=0.54)
    post_specs = (
        (-0.202, 0.064, 0.560),
        ( 0.358, 0.064, 0.540),
        (-0.202, 0.426, 0.560),
        ( 0.358, 0.426, 0.540),
    )
    for pi, (px, py, ph) in enumerate(post_specs):
        objs.append(kit.box(f"Post_{pi}", (0.032, 0.032, ph), (px, py, ph * 0.5), mat=mats["steel"], bevel=0.004, segs=2))
        objs.append(kit.box(f"PostCap_{pi}", (0.038, 0.038, 0.014), (px, py, ph + 0.004), mat=mats["dark_steel"], bevel=0.003, segs=2))

    # Chunky riveted steel gusset brackets on visible front (-Y) posts at lower (z=0.145) & upper (z=0.365) joints
    for px in (-0.202, 0.358):
        for gz in (0.137, 0.357):
            objs.append(kit.box(f"Gusset_{px:.2f}_{gz:.2f}", (0.044, 0.014, 0.048), (px, 0.045, gz), mat=mats["dark_steel"], bevel=0.002, segs=1))
            for rdz in (-0.013, 0.013):
                objs.append(kit.cyl(f"GusRivet_{px:.2f}_{gz:.2f}_{rdz:.2f}", r=0.0045, depth=0.005, loc=(px, 0.037, gz + rdz), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["rivet"], verts=8))

    # Thick Enclosed Steel Bulkhead Footboard Cabinet at +X (x = +0.368 .. +0.444, y = +0.052 .. +0.438, z = 0 .. 0.535)
    fx, fw, fd, fh = 0.406, 0.076, 0.386, 0.535
    objs.append(kit.box("FootCabinetBody", (fw, fd, fh), (fx, bed_cy, fh * 0.5), mat=mats["steel"], bevel=0.006, segs=2))
    objs.append(kit.box("FootCabinetPanelOut", (0.014, fd - 0.056, fh - 0.072), (fx + fw * 0.5 - 0.004, bed_cy, fh * 0.5), mat=mats["dark_steel"], bevel=0.003, segs=1))
    objs.append(kit.box("FootCabinetTrimTop", (fw + 0.006, fd + 0.006, 0.016), (fx, bed_cy, fh - 0.008), mat=mats["dark_steel"], bevel=0.003, segs=2))

    # Lower (z_bed = 0.145) & Upper (z_bed = 0.365) Bunk Tiers
    objs.extend(_build_bunk_tier("Low", 0.145, bed_cx, bed_cy, mats, parent))
    objs.extend(_build_bunk_tier("Top", 0.365, bed_cx, bed_cy, mats, parent))

    # Upper Back Double-Bar Guard Rail (y = +0.426, z = 0.435 & 0.485)
    objs.append(kit.box("BackRailLo", (0.556, 0.018, 0.016), (bed_cx, 0.426, 0.435), mat=mats["steel"], bevel=0.004, segs=2))
    objs.append(kit.box("BackRailHi", (0.556, 0.018, 0.016), (bed_cx, 0.426, 0.485), mat=mats["steel"], bevel=0.004, segs=2))

    # Upper Front Double-Bar Safety U-Rail (x = -0.195 .. +0.165, bars at z = 0.425 & 0.475)
    objs.append(kit.box("SafeRailLo", (0.360, 0.018, 0.016), (-0.015, 0.064, 0.425), mat=mats["steel"], bevel=0.004, segs=2))
    objs.append(kit.box("SafeRailHi", (0.360, 0.018, 0.016), (-0.015, 0.064, 0.475), mat=mats["steel"], bevel=0.004, segs=2))
    objs.append(kit.box("SafeRailStrutL", (0.018, 0.018, 0.095), (-0.186, 0.064, 0.432), mat=mats["steel"], bevel=0.004, segs=2))
    objs.append(kit.box("SafeRailStrutR", (0.018, 0.018, 0.095), ( 0.156, 0.064, 0.432), mat=mats["steel"], bevel=0.004, segs=2))

    # Vertical Hooked 4-Rung Steel Ladder (x = +0.195 .. +0.310, y = +0.036, z = 0.075 .. 0.395)
    lad_lx, lad_rx = 0.198, 0.308
    for li, lx in enumerate((lad_lx, lad_rx)):
        objs.append(kit.box(f"LadderRail_{li}", (0.018, 0.018, 0.320), (lx, 0.036, 0.235), mat=mats["steel"], bevel=0.004, segs=2))
        objs.append(kit.box(f"LadderHook_{li}", (0.018, 0.042, 0.016), (lx, 0.052, 0.388), mat=mats["dark_steel"], bevel=0.003, segs=1))
    for ri, rz in enumerate((0.115, 0.195, 0.275, 0.350)):
        objs.append(kit.cyl(f"LadderRung_{ri}", r=0.0085, depth=0.114, loc=(0.253, 0.036, rz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel"], verts=10))

    # 2 Under-Bed Olive Storage Drawers (z = 0.010 .. 0.112) at x = -0.045 & +0.220, flush at y_front = +0.068
    for di, dx in enumerate((-0.045, 0.220)):
        objs.append(kit.box(f"DrawerBody_{di}", (0.252, 0.340, 0.098), (dx, bed_cy, 0.058), mat=mats["olive_drawer"], bevel=0.004, segs=2))
        objs.append(kit.box(f"DrawerFace_{di}", (0.240, 0.016, 0.084), (dx, 0.068, 0.058), mat=mats["olive_drawer"], bevel=0.004, segs=2))
        objs.append(kit.box(f"DrawerHandle_{di}", (0.062, 0.014, 0.012), (dx, 0.054, 0.062), mat=mats["brass"], bevel=0.003, segs=1))

    # Fringed Khaki-Olive Bedside Runner Rug in front of drawers (x = -0.15 .. +0.33, y = -0.22 .. -0.01)
    rug_cx, rug_cy, rug_w, rug_d = 0.090, -0.115, 0.480, 0.210
    objs.append(kit.box("RugBorder", (rug_w, rug_d, 0.006), (rug_cx, rug_cy, 0.003), mat=mats["rug_border"], bevel=0.002, segs=1))
    objs.append(kit.box("RugBody", (rug_w - 0.034, rug_d - 0.034, 0.007), (rug_cx, rug_cy, 0.004), mat=mats["rug"], bevel=0.002, segs=1))
    for fi, fy in enumerate((-0.195, -0.163, -0.131, -0.099, -0.067, -0.035)):
        objs.append(kit.box(f"RugFringeL_{fi}", (0.022, 0.011, 0.004), (rug_cx - rug_w * 0.5 - 0.010, fy, 0.002), mat=mats["cream_linen"], bevel=0.001, segs=1))
        objs.append(kit.box(f"RugFringeR_{fi}", (0.022, 0.011, 0.004), (rug_cx + rug_w * 0.5 + 0.010, fy, 0.002), mat=mats["cream_linen"], bevel=0.001, segs=1))

    _set_flat_shading(objs)
    for o in objs:
        o.parent = parent
    return objs


def _build_catalog_quarters_plinth(mats_room):
    """Builds flush 1x1 concrete quarters slab + dark slate lower tier + right-edge #E8A848 quarters stripe wrap."""
    objs = _track_objects(lambda: (
        kit.box("B1BunkPlinthBot", (1.000, 1.000, 0.036), (0.0, 0.0, -0.052), mat=mats_room["plinth_dark"], bevel=0.004, segs=2),
        kit.box("B1BunkPlinthSeam", (0.992, 0.992, 0.006), (0.0, 0.0, -0.033), mat=mats_room["grout_dark"], bevel=0.002, segs=1),
    ))
    objs.extend(rooms_kit._build_floor_slab("BunkCatFloor", 1.000, 0.000, mats_room, "floor_a", is_tile=False))

    # Quarters #E8A848 stripe along the right (+X) concrete edge wrapping neatly over the +X slab rim
    role_mat = mats_room["role_quarters"]
    objs.append(kit.box("BunkSlabStripeTop", (0.032, 0.996, 0.003), (0.452, 0.0, 0.0015), mat=role_mat, bevel=0.001, segs=1))
    objs.append(kit.box("BunkSlabStripeEdge", (0.004, 0.996, 0.030), (0.499, 0.0, -0.016), mat=role_mat, bevel=0.001, segs=1))
    _set_flat_shading(objs)
    return objs


def render_b1_bunk_bed_sprites(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 136, 114, 68, 70
    scene = setup_sprite_scene_fn(log_w, log_h, origin_y, samples=64)
    scene.cycles.samples = 64
    scene.cycles.max_bounces = 4
    elev_kit._neutralize_cool_world_and_fill(scene)

    mats = build_bunk_materials("B1B")
    mats_room = rooms_kit.build_rooms_materials("B1BR")

    sc_catalog = add_shadow_catcher_fn(size=2.2)
    sc_catalog.location.z = -0.070

    sc_tile = add_shadow_catcher_fn(size=0.96)
    sc_tile.location.z = 0.000

    cat_plinth_objs = _build_catalog_quarters_plinth(mats_room)

    pivot = bpy.data.objects.new("B1BunkPivot", None)
    scene.collection.objects.link(pivot)
    _build_bunk_assembly(mats, pivot)

    def _set_vis(objs, visible):
        for o in objs:
            o.hide_render = not visible

    out = {}
    variants = (
        ("b1_bunk_bed",    True,  0.0),
        ("b1_bunk_bed_d0", False, 0.0),
        ("b1_bunk_bed_d1", False, math.pi * 0.5),
        ("b1_bunk_bed_d2", False, math.pi),
        ("b1_bunk_bed_d3", False, math.pi * 1.5),
    )

    for key, is_catalog, rot_z in variants:
        _set_vis(cat_plinth_objs, is_catalog)
        sc_catalog.hide_render = not is_catalog
        sc_tile.hide_render = is_catalog
        pivot.rotation_euler = (0.0, 0.0, rot_z)
        bpy.context.view_layer.update()
        out_path = os.path.join(out_dir, f"{key}.webp")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        out[key] = {
            "src": asset_rel + f"{key}.webp",
            "logW": log_w,
            "logH": log_h,
            "originX": origin_x,
            "originY": origin_y,
        }

    return out
