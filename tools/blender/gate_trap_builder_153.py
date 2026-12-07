"""High-detail #153 Tactical Gate (게이트 Lv.1~3 x EW/NS = 6 sprites) & Spike Trap (스파이크 트랩 Lv.1~3 = 3 sprites) builder.

Faithful to:
  - share/design/tactical_gate/tactical_gate_lv1..3_concept.jpg
  - share/design/razor_pad/razor_pad_lv1..3_concept.jpg
Semantic color invariant (AGENTS.md 3.3):
  - Both tactical_gate & razor_pad have requiresPower = false -> strictly 0px powered cyan (#5EF2FF).
  - Warning beacons, thermal slits, and high-voltage capacitor arcs use warm amber/orange (#F59E0B / #FF8C1A),
    caution yellow-black hazard stripes (#E4A827), and copper busbars (#B86B3B).
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

import miniature_kit as kit
import battery_builder_153 as shared
import wall_builder_153 as wall_kit


def build_gate_trap_materials(prefix="GT"):
    mats = wall_kit.build_wall_materials(prefix)

    # Warm Tungsten-Orange / Amber Discharge Glow (#FF8C1A, zero cyan!)
    m, nb, bsdf = kit.new_material(f"{prefix}_AmberShock")
    col = kit.hex_lin("#FF8C1A")
    nb._in(bsdf.inputs["Base Color"], col)
    kit.bsdf_set(bsdf, "Roughness", 0.22)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), col)
    kit.bsdf_set(bsdf, "Emission Strength", 3.0)
    mats["amber_shock"] = m

    # Bright Brushed Spike Steel (neutral-warm chrome highlight, zero cyan!)
    m, nb, bsdf = kit.new_material(f"{prefix}_SpikeSteel")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.30, 0.70), kit.hex_lin("#72767A"), kit.hex_lin("#A7ACB0"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.585, 0.0, 0.35)
    base = nb.mix(edge, base, kit.hex_lin("#D8DBD8"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.36)
    kit.bsdf_set(bsdf, "Metallic", 0.72)
    mats["spike_steel"] = m

    # Dark Tungsten Alloy Spike (Lv.3 dark metallic blades w/ warm rim edge)
    m, nb, bsdf = kit.new_material(f"{prefix}_TungstenSpike")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.2, 2.0), 0.32, 0.68), kit.hex_lin("#262A30"), kit.hex_lin("#3E434B"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.585, 0.0, 0.40)
    base = nb.mix(edge, base, kit.hex_lin("#8F9498"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.38)
    kit.bsdf_set(bsdf, "Metallic", 0.76)
    mats["tungsten_spike"] = m

    # Matte Warm Ceramic Insulator (#C7C2B7 .. #DED9CD, zero cyan!)
    m, nb, bsdf = kit.new_material(f"{prefix}_CeramicIns")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.30, 0.70), kit.hex_lin("#C4BFB4"), kit.hex_lin("#E0DBD0"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.44)
    kit.bsdf_set(bsdf, "Metallic", 0.06)
    mats["ceramic"] = m

    # Heavy Riveted Gunmetal Armor (#22272D .. #333A42)
    m, nb, bsdf = kit.new_material(f"{prefix}_BlastGunmetal")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.0), 0.32, 0.68), kit.hex_lin("#23272D"), kit.hex_lin("#363C44"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#7E848C"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.48, 0.0), base, kit.hex_lin("#111316"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.42)
    kit.bsdf_set(bsdf, "Metallic", 0.72)
    mats["blast_gunmetal"] = m

    # Stained Padlock Brass (#A67B2E)
    m, nb, bsdf = kit.new_material(f"{prefix}_Brass")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#AE8234"))
    kit.bsdf_set(bsdf, "Roughness", 0.38)
    kit.bsdf_set(bsdf, "Metallic", 0.80)
    mats["brass"] = m

    return mats


def _parent_new(before_objs, pivot):
    for obj in list(bpy.data.objects):
        if obj not in before_objs:
            obj.parent = pivot


def _add_caged_beacon(name, loc_xyz, mats):
    """Mounted caged warm-amber rotary warning beacon (non-cyan)."""
    cx, cy, cz = loc_xyz
    kit.cyl(f"{name}_Base", r=0.036, r2=0.032, depth=0.018, loc=(cx, cy, cz), mat=mats["dark_steel"], verts=14)
    kit.cyl(f"{name}_Dome", r=0.025, r2=0.022, depth=0.044, loc=(cx, cy, cz + 0.030), mat=mats["amber_shock"], verts=14)
    kit.cyl(f"{name}_Cap", r=0.027, depth=0.008, loc=(cx, cy, cz + 0.055), mat=mats["dark_steel"], verts=14)
    for rz in (cz + 0.018, cz + 0.040):
        kit.cyl(f"{name}_Ring_{rz:.3f}", r=0.031, depth=0.005, loc=(cx, cy, rz), mat=mats["wire_metal"], verts=12)
    for a_i in range(4):
        ang = a_i * (math.pi * 0.5) + math.pi * 0.25
        rx, ry = cx + math.cos(ang) * 0.029, cy + math.sin(ang) * 0.029
        wall_kit._add_rod(f"{name}_Cage_{a_i}", (rx, ry, cz + 0.006), (rx, ry, cz + 0.056), 0.0035, mats["wire_metal"], verts=6)
    shared.add_point_light(f"{name}_Glow", (cx, cy, cz + 0.035), color=(1.0, 0.56, 0.14), energy=0.35, radius=0.04)


def _add_gate_lv1_geometry(mats, pivot):
    before = set(bpy.data.objects)

    # Continuous concrete sill + end trapezoid footings + flanking sandbags
    kit.box("G1_Sill", (1.010, 0.115, 0.044), (0.0, 0.0, 0.022), mat=mats["precast_conc"], bevel=0.007, segs=2, taper_top=(0.98, 0.84))
    for sx in (-1.0, 1.0):
        px = sx * 0.435
        kit.box(f"G1_Foot_{sx}", (0.175, 0.175, 0.054), (px, 0.0, 0.027), mat=mats["precast_conc"], bevel=0.007, segs=2, taper_top=(0.74, 0.74))
        kit.cyl(f"G1_Post_{sx}", r=0.028, depth=0.34, loc=(px, 0.0, 0.215), mat=mats["galv_pipe"], verts=14)
        kit.cyl(f"G1_PostCap_{sx}", r=0.032, depth=0.014, loc=(px, 0.0, 0.385), mat=mats["dark_steel"], verts=14)
        wall_kit._add_outrigger(f"G1_OutOut_{sx}", px, 0.0, 0.384, "y", 0.088, mats["galv_pipe"])
        for hz in (0.115, 0.285):
            kit.cyl(f"G1_Hinge_{sx}_{hz:.2f}", r=0.018, depth=0.026, loc=(px - sx * 0.022, 0.0, hz), mat=mats["dark_steel"], verts=10)
        for sy in (-0.105, 0.105):
            shared.add_sandbag(f"G1_Bag_{sx}_{sy:.2f}", 0.165, 0.120, 0.062, (px - sx * 0.015, sy, 0.031), 0.0, mats["sandbag"], 6100 + int(sx * 17) + int(sy * 100))

    # Double-leaf tubular swing gate leaves
    for sx in (-1.0, 1.0):
        x_out = sx * 0.402
        x_in = sx * 0.024
        x_mid = (x_out + x_in) * 0.5
        leaf_w = abs(x_out - x_in)
        for z_bar in (0.075, 0.335):
            wall_kit._add_rod(f"G1_HBar_{sx}_{z_bar:.2f}", (x_out, 0.0, z_bar), (x_in, 0.0, z_bar), 0.013, mats["galv_pipe"], verts=10)
        wall_kit._add_rod(f"G1_Diag_{sx}", (x_out, 0.0, 0.085), (x_in, 0.0, 0.325), 0.010, mats["galv_pipe"], verts=8)
        for xv in (x_out, x_in):
            wall_kit._add_rod(f"G1_VStile_{sx}_{xv:.2f}", (xv, 0.0, 0.075), (xv, 0.0, 0.335), 0.013, mats["galv_pipe"], verts=10)
        # Inner meeting post Y-outrigger
        wall_kit._add_outrigger(f"G1_OutIn_{sx}", x_in, 0.0, 0.348, "y", 0.082, mats["galv_pipe"])

        # Diamond wire mesh across leaf
        u_a, u_b = min(abs(x_in), abs(x_out)), max(abs(x_in), abs(x_out))
        wall_kit._add_chainlink_panel(f"G1_Mesh_{sx}", u_a + 0.02, u_b - 0.02, 0.082, 0.328, "E" if sx > 0 else "W", mats["wire_metal"], step=0.056)

        # Mid-height diagonal yellow-black hazard bar across leaf
        kit.box(f"G1_Haz_{sx}", (leaf_w - 0.02, 0.036, 0.044), (x_mid, 0.0, 0.215), mat=mats["hazard_stripes"], bevel=0.004, segs=1)

    # Center padlock + drop-bolt rods
    kit.box("G1_LatchPlate", (0.085, 0.044, 0.042), (0.0, -0.008, 0.215), mat=mats["dark_steel"], bevel=0.004, segs=1)
    kit.box("G1_Padlock", (0.028, 0.016, 0.036), (0.0, -0.030, 0.186), mat=mats["brass"], bevel=0.003, segs=1)
    for dx in (-0.016, 0.016):
        wall_kit._add_rod(f"G1_DropRod_{dx:.3f}", (dx, 0.0, 0.040), (dx, 0.0, 0.105), 0.006, mats["dark_steel"], verts=6)

    # Continuous barbed wire top strands across the whole span
    wall_kit._add_barbed_wires("G1_BWL", 0.0, 0.506, "W", mats["wire_metal"], span=0.086)
    wall_kit._add_barbed_wires("G1_BWR", 0.0, 0.506, "E", mats["wire_metal"], span=0.086)

    _parent_new(before, pivot)


def _add_gate_lv2_geometry(mats, pivot):
    before = set(bpy.data.objects)

    # Flanking HESCO gabion piers matching Lv.2 wall arms (+-0.25 .. +-0.506)
    for sx in (-1.0, 1.0):
        px = sx * 0.378
        kit.box(f"G2_PierBase_{sx}", (0.268, 0.43, 0.046), (px, 0.0, 0.023), mat=mats["dark_steel"], bevel=0.007, segs=2)
        kit.box(f"G2_PierGab_{sx}", (0.256, 0.38, 0.278), (px, 0.0, 0.184), mat=mats["hesco_liner"], bevel=0.010, segs=2)
        kit.box(f"G2_PierRim_{sx}", (0.260, 0.398, 0.024), (px, 0.0, 0.324), mat=mats["steel_grey"], bevel=0.004, segs=2)
        for sy in (-1.0, 1.0):
            wall_kit._add_arm_wire_mesh_face(f"G2_PMeshY_{sx}_{sy:.0f}", (px, sy * 0.193, 0.184), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.118, 0.122, 4, 4, mats["wire_metal"])
            kit.box(f"G2_PRib_{sx}_{sy:.0f}", (0.038, 0.032, 0.270), (px, sy * 0.200, 0.182), mat=mats["dark_steel"], bevel=0.004, segs=1)
            kit.cyl(f"G2_PRibBolt_{sx}_{sy:.0f}", r=0.007, depth=0.012, loc=(px, sy * 0.218, 0.255), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["steel_grey"], verts=6)
            wall_kit._add_coil_column(f"G2_PCoilOut_{sx}_{sy:.0f}", sx * 0.494, sy * 0.193, 0.055, 0.315, mats["wire_metal"], n_rings=10)
            wall_kit._add_coil_column(f"G2_PCoilIn_{sx}_{sy:.0f}", sx * 0.255, sy * 0.193, 0.055, 0.315, mats["wire_metal"], n_rings=10)
        for off_p in (-0.092, 0.092):
            for bi, u_b in enumerate((0.325, 0.440)):
                shared.add_sandbag(f"G2_Bag_{sx}_{off_p:.2f}_{bi}", 0.145, 0.142, 0.068, (sx * u_b, off_p, 0.352), 0.0, mats["sandbag"], 6400 + int(sx * 31) + bi * 13 + int(off_p * 100))

    # Central riveted dark-steel portal frame + threshold ramp + overhanging hazard header
    kit.box("G2_Threshold", (0.50, 0.36, 0.028), (0.0, 0.0, 0.014), mat=mats["steel_grey"], bevel=0.006, segs=2, taper_top=(1.0, 0.86))
    for sx in (-0.238, 0.238):
        kit.box(f"G2_Jamb_{sx}", (0.044, 0.32, 0.325), (sx, 0.0, 0.180), mat=mats["dark_steel"], bevel=0.006, segs=2)
    kit.box("G2_Header", (0.53, 0.34, 0.072), (0.0, 0.0, 0.358), mat=mats["dark_steel"], bevel=0.009, segs=2)
    for sy in (-0.171, 0.171):
        kit.box(f"G2_HazTrim_{sy:.2f}", (0.505, 0.016, 0.032), (0.0, sy, 0.348), mat=mats["hazard_stripes"], bevel=0.003, segs=1)
    # Center top caged warm-amber rotary beacon (0 cyan)
    _add_caged_beacon("G2_Beacon", (0.0, -0.02, 0.398), mats)

    # Double olive-drab armored bunker doors + locking bar + bulkhead handwheel
    for sx in (-1.0, 1.0):
        dx = sx * 0.108
        kit.box(f"G2_Door_{sx}", (0.205, 0.19, 0.285), (dx, 0.0, 0.172), mat=mats["olive_metal"], bevel=0.008, segs=2)
        for p_off in (-0.048, 0.048):
            kit.box(f"G2_DoorRecess_{sx}_{p_off:.2f}", (0.072, 0.202, 0.105), (dx + p_off, 0.0, 0.235), mat=mats["dark_steel"], bevel=0.003, segs=1)
            kit.box(f"G2_DoorRecessL_{sx}_{p_off:.2f}", (0.072, 0.202, 0.085), (dx + p_off, 0.0, 0.105), mat=mats["dark_steel"], bevel=0.003, segs=1)
        for hz in (0.115, 0.245):
            kit.cyl(f"G2_DHinge_{sx}_{hz:.2f}", r=0.014, depth=0.034, loc=(sx * 0.212, -0.098, hz), mat=mats["steel_grey"], verts=10)
            kit.cyl(f"G2_DHingeB_{sx}_{hz:.2f}", r=0.014, depth=0.034, loc=(sx * 0.212, 0.098, hz), mat=mats["steel_grey"], verts=10)
    for sy in (-0.108, 0.108):
        kit.box(f"G2_LockBar_{sy:.2f}", (0.31, 0.020, 0.022), (0.0, sy, 0.168), mat=mats["steel_grey"], bevel=0.004, segs=1)
        kit.cyl(f"G2_WheelRim_{sy:.2f}", r=0.032, depth=0.016, loc=(0.055, sy * 1.15, 0.168), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["steel_grey"], verts=14)
        kit.cyl(f"G2_WheelHub_{sy:.2f}", r=0.014, depth=0.022, loc=(0.055, sy * 1.16, 0.168), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["dark_steel"], verts=10)

    _parent_new(before, pivot)


def _add_gate_lv3_geometry(mats, pivot):
    before = set(bpy.data.objects)

    # Twin tall precast concrete Bastion Towers matching Lv.3 walls (+-0.25 .. +-0.506)
    for sx in (-1.0, 1.0):
        px = sx * 0.378
        kit.box(f"G3_TSkirt_{sx}", (0.268, 0.48, 0.142), (px, 0.0, 0.071), mat=mats["precast_conc"], bevel=0.012, segs=2, taper_top=(0.94, 0.80))
        kit.box(f"G3_TShaft_{sx}", (0.256, 0.37, 0.320), (px, 0.0, 0.300), mat=mats["precast_conc"], bevel=0.012, segs=2)
        kit.box(f"G3_TOchre_{sx}", (0.264, 0.378, 0.034), (px, 0.0, 0.305), mat=mats["ochre_stripe"], bevel=0.003, segs=1)
        kit.box(f"G3_TCap_{sx}", (0.295, 0.42, 0.068), (px, 0.0, 0.492), mat=mats["precast_conc"], bevel=0.014, segs=2)
        for ly in (-0.10, 0.10):
            wall_kit._add_crane_lug(f"G3_TLug_{sx}_{ly:.2f}", px, ly, 0.526, "y", mats["wire_metal"])
        for sy in (-1.0, 1.0):
            for bu in (0.315, 0.440):
                kit.box(f"G3_TBut_{sx}_{sy:.0f}_{bu:.2f}", (0.044, 0.052, 0.140), (sx * bu, sy * 0.215, 0.070), rot=(-sy * 0.24, 0.0, 0.0), mat=mats["precast_conc"], bevel=0.005, segs=1)
            kit.box(f"G3_TSlot_{sx}_{sy:.0f}", (0.12, 0.030, 0.024), (px, sy * 0.236, 0.013), mat=mats["dark_steel"], bevel=0.002, segs=1)

    # Overhead precast concrete lintel arch + hazard trim + center caged amber lamp (0 cyan)
    kit.box("G3_Lintel", (0.52, 0.33, 0.105), (0.0, 0.0, 0.425), mat=mats["precast_conc"], bevel=0.012, segs=2)
    for sy in (-0.168, 0.168):
        kit.box(f"G3_LintelHaz_{sy:.2f}", (0.50, 0.016, 0.030), (0.0, sy, 0.392), mat=mats["hazard_stripes"], bevel=0.003, segs=1)
    _add_caged_beacon("G3_Beacon", (0.0, -0.178, 0.365), mats)
    _add_caged_beacon("G3_BeaconB", (0.0, 0.178, 0.365), mats)

    # Stepped steel threshold track + recessed dark gunmetal blast doors w/ copper shock rails & amber slits
    kit.box("G3_Threshold", (0.50, 0.37, 0.034), (0.0, 0.0, 0.017), mat=mats["dark_steel"], bevel=0.006, segs=2, taper_top=(1.0, 0.88))
    for sx in (-1.0, 1.0):
        dx = sx * 0.118
        kit.box(f"G3_Door_{sx}", (0.228, 0.21, 0.345), (dx, 0.0, 0.200), mat=mats["blast_gunmetal"], bevel=0.010, segs=2)
        for sy in (-0.108, 0.108):
            # Twin warm-amber indicator slits framed in armor plate
            for sz in (0.175, 0.265):
                kit.box(f"G3_SlitFrame_{sx}_{sy:.2f}_{sz:.2f}", (0.095, 0.018, 0.036), (dx, sy, sz), mat=mats["armor_plate"], bevel=0.003, segs=1)
                kit.box(f"G3_SlitGlow_{sx}_{sy:.2f}_{sz:.2f}", (0.068, 0.014, 0.016), (dx, sy * 1.07, sz), mat=mats["amber_shock"], bevel=0.002, segs=1)
            # Twin horizontal copper conductor bars on ceramic stand-off insulators
            for cz in (0.125, 0.215):
                kit.cyl(f"G3_Ins_{sx}_{sy:.2f}_{cz:.2f}", r=0.011, depth=0.026, loc=(sx * 0.215, sy * 1.10, cz), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["ceramic"], verts=10)
                shared.add_pipe_path(f"G3_CuRail_{sx}_{sy:.2f}_{cz:.2f}", [(sx * 0.215, sy * 1.24, cz), (sx * 0.032, sy * 1.24, cz), (sx * 0.032, sy * 1.04, cz)], 0.009, mats["copper"], verts=8)

    _parent_new(before, pivot)


def render_gate_level_orients(lv, setup_sprite_scene, add_shadow_catcher, out_dir, asset_rel):
    """Renders EW & NS sprites for tactical_gate tier lv (1..3)."""
    log_w, log_h, origin_x, origin_y = 120, 132, 60, 86
    scene = setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_gate_trap_materials(f"G{lv}")
    add_shadow_catcher(size=2.5)

    pivot = bpy.data.objects.new("GatePivot", None)
    scene.collection.objects.link(pivot)

    if lv <= 1:
        _add_gate_lv1_geometry(mats, pivot)
        key_prefix = "gate_lv1_"
    elif lv == 2:
        _add_gate_lv2_geometry(mats, pivot)
        key_prefix = "gate_"
    else:
        _add_gate_lv3_geometry(mats, pivot)
        key_prefix = "gate_lv3_"

    out = {}
    for orient, rot_z in (("ew", 0.0), ("ns", math.pi * 0.5)):
        pivot.rotation_euler = (0.0, 0.0, rot_z)
        bpy.context.view_layer.update()
        key = f"{key_prefix}{orient}"
        scene.render.filepath = os.path.join(out_dir, f"{key}.webp")
        bpy.ops.render.render(write_still=True)
        out[key] = {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}

    return out


def _add_pyramidal_spike(name, loc_xy, z_base, height, r_bot, mat):
    kit.cyl(
        name,
        r=r_bot,
        r2=0.0025,
        depth=height,
        loc=(loc_xy[0], loc_xy[1], z_base + height * 0.5),
        rot=(0.0, 0.0, math.pi * 0.25),
        mat=mat,
        verts=4,
        smooth=False,
    )


def render_razor_level(lv, setup_sprite_scene, add_shadow_catcher, out_dir, asset_rel):
    """Renders razor_pad Lv.1..3 sprite matching share/design/razor_pad/razor_pad_lv1..3_concept.jpg."""
    log_w, log_h, origin_x, origin_y = 116, 104, 58, 60
    scene = setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_gate_trap_materials(f"R{lv}")
    coords = (-0.225, -0.075, 0.075, 0.225)

    if lv <= 1:
        key = "razor_pad"
        slab_w, slab_h = 0.84, 0.056
        kit.box("R1_ConcreteSlab", (slab_w, slab_w, slab_h), (0.0, 0.0, slab_h * 0.5), mat=mats["precast_conc"], bevel=0.012, segs=2, taper_top=(0.96, 0.96))
        shared.add_stencil("01", "vert", (-0.18, -slab_w * 0.495, slab_h * 0.50), mats["stencil_white"])
        # Solid caution-yellow perimeter border plate + corner bolts
        kit.box("R1_YellowRim", (0.72, 0.72, 0.016), (0.0, 0.0, slab_h + 0.006), mat=mats["caution_yellow"], bevel=0.005, segs=2)
        for sx in (-0.33, 0.33):
            for sy in (-0.33, 0.33):
                kit.cyl(f"R1_Bolt_{sx}_{sy}", r=0.016, depth=0.014, loc=(sx, sy, slab_h + 0.016), mat=mats["steel_grey"], verts=6, smooth=False)
        # Inner dark steel diamond-tread plate deck
        kit.box("R1_InnerDeck", (0.61, 0.61, 0.018), (0.0, 0.0, slab_h + 0.010), mat=mats["dark_steel"], bevel=0.005, segs=2)
        # 4x4 hex base nuts + tall sharp brushed-steel 4-sided pyramid spikes
        for ix, px in enumerate(coords):
            for iy, py in enumerate(coords):
                kit.cyl(f"R1_Nut_{ix}_{iy}", r=0.036, r2=0.033, depth=0.022, loc=(px, py, slab_h + 0.026), mat=mats["steel_grey"], verts=6, smooth=False)
                _add_pyramidal_spike(f"R1_Spike_{ix}_{iy}", (px, py), slab_h + 0.036, 0.145, 0.026, mats["spike_steel"])

    elif lv == 2:
        key = "razor_pad_lv2"
        slab_w, slab_h = 0.86, 0.062
        pad_z = shared.add_foundation_pad(slab_w, slab_h, mats, lv=3, brackets=True)
        shared.add_stencil("02", "vert", (-0.19, -slab_w * 0.504, slab_h * 0.50), mats["stencil_white"])
        # Yellow-black hazard border + perimeter hydraulic manifold pipe loop
        kit.box("R2_HazBorder", (0.74, 0.74, 0.018), (0.0, 0.0, pad_z + 0.008), mat=mats["hazard_stripes"], bevel=0.005, segs=2)
        kit.box("R2_ManifoldBed", (0.64, 0.64, 0.022), (0.0, 0.0, pad_z + 0.014), mat=mats["dark_steel"], bevel=0.005, segs=2)
        r_m = 0.305
        shared.add_pipe_path("R2_ManifoldPipe", [(-r_m, -r_m, pad_z + 0.030), (r_m, -r_m, pad_z + 0.030), (r_m, r_m, pad_z + 0.030), (-r_m, r_m, pad_z + 0.030), (-r_m, -r_m, pad_z + 0.030)], 0.012, mats["steel_grey"], verts=10)
        kit.box("R2_SlottedDeck", (0.56, 0.56, 0.024), (0.0, 0.0, pad_z + 0.024), mat=mats["steel_grey"], bevel=0.006, segs=2)
        # 4x4 heavy hydraulic piston spikes (socket + cylinder piston + collar + 4-fluted chisel tip)
        for ix, px in enumerate(coords):
            for iy, py in enumerate(coords):
                kit.cyl(f"R2_Sock_{ix}_{iy}", r=0.034, depth=0.020, loc=(px, py, pad_z + 0.038), mat=mats["dark_steel"], verts=12)
                kit.cyl(f"R2_Pist_{ix}_{iy}", r=0.021, depth=0.085, loc=(px, py, pad_z + 0.088), mat=mats["spike_steel"], verts=12)
                kit.cyl(f"R2_Col_{ix}_{iy}", r=0.025, depth=0.012, loc=(px, py, pad_z + 0.130), mat=mats["steel_grey"], verts=12)
                _add_pyramidal_spike(f"R2_Tip_{ix}_{iy}", (px, py), pad_z + 0.135, 0.088, 0.022, mats["spike_steel"])

    else:
        key = "razor_pad_lv3"
        slab_w, slab_h = 0.88, 0.060
        pad_z = shared.add_foundation_pad(slab_w, slab_h, mats, lv=3, brackets=True)
        shared.add_stencil("03", "vert", (-0.19, -slab_w * 0.504, slab_h * 0.50), mats["stencil_white"])
        # Raised armored HV capacitor chassis + yellow-black hazard rim
        kit.box("R3_HvChassis", (0.72, 0.72, 0.072), (0.0, 0.0, pad_z + 0.036), mat=mats["blast_gunmetal"], bevel=0.010, segs=2)
        top_z = pad_z + 0.072
        kit.box("R3_HazRim", (0.71, 0.71, 0.014), (0.0, 0.0, top_z + 0.004), mat=mats["hazard_stripes"], bevel=0.004, segs=1)
        kit.box("R3_InnerBed", (0.58, 0.58, 0.016), (0.0, 0.0, top_z + 0.008), mat=mats["dark_steel"], bevel=0.004, segs=1)

        # 4 side transformer housings w/ glowing warm-amber discharge windows & copper induction coils (0 cyan!)
        for dir_i, (fx, fy, horiz) in enumerate(((0.0, -0.355, True), (0.355, 0.0, False), (0.0, 0.355, True), (-0.355, 0.0, False))):
            sx_b, sy_b = (0.20, 0.075) if horiz else (0.075, 0.20)
            kit.box(f"R3_SideBox_{dir_i}", (sx_b, sy_b, 0.078), (fx, fy, pad_z + 0.044), mat=mats["armor_plate"], bevel=0.006, segs=2)
            wx, wy = (0.145, 0.016) if horiz else (0.016, 0.145)
            ox, oy = (fx, fy + (-0.036 if fy < 0 else 0.036)) if horiz else (fx + (0.036 if fx > 0 else -0.036), fy)
            kit.box(f"R3_Win_{dir_i}", (wx, wy, 0.028), (ox, oy, pad_z + 0.044), mat=mats["amber_shock"], bevel=0.002, segs=1)
            shared.add_point_light(f"R3_BoxLight_{dir_i}", (ox * 1.08, oy * 1.08, pad_z + 0.05), color=(1.0, 0.54, 0.12), energy=0.18, radius=0.03)

        # Cross copper busbars linking the 4x4 grid
        for bx in (-0.15, 0.15):
            kit.box(f"R3_BusX_{bx:.2f}", (0.022, 0.56, 0.012), (bx, 0.0, top_z + 0.018), mat=mats["copper"], bevel=0.002, segs=1)
        for by in (-0.15, 0.15):
            kit.box(f"R3_BusY_{by:.2f}", (0.56, 0.022, 0.012), (0.0, by, top_z + 0.018), mat=mats["copper"], bevel=0.002, segs=1)

        # 4x4 high-voltage ceramic-insulated spikes (warm amber corona ring + 4 ribbed ceramic discs + copper terminal + tungsten tip)
        for ix, px in enumerate(coords):
            for iy, py in enumerate(coords):
                kit.box(f"R3_CellPad_{ix}_{iy}", (0.118, 0.118, 0.014), (px, py, top_z + 0.016), mat=mats["blast_gunmetal"], bevel=0.003, segs=1)
                kit.cyl(f"R3_Corona_{ix}_{iy}", r=0.036, depth=0.010, loc=(px, py, top_z + 0.025), mat=mats["amber_shock"], verts=14)
                for di in range(3):
                    kit.cyl(f"R3_Cer_{ix}_{iy}_{di}", r=0.031, depth=0.012, loc=(px, py, top_z + 0.038 + di * 0.018), mat=mats["ceramic"], verts=14)
                    kit.cyl(f"R3_CerCore_{ix}_{iy}_{di}", r=0.022, depth=0.016, loc=(px, py, top_z + 0.038 + di * 0.018), mat=mats["dark_steel"], verts=12)
                kit.cyl(f"R3_CuCol_{ix}_{iy}", r=0.028, depth=0.018, loc=(px, py, top_z + 0.095), mat=mats["copper"], verts=14)
                _add_pyramidal_spike(f"R3_Spike_{ix}_{iy}", (px, py), top_z + 0.104, 0.115, 0.024, mats["tungsten_spike"])

    add_shadow_catcher(size=2.2)
    out_path = os.path.join(out_dir, f"{key}.webp")
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
