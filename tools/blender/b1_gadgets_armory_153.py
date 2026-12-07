"""#153 B1 Armory Gadgets Builder (15 sprites: b1_powder_bench, b1_armor_welder, b1_drone_station).

Concept art references:
  - b1_powder_bench_concept.jpg  (unpowered: 0 cyan; brass powder dispensers, scale & warm lamp)
  - b1_armor_welder_concept.jpg  (powered: #5EF2FF cyan plasma weld seam + dual orange arms + welder unit)
  - b1_drone_station_concept.jpg (powered: #5EF2FF cyan hex charging pads + twin drones + orange gantry)
"""

import math
import bpy

import miniature_kit as kit
import b1_gadget_kit_153 as gkit


def _build_powder_bench(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.550, back_wall=True)
    objs = []

    # Rear Perforated Dark Pegboard w/ Hanging Wrenches & Upper Orange Shelf
    objs.append(kit.box("PowPegboard", (0.690, 0.014, 0.195), (0.0, 0.398, 0.315), mat=mats["charcoal"], bevel=0.002, segs=1))
    for wi in range(5):
        objs.append(kit.box(f"PowWrench_{wi}", (0.012, 0.008, 0.072 - wi * 0.006), (-0.065 + wi * 0.036, 0.388, 0.330), mat=mats["light_steel"], bevel=0.002, segs=1))
    objs.append(kit.box("PowHeadset", (0.056, 0.020, 0.056), (0.215, 0.385, 0.285), mat=mats["safety_orange"], bevel=0.006, segs=1))

    objs.append(kit.box("PowShelf", (0.710, 0.145, 0.020), (0.0, 0.345, 0.430), mat=mats["safety_orange"], bevel=0.003, segs=2))
    for ji in range(4):
        objs.append(kit.cyl(f"PowJar_{ji}", r=0.022, depth=0.058 - (ji % 2) * 0.010, loc=(-0.255 + ji * 0.062, 0.345, 0.468), mat=mats["charcoal"], verts=12))
    for ci in range(3):
        objs.append(kit.box(f"PowUpCan_{ci}", (0.068, 0.105, 0.064), (0.115 + ci * 0.088, 0.340, 0.472), mat=mats["olive"], bevel=0.004, segs=1))

    # Walnut Bench Top + Twin Drawer Pedestals w/ Orange Pulls + Center Stool
    objs.append(kit.box("PowBenchTop", (0.710, 0.275, 0.024), (0.0, 0.235, 0.190), mat=mats["wood_walnut"], bevel=0.004, segs=2))
    for pi, px in enumerate((-0.245, 0.245)):
        objs.append(kit.box(f"PowPed_{pi}", (0.195, 0.245, 0.175), (px, 0.245, 0.088), mat=mats["steel"], bevel=0.004, segs=2))
        for di in range(3):
            objs.append(kit.box(f"PowPull_{pi}_{di}", (0.125, 0.010, 0.010), (px, 0.118, 0.040 + di * 0.048), mat=mats["safety_orange"], bevel=0.001, segs=1))
    objs.append(kit.cyl("PowStoolTop", r=0.044, depth=0.018, loc=(0.0, 0.105, 0.122), mat=mats["light_steel"], verts=14))
    objs.append(kit.cyl("PowStoolLeg", r=0.010, depth=0.110, loc=(0.0, 0.105, 0.058), mat=mats["dark_steel"], verts=10))

    # Workbench Equipment: Bench Vise (-0.31), Twin Brass/Glass Powder Measures (-0.21, -0.11),
    # 2 Orange Cartridge Trays (-0.08, +0.08), Brass Balance Scale (+0.07), Warm Brass Lamp (+0.24)
    objs.append(kit.box("PowVise", (0.052, 0.064, 0.056), (-0.310, 0.155, 0.218), mat=mats["dark_steel"], bevel=0.004, segs=1))
    for pmi, pmx in enumerate((-0.215, -0.125)):
        objs.append(kit.cyl(f"PowDispStand_{pmi}", r=0.022, depth=0.055, loc=(pmx, 0.255, 0.230), mat=mats["brass"], verts=12))
        objs.append(kit.cyl(f"PowDispHopper_{pmi}", r=0.026, depth=0.078, loc=(pmx, 0.255, 0.295), mat=mats["cream"], verts=14))
    for cti, (ctx_x, ctx_y) in enumerate(((-0.075, 0.185), (0.085, 0.165))):
        objs.append(kit.box(f"CartTray_{cti}", (0.105, 0.064, 0.018), (ctx_x, ctx_y, 0.210), mat=mats["safety_orange"], bevel=0.003, segs=1))
        objs.append(kit.box(f"CartBrass_{cti}", (0.085, 0.044, 0.014), (ctx_x, ctx_y, 0.222), mat=mats["brass"], bevel=0.002, segs=1))
    # Brass Balance Scale
    objs.append(kit.box("ScaleBase", (0.095, 0.044, 0.016), (0.075, 0.245, 0.208), mat=mats["wood_oak"], bevel=0.002, segs=1))
    objs.append(kit.cyl("ScalePost", r=0.008, depth=0.095, loc=(0.075, 0.245, 0.258), mat=mats["brass"], verts=10))
    objs.append(kit.box("ScaleBeam", (0.115, 0.010, 0.010), (0.075, 0.245, 0.302), mat=mats["brass"], bevel=0.001, segs=1))
    for pan_x in (0.028, 0.122):
        objs.append(kit.cyl(f"ScalePan_{pan_x:.2f}", r=0.024, depth=0.006, loc=(pan_x, 0.245, 0.252), mat=mats["amber_glow"], verts=12))
    # Warm Brass Desk Lamp
    objs.append(kit.cyl("PowLampBase", r=0.028, depth=0.012, loc=(0.245, 0.255, 0.208), mat=mats["brass"], verts=12))
    objs.append(kit.cyl("PowLampArm", r=0.007, depth=0.088, loc=(0.245, 0.265, 0.252), rot=(0.25, -0.25, 0.0), mat=mats["brass"], verts=8))
    objs.append(kit.cyl("PowLampShade", r=0.030, depth=0.034, loc=(0.215, 0.235, 0.295), rot=(0.50, 0.50, 0.0), mat=mats["amber_warm"], verts=14))

    gkit.add_point_light(pivot, "PowderWarm", (0.20, 0.22, 0.29), (1.0, 0.78, 0.42), 0.90)
    gkit.attach_to_pivot(objs, pivot)


