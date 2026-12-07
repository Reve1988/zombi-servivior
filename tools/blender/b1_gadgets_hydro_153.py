"""#153 B1 Hydroponics Gadgets Builder (20 sprites: b1_hydro_bed, b1_grow_led, b1_nutrient_tank, b1_cold_storage).

Concept art references:
  - b1_hydro_bed_concept.jpg      (unpowered: 0 cyan; 2-tier white troughs + lush green lettuce)
  - b1_grow_led_concept.jpg       (powered: #5EF2FF cyan controller + #F056DF magenta grow strips)
  - b1_nutrient_tank_concept.jpg  (unpowered: 0 cyan; twin stainless vats + emerald #4CC65A liquid + red valves)
  - b1_cold_storage_concept.jpg   (powered: #5EF2FF cyan freezer display + glowing produce/canisters)
"""

import math
import bpy
import bmesh

import miniature_kit as kit
import b1_gadget_kit_153 as gkit


def _add_lettuce_head(objs, name, loc, r, mat_a, mat_b):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
    for v in bm.verts:
        v.co.z *= 0.72
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = kit.mesh_obj(name, bm, mat_a, smooth=False)
    obj.location = loc
    objs.append(obj)
    # Outer leaf collar
    bm2 = bmesh.new()
    bmesh.ops.create_icosphere(bm2, subdivisions=1, radius=r * 1.18)
    for v in bm2.verts:
        v.co.z *= 0.36
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces[:])
    leaf = kit.mesh_obj(f"{name}_Leaf", bm2, mat_b, smooth=False)
    leaf.location = (loc[0], loc[1], loc[2] - r * 0.25)
    objs.append(leaf)


def _build_hydro_bed(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.550, back_wall=True)
    objs = []

    # Overhead White PVC Pipe + Copper Clamps + Red Side Handwheel
    objs.append(kit.cyl("HyPipeTop", r=0.024, depth=0.710, loc=(0.0, 0.355, 0.455), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["white_coat"], verts=14))
    for cx in (-0.22, 0.0, 0.22):
        objs.append(kit.cyl(f"HyClamp_{cx:.2f}", r=0.028, depth=0.022, loc=(cx, 0.355, 0.455), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["copper"], verts=12))
    objs.append(kit.cyl("HyWheel", r=0.032, depth=0.014, loc=(0.398, 0.085, 0.215), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["crimson"], verts=12))

    # Lower Stainless Cabinet & Dark Harvest Crates
    objs.append(kit.box("HyCabL", (0.370, 0.255, 0.160), (-0.170, 0.245, 0.080), mat=mats["steel"], bevel=0.004, segs=2))
    for ci, cx in enumerate((0.105, 0.245)):
        objs.append(kit.box(f"HyCrate_{ci}", (0.120, 0.175, 0.095), (cx, 0.215, 0.052), mat=mats["charcoal"], bevel=0.004, segs=1))

    # 2-Tier Stepped White NFT Troughs w/ Lush Green Lettuce/Kale Heads (0 cyan!)
    objs.append(kit.box("HyTroughLow", (0.710, 0.235, 0.056), (0.0, 0.195, 0.195), mat=mats["white_coat"], bevel=0.005, segs=2))
    objs.append(kit.box("HyTroughHi",  (0.710, 0.145, 0.056), (0.0, 0.325, 0.295), mat=mats["white_coat"], bevel=0.005, segs=2))
    for i in range(6):
        lx = -0.265 + i * 0.105
        _add_lettuce_head(objs, f"LetHi_{i}", (lx, 0.320, 0.355), 0.038, mats["foliage_green"], mats["foliage_dark"])
    for i in range(5):
        lx = -0.255 + i * 0.105
        _add_lettuce_head(objs, f"LetLo_{i}", (lx, 0.185, 0.255), 0.044, mats["foliage_green"] if i % 2 == 0 else mats["foliage_dark"], mats["foliage_dark"])
    # Small Front-Right Harvest Tray
    objs.append(kit.box("HyTrayR", (0.105, 0.095, 0.016), (0.275, 0.165, 0.228), mat=mats["light_steel"], bevel=0.002, segs=1))
    _add_lettuce_head(objs, "LetTray", (0.275, 0.165, 0.250), 0.030, mats["foliage_green"], mats["foliage_dark"])

    gkit.attach_to_pivot(objs, pivot)


