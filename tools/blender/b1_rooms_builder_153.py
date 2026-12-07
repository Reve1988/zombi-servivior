"""High-detail #153 B1 Precast Cutaway Rooms & Tactical Concrete Floor Tiles (9 sprites).

Faithful to:
  - share/design/underground/b1_rooms_concept.jpg (flush 2-tier slate+concrete cutaway slab,
    monolithic brushed concrete floor, inset floor role stripe, 2 long precast cladding panels
    per North/West wall separated by 1 central vertical seam, dark kick-plinth wrapping cutaway
    ends, continuous role wall stripe & 4 corner form-tie dimples per panel)
  - share/design/underground/b1_underground_base_concept.jpg (seamless concrete floor tiling)

Generates 9 4x RGBA WebP sprites (528x424, logW=132, logH=106, originX=66, originY=63):
  7 Cutaway Room Showcase & B1 Build-Deck Sprites:
    b1_room_quarters      (#E8A848 amber)
    b1_room_lounge        (#4ADE80 sage green)
    b1_room_research_lab  (#C084FC violet)
    b1_room_supply_depot  (#D49A5A warm tan)
    b1_room_power_vault   (#E07A38 copper orange)
    b1_room_hydroponics   (#22C55E emerald)
    b1_room_armory        (#F97316 safety orange)
  2 Seamless In-Game Precast Concrete Floor Slabs (plinth-free 1.012x1.012):
    b1_tile_room_floor_a  (checker A)
    b1_tile_room_floor_b  (checker B)

Strict semantic color rule (AGENTS.md 3.3):
  - Zero #5EF2FF cyan anywhere; neutral-warm concrete & lighting via _neutralize_cool_world_and_fill.
"""

import math
import os
import bpy

import miniature_kit as kit
import b1_elevator_builder_153 as elev_kit


ROOM_ROLES = (
    ("quarters",     "#E8A848"),
    ("lounge",       "#4ADE80"),
    ("research_lab", "#C084FC"),
    ("supply_depot", "#D49A5A"),
    ("power_vault",  "#E07A38"),
    ("hydroponics",  "#22C55E"),
    ("armory",       "#F97316"),
)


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


def _hex_shift(hex_str, mul=1.0, add=0):
    s = hex_str.lstrip("#")
    vals = []
    for i in (0, 2, 4):
        v = int(int(s[i:i + 2], 16) * mul + add)
        vals.append(max(0, min(255, v)))
    return "#{:02X}{:02X}{:02X}".format(*vals)