def _build_armor_welder(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.555, back_wall=True)
    objs = []

    # Overhead Orange Gantry Beam + Pegboard w/ Clamps, Wrenches, Mask & Gloves
    objs.append(kit.box("WeldBeam", (0.710, 0.056, 0.052), (0.0, 0.355, 0.475), mat=mats["safety_orange"], bevel=0.004, segs=2))
    objs.append(kit.box("WeldPeg", (0.690, 0.014, 0.195), (0.0, 0.398, 0.315), mat=mats["charcoal"], bevel=0.002, segs=1))
    objs.append(kit.box("WeldMask", (0.056, 0.032, 0.072), (0.145, 0.382, 0.315), mat=mats["dark_steel"], bevel=0.008, segs=1))
    objs.append(kit.box("WeldGloves", (0.064, 0.018, 0.056), (0.245, 0.385, 0.305), mat=mats["khaki"], bevel=0.005, segs=1))

    # Welding Slotted Steel Workbench (x in [-0.355, +0.165], y in [0.10, 0.39], z = 0.19)
    objs.append(kit.box("WeldBenchTop", (0.515, 0.275, 0.024), (-0.095, 0.235, 0.190), mat=mats["steel"], bevel=0.004, segs=2))
    objs.append(kit.box("WeldDrawers", (0.205, 0.245, 0.175), (-0.235, 0.245, 0.088), mat=mats["dark_steel"], bevel=0.003, segs=2))
    for di in range(3):
        objs.append(kit.box(f"WeldPull_{di}", (0.125, 0.010, 0.010), (-0.235, 0.118, 0.040 + di * 0.048), mat=mats["safety_orange"], bevel=0.001, segs=1))
    for gi, gx in enumerate((-0.020, 0.048)):
        objs.append(kit.cyl(f"GasTank_{gi}", r=0.028, depth=0.145, loc=(gx, 0.165, 0.075), mat=mats["olive"] if gi == 0 else mats["steel"], verts=12))
        objs.append(kit.cyl(f"GasCap_{gi}", r=0.012, depth=0.022, loc=(gx, 0.165, 0.154), mat=mats["brass"], verts=10))

    # Beveled Armor Plate + Glowing #5EF2FF Cyan Plasma Weld Seam
    objs.append(kit.box("ArmorPlateTarget", (0.195, 0.155, 0.024), (-0.075, 0.215, 0.215), mat=mats["light_steel"], bevel=0.005, segs=2))
    objs.append(kit.box("WeldSeamCyan", (0.165, 0.018, 0.010), (-0.075, 0.215, 0.228), mat=mats["cyan_glow"], bevel=0.002, segs=1))

    # Twin Articulated Orange Robotic Welding Arms from Overhead Gantry
    for ai, (ax, yaw) in enumerate(((-0.185, 0.35), (0.065, -0.35))):
        objs.append(kit.box(f"WeldArmMount_{ai}", (0.048, 0.048, 0.048), (ax, 0.345, 0.435), mat=mats["dark_steel"], bevel=0.003, segs=1))
        objs.append(kit.box(f"WeldArmU_{ai}", (0.032, 0.125, 0.034), (ax + (0.03 if ai == 0 else -0.02), 0.295, 0.375), rot=(0.55, 0.0, yaw), mat=mats["safety_orange"], bevel=0.005, segs=2))
        objs.append(kit.box(f"WeldArmL_{ai}", (0.024, 0.115, 0.026), (-0.095 + ai * 0.055, 0.235, 0.285), rot=(-0.75, 0.0, -yaw), mat=mats["safety_orange"], bevel=0.004, segs=2))

    # Right Welder Power Console w/ #5EF2FF Cyan Waveform Display & Coiled Leads
    objs.append(kit.box("WeldUnitBody", (0.165, 0.225, 0.255), (0.265, 0.220, 0.128), mat=mats["dark_steel"], bevel=0.005, segs=2))
    objs.append(kit.box("WeldUnitCyan", (0.115, 0.012, 0.078), (0.265, 0.105, 0.195), mat=mats["cyan_glow"], bevel=0.002, segs=1))
    for ci, cx in enumerate((0.235, 0.295)):
        objs.append(kit.cyl(f"WeldCoil_{ci}", r=0.028, depth=0.014, loc=(cx, 0.102, 0.075), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["safety_orange"] if ci == 0 else mats["charcoal"], verts=14))

    gkit.add_point_light(pivot, "WeldCyanArc", (-0.07, 0.21, 0.27), (0.35, 0.94, 1.0), 1.45)
    gkit.attach_to_pivot(objs, pivot)


