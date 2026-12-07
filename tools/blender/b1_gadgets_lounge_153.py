"""#153 B1 Lounge Gadgets Builder (20 sprites: vending_machine, arcade_neon, b1_coffee_bar, b1_media_screen).

Concept art references:
  - vending_machine_concept.jpg  (unpowered: 0 cyan; warm backlit snack/drink windows)
  - arcade_neon_concept.jpg      (powered: #5EF2FF cyan screens + #FF4FD8 magenta / #FFA638 amber neon)
  - b1_coffee_bar_concept.jpg    (unpowered: 0 cyan; walnut counter + warm Edison bulbs + espresso)
  - b1_media_screen_concept.jpg  (powered: #5EF2FF cyan tactical radar screen + amber card)
"""

import math
import bpy

import miniature_kit as kit
import b1_gadget_kit_153 as gkit


def _build_vending_machine(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.550, back_wall=True)
    objs = []

    # Front slotted drain grate
    objs.append(kit.box("VendGrateFrame", (0.710, 0.062, 0.010), (0.0, 0.008, 0.005), mat=mats["dark_steel"], bevel=0.002, segs=1))
    for gi in range(12):
        objs.append(kit.box(f"VendGrateRib_{gi}", (0.010, 0.048, 0.006), (-0.31 + gi * 0.056, 0.008, 0.011), mat=mats["steel"], bevel=0.001, segs=1))

    # 1. Left Terracotta-Red Drink Vending Machine (x in [-0.345, -0.055], y in [0.09, 0.39], h=0.485)
    lx = -0.200
    objs.append(kit.box("DrinkCab", (0.282, 0.290, 0.485), (lx, 0.245, 0.242), mat=mats["terracotta"], bevel=0.008, segs=2))
    objs.append(kit.box("DrinkWinBack", (0.155, 0.025, 0.235), (lx - 0.036, 0.105, 0.315), mat=mats["amber_warm"], bevel=0.002, segs=1))
    # 3 shelves of mini beverage cans inside window
    can_mats = (mats["terracotta"], mats["cream"], mats["olive"], mats["safety_orange"])
    for si in range(3):
        sz = 0.235 + si * 0.068
        objs.append(kit.box(f"DrinkShelf_{si}", (0.148, 0.028, 0.008), (lx - 0.036, 0.102, sz - 0.020), mat=mats["dark_steel"], bevel=0.001, segs=1))
        for ci in range(4):
            objs.append(kit.cyl(f"DrinkCan_{si}_{ci}", r=0.012, depth=0.028, loc=(lx - 0.085 + ci * 0.032, 0.098, sz), mat=can_mats[(si + ci) % 4], verts=10))
    # Right keypad + bill validator + lower dispense tray
    objs.append(kit.box("DrinkKeypad", (0.048, 0.016, 0.095), (lx + 0.088, 0.096, 0.285), mat=mats["safety_orange"], bevel=0.003, segs=1))
    objs.append(kit.box("DrinkGlowSlot", (0.115, 0.012, 0.040), (lx - 0.036, 0.096, 0.155), mat=mats["amber_glow"], bevel=0.002, segs=1))
    objs.append(kit.box("DrinkFlap", (0.155, 0.018, 0.056), (lx - 0.022, 0.096, 0.072), mat=mats["charcoal"], bevel=0.003, segs=1))

    # 2. Right Khaki-Ochre Snack Machine (x in [-0.045, +0.245], y in [0.10, 0.39], h=0.455)
    rx = 0.100
    objs.append(kit.box("SnackCab", (0.282, 0.280, 0.455), (rx, 0.248, 0.227), mat=mats["khaki"], bevel=0.008, segs=2))
    objs.append(kit.box("SnackWinBack", (0.155, 0.025, 0.225), (rx - 0.036, 0.112, 0.295), mat=mats["amber_warm"], bevel=0.002, segs=1))
    for si in range(3):
        sz = 0.215 + si * 0.066
        objs.append(kit.box(f"SnackShelf_{si}", (0.148, 0.028, 0.008), (rx - 0.036, 0.108, sz - 0.018), mat=mats["dark_steel"], bevel=0.001, segs=1))
        for ci in range(3):
            if si == 0:
                objs.append(kit.cyl(f"CupNoodle_{ci}", r=0.017, depth=0.032, loc=(rx - 0.076 + ci * 0.040, 0.104, sz), mat=mats["cream"], verts=12))
            else:
                objs.append(kit.box(f"SnackBag_{si}_{ci}", (0.032, 0.014, 0.038), (rx - 0.076 + ci * 0.040, 0.104, sz + 0.004), rot=(-0.15, 0.0, 0.0), mat=can_mats[(si + ci) % 4], bevel=0.004, segs=1))
    objs.append(kit.box("SnackKeypad", (0.048, 0.016, 0.095), (rx + 0.088, 0.102, 0.265), mat=mats["safety_orange"], bevel=0.003, segs=1))
    objs.append(kit.box("SnackFlap", (0.155, 0.018, 0.056), (rx - 0.022, 0.102, 0.070), mat=mats["charcoal"], bevel=0.003, segs=1))

    # 3. Far-Right Steel Cup/Trash Column (x = +0.305)
    objs.append(kit.box("BinColumn", (0.095, 0.240, 0.365), (0.305, 0.255, 0.182), mat=mats["steel"], bevel=0.005, segs=2))
    objs.append(kit.box("BinHole", (0.052, 0.014, 0.048), (0.305, 0.132, 0.195), mat=mats["charcoal"], bevel=0.002, segs=1))

    gkit.add_point_light(pivot, "VendWarmGlow", (-0.04, 0.04, 0.28), (1.0, 0.80, 0.50), 0.65)
    gkit.attach_to_pivot(objs, pivot)