def build_rooms_materials(prefix="B1R"):
    """Neutral-warm precast concrete, dark slate plinth, steel form-tie bolts & 7 role stripes."""
    mats = {}

    # 1. Flush Dark Slate Plinth, Seam Grout & Wall Baseboard Kick-Plinth
    m, nb, bsdf = kit.new_material(f"{prefix}_PlinthDark")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.4, 2.2), 0.30, 0.70), kit.hex_lin("#24282E"), kit.hex_lin("#333841"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.28)
    base = nb.mix(edge, base, kit.hex_lin("#585E68"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.80)
    kit.bsdf_set(bsdf, "Metallic", 0.14)
    mats["plinth_dark"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_GroutDark")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.2, 2.0), 0.30, 0.70), kit.hex_lin("#171A1F"), kit.hex_lin("#21262D"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.90)
    mats["grout_dark"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_KickPlinth")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.2), 0.30, 0.70), kit.hex_lin("#2D3239"), kit.hex_lin("#3C424B"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.28)
    base = nb.mix(edge, base, kit.hex_lin("#606770"), "SCREEN")
    ao = nb.ao(0.10, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.40, 0.0), base, kit.hex_lin("#171A1E"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.74)
    kit.bsdf_set(bsdf, "Metallic", 0.14)
    mats["kick_plinth"] = m

    # 2. Monolithic Brushed Precast Concrete Floor Slabs (Checker A slightly lighter, Checker B subtly deeper)
    for key, c_lo, c_hi, c_edge in (
        ("floor_a", "#6D7278", "#81868C", "#A5AAB0"),
        ("floor_b", "#62676E", "#747980", "#989DA4"),
    ):
        m, nb, bsdf = kit.new_material(f"{prefix}_{key}")
        co = nb.coord("Object")
        base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.4), 0.26, 0.74), kit.hex_lin(c_lo), kit.hex_lin(c_hi))
        speck = nb.mr(nb.noise(nb.vmath("ADD", co, (2.3, -1.9, 0.4)), 14.0, 2.0), 0.62, 0.78, 0.0, 0.20)
        base = nb.mix(speck, base, kit.hex_lin("#50545A"))
        edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.588, 0.0, 0.36)
        base = nb.mix(edge, base, kit.hex_lin(c_edge), "SCREEN")
        ao = nb.ao(0.12, samples=4)
        base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.44, 0.0), base, kit.hex_lin("#1D2024"))
        nb.links.new(base, bsdf.inputs["Base Color"])
        kit.bsdf_set(bsdf, "Roughness", 0.78)
        nb.links.new(nb.bump(nb.noise(co, 15.0, 2.0), 0.06, 0.004), bsdf.inputs["Normal"])
        mats[key] = m

    # 3. Cutaway Precast Cladding Walls
    m, nb, bsdf = kit.new_material(f"{prefix}_WallConc")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.4), 0.28, 0.74), kit.hex_lin("#747980"), kit.hex_lin("#8C9198"))
    stain = nb.mr(nb.noise(nb.vmath("ADD", co, (-1.4, 2.7, 0.8)), 5.5, 2.0), 0.65, 0.80, 0.0, 0.20)
    base = nb.mix(stain, base, kit.hex_lin("#565B61"))
    edge = nb.mr(nb.geom("Pointiness"), 0.511, 0.584, 0.0, 0.40)
    base = nb.mix(edge, base, kit.hex_lin("#B7BCC2"), "SCREEN")
    ao = nb.ao(0.13, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.46, 0.0), base, kit.hex_lin("#1F2227"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.76)
    nb.links.new(nb.bump(nb.noise(co, 13.0, 2.0), 0.07, 0.005), bsdf.inputs["Normal"])
    mats["wall_conc"] = m

    # 4. Subtle Recessed Form-Tie Steel Bolts
    m, nb, bsdf = kit.new_material(f"{prefix}_BoltSteel")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 4.0, 2.0), 0.30, 0.70), kit.hex_lin("#4B5058"), kit.hex_lin("#6A6F77"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.44)
    kit.bsdf_set(bsdf, "Metallic", 0.66)
    mats["bolt_steel"] = m

    # 5. Seven Role Accent Painted Stripes
    for role, accent_hex in ROOM_ROLES:
        m, nb, bsdf = kit.new_material(f"{prefix}_Role_{role}")
        co = nb.coord("Object")
        lo_hex = _hex_shift(accent_hex, mul=0.80)
        hi_hex = _hex_shift(accent_hex, mul=1.06, add=10)
        edge_hex = _hex_shift(accent_hex, mul=1.18, add=26)
        base = nb.mix(nb.mr(nb.noise(co, 3.2, 2.2), 0.28, 0.72), kit.hex_lin(lo_hex), kit.hex_lin(hi_hex))
        edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.28)
        base = nb.mix(edge, base, kit.hex_lin(edge_hex), "SCREEN")
        ao = nb.ao(0.10, samples=4)
        base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.36, 0.0), base, kit.hex_lin(_hex_shift(accent_hex, mul=0.35)))
        nb.links.new(base, bsdf.inputs["Base Color"])
        kit.bsdf_set(bsdf, "Roughness", 0.50)
        kit.bsdf_set(bsdf, "Metallic", 0.14)
        mats[f"role_{role}"] = m

    return mats


def _build_floor_slab(prefix, span, z_top, mats, floor_mat_key, is_tile=False):
    """Builds a smooth monolithic brushed precast concrete floor slab (flush top at z_top)."""
    slab_h = 0.022 if is_tile else 0.032
    objs = [
        kit.box(
            f"{prefix}_Mono",
            (span, span, slab_h),
            (0.0, 0.0, z_top - slab_h * 0.5),
            mat=mats[floor_mat_key],
            bevel=0.004,
            segs=2,
        )
    ]
    _set_flat_shading(objs)
    return objs