def _build_grow_led(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.550, back_wall=True)
    objs = []

    objs.append(kit.cyl("GrowPipeTop", r=0.022, depth=0.710, loc=(0.0, 0.355, 0.475), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["white_coat"], verts=14))

    # Open-front Stainless 2x2 Grow Rack Housing (back panel + base + mid divider shelf + header + center controller)
    objs.append(kit.box("GrowBack", (0.710, 0.024, 0.395), (0.0, 0.355, 0.200), mat=mats["dark_steel"], bevel=0.004, segs=2))
    objs.append(kit.box("GrowBase", (0.710, 0.275, 0.042), (0.0, 0.230, 0.021), mat=mats["dark_steel"], bevel=0.004, segs=2))
    objs.append(kit.box("GrowMidDeck", (0.710, 0.265, 0.022), (0.0, 0.230, 0.232), mat=mats["dark_steel"], bevel=0.003, segs=1))
    objs.append(kit.box("GrowHeader", (0.710, 0.285, 0.072), (0.0, 0.225, 0.415), mat=mats["light_steel"], bevel=0.004, segs=2))
    objs.append(kit.box("GrowCenterPillar", (0.076, 0.280, 0.395), (0.0, 0.228, 0.200), mat=mats["steel"], bevel=0.003, segs=1))

    # Top & Center #5EF2FF Cyan Digital Controller Bars + 2 Brass Dials
    for cx in (-0.175, 0.175):
        objs.append(kit.box(f"GrowCyanTop_{cx:.2f}", (0.145, 0.012, 0.028), (cx, 0.080, 0.415), mat=mats["cyan_glow"], bevel=0.002, segs=1))
    objs.append(kit.box("GrowCyanMid", (0.044, 0.012, 0.115), (0.0, 0.084, 0.295), mat=mats["cyan_glow"], bevel=0.002, segs=1))
    for dz in (0.185, 0.140):
        objs.append(kit.cyl(f"GrowDial_{dz:.2f}", r=0.015, depth=0.012, loc=(0.0, 0.084, dz), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["brass"], verts=10))

    # 4 Open-Front White Microgreen Trays Bathed in Vivid Magenta-Pink #F056DF Grow-Light Strips
    for bx in (-0.195, 0.195):
        for tz in (0.068, 0.258):
            objs.append(kit.box(f"GrowTray_{bx:.2f}_{tz:.2f}", (0.270, 0.225, 0.026), (bx, 0.215, tz), mat=mats["white_coat"], bevel=0.003, segs=1))
            objs.append(kit.box(f"GrowPlants_{bx:.2f}_{tz:.2f}", (0.240, 0.195, 0.036), (bx, 0.215, tz + 0.028), mat=mats["foliage_green"], bevel=0.006, segs=1))
            objs.append(kit.box(f"GrowStrip_{bx:.2f}_{tz:.2f}", (0.255, 0.042, 0.014), (bx, 0.165, tz + 0.112), mat=mats["magenta_glow"], bevel=0.002, segs=1))

    gkit.add_point_light(pivot, "GrowPinkGlow", (0.0, 0.06, 0.24), (1.0, 0.42, 0.92), 1.35)
    gkit.attach_to_pivot(objs, pivot)


def _build_nutrient_tank(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.545, back_wall=True)
    objs = []

    # Perforated Grate Floor + Overhead White PVC Header
    objs.append(kit.box("NutGrate", (0.710, 0.345, 0.020), (0.0, 0.235, 0.010), mat=mats["dark_steel"], bevel=0.003, segs=1))
    objs.append(kit.cyl("NutPipeTop", r=0.022, depth=0.710, loc=(0.0, 0.355, 0.455), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["white_coat"], verts=14))

    # Twin Stainless Pressure Tanks w/ Brass Caps, Pressure Dials & Emerald Sight Glasses (0 cyan!)
    for ti, tx in enumerate((-0.205, 0.185)):
        objs.append(kit.cyl(f"NutTank_{ti}", r=0.105, depth=0.255, loc=(tx, 0.245, 0.175), mat=mats["light_steel"], verts=20))
        objs.append(kit.cyl(f"NutTankCap_{ti}", r=0.062, depth=0.028, loc=(tx, 0.245, 0.315), mat=mats["brass"], verts=16))
        objs.append(kit.cyl(f"NutTankLeg_{ti}", r=0.088, depth=0.036, loc=(tx, 0.245, 0.034), mat=mats["dark_steel"], verts=14))
        # Glowing Emerald Sight-Glass facing front (-Y)
        objs.append(kit.box(f"NutSightFrame_{ti}", (0.036, 0.018, 0.135), (tx, 0.142, 0.175), mat=mats["brass"], bevel=0.003, segs=1))
        objs.append(kit.box(f"NutSightFluid_{ti}", (0.020, 0.012, 0.115), (tx, 0.134, 0.175), mat=mats["emerald_fluid"], bevel=0.002, segs=1))
        objs.append(kit.cyl(f"NutDial_{ti}", r=0.022, depth=0.010, loc=(tx + (0.095 if ti > 0 else -0.095), 0.175, 0.245), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["cream"], verts=12))
        # Copper riser pipe into PVC header
        objs.append(kit.cyl(f"NutRiser_{ti}", r=0.014, depth=0.088, loc=(tx, 0.245, 0.370), mat=mats["copper"], verts=10))
        objs.append(kit.cyl(f"NutFeed_{ti}", r=0.014, depth=0.125, loc=(tx, 0.300, 0.415), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["copper"], verts=10))

    # Center Copper Manifold w/ 2 Red Valve Wheels, Pump & 2 Front-Right Olive Jugs
    objs.append(kit.cyl("NutPump", r=0.038, depth=0.082, loc=(-0.010, 0.205, 0.062), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["charcoal"], verts=12))
    for vx in (-0.042, 0.022):
        objs.append(kit.cyl(f"NutManPipe_{vx:.2f}", r=0.014, depth=0.220, loc=(vx, 0.205, 0.190), mat=mats["copper"], verts=10))
        objs.append(kit.cyl(f"NutValve_{vx:.2f}", r=0.026, depth=0.010, loc=(vx, 0.185, 0.190 + (0.04 if vx < 0 else -0.02)), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["crimson"], verts=12))
    for ji, jx in enumerate((0.285, 0.335)):
        objs.append(kit.box(f"NutJug_{ji}", (0.044, 0.056, 0.082), (jx, 0.095, 0.055), mat=mats["olive"], bevel=0.005, segs=1))

    gkit.add_point_light(pivot, "NutEmerald", (0.0, 0.06, 0.18), (0.35, 0.88, 0.40), 0.55)
    gkit.attach_to_pivot(objs, pivot)


