"""Shared #153 B1 Underground Gadget helper kit (26 room gadgets, 5 sprites each).

Provides:
  - Fixed 544x456 (logW=136, logH=114, originX=68, originY=70) sprite framing matching b1_bunk_bed
  - Neutral-warm PBR material library (strictly 0 cyan on unpowered materials; #5EF2FF cyan_glow
    reserved strictly for electrical/powered displays & plasma seams)
  - Role-specific 1x1 concrete diorama showcase plinth w/ flush slate base & right-edge stripe wrap
  - Modular dark-steel side bulkheads & rear backing wall matching B1 concept art
  - Common 5-sprite renderer (<id>, <id>_d0..d3) at 64 OptiX samples / 4 max bounces
"""

import math
import os
import bpy

import miniature_kit as kit
import b1_elevator_builder_153 as elev_kit
import b1_rooms_builder_153 as rooms_kit


LOG_W = 136
LOG_H = 114
ORIGIN_X = 68
ORIGIN_Y = 70


def track_objects(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def set_flat_shading(objs):
    for obj in objs:
        if obj.type != "MESH" or not obj.data:
            continue
        polys = obj.data.polygons
        if len(polys) > 0:
            polys.foreach_set("use_smooth", [False] * len(polys))
        obj.data.update()


def make_solid_mat(name, hex_lo, hex_hi, hex_edge=None, metallic=0.14, rough=0.62, ao_hex="#181B20", ao_fac=0.42, bump_scale=0.0):
    m, nb, bsdf = kit.new_material(name)
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.2), 0.28, 0.72), kit.hex_lin(hex_lo), kit.hex_lin(hex_hi))
    if hex_edge:
        edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.588, 0.0, 0.36)
        base = nb.mix(edge, base, kit.hex_lin(hex_edge), "SCREEN")
    if ao_fac > 0.0:
        ao = nb.ao(0.11, samples=4)
        base = nb.mix(nb.mr(ao, 0.0, 1.0, ao_fac, 0.0), base, kit.hex_lin(ao_hex))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", rough)
    kit.bsdf_set(bsdf, "Metallic", metallic)
    if bump_scale > 0.0:
        nb.links.new(nb.bump(nb.noise(co, 18.0, 2.0), bump_scale, 0.004), bsdf.inputs["Normal"])
    return m


def make_glow_mat(name, base_hex, emit_hex, strength=2.6, metallic=0.0, rough=0.35):
    m, _nb, bsdf = kit.new_material(name)
    kit.bsdf_set(bsdf, "Base Color", kit.hex_lin(base_hex))
    kit.bsdf_set(bsdf, "Roughness", rough)
    kit.bsdf_set(bsdf, "Metallic", metallic)
    kit.bsdf_set(bsdf, "Emission Color", kit.hex_lin(emit_hex))
    kit.bsdf_set(bsdf, "Emission Strength", strength)
    return m