def _build_cutaway_walls(prefix, mats):
    """Builds North (+Y) & West (-X) 2-panel-per-wall precast cutaway cladding walls w/ dark kick-plinth."""
    objs = []
    outer_half = 0.500
    w_t = 0.066
    w_edge = outer_half - w_t * 0.5  # 0.467
    kick_h = 0.048
    upper_h = 0.188
    kick_zc = kick_h * 0.5            # 0.024
    upper_zc = kick_h + upper_h * 0.5  # 0.142
    wh = kick_h + upper_h             # 0.236

    # Back corner post at (-w_edge, +w_edge): dark kick-plinth base + upper precast concrete
    objs.append(kit.box(f"{prefix}_CornerKick", (w_t, w_t, kick_h), (-w_edge, w_edge, kick_zc), mat=mats["kick_plinth"], bevel=0.004, segs=2))
    objs.append(kit.box(f"{prefix}_CornerUpper", (w_t, w_t, upper_h), (-w_edge, w_edge, upper_zc), mat=mats["wall_conc"], bevel=0.006, segs=2))

    # Two long panels per wall separated by 1 crisp central vertical expansion seam at 0.000
    # Back panel: 0.434 -> 0.006 (len 0.428, mid 0.220)
    # Front panel: -0.006 -> -0.496 (len 0.490, mid -0.251) flush to slab edge
    panels = (
        ("Back",  0.428,  0.220),
        ("Front", 0.490, -0.251),
    )

    # Central dark vertical seam filler along both walls
    objs.append(kit.box(f"{prefix}_SeamW", (w_t * 0.72, 0.016, wh - 0.010), (-w_edge, 0.0, wh * 0.5), mat=mats["grout_dark"], bevel=0.001, segs=1))
    objs.append(kit.box(f"{prefix}_SeamN", (0.016, w_t * 0.72, wh - 0.010), (0.0, w_edge, wh * 0.5), mat=mats["grout_dark"], bevel=0.001, segs=1))

    for label, p_len, coord in panels:
        # West wall panel at x = -w_edge, y = coord (interior face +X, cutaway cap wraps cleanly)
        cy = coord
        objs.append(kit.box(f"{prefix}_WallWKick_{label}", (w_t + 0.003, p_len, kick_h), (-w_edge + 0.0015, cy, kick_zc), mat=mats["kick_plinth"], bevel=0.005, segs=2))
        objs.append(kit.box(f"{prefix}_WallWUp_{label}", (w_t, p_len, upper_h), (-w_edge, cy, upper_zc), mat=mats["wall_conc"], bevel=0.006, segs=2))
        # 4 subtle corner form-tie bolt dimples on upper interior face (+X)
        for by in (cy - (p_len * 0.5 - 0.032), cy + (p_len * 0.5 - 0.032)):
            for bz in (0.094, 0.204):
                objs.append(
                    kit.cyl(
                        f"{prefix}_BoltW_{label}_{by:.2f}_{bz:.2f}",
                        r=0.0055,
                        depth=0.004,
                        loc=(-w_edge + w_t * 0.5 + 0.0008, by, bz),
                        rot=(0.0, math.pi * 0.5, 0.0),
                        mat=mats["bolt_steel"],
                        verts=8,
                    )
                )

        # North wall panel at x = -coord, y = +w_edge (interior face -Y, cutaway cap wraps cleanly)
        cx = -coord
        objs.append(kit.box(f"{prefix}_WallNKick_{label}", (p_len, w_t + 0.003, kick_h), (cx, w_edge - 0.0015, kick_zc), mat=mats["kick_plinth"], bevel=0.005, segs=2))
        objs.append(kit.box(f"{prefix}_WallNUp_{label}", (p_len, w_t, upper_h), (cx, w_edge, upper_zc), mat=mats["wall_conc"], bevel=0.006, segs=2))
        # 4 subtle corner form-tie bolt dimples on upper interior face (-Y)
        for bx in (cx - (p_len * 0.5 - 0.032), cx + (p_len * 0.5 - 0.032)):
            for bz in (0.094, 0.204):
                objs.append(
                    kit.cyl(
                        f"{prefix}_BoltN_{label}_{bx:.2f}_{bz:.2f}",
                        r=0.0055,
                        depth=0.004,
                        loc=(bx, w_edge - w_t * 0.5 - 0.0008, bz),
                        rot=(math.pi * 0.5, 0.0, 0.0),
                        mat=mats["bolt_steel"],
                        verts=8,
                    )
                )

    _set_flat_shading(objs)
    return objs


