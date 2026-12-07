"""High-detail #153 B1 Tactical Corridor Tiles builder (9 sprites).

Faithful to:
  - share/design/underground/b1_corridor_perm_concept.jpg (Permanent 3x3 hub ring w/ solid bolted amber frame)
  - share/design/underground/b1_corridor_conn_concept.jpg (Connected player corridor w/ amber L-corners & dashes)
  - share/design/underground/b1_corridor_disc_concept.jpg (Disconnected corridor w/ crimson caution hazard stripes)

Generates 9 4x RGBA WebP sprites (528x408, logW=132, logH=102, originX=66, originY=60):
  Catalog cutaway sprites (3-tier slate plinth + North/West modular concrete bunker curb walls):
    b1_corridor_perm, b1_corridor_conn, b1_corridor_disc
  In-game B1 grid floor tile sprites (plinth-free 1x1 diamond footprint, X & Y hallway orientations):
    b1_tile_corridor_perm_y, b1_tile_corridor_perm_x,
    b1_tile_corridor_conn_y, b1_tile_corridor_conn_x,
    b1_tile_corridor_disc_y, b1_tile_corridor_disc_x

Strict semantic color rule (AGENTS.md 3.3):
  - Zero #5EF2FF cyan anywhere; neutral-warm lighting + neutral-slate/amber/crimson palette.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

import miniature_kit as kit
import b1_elevator_builder_153 as elev_kit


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


def build_corridor_materials(prefix="B1C"):
    """Neutral-warm steel grating, concrete cutaway curbs, bolted amber & crimson hazard shaders (0 cyan)."""
    mats = {}

    # 1. Plinth & Recessed Dark Groove Pit
    m, nb, bsdf = kit.new_material(f"{prefix}_PlinthDark")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.4, 2.2), 0.30, 0.70), kit.hex_lin("#262A30"), kit.hex_lin("#353A42"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.32)
    base = nb.mix(edge, base, kit.hex_lin("#585F68"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.78)
    kit.bsdf_set(bsdf, "Metallic", 0.16)
    mats["plinth_dark"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_PlinthRim")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.2), 0.30, 0.70), kit.hex_lin("#393F47"), kit.hex_lin("#4C535D"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#727984"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.76)
    kit.bsdf_set(bsdf, "Metallic", 0.16)
    mats["plinth_rim"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_PitDark")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.30, 0.70), kit.hex_lin("#121519"), kit.hex_lin("#1C2026"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.88)
    mats["pit_dark"] = m

    # 2. Cutaway Bunker Curb Concrete Walls & Recessed Slot
    m, nb, bsdf = kit.new_material(f"{prefix}_WallConc")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.4), 0.28, 0.72), kit.hex_lin("#5E646B"), kit.hex_lin("#7B828A"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.585, 0.0, 0.40)
    base = nb.mix(edge, base, kit.hex_lin("#A9AFB6"), "SCREEN")
    ao = nb.ao(0.14, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.50, 0.0), base, kit.hex_lin("#22252A"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.78)
    nb.links.new(nb.bump(nb.noise(co, 12.0, 2.0), 0.08, 0.006), bsdf.inputs["Normal"])
    mats["wall_conc"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_WallSlot")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.2, 2.0), 0.30, 0.70), kit.hex_lin("#3A3F46"), kit.hex_lin("#4B5159"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.84)
    mats["wall_slot"] = m

    # 3. Outer Deck Slate Frame, Chamfered Armor Plates, Slotted Grate & Rivets
    m, nb, bsdf = kit.new_material(f"{prefix}_DeckSlate")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.2), 0.28, 0.72), kit.hex_lin("#42474E"), kit.hex_lin("#565D66"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.32)
    base = nb.mix(edge, base, kit.hex_lin("#7C838C"), "SCREEN")
    ao = nb.ao(0.12, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.44, 0.0), base, kit.hex_lin("#1A1D21"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.74)
    kit.bsdf_set(bsdf, "Metallic", 0.18)
    mats["deck_slate"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_ArmorPlate")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.2), 0.28, 0.72), kit.hex_lin("#363B42"), kit.hex_lin("#4B525B"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.585, 0.0, 0.42)
    base = nb.mix(edge, base, kit.hex_lin("#828992"), "SCREEN")
    ao = nb.ao(0.12, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.50, 0.0), base, kit.hex_lin("#14171A"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.50)
    kit.bsdf_set(bsdf, "Metallic", 0.58)
    mats["armor_plate"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_GrateRib")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.4, 2.0), 0.30, 0.70), kit.hex_lin("#4A515A"), kit.hex_lin("#646C76"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.59, 0.0, 0.38)
    base = nb.mix(edge, base, kit.hex_lin("#949BA4"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.46)
    kit.bsdf_set(bsdf, "Metallic", 0.64)
    mats["grate_rib"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_RivetSteel")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.6, 2.0), 0.30, 0.70), kit.hex_lin("#787F87"), kit.hex_lin("#9CA3AC"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.36)
    kit.bsdf_set(bsdf, "Metallic", 0.76)
    mats["rivet_steel"] = m

    # 4. Warm Amber Trim (Perm bolted rim & Conn guide dashes)
    m, nb, bsdf = kit.new_material(f"{prefix}_AmberTrim")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.2), 0.28, 0.72), kit.hex_lin("#B87422"), kit.hex_lin("#E29B3B"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#F5BC68"), "SCREEN")
    ao = nb.ao(0.10, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.44, 0.0), base, kit.hex_lin("#4F300D"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.54)
    kit.bsdf_set(bsdf, "Metallic", 0.18)
    mats["amber_trim"] = m

    # 5. Disconnected Corridor Crimson Caution Stripes
    m, nb, bsdf = kit.new_material(f"{prefix}_DiscHazard")
    co = nb.coord("Object")
    x, y, _z = nb.sep(co)
    diag = nb.math("ADD", x, nb.math("MULTIPLY", y, 1.15))
    phase = nb.math("FRACT", nb.math("MULTIPLY", diag, 15.5))
    stripe = nb.mr(phase, 0.52, 0.56, 0.0, 1.0)
    col = nb.mix(stripe, kit.hex_lin("#3A3F47"), kit.hex_lin("#CA4343"))
    ao = nb.ao(0.10, samples=4)
    col = nb.mix(nb.mr(ao, 0.0, 1.0, 0.40, 0.0), col, kit.hex_lin("#191B1E"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.62)
    kit.bsdf_set(bsdf, "Metallic", 0.14)
    mats["disc_hazard"] = m

    return mats


def _build_dogleg_plate(name, sx, sy, z0, thick, mat):
    """Create one chamfered dogleg armored deck plate with watertight extruded prism."""
    pts = (
        (0.094, 0.008),
        (0.094, 0.135),
        (0.132, 0.175),
        (0.132, 0.314),
        (0.290, 0.314),
        (0.314, 0.290),
        (0.314, 0.008),
    )
    bm = bmesh.new()
    verts = [bm.verts.new((sx * px, sy * py, z0)) for px, py in pts]
    face = bm.faces.new(verts)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    for v in [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]:
        v.co.z += thick
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0025, segments=1, affect="EDGES", clamp_overlap=True)
    obj = kit.mesh_obj(name, bm, mat, smooth=False)
    _set_flat_shading([obj])
    return obj


def _build_shared_grating_core(prefix, z_base, mats, parent=None):
    """Recessed dark pit, central slotted steel grate along Y, and 4 bolted dogleg plates."""
    objs = []
    # Sub-pit dark steel floor liner
    objs.append(kit.box(f"{prefix}_Pit", (0.65, 0.65, 0.008), (0.0, 0.0, z_base + 0.004), mat=mats["pit_dark"], bevel=0.001, segs=1))

    # Central slotted grate rails along Y
    z_rail = z_base + 0.011
    for sx in (-1.0, 1.0):
        objs.append(kit.box(f"{prefix}_GrateRail_{int(sx)}", (0.022, 0.634, 0.012), (sx * 0.077, 0.0, z_rail), mat=mats["armor_plate"], bevel=0.002, segs=1))
        for ry in (-0.290, 0.290):
            objs.append(kit.cyl(f"{prefix}_RailBolt_{int(sx)}_{ry:.2f}", r=0.006, depth=0.005, loc=(sx * 0.077, ry, z_rail + 0.007), mat=mats["rivet_steel"], verts=8))
    for sy in (-1.0, 1.0):
        objs.append(kit.box(f"{prefix}_GrateCap_{int(sy)}", (0.176, 0.024, 0.012), (0.0, sy * 0.305, z_rail), mat=mats["armor_plate"], bevel=0.002, segs=1))

    # 15 transverse steel grate ribs creating 16 recessed air slots
    for ri in range(15):
        ry = -0.273 + ri * 0.039
        objs.append(kit.box(f"{prefix}_GrateRib_{ri}", (0.132, 0.020, 0.009), (0.0, ry, z_base + 0.012), mat=mats["grate_rib"], bevel=0.0015, segs=1))

    # 4 chamfered dogleg armor deck plates + perimeter hex rivets
    plate_z0 = z_base + 0.006
    plate_h = 0.012
    rivet_offsets = (
        (0.114, 0.032),
        (0.154, 0.288),
        (0.286, 0.286),
        (0.292, 0.160),
        (0.292, 0.032),
    )
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            objs.append(_build_dogleg_plate(f"{prefix}_Plate_{int(sx)}_{int(sy)}", sx, sy, plate_z0, plate_h, mats["armor_plate"]))
            for ri, (rx, ry) in enumerate(rivet_offsets):
                objs.append(kit.cyl(f"{prefix}_PlR_{int(sx)}_{int(sy)}_{ri}", r=0.0062, depth=0.0045, loc=(sx * rx, sy * ry, plate_z0 + plate_h + 0.0015), mat=mats["rivet_steel"], verts=6))

    _set_flat_shading(objs)
    if parent:
        for o in objs:
            o.parent = parent
    return objs


def _build_border_ring(prefix, w_outer, z_base, h_slab, mode, mats, show_walls=False, parent=None):
    """Build outer deck frame around central 0.65x0.65 grating pit for perm/conn/disc + optional cutaway walls."""
    objs = []
    # 4 outer slate border bars around [-0.326, +0.326] out to +-w_outer*0.5
    inner_half = 0.326
    outer_half = w_outer * 0.5
    bar_w = outer_half - inner_half
    bar_mid = (outer_half + inner_half) * 0.5
    zc = z_base + h_slab * 0.5

    objs.append(kit.box(f"{prefix}_BorderN", (w_outer, bar_w, h_slab), (0.0,  bar_mid, zc), mat=mats["deck_slate"], bevel=0.003, segs=2))
    objs.append(kit.box(f"{prefix}_BorderS", (w_outer, bar_w, h_slab), (0.0, -bar_mid, zc), mat=mats["deck_slate"], bevel=0.003, segs=2))
    objs.append(kit.box(f"{prefix}_BorderE", (bar_w, inner_half * 2.0, h_slab), ( bar_mid, 0.0, zc), mat=mats["deck_slate"], bevel=0.003, segs=2))
    objs.append(kit.box(f"{prefix}_BorderW", (bar_w, inner_half * 2.0, h_slab), (-bar_mid, 0.0, zc), mat=mats["deck_slate"], bevel=0.003, segs=2))

    # Thin dark inner lip framing the 0.65x0.65 recessed bay
    lip_z = z_base + h_slab + 0.001
    objs.append(kit.box(f"{prefix}_LipN", (0.674, 0.012, 0.004), (0.0,  0.331, lip_z), mat=mats["pit_dark"], bevel=0.001, segs=1))
    objs.append(kit.box(f"{prefix}_LipS", (0.674, 0.012, 0.004), (0.0, -0.331, lip_z), mat=mats["pit_dark"], bevel=0.001, segs=1))
    objs.append(kit.box(f"{prefix}_LipE", (0.012, 0.652, 0.004), ( 0.331, 0.0, lip_z), mat=mats["pit_dark"], bevel=0.001, segs=1))
    objs.append(kit.box(f"{prefix}_LipW", (0.012, 0.652, 0.004), (-0.331, 0.0, lip_z), mat=mats["pit_dark"], bevel=0.001, segs=1))

    z_trim = z_base + h_slab + 0.0025
    if mode == "perm":
        # Continuous bolted warm-amber frame rails + 4 bolted corner gusset plates
        in_r = 0.336
        out_r = 0.402
        rw = out_r - in_r
        rm = (out_r + in_r) * 0.5
        objs.append(kit.box(f"{prefix}_AmberN", (in_r * 2.0 - 0.010, rw, 0.007), (0.0,  rm, z_trim), mat=mats["amber_trim"], bevel=0.002, segs=1))
        objs.append(kit.box(f"{prefix}_AmberS", (in_r * 2.0 - 0.010, rw, 0.007), (0.0, -rm, z_trim), mat=mats["amber_trim"], bevel=0.002, segs=1))
        objs.append(kit.box(f"{prefix}_AmberE", (rw, in_r * 2.0 - 0.010, 0.007), ( rm, 0.0, z_trim), mat=mats["amber_trim"], bevel=0.002, segs=1))
        objs.append(kit.box(f"{prefix}_AmberW", (rw, in_r * 2.0 - 0.010, 0.007), (-rm, 0.0, z_trim), mat=mats["amber_trim"], bevel=0.002, segs=1))
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                cx = sx * rm
                cy = sy * rm
                objs.append(kit.box(f"{prefix}_CornerCap_{int(sx)}_{int(sy)}", (0.078, 0.078, 0.009), (cx, cy, z_trim + 0.001), mat=mats["amber_trim"], bevel=0.002, segs=1))
                objs.append(kit.cyl(f"{prefix}_CornerBolt_{int(sx)}_{int(sy)}", r=0.016, depth=0.007, loc=(cx, cy, z_trim + 0.0075), mat=mats["rivet_steel"], verts=14))
    elif mode == "conn":
        # 4 L-shaped amber corner brackets + 5 amber guide dashes per side
        d_off = 0.382
        dash_w = 0.022
        dash_h = 0.004
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                objs.append(kit.box(f"{prefix}_LBarX_{int(sx)}_{int(sy)}", (0.074, dash_w, dash_h), (sx * (d_off - 0.026), sy * d_off, z_trim), mat=mats["amber_trim"], bevel=0.001, segs=1))
                objs.append(kit.box(f"{prefix}_LBarY_{int(sx)}_{int(sy)}", (dash_w, 0.074, dash_h), (sx * d_off, sy * (d_off - 0.026), z_trim), mat=mats["amber_trim"], bevel=0.001, segs=1))
        for di, u in enumerate((-0.216, -0.108, 0.0, 0.108, 0.216)):
            objs.append(kit.box(f"{prefix}_DashN_{di}", (0.062, dash_w, dash_h), (u,  d_off, z_trim), mat=mats["amber_trim"], bevel=0.001, segs=1))
            objs.append(kit.box(f"{prefix}_DashS_{di}", (0.062, dash_w, dash_h), (u, -d_off, z_trim), mat=mats["amber_trim"], bevel=0.001, segs=1))
            objs.append(kit.box(f"{prefix}_DashE_{di}", (dash_w, 0.062, dash_h), ( d_off, u, z_trim), mat=mats["amber_trim"], bevel=0.001, segs=1))
            objs.append(kit.box(f"{prefix}_DashW_{di}", (dash_w, 0.062, dash_h), (-d_off, u, z_trim), mat=mats["amber_trim"], bevel=0.001, segs=1))
    else:  # disc
        # Diagonal crimson caution hazard band around perimeter
        in_r = 0.340
        out_r = 0.418
        hw = out_r - in_r
        hm = (out_r + in_r) * 0.5
        objs.append(kit.box(f"{prefix}_HazN", (out_r * 2.0, hw, 0.004), (0.0,  hm, z_trim), mat=mats["disc_hazard"], bevel=0.001, segs=1))
        objs.append(kit.box(f"{prefix}_HazS", (out_r * 2.0, hw, 0.004), (0.0, -hm, z_trim), mat=mats["disc_hazard"], bevel=0.001, segs=1))
        objs.append(kit.box(f"{prefix}_HazE", (hw, in_r * 2.0, 0.004), ( hm, 0.0, z_trim), mat=mats["disc_hazard"], bevel=0.001, segs=1))
        objs.append(kit.box(f"{prefix}_HazW", (hw, in_r * 2.0, 0.004), (-hm, 0.0, z_trim), mat=mats["disc_hazard"], bevel=0.001, segs=1))

    if show_walls:
        # Cutaway segmented concrete bunker curb walls along West (-X) and North (+Y) edges
        wz0 = z_base + h_slab
        wh = 0.122
        wzc = wz0 + wh * 0.5
        w_t = 0.082
        w_edge = outer_half - w_t * 0.5  # 0.459

        # Back corner L-post at (-w_edge, +w_edge)
        objs.append(kit.box(f"{prefix}_WallCorner", (w_t, w_t, wh), (-w_edge, w_edge, wzc), mat=mats["wall_conc"], bevel=0.006, segs=2))

        # 2 modular wall blocks + 1 sloped/chamfered front end cap along West (-X) and North (+Y)
        west_y = (0.285, 0.000, -0.285)
        for bi, cy in enumerate(west_y):
            bh = wh if bi < 2 else wh * 0.92
            bzc = wz0 + bh * 0.5
            objs.append(kit.box(f"{prefix}_WallW_{bi}", (w_t, 0.272, bh), (-w_edge, cy, bzc), mat=mats["wall_conc"], bevel=0.006, segs=2))
            objs.append(kit.box(f"{prefix}_WallWSlot_{bi}", (0.012, 0.186, bh * 0.42), (-w_edge + w_t * 0.46, cy, bzc + 0.008), mat=mats["wall_slot"], bevel=0.002, segs=1))
        # Front-left sloped end shoulder
        objs.append(kit.box(f"{prefix}_WallWCap", (w_t * 0.92, 0.072, wh * 0.66), (-w_edge, -0.448, wz0 + wh * 0.33), mat=mats["wall_conc"], bevel=0.008, segs=2))

        north_x = (-0.285, 0.000, 0.285)
        for bi, cx in enumerate(north_x):
            bh = wh if bi < 2 else wh * 0.92
            bzc = wz0 + bh * 0.5
            objs.append(kit.box(f"{prefix}_WallN_{bi}", (0.272, w_t, bh), (cx, w_edge, bzc), mat=mats["wall_conc"], bevel=0.006, segs=2))
            objs.append(kit.box(f"{prefix}_WallNSlot_{bi}", (0.186, 0.012, bh * 0.42), (cx, w_edge - w_t * 0.46, bzc + 0.008), mat=mats["wall_slot"], bevel=0.002, segs=1))
        objs.append(kit.box(f"{prefix}_WallNCap", (0.072, w_t * 0.92, wh * 0.66), (0.448, w_edge, wz0 + wh * 0.33), mat=mats["wall_conc"], bevel=0.008, segs=2))

    _set_flat_shading(objs)
    if parent:
        for o in objs:
            o.parent = parent
    return objs


def render_b1_corridor_sprites(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 132, 102, 66, 60
    scene = setup_sprite_scene_fn(log_w, log_h, origin_y, samples=96)
    elev_kit._neutralize_cool_world_and_fill(scene)
    mats = build_corridor_materials("B1C")

    sc_catalog = add_shadow_catcher_fn(size=2.4)

    # 3-tier recessed-groove dark slate plinth (z = -0.106 .. 0.000) for catalog cards only
    plinth_objs = _track_objects(lambda: (
        kit.box("B1CorrPlinthBot", (1.00, 1.00, 0.034), (0.0, 0.0, -0.089), mat=mats["plinth_dark"], bevel=0.006, segs=2),
        kit.box("B1CorrPlinthWaist", (0.90, 0.90, 0.034), (0.0, 0.0, -0.055), mat=mats["pit_dark"], bevel=0.004, segs=1),
        kit.box("B1CorrPlinthTop", (1.00, 1.00, 0.038), (0.0, 0.0, -0.019), mat=mats["plinth_rim"], bevel=0.006, segs=2),
    ))
    _set_flat_shading(plinth_objs)

    # Shared catalog grating core (z = 0.002 .. 0.022) + 3 catalog trim rings (show_walls=True)
    cat_shared = _build_shared_grating_core("CatCore", 0.002, mats)
    cat_perm = _build_border_ring("CatPerm", 1.000, 0.000, 0.022, "perm", mats, show_walls=True)
    cat_conn = _build_border_ring("CatConn", 1.000, 0.000, 0.022, "conn", mats, show_walls=True)
    cat_disc = _build_border_ring("CatDisc", 1.000, 0.000, 0.022, "disc", mats, show_walls=True)

    # In-game tile pivot (rotates 0 for Y axis, 90 deg for X axis) + 1.012x1.012 floor assemblies
    tile_pivot = bpy.data.objects.new("B1CorrTilePivot", None)
    scene.collection.objects.link(tile_pivot)
    tile_shared = _build_shared_grating_core("TileCore", -0.003, mats, parent=tile_pivot)
    tile_perm = _build_border_ring("TilePerm", 1.012, 0.000, 0.015, "perm", mats, show_walls=False, parent=tile_pivot)
    tile_conn = _build_border_ring("TileConn", 1.012, 0.000, 0.015, "conn", mats, show_walls=False, parent=tile_pivot)
    tile_disc = _build_border_ring("TileDisc", 1.012, 0.000, 0.015, "disc", mats, show_walls=False, parent=tile_pivot)

    all_mode_groups = (cat_perm, cat_conn, cat_disc, tile_perm, tile_conn, tile_disc)

    def _set_vis(objs, visible):
        for o in objs:
            o.hide_render = not visible

    variants = (
        ("b1_corridor_perm", cat_perm, True, True, 0.0),
        ("b1_corridor_conn", cat_conn, True, True, 0.0),
        ("b1_corridor_disc", cat_disc, True, True, 0.0),
        ("b1_tile_corridor_perm_y", tile_perm, False, False, 0.0),
        ("b1_tile_corridor_perm_x", tile_perm, False, False, math.pi * 0.5),
        ("b1_tile_corridor_conn_y", tile_conn, False, False, 0.0),
        ("b1_tile_corridor_conn_x", tile_conn, False, False, math.pi * 0.5),
        ("b1_tile_corridor_disc_y", tile_disc, False, False, 0.0),
        ("b1_tile_corridor_disc_x", tile_disc, False, False, math.pi * 0.5),
    )

    out = {}
    for key, active_trim, is_catalog, show_shadow, rot_z in variants:
        for grp in all_mode_groups:
            _set_vis(grp, grp is active_trim)
        _set_vis(plinth_objs, is_catalog)
        _set_vis(cat_shared, is_catalog)
        _set_vis(tile_shared, not is_catalog)
        tile_pivot.rotation_euler = (0.0, 0.0, rot_z)
        sc_catalog.hide_render = not show_shadow
        sc_catalog.location.z = -0.106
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
