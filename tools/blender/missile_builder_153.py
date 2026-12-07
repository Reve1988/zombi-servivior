"""High-detail #153 Missile Pod (로켓포대 Lv.1~3 x 8 dirs = 24 sprites) builder.

Faithful to share/design/missile_pod/missile_pod_lv1..3_concept.jpg:
  - Reuses vulcan_builder_153's 3-tier fixed concrete/armor foundations ('01'..'03') & powered cyan (#5EF2FF) kit.
  - Rotating elevated launcher assembly (0..-315 deg in 45-deg steps):
    * Lv.1 (경량로켓포대): open A-frame yokes, hydraulic piston, twin bolted olive canisters w/ hazard stripes, protruding white+red warheads, top-left cyan optic pod.
    * Lv.2 (전술로켓포대): hazard-striped drum base, ceramic white yoke cheeks & circular drums, wide 6-tube (3x2) armored pod, top cyan optic visor.
    * Lv.3 (다연장로켓포대): shock-mounted octagonal deck, heavy blue-steel ladder-rung yokes, 12-tube (4x3) heavy MLRS pod w/ white front armor collar, flat octagonal radar dome & right cyan FLIR pod.
  - Canvas: 136x144 logical px (544x576 native 4x WebP, origin 68,104).
"""

import math
import os
import bpy

import miniature_kit as kit
import battery_builder_153 as shared
import vulcan_builder_153 as vulcan_kit


def _p(obj, parent):
    obj.parent = parent
    return obj


