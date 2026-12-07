"""High-detail #153 B1 Elevator Core procedural miniature builder.

Faithful to share/design/underground/b1_elevator_concept.jpg:
  - Camera: ortho 2:1 iso from (+X, -Y, +Z), rotation (60, 0, 45) deg via setup_sprite_scene.
  - Dimensions: 140x108 logical px -> 560x432 native 4x RGBA WebP (originX=70, originY=66).
  - Semantic rule: Unpowered permanent core -> STRICTLY 0 #5EF2FF cyan pixels anywhere!
    Uses brushed dark/mid industrial steel, slate concrete plinth, warm ochre-amber
    safety curb/skirt, 3D checker-plate cargo deck, I-beam columns, gusseted gantry frame,
    upper-right coiled hoist winch, dual pulleys & taut cables, and warm amber caged beacon.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

import miniature_kit as kit
import battery_builder_153 as shared


def build_elevator_materials(prefix="Elev"):
    """PBR materials matched strictly to b1_elevator_concept.jpg (0 cyan!)."""
    mats = {}

    # 1. Outer Dark Slate-Concrete Plinth (#3F464F .. #5B6470)
    m, nb, bsdf = kit.new_material(f"{prefix}_SlatePlinth")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.2, 2.5), 0.30, 0.72), kit.hex_lin("#3E454E"), kit.hex_lin("#58616D"))
    crack = nb.mr(nb.voronoi(co, 2.6, "DISTANCE_TO_EDGE"), 0.0, 0.015, 1.0, 0.0)
    base = nb.mix(nb.math("MULTIPLY", crack, 0.50), base, kit.hex_lin("#22272D"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.38)
    base = nb.mix(edge, base, kit.hex_lin("#85909D"), "SCREEN")
    ao = nb.ao(0.16, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.56, 0.0), base, kit.hex_lin("#15191E"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.84)
    nb.links.new(nb.bump(nb.noise(co, 12.0, 2.0), 0.10, 0.008), bsdf.inputs["Normal"])
    mats["plinth"] = m

    # 2. Deep Recessed Elevator Pit Liner (matte charcoal #0D1015 .. #161B22)
    m, nb, bsdf = kit.new_material(f"{prefix}_PitDark")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.30, 0.70), kit.hex_lin("#0E1116"), kit.hex_lin("#191E26"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.92)
    mats["pit_dark"] = m

    # 3. Warm Amber-Ochre Safety Curb & Platform Bumper (#B67322 .. #DF9635, weathered scratches)
    m, nb, bsdf = kit.new_material(f"{prefix}_AmberCurb")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.5), 0.28, 0.72), kit.hex_lin("#B37122"), kit.hex_lin("#DF9838"))
    scuff = nb.mr(nb.noise(co, 7.5, 2.0), 0.68, 0.78, 0.0, 0.45)
    base = nb.mix(scuff, base, kit.hex_lin("#744A18"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#F2B862"), "SCREEN")
    ao = nb.ao(0.14, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.52, 0.0), base, kit.hex_lin("#3B250C"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.62)
    kit.bsdf_set(bsdf, "Metallic", 0.14)
    nb.links.new(nb.bump(nb.noise(co, 14.0, 2.0), 0.07, 0.007), bsdf.inputs["Normal"])
    mats["amber_curb"] = m

    # 4. Brushed Structural Steel (Columns, Gantry Frame, Cross-Beam — #4B535D .. #6F7883)
    m, nb, bsdf = kit.new_material(f"{prefix}_FrameSteel")
    co = nb.coord("Object")
    # Warm-neutral brushed charcoal steel so zero blue cast appears
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.2), 0.30, 0.72), kit.hex_lin("#464D55"), kit.hex_lin("#6A727B"))
    rust = nb.mr(nb.noise(nb.vmath("ADD", co, (3.1, -1.7, 0.5)), 3.2, 2.0), 0.66, 0.78, 0.0, 0.48)
    base = nb.mix(rust, base, kit.hex_lin("#73513A"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.59, 0.0, 0.48)
    base = nb.mix(edge, base, kit.hex_lin("#A4ACB4"), "SCREEN")
    ao = nb.ao(0.15, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.55, 0.0), base, kit.hex_lin("#191C20"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.46)
    kit.bsdf_set(bsdf, "Metallic", 0.64)
    nb.links.new(nb.bump(nb.noise(co, 16.0, 2.0), 0.06, 0.006), bsdf.inputs["Normal"])
    mats["frame_steel"] = m

    # 5. Dark Steel Hardware (Column web recesses, base collars, gussets, cage, rivets)
    m, nb, bsdf = kit.new_material(f"{prefix}_DarkHardware")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.32, 0.70), kit.hex_lin("#2E333A"), kit.hex_lin("#454C55"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.59, 0.0, 0.44)
    base = nb.mix(edge, base, kit.hex_lin("#868E96"), "SCREEN")
    ao = nb.ao(0.14, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.54, 0.0), base, kit.hex_lin("#13161A"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.44)
    kit.bsdf_set(bsdf, "Metallic", 0.70)
    mats["dark_steel"] = m

    # 6. Light Brushed Metal (Diamond checker-plate treads, winch cables, pulleys, rivets)
    m, nb, bsdf = kit.new_material(f"{prefix}_LightSteel")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.4, 2.0), 0.30, 0.70), kit.hex_lin("#727980"), kit.hex_lin("#9AA1A8"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.40)
    base = nb.mix(edge, base, kit.hex_lin("#D0D5DA"), "SCREEN")
    ao = nb.ao(0.12, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.46, 0.0), base, kit.hex_lin("#2B2F34"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.38)
    kit.bsdf_set(bsdf, "Metallic", 0.76)
    mats["light_steel"] = m

    # 7. Warm Brass / Bronze Beacon Base Collar & Cage
    m, nb, bsdf = kit.new_material(f"{prefix}_Brass")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 4.0, 2.0), 0.30, 0.70), kit.hex_lin("#8B6428"), kit.hex_lin("#BA8A3E"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.38)
    base = nb.mix(edge, base, kit.hex_lin("#E4BA6C"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.38)
    kit.bsdf_set(bsdf, "Metallic", 0.78)
    mats["brass"] = m

    # 8. Warm Amber Beacon Glow (#FFB533 — strictly non-cyan!)
    m, nb, bsdf = kit.new_material(f"{prefix}_AmberBeacon")
    col = kit.hex_lin("#FFBE42")
    nb._in(bsdf.inputs["Base Color"], col)
    kit.bsdf_set(bsdf, "Roughness", 0.16)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), col)
    kit.bsdf_set(bsdf, "Emission Strength", 5.2)
    mats["amber_beacon"] = m

    return mats


def _neutralize_cool_world_and_fill(scene):
    """Replace cool sky/fill tint with neutral-warm industrial light so dark steel has 0 cyan pixels."""
    world = scene.world
    if world and world.use_nodes:
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.42, 0.39, 0.36, 1.0)
            bg.inputs["Strength"].default_value = 0.36
    for obj in scene.objects:
        if obj.type == "LIGHT" and obj.data.type == "AREA":
            obj.data.color = (0.86, 0.84, 0.80)
            obj.data.energy = 380.0


def _add_ibem_column(name, cx, cy, z0, z1, mats):
    """Builds flanged heavy H-beam / box-rib column matching concept art."""
    # Stepped base plate + bolts on amber curb corner
    kit.box(f"{name}_BasePl", (0.122, 0.122, 0.022), (cx, cy, z0 + 0.011), mat=mats["dark_steel"], bevel=0.005, segs=2)
    kit.box(f"{name}_Collar", (0.104, 0.104, 0.022), (cx, cy, z0 + 0.033), mat=mats["frame_steel"], bevel=0.004, segs=2)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            kit.cyl(
                f"{name}_Bolt_{int(sx)}_{int(sy)}",
                r=0.0085,
                depth=0.012,
                loc=(cx + sx * 0.044, cy + sy * 0.044, z0 + 0.024),
                mat=mats["light_steel"],
                verts=6,
                smooth=False,
            )

    # Central web shaft (0.056) + 4 outer corner flanges -> visible deep vertical channel on each face
    shaft_z0 = z0 + 0.044
    shaft_h = z1 - shaft_z0 - 0.022
    shaft_zc = shaft_z0 + shaft_h * 0.5
    kit.box(f"{name}_Web", (0.058, 0.058, shaft_h), (cx, cy, shaft_zc), mat=mats["dark_steel"], bevel=0.003, segs=1)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            kit.box(
                f"{name}_Fl_{int(sx)}_{int(sy)}",
                (0.028, 0.028, shaft_h),
                (cx + sx * 0.032, cy + sy * 0.032, shaft_zc),
                mat=mats["frame_steel"],
                bevel=0.004,
                segs=2,
            )

    # Top capital flange collar
    kit.box(f"{name}_Cap", (0.108, 0.108, 0.024), (cx, cy, z1 - 0.012), mat=mats["dark_steel"], bevel=0.004, segs=2)


def _add_gantry_beam(name, center_xy, length, width, height, axis, z_bot, mats):
    """Flanged steel beam along axis ('x' or 'y') with recessed middle web and riveted flanges."""
    cx, cy = center_xy
    zc = z_bot + height * 0.5
    if axis == "x":
        kit.box(f"{name}_Web", (length, width * 0.72, height - 0.016), (cx, cy, zc), mat=mats["dark_steel"], bevel=0.003, segs=1)
        for z_off in (-height * 0.5 + 0.008, height * 0.5 - 0.008):
            kit.box(f"{name}_Fl_{z_off:.2f}", (length, width, 0.016), (cx, cy, zc + z_off), mat=mats["frame_steel"], bevel=0.004, segs=2)
    else:
        kit.box(f"{name}_Web", (width * 0.72, length, height - 0.016), (cx, cy, zc), mat=mats["dark_steel"], bevel=0.003, segs=1)
        for z_off in (-height * 0.5 + 0.008, height * 0.5 - 0.008):
            kit.box(f"{name}_Fl_{z_off:.2f}", (width, length, 0.016), (cx, cy, zc + z_off), mat=mats["frame_steel"], bevel=0.004, segs=2)


def _add_gusset_plate(name, cx, cy, z_top, sx_dir, sy_dir, mats):
    """Chamfered corner gusset plate + 4 rivets on overhead gantry corners."""
    bm = bmesh.new()
    # Outer corner at (cx + sx_dir*0.056, cy + sy_dir*0.056), inward arms extending 0.160
    p0 = (0.056 * sx_dir, 0.056 * sy_dir)
    p1 = (-0.108 * sx_dir, 0.056 * sy_dir)
    p2 = (-0.108 * sx_dir, 0.002 * sy_dir)
    p3 = (0.002 * sx_dir, -0.108 * sy_dir)
    p4 = (0.056 * sx_dir, -0.108 * sy_dir)
    pts = [p0, p1, p2, p3, p4]
    h = 0.014
    bot = [bm.verts.new((px, py, 0.0)) for (px, py) in pts]
    top = [bm.verts.new((px, py, h)) for (px, py) in pts]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(5):
        j = (i + 1) % 5
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = kit.mesh_obj(name, bm, mats["dark_steel"])
    obj.location = (cx, cy, z_top)
    kit.add_bevel(obj, 0.003, 1, 35.0)

    for rx, ry in (
        (0.032 * sx_dir, 0.032 * sy_dir),
        (-0.078 * sx_dir, 0.032 * sy_dir),
        (0.032 * sx_dir, -0.078 * sy_dir),
        (-0.022 * sx_dir, -0.022 * sy_dir),
    ):
        kit.cyl(
            f"{name}_R_{rx:.2f}_{ry:.2f}",
            r=0.007,
            depth=0.008,
            loc=(cx + rx, cy + ry, z_top + h + 0.002),
            mat=mats["light_steel"],
            verts=8,
        )


def _add_caged_amber_beacon(cx, cy, z_base, mats):
    """Builds glowing amber warning lantern enclosed by vertical + horizontal brass/steel wire cage."""
    kit.cyl("BeaconCollar1", r=0.062, depth=0.016, loc=(cx, cy, z_base + 0.008), mat=mats["dark_steel"], verts=20)
    kit.cyl("BeaconCollar2", r=0.052, depth=0.014, loc=(cx, cy, z_base + 0.021), mat=mats["brass"], verts=20)

    # Glowing amber cylinder + hemispherical dome top
    kit.cyl("BeaconBulbCyl", r=0.039, depth=0.066, loc=(cx, cy, z_base + 0.060), mat=mats["amber_beacon"], verts=20)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.039)
    dome = kit.mesh_obj("BeaconBulbDome", bm, mats["amber_beacon"], smooth=True)
    dome.location = (cx, cy, z_base + 0.092)

    # Protective wire cage: 2 horizontal rings + 2 perpendicular vertical arches
    for rz in (z_base + 0.056, z_base + 0.092):
        pts = []
        r_ring = 0.048
        segs = 20
        for s in range(segs + 1):
            a = (2.0 * math.pi * s) / segs
            pts.append((cx + math.cos(a) * r_ring, cy + math.sin(a) * r_ring, rz))
        shared.add_pipe_path(f"BeaconRing_{rz:.2f}", pts, 0.0046, mats["brass"], verts=8)

    for arch_idx, rot_z in enumerate((math.pi * 0.25, math.pi * 0.75)):
        pts = []
        r_arch = 0.049
        n_arc = 14
        ca, sa = math.cos(rot_z), math.sin(rot_z)
        for s in range(n_arc + 1):
            ang = math.pi * (s / n_arc)  # 0 .. pi over dome
            u = math.cos(ang) * r_arch
            z = z_base + 0.092 + math.sin(ang) * (r_arch + 0.006)
            pts.append((cx + ca * u, cy + sa * u, z))
        # Extend straight cage legs down to collar
        pts = [(cx + ca * r_arch, cy + sa * r_arch, z_base + 0.024)] + pts + [
            (cx - ca * r_arch, cy - sa * r_arch, z_base + 0.024)
        ]
        shared.add_pipe_path(f"BeaconArch_{arch_idx}", pts, 0.0052, mats["dark_steel"], verts=8)

    kit.cyl("BeaconFinial", r=0.011, depth=0.010, loc=(cx, cy, z_base + 0.148), mat=mats["dark_steel"], verts=12)

    # Warm amber illumination matching b1_elevator_concept.jpg glow cone
    shared.add_point_light("ElevBeaconPtTop", (cx, cy, z_base + 0.068), color=(1.0, 0.70, 0.24), energy=2.10, radius=0.06)
    shared.add_point_light("ElevBeaconPtDown", (cx, cy, z_base - 0.12), color=(1.0, 0.65, 0.20), energy=2.20, radius=0.10)


def _add_pulley_assembly(name, px, py, z_center, axis_x, cable_target_z, side_sign, mats):
    """Side-mounted grooved pulley sheave in pit moat + twin tangent plumb hoist cables."""
    # Clevis mounting yoke bridging outer platform bumper wall (+-0.252) to sheave (+-0.282)
    z0 = z_center - 0.030
    if axis_x:
        # Left pulley mounted on -X wall (side_sign = -1): bracket along X, axle along X, cables separated along Y
        bx = px - side_sign * 0.014
        kit.box(f"{name}_WallLug", (0.024, 0.056, 0.042), (side_sign * 0.256, py, z_center - 0.008), mat=mats["dark_steel"], bevel=0.003, segs=1)
        kit.box(f"{name}_Arm1", (0.044, 0.011, 0.044), (bx, py - 0.021, z_center - 0.002), mat=mats["dark_steel"], bevel=0.003, segs=1)
        kit.box(f"{name}_Arm2", (0.044, 0.011, 0.044), (bx, py + 0.021, z_center - 0.002), mat=mats["dark_steel"], bevel=0.003, segs=1)
        # 3-piece grooved pulley sheave (2 steel flanges + dark recessed cable groove)
        kit.cyl(f"{name}_FlangeA", r=0.033, depth=0.005, loc=(px, py - 0.009, z_center), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["frame_steel"], verts=20)
        kit.cyl(f"{name}_FlangeB", r=0.033, depth=0.005, loc=(px, py + 0.009, z_center), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["frame_steel"], verts=20)
        kit.cyl(f"{name}_Groove", r=0.025, depth=0.013, loc=(px, py, z_center), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["dark_steel"], verts=20)
        kit.cyl(f"{name}_Axle", r=0.009, depth=0.052, loc=(px, py, z_center), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["light_steel"], verts=10)
        for idx, off in enumerate((-0.025, 0.025)):
            h = cable_target_z - z_center
            kit.cyl(f"{name}_Cable_{idx}", r=0.0048, depth=h, loc=(px, py + off, z_center + h * 0.5), mat=mats["light_steel"], verts=8)
    else:
        # Rear-right pulley mounted on +Y wall (side_sign = +1): bracket along Y, axle along Y, cables separated along X
        by = py - side_sign * 0.014
        kit.box(f"{name}_WallLug", (0.056, 0.024, 0.042), (px, side_sign * 0.256, z_center - 0.008), mat=mats["dark_steel"], bevel=0.003, segs=1)
        kit.box(f"{name}_Arm1", (0.011, 0.044, 0.044), (px - 0.021, by, z_center - 0.002), mat=mats["dark_steel"], bevel=0.003, segs=1)
        kit.box(f"{name}_Arm2", (0.011, 0.044, 0.044), (px + 0.021, by, z_center - 0.002), mat=mats["dark_steel"], bevel=0.003, segs=1)
        kit.cyl(f"{name}_FlangeA", r=0.033, depth=0.005, loc=(px - 0.009, py, z_center), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["frame_steel"], verts=20)
        kit.cyl(f"{name}_FlangeB", r=0.033, depth=0.005, loc=(px + 0.009, py, z_center), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["frame_steel"], verts=20)
        kit.cyl(f"{name}_Groove", r=0.025, depth=0.013, loc=(px, py, z_center), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=20)
        kit.cyl(f"{name}_Axle", r=0.009, depth=0.052, loc=(px, py, z_center), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["light_steel"], verts=10)
        for idx, off in enumerate((-0.025, 0.025)):
            h = cable_target_z - z_center
            kit.cyl(f"{name}_Cable_{idx}", r=0.0048, depth=h, loc=(px + off, py, z_center + h * 0.5), mat=mats["light_steel"], verts=8)


def render_b1_elevator(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 140, 108, 70, 66
    scene = setup_sprite_scene_fn(log_w, log_h, origin_y, samples=112)
    _neutralize_cool_world_and_fill(scene)
    mats = build_elevator_materials("Elev")

    # 1. Step 1: Dark slate outer plinth (0.95 x 0.95, z = 0..0.066)
    kit.box("ElevOuterPlinth", (0.95, 0.95, 0.066), (0.0, 0.0, 0.033), mat=mats["plinth"], bevel=0.011, segs=2)

    # 2. Step 2: Amber safety pit curb (hollow square ring: outer 0.83, inner 0.64, z = 0.066..0.118)
    curb_z0 = 0.066
    curb_h = 0.052
    curb_zc = curb_z0 + curb_h * 0.5
    bar_w = (0.83 - 0.64) * 0.5  # 0.095
    mid_off = (0.83 + 0.64) * 0.25  # 0.3675
    for sign in (-1.0, 1.0):
        kit.box(f"ElevCurbX_{int(sign)}", (0.83, bar_w, curb_h), (0.0, sign * mid_off, curb_zc), mat=mats["amber_curb"], bevel=0.007, segs=2)
        kit.box(f"ElevCurbY_{int(sign)}", (bar_w, 0.64 + 0.012, curb_h), (sign * mid_off, 0.0, curb_zc), mat=mats["amber_curb"], bevel=0.007, segs=2)

    # Dark recessed shaft pit moat inside hollow curb
    kit.box("ElevPitFloor", (0.645, 0.645, 0.020), (0.0, 0.0, 0.064), mat=mats["pit_dark"], bevel=0.002, segs=1)

    # 3. Central Raised Cargo Platform (0.52 x 0.52)
    kit.box("ElevPlatUnder", (0.45, 0.45, 0.052), (0.0, 0.0, 0.090), mat=mats["pit_dark"], bevel=0.004, segs=1)
    kit.box("ElevPlatBumper", (0.52, 0.52, 0.088), (0.0, 0.0, 0.112), mat=mats["amber_curb"], bevel=0.009, segs=2)

    # Brushed steel top bezel frame around diamond checker deck
    bezel_z = 0.162
    for sign in (-1.0, 1.0):
        kit.box(f"ElevBazX_{int(sign)}", (0.52, 0.036, 0.018), (0.0, sign * 0.242, bezel_z), mat=mats["frame_steel"], bevel=0.004, segs=2)
        kit.box(f"ElevBazY_{int(sign)}", (0.036, 0.456, 0.018), (sign * 0.242, 0.0, bezel_z), mat=mats["frame_steel"], bevel=0.004, segs=2)

    # Recessed checker deck plate + 8x8 raised 3D diamond tread lugs
    kit.box("ElevDeckPlate", (0.452, 0.452, 0.014), (0.0, 0.0, 0.158), mat=mats["frame_steel"], bevel=0.002, segs=1)
    step = 0.052
    start = -0.182
    tread_z = 0.167
    for ix in range(8):
        for iy in range(8):
            tx = start + ix * step
            ty = start + iy * step
            ang = math.pi * 0.25 if ((ix + iy) % 2 == 0) else (math.pi * 0.75)
            kit.box(
                f"Tread_{ix}_{iy}",
                (0.028, 0.0085, 0.0065),
                (tx, ty, tread_z),
                rot=(0.0, 0.0, ang),
                mat=mats["light_steel"],
                bevel=0.0018,
                segs=1,
            )

    # 4. 4 Heavy Flanged I-Beam Corner Columns at (+-0.345, +-0.345)
    col_off = 0.345
    col_z0 = curb_z0 + curb_h  # 0.118
    col_z1 = 0.696
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _add_ibem_column(f"ElevCol_{int(sx)}_{int(sy)}", sx * col_off, sy * col_off, col_z0, col_z1, mats)

    # 5. Overhead Rectangular Gantry Frame (z = 0.696 .. 0.764) + 4 Corner Gusset Plates
    beam_z0 = col_z1
    beam_h = 0.066
    span = 0.788
    for sign in (-1.0, 1.0):
        _add_gantry_beam(f"GantryX_{int(sign)}", (0.0, sign * col_off), span, 0.094, beam_h, "x", beam_z0, mats)
        _add_gantry_beam(f"GantryY_{int(sign)}", (sign * col_off, 0.0), span, 0.094, beam_h, "y", beam_z0, mats)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _add_gusset_plate(f"GantryGus_{int(sx)}_{int(sy)}", sx * col_off, sy * col_off, beam_z0 + beam_h, sx, sy, mats)

    # 6. Central Cross-Bridge Girder along X (Upper-Left to Lower-Right) at Y = -0.042
    # Shifted cleanly forward so (+X, +Y) winch bay stays 100% open & unclipped in iso projection
    bridge_y = -0.042
    bridge_z0 = 0.718
    bridge_h = 0.058
    _add_gantry_beam("CrossBridge", (0.0, bridge_y), 0.794, 0.118, bridge_h, "x", bridge_z0, mats)
    # Under-beam guide sheave block for left hoist cables at (-0.282, bridge_y)
    kit.box("CrossGuideL", (0.068, 0.082, 0.024), (-0.278, bridge_y, bridge_z0 - 0.008), mat=mats["dark_steel"], bevel=0.004, segs=1)
    # Bolted end splice plates + flange rivets along central cross-bridge
    for sx in (-1.0, 1.0):
        kit.box(f"CrossEnd_{int(sx)}", (0.088, 0.122, 0.014), (sx * 0.345, bridge_y, bridge_z0 + bridge_h + 0.005), mat=mats["dark_steel"], bevel=0.003, segs=1)
        for sy_r in (-0.036, 0.036):
            kit.cyl(f"CrossEndR_{int(sx)}_{sy_r:.2f}", r=0.007, depth=0.008, loc=(sx * 0.345, bridge_y + sy_r, bridge_z0 + bridge_h + 0.013), mat=mats["light_steel"], verts=8)
    for rx in (-0.21, -0.11, 0.11, 0.21):
        for sy_r in (-0.042, 0.042):
            kit.cyl(f"CrossR_{rx:.2f}_{sy_r:.2f}", r=0.0058, depth=0.007, loc=(rx, bridge_y + sy_r, bridge_z0 + bridge_h + 0.002), mat=mats["light_steel"], verts=8)

    # 7. Caged Amber Beacon on Center of Cross-Bridge
    _add_caged_amber_beacon(-0.005, bridge_y, bridge_z0 + bridge_h, mats)

    # 8. Upper-Right Coiled Hoist Winch Drum & Gearbox (tucked between CrossBridge & GantryX_+1)
    wx = 0.175
    wy0 = bridge_y + 0.056   # +0.014 (flush against CrossBridge rear web)
    wy1 = col_off - 0.045    # +0.300 (flush against GantryX_+1 inner web)
    wy_mid = (wy0 + wy1) * 0.5  # +0.157
    drum_len = wy1 - wy0 - 0.034
    winch_zc = 0.762
    kit.box("WinchMountIn", (0.118, 0.030, 0.102), (wx, wy0 + 0.015, winch_zc - 0.006), mat=mats["dark_steel"], bevel=0.012, segs=2)
    kit.box("WinchMountOut", (0.130, 0.022, 0.116), (wx, wy1 - 0.010, winch_zc), mat=mats["frame_steel"], bevel=0.012, segs=2)
    kit.cyl("WinchDrumCore", r=0.045, depth=drum_len, loc=(wx, wy_mid, winch_zc), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["dark_steel"], verts=24)
    # 12 coiled steel cable turns around drum
    for wi in range(12):
        cy_w = wy0 + 0.032 + wi * ((drum_len - 0.010) / 11.0)
        kit.cyl(f"WinchCoil_{wi}", r=0.051, depth=0.0110, loc=(wx, cy_w, winch_zc), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["light_steel"], verts=24)

    # 9. Dual Side-Mounted Pit-Moat Pulleys & 4 Unbroken Plumb Hoist Cables
    # Left pulley mounted on -X wall directly under CrossGuideL
    _add_pulley_assembly("PulleyL", -0.278, bridge_y, 0.162, axis_x=True, cable_target_z=bridge_z0 - 0.004, side_sign=-1.0, mats=mats)
    # Right pulley mounted on +Y wall directly plumb below rear winch coils (y = +0.268)
    _add_pulley_assembly("PulleyR", wx, 0.268, 0.162, axis_x=False, cable_target_z=winch_zc - 0.016, side_sign=1.0, mats=mats)

    add_shadow_catcher_fn(size=2.4)
    key = "b1_elevator"
    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
