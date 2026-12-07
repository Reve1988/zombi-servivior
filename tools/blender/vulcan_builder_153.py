"""High-detail #153 Vulcan Turret (자동포탑 Lv.1~3 x 8 dirs = 24 sprites) builder + shared turret foundation kit.

Faithful to share/design/vulcan_turret/vulcan_turret_lv1..3_concept.jpg:
  - Fixed concrete pad ('01'..'03') + 4 wrap-around corner brackets + fixed perimeter power/ammo props
    + powered cyan (#5EF2FF) indicators visible from all 8 azimuth directions d0..d7.
  - Rotating upper turret (0..-315 deg in 45-deg steps):
    * Lv.1 (기본자동포탑): open A-frame blue-steel yoke, perforated shroud heavy barrel w/ boxy muzzle brake, rear recoil drums & optic pod.
    * Lv.2 (장갑자동포탑): hazard-striped drum ring, ceramic white sloped armor cheeks & trunnion drums, 6-barrel Gatling w/ muzzle shroud & roof cyan optic hood.
    * Lv.3 (개틀링자동포탑): shock-mounted octagonal deck, heavy blue-steel ladder-rung yokes, X-braced cradle truss, underslung ammo drum & tall ceramic white CIWS radome + side FLIR pod.
  - Canvas: 136x144 logical px (544x576 native 4x WebP, origin 68,104).
"""

import math
import os
import bpy
import bmesh

import miniature_kit as kit
import battery_builder_153 as shared


def build_turret_materials(prefix="Trt"):
    mats = shared.build_infra_materials(prefix)

    # Industrial blue-grey weathered steel (#505E6C .. #6C7B8A)
    m, nb, bsdf = kit.new_material(f"{prefix}_BlueSteel")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.2), 0.28, 0.72), kit.hex_lin("#4F5D6B"), kit.hex_lin("#6D7D8E"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.42)
    base = nb.mix(edge, base, kit.hex_lin("#9BAAB8"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.48, 0.0), base, kit.hex_lin("#1F252C"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.48)
    kit.bsdf_set(bsdf, "Metallic", 0.36)
    mats["blue_steel"] = m

    # Warm ceramic off-white armor & CIWS radome (#C8C3B8 .. #E5E0D4)
    m, nb, bsdf = kit.new_material(f"{prefix}_CeramicWhite")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.2, 2.0), 0.30, 0.72), kit.hex_lin("#C5BFB3"), kit.hex_lin("#E4DFD2"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#F4F1EA"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.42, 0.0), base, kit.hex_lin("#58534A"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.44)
    kit.bsdf_set(bsdf, "Metallic", 0.10)
    mats["ceramic_white"] = m

    # Dark gunmetal barrels & receivers (#181C22 .. #2C333C)
    m, nb, bsdf = kit.new_material(f"{prefix}_Gunmetal")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.32, 0.68), kit.hex_lin("#191D23"), kit.hex_lin("#2D343E"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.48)
    base = nb.mix(edge, base, kit.hex_lin("#74808E"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.34)
    kit.bsdf_set(bsdf, "Metallic", 0.82)
    mats["gunmetal"] = m

    # Brass / warm metallic belt-feed ammunition (#9E7A34 .. #C9A24B)
    m, nb, bsdf = kit.new_material(f"{prefix}_BrassAmmo")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.8, 2.0), 0.30, 0.70), kit.hex_lin("#997632"), kit.hex_lin("#C8A24A"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.36)
    kit.bsdf_set(bsdf, "Metallic", 0.78)
    mats["brass_ammo"] = m

    # Painted matte oxide red warhead tip (#8C3C2D .. #B4503C)
    m, nb, bsdf = kit.new_material(f"{prefix}_WarheadRed")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.32, 0.68), kit.hex_lin("#8C3C2D"), kit.hex_lin("#B54F3B"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.54)
    kit.bsdf_set(bsdf, "Metallic", 0.14)
    mats["warhead_red"] = m

    # Saturated electric cyan (#38EEFF .. #5EF2FF) calibrated for AgX saturation
    m, nb, bsdf = kit.new_material(f"{prefix}_TurretCyan")
    cy = kit.hex_lin("#2CEEFF")
    nb._in(bsdf.inputs["Base Color"], cy)
    kit.bsdf_set(bsdf, "Roughness", 0.18)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), cy)
    kit.bsdf_set(bsdf, "Emission Strength", 2.9)
    mats["cyan"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_TurretCyanCore")
    cy2 = kit.hex_lin("#5EF2FF")
    nb._in(bsdf.inputs["Base Color"], cy2)
    kit.bsdf_set(bsdf, "Roughness", 0.14)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), cy2)
    kit.bsdf_set(bsdf, "Emission Strength", 3.6)
    mats["cyan_core"] = m

    return mats


