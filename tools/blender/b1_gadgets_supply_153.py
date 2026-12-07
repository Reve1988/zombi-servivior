"""#153 B1 Supply Depot Gadgets Builder (20 sprites: b1_pallet_rack, b1_logistics_term, b1_ammo_press, b1_rocket_rig).

Concept art references:
  - b1_pallet_rack_concept.jpg     (unpowered: 0 cyan; orange beams + ingots + crates + pipes)
  - b1_logistics_term_concept.jpg  (powered: #5EF2FF cyan dual monitors + conveyor optical gate)
  - b1_ammo_press_concept.jpg      (unpowered: 0 cyan; twin orange presses + brass chute)
  - b1_rocket_rig_concept.jpg      (powered: #5EF2FF cyan scan halo + schematic console + overhead hoist)
"""

import math
import bpy

import miniature_kit as kit
import b1_gadget_kit_153 as gkit


def _build_pallet_rack(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.560, back_wall=True)
    objs = []

    # 2-Bay Steel Uprights & Safety-Orange Beams
    for ux in (-0.345, 0.0, 0.345):
        for uy in (0.105, 0.395):
            objs.append(kit.box(f"RackPost_{ux:.2f}_{uy:.2f}", (0.026, 0.026, 0.515), (ux, uy, 0.258), mat=mats["dark_steel"], bevel=0.002, segs=1))
    for sz in (0.195, 0.375):
        objs.append(kit.box(f"RackBeamF_{sz:.2f}", (0.715, 0.022, 0.032), (0.0, 0.105, sz), mat=mats["safety_orange"], bevel=0.003, segs=1))
        objs.append(kit.box(f"RackBeamB_{sz:.2f}", (0.715, 0.022, 0.032), (0.0, 0.395, sz), mat=mats["safety_orange"], bevel=0.003, segs=1))
        objs.append(kit.box(f"RackDeckL_{sz:.2f}", (0.318, 0.285, 0.016), (-0.172, 0.250, sz + 0.008), mat=mats["wood_oak"], bevel=0.002, segs=1))
        objs.append(kit.box(f"RackDeckR_{sz:.2f}", (0.318, 0.285, 0.016), ( 0.172, 0.250, sz + 0.008), mat=mats["wood_oak"], bevel=0.002, segs=1))

    # Bottom Bay: Pallets w/ Silver Ingots (-0.17), Rebar & Olive Cases + Wire Spool (+0.17)
    for px in (-0.172, 0.172):
        objs.append(kit.box(f"Pallet_{px:.2f}", (0.295, 0.265, 0.022), (px, 0.240, 0.011), mat=mats["wood_oak"], bevel=0.002, segs=1))
    for row in range(3):
        for col in range(3 - row):
            objs.append(kit.box(f"Ingot_{row}_{col}", (0.044, 0.135, 0.026), (-0.255 + (col + row * 0.5) * 0.048, 0.240, 0.036 + row * 0.026), mat=mats["light_steel"], bevel=0.003, segs=1))
    for cxi in range(2):
        objs.append(kit.box(f"BotCase_{cxi}", (0.145, 0.155, 0.062), (0.125, 0.255, 0.055 + cxi * 0.062), mat=mats["olive"], bevel=0.004, segs=1))
    objs.append(kit.cyl("BotWireSpool", r=0.052, depth=0.088, loc=(0.245, 0.175, 0.068), mat=mats["light_steel"], verts=14))

    # Mid Bay: Left 2 Cross-Braced Oak Crates (-0.17) + Right Copper Cable Spool & Sandbags (+0.17)
    for ci, cx in enumerate((-0.240, -0.105)):
        objs.append(kit.box(f"MidCrate_{ci}", (0.118, 0.165, 0.118), (cx, 0.245, 0.270), mat=mats["wood_oak"], bevel=0.004, segs=2))
    objs.append(kit.cyl("MidCopperSpool", r=0.064, depth=0.072, loc=(0.100, 0.225, 0.275), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["copper"], verts=14))
    for sbi in range(3):
        objs.append(kit.box(f"MidBag_{sbi}", (0.115, 0.145, 0.032), (0.242, 0.245, 0.228 + sbi * 0.030), mat=mats["khaki"], bevel=0.008, segs=2))

    # Top Bay: Hard Cases (-0.17) + Rolled Tarps & Brass/Steel Pipes (+0.17)
    objs.append(kit.box("TopCaseL", (0.135, 0.165, 0.095), (-0.245, 0.245, 0.438), mat=mats["olive"], bevel=0.006, segs=2))
    objs.append(kit.box("TopCaseM", (0.135, 0.165, 0.095), (-0.100, 0.245, 0.438), mat=mats["charcoal"], bevel=0.006, segs=2))
    for ti, ty in enumerate((0.205, 0.275)):
        objs.append(kit.cyl(f"TopTarp_{ti}", r=0.036, depth=0.140, loc=(0.105, ty, 0.425), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["olive"] if ti == 0 else mats["steel"], verts=12))
    for pi in range(3):
        objs.append(kit.cyl(f"TopPipe_{pi}", r=0.018, depth=0.165, loc=(0.245, 0.195 + pi * 0.038, 0.415), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["brass"] if pi < 2 else mats["light_steel"], verts=10))

    gkit.attach_to_pivot(objs, pivot)