def _build_arcade_neon(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.540, back_wall=True)
    objs = []

    # Custom racing purple body mat
    m_purp = gkit.make_solid_mat("B1Arc_Purple", "#4C3764", "#684E86", "#9072B0", metallic=0.14, rough=0.54)

    # Front Dark Runner Mat w/ Cyan/Magenta end accents
    objs.append(kit.box("ArcMat", (0.640, 0.130, 0.008), (0.0, -0.025, 0.004), mat=mats["charcoal"], bevel=0.002, segs=1))
    objs.append(kit.box("ArcMatTrimL", (0.028, 0.126, 0.009), (-0.300, -0.025, 0.005), mat=mats["cyan_glow"], bevel=0.001, segs=1))
    objs.append(kit.box("ArcMatTrimR", (0.028, 0.126, 0.009), ( 0.300, -0.025, 0.005), mat=mats["magenta_glow"], bevel=0.001, segs=1))

    # 1. Left Space-Shooter Arcade Cabinet (x = -0.200)
    lx = -0.200
    objs.append(kit.box("Arc1Base", (0.255, 0.280, 0.215), (lx, 0.255, 0.107), mat=mats["charcoal"], bevel=0.006, segs=2))
    objs.append(kit.box("Arc1Upper", (0.255, 0.235, 0.275), (lx, 0.278, 0.352), mat=mats["charcoal"], bevel=0.006, segs=2))
    objs.append(kit.box("Arc1Deck", (0.252, 0.105, 0.032), (lx, 0.145, 0.215), rot=(0.14, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.004, segs=1))
    # Tilted #5EF2FF Cyan CRT Screen + Tiny Pixel Aliens
    objs.append(kit.box("Arc1Screen", (0.195, 0.016, 0.145), (lx, 0.168, 0.315), rot=(-0.22, 0.0, 0.0), mat=mats["cyan_glow"], bevel=0.003, segs=1))
    objs.append(kit.box("Arc1Marquee", (0.215, 0.022, 0.056), (lx, 0.155, 0.452), mat=mats["magenta_glow"], bevel=0.002, segs=1))
    # Magenta Neon Side Piping
    for sx in (-0.126, 0.126):
        objs.append(kit.box(f"Arc1Neon_{sx:.2f}", (0.014, 0.016, 0.455), (lx + sx, 0.140, 0.245), mat=mats["magenta_glow"], bevel=0.003, segs=1))
    # Dual Joysticks & Buttons
    for jx in (-0.065, 0.045):
        objs.append(kit.cyl(f"Arc1Stick_{jx:.2f}", r=0.006, depth=0.026, loc=(lx + jx, 0.130, 0.242), mat=mats["light_steel"], verts=8))
        objs.append(kit.cyl(f"Arc1Knob_{jx:.2f}", r=0.012, depth=0.012, loc=(lx + jx, 0.130, 0.255), mat=mats["crimson"] if jx < 0 else mats["amber_glow"], verts=10))
    objs.append(kit.box("Arc1Coin", (0.140, 0.012, 0.095), (lx, 0.112, 0.105), mat=mats["dark_steel"], bevel=0.002, segs=1))

    # 2. Right Racing Arcade Cabinet (x = +0.095)
    rx = 0.095
    objs.append(kit.box("Arc2Base", (0.255, 0.275, 0.205), (rx, 0.258, 0.102), mat=mats["wood_walnut"], bevel=0.006, segs=2))
    objs.append(kit.box("Arc2Upper", (0.255, 0.230, 0.245), (rx, 0.280, 0.327), mat=m_purp, bevel=0.006, segs=2))
    objs.append(kit.box("Arc2Deck", (0.252, 0.095, 0.032), (rx, 0.148, 0.205), rot=(0.16, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.004, segs=1))
    objs.append(kit.box("Arc2Screen", (0.195, 0.016, 0.135), (rx, 0.172, 0.295), rot=(-0.22, 0.0, 0.0), mat=mats["cyan_screen"], bevel=0.003, segs=1))
    objs.append(kit.box("Arc2Marquee", (0.215, 0.022, 0.052), (rx, 0.162, 0.422), mat=mats["amber_glow"], bevel=0.002, segs=1))
    for sx in (-0.126, 0.126):
        objs.append(kit.box(f"Arc2Neon_{sx:.2f}", (0.014, 0.016, 0.415), (rx + sx, 0.142, 0.225), mat=mats["amber_glow"], bevel=0.003, segs=1))
    # Steering Wheel protruding toward front
    objs.append(kit.cyl("Arc2Col", r=0.016, depth=0.048, loc=(rx - 0.02, 0.122, 0.218), rot=(math.pi * 0.38, 0.0, 0.0), mat=mats["charcoal"], verts=10))
    objs.append(kit.cyl("Arc2Wheel", r=0.044, depth=0.014, loc=(rx - 0.02, 0.100, 0.226), rot=(math.pi * 0.38, 0.0, 0.0), mat=mats["rubber_dark"], verts=14))
    objs.append(kit.box("Arc2Coin", (0.140, 0.012, 0.095), (rx, 0.118, 0.100), mat=mats["dark_steel"], bevel=0.002, segs=1))

    # 3. Right Coin Changer Tower (x = +0.295)
    objs.append(kit.box("ArcChanger", (0.100, 0.215, 0.355), (0.295, 0.265, 0.177), mat=mats["steel"], bevel=0.005, segs=2))
    objs.append(kit.box("ArcChangerGlow", (0.020, 0.010, 0.088), (0.285, 0.154, 0.265), mat=mats["cyan_glow"], bevel=0.001, segs=1))

    gkit.add_point_light(pivot, "ArcCyan", (-0.05, 0.04, 0.32), (0.40, 0.94, 1.0), 0.70)
    gkit.add_point_light(pivot, "ArcMag", (-0.22, 0.08, 0.44), (1.0, 0.35, 0.88), 0.55)
    gkit.attach_to_pivot(objs, pivot)


def _build_coffee_bar(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.555, back_wall=True)
    objs = []

    # 1. Walnut Bar Counter w/ Vertical Slats, Stainless Top & Brass Footrail
    objs.append(kit.box("BarBody", (0.710, 0.255, 0.205), (0.0, 0.225, 0.102), mat=mats["wood_walnut"], bevel=0.005, segs=2))
    for si in range(11):
        objs.append(kit.box(f"BarRib_{si}", (0.010, 0.010, 0.175), (-0.31 + si * 0.062, 0.095, 0.100), mat=mats["charcoal"], bevel=0.001, segs=1))
    objs.append(kit.box("BarTopSlab", (0.730, 0.285, 0.024), (0.0, 0.220, 0.215), mat=mats["light_steel"], bevel=0.004, segs=2))
    objs.append(kit.cyl("BarFootrail", r=0.009, depth=0.710, loc=(0.0, 0.062, 0.036), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["brass"], verts=10))

    # 2 Round Barstools in front (x = +0.06, +0.23, y = -0.025)
    for bsi, bx in enumerate((0.065, 0.230)):
        objs.append(kit.cyl(f"StoolSeat_{bsi}", r=0.044, depth=0.024, loc=(bx, -0.025, 0.135), mat=mats["terracotta"], verts=14))
        objs.append(kit.cyl(f"StoolStem_{bsi}", r=0.010, depth=0.115, loc=(bx, -0.025, 0.065), mat=mats["charcoal"], verts=10))
        objs.append(kit.cyl(f"StoolBase_{bsi}", r=0.038, depth=0.010, loc=(bx, -0.025, 0.006), mat=mats["dark_steel"], verts=12))

    # 2. Overhead Slatted Walnut Canopy w/ Bean Jars & 3 Hanging Warm Edison Bulbs
    for ci, cy in enumerate((0.175, 0.285, 0.375)):
        objs.append(kit.box(f"CanopySlat_{ci}", (0.720, 0.064, 0.020), (0.0, cy, 0.485), mat=mats["wood_oak"], bevel=0.003, segs=2))
    for ji in range(5):
        jx = -0.24 + ji * 0.095 if ji < 3 else 0.05 + (ji - 3) * 0.085
        objs.append(kit.cyl(f"BeanJar_{ji}", r=0.022, depth=0.052, loc=(jx, 0.340, 0.520), mat=mats["wood_walnut"] if ji % 2 == 0 else mats["cream"], verts=12))
        objs.append(kit.cyl(f"JarLid_{ji}", r=0.020, depth=0.010, loc=(jx, 0.340, 0.548), mat=mats["brass"], verts=12))
    # 3 Hanging Edison Bulbs + Hanging Mugs
    for ei, ex in enumerate((-0.24, -0.08, 0.26)):
        objs.append(kit.cyl(f"BulbCord_{ei}", r=0.004, depth=0.085, loc=(ex, 0.145, 0.440), mat=mats["charcoal"], verts=8))
        objs.append(kit.cyl(f"EdisonBulb_{ei}", r=0.018, depth=0.028, loc=(ex, 0.145, 0.392), mat=mats["amber_warm"], verts=12))
    for mi in range(3):
        objs.append(kit.cyl(f"HangMug_{mi}", r=0.018, depth=0.028, loc=(0.03 + mi * 0.070, 0.200, 0.448), mat=mats["cream"], verts=10))

    # 3. Countertop Espresso Machine (-0.18), Grinder (+0.04), Mugs (+0.14) & Croissant Dome (+0.26)
    objs.append(kit.box("EspBody", (0.215, 0.165, 0.105), (-0.185, 0.245, 0.280), mat=mats["copper"], bevel=0.010, segs=2))
    objs.append(kit.box("EspTray", (0.195, 0.065, 0.018), (-0.185, 0.145, 0.236), mat=mats["light_steel"], bevel=0.003, segs=1))
    objs.append(kit.cyl("EspDial", r=0.015, depth=0.010, loc=(-0.185, 0.158, 0.295), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["cream"], verts=12))
    for ci in range(4):
        objs.append(kit.cyl(f"TopCup_{ci}", r=0.014, depth=0.024, loc=(-0.235 + ci * 0.032, 0.245, 0.344), mat=mats["cream"], verts=10))
    # Burr Grinder + Bean Hopper
    objs.append(kit.box("GrindBase", (0.062, 0.068, 0.068), (0.025, 0.235, 0.261), mat=mats["brass"], bevel=0.004, segs=2))
    objs.append(kit.cyl("GrindHopper", r=0.032, depth=0.044, loc=(0.025, 0.235, 0.314), mat=mats["wood_oak"], verts=12))
    # Mugs & Pastry Dome
    for mxi in (0.115, 0.160):
        objs.append(kit.cyl(f"BarMug_{mxi:.2f}", r=0.016, depth=0.028, loc=(mxi, 0.175, 0.241), mat=mats["cream"], verts=10))
    objs.append(kit.cyl("DomePlate", r=0.062, depth=0.010, loc=(0.260, 0.220, 0.232), mat=mats["light_steel"], verts=16))
    objs.append(kit.box("Croissant1", (0.042, 0.026, 0.022), (0.245, 0.215, 0.248), rot=(0.0, 0.0, 0.35), mat=mats["safety_orange"], bevel=0.008, segs=2))
    objs.append(kit.box("Croissant2", (0.042, 0.026, 0.022), (0.275, 0.225, 0.248), rot=(0.0, 0.0, -0.45), mat=mats["wood_oak"], bevel=0.008, segs=2))

    gkit.add_point_light(pivot, "CoffeeWarm", (0.0, 0.12, 0.39), (1.0, 0.72, 0.32), 1.15)
    gkit.attach_to_pivot(objs, pivot)


def _build_media_screen(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.560, back_wall=True)
    objs = []

    # Dark Front Floor Pad
    objs.append(kit.box("MediaPad", (0.680, 0.125, 0.008), (0.0, 0.010, 0.004), mat=mats["rubber_dark"], bevel=0.002, segs=1))

    # Low Walnut AV Console Cabinet (x = -0.35 .. +0.35, y = 0.09 .. 0.33, z = 0 .. 0.195)
    objs.append(kit.box("AvConsoleBody", (0.710, 0.235, 0.190), (0.0, 0.220, 0.095), mat=mats["wood_walnut"], bevel=0.005, segs=2))
    objs.append(kit.box("AvConsoleTop", (0.725, 0.250, 0.020), (0.0, 0.220, 0.195), mat=mats["wood_oak"], bevel=0.004, segs=2))
    # Twin Studio Speakers at Left & Right Ends
    for si, sx in enumerate((-0.285, 0.285)):
        objs.append(kit.box(f"SpeakerCab_{si}", (0.115, 0.024, 0.155), (sx, 0.100, 0.098), mat=mats["charcoal"], bevel=0.003, segs=1))
        objs.append(kit.cyl(f"Woofer_{si}", r=0.036, depth=0.010, loc=(sx, 0.088, 0.072), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["dark_steel"], verts=14))
        objs.append(kit.cyl(f"Tweeter_{si}", r=0.018, depth=0.010, loc=(sx, 0.088, 0.138), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["light_steel"], verts=12))
    # Center AV Receiver + Media Bays
    objs.append(kit.box("AvRecBay", (0.165, 0.016, 0.068), (0.0, 0.100, 0.125), mat=mats["charcoal"], bevel=0.002, segs=1))
    objs.append(kit.box("AvRecSub", (0.165, 0.016, 0.056), (0.0, 0.100, 0.052), mat=mats["dark_steel"], bevel=0.002, segs=1))
    for bi, bx in enumerate((-0.155, 0.155)):
        objs.append(kit.box(f"MediaDisc_{bi}", (0.095, 0.020, 0.125), (bx, 0.100, 0.095), mat=mats["cream"] if bi == 0 else mats["khaki"], bevel=0.002, segs=1))

    # Wide Wall-Mounted Tactical Display Screen (z = 0.22 .. 0.51)
    objs.append(kit.box("ScreenBezel", (0.690, 0.038, 0.280), (0.0, 0.355, 0.365), mat=mats["dark_steel"], bevel=0.006, segs=2))
    objs.append(kit.box("ScreenGlass", (0.650, 0.014, 0.244), (0.0, 0.334, 0.365), mat=mats["cyan_screen"], bevel=0.002, segs=1))
    # Left Concentric Cyan Radar Rings + Upper-Right Amber Alert Card
    objs.append(kit.cyl("RadarRingOut", r=0.092, depth=0.010, loc=(-0.155, 0.326, 0.365), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["cyan_glow"], verts=24))
    objs.append(kit.cyl("RadarRingIn", r=0.056, depth=0.012, loc=(-0.155, 0.324, 0.365), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["cyan_screen"], verts=20))
    objs.append(kit.box("RadarCrossH", (0.184, 0.014, 0.008), (-0.155, 0.322, 0.365), mat=mats["cyan_glow"], bevel=0.001, segs=1))
    objs.append(kit.box("AmberCard", (0.205, 0.014, 0.115), (0.175, 0.325, 0.395), mat=mats["amber_glow"], bevel=0.003, segs=1))

    gkit.add_point_light(pivot, "MediaCyan", (-0.05, 0.20, 0.36), (0.35, 0.92, 1.0), 0.85)
    gkit.attach_to_pivot(objs, pivot)


def render_all(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    out = {}
    for gid, fn in (
        ("vending_machine", _build_vending_machine),
        ("arcade_neon", _build_arcade_neon),
        ("b1_coffee_bar", _build_coffee_bar),
        ("b1_media_screen", _build_media_screen),
    ):
        print(f"  [Lounge] Rendering {gid} (5 sprites)...", flush=True)
        out.update(gkit.render_gadget_5sprites(gid, "lounge", fn, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel))
    return out
