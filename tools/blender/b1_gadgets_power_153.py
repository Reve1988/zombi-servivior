"""#153 B1 Power Vault & Tactical Stand Light Builder (20 sprites).

Concept art references:
  - b1_ess_rack_concept.jpg     (power_vault, #5EF2FF cyan battery charge bars)
  - b1_power_panel_concept.jpg  (power_vault, #5EF2FF cyan meter bars + red breakers)
  - b1_backup_gen_concept.jpg   (power_vault, #5EF2FF cyan bus bar + amber tank gauge)
  - b1_ceiling_led_concept.jpg  (any -> quarters amber stripe, unpowered: 0 cyan! warm floodlamps)
"""

import math
import bpy

import miniature_kit as kit
import b1_gadget_kit_153 as gkit


def _build_ess_rack(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.545, back_wall=True)
    objs = []

    # Lower curb + overhead thick copper busbar trunk (z = 0.46 .. 0.52)
    objs.append(kit.box("EssCurb", (0.715, 0.350, 0.020), (0.0, 0.245, 0.010), mat=mats["dark_steel"], bevel=0.003, segs=1))
    objs.append(kit.box("EssBusTop", (0.700, 0.095, 0.064), (0.0, 0.355, 0.485), mat=mats["copper"], bevel=0.006, segs=2))
    for si, sx in enumerate((-0.24, 0.0, 0.24)):
        objs.append(kit.box(f"EssBusStrap_{si}", (0.024, 0.104, 0.072), (sx, 0.355, 0.485), mat=mats["dark_steel"], bevel=0.002, segs=1))

    # Left & Right Armored ESS Banks (3 stacked battery drawers each)
    for bi, bx in enumerate((-0.215, 0.215)):
        objs.append(kit.box(f"EssCab_{bi}", (0.255, 0.270, 0.400), (bx, 0.255, 0.220), mat=mats["dark_steel"], bevel=0.005, segs=2))
        for di in range(3):
            dz = 0.092 + di * 0.120
            objs.append(kit.box(f"EssDrawer_{bi}_{di}", (0.225, 0.018, 0.098), (bx, 0.116, dz), mat=mats["steel"], bevel=0.004, segs=1))
            objs.append(kit.box(f"EssCyan_{bi}_{di}", (0.115, 0.010, 0.018), (bx - 0.032, 0.104, dz + 0.024), mat=mats["cyan_glow"], bevel=0.002, segs=1))
            objs.append(kit.box(f"EssAmber_{bi}_{di}", (0.016, 0.010, 0.014), (bx + 0.068, 0.104, dz + 0.024), mat=mats["amber_glow"], bevel=0.001, segs=1))
            objs.append(kit.box(f"EssHandle_{bi}_{di}", (0.062, 0.018, 0.012), (bx - 0.030, 0.098, dz - 0.012), mat=mats["charcoal"], bevel=0.002, segs=1))

    # Center Twin Vertical Copper Busbar Conduits + Bracket Clamps
    for ci, cx in enumerate((-0.034, 0.034)):
        objs.append(kit.box(f"EssPipeV_{ci}", (0.024, 0.024, 0.395), (cx, 0.255, 0.215), mat=mats["copper"], bevel=0.004, segs=1))
        objs.append(kit.box(f"EssPipeTop_{ci}", (0.024, 0.110, 0.024), (cx, 0.305, 0.415), mat=mats["copper"], bevel=0.004, segs=1))
    for cz in (0.125, 0.235, 0.345):
        objs.append(kit.box(f"EssClamp_{cz:.2f}", (0.125, 0.034, 0.018), (0.0, 0.255, cz), mat=mats["light_steel"], bevel=0.002, segs=1))

    gkit.add_point_light(pivot, "EssCyan", (0.0, 0.04, 0.24), (0.35, 0.94, 1.0), 0.75)
    gkit.attach_to_pivot(objs, pivot)


