"""#153 B1 Quarters Gadgets Builder (15 sprites: b1_locker, b1_shower_booth, b1_air_purifier).

Concept art references:
  - b1_locker_concept.jpg        (unpowered: 0 cyan)
  - b1_shower_booth_concept.jpg  (unpowered: 0 cyan, neutral-warm grey/white tiles)
  - b1_air_purifier_concept.jpg  (powered: #5EF2FF cyan top diffuser rings & bar display)
"""

import math
import bpy
import bmesh

import miniature_kit as kit
import b1_gadget_kit_153 as gkit


def _build_locker(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.070, y_front=0.060, y_back=0.440, h=0.555, back_wall=True)
    objs = []

    # Main 4-door locker cabinet body (x in [-0.365, +0.365], y in [0.095, 0.415], z in [0.105, 0.485])
    cab_w = 0.730
    cab_d = 0.310
    cab_yc = 0.255
    objs.append(kit.box("LockerBody", (cab_w, cab_d, 0.375), (0.0, cab_yc, 0.292), mat=mats["dark_steel"], bevel=0.004, segs=2))
    # Top tray rim around perimeter (z = 0.48 .. 0.525)
    objs.append(kit.box("TrayBack", (cab_w, 0.020, 0.046), (0.0, 0.402, 0.502), mat=mats["steel"], bevel=0.003, segs=1))
    objs.append(kit.box("TrayFront", (cab_w, 0.018, 0.036), (0.0, 0.108, 0.497), mat=mats["steel"], bevel=0.003, segs=1))

    # 4 recessed olive-sage locker doors along front (y = 0.098)
    door_w = 0.162
    gap = 0.014
    x_start = -0.264
    for di in range(4):
        dx = x_start + di * (door_w + gap)
        objs.append(kit.box(f"LockerDoor_{di}", (door_w, 0.022, 0.340), (dx, 0.096, 0.292), mat=mats["olive"], bevel=0.004, segs=2))
        # Nameplate card
        objs.append(kit.box(f"DoorTag_{di}", (0.048, 0.006, 0.022), (dx, 0.083, 0.335), mat=mats["cream"], bevel=0.001, segs=1))
        # Upper & lower louvers
        for lz_base in (0.395, 0.185):
            for li in range(3):
                objs.append(kit.box(f"Louver_{di}_{lz_base:.2f}_{li}", (0.086, 0.005, 0.010), (dx, 0.084, lz_base + li * 0.020), mat=mats["charcoal"], bevel=0.001, segs=1))
        # Hinges on right + latch + brass padlock on left
        for hz in (0.20, 0.38):
            objs.append(kit.box(f"Hinge_{di}_{hz:.2f}", (0.012, 0.008, 0.022), (dx + door_w * 0.44, 0.084, hz), mat=mats["charcoal"], bevel=0.001, segs=1))
        lx = dx - door_w * 0.34
        objs.append(kit.box(f"Latch_{di}", (0.018, 0.010, 0.040), (lx, 0.082, 0.290), mat=mats["dark_steel"], bevel=0.001, segs=1))
        objs.append(kit.box(f"Padlock_{di}", (0.022, 0.012, 0.026), (lx, 0.075, 0.264), mat=mats["brass"], bevel=0.003, segs=1))

    # Top Tray Props: Duffel Bag (-0.21), Folded Olive Uniform (+0.02), Two Helmets (+0.19, +0.30)
    objs.append(kit.box("DuffelBody", (0.195, 0.125, 0.095), (-0.215, 0.250, 0.528), rot=(0.0, 0.0, 0.08), mat=mats["khaki"], bevel=0.028, segs=3))
    for sx in (-0.260, -0.170):
        objs.append(kit.box(f"DuffelStrap_{sx:.2f}", (0.016, 0.132, 0.100), (sx, 0.250, 0.529), rot=(0.0, 0.0, 0.08), mat=mats["olive"], bevel=0.003, segs=1))
    for ui in range(3):
        objs.append(kit.box(f"Uniform_{ui}", (0.132 - ui * 0.006, 0.140 - ui * 0.006, 0.024), (0.015, 0.250, 0.494 + ui * 0.023), mat=mats["olive"], bevel=0.006, segs=2))
    for hi, (hx, hy) in enumerate(((0.185, 0.245), (0.300, 0.255))):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.056)
        for v in list(bm.verts):
            if v.co.z < -0.012:
                v.co.z = -0.012
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        hobj = kit.mesh_obj(f"Helmet_{hi}", bm, mats["olive"], smooth=False)
        hobj.location = (hx, hy, 0.498)
        objs.append(hobj)
        objs.append(kit.cyl(f"HelmetRim_{hi}", r=0.058, depth=0.012, loc=(hx, hy, 0.492), mat=mats["charcoal"], verts=14))

    # Front Wooden Slatted Bench (x in [-0.365, +0.365], y in [-0.045, +0.085], z = 0.088)
    for si, sy in enumerate((-0.022, 0.016, 0.054)):
        objs.append(kit.box(f"BenchSlat_{si}", (0.725, 0.032, 0.018), (0.0, sy, 0.094), mat=mats["wood_oak"], bevel=0.003, segs=2))
    for lx in (-0.330, 0.0, 0.330):
        objs.append(kit.box(f"BenchLegF_{lx:.2f}", (0.024, 0.024, 0.088), (lx, -0.022, 0.044), mat=mats["dark_steel"], bevel=0.002, segs=1))
        objs.append(kit.box(f"BenchBar_{lx:.2f}", (0.024, 0.115, 0.016), (lx, 0.024, 0.078), mat=mats["dark_steel"], bevel=0.002, segs=1))

    # Pair of Combat Boots under right end of bench
    for bi, bx in enumerate((0.185, 0.242)):
        objs.append(kit.box(f"BootShaft_{bi}", (0.038, 0.044, 0.062), (bx, 0.012, 0.031), mat=mats["charcoal"], bevel=0.007, segs=2))
        objs.append(kit.box(f"BootToe_{bi}", (0.040, 0.078, 0.026), (bx, -0.018, 0.013), mat=mats["charcoal"], bevel=0.008, segs=2))

    gkit.attach_to_pivot(objs, pivot)