def _build_cold_storage(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.545, back_wall=True)
    objs = []

    objs.append(kit.cyl("ColdPipeTop", r=0.022, depth=0.710, loc=(0.0, 0.360, 0.480), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["white_coat"], verts=14))

    # Brushed-Steel 2-Door Freezer Cabinet (x in [-0.355, +0.355], y in [0.10, 0.39], z = 0 .. 0.44)
    objs.append(kit.box("ColdBody", (0.710, 0.285, 0.440), (0.0, 0.245, 0.220), mat=mats["light_steel"], bevel=0.006, segs=2))
    # Top Control Header w/ Vents & Center #5EF2FF Cyan Bar/Snowflake Display
    objs.append(kit.box("ColdHeader", (0.690, 0.020, 0.088), (0.0, 0.098, 0.388), mat=mats["dark_steel"], bevel=0.002, segs=1))
    objs.append(kit.box("ColdDisplayCyan", (0.145, 0.012, 0.048), (0.0, 0.086, 0.388), mat=mats["cyan_glow"], bevel=0.002, segs=1))
    for vx in (-0.235, 0.235):
        objs.append(kit.box(f"ColdVent_{vx:.2f}", (0.145, 0.014, 0.052), (vx, 0.088, 0.388), mat=mats["charcoal"], bevel=0.002, segs=1))

    # Twin Glass Freezer Doors w/ Chrome Handles, Hinges & #5EF2FF Cyan-Backlit Contents
    for di, dx in enumerate((-0.172, 0.172)):
        objs.append(kit.box(f"ColdDoorFrame_{di}", (0.310, 0.022, 0.305), (dx, 0.098, 0.175), mat=mats["steel"], bevel=0.004, segs=2))
        objs.append(kit.box(f"ColdGlassGlow_{di}", (0.220, 0.014, 0.215), (dx, 0.092, 0.180), mat=mats["cyan_screen"], bevel=0.002, segs=1))
        # Chrome door handle
        hx = dx + (0.122 if di == 0 else -0.122)
        objs.append(kit.box(f"ColdHandle_{di}", (0.014, 0.022, 0.088), (hx, 0.078, 0.185), mat=mats["light_steel"], bevel=0.003, segs=1))
        # Left door produce vs right door silver canisters silhouettes visible inside
        for si in range(3):
            sz = 0.105 + si * 0.068
            objs.append(kit.box(f"ColdShelf_{di}_{si}", (0.195, 0.016, 0.008), (dx, 0.084, sz - 0.016), mat=mats["dark_steel"], bevel=0.001, segs=1))
            for ci in range(3):
                if di == 0:
                    objs.append(kit.box(f"ColdVeg_{si}_{ci}", (0.044, 0.014, 0.030), (dx - 0.058 + ci * 0.058, 0.082, sz), mat=mats["foliage_green"], bevel=0.006, segs=1))
                else:
                    objs.append(kit.cyl(f"ColdCan_{si}_{ci}", r=0.016, depth=0.032, loc=(dx - 0.058 + ci * 0.058, 0.082, sz), mat=mats["light_steel"], verts=10))

    gkit.add_point_light(pivot, "ColdCyanLight", (0.0, 0.02, 0.22), (0.38, 0.94, 1.0), 1.25)
    gkit.attach_to_pivot(objs, pivot)


def render_all(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    out = {}
    for gid, fn in (
        ("b1_hydro_bed", _build_hydro_bed),
        ("b1_grow_led", _build_grow_led),
        ("b1_nutrient_tank", _build_nutrient_tank),
        ("b1_cold_storage", _build_cold_storage),
    ):
        print(f"  [Hydro] Rendering {gid} (5 sprites)...", flush=True)
        out.update(gkit.render_gadget_5sprites(gid, "hydroponics", fn, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel))
    return out