def _build_logistics_term(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.550, back_wall=True)
    objs = []

    # Upper Shelf w/ Rolled Tubes & Hard Cases
    objs.append(kit.box("LogShelf", (0.710, 0.175, 0.020), (0.0, 0.340, 0.405), mat=mats["wood_oak"], bevel=0.003, segs=2))
    for ri in range(3):
        objs.append(kit.cyl(f"LogTube_{ri}", r=0.016, depth=0.195, loc=(-0.215, 0.315 + ri * 0.035, 0.432), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cream"], verts=10))
    for ci, cx in enumerate((0.025, 0.155, 0.285)):
        objs.append(kit.box(f"LogCase_{ci}", (0.110, 0.130, 0.072), (cx, 0.340, 0.452), mat=mats["charcoal"] if ci < 2 else mats["olive"], bevel=0.005, segs=2))

    # Left Operator Workstation Desk + Dual #5EF2FF Cyan Monitors + Stool
    objs.append(kit.box("LogDeskBase", (0.285, 0.220, 0.185), (-0.195, 0.240, 0.092), mat=mats["steel"], bevel=0.004, segs=2))
    objs.append(kit.box("LogDeskTop", (0.310, 0.250, 0.022), (-0.195, 0.235, 0.192), mat=mats["wood_oak"], bevel=0.004, segs=2))
    objs.append(kit.cyl("LogStoolSeat", r=0.044, depth=0.018, loc=(-0.195, 0.075, 0.118), mat=mats["light_steel"], verts=14))
    objs.append(kit.cyl("LogStoolStem", r=0.010, depth=0.105, loc=(-0.195, 0.075, 0.056), mat=mats["dark_steel"], verts=10))
    # Dual Monitors
    for mi, (mx, yaw) in enumerate(((-0.235, 0.12), (-0.115, -0.45))):
        objs.append(kit.box(f"LogMonFrame_{mi}", (0.125, 0.018, 0.095), (mx, 0.275, 0.275), rot=(0.0, 0.0, yaw), mat=mats["dark_steel"], bevel=0.003, segs=1))
        objs.append(kit.box(f"LogMonGlow_{mi}", (0.105, 0.008, 0.075), (mx, 0.264, 0.275), rot=(0.0, 0.0, yaw), mat=mats["cyan_glow"], bevel=0.001, segs=1))
    objs.append(kit.box("LogKB", (0.125, 0.056, 0.010), (-0.205, 0.185, 0.210), rot=(0.0, 0.0, 0.10), mat=mats["khaki"], bevel=0.002, segs=1))

    # Right Roller Conveyor + Parcels + #5EF2FF Cyan Scanner Gate + Under-Bins
    objs.append(kit.box("ConvFrame", (0.365, 0.265, 0.028), (0.175, 0.225, 0.155), mat=mats["steel"], bevel=0.003, segs=1))
    for ri in range(6):
        objs.append(kit.cyl(f"ConvRoller_{ri}", r=0.012, depth=0.220, loc=(0.030 + ri * 0.056, 0.225, 0.172), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["light_steel"], verts=10))
    objs.append(kit.box("ConvBox1", (0.088, 0.092, 0.072), (0.095, 0.285, 0.212), mat=mats["khaki"], bevel=0.004, segs=1))
    objs.append(kit.box("ConvBox2", (0.078, 0.082, 0.062), (0.285, 0.165, 0.206), mat=mats["khaki"], bevel=0.004, segs=1))
    objs.append(kit.box("ScanPad", (0.115, 0.115, 0.016), (0.195, 0.205, 0.184), mat=mats["light_steel"], bevel=0.002, segs=1))
    objs.append(kit.box("ScanGateCyan", (0.018, 0.018, 0.095), (0.245, 0.205, 0.232), mat=mats["cyan_glow"], bevel=0.002, segs=1))
    for bi in range(3):
        objs.append(kit.box(f"ConvBin_{bi}", (0.095, 0.155, 0.056), (0.065 + bi * 0.108, 0.185, 0.034), mat=mats["olive"] if bi == 1 else mats["dark_steel"], bevel=0.003, segs=1))

    gkit.add_point_light(pivot, "LogCyanGlow", (-0.08, 0.12, 0.28), (0.35, 0.94, 1.0), 0.90)
    gkit.attach_to_pivot(objs, pivot)


def _build_ammo_press(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.545, back_wall=True)
    objs = []

    # Upper Shelf w/ Cases & Brass Canisters
    objs.append(kit.box("PressShelf", (0.710, 0.160, 0.020), (0.0, 0.345, 0.405), mat=mats["wood_oak"], bevel=0.003, segs=2))
    for ci, cx in enumerate((-0.265, -0.145, -0.025, 0.095)):
        objs.append(kit.box(f"PressUpCase_{ci}", (0.105, 0.125, 0.072), (cx, 0.345, 0.450), mat=mats["olive"] if ci != 1 else mats["charcoal"], bevel=0.004, segs=2))
    for bi in range(4):
        objs.append(kit.cyl(f"BrassCan_{bi}", r=0.020, depth=0.058, loc=(0.205 + (bi % 2) * 0.052, 0.320 + (bi // 2) * 0.052, 0.444), mat=mats["brass"], verts=12))

    # Steel Workbench + Lower Drawers + Floor Ammo Cans
    objs.append(kit.box("PressBenchTop", (0.710, 0.265, 0.024), (0.0, 0.230, 0.182), mat=mats["steel"], bevel=0.004, segs=2))
    objs.append(kit.box("PressDrawerCab", (0.205, 0.230, 0.170), (0.185, 0.235, 0.085), mat=mats["dark_steel"], bevel=0.003, segs=2))
    for bx in (-0.255, -0.035):
        objs.append(kit.box(f"PressLeg_{bx:.2f}", (0.026, 0.220, 0.170), (bx, 0.235, 0.085), mat=mats["dark_steel"], bevel=0.002, segs=1))
        objs.append(kit.box(f"UnderBin_{bx:.2f}", (0.095, 0.125, 0.058), (bx + 0.06, 0.185, 0.032), mat=mats["khaki"], bevel=0.004, segs=1))
    for ai, (ax, ay) in enumerate(((0.325, 0.115), (0.315, 0.035))):
        objs.append(kit.box(f"FloorAmmoCan_{ai}", (0.068, 0.098, 0.064), (ax, ay, 0.032), mat=mats["olive"], bevel=0.003, segs=1))

    # Twin Orange Mechanical Reloading Presses (x = -0.22, -0.02)
    for pi, px in enumerate((-0.225, -0.020)):
        objs.append(kit.box(f"PressBase_{pi}", (0.115, 0.125, 0.022), (px, 0.225, 0.204), mat=mats["safety_orange"], bevel=0.003, segs=1))
        objs.append(kit.box(f"PressCol_{pi}", (0.072, 0.078, 0.145), (px, 0.245, 0.285), mat=mats["safety_orange"], bevel=0.005, segs=2))
        objs.append(kit.cyl(f"PressHopper_{pi}", r=0.038, depth=0.056, loc=(px, 0.245, 0.382), mat=mats["brass"], verts=14))
        objs.append(kit.cyl(f"PressWheel_{pi}", r=0.036, depth=0.012, loc=(px + 0.048, 0.235, 0.295), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["light_steel"], verts=14))
        objs.append(kit.cyl(f"PressDial_{pi}", r=0.018, depth=0.010, loc=(px, 0.202, 0.302), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["cream"], verts=12))

    # Brass Cartridge Chute feeding Open Olive Ammo Crate under Warm Lamp
    objs.append(kit.box("CartChute", (0.195, 0.042, 0.018), (0.115, 0.235, 0.265), rot=(0.0, 0.45, 0.0), mat=mats["brass"], bevel=0.002, segs=1))
    objs.append(kit.box("CrateOpen", (0.115, 0.125, 0.078), (0.255, 0.185, 0.228), mat=mats["olive"], bevel=0.004, segs=2))
    objs.append(kit.box("CrateShells", (0.090, 0.095, 0.018), (0.255, 0.185, 0.262), mat=mats["brass"], bevel=0.002, segs=1))
    objs.append(kit.cyl("PressLampShade", r=0.026, depth=0.032, loc=(0.245, 0.265, 0.325), rot=(0.45, 0.25, 0.0), mat=mats["amber_warm"], verts=12))

    gkit.add_point_light(pivot, "AmmoPressWarm", (0.23, 0.22, 0.30), (1.0, 0.80, 0.42), 0.75)
    gkit.attach_to_pivot(objs, pivot)


def _build_rocket_rig(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.560, back_wall=True)
    objs = []

    # Overhead Orange I-Beam Hoist Gantry Rail & Trolley
    objs.append(kit.box("HoistBeam", (0.710, 0.056, 0.052), (0.0, 0.305, 0.475), mat=mats["safety_orange"], bevel=0.004, segs=2))
    objs.append(kit.box("HoistTrolley", (0.078, 0.068, 0.056), (0.085, 0.305, 0.415), mat=mats["safety_orange"], bevel=0.006, segs=2))
    for cx in (-0.018, 0.018):
        objs.append(kit.cyl(f"HoistChain_{cx:.2f}", r=0.005, depth=0.145, loc=(0.085 + cx, 0.275, 0.325), rot=(0.25, 0.0, 0.0), mat=mats["light_steel"], verts=8))

    # Rear Wrench Pegboard
    objs.append(kit.box("RigRackWood", (0.145, 0.016, 0.018), (-0.235, 0.398, 0.355), mat=mats["wood_oak"], bevel=0.002, segs=1))
    for wi in range(4):
        objs.append(kit.box(f"RigWrench_{wi}", (0.012, 0.008, 0.075), (-0.285 + wi * 0.032, 0.390, 0.345), mat=mats["light_steel"], bevel=0.002, segs=1))

    # Ordnance Assembly Bench + Cabinets
    objs.append(kit.box("RigBenchTop", (0.710, 0.285, 0.024), (0.0, 0.235, 0.180), mat=mats["steel"], bevel=0.004, segs=2))
    objs.append(kit.box("RigCabL", (0.245, 0.240, 0.165), (-0.215, 0.250, 0.084), mat=mats["dark_steel"], bevel=0.004, segs=2))
    for ci, cx in enumerate((0.035, 0.135)):
        objs.append(kit.box(f"RigUnderCase_{ci}", (0.088, 0.135, 0.068), (cx, 0.195, 0.036), mat=mats["olive"], bevel=0.004, segs=1))

    # 3 Tactical Missiles on Wood Cradles (pointing front-left) + #5EF2FF Cyan Calibration Halo on 3rd
    for mi, mx in enumerate((-0.205, -0.050, 0.105)):
        objs.append(kit.box(f"Cradle_{mi}", (0.044, 0.135, 0.026), (mx, 0.245, 0.205), mat=mats["wood_oak"], bevel=0.003, segs=1))
        objs.append(kit.cyl(f"MissileBody_{mi}", r=0.028, depth=0.220, loc=(mx, 0.245, 0.235), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["light_steel"], verts=16))
        # Tapered Crimson Warhead Cone (cylinder + tip cap)
        objs.append(kit.cyl(f"MissileCone_{mi}", r=0.022, depth=0.072, loc=(mx, 0.105, 0.235), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["crimson"], verts=14))
        objs.append(kit.cyl(f"MissileFins_{mi}", r=0.038, depth=0.045, loc=(mx, 0.345, 0.235), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["dark_steel"], verts=4))
    # #5EF2FF Cyan Calibration Halo Ring around right missile + Schematic Console
    objs.append(kit.cyl("MissileHoloRing", r=0.048, depth=0.010, loc=(0.105, 0.155, 0.235), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["cyan_glow"], verts=18))
    objs.append(kit.box("RigConBody", (0.125, 0.145, 0.235), (0.275, 0.165, 0.118), mat=mats["dark_steel"], bevel=0.004, segs=2))
    objs.append(kit.box("RigConScreen", (0.105, 0.014, 0.095), (0.275, 0.115, 0.215), rot=(-0.38, 0.0, 0.0), mat=mats["cyan_glow"], bevel=0.002, segs=1))

    gkit.add_point_light(pivot, "RocketCyan", (0.18, 0.10, 0.25), (0.35, 0.94, 1.0), 0.95)
    gkit.attach_to_pivot(objs, pivot)


def render_all(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    out = {}
    for gid, fn in (
        ("b1_pallet_rack", _build_pallet_rack),
        ("b1_logistics_term", _build_logistics_term),
        ("b1_ammo_press", _build_ammo_press),
        ("b1_rocket_rig", _build_rocket_rig),
    ):
        print(f"  [Supply] Rendering {gid} (5 sprites)...", flush=True)
        out.update(gkit.render_gadget_5sprites(gid, "supply_depot", fn, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel))
    return out