def build_common_materials(prefix="B1G"):
    """Neutral-warm bunker PBR material library (0 cyan except explicit cyan_glow)."""
    mats = {}
    mats["steel"] = make_solid_mat(f"{prefix}_Steel", "#585F68", "#747B84", "#A4ABB4", metallic=0.32, rough=0.52, ao_hex="#1E2227", ao_fac=0.44, bump_scale=0.05)
    mats["dark_steel"] = make_solid_mat(f"{prefix}_DarkSteel", "#363C44", "#4A515B", "#767E88", metallic=0.30, rough=0.56, ao_hex="#15181C", ao_fac=0.44)
    mats["light_steel"] = make_solid_mat(f"{prefix}_LightSteel", "#8D9299", "#AFB4BB", "#D4D9DF", metallic=0.48, rough=0.40, ao_hex="#33373D", ao_fac=0.34)
    mats["rivet"] = make_solid_mat(f"{prefix}_Rivet", "#7E838A", "#A6ABB2", None, metallic=0.72, rough=0.34, ao_fac=0.0)

    mats["wood_walnut"] = make_solid_mat(f"{prefix}_Walnut", "#5A3D28", "#765339", "#987154", metallic=0.0, rough=0.68, ao_hex="#26190F", ao_fac=0.42, bump_scale=0.06)
    mats["wood_oak"] = make_solid_mat(f"{prefix}_Oak", "#83623F", "#A17C53", "#C29C72", metallic=0.0, rough=0.66, ao_hex="#382817", ao_fac=0.40, bump_scale=0.06)
    mats["olive"] = make_solid_mat(f"{prefix}_Olive", "#4D5742", "#636F55", "#869476", metallic=0.18, rough=0.62, ao_hex="#1E231A", ao_fac=0.44)
    mats["khaki"] = make_solid_mat(f"{prefix}_Khaki", "#7A7356", "#948C6B", "#B2AA89", metallic=0.04, rough=0.84, ao_hex="#343022", ao_fac=0.40, bump_scale=0.06)
    mats["charcoal"] = make_solid_mat(f"{prefix}_Charcoal", "#24272C", "#33373E", "#555B64", metallic=0.14, rough=0.74, ao_hex="#101215", ao_fac=0.44)
    mats["rubber_dark"] = make_solid_mat(f"{prefix}_Rubber", "#1D1F22", "#282B30", "#454A52", metallic=0.04, rough=0.88, ao_fac=0.35)

    mats["brass"] = make_solid_mat(f"{prefix}_Brass", "#B48332", "#DCA84B", "#F2CA74", metallic=0.72, rough=0.36, ao_hex="#473311", ao_fac=0.34)
    mats["copper"] = make_solid_mat(f"{prefix}_Copper", "#A4633A", "#CA7F4E", "#E8A474", metallic=0.68, rough=0.38, ao_hex="#442715", ao_fac=0.36)
    mats["terracotta"] = make_solid_mat(f"{prefix}_Terra", "#8E4332", "#AE5743", "#CC7762", metallic=0.16, rough=0.58, ao_hex="#3C1A12", ao_fac=0.40)
    mats["safety_orange"] = make_solid_mat(f"{prefix}_Orange", "#BD6324", "#DF7D34", "#F5A15C", metallic=0.18, rough=0.54, ao_hex="#4F260B", ao_fac=0.40)
    mats["crimson"] = make_solid_mat(f"{prefix}_Crimson", "#9C2F2C", "#C23F3B", "#E0635E", metallic=0.18, rough=0.52, ao_hex="#3F1110", ao_fac=0.40)

    mats["cream"] = make_solid_mat(f"{prefix}_Cream", "#C8C0AE", "#DED7C6", "#EFE9DA", metallic=0.0, rough=0.78, ao_hex="#585247", ao_fac=0.38)
    mats["white_coat"] = make_solid_mat(f"{prefix}_WhiteCoat", "#B4B4B0", "#CBCBC6", "#E2E2DD", metallic=0.10, rough=0.48, ao_hex="#4E4E4A", ao_fac=0.36)
    mats["white_tile"] = make_solid_mat(f"{prefix}_WhiteTile", "#9A9C9E", "#B2B4B6", "#CCCECF", metallic=0.04, rough=0.56, ao_hex="#424446", ao_fac=0.40)
    mats["grey_tile"] = make_solid_mat(f"{prefix}_GreyTile", "#747678", "#8A8C8E", "#A6A8AA", metallic=0.04, rough=0.64, ao_hex="#2E3032", ao_fac=0.42)

    mats["foliage_green"] = make_solid_mat(f"{prefix}_Foliage", "#3D9A44", "#55BF5C", "#78DA7E", metallic=0.0, rough=0.74, ao_hex="#19451C", ao_fac=0.42)
    mats["foliage_dark"] = make_solid_mat(f"{prefix}_FoliageDark", "#2A6B30", "#3B8842", "#58A65E", metallic=0.0, rough=0.76, ao_hex="#133316", ao_fac=0.42)

    # Emissives (unpowered amber/bio/grow vs powered #5EF2FF cyan)
    mats["amber_glow"] = make_glow_mat(f"{prefix}_AmberGlow", "#FFD484", "#FFBA4E", strength=3.0)
    mats["amber_warm"] = make_glow_mat(f"{prefix}_AmberWarm", "#FFE1A4", "#FFC96E", strength=4.2)
    mats["cyan_glow"] = make_glow_mat(f"{prefix}_CyanGlow", "#8CF6FF", "#5EF2FF", strength=3.4)
    mats["cyan_screen"] = make_glow_mat(f"{prefix}_CyanScreen", "#2AAEC0", "#5EF2FF", strength=2.6)
    mats["magenta_glow"] = make_glow_mat(f"{prefix}_MagentaGlow", "#FF8EEB", "#F056DF", strength=3.2)
    mats["lime_bio"] = make_glow_mat(f"{prefix}_LimeBio", "#80DF4E", "#6FD83A", strength=1.8, rough=0.22)
    mats["emerald_fluid"] = make_glow_mat(f"{prefix}_EmeraldFluid", "#4CC65A", "#44BA50", strength=1.5, rough=0.22)

    return mats