def _build_drone_station(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.555, back_wall=True)
    objs = []

    objs.append(kit.box("DrnBeam", (0.710, 0.056, 0.052), (0.0, 0.355, 0.475), mat=mats["safety_orange"], bevel=0.004, segs=2))
    objs.append(kit.box("DrnPeg", (0.690, 0.014, 0.195), (0.0, 0.398, 0.315), mat=mats["charcoal"], bevel=0.002, segs=1))
    # Spare Drone Rotors & Controller on Pegboard
    for rxi in (-0.16, -0.02):
        objs.append(kit.box(f"SpareRotor_{rxi:.2f}", (0.088, 0.008, 0.014), (rxi, 0.388, 0.345), rot=(0.0, 0.65, 0.0), mat=mats["light_steel"], bevel=0.001, segs=1))
    objs.append(kit.box("DrnRemote", (0.072, 0.016, 0.044), (0.215, 0.385, 0.285), mat=mats["dark_steel"], bevel=0.005, segs=1))

    # Maintenance Bench + Lower Cabinets/Cases
    objs.append(kit.box("DrnBenchTop", (0.515, 0.275, 0.024), (-0.095, 0.235, 0.190), mat=mats["steel"], bevel=0.004, segs=2))
    objs.append(kit.box("DrnDrawers", (0.205, 0.245, 0.175), (-0.235, 0.245, 0.088), mat=mats["dark_steel"], bevel=0.003, segs=2))
    for di in range(3):
        objs.append(kit.box(f"DrnPull_{di}", (0.125, 0.010, 0.010), (-0.235, 0.118, 0.040 + di * 0.048), mat=mats["safety_orange"], bevel=0.001, segs=1))
    objs.append(kit.box("DrnUnderCase", (0.145, 0.165, 0.068), (-0.015, 0.195, 0.036), mat=mats["olive"], bevel=0.005, segs=1))

    # Twin Hexagonal #5EF2FF Cyan Charging Pads + Twin White/Charcoal Quadcopter Drones
    for di, (dx, dy) in enumerate(((-0.205, 0.225), (0.025, 0.205))):
        objs.append(kit.cyl(f"DrnPadBase_{di}", r=0.105, depth=0.016, loc=(dx, dy, 0.210), mat=mats["dark_steel"], verts=6))
        objs.append(kit.cyl(f"DrnPadCyan_{di}", r=0.086, depth=0.010, loc=(dx, dy, 0.220), mat=mats["cyan_glow"], verts=6))
        objs.append(kit.cyl(f"DrnPadCore_{di}", r=0.064, depth=0.012, loc=(dx, dy, 0.222), mat=mats["dark_steel"], verts=6))
        # Quadcopter Drone Fuselage & 4 Rotors
        objs.append(kit.box(f"DroneBody_{di}", (0.068, 0.088, 0.026), (dx, dy, 0.252), rot=(0.0, 0.0, 0.35), mat=mats["white_coat"], bevel=0.008, segs=2))
        objs.append(kit.cyl(f"DroneCam_{di}", r=0.014, depth=0.016, loc=(dx + 0.01, dy - 0.045, 0.242), mat=mats["cyan_glow"], verts=10))
        for rx_o, ry_o in ((-0.052, -0.042), (0.052, -0.042), (-0.052, 0.042), (0.052, 0.042)):
            objs.append(kit.cyl(f"DroneGuard_{di}_{rx_o:.2f}_{ry_o:.2f}", r=0.028, depth=0.010, loc=(dx + rx_o, dy + ry_o, 0.258), mat=mats["charcoal"], verts=12))
            objs.append(kit.box(f"DroneProp_{di}_{rx_o:.2f}_{ry_o:.2f}", (0.044, 0.008, 0.004), (dx + rx_o, dy + ry_o, 0.264), rot=(0.0, 0.0, 0.7), mat=mats["light_steel"], bevel=0.001, segs=1))

    # Overhead Articulated Service Arms + Right Schematic Console
    for ai, ax in enumerate((-0.235, 0.115)):
        objs.append(kit.box(f"DrnArm_{ai}", (0.032, 0.115, 0.032), (ax, 0.305, 0.385), rot=(0.50, 0.0, 0.0), mat=mats["safety_orange"], bevel=0.005, segs=2))
    objs.append(kit.box("DrnConBody", (0.165, 0.225, 0.255), (0.265, 0.220, 0.128), mat=mats["dark_steel"], bevel=0.005, segs=2))
    objs.append(kit.box("DrnConCyan", (0.115, 0.012, 0.078), (0.265, 0.105, 0.195), mat=mats["cyan_glow"], bevel=0.002, segs=1))
    for ci, cx in enumerate((0.235, 0.295)):
        objs.append(kit.cyl(f"DrnCoil_{ci}", r=0.028, depth=0.014, loc=(cx, 0.102, 0.075), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["safety_orange"] if ci == 0 else mats["charcoal"], verts=14))

    gkit.add_point_light(pivot, "DroneCyan", (-0.06, 0.16, 0.28), (0.35, 0.94, 1.0), 1.35)
    gkit.attach_to_pivot(objs, pivot)


def render_all(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    out = {}
    for gid, fn in (
        ("b1_powder_bench", _build_powder_bench),
        ("b1_armor_welder", _build_armor_welder),
        ("b1_drone_station", _build_drone_station),
    ):
        print(f"  [Armory] Rendering {gid} (5 sprites)...", flush=True)
        out.update(gkit.render_gadget_5sprites(gid, "armory", fn, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel))
    return out
