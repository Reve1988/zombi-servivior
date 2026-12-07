"""#153 B1 Research Lab Gadgets Builder (20 sprites: b1_research_desk, b1_server_rack, b1_specimen_bench, b1_holo_table).

Concept art references:
  - b1_research_desk_concept.jpg   (unpowered: 0 cyan; blueprint + microscope + warm brass desk lamp)
  - b1_server_rack_concept.jpg     (powered: #5EF2FF cyan blade LED strips + waveform console)
  - b1_specimen_bench_concept.jpg  (unpowered: 0 cyan; lime #78DE45 specimen vats + brass ring lamp)
  - b1_holo_table_concept.jpg      (powered: #5EF2FF cyan 3D holographic bunker & terrain projection)
"""

import math
import bpy

import miniature_kit as kit
import b1_gadget_kit_153 as gkit


def _build_research_desk(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.555, back_wall=True)
    objs = []

    # 1. Twin Upper Walnut Bookshelves (z = 0.32 & z = 0.43)
    for si, sz in enumerate((0.320, 0.435)):
        objs.append(kit.box(f"DeskShelf_{si}", (0.710, 0.145, 0.018), (0.0, 0.340, sz), mat=mats["wood_walnut"], bevel=0.003, segs=2))
    # Top shelf: 2 Rolled Blueprints (-0.16), Books (+0.08), Sample Jars (+0.26)
    for rbi, ry in enumerate((0.315, 0.365)):
        objs.append(kit.cyl(f"TopRoll_{rbi}", r=0.019, depth=0.220, loc=(-0.195, ry, 0.463), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cream"], verts=12))
    book_mats = (mats["olive"], mats["terracotta"], mats["khaki"], mats["dark_steel"])
    for bi in range(6):
        objs.append(kit.box(f"ShelfBookU_{bi}", (0.022, 0.078, 0.072), (-0.295 + bi * 0.026, 0.340, 0.366), mat=book_mats[bi % 4], bevel=0.002, segs=1))
    for bi in range(4):
        objs.append(kit.box(f"ShelfBookL_{bi}", (0.026, 0.084, 0.076), (-0.305 + bi * 0.030, 0.340, 0.254), mat=book_mats[(bi + 1) % 4], bevel=0.002, segs=1))
    for ji in range(3):
        objs.append(kit.cyl(f"DeskJar_{ji}", r=0.018, depth=0.044, loc=(0.145 + ji * 0.058, 0.345, 0.352), mat=mats["amber_glow"] if ji < 2 else mats["cream"], verts=10))
        objs.append(kit.cyl(f"DeskJarCap_{ji}", r=0.016, depth=0.008, loc=(0.145 + ji * 0.058, 0.345, 0.376), mat=mats["brass"], verts=10))

    # 2. Desk Top + 3 Grey Steel 3-Drawer Pedestals + 2 Round Stools
    objs.append(kit.box("DeskTop", (0.720, 0.275, 0.022), (0.0, 0.235, 0.195), mat=mats["wood_oak"], bevel=0.004, segs=2))
    for pi, px in enumerate((-0.285, 0.0, 0.285)):
        objs.append(kit.box(f"Pedestal_{pi}", (0.125, 0.240, 0.185), (px, 0.245, 0.092), mat=mats["steel"], bevel=0.003, segs=2))
        for di in range(3):
            objs.append(kit.box(f"PedHandle_{pi}_{di}", (0.042, 0.008, 0.008), (px, 0.122, 0.042 + di * 0.052), mat=mats["dark_steel"], bevel=0.001, segs=1))
    for si, sx in enumerate((-0.142, 0.142)):
        objs.append(kit.cyl(f"DeskStoolTop_{si}", r=0.046, depth=0.018, loc=(sx, 0.105, 0.125), mat=mats["light_steel"], verts=14))
        objs.append(kit.cyl(f"DeskStoolLeg_{si}", r=0.010, depth=0.115, loc=(sx, 0.105, 0.060), mat=mats["dark_steel"], verts=10))

    # 3. Desktop Props: Ledger (-0.26), Unrolled Blueprint (-0.02), Microscope (+0.15), Calipers (+0.26), Brass Desk Lamp (+0.26)
    objs.append(kit.box("Ledger", (0.085, 0.095, 0.018), (-0.265, 0.220, 0.214), rot=(0.0, 0.0, 0.18), mat=mats["olive"], bevel=0.003, segs=1))
    objs.append(kit.box("BlueprintFlat", (0.215, 0.145, 0.006), (-0.030, 0.210, 0.209), rot=(0.0, 0.0, 0.06), mat=mats["cream"], bevel=0.001, segs=1))
    objs.append(kit.cyl("BlueprintRoll", r=0.016, depth=0.148, loc=(-0.132, 0.210, 0.220), rot=(math.pi * 0.5, 0.0, 0.06), mat=mats["cream"], verts=12))
    # Microscope
    objs.append(kit.box("MicroBase", (0.056, 0.072, 0.018), (0.145, 0.205, 0.215), mat=mats["white_coat"], bevel=0.003, segs=1))
    objs.append(kit.box("MicroArm", (0.018, 0.024, 0.075), (0.145, 0.232, 0.255), mat=mats["white_coat"], bevel=0.003, segs=1))
    objs.append(kit.cyl("MicroTube", r=0.011, depth=0.058, loc=(0.145, 0.208, 0.278), rot=(0.25, 0.0, 0.0), mat=mats["light_steel"], verts=12))
    # Warm Brass Articulated Desk Lamp
    objs.append(kit.cyl("RDLampBase", r=0.032, depth=0.012, loc=(0.265, 0.265, 0.212), mat=mats["brass"], verts=12))
    objs.append(kit.cyl("RDLampArm1", r=0.007, depth=0.088, loc=(0.265, 0.275, 0.258), rot=(0.25, -0.15, 0.0), mat=mats["brass"], verts=8))
    objs.append(kit.cyl("RDLampShade", r=0.030, depth=0.036, loc=(0.232, 0.242, 0.302), rot=(0.55, 0.55, 0.0), mat=mats["amber_warm"], verts=14))

    gkit.add_point_light(pivot, "ResearchLamp", (0.21, 0.22, 0.30), (1.0, 0.78, 0.42), 0.90)
    gkit.attach_to_pivot(objs, pivot)


def _build_server_rack(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.550, back_wall=True)
    objs = []

    # Raised floor curb + overhead cable duct
    objs.append(kit.box("SrvCurb", (0.715, 0.365, 0.022), (0.0, 0.235, 0.011), mat=mats["dark_steel"], bevel=0.003, segs=1))
    objs.append(kit.box("SrvDuct", (0.710, 0.110, 0.068), (0.0, 0.355, 0.490), mat=mats["steel"], bevel=0.005, segs=2))

    # Twin Server Cabinets (x = -0.225, +0.225)
    for ri, rx in enumerate((-0.225, 0.225)):
        objs.append(kit.box(f"RackCab_{ri}", (0.235, 0.280, 0.415), (rx, 0.255, 0.230), mat=mats["dark_steel"], bevel=0.005, segs=2))
        for bi in range(6):
            bz = 0.068 + bi * 0.058
            objs.append(kit.box(f"Blade_{ri}_{bi}", (0.195, 0.014, 0.042), (rx, 0.112, bz), mat=mats["charcoal"], bevel=0.002, segs=1))
            objs.append(kit.box(f"BladeCyan_{ri}_{bi}", (0.110, 0.008, 0.010), (rx - 0.028, 0.104, bz + 0.008), mat=mats["cyan_glow"], bevel=0.001, segs=1))
            objs.append(kit.box(f"BladeAmber_{ri}_{bi}", (0.018, 0.008, 0.010), (rx + 0.065, 0.104, bz + 0.008), mat=mats["amber_glow"] if bi % 2 == 0 else mats["cyan_glow"], bevel=0.001, segs=1))
        # Vertical side cable loom
        objs.append(kit.cyl(f"RackLoom_{ri}", r=0.014, depth=0.335, loc=(rx + 0.082, 0.108, 0.230), mat=mats["rubber_dark"], verts=8))

    # Center Diagnostic Console (x = 0.0)
    objs.append(kit.box("SrvCenterBody", (0.195, 0.250, 0.385), (0.0, 0.270, 0.215), mat=mats["steel"], bevel=0.004, segs=2))
    objs.append(kit.box("SrvMonitor", (0.145, 0.016, 0.115), (0.0, 0.142, 0.285), rot=(-0.18, 0.0, 0.0), mat=mats["cyan_screen"], bevel=0.002, segs=1))
    objs.append(kit.box("SrvWave", (0.115, 0.008, 0.018), (0.0, 0.133, 0.285), rot=(-0.18, 0.0, 0.0), mat=mats["cyan_glow"], bevel=0.001, segs=1))
    objs.append(kit.box("SrvKeyboardTray", (0.170, 0.078, 0.022), (0.0, 0.115, 0.195), rot=(0.15, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.003, segs=1))
    objs.append(kit.box("SrvKeyboard", (0.128, 0.045, 0.008), (0.0, 0.110, 0.208), rot=(0.15, 0.0, 0.0), mat=mats["cream"], bevel=0.001, segs=1))

    gkit.add_point_light(pivot, "ServerCyan", (0.0, 0.08, 0.28), (0.36, 0.94, 1.0), 0.85)
    gkit.attach_to_pivot(objs, pivot)


def _build_specimen_bench(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.060, y_back=0.440, h=0.545, back_wall=True)
    objs = []

    # Stainless Lab Bench w/ Recessed Sliding Doors
    objs.append(kit.box("SpecBenchBase", (0.710, 0.265, 0.195), (0.0, 0.235, 0.097), mat=mats["steel"], bevel=0.004, segs=2))
    for di, dx in enumerate((-0.24, -0.08, 0.08, 0.24)):
        objs.append(kit.box(f"SpecDoor_{di}", (0.148, 0.014, 0.155), (dx, 0.098, 0.095), mat=mats["light_steel"] if di % 2 == 1 else mats["dark_steel"], bevel=0.002, segs=1))
    objs.append(kit.box("SpecTopSlab", (0.730, 0.285, 0.024), (0.0, 0.230, 0.205), mat=mats["light_steel"], bevel=0.004, segs=2))

    # Upper Shelf w/ Test Tubes & Flasks (z = 0.365)
    objs.append(kit.box("SpecShelf", (0.700, 0.115, 0.018), (0.0, 0.360, 0.365), mat=mats["steel"], bevel=0.003, segs=1))
    objs.append(kit.box("TubeRack", (0.125, 0.042, 0.032), (0.045, 0.355, 0.390), mat=mats["wood_oak"], bevel=0.002, segs=1))
    for ti in range(4):
        objs.append(kit.cyl(f"TestTube_{ti}", r=0.008, depth=0.052, loc=(0.005 + ti * 0.026, 0.355, 0.405), mat=mats["amber_glow"] if ti % 2 == 0 else mats["lime_bio"], verts=8))
    for fi, (fx, fm) in enumerate(((0.185, mats["amber_glow"]), (0.245, mats["lime_bio"]), (0.295, mats["emerald_fluid"]))):
        objs.append(kit.cyl(f"Flask_{fi}", r=0.020, depth=0.050, loc=(fx, 0.355, 0.398), mat=fm, verts=12))

    # Two Lime Bio-Specimen Cylinder Jars + Copper Pipes (x = -0.245, -0.105, STRICTLY 0 cyan!)
    for ji, jx in enumerate((-0.245, -0.105)):
        objs.append(kit.cyl(f"SpecJarBase_{ji}", r=0.046, depth=0.020, loc=(jx, 0.215, 0.226), mat=mats["dark_steel"], verts=16))
        objs.append(kit.cyl(f"SpecJarFluid_{ji}", r=0.038, depth=0.112, loc=(jx, 0.215, 0.290), mat=mats["lime_bio"], verts=16))
        objs.append(kit.box(f"SpecCore_{ji}", (0.024, 0.024, 0.048), (jx, 0.215, 0.290), rot=(0.3, 0.2, 0.4), mat=mats["charcoal"], bevel=0.006, segs=1))
        objs.append(kit.cyl(f"SpecJarCap_{ji}", r=0.044, depth=0.018, loc=(jx, 0.215, 0.354), mat=mats["light_steel"], verts=16))
        objs.append(kit.cyl(f"SpecPipeV_{ji}", r=0.009, depth=0.088, loc=(jx, 0.215, 0.400), mat=mats["copper"], verts=8))
        objs.append(kit.cyl(f"SpecPipeH_{ji}", r=0.009, depth=0.175, loc=(jx, 0.300, 0.440), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["copper"], verts=8))

    # Dissection Tray + Warm Brass Magnifier Lamp + Ochre Centrifuge
    objs.append(kit.box("SpecTray", (0.125, 0.110, 0.014), (0.075, 0.185, 0.223), mat=mats["cream"], bevel=0.003, segs=1))
    objs.append(kit.box("SpecSample", (0.052, 0.026, 0.014), (0.075, 0.185, 0.233), rot=(0.0, 0.0, -0.35), mat=mats["wood_oak"], bevel=0.005, segs=1))
    objs.append(kit.cyl("MagArm", r=0.007, depth=0.095, loc=(0.155, 0.245, 0.265), rot=(0.3, 0.0, 0.0), mat=mats["brass"], verts=8))
    objs.append(kit.cyl("MagLampRing", r=0.036, depth=0.014, loc=(0.105, 0.205, 0.302), mat=mats["amber_warm"], verts=14))
    objs.append(kit.box("Centrifuge", (0.110, 0.115, 0.068), (0.255, 0.195, 0.250), mat=mats["safety_orange"], bevel=0.006, segs=2))

    gkit.add_point_light(pivot, "SpecWarmLamp", (0.10, 0.18, 0.29), (1.0, 0.82, 0.45), 0.70)
    gkit.add_point_light(pivot, "SpecLimeBio", (-0.17, 0.18, 0.29), (0.45, 0.92, 0.25), 0.50)
    gkit.attach_to_pivot(objs, pivot)


def _build_holo_table(mats, pivot):
    # Chamfered side bulkheads + rear cyan waveform screen
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.068, y_front=0.045, y_back=0.440, h=0.555, back_wall=True)
    objs = []

    # Rear Wall Conduit Pipes & Wide #5EF2FF Cyan Waveform Header Screen
    for pz in (0.315, 0.348):
        objs.append(kit.cyl(f"HoloPipe_{pz:.3f}", r=0.012, depth=0.710, loc=(0.0, 0.402, pz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel"], verts=10))
    objs.append(kit.box("HoloBannerFrame", (0.690, 0.022, 0.105), (0.0, 0.398, 0.445), mat=mats["dark_steel"], bevel=0.003, segs=1))
    objs.append(kit.box("HoloBannerGlow", (0.640, 0.010, 0.065), (0.0, 0.386, 0.445), mat=mats["cyan_screen"], bevel=0.001, segs=1))

    # Tiered Octagonal Beveled Command Table (z = 0.00 .. 0.245, x in [-0.33, +0.33], y in [-0.02, +0.34])
    objs.append(kit.box("HoloPedestal", (0.580, 0.295, 0.065), (0.0, 0.175, 0.032), mat=mats["dark_steel"], bevel=0.012, segs=2))
    objs.append(kit.box("HoloDeck", (0.660, 0.355, 0.155), (0.0, 0.170, 0.145), mat=mats["steel"], bevel=0.018, segs=2))
    # Front Twin Angled Keypad Control Consoles
    for ki, kx in enumerate((-0.145, 0.145)):
        objs.append(kit.box(f"HoloPod_{ki}", (0.165, 0.072, 0.048), (kx, 0.005, 0.195), rot=(0.45, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.004, segs=1))
        objs.append(kit.box(f"HoloKeypad_{ki}", (0.088, 0.042, 0.012), (kx - 0.018, -0.006, 0.214), rot=(0.45, 0.0, 0.0), mat=mats["amber_glow"], bevel=0.001, segs=1))
        objs.append(kit.cyl(f"HoloDial_{ki}", r=0.014, depth=0.014, loc=(kx + 0.052, -0.004, 0.216), rot=(0.45, 0.0, 0.0), mat=mats["brass"], verts=12))

    # Bright #5EF2FF Cyan Holo Projection Surface + Wireframe Bunker Centerpiece + Amber Beacons
    objs.append(kit.box("HoloSurface", (0.560, 0.275, 0.016), (0.0, 0.175, 0.228), mat=mats["cyan_screen"], bevel=0.006, segs=2))
    objs.append(kit.cyl("HoloRingOuter", r=0.125, depth=0.008, loc=(0.0, 0.175, 0.240), mat=mats["cyan_glow"], verts=24))
    objs.append(kit.cyl("HoloRingInner", r=0.082, depth=0.010, loc=(0.0, 0.175, 0.244), mat=mats["cyan_glow"], verts=20))
    # 3D Holographic Mini Bunker Centerpiece
    objs.append(kit.box("HoloBunkerBase", (0.088, 0.088, 0.055), (0.0, 0.175, 0.272), rot=(0.0, 0.0, math.pi * 0.25), mat=mats["cyan_glow"], bevel=0.006, segs=2))
    objs.append(kit.box("HoloBunkerRoof", (0.072, 0.072, 0.018), (0.0, 0.175, 0.308), rot=(0.0, 0.0, math.pi * 0.25), mat=mats["cyan_glow"], bevel=0.003, segs=1))
    # Side Hex Pads & Warm Amber Tactical Markers
    for sx in (-0.210, 0.210):
        objs.append(kit.cyl(f"HoloHex_{sx:.2f}", r=0.036, depth=0.012, loc=(sx, 0.165, 0.240), mat=mats["cyan_glow"], verts=6))
    for ai, (ax, ay) in enumerate(((-0.145, 0.245), (0.145, 0.095))):
        objs.append(kit.cyl(f"HoloMark_{ai}", r=0.013, depth=0.026, loc=(ax, ay, 0.248), mat=mats["amber_glow"], verts=8))

    gkit.add_point_light(pivot, "HoloCyanGlow", (0.0, 0.16, 0.35), (0.35, 0.94, 1.0), 1.35)
    gkit.attach_to_pivot(objs, pivot)


def render_all(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    out = {}
    for gid, fn in (
        ("b1_research_desk", _build_research_desk),
        ("b1_server_rack", _build_server_rack),
        ("b1_specimen_bench", _build_specimen_bench),
        ("b1_holo_table", _build_holo_table),
    ):
        print(f"  [Research] Rendering {gid} (5 sprites)...", flush=True)
        out.update(gkit.render_gadget_5sprites(gid, "research_lab", fn, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel))
    return out