def _build_role_trim(role, mats):
    """Builds inset floor perimeter role stripe + split continuous horizontal wall stripe for one role."""
    mat = mats[f"role_{role}"]
    grout = mats["grout_dark"]
    objs = []
    prefix = f"Trim_{role}"

    # 1. Inset perimeter floor stripe frame (matches b1_rooms_concept.jpg)
    s_in = 0.376
    s_out = 0.408
    s_w = s_out - s_in
    s_mid = (s_in + s_out) * 0.5
    z_g = 0.0010
    z_s = 0.0022
    objs.append(kit.box(f"{prefix}_FloorGroutN", (s_out * 2.0 + 0.010, s_w + 0.010, 0.002), (0.0,  s_mid, z_g), mat=grout, bevel=0.001, segs=1))
    objs.append(kit.box(f"{prefix}_FloorGroutS", (s_out * 2.0 + 0.010, s_w + 0.010, 0.002), (0.0, -s_mid, z_g), mat=grout, bevel=0.001, segs=1))
    objs.append(kit.box(f"{prefix}_FloorGroutE", (s_w + 0.010, s_in * 2.0, 0.002), ( s_mid, 0.0, z_g), mat=grout, bevel=0.001, segs=1))
    objs.append(kit.box(f"{prefix}_FloorGroutW", (s_w + 0.010, s_in * 2.0, 0.002), (-s_mid, 0.0, z_g), mat=grout, bevel=0.001, segs=1))

    objs.append(kit.box(f"{prefix}_FloorN", (s_out * 2.0, s_w, 0.0036), (0.0,  s_mid, z_s), mat=mat, bevel=0.001, segs=1))
    objs.append(kit.box(f"{prefix}_FloorS", (s_out * 2.0, s_w, 0.0036), (0.0, -s_mid, z_s), mat=mat, bevel=0.001, segs=1))
    objs.append(kit.box(f"{prefix}_FloorE", (s_w, s_in * 2.0, 0.0036), ( s_mid, 0.0, z_s), mat=mat, bevel=0.001, segs=1))
    objs.append(kit.box(f"{prefix}_FloorW", (s_w, s_in * 2.0, 0.0036), (-s_mid, 0.0, z_s), mat=mat, bevel=0.001, segs=1))

    # 2. Horizontal wall stripe right above dark kick-plinth (z = 0.052 .. 0.068), split cleanly at seam 0.000
    w_in = 0.434  # w_edge (0.467) - w_t * 0.5 (0.033)
    stripe_zc = 0.060
    stripe_h = 0.016
    stripe_t = 0.006
    for label, p_len, coord in (("Back", 0.428, 0.220), ("Front", 0.486, -0.249)):
        objs.append(kit.box(f"{prefix}_WallW_{label}", (stripe_t, p_len, stripe_h), (-w_in + stripe_t * 0.35, coord, stripe_zc), mat=mat, bevel=0.001, segs=1))
        objs.append(kit.box(f"{prefix}_WallN_{label}", (p_len, stripe_t, stripe_h), (-coord, w_in - stripe_t * 0.35, stripe_zc), mat=mat, bevel=0.001, segs=1))
    # Corner L-bridge so stripe wraps continuously into the inner corner
    objs.append(kit.box(f"{prefix}_WallCornerN", (0.010, stripe_t, stripe_h), (-0.434, w_in - stripe_t * 0.35, stripe_zc), mat=mat, bevel=0.001, segs=1))

    _set_flat_shading(objs)
    return objs


def render_b1_rooms_sprites(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 132, 106, 66, 63
    scene = setup_sprite_scene_fn(log_w, log_h, origin_y, samples=64)
    scene.cycles.samples = 64
    scene.cycles.max_bounces = 4
    elev_kit._neutralize_cool_world_and_fill(scene)
    mats = build_rooms_materials("B1R")

    sc_catalog = add_shadow_catcher_fn(size=2.4)

    # Flush 2-tier dark slate + seam plinth beneath concrete floor (z = -0.070 .. -0.032)
    plinth_objs = _track_objects(lambda: (
        kit.box("B1RoomPlinthBot", (1.000, 1.000, 0.036), (0.0, 0.0, -0.052), mat=mats["plinth_dark"], bevel=0.004, segs=2),
        kit.box("B1RoomPlinthSeam", (0.992, 0.992, 0.006), (0.0, 0.0, -0.033), mat=mats["grout_dark"], bevel=0.002, segs=1),
    ))
    _set_flat_shading(plinth_objs)

    cat_floor = _build_floor_slab("CatFloor", 1.000, 0.000, mats, "floor_a", is_tile=False)
    cat_walls = _build_cutaway_walls("CatWalls", mats)
    role_trims = {role: _build_role_trim(role, mats) for role, _ in ROOM_ROLES}

    # Two plinth-free seamless in-game precast concrete floor tiles (1.012x1.012, top flush at z = 0.000)
    tile_a = _build_floor_slab("TileFloorA", 1.012, 0.000, mats, "floor_a", is_tile=True)
    tile_b = _build_floor_slab("TileFloorB", 1.012, 0.000, mats, "floor_b", is_tile=True)

    def _set_vis(objs, visible):
        for o in objs:
            o.hide_render = not visible

    out = {}

    # Render 7 cutaway room sprites
    _set_vis(tile_a, False)
    _set_vis(tile_b, False)
    _set_vis(plinth_objs, True)
    _set_vis(cat_floor, True)
    _set_vis(cat_walls, True)
    sc_catalog.hide_render = False
    sc_catalog.location.z = -0.070

    for role, _ in ROOM_ROLES:
        key = f"b1_room_{role}"
        for r, grp in role_trims.items():
            _set_vis(grp, r == role)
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

    # Render 2 seamless in-game concrete floor tiles (no plinth, no walls, no role stripes, no shadow catcher)
    _set_vis(plinth_objs, False)
    _set_vis(cat_floor, False)
    _set_vis(cat_walls, False)
    for grp in role_trims.values():
        _set_vis(grp, False)
    sc_catalog.hide_render = True

    for key, grp_active, grp_other in (
        ("b1_tile_room_floor_a", tile_a, tile_b),
        ("b1_tile_room_floor_b", tile_b, tile_a),
    ):
        _set_vis(grp_active, True)
        _set_vis(grp_other, False)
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
