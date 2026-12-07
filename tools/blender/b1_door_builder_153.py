"""High-detail #153 B1 Precast Concrete Partition Wall & Armored Blast Door builder (8 sprites).

Faithful to:
  - share/design/underground/b1_door_concept.jpg
  - share/design/underground/b1_door_wall_concept.jpg
Generates 8 4x RGBA WebP sprites (512x424, logW=128, logH=106, originX=64, originY=62):
  Catalog plinth sprites (with 1x1 concrete slab):
    b1_door_x, b1_door_y, b1_wall_x, b1_wall_y
  In-game B1 grid-edge sprites (transparent underfloor, Z>=0 only):
    b1_edge_door_x, b1_edge_door_y, b1_edge_wall_x, b1_edge_wall_y

Strict semantic color rule (AGENTS.md 3.3):
  - Zero #5EF2FF cyan anywhere; neutral-warm lighting + matte amber stripe & warm amber beacon.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

import miniature_kit as kit
import battery_builder_153 as shared
import b1_elevator_builder_153 as elev_kit


def build_door_materials(prefix="B1D"):
    """Weathered precast concrete, riveted dark gunmetal, hazard stripes & warm amber."""
    mats = {}

    # 1. Precast Concrete Wall Body (#7E8791 .. #9DA6B0 with warm neutral edge highlight)
    m, nb, bsdf = kit.new_material(f"{prefix}_ConcreteBody")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.2, 2.5), 0.30, 0.72), kit.hex_lin("#7C848D"), kit.hex_lin("#9BA3AC"))
    stain = nb.mr(nb.noise(co, 4.8, 2.0), 0.64, 0.78, 0.0, 0.35)
    base = nb.mix(stain, base, kit.hex_lin("#596067"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.40)
    base = nb.mix(edge, base, kit.hex_lin("#C4CBD2"), "SCREEN")
    ao = nb.ao(0.15, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.52, 0.0), base, kit.hex_lin("#23272B"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.80)
    nb.links.new(nb.bump(nb.noise(co, 12.0, 2.0), 0.08, 0.006), bsdf.inputs["Normal"])
    mats["conc_body"] = m

    # 2. Darker Concrete Plinth & Base Rim (#4A525B .. #606972)
    m, nb, bsdf = kit.new_material(f"{prefix}_ConcretePlinth")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.4, 2.2), 0.30, 0.70), kit.hex_lin("#484F57"), kit.hex_lin("#5F6770"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.36)
    base = nb.mix(edge, base, kit.hex_lin("#8B939C"), "SCREEN")
    ao = nb.ao(0.14, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.54, 0.0), base, kit.hex_lin("#191C20"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.84)
    mats["conc_plinth"] = m

    # 3. Form-Tie Hole Dark Steel Liner (#1E2329)
    m, nb, bsdf = kit.new_material(f"{prefix}_TieHole")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#22262B"))
    kit.bsdf_set(bsdf, "Roughness", 0.65)
    kit.bsdf_set(bsdf, "Metallic", 0.45)
    mats["tie_hole"] = m

    # 4. Armored Steel Frame & Door Leaves (#2E343B .. #485058)
    m, nb, bsdf = kit.new_material(f"{prefix}_DoorSteel")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.2), 0.30, 0.72), kit.hex_lin("#30363D"), kit.hex_lin("#4B525A"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.59, 0.0, 0.44)
    base = nb.mix(edge, base, kit.hex_lin("#8A929A"), "SCREEN")
    ao = nb.ao(0.15, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.54, 0.0), base, kit.hex_lin("#121518"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.45)
    kit.bsdf_set(bsdf, "Metallic", 0.66)
    mats["door_steel"] = m

    # 5. Dark Jamb / Cornice Frame Steel (#22272C .. #353C44)
    m, nb, bsdf = kit.new_material(f"{prefix}_FrameDark")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.32, 0.70), kit.hex_lin("#23282E"), kit.hex_lin("#383F47"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.59, 0.0, 0.42)
    base = nb.mix(edge, base, kit.hex_lin("#7C848D"), "SCREEN")
    ao = nb.ao(0.14, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.55, 0.0), base, kit.hex_lin("#0F1215"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.42)
    kit.bsdf_set(bsdf, "Metallic", 0.72)
    mats["frame_dark"] = m

    # 6. Light Brushed Hardware (Rivets, beacon cage rings)
    m, nb, bsdf = kit.new_material(f"{prefix}_Rivet")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.4, 2.0), 0.30, 0.70), kit.hex_lin("#70777F"), kit.hex_lin("#949BA3"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.36)
    kit.bsdf_set(bsdf, "Metallic", 0.78)
    mats["rivet"] = m

    # 7. Matte Amber-Orange Blast Door Stripe (#B86E1D .. #DC8C28)
    m, nb, bsdf = kit.new_material(f"{prefix}_AmberStripe")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.2, 2.0), 0.30, 0.70), kit.hex_lin("#B56C1C"), kit.hex_lin("#DD8D2A"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.32)
    base = nb.mix(edge, base, kit.hex_lin("#F2AF56"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.56)
    kit.bsdf_set(bsdf, "Metallic", 0.14)
    mats["amber_stripe"] = m

    # 8. Diagonal Yellow-Black Hazard Lintel Stripes
    m, nb, bsdf = kit.new_material(f"{prefix}_Hazard")
    co = nb.coord("Object")
    x, y, z = nb.sep(co)
    diag = nb.math("ADD", nb.math("ADD", x, y), z)
    phase = nb.math("FRACT", nb.math("MULTIPLY", diag, 13.5))
    stripe = nb.mr(phase, 0.48, 0.52, 0.0, 1.0)
    col = nb.mix(stripe, kit.hex_lin("#1D2024"), kit.hex_lin("#DF9E28"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.54)
    mats["hazard"] = m

    # 9. Brass Beacon Collar & Warm Amber Emission
    m, nb, bsdf = kit.new_material(f"{prefix}_Brass")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#B4843A"))
    kit.bsdf_set(bsdf, "Roughness", 0.36)
    kit.bsdf_set(bsdf, "Metallic", 0.80)
    mats["brass"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_AmberBeacon")
    col = kit.hex_lin("#FFBE42")
    nb._in(bsdf.inputs["Base Color"], col)
    kit.bsdf_set(bsdf, "Roughness", 0.16)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), col)
    kit.bsdf_set(bsdf, "Emission Strength", 5.2)
    mats["amber_beacon"] = m

    return mats


def _track_objects(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def _add_precast_wall_segment(name, x0, x1, mats, parent):
    """Precast concrete barrier segment (plinth + upper chamfered wall + 4 form-tie holes)."""
    length = x1 - x0
    cx = (x0 + x1) * 0.5
    created = []

    def _build():
        kit.box(f"{name}_Plinth", (length, 0.136, 0.068), (cx, 0.0, 0.034), mat=mats["conc_plinth"], bevel=0.007, segs=2)
        kit.box(f"{name}_Body", (length - 0.004, 0.106, 0.220), (cx, 0.0, 0.068 + 0.110), mat=mats["conc_body"], bevel=0.015, segs=2)
        if length >= 0.18:
            hx_in = min(length * 0.34, length * 0.5 - 0.042)
            for sx in (-1.0, 1.0):
                for hz in (0.112, 0.232):
                    kit.cyl(
                        f"{name}_Tie_{sx:.0f}_{hz:.2f}",
                        r=0.011,
                        depth=0.112,
                        loc=(cx + sx * hx_in, 0.0, hz),
                        rot=(math.pi * 0.5, 0.0, 0.0),
                        mat=mats["tie_hole"],
                        verts=12,
                    )

    objs = _track_objects(_build)
    for o in objs:
        o.parent = parent
    created.extend(objs)
    return created


def _make_stepped_door_leaf(name, side, half_w, z0, z1, depth, step_dx, z_step0, z_step1, mat):
    """Extruded armored blast door leaf with stepped interlocking center seam."""
    bm = bmesh.new()
    gap = 0.0035
    if side == "L":
        pts_xz = [
            (-half_w, z0),
            (-step_dx - gap, z0),
            (-step_dx - gap, z_step0),
            (step_dx - gap, z_step1),
            (step_dx - gap, z1),
            (-half_w, z1),
        ]
    else:
        pts_xz = [
            (-step_dx + gap, z0),
            (half_w, z0),
            (half_w, z1),
            (step_dx + gap, z1),
            (step_dx + gap, z_step1),
            (-step_dx + gap, z_step0),
        ]
    hy = depth * 0.5
    front = [bm.verts.new((px, -hy, pz)) for (px, pz) in pts_xz]
    back = [bm.verts.new((px, hy, pz)) for (px, pz) in pts_xz]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([front[i], back[i], back[j], front[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = kit.mesh_obj(name, bm, mat)
    kit.add_bevel(obj, 0.004, 1, 35.0)
    return obj


def _build_door_assembly(mats, parent):
    """Builds wing walls + riveted steel jambs, stepped blast leaves, hazard lintel & beacon."""

    def _build():
        # Left & Right precast concrete wing walls
        _add_precast_wall_segment("DoorWingL", -0.495, -0.295, mats, parent)
        _add_precast_wall_segment("DoorWingR", 0.295, 0.495, mats, parent)

        # Beveled threshold steel ramp sill
        kit.box("DoorSill", (0.556, 0.275, 0.030), (0.0, 0.0, 0.015), mat=mats["frame_dark"], bevel=0.005, segs=2, taper_top=(0.97, 0.72))

        # Left & Right riveted steel jamb pillars (z = 0.000 .. 0.404)
        for sx in (-1.0, 1.0):
            jx = sx * 0.264
            kit.box(f"DoorJamb_{sx:.0f}", (0.064, 0.154, 0.404), (jx, 0.0, 0.202), mat=mats["frame_dark"], bevel=0.006, segs=2)
            for rz in (0.056, 0.136, 0.216, 0.296, 0.370):
                kit.cyl(
                    f"JambRiv_{sx:.0f}_{rz:.2f}",
                    r=0.0085,
                    depth=0.162,
                    loc=(jx, 0.0, rz),
                    rot=(math.pi * 0.5, 0.0, 0.0),
                    mat=mats["rivet"],
                    verts=8,
                )
            for sy in (-0.048, 0.048):
                kit.cyl(
                    f"JambSideBolt_{sx:.0f}_{sy:.2f}",
                    r=0.007,
                    depth=0.014,
                    loc=(jx + sx * 0.033, sy, 0.345),
                    rot=(0.0, math.pi * 0.5, 0.0),
                    mat=mats["rivet"],
                    verts=8,
                )

        # Twin interlocking armored blast door leaves
        _make_stepped_door_leaf("DoorLeafL", "L", 0.232, 0.028, 0.400, 0.076, 0.014, 0.192, 0.228, mats["door_steel"])
        _make_stepped_door_leaf("DoorLeafR", "R", 0.232, 0.028, 0.400, 0.076, 0.014, 0.192, 0.228, mats["door_steel"])

        # Bold amber warning stripe across both door leaves (split at center seam)
        kit.box("DoorStripeL", (0.216, 0.084, 0.050), (-0.122, 0.0, 0.210), mat=mats["amber_stripe"], bevel=0.003, segs=1)
        kit.box("DoorStripeR", (0.216, 0.084, 0.050), (0.122, 0.0, 0.210), mat=mats["amber_stripe"], bevel=0.003, segs=1)

        # Diagonal yellow-black hazard stripe lintel bar
        kit.box("DoorHazardLintel", (0.592, 0.156, 0.036), (0.0, 0.0, 0.420), mat=mats["hazard"], bevel=0.003, segs=1)

        # Overhanging riveted steel cornice header cap
        kit.box("DoorCornice", (0.636, 0.200, 0.038), (0.0, 0.0, 0.455), mat=mats["frame_dark"], bevel=0.006, segs=2)
        for rx in (-0.272, 0.272):
            for ry in (-0.052, 0.052):
                kit.cyl(f"CorniceRiv_{rx:.2f}_{ry:.2f}", r=0.0075, depth=0.010, loc=(rx, ry, 0.476), mat=mats["rivet"], verts=8)

        # Caged warm-amber warning beacon centered on top cornice
        bx, by, bz = 0.0, 0.0, 0.474
        kit.cyl("DoorBcnCol1", r=0.048, depth=0.014, loc=(bx, by, bz + 0.007), mat=mats["frame_dark"], verts=18)
        kit.cyl("DoorBcnCol2", r=0.040, depth=0.012, loc=(bx, by, bz + 0.018), mat=mats["brass"], verts=18)
        kit.cyl("DoorBcnCyl", r=0.030, depth=0.052, loc=(bx, by, bz + 0.048), mat=mats["amber_beacon"], verts=18)
        bm_d = bmesh.new()
        bmesh.ops.create_uvsphere(bm_d, u_segments=18, v_segments=10, radius=0.030)
        dome = kit.mesh_obj("DoorBcnDome", bm_d, mats["amber_beacon"], smooth=True)
        dome.location = (bx, by, bz + 0.072)

        for rz in (bz + 0.044, bz + 0.072):
            pts = [(bx + math.cos(2.0 * math.pi * s / 18) * 0.038, by + math.sin(2.0 * math.pi * s / 18) * 0.038, rz) for s in range(19)]
            shared.add_pipe_path(f"DoorBcnRing_{rz:.3f}", pts, 0.0038, mats["brass"], verts=8)

        for arch_idx, rot_z in enumerate((math.pi * 0.25, math.pi * 0.75)):
            ca, sa = math.cos(rot_z), math.sin(rot_z)
            r_a = 0.038
            pts = [(bx + ca * r_a, by + sa * r_a, bz + 0.020)]
            for s in range(13):
                ang = math.pi * (s / 12)
                u = math.cos(ang) * r_a
                z = bz + 0.072 + math.sin(ang) * (r_a + 0.005)
                pts.append((bx + ca * u, by + sa * u, z))
            pts.append((bx - ca * r_a, by - sa * r_a, bz + 0.020))
            shared.add_pipe_path(f"DoorBcnArch_{arch_idx}", pts, 0.0042, mats["frame_dark"], verts=8)

        shared.add_point_light("DoorBcnPtTop", (0.0, 0.0, bz + 0.056), color=(1.0, 0.68, 0.22), energy=1.35, radius=0.05)
        shared.add_point_light("DoorBcnPtFront", (0.0, -0.14, 0.36), color=(1.0, 0.65, 0.20), energy=0.95, radius=0.08)
        shared.add_point_light("DoorBcnPtBack", (0.0, 0.14, 0.36), color=(1.0, 0.65, 0.20), energy=0.65, radius=0.08)

    objs = _track_objects(_build)
    for o in objs:
        o.parent = parent
    return objs


def render_b1_doors_and_walls(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 128, 106, 64, 62
    scene = setup_sprite_scene_fn(log_w, log_h, origin_y, samples=112)
    elev_kit._neutralize_cool_world_and_fill(scene)
    mats = build_door_materials("B1D")

    sc = add_shadow_catcher_fn(size=2.4)

    # 1x1 Two-layer concrete floor plinth (z = -0.056 .. 0.000) for catalog cards only
    plinth_objs = _track_objects(lambda: (
        kit.box("B1DoorSlabBot", (1.01, 1.01, 0.036), (0.0, 0.0, -0.038), mat=mats["conc_plinth"], bevel=0.008, segs=2),
        kit.box("B1DoorSlabTop", (1.01, 1.01, 0.022), (0.0, 0.0, -0.011), mat=mats["conc_body"], bevel=0.006, segs=2),
    ))

    pivot = bpy.data.objects.new("B1DoorPivot", None)
    scene.collection.objects.link(pivot)

    wall_objs = []
    wall_objs.extend(_add_precast_wall_segment("WallSegL", -0.495, -0.005, mats, pivot))
    wall_objs.extend(_add_precast_wall_segment("WallSegR", 0.005, 0.495, mats, pivot))

    door_objs = _build_door_assembly(mats, pivot)

    def _set_vis(objs, visible):
        for o in objs:
            o.hide_render = not visible

    variants = (
        ("b1_door_x", True, True, 0.0),
        ("b1_door_y", True, True, math.pi * 0.5),
        ("b1_wall_x", False, True, 0.0),
        ("b1_wall_y", False, True, math.pi * 0.5),
        ("b1_edge_door_x", True, False, 0.0),
        ("b1_edge_door_y", True, False, math.pi * 0.5),
        ("b1_edge_wall_x", False, False, 0.0),
        ("b1_edge_wall_y", False, False, math.pi * 0.5),
    )

    out = {}
    for key, is_door, show_plinth, rot_z in variants:
        _set_vis(door_objs, is_door)
        _set_vis(wall_objs, not is_door)
        _set_vis(plinth_objs, show_plinth)
        sc.location.z = -0.056 if show_plinth else 0.0
        pivot.rotation_euler = (0.0, 0.0, rot_z)
        bpy.context.view_layer.update()
        out_path = os.path.join(out_dir, f"{key}.webp")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        out[key] = {
            "src": asset_rel + f"{key}.webp",
            "logW": log_w,
            "logH": log_h,
            "originX": origin_x,
            "originY": origin_y,
        }

    return out