def _build_power_panel(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.545, back_wall=True)
    objs = []

    objs.append(kit.box("PnlCurb", (0.715, 0.350, 0.020), (0.0, 0.245, 0.010), mat=mats["dark_steel"], bevel=0.003, segs=1))
    objs.append(kit.box("PnlBusTop", (0.700, 0.095, 0.064), (0.0, 0.355, 0.485), mat=mats["copper"], bevel=0.006, segs=2))

    # Main 3-Bay Switchgear Cabinet (x in [-0.355, +0.355], z = 0.02 .. 0.41)
    objs.append(kit.box("PnlCabMain", (0.710, 0.265, 0.390), (0.0, 0.255, 0.215), mat=mats["dark_steel"], bevel=0.005, segs=2))

    # Left Telemetry Bay (4 Cyan LED bars, 3 analog gauges, 3 knobs, 3 amber lights)
    lx = -0.215
    objs.append(kit.box("PnlLeftDoor", (0.250, 0.014, 0.365), (lx, 0.120, 0.215), mat=mats["steel"], bevel=0.003, segs=1))
    objs.append(kit.box("PnlMeterGlowL", (0.042, 0.010, 0.078), (lx - 0.072, 0.112, 0.325), mat=mats["cyan_glow"], bevel=0.002, segs=1))
    for gi, gx in enumerate((lx + 0.025, lx + 0.025)):
        objs.append(kit.box(f"PnlMeterR_{gi}", (0.096, 0.010, 0.028), (gx, 0.112, 0.345 - gi * 0.040), mat=mats["cyan_glow"], bevel=0.001, segs=1))
    for ai in range(3):
        ax = lx - 0.065 + ai * 0.065
        objs.append(kit.cyl(f"PnlGauge_{ai}", r=0.020, depth=0.010, loc=(ax, 0.112, 0.242), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["cream"], verts=12))
        objs.append(kit.cyl(f"PnlKnob_{ai}", r=0.014, depth=0.016, loc=(ax, 0.108, 0.192), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["charcoal"], verts=10))
        objs.append(kit.cyl(f"PnlLamp_{ai}", r=0.009, depth=0.008, loc=(ax, 0.112, 0.148), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["amber_glow"], verts=8))

    # Center Louvered Locker Door
    objs.append(kit.box("PnlMidDoor", (0.115, 0.016, 0.365), (-0.015, 0.118, 0.215), mat=mats["steel"], bevel=0.003, segs=1))
    objs.append(kit.box("PnlMidHandle", (0.012, 0.016, 0.036), (0.024, 0.104, 0.215), mat=mats["charcoal"], bevel=0.001, segs=1))

    # Right High-Voltage Breaker Bay + 3 Top Copper Bushings + 2 Red Levers + Hazard Bar
    rx = 0.200
    objs.append(kit.box("PnlRightDoor", (0.265, 0.014, 0.365), (rx, 0.120, 0.215), mat=mats["steel"], bevel=0.003, segs=1))
    objs.append(kit.box("PnlCoilWindow", (0.155, 0.018, 0.115), (rx, 0.116, 0.305), mat=mats["charcoal"], bevel=0.002, segs=1))
    for ci, cx in enumerate((rx - 0.036, rx + 0.036)):
        objs.append(kit.cyl(f"PnlCopperCoil_{ci}", r=0.022, depth=0.088, loc=(cx, 0.112, 0.305), mat=mats["copper"], verts=12))
        objs.append(kit.box(f"PnlLeverBase_{ci}", (0.032, 0.016, 0.044), (cx - 0.012, 0.106, 0.185), mat=mats["charcoal"], bevel=0.002, segs=1))
        objs.append(kit.box(f"PnlRedLever_{ci}", (0.018, 0.028, 0.044), (cx - 0.012, 0.092, 0.172), rot=(0.45, 0.0, 0.0), mat=mats["crimson"], bevel=0.003, segs=1))
    objs.append(kit.box("PnlHazard", (0.105, 0.008, 0.024), (rx, 0.110, 0.125), mat=mats["safety_orange"], bevel=0.001, segs=1))
    # 3 Curved Top Copper Bushings connecting into overhead bus
    for bi in range(3):
        bx = 0.125 + bi * 0.068
        objs.append(kit.cyl(f"PnlBushing_{bi}", r=0.018, depth=0.036, loc=(bx, 0.215, 0.425), mat=mats["copper"], verts=10))
        objs.append(kit.cyl(f"PnlBushingFeed_{bi}", r=0.012, depth=0.145, loc=(bx, 0.285, 0.460), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["copper"], verts=10))

    gkit.add_point_light(pivot, "PnlCyan", (-0.18, 0.04, 0.30), (0.35, 0.94, 1.0), 0.65)
    gkit.attach_to_pivot(objs, pivot)