def _build_shower_booth(mats, pivot):
    objs = []
    # Dual wet-room tiles using strictly neutral-warm white_tile & grey_tile (0 cyan)
    h = 0.520

    # 1. Left Shower Stall Walls (West, North-West, Center Divider)
    objs.append(kit.box("ShWallW", (0.056, 0.420, h), (-0.415, 0.230, h * 0.5), mat=mats["dark_steel"], bevel=0.005, segs=2))
    objs.append(kit.box("ShTileInW", (0.010, 0.390, h - 0.030), (-0.384, 0.235, h * 0.5), mat=mats["white_tile"], bevel=0.002, segs=1))
    objs.append(kit.box("ShBackWall", (0.840, 0.042, h), (0.0, 0.425, h * 0.5), mat=mats["dark_steel"], bevel=0.004, segs=2))
    objs.append(kit.box("ShTileBackL", (0.410, 0.012, h - 0.030), (-0.175, 0.400, h * 0.5), mat=mats["white_tile"], bevel=0.002, segs=1))
    objs.append(kit.box("ShTileBackR", (0.370, 0.012, h - 0.080), (0.220, 0.400, (h - 0.050) * 0.5), mat=mats["white_tile"], bevel=0.002, segs=1))

    # Divider wall between shower (left) and vanity sink (right) at x = +0.035, h = 0.45
    objs.append(kit.box("ShDivider", (0.034, 0.380, 0.445), (0.035, 0.220, 0.222), mat=mats["white_tile"], bevel=0.004, segs=2))
    objs.append(kit.box("ShDividerCap", (0.038, 0.384, 0.016), (0.035, 0.220, 0.448), mat=mats["dark_steel"], bevel=0.002, segs=1))

    # Right steel bulkhead framing sink alcove
    objs.append(kit.box("VanBulkR", (0.068, 0.390, 0.460), (0.410, 0.230, 0.230), mat=mats["steel"], bevel=0.006, segs=2))
    objs.append(kit.box("VanPanelR", (0.014, 0.330, 0.390), (0.440, 0.230, 0.230), mat=mats["dark_steel"], bevel=0.003, segs=1))

    # 2. Shower Tray Curb & Drain Grate + Niche + Rain Showerhead + Curtain
    objs.append(kit.box("ShCurbF", (0.435, 0.036, 0.048), (-0.172, 0.036, 0.024), mat=mats["white_tile"], bevel=0.004, segs=2))
    objs.append(kit.box("ShFloorPan", (0.410, 0.370, 0.022), (-0.175, 0.220, 0.011), mat=mats["grey_tile"], bevel=0.002, segs=1))
    objs.append(kit.box("ShDrain", (0.072, 0.115, 0.006), (-0.075, 0.145, 0.023), mat=mats["charcoal"], bevel=0.001, segs=1))

    # Wall Soap Niche + Bottles
    objs.append(kit.box("SoapNiche", (0.115, 0.028, 0.014), (-0.215, 0.388, 0.250), mat=mats["grey_tile"], bevel=0.002, segs=1))
    objs.append(kit.box("SoapBar", (0.034, 0.020, 0.014), (-0.240, 0.386, 0.264), mat=mats["cream"], bevel=0.004, segs=1))
    objs.append(kit.cyl("Shampoo", r=0.014, depth=0.044, loc=(-0.185, 0.386, 0.278), mat=mats["olive"], verts=10))

    # Overhead Rain Showerhead
    objs.append(kit.cyl("ShowerRiser", r=0.010, depth=0.140, loc=(-0.135, 0.388, 0.420), mat=mats["light_steel"], verts=10))
    objs.append(kit.cyl("ShowerArm", r=0.010, depth=0.125, loc=(-0.135, 0.330, 0.485), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["light_steel"], verts=10))
    objs.append(kit.cyl("ShowerHead", r=0.052, depth=0.016, loc=(-0.135, 0.268, 0.468), mat=mats["light_steel"], verts=16))

    # Curtain Rod + Rings + Gathered Olive Curtain on Left
    objs.append(kit.cyl("CurtainRod", r=0.009, depth=0.415, loc=(-0.175, 0.045, 0.465), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["light_steel"], verts=10))
    for ri in range(7):
        objs.append(kit.box(f"CurtRing_{ri}", (0.010, 0.016, 0.018), (-0.360 + ri * 0.025, 0.045, 0.462), mat=mats["rivet"], bevel=0.002, segs=1))
    for pi in range(5):
        px = -0.365 + pi * 0.032
        objs.append(kit.box(f"CurtFold_{pi}", (0.026, 0.028 - (pi % 2) * 0.008, 0.395), (px, 0.052 + (pi % 2) * 0.008, 0.262), mat=mats["khaki"] if pi % 2 == 0 else mats["olive"], bevel=0.006, segs=2))
    # Tieback strap around gathered curtain
    objs.append(kit.box("CurtTie", (0.148, 0.036, 0.018), (-0.300, 0.052, 0.215), mat=mats["olive"], bevel=0.004, segs=1))

    # Front Wooden Bath Mat (y in [-0.145, -0.005], x in [-0.35, -0.02])
    for si in range(4):
        objs.append(kit.box(f"BathMat_{si}", (0.310, 0.028, 0.016), (-0.185, -0.115 + si * 0.034, 0.014), mat=mats["wood_oak"], bevel=0.003, segs=2))

    # 3. Vanity Sink Alcove (x in [+0.055, +0.375])
    # Grey tiled floor mat in front of vanity
    objs.append(kit.box("VanFloorTile", (0.330, 0.390, 0.006), (0.215, 0.140, 0.003), mat=mats["grey_tile"], bevel=0.002, segs=1))
    # Stainless Vanity Counter & Recessed Basin
    objs.append(kit.box("VanTopL", (0.080, 0.195, 0.026), (0.095, 0.295, 0.210), mat=mats["light_steel"], bevel=0.003, segs=2))
    objs.append(kit.box("VanTopR", (0.080, 0.195, 0.026), (0.335, 0.295, 0.210), mat=mats["light_steel"], bevel=0.003, segs=2))
    objs.append(kit.box("VanTopB", (0.170, 0.050, 0.026), (0.215, 0.368, 0.210), mat=mats["light_steel"], bevel=0.003, segs=2))
    objs.append(kit.box("VanTopF", (0.170, 0.036, 0.026), (0.215, 0.215, 0.210), mat=mats["light_steel"], bevel=0.003, segs=2))
    objs.append(kit.box("VanBasinPit", (0.165, 0.120, 0.016), (0.215, 0.288, 0.196), mat=mats["dark_steel"], bevel=0.002, segs=1))
    # Brass Faucet + Framed Mirror
    objs.append(kit.cyl("FaucetStem", r=0.010, depth=0.042, loc=(0.215, 0.368, 0.242), mat=mats["copper"], verts=10))
    objs.append(kit.box("FaucetSpout", (0.016, 0.040, 0.012), (0.215, 0.350, 0.258), mat=mats["copper"], bevel=0.003, segs=1))
    objs.append(kit.box("MirrorFrame", (0.195, 0.020, 0.165), (0.215, 0.388, 0.355), mat=mats["dark_steel"], bevel=0.003, segs=2))
    objs.append(kit.box("MirrorPane", (0.165, 0.008, 0.135), (0.215, 0.380, 0.355), mat=mats["white_tile"], bevel=0.001, segs=1))

    # Lower Vanity Shelves + Rolled Cream & Folded Olive Towels
    objs.append(kit.box("VanShelf", (0.310, 0.180, 0.016), (0.215, 0.295, 0.075), mat=mats["steel"], bevel=0.002, segs=1))
    for rti, rx in enumerate((0.125, 0.175)):
        objs.append(kit.cyl(f"RolledTowel_{rti}", r=0.020, depth=0.110, loc=(rx, 0.260, 0.103), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["cream"], verts=12))
    objs.append(kit.box("FoldedTowelV", (0.085, 0.105, 0.032), (0.285, 0.265, 0.100), mat=mats["olive"], bevel=0.006, segs=2))

    # Hanging Hand Towels on Divider Wall (+X face at x=0.055)
    objs.append(kit.cyl("TowelRailV", r=0.006, depth=0.195, loc=(0.058, 0.220, 0.340), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["light_steel"], verts=10))
    objs.append(kit.box("HangTowel1", (0.014, 0.070, 0.105), (0.062, 0.175, 0.292), mat=mats["cream"], bevel=0.004, segs=1))
    objs.append(kit.box("HangTowel2", (0.014, 0.064, 0.095), (0.062, 0.265, 0.297), mat=mats["olive"], bevel=0.004, segs=1))

    gkit.attach_to_pivot(objs, pivot)