def _add_warhead_tube(name, center_xyz, tube_r, mats, parent):
    """Dark recessed launch tube + protruding matte ceramic white missile nosecone w/ red tip."""
    tx, ty, tz = center_xyz
    _p(kit.cyl(f"{name}_Tube", r=tube_r, depth=0.055, loc=(tx - 0.015, ty, tz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=16), parent)
    _p(kit.cyl(f"{name}_BezelRim", r=tube_r + 0.008, r2=tube_r + 0.005, depth=0.022, loc=(tx + 0.004, ty, tz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=16), parent)
    # Conical white rocket nose + matte red tip
    _p(kit.cyl(f"{name}_Cone", r=tube_r * 0.68, r2=tube_r * 0.24, depth=0.068, loc=(tx + 0.024, ty, tz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["ceramic_white"], verts=14), parent)
    _p(kit.cyl(f"{name}_Tip", r=tube_r * 0.24, r2=0.003, depth=0.030, loc=(tx + 0.070, ty, tz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["warhead_red"], verts=12), parent)


def render_missile_level_dirs(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 136, 144, 68, 104
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=96)
    mats = vulcan_kit.build_turret_materials(f"Msl{lv}")
    deck_z = vulcan_kit.add_turret_foundation(lv, mats)

    yaw_piv = bpy.data.objects.new(f"Msl{lv}YawPivot", None)
    bpy.context.scene.collection.objects.link(yaw_piv)

    pitch_piv = bpy.data.objects.new(f"Msl{lv}PitchPivot", None)
    pitch_piv.parent = yaw_piv
    bpy.context.scene.collection.objects.link(pitch_piv)

    if lv == 1:
        _p(kit.cyl("Msl1Deck", r=0.265, r2=0.258, depth=0.024, loc=(0.0, 0.0, deck_z + 0.012), mat=mats["blue_steel"], verts=24), yaw_piv)
        for side in (-1.0, 1.0):
            sy = side * 0.160
            _p(kit.box(f"Msl1Yoke_{side}", (0.205, 0.088, 0.315), (-0.01, sy, deck_z + 0.175), mat=mats["blue_steel"], bevel=0.012, segs=2, taper_top=(0.68, 0.72)), yaw_piv)
            _p(kit.box(f"Msl1HatchU_{side}", (0.090, 0.014, 0.092), (-0.01, side * 0.200, deck_z + 0.232), mat=mats["steel_grey"], bevel=0.003, segs=1), yaw_piv)
            _p(kit.box(f"Msl1HatchL_{side}", (0.095, 0.014, 0.072), (-0.01, side * 0.202, deck_z + 0.128), mat=mats["steel_grey"], bevel=0.003, segs=1), yaw_piv)
            vulcan_kit._add_grab_handle(f"Msl1Grab_{side}", (-0.01, side * 0.208, deck_z + 0.240), (0.0, 0.0, math.pi * 0.5 * side), 0.040, mats["dark_steel"], parent=yaw_piv)

        # Central hydraulic elevation piston between deck & launcher underside
        vulcan_kit._pipe_parented("Msl1Piston", [(0.11, 0.0, deck_z + 0.026), (-0.01, 0.0, deck_z + 0.235)], 0.018, mats["steel_grey"], parent=yaw_piv, verts=12)
        vulcan_kit._pipe_parented("Msl1PistonBase", [(0.11, 0.0, deck_z + 0.026), (0.05, 0.0, deck_z + 0.130)], 0.025, mats["dark_steel"], parent=yaw_piv, verts=12)

        pitch_piv.location = (-0.01, 0.0, deck_z + 0.315)
        pitch_piv.rotation_euler = (0.0, math.radians(-14.0), 0.0)

        # Cross bridge connecting twin launch pods + rear cyan bar
        _p(kit.box("Msl1Bridge", (0.20, 0.34, 0.095), (-0.01, 0.0, -0.02), mat=mats["steel_grey"], bevel=0.010, segs=2), pitch_piv)
        _p(kit.box("Msl1RearCyan", (0.020, 0.105, 0.028), (-0.28, 0.0, 0.015), mat=mats["cyan"], bevel=0.002, segs=1), pitch_piv)
        _p(kit.box("Msl1RearBridge", (0.06, 0.26, 0.06), (-0.24, 0.0, 0.010), mat=mats["dark_steel"], bevel=0.006, segs=1), pitch_piv)

        # Twin side-by-side olive octagonal/chamfered canisters w/ steel strap bands & hazard patches
        for side in (-1.0, 1.0):
            cy = side * 0.140
            _p(kit.box(f"Msl1Pod_{side}", (0.50, 0.165, 0.165), (0.01, cy, 0.015), mat=mats["olive_metal"], bevel=0.024, segs=1), pitch_piv)
            for bx in (-0.14, 0.11):
                _p(kit.box(f"Msl1Strap_{side}_{bx:.2f}", (0.032, 0.178, 0.178), (bx, cy, 0.015), mat=mats["steel_grey"], bevel=0.018, segs=1), pitch_piv)
            _p(kit.box(f"Msl1Haz_{side}", (0.090, 0.012, 0.032), (0.175, side * 0.222, -0.028), mat=mats["hazard_stripes"], bevel=0.001, segs=1), pitch_piv)
            _p(kit.box(f"Msl1FrontCap_{side}", (0.042, 0.180, 0.180), (0.262, cy, 0.015), mat=mats["steel_grey"], bevel=0.024, segs=1), pitch_piv)
            _p(kit.cyl(f"Msl1BackDrum_{side}", r=0.068, r2=0.056, depth=0.125, loc=(-0.285, cy, 0.028), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["ceramic_white"], verts=16), pitch_piv)
            _p(kit.cyl(f"Msl1BackLow_{side}", r=0.042, depth=0.105, loc=(-0.275, cy, -0.036), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=14), pitch_piv)
            _add_warhead_tube(f"Msl1Wh_{side}", (0.286, cy, 0.015), 0.062, mats, pitch_piv)

        # Top-left armored optic pod w/ cyan lens + rear indicator
        _p(kit.box("Msl1OptArm", (0.105, 0.092, 0.095), (0.13, 0.145, 0.135), mat=mats["blue_steel"], bevel=0.010, segs=1), pitch_piv)
        _p(kit.cyl("Msl1OptLens", r=0.034, depth=0.022, loc=(0.184, 0.145, 0.135), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan"], verts=16), pitch_piv)
        _p(kit.cyl("Msl1OptCore", r=0.020, depth=0.025, loc=(0.186, 0.145, 0.135), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan_core"], verts=14), pitch_piv)
        _p(kit.box("Msl1OptRear", (0.018, 0.048, 0.024), (0.072, 0.145, 0.140), mat=mats["cyan"], bevel=0.002, segs=1), pitch_piv)
        shared.add_point_light("Msl1GlowPt", (0.28, 0.14, deck_z + 0.44), color=(0.28, 0.94, 1.0), energy=0.95, radius=0.08).parent = yaw_piv
        prefix = "missile_d"

    elif lv == 2:
        _p(kit.cyl("Msl2Deck", r=0.295, r2=0.288, depth=0.024, loc=(0.0, 0.0, deck_z + 0.012), mat=mats["dark_steel"], verts=24), yaw_piv)
        gz = deck_z + 0.260
        for side in (-1.0, 1.0):
            _p(kit.box(f"Msl2Yoke_{side}", (0.22, 0.068, 0.295), (-0.01, side * 0.215, deck_z + 0.155), mat=mats["ceramic_white"], bevel=0.012, segs=2, taper_top=(0.74, 0.80)), yaw_piv)
            _p(kit.cyl(f"Msl2Drum_{side}", r=0.095, depth=0.058, loc=(-0.01, side * 0.252, gz + 0.010), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["ceramic_white"], verts=20), yaw_piv)
            _p(kit.cyl(f"Msl2DrumIn_{side}", r=0.062, depth=0.066, loc=(-0.01, side * 0.252, gz + 0.010), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["gunmetal"], verts=18), yaw_piv)

        _p(kit.box("Msl2Sled", (0.28, 0.34, 0.075), (0.05, 0.0, deck_z + 0.055), mat=mats["ceramic_white"], bevel=0.010, segs=2), yaw_piv)
        vulcan_kit._pipe_parented("Msl2Piston", [(0.14, 0.0, deck_z + 0.085), (0.04, 0.0, deck_z + 0.215)], 0.020, mats["steel_grey"], parent=yaw_piv, verts=12)

        pitch_piv.location = (-0.01, 0.0, gz + 0.015)
        pitch_piv.rotation_euler = (0.0, math.radians(-16.0), 0.0)

        # Wide chamfered ceramic white 6-tube (3x2) armored pod + twin slatted rear exhaust blocks + rear cyan bar
        _p(kit.box("Msl2PodBody", (0.44, 0.42, 0.265), (0.01, 0.0, 0.015), mat=mats["ceramic_white"], bevel=0.026, segs=2), pitch_piv)
        _p(kit.box("Msl2FrontFace", (0.048, 0.435, 0.275), (0.228, 0.0, 0.015), mat=mats["gunmetal"], bevel=0.022, segs=2), pitch_piv)
        for side in (-1.0, 1.0):
            _p(kit.box(f"Msl2RearVent_{side}", (0.105, 0.145, 0.195), (-0.235, side * 0.115, 0.015), mat=mats["steel_grey"], bevel=0.012, segs=2), pitch_piv)
        _p(kit.box("Msl2RearCyan", (0.020, 0.135, 0.036), (-0.275, 0.0, 0.020), mat=mats["cyan"], bevel=0.002, segs=1), pitch_piv)

        # 3 cols x 2 rows = 6 launch tubes w/ white+red warhead cones
        for rz in (-0.045, 0.075):
            for cy in (-0.125, 0.0, 0.125):
                _add_warhead_tube(f"Msl2Tube_{rz:.2f}_{cy:.2f}", (0.252, cy, rz), 0.046, mats, pitch_piv)

        # Centered roof optic hood w/ bright cyan front visor + rear cyan strip
        _p(kit.box("Msl2RoofHood", (0.145, 0.165, 0.085), (0.02, 0.0, 0.175), mat=mats["ceramic_white"], bevel=0.012, segs=2, taper_top=(0.74, 0.78)), pitch_piv)
        _p(kit.box("Msl2RoofCyan", (0.022, 0.105, 0.042), (0.090, 0.0, 0.175), mat=mats["cyan"], bevel=0.003, segs=1), pitch_piv)
        _p(kit.box("Msl2RoofBackCyan", (0.018, 0.095, 0.024), (-0.054, 0.0, 0.178), mat=mats["cyan"], bevel=0.002, segs=1), pitch_piv)
        shared.add_point_light("Msl2GlowPt", (0.20, 0.0, gz + 0.24), color=(0.28, 0.94, 1.0), energy=1.0, radius=0.09).parent = yaw_piv
        prefix = "missile_lv2_d"

    else:  # lv == 3
        # Heavy blue-steel ladder-rung yokes, twin elevation pistons, 12-tube (4x3) pod + octagonal white radar dome & FLIR pod
        _p(kit.cyl("Msl3Deck", r=0.285, r2=0.278, depth=0.024, loc=(0.0, 0.0, deck_z + 0.012), mat=mats["blue_steel"], verts=24), yaw_piv)
        gz = deck_z + 0.270
        for side in (-1.0, 1.0):
            sy = side * 0.245
            _p(kit.box(f"Msl3Yoke_{side}", (0.270, 0.100, 0.355), (-0.02, sy, deck_z + 0.195), mat=mats["blue_steel"], bevel=0.014, segs=2, taper_top=(0.76, 0.78)), yaw_piv)
            _p(kit.box(f"Msl3HatchA_{side}", (0.115, 0.014, 0.110), (-0.02, side * 0.292, deck_z + 0.240), mat=mats["steel_grey"], bevel=0.003, segs=1), yaw_piv)
            _p(kit.box(f"Msl3HatchB_{side}", (0.115, 0.014, 0.085), (-0.02, side * 0.294, deck_z + 0.130), mat=mats["steel_grey"], bevel=0.003, segs=1), yaw_piv)
            for ri in range(4):
                rz = deck_z + 0.105 + ri * 0.066
                vulcan_kit._add_grab_handle(f"Msl3RungF_{side}_{ri}", (0.115, sy, rz), (0.0, 0.0, 0.0), 0.044, mats["dark_steel"], parent=yaw_piv)
                vulcan_kit._add_grab_handle(f"Msl3RungB_{side}_{ri}", (-0.155, sy, rz), (0.0, 0.0, math.pi), 0.044, mats["dark_steel"], parent=yaw_piv)

        for py in (-0.075, 0.075):
            vulcan_kit._pipe_parented(f"Msl3Piston_{py:.2f}", [(0.12, py, deck_z + 0.026), (0.02, py, deck_z + 0.220)], 0.020, mats["steel_grey"], parent=yaw_piv, verts=12)

        pitch_piv.location = (-0.01, 0.0, gz + 0.045)
        pitch_piv.rotation_euler = (0.0, math.radians(-16.0), 0.0)

        # Massive 12-tube (4x3) heavy armored MLRS pod + bolted ceramic white front armor collar + louvered rear bank
        _p(kit.box("Msl3PodMain", (0.34, 0.44, 0.325), (-0.07, 0.0, 0.020), mat=mats["blue_steel"], bevel=0.024, segs=2), pitch_piv)
        _p(kit.box("Msl3Collar", (0.16, 0.455, 0.340), (0.12, 0.0, 0.020), mat=mats["ceramic_white"], bevel=0.022, segs=2), pitch_piv)
        _p(kit.box("Msl3FrontFace", (0.052, 0.460, 0.345), (0.218, 0.0, 0.020), mat=mats["gunmetal"], bevel=0.022, segs=2), pitch_piv)
        _p(kit.box("Msl3RearLouv", (0.110, 0.390, 0.275), (-0.275, 0.0, 0.020), mat=mats["steel_grey"], bevel=0.014, segs=2), pitch_piv)
        _p(kit.box("Msl3RearCyan", (0.022, 0.165, 0.038), (-0.332, 0.0, 0.020), mat=mats["cyan"], bevel=0.002, segs=1), pitch_piv)

        # 4 cols x 3 rows = 12 launch tubes w/ white+red warhead cones
        for rz in (-0.072, 0.020, 0.112):
            for cy in (-0.156, -0.052, 0.052, 0.156):
                _add_warhead_tube(f"Msl3Tube_{rz:.2f}_{cy:.2f}", (0.244, cy, rz), 0.039, mats, pitch_piv)

        # Flat-topped octagonal ceramic white radar dome + right-rear FLIR cyan optic pod
        _p(kit.cyl("Msl3RadarPed", r=0.155, depth=0.032, loc=(-0.03, 0.0, 0.195), mat=mats["steel_grey"], verts=8, smooth=False), pitch_piv)
        _p(kit.cyl("Msl3RadarDome", r=0.175, r2=0.135, depth=0.088, loc=(-0.03, 0.0, 0.245), rot=(0.0, 0.0, math.pi / 8.0), mat=mats["ceramic_white"], verts=8, smooth=False), pitch_piv)
        _p(kit.box("Msl3RadarBackCyan", (0.018, 0.085, 0.024), (-0.188, 0.0, 0.228), mat=mats["cyan"], bevel=0.002, segs=1), pitch_piv)

        _p(kit.box("Msl3FlirArm", (0.095, 0.085, 0.088), (-0.04, -0.195, 0.235), mat=mats["steel_grey"], bevel=0.009, segs=1), pitch_piv)
        _p(kit.cyl("Msl3FlirLens", r=0.036, depth=0.022, loc=(0.012, -0.195, 0.238), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan"], verts=16), pitch_piv)
        _p(kit.cyl("Msl3FlirCore", r=0.020, depth=0.025, loc=(0.015, -0.195, 0.238), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan_core"], verts=14), pitch_piv)
        _p(kit.box("Msl3FlirBackCyan", (0.016, 0.044, 0.022), (-0.092, -0.195, 0.238), mat=mats["cyan"], bevel=0.002, segs=1), pitch_piv)
        shared.add_point_light("Msl3GlowPt", (0.14, -0.18, gz + 0.30), color=(0.28, 0.94, 1.0), energy=1.05, radius=0.09).parent = yaw_piv
        prefix = "missile_lv3_d"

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