def build_role_diorama_plinth(role, mats_room):
    """Builds 1x1 concrete slab + flush slate base + right-edge role stripe wrap."""
    stripe_role = "quarters" if role in (None, "", "any") else role
    objs = track_objects(lambda: (
        kit.box("B1GadPlinthBot", (1.000, 1.000, 0.036), (0.0, 0.0, -0.052), mat=mats_room["plinth_dark"], bevel=0.004, segs=2),
        kit.box("B1GadPlinthSeam", (0.992, 0.992, 0.006), (0.0, 0.0, -0.033), mat=mats_room["grout_dark"], bevel=0.002, segs=1),
    ))
    objs.extend(rooms_kit._build_floor_slab("B1GadCatFloor", 1.000, 0.000, mats_room, "floor_a", is_tile=False))

    role_mat = mats_room.get(f"role_{stripe_role}", mats_room["role_quarters"])
    objs.append(kit.box("B1GadStripeTop", (0.032, 0.996, 0.003), (0.452, 0.0, 0.0015), mat=role_mat, bevel=0.001, segs=1))
    objs.append(kit.box("B1GadStripeEdge", (0.004, 0.996, 0.030), (0.499, 0.0, -0.016), mat=role_mat, bevel=0.001, segs=1))
    set_flat_shading(objs)
    return objs


def build_side_bulkheads(parent, mats, x_outer=0.444, bw=0.072, y_front=0.052, y_back=0.440, h=0.535, back_wall=True, back_h=None, back_thick=0.026):
    """Builds left/right industrial recessed-panel steel side bulkheads + optional rear wall."""
    objs = []
    bd = y_back - y_front
    yc = (y_front + y_back) * 0.5
    lx = -(x_outer - bw * 0.5)
    rx = +(x_outer - bw * 0.5)

    for label, bx, sx_out in (("L", lx, -1.0), ("R", rx, 1.0)):
        objs.append(kit.box(f"Bulkhead_{label}", (bw, bd, h), (bx, yc, h * 0.5), mat=mats["steel"], bevel=0.006, segs=2))
        objs.append(kit.box(f"BulkPanel_{label}", (0.014, bd - 0.056, h - 0.072), (bx + sx_out * (bw * 0.5 - 0.004), yc, h * 0.5), mat=mats["dark_steel"], bevel=0.003, segs=1))
        objs.append(kit.box(f"BulkCap_{label}", (bw + 0.006, bd + 0.006, 0.016), (bx, yc, h - 0.008), mat=mats["dark_steel"], bevel=0.003, segs=2))

    if back_wall:
        bh = back_h if back_h is not None else (h - 0.010)
        in_span = (rx - bw * 0.5) - (lx + bw * 0.5) + 0.014
        objs.append(kit.box("BulkBackWall", (in_span, back_thick, bh), (0.0, y_back - back_thick * 0.5, bh * 0.5), mat=mats["dark_steel"], bevel=0.004, segs=2))

    set_flat_shading(objs)
    for o in objs:
        o.parent = parent
    return objs


def add_point_light(parent, name, loc, color, energy, radius=0.06):
    pt_data = bpy.data.lights.new(name, type="POINT")
    pt_data.color = color
    pt_data.energy = energy
    pt_data.shadow_soft_size = radius
    pt_obj = bpy.data.objects.new(name, pt_data)
    bpy.context.scene.collection.objects.link(pt_obj)
    pt_obj.location = loc
    pt_obj.parent = parent
    return pt_obj


def attach_to_pivot(objs, parent):
    set_flat_shading(objs)
    for o in objs:
        if o and o.parent is None:
            o.parent = parent
    return objs


def render_gadget_5sprites(gadget_id, role, build_fn, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    """Renders 1 catalog diorama + 4 plinth-free directional sprites (<id>, <id>_d0..d3)."""
    scene = setup_sprite_scene_fn(LOG_W, LOG_H, ORIGIN_Y, samples=64)
    scene.cycles.samples = 64
    scene.cycles.max_bounces = 4
    elev_kit._neutralize_cool_world_and_fill(scene)

    mats = build_common_materials("B1G")
    mats_room = rooms_kit.build_rooms_materials("B1GR")

    sc_catalog = add_shadow_catcher_fn(size=2.2)
    sc_catalog.location.z = -0.070

    sc_tile = add_shadow_catcher_fn(size=0.96)
    sc_tile.location.z = 0.000

    cat_plinth_objs = build_role_diorama_plinth(role, mats_room)

    pivot = bpy.data.objects.new(f"{gadget_id}_Pivot", None)
    scene.collection.objects.link(pivot)
    built = build_fn(mats, pivot)
    if built:
        attach_to_pivot(built, pivot)

    def _set_vis(objs, visible):
        for o in objs:
            o.hide_render = not visible

    out = {}
    variants = (
        (gadget_id,          True,  0.0),
        (f"{gadget_id}_d0",  False, 0.0),
        (f"{gadget_id}_d1",  False, math.pi * 0.5),
        (f"{gadget_id}_d2",  False, math.pi),
        (f"{gadget_id}_d3",  False, math.pi * 1.5),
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
            "logW": LOG_W,
            "logH": LOG_H,
            "originX": ORIGIN_X,
            "originY": ORIGIN_Y,
        }

    return out