def _p(obj, parent):
    if obj is not None:
        obj.parent = parent
    return obj


def _pipe_parented(name, pts, radius, mat, parent=None, verts=12):
    before = set(bpy.data.objects)
    shared.add_pipe_path(name, pts, radius, mat, verts=verts)
    if parent is not None:
        for obj in bpy.data.objects:
            if obj not in before:
                obj.parent = parent


def _add_grab_handle(name, loc_xyz, rot_xyz, width, mat, parent=None):
    w = width * 0.5
    pts = [(-0.014, -w, 0.0), (0.0, -w, 0.0), (0.0, +w, 0.0), (-0.014, +w, 0.0)]
    piv = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = loc_xyz
    piv.rotation_euler = rot_xyz
    if parent is not None:
        piv.parent = parent
    _pipe_parented(f"{name}_Tube", pts, 0.0055, mat, parent=piv, verts=6)
    return piv


def add_hemisphere_dome(name, radius, loc_xyz, mat, parent=None, u_segs=24, v_segs=12):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=radius)
    to_del = [v for v in bm.verts if v.co.z < -0.002]
    bmesh.ops.delete(bm, geom=to_del, context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = kit.mesh_obj(name, bm, mat, smooth=True)
    obj.location = loc_xyz
    if parent is not None:
        obj.parent = parent
    return obj


def add_turret_foundation(lv, mats):
    """Builds 3-tier fixed concrete slab, wrap-around corner brackets, stencil, pedestal & perimeter props."""
    if lv == 1:
        slab_w, slab_h = 0.98, 0.072
        pad_z = shared.add_foundation_pad(slab_w, slab_h, mats, lv=3, brackets=True)
        shared.add_stencil("01", "vert", (-0.21, -slab_w * 0.504, slab_h * 0.52), mats["stencil_white"])

        # Stepped circular pedestal + 4 diagonal 3-fin radial gussets
        kit.cyl("PedRingBot", r=0.335, r2=0.315, depth=0.055, loc=(0.0, 0.0, pad_z + 0.027), mat=mats["blue_steel"], verts=28)
        kit.cyl("PedRingTop", r=0.285, r2=0.275, depth=0.036, loc=(0.0, 0.0, pad_z + 0.068), mat=mats["dark_steel"], verts=24)
        for qk in range(4):
            ang = (qk + 0.5) * (math.pi * 0.5)
            for fk in (-0.16, 0.0, 0.16):
                fa = ang + fk
                kit.box(
                    f"PedFin_{qk}_{fk:.2f}",
                    (0.085, 0.016, 0.062),
                    (math.cos(fa) * 0.34, math.sin(fa) * 0.34, pad_z + 0.030),
                    rot=(0.0, 0.0, fa),
                    mat=mats["blue_steel"],
                    bevel=0.003,
                    segs=1,
                )

        # Fixed perimeter props (clear of rotating yokes): front-right ammo crate & cyan power box
        kit.box("FndAmmo1", (0.125, 0.078, 0.075), (0.31, -0.35, pad_z + 0.037), rot=(0.0, 0.0, math.radians(-12.0)), mat=mats["olive_metal"], bevel=0.006, segs=1)
        kit.box("FndJunc1", (0.092, 0.092, 0.058), (0.14, -0.37, pad_z + 0.029), mat=mats["steel_grey"], bevel=0.005, segs=1)
        kit.box("FndJunc1CyanTop", (0.058, 0.058, 0.012), (0.14, -0.37, pad_z + 0.058), mat=mats["cyan"], bevel=0.002, segs=1)
        kit.box("FndJunc1CyanSide", (0.044, 0.012, 0.020), (0.14, -0.415, pad_z + 0.034), mat=mats["cyan"], bevel=0.002, segs=1)
        shared.add_pipe_path("FndCable1A", [(0.19, -0.36, pad_z + 0.020), (0.28, -0.31, pad_z + 0.012), (0.31, -0.18, pad_z + 0.012)], 0.009, mats["dark_steel"], verts=8)
        shared.add_pipe_path("FndCable1B", [(0.10, -0.34, pad_z + 0.020), (0.06, -0.30, pad_z + 0.025)], 0.009, mats["dark_steel"], verts=8)

        # Rear-left compact cyan relay box so cyan telemetry is visible from rear angles d3..d6
        kit.box("FndRearBox1", (0.088, 0.078, 0.052), (-0.37, 0.34, pad_z + 0.026), mat=mats["dark_steel"], bevel=0.005, segs=1)
        kit.box("FndRearCyan1", (0.062, 0.054, 0.012), (-0.37, 0.34, pad_z + 0.052), mat=mats["cyan"], bevel=0.002, segs=1)
        return pad_z + 0.086

    if lv == 2:
        slab_w, slab_h = 1.00, 0.074
        pad_z = shared.add_foundation_pad(slab_w, slab_h, mats, lv=3, brackets=True)
        shared.add_stencil("02", "vert", (-0.21, -slab_w * 0.504, slab_h * 0.52), mats["stencil_white"])

        # Wide circular drum pedestal + hazard stripe collar ring
        kit.cyl("PedDrum2", r=0.355, r2=0.345, depth=0.062, loc=(0.0, 0.0, pad_z + 0.031), mat=mats["dark_steel"], verts=28)
        kit.cyl("PedHaz2", r=0.332, r2=0.315, depth=0.026, loc=(0.0, 0.0, pad_z + 0.072), mat=mats["hazard_stripes"], verts=28)
        kit.cyl("PedDeck2", r=0.308, r2=0.298, depth=0.024, loc=(0.0, 0.0, pad_z + 0.094), mat=mats["steel_grey"], verts=28)

        # Stacked ammo crates + dual-LED junction box on -X/-Y perimeter + front-right cyan relay
        kit.box("FndAmmo2A", (0.115, 0.078, 0.062), (-0.35, -0.18, pad_z + 0.031), rot=(0.0, 0.0, math.radians(15.0)), mat=mats["olive_metal"], bevel=0.005, segs=1)
        kit.box("FndAmmo2B", (0.105, 0.070, 0.054), (-0.35, -0.18, pad_z + 0.086), rot=(0.0, 0.0, math.radians(10.0)), mat=mats["olive_metal"], bevel=0.005, segs=1)
        kit.box("FndJunc2", (0.105, 0.098, 0.058), (-0.34, -0.32, pad_z + 0.029), mat=mats["steel_grey"], bevel=0.005, segs=1)
        kit.box("FndJunc2Cyan", (0.064, 0.036, 0.012), (-0.34, -0.32, pad_z + 0.059), mat=mats["cyan"], bevel=0.002, segs=1)
        shared.add_pipe_path("FndCable2A", [(-0.29, -0.34, pad_z + 0.020), (-0.24, -0.29, pad_z + 0.015), (-0.18, -0.27, pad_z + 0.024)], 0.0085, mats["dark_steel"], verts=8)
        shared.add_pipe_path("FndCable2B", [(-0.29, -0.30, pad_z + 0.020), (-0.23, -0.25, pad_z + 0.015), (-0.17, -0.24, pad_z + 0.024)], 0.0085, mats["dark_steel"], verts=8)

        kit.box("FndRightBox2", (0.086, 0.086, 0.048), (0.34, -0.34, pad_z + 0.024), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("FndRightCyan2", (0.056, 0.056, 0.012), (0.34, -0.34, pad_z + 0.049), mat=mats["cyan"], bevel=0.002, segs=1)
        kit.box("FndBackBox2", (0.086, 0.086, 0.048), (0.35, 0.35, pad_z + 0.024), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("FndBackCyan2", (0.056, 0.056, 0.012), (0.35, 0.35, pad_z + 0.049), mat=mats["cyan"], bevel=0.002, segs=1)
        return pad_z + 0.106

    # lv == 3
    slab_w, slab_h = 1.02, 0.076
    pad_z = shared.add_foundation_pad(slab_w, slab_h, mats, lv=3, brackets=True)
    shared.add_stencil("03", "vert", (-0.22, -slab_w * 0.504, slab_h * 0.52), mats["stencil_white"])

    # Octagonal steel deck raised on 4 cylindrical shock mounts
    for sx in (-0.28, 0.28):
        for sy in (-0.28, 0.28):
            kit.cyl(f"FndShock_{int(sx*10)}_{int(sy*10)}", r=0.046, depth=0.052, loc=(sx, sy, pad_z + 0.026), mat=mats["dark_steel"], verts=14)
            kit.cyl(f"FndShockCap_{int(sx*10)}_{int(sy*10)}", r=0.036, depth=0.018, loc=(sx, sy, pad_z + 0.052), mat=mats["steel_grey"], verts=14)
    kit.box("PedOct3", (0.66, 0.66, 0.046), (0.0, 0.0, pad_z + 0.056), mat=mats["blue_steel"], bevel=0.058, segs=1)
    kit.cyl("PedRing3", r=0.295, r2=0.285, depth=0.042, loc=(0.0, 0.0, pad_z + 0.098), mat=mats["dark_steel"], verts=28)
    kit.box("FndWarnPlate3", (0.072, 0.010, 0.032), (-0.12, -0.332, pad_z + 0.056), mat=mats["hazard_stripes"], bevel=0.001, segs=1)

    # Front-right & rear-left armored cyan power distribution bars
    for tag, (jx, jy, jang) in (("F", (0.24, -0.37, 0.0)), ("R", (-0.26, 0.36, math.pi))):
        jpiv = bpy.data.objects.new(f"FndCyanBox_{tag}", None)
        bpy.context.scene.collection.objects.link(jpiv)
        jpiv.location = (jx, jy, pad_z)
        jpiv.rotation_euler = (0.0, 0.0, jang)
        _p(kit.box(f"FndBox_{tag}", (0.145, 0.072, 0.048), (0.0, 0.0, 0.024), mat=mats["steel_grey"], bevel=0.005, segs=1), jpiv)
        _p(kit.box(f"FndBarTop_{tag}", (0.105, 0.036, 0.012), (0.0, 0.0, 0.050), mat=mats["cyan"], bevel=0.002, segs=1), jpiv)
        _p(kit.box(f"FndBarSide_{tag}", (0.105, 0.012, 0.020), (0.0, -0.036, 0.024), mat=mats["cyan"], bevel=0.002, segs=1), jpiv)
        _pipe_parented(f"FndPipeA_{tag}", [(-0.07, 0.0, 0.020), (-0.12, 0.02, 0.012), (-0.14, 0.07, 0.035)], 0.009, mats["dark_steel"], parent=jpiv, verts=8)
        _pipe_parented(f"FndPipeB_{tag}", [(0.07, 0.0, 0.020), (0.11, 0.03, 0.012), (0.11, 0.09, 0.035)], 0.009, mats["dark_steel"], parent=jpiv, verts=8)

    return pad_z + 0.118


def render_vulcan_level_dirs(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 136, 144, 68, 104
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=96)
    mats = build_turret_materials(f"Vul{lv}")
    deck_z = add_turret_foundation(lv, mats)

    yaw_piv = bpy.data.objects.new(f"Vul{lv}YawPivot", None)
    bpy.context.scene.collection.objects.link(yaw_piv)

    if lv == 1:
        # Rotating turntable deck + twin tapered blue-steel yoke towers with hatches & grab handles
        _p(kit.cyl("Vul1Deck", r=0.265, r2=0.258, depth=0.024, loc=(0.0, 0.0, deck_z + 0.012), mat=mats["blue_steel"], verts=24), yaw_piv)
        for side in (-1.0, 1.0):
            sy = side * 0.160
            _p(kit.box(f"Vul1Yoke_{side}", (0.205, 0.088, 0.320), (-0.01, sy, deck_z + 0.178), mat=mats["blue_steel"], bevel=0.012, segs=2, taper_top=(0.68, 0.72)), yaw_piv)
            _p(kit.box(f"Vul1HatchU_{side}", (0.090, 0.014, 0.095), (-0.01, side * 0.200, deck_z + 0.235), mat=mats["steel_grey"], bevel=0.003, segs=1), yaw_piv)
            _p(kit.box(f"Vul1HatchL_{side}", (0.095, 0.014, 0.075), (-0.01, side * 0.202, deck_z + 0.130), mat=mats["steel_grey"], bevel=0.003, segs=1), yaw_piv)
            _add_grab_handle(f"Vul1Grab_{side}", (-0.01, side * 0.208, deck_z + 0.245), (0.0, 0.0, math.pi * 0.5 * side), 0.042, mats["dark_steel"], parent=yaw_piv)

        # Heavy autocannon receiver + rear cylinders + perforated shroud + ribbed mid barrel + boxy 3-bore muzzle brake
        gz = deck_z + 0.305
        _p(kit.box("Vul1Rec", (0.28, 0.20, 0.15), (0.02, 0.0, gz), mat=mats["blue_steel"], bevel=0.014, segs=2), yaw_piv)
        for vi in range(5):
            _p(kit.box(f"Vul1Vent_{vi}", (0.010, 0.208, 0.044), (-0.045 + vi * 0.022, 0.0, gz + 0.012), mat=mats["dark_steel"], bevel=0.001, segs=1), yaw_piv)
        _p(kit.cyl("Vul1BufTop", r=0.068, depth=0.18, loc=(-0.18, 0.045, gz + 0.040), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["ceramic_white"], verts=16), yaw_piv)
        _p(kit.cyl("Vul1BufLow", r=0.044, depth=0.16, loc=(-0.19, -0.040, gz - 0.032), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=14), yaw_piv)
        # Rear cyan telemetry bar (for d3..d6)
        _p(kit.box("Vul1RearCyan", (0.020, 0.095, 0.028), (-0.275, 0.0, gz + 0.035), mat=mats["cyan"], bevel=0.002, segs=1), yaw_piv)

        # Perforated barrel jacket + ribbed mid + boxy 3-port muzzle brake
        _p(kit.box("Vul1Shroud", (0.24, 0.125, 0.115), (0.26, 0.0, gz), mat=mats["steel_grey"], bevel=0.016, segs=2), yaw_piv)
        for side in (-1.0, 1.0):
            for hi in range(5):
                for hz in (-0.024, 0.024):
                    _p(kit.cyl(f"Vul1Hole_{side}_{hi}_{hz:.2f}", r=0.0095, depth=0.012, loc=(0.18 + hi * 0.036, side * 0.062, gz + hz), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["dark_steel"], verts=8), yaw_piv)
        _p(kit.cyl("Vul1CoreBar", r=0.024, depth=0.24, loc=(0.45, 0.0, gz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=14), yaw_piv)
        for ri in range(7):
            _p(kit.cyl(f"Vul1Rib_{ri}", r=0.036, depth=0.012, loc=(0.39 + ri * 0.022, 0.0, gz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=14), yaw_piv)
        _p(kit.box("Vul1MuzzleBox", (0.105, 0.092, 0.072), (0.585, 0.0, gz), mat=mats["gunmetal"], bevel=0.008, segs=2), yaw_piv)
        for by in (-0.022, 0.0, 0.022):
            _p(kit.cyl(f"Vul1Bore_{by:.2f}", r=0.0085, depth=0.018, loc=(0.635, by, gz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=8), yaw_piv)

        # Right-top electro-optical sensor pod w/ cyan lens + rear indicator
        _p(kit.box("Vul1OptArm", (0.095, 0.088, 0.095), (0.02, -0.095, gz + 0.110), mat=mats["blue_steel"], bevel=0.008, segs=1), yaw_piv)
        _p(kit.box("Vul1OptLens", (0.022, 0.058, 0.058), (0.070, -0.095, gz + 0.112), mat=mats["cyan"], bevel=0.003, segs=1), yaw_piv)
        _p(kit.box("Vul1OptRearCyan", (0.018, 0.048, 0.024), (-0.030, -0.095, gz + 0.118), mat=mats["cyan"], bevel=0.002, segs=1), yaw_piv)
        shared.add_point_light("Vul1GlowPt", (0.18, -0.10, gz + 0.12), color=(0.28, 0.94, 1.0), energy=0.90, radius=0.08).parent = yaw_piv
        prefix = "vulcan_d"

    elif lv == 2:
        # Ceramic white armored cheeks + circular trunnion drums + front angled shields + 6-barrel Gatling
        _p(kit.cyl("Vul2Deck", r=0.295, r2=0.288, depth=0.024, loc=(0.0, 0.0, deck_z + 0.012), mat=mats["dark_steel"], verts=24), yaw_piv)
        gz = deck_z + 0.255
        for side in (-1.0, 1.0):
            _p(kit.box(f"Vul2Cheek_{side}", (0.27, 0.082, 0.295), (-0.02, side * 0.175, deck_z + 0.165), mat=mats["ceramic_white"], bevel=0.014, segs=2, taper_top=(0.76, 0.80)), yaw_piv)
            # Large circular armored trunnion drum
            _p(kit.cyl(f"Vul2Drum_{side}", r=0.104, depth=0.068, loc=(-0.10, side * 0.222, gz + 0.015), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["ceramic_white"], verts=20), yaw_piv)
            _p(kit.cyl(f"Vul2DrumIn_{side}", r=0.068, depth=0.076, loc=(-0.10, side * 0.222, gz + 0.015), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["gunmetal"], verts=18), yaw_piv)
            # Forward sloped ballistic shield wings flanking the Gatling
            _p(kit.box(f"Vul2Shield_{side}", (0.20, 0.055, 0.215), (0.15, side * 0.135, deck_z + 0.145), rot=(0.0, math.radians(-14.0), side * math.radians(-10.0)), mat=mats["ceramic_white"], bevel=0.010, segs=2), yaw_piv)

        # Central white armored hull + rear bustle w/ rear cyan bar
        _p(kit.box("Vul2Hull", (0.34, 0.24, 0.22), (-0.02, 0.0, gz + 0.025), mat=mats["ceramic_white"], bevel=0.018, segs=2), yaw_piv)
        _p(kit.box("Vul2Bustle", (0.14, 0.19, 0.15), (-0.23, 0.0, gz + 0.055), mat=mats["ceramic_white"], bevel=0.012, segs=2), yaw_piv)
        _p(kit.box("Vul2RearCyan", (0.020, 0.12, 0.032), (-0.305, 0.0, gz + 0.055), mat=mats["cyan"], bevel=0.002, segs=1), yaw_piv)

        # Roof trapezoidal cyan sensor hood
        _p(kit.box("Vul2Hood", (0.14, 0.15, 0.088), (-0.01, 0.0, gz + 0.165), mat=mats["ceramic_white"], bevel=0.012, segs=2, taper_top=(0.76, 0.78)), yaw_piv)
        _p(kit.box("Vul2HoodCyan", (0.024, 0.095, 0.044), (0.058, 0.0, gz + 0.165), mat=mats["cyan"], bevel=0.003, segs=1), yaw_piv)
        _p(kit.box("Vul2HoodBackCyan", (0.020, 0.085, 0.026), (-0.082, 0.0, gz + 0.168), mat=mats["cyan"], bevel=0.002, segs=1), yaw_piv)

        # 6-barrel rotary Gatling + perforated muzzle shroud + curved brass ammo belt below
        _p(kit.cyl("Vul2Hub", r=0.068, r2=0.058, depth=0.10, loc=(0.17, 0.0, gz - 0.010), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=16), yaw_piv)
        for bi in range(6):
            ang = bi * (math.pi / 3.0)
            _p(kit.cyl(f"Vul2Bar_{bi}", r=0.011, depth=0.39, loc=(0.39, math.cos(ang) * 0.035, gz - 0.010 + math.sin(ang) * 0.035), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=10), yaw_piv)
        _p(kit.cyl("Vul2Spindle", r=0.015, depth=0.38, loc=(0.39, 0.0, gz - 0.010), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=10), yaw_piv)
        _p(kit.cyl("Vul2Clamp", r=0.049, depth=0.034, loc=(0.35, 0.0, gz - 0.010), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=16), yaw_piv)
        _p(kit.cyl("Vul2MuzzleShroud", r=0.052, depth=0.105, loc=(0.545, 0.0, gz - 0.010), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=18), yaw_piv)
        for ci in range(4):
            _p(kit.box(f"Vul2Ammo_{ci}", (0.022, 0.048, 0.018), (0.09 + ci * 0.026, 0.0, deck_z + 0.115 + ci * 0.026), rot=(0.0, math.radians(-22.0), 0.0), mat=mats["brass_ammo"], bevel=0.002, segs=1), yaw_piv)
        shared.add_point_light("Vul2GlowPt", (0.16, 0.0, gz + 0.18), color=(0.28, 0.94, 1.0), energy=0.95, radius=0.09).parent = yaw_piv
        prefix = "vulcan_lv2_d"

    else:  # lv == 3
        # Heavy blue-steel ladder-rung yoke towers, exposed X-truss gun cradle, underslung drum & tall Phalanx CIWS radome
        _p(kit.cyl("Vul3Deck", r=0.275, r2=0.268, depth=0.024, loc=(0.0, 0.0, deck_z + 0.012), mat=mats["blue_steel"], verts=24), yaw_piv)
        gz = deck_z + 0.250
        for side in (-1.0, 1.0):
            sy = side * 0.190
            _p(kit.box(f"Vul3Yoke_{side}", (0.265, 0.105, 0.365), (-0.01, sy, deck_z + 0.200), mat=mats["blue_steel"], bevel=0.014, segs=2, taper_top=(0.76, 0.78)), yaw_piv)
            _p(kit.box(f"Vul3HatchA_{side}", (0.110, 0.014, 0.110), (-0.01, side * 0.240, deck_z + 0.245), mat=mats["steel_grey"], bevel=0.003, segs=1), yaw_piv)
            _p(kit.box(f"Vul3HatchB_{side}", (0.115, 0.014, 0.085), (-0.01, side * 0.242, deck_z + 0.130), mat=mats["steel_grey"], bevel=0.003, segs=1), yaw_piv)
            for ri in range(4):
                rz = deck_z + 0.105 + ri * 0.068
                _add_grab_handle(f"Vul3RungF_{side}_{ri}", (0.118, side * 0.190, rz), (0.0, 0.0, 0.0), 0.044, mats["dark_steel"], parent=yaw_piv)
                _add_grab_handle(f"Vul3RungB_{side}_{ri}", (-0.138, side * 0.190, rz), (0.0, 0.0, math.pi), 0.044, mats["dark_steel"], parent=yaw_piv)

        # Central armor block + exposed X-braced steel gun cradle truss
        _p(kit.box("Vul3CenterBox", (0.24, 0.26, 0.22), (-0.03, 0.0, deck_z + 0.285), mat=mats["blue_steel"], bevel=0.014, segs=2), yaw_piv)
        for cx in (0.08, 0.24):
            for cy in (-0.105, 0.105):
                _p(kit.box(f"Vul3TrussCol_{cx:.2f}_{cy:.2f}", (0.022, 0.022, 0.145), (cx, cy, gz + 0.025), mat=mats["steel_grey"], bevel=0.003, segs=1), yaw_piv)
        for cy in (-0.105, 0.105):
            _pipe_parented(f"Vul3TrussTop_{cy:.2f}", [(0.08, cy, gz + 0.090), (0.24, cy, gz + 0.090)], 0.011, mats["steel_grey"], parent=yaw_piv, verts=6)
            _pipe_parented(f"Vul3TrussXA_{cy:.2f}", [(0.08, cy, gz - 0.040), (0.24, cy, gz + 0.090)], 0.009, mats["dark_steel"], parent=yaw_piv, verts=6)
            _pipe_parented(f"Vul3TrussXB_{cy:.2f}", [(0.08, cy, gz + 0.090), (0.24, cy, gz - 0.040)], 0.009, mats["dark_steel"], parent=yaw_piv, verts=6)

        # Underslung ammo drum + curved brass belt
        _p(kit.cyl("Vul3AmmoDrum", r=0.082, depth=0.19, loc=(0.06, 0.0, deck_z + 0.125), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=18), yaw_piv)
        for bi in range(6):
            ang = math.radians(-20 + bi * 22)
            _p(kit.box(f"Vul3Belt_{bi}", (0.028, 0.036, 0.016), (-0.01 + math.cos(ang) * 0.095, math.sin(ang) * 0.095, deck_z + 0.125), rot=(0.0, 0.0, ang), mat=mats["brass_ammo"], bevel=0.002, segs=1), yaw_piv)

        # Heavy 6-barrel Gatling protruding through cradle
        _p(kit.cyl("Vul3Hub", r=0.062, depth=0.08, loc=(0.24, 0.0, gz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=16), yaw_piv)
        for bi in range(6):
            ang = bi * (math.pi / 3.0)
            _p(kit.cyl(f"Vul3Bar_{bi}", r=0.011, depth=0.38, loc=(0.43, math.cos(ang) * 0.034, gz + math.sin(ang) * 0.034), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=10), yaw_piv)
        _p(kit.cyl("Vul3Spindle", r=0.014, depth=0.37, loc=(0.43, 0.0, gz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=10), yaw_piv)
        _p(kit.cyl("Vul3Clamp", r=0.048, depth=0.030, loc=(0.39, 0.0, gz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=16), yaw_piv)
        _p(kit.cyl("Vul3Muzzle", r=0.052, depth=0.105, loc=(0.575, 0.0, gz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=18), yaw_piv)

        # Tall ceramic white Phalanx CIWS cylindrical radome + dome cap + side FLIR optic pod
        rad_z0 = deck_z + 0.395
        _p(kit.box("Vul3RadCollar", (0.28, 0.28, 0.055), (-0.02, 0.0, rad_z0 + 0.022), mat=mats["steel_grey"], bevel=0.010, segs=1), yaw_piv)
        _p(kit.cyl("Vul3RadBody", r=0.142, depth=0.33, loc=(-0.02, 0.0, rad_z0 + 0.205), mat=mats["ceramic_white"], verts=28), yaw_piv)
        add_hemisphere_dome("Vul3RadDome", 0.142, (-0.02, 0.0, rad_z0 + 0.370), mats["ceramic_white"], parent=yaw_piv)
        _p(kit.box("Vul3RadCyanBack", (0.018, 0.105, 0.028), (-0.165, 0.0, rad_z0 + 0.055), mat=mats["cyan"], bevel=0.002, segs=1), yaw_piv)

        # Right-side electro-optical FLIR sensor pod
        _p(kit.box("Vul3FlirBox", (0.115, 0.088, 0.092), (0.03, -0.175, rad_z0 + 0.285), mat=mats["steel_grey"], bevel=0.010, segs=1), yaw_piv)
        _p(kit.cyl("Vul3FlirLens", r=0.038, depth=0.022, loc=(0.092, -0.175, rad_z0 + 0.288), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan"], verts=16), yaw_piv)
        _p(kit.cyl("Vul3FlirCore", r=0.022, depth=0.025, loc=(0.095, -0.175, rad_z0 + 0.288), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan_core"], verts=14), yaw_piv)
        _p(kit.box("Vul3FlirBackCyan", (0.016, 0.044, 0.022), (-0.032, -0.175, rad_z0 + 0.288), mat=mats["cyan"], bevel=0.002, segs=1), yaw_piv)
        _p(kit.cyl("Vul3FlirSub", r=0.026, depth=0.068, loc=(0.03, -0.175, rad_z0 + 0.210), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=12), yaw_piv)
        shared.add_point_light("Vul3GlowPt", (0.18, -0.16, rad_z0 + 0.29), color=(0.28, 0.94, 1.0), energy=1.05, radius=0.09).parent = yaw_piv
        prefix = "vulcan_lv3_d"

    add_shadow_catcher_fn(size=2.8)
    out = {}
    for d_idx in range(8):
        yaw_piv.rotation_euler = (0.0, 0.0, -d_idx * (math.pi * 0.25))
        bpy.context.view_layer.update()
        key = f"{prefix}{d_idx}"
        bpy.context.scene.render.filepath = os.path.join(out_dir, f"{key}.webp")
        bpy.ops.render.render(write_still=True)
        out[key] = {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
    return out