def _build_backup_gen(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.545, back_wall=True)
    objs = []

    objs.append(kit.box("GenBusTop", (0.700, 0.095, 0.064), (0.0, 0.355, 0.485), mat=mats["copper"], bevel=0.006, segs=2))
    # Spring-mounted Steel Skid Frame
    objs.append(kit.box("GenSkid", (0.640, 0.275, 0.028), (-0.015, 0.235, 0.038), mat=mats["dark_steel"], bevel=0.003, segs=1))
    for sx in (-0.275, -0.015, 0.245):
        objs.append(kit.cyl(f"GenSpring_{sx:.2f}", r=0.022, depth=0.024, loc=(sx, 0.115, 0.014), mat=mats["charcoal"], verts=12))

    # 1. Left Olive Radiator Block (x = -0.255)
    objs.append(kit.box("GenRad", (0.140, 0.245, 0.270), (-0.255, 0.245, 0.195), mat=mats["olive"], bevel=0.006, segs=2))
    objs.append(kit.box("GenRadGrille", (0.016, 0.175, 0.195), (-0.182, 0.245, 0.195), mat=mats["charcoal"], bevel=0.002, segs=1))

    # 2. Center Diesel Engine Block w/ Dials, #5EF2FF Cyan Bar & Perforated Vertical Exhaust Stack
    objs.append(kit.box("GenEngine", (0.215, 0.210, 0.220), (-0.065, 0.230, 0.165), mat=mats["olive"], bevel=0.008, segs=2))
    objs.append(kit.box("GenCyanBar", (0.125, 0.012, 0.028), (-0.075, 0.122, 0.125), mat=mats["cyan_glow"], bevel=0.002, segs=1))
    for gx in (-0.105, -0.045):
        objs.append(kit.cyl(f"GenDial_{gx:.2f}", r=0.018, depth=0.008, loc=(gx, 0.122, 0.195), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["cream"], verts=12))
    objs.append(kit.cyl("GenAmberLed", r=0.009, depth=0.008, loc=(-0.075, 0.122, 0.162), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["amber_glow"], verts=8))
    objs.append(kit.cyl("GenExhaustPipe", r=0.018, depth=0.220, loc=(-0.095, 0.305, 0.370), mat=mats["steel"], verts=12))
    objs.append(kit.cyl("GenExhaustShield", r=0.028, depth=0.115, loc=(-0.095, 0.305, 0.390), mat=mats["dark_steel"], verts=12))
    # Twin copper busbar connections up to trunk
    for cx in (-0.025, 0.025):
        objs.append(kit.box(f"GenBusConn_{cx:.2f}", (0.022, 0.085, 0.165), (cx, 0.305, 0.355), mat=mats["copper"], bevel=0.003, segs=1))

    # 3. Alternator Ribbed Drum + Right Fuel Tank + Sight Glass + Jerrycan
    objs.append(kit.cyl("GenDrum", r=0.082, depth=0.115, loc=(0.100, 0.245, 0.140), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["olive"], verts=16))
    objs.append(kit.box("GenTank", (0.125, 0.185, 0.205), (0.245, 0.235, 0.155), mat=mats["dark_steel"], bevel=0.006, segs=2))
    objs.append(kit.cyl("GenTankCap", r=0.026, depth=0.016, loc=(0.245, 0.235, 0.264), mat=mats["brass"], verts=12))
    objs.append(kit.box("GenSightGlow", (0.016, 0.010, 0.115), (0.205, 0.140, 0.145), mat=mats["amber_glow"], bevel=0.002, segs=1))
    objs.append(kit.cyl("GenValveRed", r=0.020, depth=0.010, loc=(0.162, 0.215, 0.255), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["crimson"], verts=12))
    # Front-Right Strapped Olive Jerrycan
    objs.append(kit.box("GenJerrycan", (0.072, 0.105, 0.125), (0.285, 0.110, 0.075), mat=mats["olive"], bevel=0.008, segs=2))

    gkit.add_point_light(pivot, "GenCyanGlow", (-0.08, 0.04, 0.15), (0.35, 0.94, 1.0), 0.65)
    gkit.add_point_light(pivot, "GenTankAmber", (0.22, 0.08, 0.16), (1.0, 0.72, 0.25), 0.55)
    gkit.attach_to_pivot(objs, pivot)


