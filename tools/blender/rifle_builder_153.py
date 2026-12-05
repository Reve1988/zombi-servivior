"""High-detail #153 Rifle Bunker (Lv.1~3 x 8 dirs) builder + Shared Chibi Soldier & Weapon Kit.

Faithful to share/design/rifle_bunker/rifle_bunker_lv1..3_concept.jpg:
  - Fixed concrete pad ('01'..'03'), sandbag corners & roof shelter (Lv.1); rotating 2 soldiers (Lv.1)
    or rotating armored upper casemate/pillbox in 8 directions d0..d7 (Lv.2~3).
  - Semantic color: Unpowered combat unit -> ZERO #5EF2FF cyan; warm #FF8C1A amber lights/slits.
  - Dimensions: 128x122 logical px -> 512x488 native 4x WebP.
"""

import math
import os
import bpy
import bmesh

import miniature_kit as kit
import battery_builder_153 as shared
import hq_builder_153 as hq_kit


# ---------------------------------------------------------------------------
# Combat Materials (unpowered -> zero cyan!)
# ---------------------------------------------------------------------------

def build_combat_materials(prefix="Cbt"):
    mats = shared.build_infra_materials(prefix)

    # Dark olive armor / heavy bunker trim
    m, nb, bsdf = kit.new_material(f"{prefix}_DarkOlive")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.4, 2.0), 0.30, 0.70), kit.hex_lin("#39432F"), kit.hex_lin("#505D41"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.36)
    base = nb.mix(edge, base, kit.hex_lin("#7E8D68"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.58)
    kit.bsdf_set(bsdf, "Metallic", 0.20)
    mats["dark_olive"] = m

    # Dark gunmetal barrels & receivers
    m, nb, bsdf = kit.new_material(f"{prefix}_Gunmetal")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.2, 2.0), 0.32, 0.68), kit.hex_lin("#191D22"), kit.hex_lin("#2A3038"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.48)
    base = nb.mix(edge, base, kit.hex_lin("#76818E"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.35)
    kit.bsdf_set(bsdf, "Metallic", 0.80)
    mats["gunmetal"] = m

    # Smoked tactical visor glass (non-glow dark blue-grey/charcoal)
    m, nb, bsdf = kit.new_material(f"{prefix}_SmokedLens")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#161C22"))
    kit.bsdf_set(bsdf, "Roughness", 0.16)
    kit.bsdf_set(bsdf, "Metallic", 0.35)
    mats["smoked_lens"] = m

    # Warm tan gloves / balaclava accents
    m, nb, bsdf = kit.new_material(f"{prefix}_GloveTan")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#AC8E6A"))
    kit.bsdf_set(bsdf, "Roughness", 0.82)
    mats["glove_tan"] = m

    # Matte red shotgun shells
    m, nb, bsdf = kit.new_material(f"{prefix}_ShellRed")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#B83228"))
    kit.bsdf_set(bsdf, "Roughness", 0.50)
    mats["shell_red"] = m

    # Corrugated galvanized weathered iron roof
    m, nb, bsdf = kit.new_material(f"{prefix}_GalvRust")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.5), 0.30, 0.70), kit.hex_lin("#737980"), kit.hex_lin("#9FA6AE"))
    rust = nb.mr(nb.noise(co, 4.2, 3.0, 0.6), 0.56, 0.74, 0.0, 0.72)
    base = nb.mix(rust, base, kit.hex_lin("#7C492C"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.35)
    base = nb.mix(edge, base, kit.hex_lin("#C8CFD6"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.54)
    kit.bsdf_set(bsdf, "Metallic", 0.52)
    mats["galv_rust"] = m

    # Canvas olive drape
    m, nb, bsdf = kit.new_material(f"{prefix}_CanvasOlive")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.30, 0.70), kit.hex_lin("#65694B"), kit.hex_lin("#858963"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.90)
    mats["canvas_olive"] = m

    # Dark interior shell
    m, nb, bsdf = kit.new_material(f"{prefix}_InteriorDark")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#241911"))
    kit.bsdf_set(bsdf, "Roughness", 0.95)
    mats["interior_dark"] = m

    return mats


def parent_obj(obj, pivot):
    obj.parent = pivot
    return obj


# ---------------------------------------------------------------------------
# Shared Chibi Tactical Soldier & Weapon Builder (~2.3 head miniature ratio)
# ---------------------------------------------------------------------------

def add_chibi_soldier(
    name,
    parent_pivot,
    local_loc,
    weapon_kind,
    mats,
    amber_visor=False,
    pauldrons=False,
    cape=False,
    shell_rig=False,
    local_yaw=0.0,
    scale=1.0,
):
    """Builds a 2.3-head chibi armored operator aiming along local +X, parented to sub-pivot."""
    sp = bpy.data.objects.new(f"{name}_SubPivot", None)
    bpy.context.scene.collection.objects.link(sp)
    sp.parent = parent_pivot
    sp.location = local_loc
    sp.rotation_euler = (0.0, 0.0, local_yaw)
    sp.scale = (scale, scale, scale)

    def p(o):
        o.parent = sp
        return o

    # Boots + lower legs + chest rig + arms
    for sy in (-0.036, 0.036):
        p(kit.box(f"{name}_Boot_{sy:.2f}", (0.062, 0.044, 0.046), (0.006, sy, 0.023), mat=mats["dark_steel"], bevel=0.008, segs=1))
        p(kit.cyl(f"{name}_Leg_{sy:.2f}", r=0.024, depth=0.055, loc=(0.0, sy, 0.064), mat=mats["dark_olive"], verts=10))
    p(kit.box(f"{name}_Torso", (0.105, 0.130, 0.105), (-0.005, 0.0, 0.142), mat=mats["olive_metal"], bevel=0.018, segs=2, taper_top=(0.94, 0.92)))
    p(kit.box(f"{name}_Vest", (0.116, 0.122, 0.072), (0.002, 0.0, 0.135), mat=mats["dark_olive"], bevel=0.012, segs=1))

    if shell_rig:
        for si, sy in enumerate((-0.028, 0.0, 0.028)):
            p(kit.cyl(f"{name}_Sh_{si}", r=0.008, depth=0.026, loc=(0.062, sy, 0.122), mat=mats["shell_red"], verts=8))
    else:
        for si, sy in enumerate((-0.032, 0.0, 0.032)):
            p(kit.box(f"{name}_Pouch_{si}", (0.016, 0.024, 0.030), (0.062, sy, 0.120), mat=mats["khaki_tan"], bevel=0.003, segs=1))

    if pauldrons:
        for sy in (-0.078, 0.078):
            p(kit.box(f"{name}_Pauld_{sy:.2f}", (0.072, 0.036, 0.056), (0.0, sy, 0.174), rot=(sy * 2.2, 0.0, 0.0), mat=mats["olive_metal"], bevel=0.010, segs=2))

    if cape:
        p(kit.box(f"{name}_Cape", (0.040, 0.155, 0.165), (-0.068, 0.0, 0.138), rot=(0.0, -0.26, 0.0), mat=mats["canvas_olive"], bevel=0.010, segs=2, taper_top=(0.78, 0.72)))

    # Chibi big head + balaclava + tactical visor + rounded dome helmet
    bm_h = bmesh.new()
    bmesh.ops.create_uvsphere(bm_h, u_segments=16, v_segments=12, radius=0.062)
    h_obj = p(kit.mesh_obj(f"{name}_Head", bm_h, mats["dark_steel"], smooth=True))
    h_obj.location = (0.004, 0.0, 0.252)

    bm_hlm = bmesh.new()
    bmesh.ops.create_uvsphere(bm_hlm, u_segments=18, v_segments=12, radius=0.078)
    for v in bm_hlm.verts:
        if v.co.z < -0.018:
            v.co.z = -0.018
        elif v.co.x > 0.045 and v.co.z < 0.015:
            v.co.z += 0.014
    bmesh.ops.recalc_face_normals(bm_hlm, faces=bm_hlm.faces[:])
    hlm = p(kit.mesh_obj(f"{name}_Helmet", bm_hlm, mats["olive_metal"], smooth=True))
    hlm.location = (-0.002, 0.0, 0.265)
    p(kit.box(f"{name}_HelmetStrap", (0.088, 0.128, 0.014), (-0.004, 0.0, 0.278), mat=mats["dark_olive"], bevel=0.003, segs=1))

    # Goggle frame & lens
    lens_mat = mats["amber"] if amber_visor else mats["smoked_lens"]
    p(kit.box(f"{name}_GogRim", (0.030, 0.092, 0.036), (0.056, 0.0, 0.255), mat=mats["dark_steel"], bevel=0.006, segs=1))
    p(kit.box(f"{name}_GogLens", (0.018, 0.076, 0.024), (0.065, 0.0, 0.255), mat=lens_mat, bevel=0.004, segs=1))

    # Arms + Gloves gripping weapon
    if weapon_kind == "binoculars":
        for sy in (-0.062, 0.062):
            p(kit.box(f"{name}_Arm_{sy:.2f}", (0.082, 0.034, 0.034), (0.050, sy * 0.78, 0.205), rot=(0.0, -0.58, -sy * 3.0), mat=mats["olive_metal"], bevel=0.008, segs=1))
            p(kit.box(f"{name}_Glove_{sy:.2f}", (0.032, 0.030, 0.030), (0.082, sy * 0.45, 0.232), mat=mats["glove_tan"], bevel=0.008, segs=1))
        for sy in (-0.018, 0.018):
            p(kit.cyl(f"{name}_Bino_{sy:.2f}", r=0.014, r2=0.018, depth=0.058, loc=(0.098, sy, 0.244), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=10))
        return sp

    if weapon_kind == "spotting_scope":
        for sy in (-0.064, 0.064):
            p(kit.box(f"{name}_Arm_{sy:.2f}", (0.085, 0.034, 0.034), (0.058, sy * 0.72, 0.165), rot=(0.0, -0.15, -sy * 2.5), mat=mats["olive_metal"], bevel=0.008, segs=1))
            p(kit.box(f"{name}_Glove_{sy:.2f}", (0.032, 0.030, 0.030), (0.095, sy * 0.40, 0.172), mat=mats["glove_tan"], bevel=0.008, segs=1))
        # Tripod + angled precision spotter telescope
        tx, ty, tz = 0.145, 0.0, 0.185
        for ang in (0.0, math.pi * 0.67, -math.pi * 0.67):
            shared.add_pipe_path(f"{name}_Trip_{ang:.1f}", [(tx, ty, tz), (tx + math.cos(ang) * 0.065, ty + math.sin(ang) * 0.065, 0.01)], 0.006, mats["dark_steel"], verts=8)
        p(kit.cyl(f"{name}_SpotBody", r=0.022, r2=0.028, depth=0.14, loc=(tx + 0.025, ty, tz + 0.020), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["olive_metal"], verts=12))
        p(kit.cyl(f"{name}_SpotLens", r=0.026, depth=0.016, loc=(tx + 0.095, ty, tz + 0.020), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["amber"], verts=12))
        return sp

    # Two-handed firearm stance along local +X (y=-0.018 slightly offset for natural right-hand carry)
    wy = -0.018
    wz = 0.152
    p(kit.box(f"{name}_ArmR", (0.082, 0.034, 0.034), (0.045, -0.066, wz), rot=(0.0, 0.12, 0.35), mat=mats["olive_metal"], bevel=0.008, segs=1))
    p(kit.box(f"{name}_ArmL", (0.092, 0.034, 0.034), (0.075, 0.048, wz), rot=(0.0, 0.10, -0.58), mat=mats["olive_metal"], bevel=0.008, segs=1))
    p(kit.box(f"{name}_GloveR", (0.030, 0.028, 0.028), (0.082, wy - 0.010, wz - 0.005), mat=mats["glove_tan"], bevel=0.008, segs=1))
    p(kit.box(f"{name}_GloveL", (0.030, 0.028, 0.028), (0.145, wy + 0.004, wz - 0.005), mat=mats["glove_tan"], bevel=0.008, segs=1))

    if weapon_kind == "rifle":
        p(kit.box(f"{name}_RStock", (0.065, 0.024, 0.036), (0.042, wy, wz + 0.004), mat=mats["dark_steel"], bevel=0.004, segs=1))
        p(kit.box(f"{name}_RRec", (0.095, 0.028, 0.034), (0.112, wy, wz + 0.008), mat=mats["gunmetal"], bevel=0.004, segs=1))
        p(kit.box(f"{name}_RCarry", (0.060, 0.016, 0.016), (0.112, wy, wz + 0.032), mat=mats["gunmetal"], bevel=0.002, segs=1))
        p(kit.box(f"{name}_RMag", (0.022, 0.018, 0.048), (0.120, wy, wz - 0.028), rot=(0.0, -0.18, 0.0), mat=mats["dark_steel"], bevel=0.002, segs=1))
        p(kit.box(f"{name}_RGuard", (0.078, 0.024, 0.024), (0.188, wy, wz + 0.010), mat=mats["dark_olive"], bevel=0.004, segs=1))
        p(kit.cyl(f"{name}_RBarrel", r=0.008, depth=0.110, loc=(0.255, wy, wz + 0.012), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=8))

    elif weapon_kind in ("shotgun_pump", "shotgun_drum"):
        p(kit.box(f"{name}_SStock", (0.065, 0.024, 0.036), (0.045, wy, wz), mat=mats["dark_steel"], bevel=0.004, segs=1))
        p(kit.box(f"{name}_SRec", (0.090, 0.030, 0.034), (0.112, wy, wz + 0.006), mat=mats["steel_grey"], bevel=0.004, segs=1))
        p(kit.cyl(f"{name}_SBarT", r=0.011, depth=0.175, loc=(0.215, wy, wz + 0.014), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=10))
        p(kit.cyl(f"{name}_SBarB", r=0.009, depth=0.140, loc=(0.198, wy, wz - 0.004), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=10))
        p(kit.box(f"{name}_SPump", (0.062, 0.026, 0.024), (0.182, wy, wz - 0.004), mat=mats["dark_steel"], bevel=0.004, segs=1))
        if weapon_kind == "shotgun_drum":
            p(kit.cyl(f"{name}_SDrum", r=0.034, depth=0.038, loc=(0.125, wy, wz - 0.024), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=14))
            p(kit.box(f"{name}_SMuz", (0.032, 0.026, 0.028), (0.295, wy, wz + 0.012), mat=mats["dark_steel"], bevel=0.003, segs=1))

    elif weapon_kind in ("sniper_bolt", "sniper_amr"):
        is_amr = (weapon_kind == "sniper_amr")
        p(kit.box(f"{name}_NStock", (0.075, 0.026, 0.038), (0.050, wy, wz + 0.004), mat=mats["dark_steel"], bevel=0.004, segs=1))
        p(kit.box(f"{name}_NRec", (0.130 if is_amr else 0.115, 0.032, 0.036), (0.130, wy, wz + 0.010), mat=mats["gunmetal"], bevel=0.004, segs=1))
        p(kit.cyl(f"{name}_NScope", r=0.014 if is_amr else 0.011, depth=0.115, loc=(0.142, wy, wz + 0.040), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=10))
        p(kit.cyl(f"{name}_NBar", r=0.012 if is_amr else 0.009, depth=0.250 if is_amr else 0.215, loc=(0.285 if is_amr else 0.268, wy, wz + 0.012), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=10))
        if is_amr:
            p(kit.box(f"{name}_NMuz", (0.044, 0.028, 0.026), (0.408, wy, wz + 0.012), mat=mats["steel_grey"], bevel=0.003, segs=1))
        else:
            p(kit.cyl(f"{name}_NSup", r=0.013, depth=0.048, loc=(0.375, wy, wz + 0.012), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=10))

    return sp


# ---------------------------------------------------------------------------
# Main Rifle Bunker Builder (Lv.1, Lv.2, Lv.3 x 8 dirs = 24 sprites)
# ---------------------------------------------------------------------------

def _chamfer_parented(name, bw, bd, tw, td, h, z0, cut, mat, pivot, bevel=0.010):
    obj = hq_kit._chamfer_prism(name, bw, bd, tw, td, h, z0, cut, mat, bevel=bevel, segs=2)
    obj.parent = pivot
    return obj


def render_rifle_level_dirs(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 128, 122, 64, 92
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=96)
    mats = build_combat_materials("Rfl")

    if lv == 1:
        pad_z = shared.add_foundation_pad(0.96, 0.068, mats, lv=1)
        shared.add_stencil("01", "vert", (-0.04, -0.498, 0.036), mats["stencil_white"])

        # Fixed 3-tier wrap-around sandbag fighting breastwork + 4 tall timber posts + lifted corrugated roof
        half_w = 0.355
        for tier in range(3):
            tz = pad_z + 0.020 + tier * 0.040
            for idx, u in enumerate((-0.21, 0.0, 0.21)):
                shared.add_sandbag(f"Rfl1BagS_{tier}_{idx}", 0.195, 0.115, 0.046, (u, -half_w, tz), 0.0, mats["sandbag"], 3100 + tier * 31 + idx)
                shared.add_sandbag(f"Rfl1BagN_{tier}_{idx}", 0.195, 0.115, 0.046, (u, half_w, tz), 0.0, mats["sandbag"], 3200 + tier * 31 + idx)
                shared.add_sandbag(f"Rfl1BagW_{tier}_{idx}", 0.115, 0.195, 0.046, (-half_w, u, tz), 0.0, mats["sandbag"], 3300 + tier * 31 + idx)
                shared.add_sandbag(f"Rfl1BagE_{tier}_{idx}", 0.115, 0.195, 0.046, (half_w, u, tz), 0.0, mats["sandbag"], 3400 + tier * 31 + idx)
        # Raised interior timber floor deck + wood sill rail topping sandbags
        kit.box("Rfl1Deck", (0.62, 0.62, 0.045), (0.0, 0.0, pad_z + 0.022), mat=mats["wood"], bevel=0.004, segs=1)
        sill_z = pad_z + 0.145
        for sy in (-half_w, half_w):
            kit.box(f"Rfl1SillX_{sy:.2f}", (0.72, 0.048, 0.024), (0.0, sy, sill_z), mat=mats["wood"], bevel=0.003, segs=1)
        for sx in (-half_w, half_w):
            kit.box(f"Rfl1SillY_{sx:.2f}", (0.048, 0.72, 0.024), (sx, 0.0, sill_z), mat=mats["wood"], bevel=0.003, segs=1)

        # Tall 4 corner timber posts so both chibi riflemen & lantern are clearly framed under eave
        p_h = 0.56
        for sx in (-half_w, half_w):
            for sy in (-half_w, half_w):
                kit.box(f"Rfl1Post_{sx:.2f}_{sy:.2f}", (0.050, 0.050, p_h), (sx, sy, pad_z + p_h * 0.5), mat=mats["wood"], bevel=0.004, segs=1)
        # Hanging warm lantern under front-left (-Y) corner eave
        kit.cyl("Rfl1LanternWire", r=0.006, depth=0.055, loc=(-0.21, -half_w + 0.045, pad_z + 0.475), mat=mats["dark_steel"], verts=8)
        kit.cyl("Rfl1LanternGlow", r=0.024, depth=0.048, loc=(-0.21, -half_w + 0.045, pad_z + 0.432), mat=mats["amber"], verts=12)
        shared.add_point_light("Rfl1LanternPt", (-0.12, -0.18, pad_z + 0.36), color=(1.0, 0.65, 0.22), energy=1.35, radius=0.08)

        # Sloped corrugated tin roof tilting down gently toward +Y rear so front (-Y,+X) viewing bay opens cleanly
        rx_t, ry_t = 0.14, 0.0
        roof_z = pad_z + p_h + 0.022
        kit.box("Rfl1RoofFrame", (0.80, 0.80, 0.026), (0.0, 0.0, roof_z - 0.012), rot=(rx_t, ry_t, 0.0), mat=mats["wood"], bevel=0.004, segs=1)
        kit.box("Rfl1RoofTin", (0.86, 0.86, 0.016), (0.0, 0.0, roof_z + 0.006), rot=(rx_t, ry_t, 0.0), mat=mats["galv_rust"], bevel=0.003, segs=1)
        for ri in range(8):
            rx = -0.36 + (0.72 * ri) / 7.0
            kit.box(f"Rfl1Corr_{ri}", (0.024, 0.86, 0.014), (rx, 0.0, roof_z + 0.015), rot=(rx_t, ry_t, 0.0), mat=mats["galv_rust"], bevel=0.002, segs=1)
        kit.box("Rfl1RoofBatten", (0.82, 0.045, 0.022), (0.0, 0.0, roof_z + 0.023), rot=(rx_t, ry_t, 0.0), mat=mats["wood"], bevel=0.003, segs=1)
        for sy_r in (-0.08, 0.06):
            for bi, bx in enumerate((-0.18, 0.0, 0.18)):
                shared.add_sandbag(f"Rfl1TopBag_{sy_r:.2f}_{bi}", 0.15, 0.105, 0.042, (bx, sy_r, roof_z + 0.036 - sy_r * rx_t), 0.10, mats["sandbag"], 3500 + bi * 7)

        # Rotating interior pivot with 2 chibi riflemen elevated above floor deck
        yaw_piv = bpy.data.objects.new("Rfl1YawPivot", None)
        bpy.context.scene.collection.objects.link(yaw_piv)
        yaw_piv.location = (0.0, 0.0, pad_z + 0.052)
        add_chibi_soldier("Rfl1SolA", yaw_piv, (0.065, 0.085, 0.0), "rifle", mats, amber_visor=False, local_yaw=0.0, scale=1.06)
        add_chibi_soldier("Rfl1SolB", yaw_piv, (-0.070, -0.065, 0.0), "rifle", mats, amber_visor=False, local_yaw=-math.pi * 0.5, scale=1.06)
        prefix = "rifle_d"

    elif lv == 2:
        pad_z = shared.add_foundation_pad(0.98, 0.070, mats, lv=2)
        shared.add_stencil("02", "vert", (-0.04, -0.508, 0.038), mats["stencil_white"])
        for idx, (bx, by, rz) in enumerate(((-0.39, -0.37, 0.78), (0.39, -0.37, -0.78), (0.39, 0.37, 0.78))):
            for tier in range(2):
                shared.add_sandbag(f"Rfl2CorBag_{idx}_{tier}", 0.155, 0.102, 0.046, (bx, by, pad_z + 0.022 + tier * 0.040), rz, mats["sandbag"], 3600 + idx * 9 + tier)
        kit.cyl("Rfl2TurretRing", r=0.355, depth=0.028, loc=(0.0, 0.0, pad_z + 0.014), mat=mats["dark_steel"], verts=24)

        # Rotating upper concrete pillbox casemate (d0..d7)
        yaw_piv = bpy.data.objects.new("Rfl2YawPivot", None)
        bpy.context.scene.collection.objects.link(yaw_piv)
        yaw_piv.location = (0.0, 0.0, pad_z + 0.022)
        p = lambda o: parent_obj(o, yaw_piv)

        _chamfer_parented("Rfl2Skirt", 0.65, 0.65, 0.63, 0.63, 0.10, 0.0, 0.095, mats["olive_metal"], yaw_piv, bevel=0.008)
        _chamfer_parented("Rfl2Hull", 0.63, 0.63, 0.58, 0.58, 0.34, 0.03, 0.092, mats["concrete_pad"], yaw_piv, bevel=0.014)
        _chamfer_parented("Rfl2Cap", 0.54, 0.54, 0.54, 0.54, 0.036, 0.365, 0.082, mats["roof_metal"], yaw_piv, bevel=0.008)

        # Local -Y chamfered steel door + flanking warm amber slits
        p(kit.box("Rfl2DoorFrame", (0.20, 0.032, 0.23), (-0.02, -0.305, 0.115), mat=mats["dark_steel"], bevel=0.006, segs=1))
        p(kit.box("Rfl2DoorLeaf", (0.16, 0.022, 0.20), (-0.02, -0.314, 0.110), mat=mats["steel_grey"], bevel=0.004, segs=1))
        for sx in (-0.185, 0.145):
            p(kit.box(f"Rfl2SlitFr_{sx:.2f}", (0.090, 0.026, 0.038), (sx, -0.295, 0.255), mat=mats["dark_steel"], bevel=0.003, segs=1))
            p(kit.box(f"Rfl2SlitGl_{sx:.2f}", (0.072, 0.014, 0.020), (sx, -0.304, 0.255), mat=mats["amber"], bevel=0.002, segs=1))

        # Local +X wide embrasure bay + warm interior + twin perforated machine guns
        p(kit.box("Rfl2EmbFrame", (0.036, 0.40, 0.165), (0.305, 0.0, 0.185), mat=mats["dark_steel"], bevel=0.006, segs=1))
        p(kit.box("Rfl2EmbGlow", (0.016, 0.35, 0.125), (0.312, 0.0, 0.185), mat=mats["amber"], bevel=0.002, segs=1))
        p(kit.box("Rfl2EmbHood", (0.065, 0.41, 0.024), (0.320, 0.0, 0.270), mat=mats["dark_steel"], bevel=0.004, segs=1))
        for by in (-0.095, 0.095):
            p(kit.box(f"Rfl2MgBody_{by:.2f}", (0.12, 0.044, 0.044), (0.315, by, 0.175), mat=mats["gunmetal"], bevel=0.004, segs=1))
            p(kit.cyl(f"Rfl2MgJacket_{by:.2f}", r=0.018, depth=0.145, loc=(0.405, by, 0.175), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=10))
            p(kit.cyl(f"{'Rfl2MgBar'}_{by:.2f}", r=0.009, depth=0.105, loc=(0.505, by, 0.175), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=8))

        # Rooftop vent, periscope hood, ammo crate & antenna
        p(kit.cyl("Rfl2Vent", r=0.068, r2=0.055, depth=0.048, loc=(-0.10, -0.04, 0.425), mat=mats["steel_grey"], verts=14))
        p(kit.box("Rfl2Peri", (0.095, 0.088, 0.055), (0.10, -0.05, 0.422), mat=mats["steel_grey"], bevel=0.006, segs=1))
        p(kit.box("Rfl2Crate", (0.135, 0.088, 0.056), (-0.06, 0.135, 0.424), mat=mats["olive_metal"], bevel=0.005, segs=1))
        p(kit.cyl("Rfl2Whip", r=0.008, depth=0.26, loc=(0.14, 0.16, 0.525), mat=mats["steel_grey"], verts=8))
        prefix = "rifle_lv2_d"

    else:  # lv == 3
        pad_z = shared.add_foundation_pad(1.00, 0.074, mats, lv=3, brackets=True)
        shared.add_stencil("03", "vert", (-0.04, -0.518, 0.042), mats["stencil_white"])
        for idx, (bx, by, rz) in enumerate(((-0.39, -0.35, 0.45), (0.35, -0.39, -0.45), (0.39, 0.35, 0.45), (-0.35, 0.39, -0.45))):
            shared.add_sandbag(f"Rfl3CorBag_{idx}", 0.145, 0.095, 0.042, (bx, by, pad_z + 0.020), rz, mats["sandbag"], 3700 + idx * 7)
        kit.cyl("Rfl3TurretRing", r=0.365, depth=0.028, loc=(0.0, 0.0, pad_z + 0.014), mat=mats["dark_steel"], verts=24)

        yaw_piv = bpy.data.objects.new("Rfl3YawPivot", None)
        bpy.context.scene.collection.objects.link(yaw_piv)
        yaw_piv.location = (0.0, 0.0, pad_z + 0.022)
        p = lambda o: parent_obj(o, yaw_piv)

        _chamfer_parented("Rfl3Hull", 0.65, 0.65, 0.55, 0.55, 0.40, 0.0, 0.088, mats["olive_metal"], yaw_piv, bevel=0.012)
        for ang in (math.pi * 0.25, math.pi * 0.75, -math.pi * 0.75, -math.pi * 0.25):
            rx, ry = math.cos(ang) * 0.395, math.sin(ang) * 0.395
            p(kit.box(f"Rfl3Rib_{ang:.2f}", (0.068, 0.068, 0.41), (rx, ry, 0.205), rot=(0.0, 0.0, ang), mat=mats["dark_steel"], bevel=0.006, segs=1, taper_top=(0.82, 0.82)))

        # Local -Y 4-spoke vault blast door + wide upper warm amber visor slit
        p(kit.box("Rfl3DoorFr", (0.20, 0.032, 0.22), (-0.02, -0.310, 0.110), mat=mats["dark_steel"], bevel=0.005, segs=1))
        p(kit.box("Rfl3DoorLf", (0.16, 0.020, 0.19), (-0.02, -0.318, 0.105), mat=mats["steel_grey"], bevel=0.003, segs=1))
        p(kit.cyl("Rfl3Wheel", r=0.036, depth=0.014, loc=(-0.02, -0.330, 0.115), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["dark_steel"], verts=12))
        p(kit.box("Rfl3VisorFr", (0.24, 0.028, 0.056), (-0.02, -0.285, 0.295), mat=mats["dark_steel"], bevel=0.004, segs=1))
        p(kit.box("Rfl3VisorGl", (0.20, 0.016, 0.032), (-0.02, -0.295, 0.295), mat=mats["amber"], bevel=0.002, segs=1))

        # Local +X stepped 3-port armor mantlet + glowing embrasure + 3 heavy autocannon barrels
        p(kit.box("Rfl3MantFr", (0.048, 0.42, 0.185), (0.305, 0.0, 0.205), mat=mats["dark_steel"], bevel=0.008, segs=1))
        p(kit.box("Rfl3MantGl", (0.020, 0.36, 0.130), (0.316, 0.0, 0.205), mat=mats["amber"], bevel=0.002, segs=1))
        for by in (-0.105, 0.0, 0.105):
            p(kit.box(f"Rfl3Rec_{by:.2f}", (0.11, 0.044, 0.046), (0.330, by, 0.195), mat=mats["gunmetal"], bevel=0.004, segs=1))
            p(kit.cyl(f"Rfl3Shroud_{by:.2f}", r=0.020, depth=0.165, loc=(0.435, by, 0.195), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=12))
            p(kit.cyl(f"Rfl3Bar_{by:.2f}", r=0.011, depth=0.115, loc=(0.545, by, 0.195), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=10))
            p(kit.cyl(f"Rfl3Muz_{by:.2f}", r=0.016, depth=0.028, loc=(0.605, by, 0.195), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=10))

        # Roof cornice, parapet, cupola, mushroom vent, caged spotlight, twin antennas
        _chamfer_parented("Rfl3RoofCap", 0.59, 0.59, 0.59, 0.59, 0.036, 0.400, 0.084, mats["dark_steel"], yaw_piv, bevel=0.008)
        p(kit.box("Rfl3RoofDeck", (0.48, 0.48, 0.014), (0.0, 0.0, 0.438), mat=mats["roof_metal"], bevel=0.002, segs=1))
        p(kit.box("Rfl3ParaW", (0.042, 0.42, 0.068), (-0.23, 0.0, 0.468), mat=mats["olive_metal"], bevel=0.004, segs=1))
        p(kit.box("Rfl3ParaS", (0.42, 0.042, 0.068), (0.0, -0.23, 0.468), mat=mats["olive_metal"], bevel=0.004, segs=1))
        for si, sy in enumerate((-0.12, 0.0, 0.12)):
            sbg = shared.add_sandbag(f"Rfl3RoofBag_{si}", 0.092, 0.120, 0.038, (0.21, sy, 0.455), 0.0, mats["sandbag"], 3800 + si * 5)
            sbg.parent = yaw_piv
        # Commander cupola
        p(kit.cyl("Rfl3Cupola", r=0.105, r2=0.090, depth=0.078, loc=(-0.09, -0.05, 0.478), mat=mats["olive_metal"], verts=16))
        p(kit.box("Rfl3CupVisor", (0.045, 0.056, 0.034), (-0.01, -0.05, 0.485), mat=mats["amber"], bevel=0.003, segs=1))
        p(kit.cyl("Rfl3Vent", r=0.058, r2=0.046, depth=0.042, loc=(0.06, 0.06, 0.460), mat=mats["steel_grey"], verts=14))
        p(kit.cyl("Rfl3SpotCan", r=0.038, depth=0.052, loc=(0.14, -0.10, 0.475), rot=(0.0, math.pi * 0.42, 0.0), mat=mats["dark_steel"], verts=12))
        p(kit.cyl("Rfl3SpotLen", r=0.032, depth=0.012, loc=(0.165, -0.10, 0.472), rot=(0.0, math.pi * 0.42, 0.0), mat=mats["amber"], verts=12))
        for ai, (ax, ay, ah) in enumerate(((-0.14, 0.16, 0.24), (-0.08, 0.19, 0.30))):
            p(kit.cyl(f"Rfl3Ant_{ai}", r=0.007, depth=ah, loc=(ax, ay, 0.44 + ah * 0.5), mat=mats["steel_grey"], verts=8))
        prefix = "rifle_lv3_d"

    add_shadow_catcher_fn(size=2.5)
    out = {}
    for d_idx in range(8):
        yaw_piv.rotation_euler = (0.0, 0.0, -d_idx * (math.pi * 0.25))
        bpy.context.view_layer.update()
        key = f"{prefix}{d_idx}"
        bpy.context.scene.render.filepath = os.path.join(out_dir, f"{key}.webp")
        bpy.ops.render.render(write_still=True)
        out[key] = {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
    return out