def _build_air_purifier(mats, pivot):
    gkit.build_side_bulkheads(pivot, mats, x_outer=0.444, bw=0.070, y_front=0.060, y_back=0.440, h=0.520, back_wall=True)
    objs = []

    # Raised Plenum Base (z in [0.00, 0.085], x in [-0.37, +0.37], y in [0.04, 0.41])
    objs.append(kit.box("PlenumDeck", (0.740, 0.370, 0.082), (0.0, 0.225, 0.041), mat=mats["dark_steel"], bevel=0.005, segs=2))
    for bi, bx in enumerate((-0.235, 0.0, 0.235)):
        objs.append(kit.box(f"PlenumBay_{bi}", (0.190, 0.012, 0.052), (bx, 0.038, 0.036), mat=mats["charcoal"], bevel=0.002, segs=1))

    # Twin Octagonal/Chamfered White HEPA Purifier Towers (x = -0.205, +0.205, z = 0.082 .. 0.455)
    for ti, tx in enumerate((-0.205, 0.205)):
        # Main octagonal column via 8-vert cylinder rotated 22.5 deg
        objs.append(kit.cyl(f"TowerBody_{ti}", r=0.145, depth=0.370, loc=(tx, 0.230, 0.267), rot=(0.0, 0.0, math.pi / 8.0), mat=mats["white_coat"], verts=8))
        # Dark vertical recessed intake grille + horizontal louvers on front (-Y) face
        objs.append(kit.box(f"GrilleFrame_{ti}", (0.118, 0.018, 0.305), (tx, 0.095, 0.262), mat=mats["charcoal"], bevel=0.003, segs=1))
        for li in range(9):
            objs.append(kit.box(f"GrilleSlat_{ti}_{li}", (0.100, 0.010, 0.014), (tx, 0.086, 0.132 + li * 0.032), mat=mats["dark_steel"], bevel=0.001, segs=1))
        # Stepped Top Diffuser Collar & #5EF2FF Cyan Emitter Ring
        objs.append(kit.cyl(f"CollarLo_{ti}", r=0.132, depth=0.028, loc=(tx, 0.230, 0.466), mat=mats["light_steel"], verts=16))
        objs.append(kit.cyl(f"CollarCyan_{ti}", r=0.110, depth=0.024, loc=(tx, 0.230, 0.486), mat=mats["cyan_glow"], verts=16))
        objs.append(kit.cyl(f"CollarCap_{ti}", r=0.072, depth=0.026, loc=(tx, 0.230, 0.494), mat=mats["light_steel"], verts=16))

    # Center Telemetry Console & #5EF2FF Cyan Bar Graph
    objs.append(kit.box("CtrlBox", (0.145, 0.095, 0.155), (0.0, 0.305, 0.295), mat=mats["dark_steel"], bevel=0.004, segs=2))
    objs.append(kit.box("CtrlScreen", (0.102, 0.012, 0.115), (0.0, 0.256, 0.295), mat=mats["charcoal"], bevel=0.002, segs=1))
    for bi in range(6):
        objs.append(kit.box(f"CtrlBar_{bi}", (0.068, 0.008, 0.010), (0.0, 0.249, 0.254 + bi * 0.016), mat=mats["cyan_glow"], bevel=0.001, segs=1))

    # Potted Lush Green Fern below Control Box (x = 0.0, y = 0.125, z = 0.082)
    objs.append(kit.cyl("FernPot", r=0.044, depth=0.056, loc=(0.0, 0.125, 0.110), mat=mats["charcoal"], verts=14))
    for fi in range(8):
        ang = fi * (math.pi * 2.0 / 8.0) + 0.2
        fx = math.cos(ang) * 0.036
        fy = 0.125 + math.sin(ang) * 0.036
        objs.append(
            kit.box(
                f"FernFrond_{fi}",
                (0.022, 0.072, 0.010),
                (fx, fy, 0.158 + (fi % 2) * 0.014),
                rot=(0.45, 0.0, ang - math.pi * 0.5),
                mat=mats["foliage_green"] if fi % 2 == 0 else mats["foliage_dark"],
                bevel=0.003,
                segs=1,
            )
        )

    gkit.add_point_light(pivot, "AirPurifierCyan", (0.0, 0.20, 0.54), (0.38, 0.94, 1.0), 0.70)
    gkit.attach_to_pivot(objs, pivot)


def render_all(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    out = {}
    for gid, fn in (
        ("b1_locker", _build_locker),
        ("b1_shower_booth", _build_shower_booth),
        ("b1_air_purifier", _build_air_purifier),
    ):
        print(f"  [Quarters] Rendering {gid} (5 sprites)...", flush=True)
        out.update(gkit.render_gadget_5sprites(gid, "quarters", fn, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel))
    return out