def _build_ceiling_led(mats, pivot):
    # Tactical Work Floodlight Stand (STRICTLY 0 cyan! Warm amber-gold floodlamps)
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.530, back_wall=True)
    objs = []

    # Raised Steel Deck w/ Amber Corner Bumpers
    objs.append(kit.box("LedDeck", (0.710, 0.355, 0.042), (0.0, 0.235, 0.021), mat=mats["steel"], bevel=0.005, segs=2))
    for sx in (-0.340, 0.340):
        objs.append(kit.box(f"LedBumper_{sx:.2f}", (0.056, 0.042, 0.046), (sx, 0.068, 0.023), mat=mats["safety_orange"], bevel=0.004, segs=1))

    # Twin Telescoping Steel Light Masts + Dual Caged Warm-Amber Halogen Floodlamps
    for mi, mx in enumerate((-0.215, 0.215)):
        objs.append(kit.cyl(f"MastBase_{mi}", r=0.058, depth=0.022, loc=(mx, 0.245, 0.052), mat=mats["dark_steel"], verts=14))
        objs.append(kit.cyl(f"MastColLo_{mi}", r=0.026, depth=0.180, loc=(mx, 0.245, 0.152), mat=mats["steel"], verts=12))
        objs.append(kit.cyl(f"MastColHi_{mi}", r=0.018, depth=0.185, loc=(mx, 0.245, 0.335), mat=mats["light_steel"], verts=12))
        objs.append(kit.box(f"MastTBar_{mi}", (0.165, 0.024, 0.022), (mx, 0.245, 0.435), mat=mats["dark_steel"], bevel=0.003, segs=1))
        for li, lx_off in enumerate((-0.056, 0.056)):
            hx = mx + lx_off
            objs.append(kit.box(f"LampHood_{mi}_{li}", (0.088, 0.052, 0.072), (hx, 0.228, 0.478), rot=(-0.38, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.004, segs=2))
            objs.append(kit.box(f"LampLens_{mi}_{li}", (0.072, 0.012, 0.056), (hx, 0.200, 0.468), rot=(-0.38, 0.0, 0.0), mat=mats["amber_warm"], bevel=0.002, segs=1))

    # Center Work Stand w/ Coiled Orange Cable Reel & Twin Floor Lanterns
    objs.append(kit.box("LedStandTop", (0.245, 0.175, 0.018), (0.0, 0.205, 0.165), mat=mats["steel"], bevel=0.003, segs=1))
    for lx in (-0.105, 0.105):
        objs.append(kit.box(f"LedStandLeg_{lx:.2f}", (0.020, 0.145, 0.120), (lx, 0.205, 0.100), mat=mats["dark_steel"], bevel=0.002, segs=1))
    # Large Coiled Orange Cable Drum + Hand Crank
    for fi, fx in enumerate((-0.052, 0.052)):
        objs.append(kit.cyl(f"ReelFlange_{fi}", r=0.082, depth=0.012, loc=(fx, 0.205, 0.265), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=18))
    objs.append(kit.cyl("ReelCableCore", r=0.068, depth=0.092, loc=(0.0, 0.205, 0.265), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["safety_orange"], verts=18))
    objs.append(kit.box("ReelCrank", (0.042, 0.014, 0.048), (0.080, 0.185, 0.248), mat=mats["wood_oak"], bevel=0.002, segs=1))
    # 2 Small Floor Lanterns tucked under stand
    for lni, lnx in enumerate((-0.042, 0.042)):
        objs.append(kit.cyl(f"FloorLantern_{lni}", r=0.024, depth=0.068, loc=(lnx, 0.195, 0.082), mat=mats["amber_glow"], verts=12))
        objs.append(kit.cyl(f"LanternCap_{lni}", r=0.028, depth=0.014, loc=(lnx, 0.195, 0.120), mat=mats["dark_steel"], verts=12))

    gkit.add_point_light(pivot, "StandWarmPool", (0.0, 0.02, 0.42), (1.0, 0.78, 0.40), 1.45)
    gkit.attach_to_pivot(objs, pivot)


def render_all(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    out = {}
    for gid, role, fn in (
        ("b1_ess_rack", "power_vault", _build_ess_rack),
        ("b1_power_panel", "power_vault", _build_power_panel),
        ("b1_backup_gen", "power_vault", _build_backup_gen),
        ("b1_ceiling_led", "any", _build_ceiling_led),
    ):
        print(f"  [Power] Rendering {gid} (5 sprites)...", flush=True)
        out.update(gkit.render_gadget_5sprites(gid, role, fn, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel))
    return out
