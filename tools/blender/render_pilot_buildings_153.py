"""#153 pilot step 2: pre-render miniature sandbag walls + Vulcan & MLRS turrets.

Usage (cwd = worktree root so Cycles caches stay local and can be cleaned):
  Set-Location .worktrees/exp-blender-miniature
  blender --background --python tools/blender/render_pilot_buildings_153.py

Generates:
  assets/miniature/pilot153/buildings/wall_m0..15.webp
  assets/miniature/pilot153/buildings/vulcan_d0..7.webp
  assets/miniature/pilot153/buildings/missile_d0..7.webp
  js/miniature-pilot-buildings.js
"""

import bpy
import bmesh
import json
import math
import os
import random
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import miniature_kit as kit  # noqa: E402
from mathutils import Vector  # noqa: E402

REPO = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO, "assets", "miniature", "pilot153", "buildings")
JS_OUT = os.path.join(REPO, "js", "miniature-pilot-buildings.js")
ASSET_REL = "assets/miniature/pilot153/buildings/"
SPRITE_SCALE = 4  # 4x supersampled WebP RGBA (crisp at maxZoom 2.50 + HiDPI)


def setup_sprite_scene(log_w, log_h, origin_y, samples=96):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit.reset_material_cache()
    scene = bpy.context.scene
    kit.setup_render(scene, samples=samples)
    kit.setup_lights(scene)
    kit.set_output(scene, fmt="WEBP", quality=92, rgba=True)

    scene.render.resolution_x = int(log_w * SPRITE_SCALE)
    scene.render.resolution_y = int(log_h * SPRITE_SCALE)
    scene.render.resolution_percentage = 100

    cam_data = bpy.data.cameras.new("IsoCam")
    cam_data.type = "ORTHO"
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.ortho_scale = (log_w / kit.TILE_W) * kit.SQRT2
    cam_data.clip_start = 0.5
    cam_data.clip_end = 200.0
    cam = bpy.data.objects.new("IsoCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    z_look = (origin_y - log_h * 0.5) / kit.Z_PX_PER_UNIT
    dist = 40.0
    cam.location = (dist * 0.6123724357, -dist * 0.6123724357, z_look + dist * 0.5)
    cam.rotation_euler = (math.radians(60.0), 0.0, math.radians(45.0))
    return scene


def add_shadow_catcher(size=2.6):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0.0, 0.0, 0.0))
    sc = bpy.context.active_object
    sc.is_shadow_catcher = True
    return sc


def build_building_materials():
    """Painted-model building materials matching miniature_kit.py AgX Base Contrast look-dev."""
    mats = {}

    # 1. Warm Burlap Canvas Sandbags
    m_bag, nb, bsdf = kit.new_material("B_Sandbag")
    co = nb.coord("Object")
    r = nb.objrand()
    base = nb.mix(nb.mr(nb.noise(co, 2.2, 2.0), 0.32, 0.68), kit.hex_lin("#857458"), kit.hex_lin("#A49272"))
    base = nb.hsv(base, 0.5, 0.96, nb.mr(r, 0.0, 1.0, 0.92, 1.07))
    ao = nb.ao(0.14, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.52, 0.0), base, kit.hex_lin("#4B3F2E"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.90)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.25)
    weave = nb.math("ADD", nb.noise(nb.vmath("MULTIPLY", co, (28.0, 4.0, 4.0)), 1.0),
                    nb.noise(nb.vmath("MULTIPLY", co, (4.0, 28.0, 4.0)), 1.0))
    nb.links.new(nb.bump(weave, 0.28, 0.008), bsdf.inputs["Normal"])
    mats["sandbag"] = m_bag

    # 2. Weathered HESCO Concrete Wall Block
    m_conc, nb, bsdf = kit.new_material("B_HescoConcrete")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 1.5, 2.5), 0.35, 0.68), kit.hex_lin("#5A564F"), kit.hex_lin("#746F66"))
    pt = nb.mr(nb.geom("Pointiness"), 0.525, 0.61, 0.0, 0.32)
    base = nb.mix(pt, base, kit.hex_lin("#989288"), "SCREEN")
    ao = nb.ao(0.16, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.55, 0.0), base, (0.04, 0.04, 0.04, 1.0))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.86)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.32)
    nb.links.new(nb.bump(nb.noise(co, 10.0, 2.0), 0.14, 0.01), bsdf.inputs["Normal"])
    mats["hesco"] = m_conc

    # 3. Cast Military Olive Armor (Vulcan / MLRS housings)
    m_olive, nb, bsdf = kit.new_material("B_ArmorOlive")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 1.8, 2.0), 0.32, 0.70), kit.hex_lin("#454F3B"), kit.hex_lin("#5E6A50"))
    edge = nb.mr(nb.geom("Pointiness"), 0.52, 0.60, 0.0, 0.38)
    base = nb.mix(edge, base, kit.hex_lin("#87917A"), "SCREEN")
    ao = nb.ao(0.14, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.50, 0.0), base, (0.03, 0.03, 0.03, 1.0))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.56)
    kit.bsdf_set(bsdf, "Metallic", 0.20)
    nb.links.new(nb.bump(nb.noise(co, 14.0, 2.0), 0.08, 0.008), bsdf.inputs["Normal"])
    mats["olive"] = m_olive

    # 4. Dark Oiled Gunmetal (barrels, pods, lenses)
    m_gun, nb, bsdf = kit.new_material("B_Gunmetal")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.35, 0.68), kit.hex_lin("#1D2127"), kit.hex_lin("#2B3037"))
    edge = nb.mr(nb.geom("Pointiness"), 0.52, 0.60, 0.0, 0.45)
    base = nb.mix(edge, base, kit.hex_lin("#747D88"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.36)
    kit.bsdf_set(bsdf, "Metallic", 0.78)
    mats["gunmetal"] = m_gun

    # 5. Structural Dark Steel Frame
    m_steel, nb, bsdf = kit.new_material("B_SteelFrame")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.2, 2.0), 0.35, 0.68), kit.hex_lin("#2E343C"), kit.hex_lin("#444B54"))
    edge = nb.mr(nb.geom("Pointiness"), 0.52, 0.60, 0.0, 0.38)
    base = nb.mix(edge, base, kit.hex_lin("#7A8490"), "SCREEN")
    ao = nb.ao(0.14, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.45, 0.0), base, (0.03, 0.03, 0.03, 1.0))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.48)
    kit.bsdf_set(bsdf, "Metallic", 0.55)
    mats["steel"] = m_steel

    # 6. Powered Cyan Accent (#5EF2FF - strictly powered equipment)
    m_cyan, nb, bsdf = kit.new_material("B_CyanGlow")
    cyan = kit.hex_lin("#5EF2FF")
    nb._in(bsdf.inputs["Base Color"], cyan)
    kit.bsdf_set(bsdf, "Roughness", 0.25)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), cyan)
    kit.bsdf_set(bsdf, "Emission Strength", 3.2)
    mats["cyan"] = m_cyan

    # 7. Warm Tactical Amber Glow (#F59E0B - HQ command slits / beacon, non-cyan)
    m_amber, nb, bsdf = kit.new_material("B_AmberGlow")
    amber = kit.hex_lin("#F59E0B")
    nb._in(bsdf.inputs["Base Color"], amber)
    kit.bsdf_set(bsdf, "Roughness", 0.25)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), amber)
    kit.bsdf_set(bsdf, "Emission Strength", 2.4)
    mats["amber"] = m_amber

    # 8. Matte Hazard Warning Paint (#C88A26 - non-emissive trim)
    m_haz, nb, bsdf = kit.new_material("B_HazardPaint")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.35, 0.65), kit.hex_lin("#AE741D"), kit.hex_lin("#D89B34"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.62)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.30)
    mats["hazard"] = m_haz

    # 9. Photovoltaic Solar Cell (#172B47 deep navy glass + subtle grid)
    m_sol, nb, bsdf = kit.new_material("B_SolarCell")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.5, 2.0), 0.3, 0.7), kit.hex_lin("#12223A"), kit.hex_lin("#1E385C"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.22)
    kit.bsdf_set(bsdf, "Metallic", 0.35)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.65)
    grid_b = nb.math("ADD", nb.noise(nb.vmath("MULTIPLY", co, (32.0, 2.0, 2.0)), 1.0),
                     nb.noise(nb.vmath("MULTIPLY", co, (2.0, 32.0, 2.0)), 1.0))
    nb.links.new(nb.bump(grid_b, 0.08, 0.005), bsdf.inputs["Normal"])
    mats["solar_cell"] = m_sol

    # 10. Weathered Bronze-Copper (#B86B3B - EMP transformer windings)
    m_cop, nb, bsdf = kit.new_material("B_CopperCoil")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.2, 2.0), 0.35, 0.68), kit.hex_lin("#9A552D"), kit.hex_lin("#CE7D4A"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.38)
    kit.bsdf_set(bsdf, "Metallic", 0.85)
    mats["copper"] = m_cop

    # 11. Matte Off-White Painted Steel (#BFC6CE - Wind turbine & Field lab)
    m_wh, nb, bsdf = kit.new_material("B_WhitePaint")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.0, 2.0), 0.32, 0.68), kit.hex_lin("#A7AFB8"), kit.hex_lin("#CFD5DC"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.58)
    kit.bsdf_set(bsdf, "Metallic", 0.22)
    mats["white_paint"] = m_wh

    # 12. Muted Crate Timber (#7E6245 - Pallets & Patio deck)
    m_wd, nb, bsdf = kit.new_material("B_WoodCrate")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.6, 2.0), 0.32, 0.68), kit.hex_lin("#624B34"), kit.hex_lin("#917252"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.84)
    mats["wood"] = m_wd

    # 13. Medical / Repair Nano Green (#4ADE80 - Repair Bay)
    m_heal, nb, bsdf = kit.new_material("B_HealGreen")
    hg = kit.hex_lin("#4ADE80")
    nb._in(bsdf.inputs["Base Color"], hg)
    kit.bsdf_set(bsdf, "Roughness", 0.30)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), hg)
    kit.bsdf_set(bsdf, "Emission Strength", 2.4)
    mats["heal_green"] = m_heal

    # 14. Research Bio/Tech Violet (#A855F7 - Research Lab)
    m_rp, nb, bsdf = kit.new_material("B_RpPurple")
    rp = kit.hex_lin("#A855F7")
    nb._in(bsdf.inputs["Base Color"], rp)
    kit.bsdf_set(bsdf, "Roughness", 0.30)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), rp)
    kit.bsdf_set(bsdf, "Emission Strength", 2.2)
    mats["rp_purple"] = m_rp

    # 15. Neon Arcade Magenta (#FF4D8D - Arcade Cabinet)
    m_np, nb, bsdf = kit.new_material("B_NeonPink")
    npk = kit.hex_lin("#FF4D8D")
    nb._in(bsdf.inputs["Base Color"], npk)
    kit.bsdf_set(bsdf, "Roughness", 0.28)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), npk)
    kit.bsdf_set(bsdf, "Emission Strength", 2.8)
    mats["neon_pink"] = m_np

    # 16. Muted Olive-Moss Foliage (#4E613E - Urban Planter)
    m_fol, nb, bsdf = kit.new_material("B_Foliage")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 5.0, 2.0), 0.30, 0.70), kit.hex_lin("#3B4B2F"), kit.hex_lin("#5F754B"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.90)
    mats["foliage"] = m_fol

    # 17. Weathered Bronze-Gold (#D99B2B - Boss Trophy Monument)
    m_gld, nb, bsdf = kit.new_material("B_GoldMetal")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.32, 0.68), kit.hex_lin("#B57C1B"), kit.hex_lin("#E8AE3E"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.34)
    kit.bsdf_set(bsdf, "Metallic", 0.88)
    mats["gold_metal"] = m_gld

    # 18. Dark Composite Alloy Armor (#232A34..#384352 - Lv3 Fortified Walls & Gates)
    m_al, nb, bsdf = kit.new_material("B_AlloyDark")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.4, 2.0), 0.32, 0.68), kit.hex_lin("#232A34"), kit.hex_lin("#384352"))
    edge = nb.mr(nb.geom("Pointiness"), 0.52, 0.60, 0.0, 0.42)
    base = nb.mix(edge, base, kit.hex_lin("#7F8C9B"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.48, 0.0), base, (0.02, 0.02, 0.02, 1.0))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.40)
    kit.bsdf_set(bsdf, "Metallic", 0.72)
    mats["alloy_dark"] = m_al

    # 19. Tactical LvMAX Trim (#FF9F43 amber-orange, non-cyan!)
    m_mt, nb, bsdf = kit.new_material("B_MaxTrim")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.32, 0.68), kit.hex_lin("#D98126"), kit.hex_lin("#FF9F43"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.45)
    kit.bsdf_set(bsdf, "Metallic", 0.30)
    mats["max_trim"] = m_mt

    return mats


def create_sandbag(name, size_xyz, loc, rot_euler, mat, seed):
    """Creates a plump miniature burlap sandbag pillow with soft middle pinch & beveled silhouette."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)

    sx, sy, sz = size_xyz
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Soft pillow rounding + slight top dome & flat underside
        r_xz = math.hypot(x * 2.0, y * 2.0)
        dome = max(0.70, 1.0 - 0.16 * (r_xz ** 1.4))
        pinch = 1.0 - 0.08 * math.cos(x * math.pi * 2.0)
        v.co.x = x * sx
        v.co.y = y * sy * pinch
        if z > 0:
            v.co.z = z * sz * dome
        else:
            v.co.z = z * sz * 0.85

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = kit.mesh_obj(name, bm, mat, smooth=True)
    obj.location = loc
    obj.rotation_euler = (
        rot_euler[0] + rng.uniform(-0.04, 0.04),
        rot_euler[1] + rng.uniform(-0.04, 0.04),
        rot_euler[2] + rng.uniform(-0.05, 0.05),
    )
    return obj


def add_wall_arm(axis_dir, mats, seed_base):
    """Builds one wall wing extending from center pier to +-0.506 with concrete body, steel ribs & stacked sandbags."""
    is_x = axis_dir in ("E", "W")
    sign = 1.0 if axis_dir in ("E", "N") else -1.0

    # Reinforced concrete/HESCO wall segment (extends slightly past +-0.5 so connected edges weld with 0 gap)
    arm_len = 0.34
    cx = sign * 0.338 if is_x else 0.0
    cy = 0.0 if is_x else sign * 0.338
    sx = arm_len if is_x else 0.37
    sy = 0.37 if is_x else arm_len
    kit.box(f"WallArm_{axis_dir}", (sx, sy, 0.31), (cx, cy, 0.155), mat=mats["hesco"], bevel=0.016, segs=2)

    # Dark steel base anchor footing
    fx = arm_len + 0.01 if is_x else 0.42
    fy = 0.42 if is_x else arm_len + 0.01
    kit.box(f"WallFoot_{axis_dir}", (fx, fy, 0.055), (cx, cy, 0.028), mat=mats["steel"], bevel=0.008, segs=2)

    # Structural steel vertical cage rib frames along wing sides
    rib_x = sign * 0.33 if is_x else 0.0
    rib_y = 0.0 if is_x else sign * 0.33
    for side_off in (-0.188, 0.188):
        rx = rib_x if is_x else side_off
        ry = side_off if is_x else rib_y
        kit.box(
            f"WallRib_{axis_dir}_{side_off:.2f}",
            (0.036, 0.036, 0.30),
            (rx, ry, 0.155),
            mat=mats["steel"],
            bevel=0.004,
            segs=1,
        )

    # Plump sandbags crowning the wall wing (2 tiers along parapet)
    for row_z, n_rows in ((0.335, 2),):
        for off_perp in (-0.095, 0.095):
            for idx in range(2):
                u = sign * (0.24 + idx * 0.175)
                bx = u if is_x else off_perp
                by = off_perp if is_x else u
                rot_z = 0.0 if is_x else math.pi * 0.5
                create_sandbag(
                    f"BagArm_{axis_dir}_{idx}_{off_perp:.2f}",
                    (0.175, 0.145, 0.072),
                    (bx, by, row_z),
                    (0.0, 0.0, rot_z),
                    mats["sandbag"],
                    seed_base + idx * 17 + int(abs(off_perp) * 100),
                )


def render_wall_mask(mask):
    log_w, log_h, origin_x, origin_y = 112, 112, 56, 68
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    # Central reinforced corner/junction pier
    kit.box("WallCenterPier", (0.44, 0.44, 0.33), (0.0, 0.0, 0.165), mat=mats["hesco"], bevel=0.020, segs=2)
    kit.box("WallCenterFoot", (0.50, 0.50, 0.060), (0.0, 0.0, 0.030), mat=mats["steel"], bevel=0.010, segs=2)

    # Top steel parapet cap plate on center pier
    kit.box("WallCenterCap", (0.46, 0.46, 0.025), (0.0, 0.0, 0.325), mat=mats["steel"], bevel=0.006, segs=2)

    # Connected wings matching getWallConnectMask: N=1(+Y), E=2(+X), S=4(-Y), W=8(-X)
    if mask & 1:
        add_wall_arm("N", mats, 100 + mask)
    if mask & 2:
        add_wall_arm("E", mats, 200 + mask)
    if mask & 4:
        add_wall_arm("S", mats, 300 + mask)
    if mask & 8:
        add_wall_arm("W", mats, 400 + mask)

    # Top sandbag crown over center pier (staggered 2x2 double stack for unmistakable silhouette)
    rng_seed = 500 + mask * 19
    for ix, ox in enumerate((-0.098, 0.098)):
        for iy, oy in enumerate((-0.098, 0.098)):
            create_sandbag(
                f"BagTop1_{ix}_{iy}",
                (0.185, 0.155, 0.078),
                (ox, oy, 0.360),
                (0.0, 0.0, 0.0 if (mask & 10) else math.pi * 0.5),
                mats["sandbag"],
                rng_seed + ix * 7 + iy * 13,
            )
    # Upper cap sandbag layer
    for k, (ox, oy) in enumerate(((-0.085, 0.0), (0.085, 0.0)) if not ((mask & 5) and not (mask & 10)) else ((0.0, -0.085), (0.0, 0.085))):
        create_sandbag(
            f"BagTop2_{k}",
            (0.180, 0.165, 0.072),
            (ox, oy, 0.415),
            (0.0, 0.0, math.pi * 0.5 if not ((mask & 5) and not (mask & 10)) else 0.0),
            mats["sandbag"],
            rng_seed + 40 + k * 11,
        )

    add_shadow_catcher(size=2.4)
    key = f"wall_m{mask}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def make_parented(obj, pivot):
    obj.parent = pivot
    return obj


def render_vulcan_dir(d_idx):
    log_w, log_h, origin_x, origin_y = 124, 128, 62, 82
    scene = setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    # Fixed octagonal armored pedestal base
    kit.cyl("VulcanBaseBottom", r=0.38, r2=0.33, depth=0.09, loc=(0.0, 0.0, 0.045), mat=mats["steel"], verts=8, smooth=False)
    kit.cyl("VulcanBaseCollar", r=0.30, r2=0.27, depth=0.065, loc=(0.0, 0.0, 0.120), mat=mats["steel"], verts=16, smooth=True)
    kit.cyl("VulcanPowerRing", r=0.288, r2=0.288, depth=0.016, loc=(0.0, 0.0, 0.146), mat=mats["cyan"], verts=24, smooth=True)
    kit.cyl("VulcanTurntableDeck", r=0.268, r2=0.258, depth=0.026, loc=(0.0, 0.0, 0.162), mat=mats["gunmetal"], verts=24, smooth=True)
    # 4 corner armor gussets around pedestal
    for k in range(4):
        ang = (k + 0.5) * (math.pi * 0.5)
        kit.box(
            f"VulcanGusset_{k}",
            (0.11, 0.06, 0.08),
            (math.cos(ang) * 0.29, math.sin(ang) * 0.29, 0.055),
            rot=(0.0, 0.0, ang),
            mat=mats["gunmetal"],
            bevel=0.008,
            segs=2,
        )

    # Rotating turret pivot (+X forward, +Y left, +Z up; rot_z = -aimAngle)
    pivot = bpy.data.objects.new("VulcanPivot", None)
    scene.collection.objects.link(pivot)

    make_parented(kit.box("TurretHull", (0.40, 0.34, 0.19), (-0.02, 0.0, 0.275), mat=mats["olive"], bevel=0.032, segs=3, taper_top=(0.86, 0.84)), pivot)
    make_parented(kit.box("TurretAmmoBox", (0.14, 0.26, 0.13), (-0.23, 0.0, 0.27), mat=mats["steel"], bevel=0.014, segs=2), pivot)
    # Recessed side glowing cyan power cell (inspired by owner image 2)
    for side in (-1.0, 1.0):
        make_parented(kit.box(f"CellFrame_{side}", (0.13, 0.04, 0.11), (-0.02, side * 0.168, 0.265), mat=mats["steel"], bevel=0.006, segs=2), pivot)
        make_parented(kit.box(f"CellCore_{side}", (0.09, 0.022, 0.075), (-0.02, side * 0.182, 0.265), mat=mats["cyan"], bevel=0.004, segs=1), pivot)

    # Twin top optical sensor pod + cupola dome
    make_parented(kit.cyl("OpticMount", r=0.075, r2=0.068, depth=0.055, loc=(-0.06, 0.04, 0.39), mat=mats["steel"], verts=14), pivot)
    make_parented(kit.box("SensorPod", (0.16, 0.11, 0.065), (0.03, -0.05, 0.40), mat=mats["gunmetal"], bevel=0.010, segs=2), pivot)
    make_parented(kit.cyl("SensorLens", r=0.022, depth=0.02, loc=(0.115, -0.05, 0.40), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan"], verts=12), pivot)

    # 6-barrel rotary Gatling cannon along local +X (barrel + shroud built in local coords, rotated cleanly via pivot!)
    barrel_z = 0.275
    barrel_x0 = 0.16
    barrel_len = 0.46
    barrel_cx = barrel_x0 + barrel_len * 0.5
    make_parented(kit.cyl("GatlingMuzzleHub", r=0.062, r2=0.054, depth=0.08, loc=(barrel_x0, 0.0, barrel_z), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel"], verts=16), pivot)
    for bi in range(6):
        ang = bi * (math.pi / 3.0)
        by = math.cos(ang) * 0.036
        bz = barrel_z + math.sin(ang) * 0.036
        make_parented(kit.cyl(f"Barrel_{bi}", r=0.011, depth=barrel_len, loc=(barrel_cx, by, bz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=10), pivot)
    make_parented(kit.cyl("Spindle", r=0.014, depth=barrel_len * 0.96, loc=(barrel_cx, 0.0, barrel_z), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel"], verts=10), pivot)
    # Concentric barrel clamp rings centered accurately on (barrel_x, 0.0, barrel_z)
    for ri, rx in enumerate((barrel_x0 + 0.14, barrel_x0 + 0.34)):
        make_parented(kit.cyl(f"Clamp_{ri}", r=0.052, depth=0.038, loc=(rx, 0.0, barrel_z), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel"], verts=16), pivot)

    aim_angle = d_idx * (math.pi * 0.25)
    pivot.rotation_euler = (0.0, 0.0, -aim_angle)

    add_shadow_catcher(size=2.6)
    key = f"vulcan_d{d_idx}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_missile_dir(d_idx):
    log_w, log_h, origin_x, origin_y = 132, 136, 66, 86
    scene = setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    # Heavy beveled square armored steel base + corner stabilizer pads
    kit.box("MlrsBase", (0.68, 0.68, 0.09), (0.0, 0.0, 0.045), mat=mats["steel"], bevel=0.018, segs=2, taper_top=(0.94, 0.94))
    kit.cyl("MlrsTurntable", r=0.28, r2=0.26, depth=0.07, loc=(0.0, 0.0, 0.12), mat=mats["gunmetal"], verts=16)
    kit.cyl("MlrsPowerRing", r=0.27, depth=0.015, loc=(0.0, 0.0, 0.138), mat=mats["cyan"], verts=20)
    for sx in (-0.30, 0.30):
        for sy in (-0.30, 0.30):
            kit.box(f"MlrsFoot_{sx}_{sy}", (0.12, 0.12, 0.05), (sx, sy, 0.025), mat=mats["gunmetal"], bevel=0.008, segs=2)

    # Yaw pivot
    yaw_pivot = bpy.data.objects.new("MlrsYawPivot", None)
    scene.collection.objects.link(yaw_pivot)

    make_parented(kit.box("MlrsCradle", (0.36, 0.38, 0.10), (0.0, 0.0, 0.19), mat=mats["steel"], bevel=0.012, segs=2), yaw_pivot)
    for side in (-0.19, 0.19):
        make_parented(kit.box(f"MlrsYoke_{side}", (0.20, 0.045, 0.19), (-0.02, side, 0.27), mat=mats["steel"], bevel=0.008, segs=2), yaw_pivot)
    # Side radar / cyan indicator pod
    make_parented(kit.box("MlrsRadar", (0.14, 0.08, 0.12), (-0.10, -0.22, 0.24), mat=mats["gunmetal"], bevel=0.008, segs=2), yaw_pivot)
    make_parented(kit.box("MlrsRadarGlow", (0.09, 0.02, 0.022), (-0.10, -0.258, 0.26), mat=mats["cyan"], bevel=0.003, segs=1), yaw_pivot)

    # Elevation pitch pivot (+26 deg upward along local +X)
    pitch_pivot = bpy.data.objects.new("MlrsPitchPivot", None)
    pitch_pivot.parent = yaw_pivot
    pitch_pivot.location = (0.0, 0.0, 0.32)
    scene.collection.objects.link(pitch_pivot)

    make_parented(kit.box("MlrsPodBody", (0.48, 0.34, 0.23), (0.04, 0.0, 0.04), mat=mats["olive"], bevel=0.018, segs=2), pitch_pivot)
    make_parented(kit.box("MlrsFrontBezel", (0.04, 0.36, 0.25), (0.285, 0.0, 0.04), mat=mats["steel"], bevel=0.008, segs=2), pitch_pivot)
    make_parented(kit.box("MlrsRearVent", (0.05, 0.32, 0.20), (-0.21, 0.0, 0.04), mat=mats["gunmetal"], bevel=0.008, segs=2), pitch_pivot)

    # 3x4 (12) recessed launch tube nozzles + warhead caps on front bezel
    for row_i, tz in enumerate((-0.032, 0.040, 0.112)):
        for col_i, ty in enumerate((-0.108, -0.036, 0.036, 0.108)):
            make_parented(
                kit.cyl(
                    f"Tube_{row_i}_{col_i}",
                    r=0.026,
                    depth=0.04,
                    loc=(0.305, ty, tz),
                    rot=(0.0, math.pi * 0.5, 0.0),
                    mat=mats["gunmetal"],
                    verts=12,
                ),
                pitch_pivot,
            )

    pitch_pivot.rotation_euler = (0.0, math.radians(-26.0), 0.0)
    aim_angle = d_idx * (math.pi * 0.25)
    yaw_pivot.rotation_euler = (0.0, 0.0, -aim_angle)

    add_shadow_catcher(size=2.8)
    key = f"missile_d{d_idx}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def _add_roof_dish(loc, yaw_rad, mats, scale=1.0):
    kit.cyl(f"DishPole_{loc[0]:.2f}", r=0.014 * scale, depth=0.09 * scale, loc=(loc[0], loc[1], loc[2] + 0.04 * scale), mat=mats["steel"], verts=8)
    kit.cyl(
        f"DishBowl_{loc[0]:.2f}",
        r=0.085 * scale,
        r2=0.025 * scale,
        depth=0.036 * scale,
        loc=(loc[0], loc[1], loc[2] + 0.095 * scale),
        rot=(0.0, math.radians(-38.0), yaw_rad),
        mat=mats["hesco"],
        verts=14,
    )
    kit.cyl(f"DishFeed_{loc[0]:.2f}", r=0.010 * scale, depth=0.055 * scale, loc=(loc[0] + 0.02, loc[1], loc[2] + 0.115 * scale), rot=(0.0, math.radians(-38.0), yaw_rad), mat=mats["gunmetal"], verts=8)


def render_hq_level(lv):
    log_w, log_h, origin_x, origin_y = 148, 168, 74, 114
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    # Reinforced concrete foundation plinth + corner steps
    plinth_w = 0.84 + min(0.08, (lv - 1) * 0.02)
    kit.box("HqFoundation", (plinth_w, plinth_w, 0.065), (0.0, 0.0, 0.032), mat=mats["hesco"], bevel=0.018, segs=2)
    kit.box("HqBaseSteel", (plinth_w + 0.04, plinth_w + 0.04, 0.028), (0.0, 0.0, 0.014), mat=mats["steel"], bevel=0.008, segs=2)

    # Corner burlap sandbag revetments (more around perimeter at higher tiers)
    bag_locs = [(-0.34, -0.34), (0.34, -0.34), (0.34, 0.34), (-0.34, 0.34)]
    for idx, (bx, by) in enumerate(bag_locs):
        create_sandbag(f"HqCornerBag_{idx}", (0.16, 0.13, 0.065), (bx, by, 0.095), (0.0, 0.0, math.pi * 0.25 * idx), mats["sandbag"], 700 + lv * 31 + idx)

    # Main armored bunker core (scales smoothly Lv1 -> Lv5)
    core_w = 0.56 + (lv - 1) * 0.038
    core_d = 0.54 + (lv - 1) * 0.035
    core_h = 0.30 + (lv - 1) * 0.045
    kit.box("HqCoreHull", (core_w, core_d, core_h), (0.0, 0.0, 0.065 + core_h * 0.5), mat=mats["olive"], bevel=0.022, segs=2, taper_top=(0.94, 0.94))
    kit.box("HqCoreRoofPlate", (core_w * 0.96, core_d * 0.96, 0.04), (0.0, 0.0, 0.065 + core_h + 0.015), mat=mats["steel"], bevel=0.010, segs=2)

    # Warm amber command observation slits on front (+X, -Y) bunker faces (zero cyan!)
    slit_z = 0.065 + core_h * 0.62
    kit.box("HqSlitFrontX", (0.025, core_d * 0.48, 0.042), (core_w * 0.485, 0.0, slit_z), mat=mats["gunmetal"], bevel=0.004, segs=1)
    kit.box("HqSlitAmberX", (0.016, core_d * 0.40, 0.024), (core_w * 0.495, 0.0, slit_z), mat=mats["amber"], bevel=0.002, segs=1)
    kit.box("HqSlitFrontY", (core_w * 0.48, 0.025, 0.042), (0.0, -core_d * 0.485, slit_z), mat=mats["gunmetal"], bevel=0.004, segs=1)
    kit.box("HqSlitAmberY", (core_w * 0.40, 0.016, 0.024), (0.0, -core_d * 0.495, slit_z), mat=mats["amber"], bevel=0.002, segs=1)

    # Heavy blast entrance frame at front SE (-Y)
    kit.box("HqDoorFrame", (0.20, 0.04, 0.18), (0.0, -core_d * 0.49, 0.15), mat=mats["steel"], bevel=0.006, segs=2)
    kit.box("HqDoorTrim", (0.16, 0.02, 0.024), (0.0, -core_d * 0.505, 0.22), mat=mats["hazard"], bevel=0.002, segs=1)

    roof_z = 0.065 + core_h + 0.035

    # Lv1-2 compact field crates / HVAC on roof; Lv3+ upper command superstructure
    if lv <= 2:
        kit.box("HqRoofHvac", (0.20, 0.16, 0.08), (-0.08, 0.08, roof_z + 0.04), mat=mats["steel"], bevel=0.008, segs=2)
        kit.box("HqCrate", (0.14, 0.12, 0.07), (0.12, 0.10, roof_z + 0.035), mat=mats["hesco"], bevel=0.006, segs=2)
        if lv == 2:
            _add_roof_dish((0.12, -0.10, roof_z), 0.4, mats, scale=0.9)
    else:
        up_w = 0.36 + (lv - 3) * 0.045
        up_d = 0.34 + (lv - 3) * 0.040
        up_h = 0.18 + (lv - 3) * 0.040
        kit.box("HqUpperDeck", (up_w, up_d, up_h), (-0.03, 0.03, roof_z + up_h * 0.5), mat=mats["hesco"], bevel=0.016, segs=2, taper_top=(0.94, 0.94))
        kit.box("HqUpperCap", (up_w * 0.98, up_d * 0.98, 0.035), (-0.03, 0.03, roof_z + up_h + 0.012), mat=mats["steel"], bevel=0.008, segs=2)
        up_slit_z = roof_z + up_h * 0.62
        kit.box("HqUpAmberX", (0.018, up_d * 0.44, 0.022), (-0.03 + up_w * 0.48, 0.03, up_slit_z), mat=mats["amber"], bevel=0.002, segs=1)
        kit.box("HqUpAmberY", (up_w * 0.44, 0.018, 0.022), (-0.03, 0.03 - up_d * 0.48, up_slit_z), mat=mats["amber"], bevel=0.002, segs=1)

        # Roof autocannon cupola (Lv3+)
        top_z = roof_z + up_h + 0.03
        kit.cyl("HqCupolaBase", r=0.11, r2=0.095, depth=0.05, loc=(-0.03, 0.03, top_z + 0.025), mat=mats["gunmetal"], verts=14)
        kit.box("HqCupolaPod", (0.16, 0.14, 0.09), (-0.03, 0.03, top_z + 0.085), mat=mats["olive"], bevel=0.014, segs=2)
        for bo in (-0.032, 0.032):
            kit.cyl(f"HqBarrel_{bo}", r=0.012, depth=0.22, loc=(0.11, 0.03 + bo, top_z + 0.085), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=10)
        _add_roof_dish((up_w * 0.34, -up_d * 0.25, roof_z), 0.2, mats, scale=1.05)

    # Corner heavy armor buttresses + steel parapet at Lv4-5
    if lv >= 4:
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                kit.box(f"HqButtress_{sx}_{sy}", (0.14, 0.14, core_h * 0.85), (sx * core_w * 0.45, sy * core_d * 0.45, 0.065 + core_h * 0.42), mat=mats["steel"], bevel=0.010, segs=2)
        _add_roof_dish((-0.24, 0.20, roof_z), -0.6, mats, scale=0.95)
    if lv >= 5:
        for side_y in (-core_d * 0.47, core_d * 0.47):
            kit.box(f"HqParapetY_{side_y}", (core_w * 0.96, 0.04, 0.075), (0.0, side_y, roof_z + 0.035), mat=mats["steel"], bevel=0.006, segs=1)
        for side_x in (-core_w * 0.47, core_w * 0.47):
            kit.box(f"HqParapetX_{side_x}", (0.04, core_d * 0.96, 0.075), (side_x, 0.0, roof_z + 0.035), mat=mats["steel"], bevel=0.006, segs=1)

    # Main comms mast + amber warning beacon on top (no cyan!)
    mast_x, mast_y = -core_w * 0.30, core_d * 0.28
    mast_h = 0.26 + lv * 0.07
    mast_base = roof_z if lv <= 2 else roof_z + 0.18 + (lv - 3) * 0.04
    kit.cyl("HqMast", r=0.014, r2=0.009, depth=mast_h, loc=(mast_x, mast_y, mast_base + mast_h * 0.5), mat=mats["steel"], verts=10)
    kit.cyl("HqBeacon", r=0.024, depth=0.032, loc=(mast_x, mast_y, mast_base + mast_h + 0.014), mat=mats["amber"], verts=12)

    add_shadow_catcher(size=2.8)
    key = f"hq_lv{lv}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_tactical_gate(orient):
    log_w, log_h, origin_x, origin_y = 112, 118, 56, 74
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    is_ns = (orient == "ns")
    # Twin HESCO concrete abutment piers matching wall_m* height & connectors (+-0.506)
    for sign in (-1.0, 1.0):
        px, py = (0.0, sign * 0.358) if is_ns else (sign * 0.358, 0.0)
        sx, sy = (0.42, 0.30) if is_ns else (0.30, 0.42)
        kit.box(f"GatePier_{sign}", (sx, sy, 0.34), (px, py, 0.17), mat=mats["hesco"], bevel=0.016, segs=2)
        kit.box(f"GateFoot_{sign}", (sx + 0.05, sy + 0.04, 0.06), (px, py, 0.03), mat=mats["steel"], bevel=0.008, segs=2)
        kit.box(f"GateCap_{sign}", (sx + 0.02, sy + 0.01, 0.025), (px, py, 0.345), mat=mats["steel"], bevel=0.006, segs=2)
        # Crown each pier with plump burlap sandbags matching wall parapet
        for b_off in (-0.095, 0.095):
            bx = px + (b_off if is_ns else 0.0)
            by = py + (0.0 if is_ns else b_off)
            create_sandbag(
                f"GateBag_{sign}_{b_off}",
                (0.17, 0.14, 0.072),
                (bx, by, 0.385),
                (0.0, 0.0, 0.0 if not is_ns else math.pi * 0.5),
                mats["sandbag"],
                850 + int(sign * 13) + int(b_off * 100),
            )

    # Recessed armored sliding blast gate spanning the center opening
    door_sx, door_sy = (0.14, 0.46) if is_ns else (0.46, 0.14)
    kit.box("GateSill", (0.28 if is_ns else 0.48, 0.48 if is_ns else 0.28, 0.032), (0.0, 0.0, 0.016), mat=mats["gunmetal"], bevel=0.006, segs=2)
    kit.box("GateBlastDoor", (door_sx, door_sy, 0.29), (0.0, 0.0, 0.165), mat=mats["steel"], bevel=0.010, segs=2)
    # Corrugated vertical armor ribs + hazard warning stripe bar
    for k in range(3):
        u = -0.13 + k * 0.13
        rx, ry = (0.0, u) if is_ns else (u, 0.0)
        kit.box(f"GateRib_{k}", (0.17 if is_ns else 0.04, 0.04 if is_ns else 0.17, 0.27), (rx, ry, 0.165), mat=mats["gunmetal"], bevel=0.004, segs=1)
    haz_sx, haz_sy = (0.175, 0.42) if is_ns else (0.42, 0.175)
    kit.box("GateHazardBar", (haz_sx, haz_sy, 0.036), (0.0, 0.0, 0.205), mat=mats["hazard"], bevel=0.004, segs=1)
    # Overhead steel lintel beam joining piers
    kit.box("GateLintel", (0.22 if is_ns else 0.62, 0.62 if is_ns else 0.22, 0.045), (0.0, 0.0, 0.345), mat=mats["gunmetal"], bevel=0.008, segs=2)

    add_shadow_catcher(size=2.4)
    key = f"gate_{orient}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_razor_pad():
    log_w, log_h, origin_x, origin_y = 104, 92, 52, 52
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("SpikePad", (0.82, 0.82, 0.028), (0.0, 0.0, 0.014), mat=mats["steel"], bevel=0.008, segs=2)
    kit.box("SpikeInner", (0.70, 0.70, 0.016), (0.0, 0.0, 0.030), mat=mats["gunmetal"], bevel=0.004, segs=1)
    # Hazard warning corner strips
    for sx in (-0.36, 0.36):
        kit.box(f"SpikeTrimX_{sx}", (0.05, 0.66, 0.014), (sx, 0.0, 0.030), mat=mats["hazard"], bevel=0.003, segs=1)
    for sy in (-0.36, 0.36):
        kit.box(f"SpikeTrimY_{sy}", (0.66, 0.05, 0.014), (0.0, sy, 0.030), mat=mats["hazard"], bevel=0.003, segs=1)

    # 4x4 grid of sharp gunmetal steel pyramid/cone spikes
    coords = (-0.24, -0.08, 0.08, 0.24)
    for ix, px in enumerate(coords):
        for iy, py in enumerate(coords):
            tilt_x = 0.08 if (ix % 2 == 0) else -0.08
            tilt_y = -0.08 if (iy % 2 == 0) else 0.08
            kit.cyl(f"SpikeBase_{ix}_{iy}", r=0.036, r2=0.028, depth=0.018, loc=(px, py, 0.042), mat=mats["steel"], verts=6)
            kit.cyl(f"SpikeTip_{ix}_{iy}", r=0.024, r2=0.003, depth=0.105, loc=(px, py, 0.095), rot=(tilt_x, tilt_y, 0.0), mat=mats["gunmetal"], verts=4, smooth=False)

    add_shadow_catcher(size=2.0)
    key = "razor_pad"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_rifle_bunker_dir(d_idx):
    log_w, log_h, origin_x, origin_y = 120, 120, 60, 76
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    # Octagonal HESCO concrete pillbox base + lower sandbag ring
    kit.cyl("BunkerFoot", r=0.44, r2=0.41, depth=0.07, loc=(0.0, 0.0, 0.035), mat=mats["steel"], verts=8, smooth=False)
    kit.cyl("BunkerWall", r=0.38, r2=0.36, depth=0.20, loc=(0.0, 0.0, 0.16), mat=mats["hesco"], verts=8, smooth=False)
    for k in range(8):
        ang = k * (math.pi * 0.25) + math.pi * 0.125
        create_sandbag(f"BunkerBag_{k}", (0.20, 0.15, 0.072), (math.cos(ang) * 0.34, math.sin(ang) * 0.34, 0.285), (0.0, 0.0, ang + math.pi * 0.5), mats["sandbag"], 900 + k)
    # Sloped concrete roof cap
    kit.cyl("BunkerRoof", r=0.36, r2=0.28, depth=0.08, loc=(0.0, 0.0, 0.355), mat=mats["olive"], verts=8, smooth=False)

    # 8-dir rotating rifle embrasure + gun shield + operator helmet + barrel
    pivot = bpy.data.objects.new("RiflePivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    make_parented(kit.cyl("OperatorHelmet", r=0.068, depth=0.065, loc=(-0.03, 0.0, 0.255), mat=mats["olive"], verts=12), pivot)
    make_parented(kit.box("GunShield", (0.04, 0.18, 0.12), (0.24, 0.0, 0.255), mat=mats["steel"], bevel=0.008, segs=2), pivot)
    make_parented(kit.box("RifleReceiver", (0.18, 0.048, 0.055), (0.16, 0.0, 0.265), mat=mats["gunmetal"], bevel=0.006, segs=2), pivot)
    make_parented(kit.cyl("RifleBarrel", r=0.013, depth=0.30, loc=(0.37, 0.0, 0.27), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=10), pivot)
    make_parented(kit.cyl("RifleMuzzle", r=0.020, depth=0.045, loc=(0.51, 0.0, 0.27), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel"], verts=10), pivot)

    pivot.rotation_euler = (0.0, 0.0, -d_idx * (math.pi * 0.25))

    add_shadow_catcher(size=2.5)
    key = f"rifle_d{d_idx}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_shotgun_post_dir(d_idx):
    log_w, log_h, origin_x, origin_y = 120, 120, 60, 76
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    # Compact heavy dark-steel breacher post + low sandbag collar + hazard trim
    kit.box("ShotgunBase", (0.72, 0.72, 0.08), (0.0, 0.0, 0.04), mat=mats["steel"], bevel=0.016, segs=2, taper_top=(0.92, 0.92))
    kit.cyl("ShotgunWall", r=0.34, r2=0.31, depth=0.19, loc=(0.0, 0.0, 0.165), mat=mats["gunmetal"], verts=12)
    kit.cyl("ShotgunHazBand", r=0.345, r2=0.345, depth=0.028, loc=(0.0, 0.0, 0.105), mat=mats["hazard"], verts=16)
    for k in range(6):
        ang = k * (math.pi / 3.0)
        create_sandbag(f"ShotBag_{k}", (0.19, 0.14, 0.068), (math.cos(ang) * 0.36, math.sin(ang) * 0.36, 0.088), (0.0, 0.0, ang + math.pi * 0.5), mats["sandbag"], 1100 + k)

    # 8-dir heavy riot-shield cupola + twin stubby heavy scattergun barrels
    pivot = bpy.data.objects.new("ShotgunPivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    make_parented(kit.box("BreachCap", (0.28, 0.28, 0.13), (-0.02, 0.0, 0.305), mat=mats["olive"], bevel=0.024, segs=2), pivot)
    make_parented(kit.box("BreachShield", (0.055, 0.32, 0.18), (0.19, 0.0, 0.29), mat=mats["steel"], bevel=0.010, segs=2), pivot)
    make_parented(kit.box("BreachShieldHaz", (0.025, 0.26, 0.032), (0.215, 0.0, 0.23), mat=mats["hazard"], bevel=0.004, segs=1), pivot)
    for by in (-0.042, 0.042):
        make_parented(kit.cyl(f"ScatterBarrel_{by}", r=0.022, r2=0.020, depth=0.26, loc=(0.31, by, 0.285), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=12), pivot)
    make_parented(kit.cyl("ShellDrum", r=0.065, depth=0.075, loc=(0.12, 0.11, 0.26), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["steel"], verts=12), pivot)

    pivot.rotation_euler = (0.0, 0.0, -d_idx * (math.pi * 0.25))

    add_shadow_catcher(size=2.5)
    key = f"shotgun_d{d_idx}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_sniper_tower_dir(d_idx):
    log_w, log_h, origin_x, origin_y = 132, 168, 66, 116
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    # 4 concrete footings + open dark-steel truss legs tapering gently to watch deck at z=0.58
    bot_r, top_r, deck_z = 0.34, 0.28, 0.58
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            kit.box(f"TowerFooting_{sx}_{sy}", (0.14, 0.14, 0.055), (sx * bot_r, sy * bot_r, 0.028), mat=mats["hesco"], bevel=0.008, segs=2)
            # Tilted leg beam from footing to deck corner
            lx = sx * (bot_r + top_r) * 0.5
            ly = sy * (bot_r + top_r) * 0.5
            lean_x = -sy * 0.10
            lean_y = sx * 0.10
            kit.box(f"TowerLeg_{sx}_{sy}", (0.048, 0.048, deck_z), (lx, ly, deck_z * 0.5 + 0.02), rot=(lean_x, lean_y, 0.0), mat=mats["steel"], bevel=0.004, segs=1)

    # Horizontal truss collars & cross-braces at z=0.22 and z=0.42
    for bz, bw in ((0.22, 0.62), (0.42, 0.56)):
        for side in (-1.0, 1.0):
            kit.box(f"TrussX_{bz}_{side}", (bw, 0.030, 0.030), (0.0, side * bw * 0.5, bz), mat=mats["gunmetal"], bevel=0.003, segs=1)
            kit.box(f"TrussY_{bz}_{side}", (0.030, bw, 0.030), (side * bw * 0.5, 0.0, bz), mat=mats["gunmetal"], bevel=0.003, segs=1)

    # Elevated steel lookout deck + perimeter sandbag parapet + 4 canopy posts & olive tarp roof
    kit.box("WatchDeck", (0.64, 0.64, 0.045), (0.0, 0.0, deck_z), mat=mats["steel"], bevel=0.010, segs=2)
    for k, (px, py, rz) in enumerate(((-0.24, -0.24, 0.0), (0.24, -0.24, math.pi * 0.5), (0.24, 0.24, 0.0), (-0.24, 0.24, math.pi * 0.5))):
        create_sandbag(f"DeckBag_{k}", (0.22, 0.13, 0.062), (px, py, deck_z + 0.048), (0.0, 0.0, rz), mats["sandbag"], 1300 + k)
    for sx in (-0.27, 0.27):
        for sy in (-0.27, 0.27):
            kit.box(f"CanopyPost_{sx}_{sy}", (0.032, 0.032, 0.34), (sx, sy, deck_z + 0.19), mat=mats["steel"], bevel=0.003, segs=1)
    kit.box("CanopyRoof", (0.66, 0.66, 0.035), (0.0, 0.0, deck_z + 0.365), rot=(0.04, -0.06, 0.0), mat=mats["olive"], bevel=0.010, segs=2)

    # 8-dir sniper operator + tripod + long anti-materiel rifle at deck level
    pivot = bpy.data.objects.new("SniperPivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    rz = deck_z + 0.14
    make_parented(kit.cyl("SniperHelmet", r=0.062, depth=0.06, loc=(-0.05, 0.0, rz + 0.03), mat=mats["olive"], verts=12), pivot)
    make_parented(kit.box("SniperBody", (0.22, 0.055, 0.06), (0.10, 0.0, rz), mat=mats["gunmetal"], bevel=0.006, segs=2), pivot)
    make_parented(kit.cyl("SniperScope", r=0.016, depth=0.14, loc=(0.12, 0.0, rz + 0.048), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel"], verts=10), pivot)
    make_parented(kit.cyl("SniperBarrel", r=0.011, depth=0.44, loc=(0.39, 0.0, rz + 0.006), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=10), pivot)
    make_parented(kit.box("SniperBrake", (0.055, 0.032, 0.026), (0.60, 0.0, rz + 0.006), mat=mats["steel"], bevel=0.003, segs=1), pivot)

    pivot.rotation_euler = (0.0, 0.0, -d_idx * (math.pi * 0.25))

    add_shadow_catcher(size=2.6)
    key = f"sniper_d{d_idx}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_emp_coil():
    log_w, log_h, origin_x, origin_y = 124, 152, 62, 102
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    # Heavy octagonal transformer pedestal + 4 grounded stabilizer fins
    kit.cyl("EmpBase", r=0.39, r2=0.34, depth=0.09, loc=(0.0, 0.0, 0.045), mat=mats["steel"], verts=8, smooth=False)
    kit.cyl("EmpBaseRing", r=0.31, depth=0.016, loc=(0.0, 0.0, 0.095), mat=mats["cyan"], verts=20, smooth=True)
    for k in range(4):
        ang = k * (math.pi * 0.5) + math.pi * 0.25
        kit.box(f"EmpFin_{k}", (0.16, 0.055, 0.20), (math.cos(ang) * 0.28, math.sin(ang) * 0.28, 0.14), rot=(0.0, -0.22, ang), mat=mats["gunmetal"], bevel=0.008, segs=2)

    # Central ceramic insulator core + copper transformer windings + 3 cyan Tesla toroid rings
    kit.cyl("EmpColumn", r=0.14, r2=0.095, depth=0.56, loc=(0.0, 0.0, 0.36), mat=mats["gunmetal"], verts=16)
    kit.cyl("EmpCopper", r=0.155, r2=0.135, depth=0.14, loc=(0.0, 0.0, 0.22), mat=mats["copper"], verts=20)
    for idx, (rz, rr) in enumerate(((0.36, 0.23), (0.49, 0.19), (0.61, 0.15))):
        kit.cyl(f"EmpCoilPlate_{idx}", r=rr, r2=rr * 0.96, depth=0.022, loc=(0.0, 0.0, rz), mat=mats["steel"], verts=20)
        kit.cyl(f"EmpCoilGlow_{idx}", r=rr + 0.014, depth=0.016, loc=(0.0, 0.0, rz), mat=mats["cyan"], verts=24, smooth=True)

    # Top glowing cyan plasma emitter sphere
    kit.cyl("EmpTopNeck", r=0.075, r2=0.055, depth=0.08, loc=(0.0, 0.0, 0.67), mat=mats["steel"], verts=16)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.095, location=(0.0, 0.0, 0.775))
    orb = bpy.context.active_object
    orb.name = "EmpPlasmaOrb"
    orb.data.materials.append(mats["cyan"])
    for p in orb.data.polygons:
        p.use_smooth = True

    add_shadow_catcher(size=2.6)
    key = "emp_coil"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_solar_array():
    log_w, log_h, origin_x, origin_y = 124, 124, 62, 78
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    # Concrete equipment pad + inverter cabinet (zero glowing cyan!)
    kit.box("SolarPad", (0.82, 0.82, 0.045), (0.0, 0.0, 0.022), mat=mats["hesco"], bevel=0.012, segs=2)
    kit.box("SolarInverter", (0.16, 0.24, 0.16), (-0.28, 0.18, 0.12), mat=mats["steel"], bevel=0.008, segs=2)
    kit.box("SolarConduit", (0.04, 0.32, 0.03), (-0.18, 0.0, 0.055), mat=mats["gunmetal"], bevel=0.004, segs=1)

    # Twin tilted photovoltaic panels facing SE (+X/-Y sun capture)
    tilt = math.radians(28.0)
    for row_idx, px in enumerate((-0.14, 0.21)):
        # A-frame steel support legs
        for sy in (-0.22, 0.22):
            kit.box(f"SolarLeg_{row_idx}_{sy}", (0.04, 0.04, 0.20), (px, sy, 0.13), mat=mats["steel"], bevel=0.004, segs=1)
        # Tilted aluminum frame + deep navy solar cell surface
        frame_z = 0.23
        kit.box(f"SolarFrame_{row_idx}", (0.28, 0.68, 0.028), (px, 0.0, frame_z), rot=(0.0, tilt, 0.0), mat=mats["steel"], bevel=0.006, segs=1)
        kit.box(f"SolarGlass_{row_idx}", (0.245, 0.64, 0.014), (px + 0.008, 0.0, frame_z + 0.015), rot=(0.0, tilt, 0.0), mat=mats["solar_cell"], bevel=0.002, segs=1)
        # Thin aluminum cell divider mullions
        for my in (-0.16, 0.0, 0.16):
            kit.box(f"SolarMullion_{row_idx}_{my}", (0.25, 0.012, 0.016), (px + 0.010, my, frame_z + 0.017), rot=(0.0, tilt, 0.0), mat=mats["steel"], bevel=0.001, segs=1)

    add_shadow_catcher(size=2.4)
    key = "solar_array"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_wind_turbine_frame(f_idx):
    log_w, log_h, origin_x, origin_y = 132, 184, 66, 134
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.cyl("WindFoot", r=0.34, r2=0.29, depth=0.065, loc=(0.0, 0.0, 0.032), mat=mats["hesco"], verts=8, smooth=False)
    kit.cyl("WindCollar", r=0.14, r2=0.11, depth=0.09, loc=(0.0, 0.0, 0.095), mat=mats["steel"], verts=14)
    kit.cyl("WindMast", r=0.072, r2=0.044, depth=0.76, loc=(0.0, 0.0, 0.49), mat=mats["white_paint"], verts=16)

    # Streamlined generator nacelle pointing along +X (SE in isometric view)
    nac_z = 0.88
    kit.box("WindNacelle", (0.28, 0.13, 0.12), (-0.02, 0.0, nac_z), mat=mats["white_paint"], bevel=0.024, segs=2, taper_top=(0.90, 0.90))
    kit.box("WindTailFin", (0.06, 0.08, 0.08), (-0.15, 0.0, nac_z + 0.04), mat=mats["hazard"], bevel=0.008, segs=1)
    kit.cyl("WindNoseHub", r=0.056, r2=0.024, depth=0.10, loc=(0.155, 0.0, nac_z), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel"], verts=14)

    # 3-blade rotor spinning 30 deg per frame around X axis
    pivot = bpy.data.objects.new("WindRotorPivot", None)
    pivot.location = (0.145, 0.0, nac_z)
    bpy.context.scene.collection.objects.link(pivot)
    for k in range(3):
        ang = k * (math.pi * 2.0 / 3.0)
        b_arm = bpy.data.objects.new(f"BladeArm_{k}", None)
        b_arm.parent = pivot
        b_arm.rotation_euler = (ang, 0.0, 0.0)
        bpy.context.scene.collection.objects.link(b_arm)
        make_parented(kit.box(f"Blade_{k}", (0.024, 0.056, 0.34), (0.0, 0.0, 0.21), rot=(0.0, 0.0, 0.18), mat=mats["white_paint"], bevel=0.006, segs=1), b_arm)
        make_parented(kit.box(f"BladeTip_{k}", (0.022, 0.046, 0.065), (0.0, 0.0, 0.385), rot=(0.0, 0.0, 0.18), mat=mats["hazard"], bevel=0.004, segs=1), b_arm)

    pivot.rotation_euler = (math.radians(f_idx * 30.0), 0.0, 0.0)

    add_shadow_catcher(size=2.8)
    key = f"wind_f{f_idx}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_battery_bank():
    log_w, log_h, origin_x, origin_y = 120, 124, 60, 78
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("BattPad", (0.82, 0.82, 0.055), (0.0, 0.0, 0.027), mat=mats["hesco"], bevel=0.014, segs=2)
    for idx, bx in enumerate((-0.17, 0.17)):
        kit.box(f"BattRack_{idx}", (0.26, 0.56, 0.36), (bx, 0.0, 0.23), mat=mats["steel"], bevel=0.016, segs=2)
        kit.box(f"BattRoof_{idx}", (0.24, 0.52, 0.03), (bx, 0.0, 0.42), mat=mats["gunmetal"], bevel=0.008, segs=2)
        kit.box(f"BattMeter_{idx}", (0.02, 0.14, 0.22), (bx + 0.128, -0.10, 0.25), mat=mats["cyan"], bevel=0.003, segs=1)
        kit.box(f"BattMeterFront_{idx}", (0.14, 0.02, 0.22), (bx, -0.278, 0.25), mat=mats["cyan"], bevel=0.003, segs=1)
    # Overhead copper busbars linking twin ESS cabinets
    for by in (-0.16, 0.16):
        kit.cyl(f"BattBus_{by}", r=0.018, depth=0.38, loc=(0.0, by, 0.45), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["copper"], verts=10)

    add_shadow_catcher(size=2.4)
    key = "battery_bank"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_field_tent():
    log_w, log_h, origin_x, origin_y = 124, 124, 62, 78
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("TentPad", (0.84, 0.84, 0.045), (0.0, 0.0, 0.022), mat=mats["hesco"], bevel=0.014, segs=2)
    # Quonset dome canvas shelter (half-cylinder along Y axis + end caps)
    kit.cyl("TentArch", r=0.33, r2=0.33, depth=0.66, loc=(-0.03, 0.0, 0.12), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["olive"], verts=18, smooth=True)
    kit.box("TentBaseWall", (0.64, 0.68, 0.16), (-0.03, 0.0, 0.12), mat=mats["olive"], bevel=0.016, segs=2)
    # Rib straps + warm amber recessed doorway & side window
    for ry in (-0.22, 0.0, 0.22):
        kit.cyl(f"TentRib_{ry}", r=0.338, depth=0.025, loc=(-0.03, ry, 0.12), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["steel"], verts=18)
    kit.box("TentDoorFrame", (0.20, 0.04, 0.22), (-0.03, -0.345, 0.15), mat=mats["gunmetal"], bevel=0.008, segs=2)
    kit.box("TentDoorGlow", (0.14, 0.02, 0.17), (-0.03, -0.358, 0.14), mat=mats["amber"], bevel=0.003, segs=1)
    kit.box("TentWinGlow", (0.02, 0.20, 0.07), (0.295, 0.0, 0.19), mat=mats["amber"], bevel=0.003, segs=1)
    # Perimeter sandbags & crate outside
    for k, (bx, by, rz) in enumerate(((-0.37, -0.20, math.pi * 0.5), (-0.37, 0.20, math.pi * 0.5), (0.34, 0.22, math.pi * 0.5))):
        create_sandbag(f"TentBag_{k}", (0.18, 0.13, 0.068), (bx, by, 0.072), (0.0, 0.0, rz), mats["sandbag"], 1500 + k)
    kit.box("TentCrate", (0.16, 0.14, 0.11), (0.34, -0.22, 0.10), mat=mats["wood"], bevel=0.008, segs=2)

    add_shadow_catcher(size=2.4)
    key = "field_tent"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_supply_workshop():
    log_w, log_h, origin_x, origin_y = 124, 128, 62, 82
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("ShopPad", (0.86, 0.86, 0.050), (0.0, 0.0, 0.025), mat=mats["hesco"], bevel=0.014, segs=2)
    kit.box("ShopShed", (0.58, 0.54, 0.34), (-0.08, 0.08, 0.22), mat=mats["steel"], bevel=0.016, segs=2)
    kit.box("ShopRoof", (0.68, 0.64, 0.045), (-0.05, 0.06, 0.415), rot=(0.08, 0.08, 0.0), mat=mats["olive"], bevel=0.010, segs=2)
    kit.box("ShopShutter", (0.32, 0.04, 0.22), (-0.08, -0.195, 0.16), mat=mats["gunmetal"], bevel=0.006, segs=2)
    kit.box("ShopHaz", (0.34, 0.025, 0.03), (-0.08, -0.21, 0.28), mat=mats["hazard"], bevel=0.003, segs=1)
    # Outdoor wood pallet + ammo crates + crane jib
    kit.box("ShopPallet", (0.26, 0.24, 0.04), (0.27, -0.22, 0.07), mat=mats["wood"], bevel=0.005, segs=1)
    kit.box("ShopCrate1", (0.18, 0.16, 0.13), (0.27, -0.22, 0.155), mat=mats["olive"], bevel=0.008, segs=2)
    kit.box("ShopCrate2", (0.14, 0.14, 0.10), (0.27, 0.08, 0.10), mat=mats["wood"], bevel=0.006, segs=2)

    add_shadow_catcher(size=2.5)
    key = "supply_workshop"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_research_lab():
    log_w, log_h, origin_x, origin_y = 124, 132, 62, 84
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("LabPad", (0.86, 0.86, 0.050), (0.0, 0.0, 0.025), mat=mats["hesco"], bevel=0.014, segs=2)
    kit.box("LabModule", (0.64, 0.60, 0.36), (0.0, 0.0, 0.23), mat=mats["white_paint"], bevel=0.020, segs=2, taper_top=(0.95, 0.95))
    kit.box("LabRoofTrim", (0.66, 0.62, 0.045), (0.0, 0.0, 0.425), mat=mats["steel"], bevel=0.010, segs=2)
    # Violet RP bio-analysis viewports (no cyan!)
    kit.box("LabWinX", (0.025, 0.32, 0.10), (0.315, 0.0, 0.25), mat=mats["rp_purple"], bevel=0.004, segs=1)
    kit.box("LabWinY", (0.32, 0.025, 0.10), (0.0, -0.295, 0.25), mat=mats["rp_purple"], bevel=0.004, segs=1)
    # Roof dome & small telemetry dish
    kit.cyl("LabDomeBase", r=0.14, r2=0.12, depth=0.05, loc=(-0.10, 0.08, 0.47), mat=mats["gunmetal"], verts=14)
    kit.cyl("LabDomeGlow", r=0.09, r2=0.05, depth=0.06, loc=(-0.10, 0.08, 0.515), mat=mats["rp_purple"], verts=14)
    _add_roof_dish((0.16, -0.10, 0.445), 0.3, mats, scale=0.85)

    add_shadow_catcher(size=2.5)
    key = "research_lab"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_repair_bay():
    log_w, log_h, origin_x, origin_y = 124, 132, 62, 84
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("RepairPad", (0.86, 0.86, 0.050), (0.0, 0.0, 0.025), mat=mats["hesco"], bevel=0.014, segs=2)
    kit.cyl("RepairRingBase", r=0.28, depth=0.022, loc=(0.0, 0.0, 0.058), mat=mats["gunmetal"], verts=20)
    kit.cyl("RepairNanoRing", r=0.23, depth=0.014, loc=(0.0, 0.0, 0.065), mat=mats["heal_green"], verts=20)
    # Twin overhead gantry columns + top crossbar + articulated hazard arm
    for sy in (-0.30, 0.30):
        kit.box(f"RepairCol_{sy}", (0.12, 0.09, 0.48), (-0.16, sy, 0.28), mat=mats["steel"], bevel=0.010, segs=2)
    kit.box("RepairBeam", (0.16, 0.72, 0.085), (-0.16, 0.0, 0.52), mat=mats["gunmetal"], bevel=0.010, segs=2)
    kit.box("RepairBoom", (0.36, 0.09, 0.07), (0.04, 0.0, 0.48), rot=(0.0, 0.20, 0.0), mat=mats["hazard"], bevel=0.008, segs=2)
    kit.cyl("RepairEmitter", r=0.065, r2=0.038, depth=0.07, loc=(0.18, 0.0, 0.42), mat=mats["heal_green"], verts=14)
    kit.cyl("RepairTopBeacon", r=0.048, depth=0.055, loc=(-0.16, 0.0, 0.585), mat=mats["heal_green"], verts=14)

    add_shadow_catcher(size=2.5)
    key = "repair_bay"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_gas_heater():
    log_w, log_h, origin_x, origin_y = 108, 132, 54, 86
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.cyl("HeaterBase", r=0.24, r2=0.20, depth=0.06, loc=(0.0, 0.0, 0.03), mat=mats["gunmetal"], verts=16)
    kit.cyl("HeaterTank", r=0.14, r2=0.13, depth=0.22, loc=(0.0, 0.0, 0.16), mat=mats["steel"], verts=16)
    kit.cyl("HeaterPole", r=0.032, depth=0.34, loc=(0.0, 0.0, 0.42), mat=mats["steel"], verts=12)
    kit.cyl("HeaterBurner", r=0.075, depth=0.12, loc=(0.0, 0.0, 0.62), mat=mats["amber"], verts=14)
    kit.cyl("HeaterReflector", r=0.28, r2=0.06, depth=0.08, loc=(0.0, 0.0, 0.72), mat=mats["gunmetal"], verts=18)

    add_shadow_catcher(size=2.2)
    key = "gas_heater"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_led_floodlight():
    log_w, log_h, origin_x, origin_y = 112, 144, 56, 96
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.cyl("FloodBase", r=0.26, r2=0.22, depth=0.05, loc=(0.0, 0.0, 0.025), mat=mats["hesco"], verts=12)
    for k in range(3):
        ang = k * (math.pi * 2.0 / 3.0)
        kit.box(f"FloodLeg_{k}", (0.04, 0.04, 0.24), (math.cos(ang) * 0.12, math.sin(ang) * 0.12, 0.14), rot=(math.sin(ang) * 0.45, -math.cos(ang) * 0.45, 0.0), mat=mats["steel"], bevel=0.004, segs=1)
    kit.cyl("FloodMast", r=0.030, r2=0.024, depth=0.66, loc=(0.0, 0.0, 0.44), mat=mats["steel"], verts=12)
    kit.box("FloodCrossbar", (0.045, 0.34, 0.045), (0.0, 0.0, 0.77), mat=mats["gunmetal"], bevel=0.006, segs=1)
    for sy in (-0.12, 0.12):
        kit.box(f"FloodHead_{sy}", (0.10, 0.14, 0.11), (0.04, sy, 0.80), rot=(0.0, 0.32, 0.0), mat=mats["gunmetal"], bevel=0.008, segs=2)
        kit.box(f"FloodLens_{sy}", (0.02, 0.11, 0.085), (0.09, sy, 0.785), rot=(0.0, 0.32, 0.0), mat=mats["cyan"], bevel=0.003, segs=1)

    add_shadow_catcher(size=2.4)
    key = "led_floodlight"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_urban_planter():
    log_w, log_h, origin_x, origin_y = 108, 104, 54, 60
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("PlanterBox", (0.76, 0.76, 0.18), (0.0, 0.0, 0.09), mat=mats["hesco"], bevel=0.016, segs=2)
    kit.box("PlanterSoil", (0.64, 0.64, 0.04), (0.0, 0.0, 0.175), mat=mats["wood"], bevel=0.006, segs=1)
    for idx, (px, py, rr, hh) in enumerate(((-0.14, -0.10, 0.15, 0.20), (0.15, 0.10, 0.16, 0.24), (-0.10, 0.16, 0.12, 0.16), (0.14, -0.15, 0.13, 0.17))):
        rk = kit.boulder(f"Shrub_{idx}", (rr * 2.0, rr * 2.0, hh), 210 + idx, mats["foliage"], cuts=8, cut_d=0.68, subsurf=1)
        rk.location = (px, py, 0.19 + hh * 0.35)

    add_shadow_catcher(size=2.2)
    key = "urban_planter"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_vending_machine():
    log_w, log_h, origin_x, origin_y = 108, 120, 54, 74
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("VendPad", (0.64, 0.64, 0.04), (0.0, 0.0, 0.02), mat=mats["hesco"], bevel=0.010, segs=2)
    kit.box("VendBody", (0.34, 0.44, 0.56), (0.0, 0.0, 0.31), mat=mats["steel"], bevel=0.016, segs=2)
    kit.box("VendFrontGlow", (0.025, 0.30, 0.32), (0.168, -0.02, 0.38), mat=mats["amber"], bevel=0.004, segs=1)
    kit.box("VendDispense", (0.03, 0.28, 0.10), (0.17, -0.02, 0.14), mat=mats["gunmetal"], bevel=0.004, segs=1)

    add_shadow_catcher(size=2.2)
    key = "vending_machine"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_lounge_set():
    log_w, log_h, origin_x, origin_y = 116, 124, 58, 78
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("LoungeDeck", (0.84, 0.84, 0.045), (0.0, 0.0, 0.022), mat=mats["wood"], bevel=0.012, segs=2)
    for sy in (-0.28, 0.28):
        kit.box(f"Bench_{sy}", (0.44, 0.14, 0.08), (0.0, sy, 0.11), mat=mats["steel"], bevel=0.006, segs=2)
    kit.box("TableTop", (0.38, 0.32, 0.04), (0.0, 0.0, 0.22), mat=mats["steel"], bevel=0.008, segs=2)
    kit.cyl("TablePost", r=0.028, depth=0.66, loc=(0.0, 0.0, 0.35), mat=mats["gunmetal"], verts=10)
    kit.cyl("Umbrella", r=0.40, r2=0.04, depth=0.14, loc=(0.0, 0.0, 0.68), rot=(0.06, -0.06, 0.0), mat=mats["olive"], verts=8, smooth=False)

    add_shadow_catcher(size=2.4)
    key = "lounge_set"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_arcade_neon():
    log_w, log_h, origin_x, origin_y = 108, 124, 54, 78
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("ArcadePad", (0.64, 0.64, 0.04), (0.0, 0.0, 0.02), mat=mats["hesco"], bevel=0.010, segs=2)
    kit.box("ArcadeCab", (0.34, 0.38, 0.54), (-0.03, 0.0, 0.30), mat=mats["gunmetal"], bevel=0.016, segs=2)
    kit.box("ArcadeDeck", (0.18, 0.36, 0.08), (0.14, 0.0, 0.27), mat=mats["steel"], bevel=0.008, segs=2)
    kit.box("ArcadeScreen", (0.025, 0.28, 0.18), (0.135, 0.0, 0.39), rot=(0.0, -0.22, 0.0), mat=mats["cyan"], bevel=0.004, segs=1)
    kit.box("ArcadeMarquee", (0.04, 0.34, 0.085), (0.13, 0.0, 0.545), mat=mats["neon_pink"], bevel=0.004, segs=1)

    add_shadow_catcher(size=2.2)
    key = "arcade_neon"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_boss_trophy():
    log_w, log_h, origin_x, origin_y = 124, 144, 62, 96
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("TrophyStep1", (0.76, 0.76, 0.07), (0.0, 0.0, 0.035), mat=mats["hesco"], bevel=0.016, segs=2)
    kit.box("TrophyStep2", (0.54, 0.54, 0.09), (0.0, 0.0, 0.115), mat=mats["steel"], bevel=0.014, segs=2)
    kit.cyl("TrophyCollar", r=0.20, depth=0.03, loc=(0.0, 0.0, 0.175), mat=mats["amber"], verts=16)
    kit.cyl("TrophyObelisk", r=0.14, r2=0.03, depth=0.52, loc=(0.0, 0.0, 0.44), mat=mats["gold_metal"], verts=4, smooth=False)
    kit.cyl("TrophyCrown", r=0.10, depth=0.06, loc=(0.0, 0.0, 0.72), mat=mats["amber"], verts=8)

    add_shadow_catcher(size=2.5)
    key = "boss_trophy"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def _add_wire_coil_ring(name, loc, axis, mat, radius=0.095):
    """Low-poly octagonal concertina wire coil loop along axis ('x', 'y', or 'z')."""
    rot = (0.0, math.pi * 0.5, 0.0) if axis == "x" else ((math.pi * 0.5, 0.0, 0.0) if axis == "y" else (0.0, 0.0, 0.0))
    kit.cyl(name, r=radius, r2=radius, depth=0.018, loc=loc, rot=rot, mat=mat, verts=12, smooth=False)


def render_wall_lv1_mask(mask):
    log_w, log_h, origin_x, origin_y = 112, 112, 56, 68
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    # Central steel picket + sandbag base
    kit.box("WireCenterBase", (0.28, 0.28, 0.045), (0.0, 0.0, 0.022), mat=mats["hesco"], bevel=0.008, segs=1)
    kit.box("WireCenterPost", (0.065, 0.065, 0.27), (0.0, 0.0, 0.14), mat=mats["steel"], bevel=0.006, segs=1)
    create_sandbag("WireCenterBag", (0.19, 0.14, 0.065), (0.0, 0.0, 0.055), (0.0, 0.0, 0.4), mats["sandbag"], 2100 + mask)
    _add_wire_coil_ring("WireCenterCoil", (0.0, 0.0, 0.175), "x" if (mask & 10) else "y", mats["gunmetal"], radius=0.115)

    for axis_dir, bit in (("N", 1), ("E", 2), ("S", 4), ("W", 8)):
        if not (mask & bit):
            continue
        is_x = axis_dir in ("E", "W")
        sign = 1.0 if axis_dir in ("E", "N") else -1.0
        for idx, u in enumerate((0.20, 0.36, 0.49)):
            px = sign * u if is_x else 0.0
            py = 0.0 if is_x else sign * u
            _add_wire_coil_ring(f"WireLoop_{axis_dir}_{idx}", (px, py, 0.165), "x" if is_x else "y", mats["gunmetal"], radius=0.105)
        u_mid = sign * 0.34
        cx = u_mid if is_x else 0.0
        cy = 0.0 if is_x else u_mid
        kit.box(f"WireBeam_{axis_dir}", (0.36 if is_x else 0.035, 0.035 if is_x else 0.36, 0.032), (cx, cy, 0.22), mat=mats["steel"], bevel=0.003, segs=1)
        kit.box(f"WireStake_{axis_dir}", (0.045, 0.045, 0.24), (sign * 0.45 if is_x else 0.0, 0.0 if is_x else sign * 0.45, 0.12), mat=mats["gunmetal"], bevel=0.004, segs=1)
        create_sandbag(f"WireBag_{axis_dir}", (0.16, 0.12, 0.058), (cx, cy, 0.038), (0.0, 0.0, 0.0 if is_x else math.pi * 0.5), mats["sandbag"], 2200 + mask * 11 + bit)

    if mask == 0:
        for u in (-0.22, 0.22):
            _add_wire_coil_ring(f"WireSolo_{u}", (u * 0.7, -u * 0.7, 0.155), "x", mats["gunmetal"], radius=0.095)

    add_shadow_catcher(size=2.2)
    key = f"wall_lv1_m{mask}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_wall_lv3_mask(mask):
    log_w, log_h, origin_x, origin_y = 112, 124, 56, 80
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    # Heavy composite alloy fortress wall pier (zero cyan!)
    kit.box("AlloyCenter", (0.48, 0.48, 0.44), (0.0, 0.0, 0.22), mat=mats["alloy_dark"], bevel=0.022, segs=2, taper_top=(0.92, 0.92))
    kit.box("AlloyFoot", (0.54, 0.54, 0.065), (0.0, 0.0, 0.032), mat=mats["gunmetal"], bevel=0.010, segs=2)
    kit.box("AlloyCap", (0.46, 0.46, 0.045), (0.0, 0.0, 0.46), mat=mats["steel"], bevel=0.010, segs=2)
    kit.box("AlloyTrimTop", (0.49, 0.49, 0.024), (0.0, 0.0, 0.38), mat=mats["max_trim"], bevel=0.004, segs=1)

    for axis_dir, bit in (("N", 1), ("E", 2), ("S", 4), ("W", 8)):
        if not (mask & bit):
            continue
        is_x = axis_dir in ("E", "W")
        sign = 1.0 if axis_dir in ("E", "N") else -1.0
        arm_len = 0.34
        cx = sign * 0.338 if is_x else 0.0
        cy = 0.0 if is_x else sign * 0.338
        sx, sy = (arm_len, 0.40) if is_x else (0.40, arm_len)
        kit.box(f"AlloyArm_{axis_dir}", (sx, sy, 0.41), (cx, cy, 0.205), mat=mats["alloy_dark"], bevel=0.016, segs=2)
        kit.box(f"AlloyArmFoot_{axis_dir}", (arm_len + 0.02 if is_x else 0.46, 0.46 if is_x else arm_len + 0.02, 0.060), (cx, cy, 0.030), mat=mats["gunmetal"], bevel=0.008, segs=2)
        kit.box(f"AlloyArmCap_{axis_dir}", (arm_len if is_x else 0.42, 0.42 if is_x else arm_len, 0.042), (cx, cy, 0.43), mat=mats["steel"], bevel=0.008, segs=2)
        kit.box(f"AlloyArmTrim_{axis_dir}", (arm_len if is_x else 0.425, 0.425 if is_x else arm_len, 0.022), (cx, cy, 0.35), mat=mats["max_trim"], bevel=0.003, segs=1)

    add_shadow_catcher(size=2.4)
    key = f"wall_lv3_m{mask}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_gate_lv1(orient):
    log_w, log_h, origin_x, origin_y = 112, 118, 56, 74
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    is_ns = (orient == "ns")
    for sign in (-1.0, 1.0):
        px, py = (0.0, sign * 0.38) if is_ns else (sign * 0.38, 0.0)
        kit.box(f"Gate1Post_{sign}", (0.12, 0.12, 0.31), (px, py, 0.155), mat=mats["steel"], bevel=0.010, segs=2)
        create_sandbag(f"Gate1Bag_{sign}", (0.20, 0.15, 0.068), (px, py, 0.055), (0.0, 0.0, 0.0 if not is_ns else math.pi * 0.5), mats["sandbag"], 2400 + int(sign * 19))
    kit.box("Gate1BarTop", (0.05 if is_ns else 0.68, 0.68 if is_ns else 0.05, 0.045), (0.0, 0.0, 0.25), mat=mats["hazard"], bevel=0.006, segs=1)
    kit.box("Gate1BarMid", (0.05 if is_ns else 0.68, 0.68 if is_ns else 0.05, 0.045), (0.0, 0.0, 0.12), mat=mats["gunmetal"], bevel=0.006, segs=1)
    for u in (-0.18, 0.0, 0.18):
        _add_wire_coil_ring(f"Gate1Wire_{u}", (0.0 if is_ns else u, u if is_ns else 0.0, 0.19), "y" if is_ns else "x", mats["gunmetal"], radius=0.09)

    add_shadow_catcher(size=2.3)
    key = f"gate_lv1_{orient}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_gate_lv3(orient):
    log_w, log_h, origin_x, origin_y = 112, 128, 56, 82
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    is_ns = (orient == "ns")
    for sign in (-1.0, 1.0):
        px, py = (0.0, sign * 0.358) if is_ns else (sign * 0.358, 0.0)
        sx, sy = (0.46, 0.30) if is_ns else (0.30, 0.46)
        kit.box(f"Gate3Pier_{sign}", (sx, sy, 0.44), (px, py, 0.22), mat=mats["alloy_dark"], bevel=0.018, segs=2)
        kit.box(f"Gate3Foot_{sign}", (sx + 0.05, sy + 0.04, 0.065), (px, py, 0.032), mat=mats["gunmetal"], bevel=0.008, segs=2)
        kit.box(f"Gate3Cap_{sign}", (sx + 0.02, sy + 0.01, 0.04), (px, py, 0.455), mat=mats["steel"], bevel=0.008, segs=2)

    kit.box("Gate3Door", (0.18 if is_ns else 0.48, 0.48 if is_ns else 0.18, 0.36), (0.0, 0.0, 0.19), mat=mats["alloy_dark"], bevel=0.012, segs=2)
    kit.box("Gate3Trim", (0.205 if is_ns else 0.46, 0.46 if is_ns else 0.205, 0.042), (0.0, 0.0, 0.24), mat=mats["max_trim"], bevel=0.004, segs=1)
    kit.box("Gate3Arch", (0.30 if is_ns else 0.72, 0.72 if is_ns else 0.30, 0.065), (0.0, 0.0, 0.45), mat=mats["steel"], bevel=0.010, segs=2)

    add_shadow_catcher(size=2.4)
    key = f"gate_lv3_{orient}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_solar_lv1():
    log_w, log_h, origin_x, origin_y = 124, 124, 62, 78
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("Sol1Pad", (0.64, 0.64, 0.04), (0.0, 0.0, 0.02), mat=mats["hesco"], bevel=0.010, segs=2)
    kit.cyl("Sol1Post", r=0.045, depth=0.20, loc=(0.0, 0.0, 0.12), mat=mats["steel"], verts=10)
    tilt = math.radians(26.0)
    kit.box("Sol1Frame", (0.36, 0.56, 0.028), (0.02, 0.0, 0.22), rot=(0.0, tilt, 0.0), mat=mats["steel"], bevel=0.006, segs=1)
    kit.box("Sol1Glass", (0.32, 0.52, 0.014), (0.028, 0.0, 0.235), rot=(0.0, tilt, 0.0), mat=mats["solar_cell"], bevel=0.002, segs=1)

    add_shadow_catcher(size=2.3)
    key = "solar_lv1"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_solar_lv3():
    log_w, log_h, origin_x, origin_y = 124, 128, 62, 82
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("Sol3Pad", (0.88, 0.88, 0.05), (0.0, 0.0, 0.025), mat=mats["hesco"], bevel=0.014, segs=2)
    for iy in (-0.20, 0.20):
        kit.box(f"Sol3Inv_{iy}", (0.14, 0.18, 0.18), (-0.32, iy, 0.13), mat=mats["alloy_dark"], bevel=0.008, segs=2)
    tilt = math.radians(28.0)
    for idx, px in enumerate((-0.20, 0.04, 0.28)):
        for sy in (-0.25, 0.25):
            kit.box(f"Sol3Leg_{idx}_{sy}", (0.04, 0.04, 0.24), (px, sy, 0.14), mat=mats["steel"], bevel=0.004, segs=1)
        fz = 0.23 + idx * 0.03
        kit.box(f"Sol3Frame_{idx}", (0.24, 0.74, 0.028), (px, 0.0, fz), rot=(0.0, tilt, 0.0), mat=mats["steel"], bevel=0.006, segs=1)
        kit.box(f"Sol3Glass_{idx}", (0.205, 0.70, 0.014), (px + 0.008, 0.0, fz + 0.015), rot=(0.0, tilt, 0.0), mat=mats["solar_cell"], bevel=0.002, segs=1)

    add_shadow_catcher(size=2.5)
    key = "solar_lv3"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_wind_lv3_frame(f_idx):
    log_w, log_h, origin_x, origin_y = 136, 192, 68, 142
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.cyl("Wind3Foot", r=0.40, r2=0.34, depth=0.08, loc=(0.0, 0.0, 0.04), mat=mats["alloy_dark"], verts=8, smooth=False)
    kit.cyl("Wind3Collar", r=0.18, r2=0.13, depth=0.14, loc=(0.0, 0.0, 0.13), mat=mats["steel"], verts=14)
    kit.cyl("Wind3Mast", r=0.088, r2=0.052, depth=0.88, loc=(0.0, 0.0, 0.56), mat=mats["white_paint"], verts=16)

    nac_z = 1.00
    kit.box("Wind3Nacelle", (0.34, 0.16, 0.14), (-0.03, 0.0, nac_z), mat=mats["white_paint"], bevel=0.028, segs=2)
    kit.box("Wind3Fin", (0.08, 0.10, 0.10), (-0.18, 0.0, nac_z + 0.05), mat=mats["max_trim"], bevel=0.008, segs=1)
    kit.cyl("Wind3Hub", r=0.068, r2=0.028, depth=0.12, loc=(0.18, 0.0, nac_z), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["alloy_dark"], verts=14)

    pivot = bpy.data.objects.new("Wind3RotorPivot", None)
    pivot.location = (0.17, 0.0, nac_z)
    bpy.context.scene.collection.objects.link(pivot)
    for k in range(3):
        ang = k * (math.pi * 2.0 / 3.0)
        b_arm = bpy.data.objects.new(f"Blade3Arm_{k}", None)
        b_arm.parent = pivot
        b_arm.rotation_euler = (ang, 0.0, 0.0)
        bpy.context.scene.collection.objects.link(b_arm)
        make_parented(kit.box(f"Blade3_{k}", (0.028, 0.068, 0.40), (0.0, 0.0, 0.24), rot=(0.0, 0.0, 0.18), mat=mats["white_paint"], bevel=0.006, segs=1), b_arm)
        make_parented(kit.box(f"Blade3Tip_{k}", (0.026, 0.056, 0.075), (0.0, 0.0, 0.44), rot=(0.0, 0.0, 0.18), mat=mats["max_trim"], bevel=0.004, segs=1), b_arm)

    pivot.rotation_euler = (math.radians(f_idx * 30.0), 0.0, 0.0)

    add_shadow_catcher(size=2.9)
    key = f"wind_lv3_f{f_idx}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_battery_lv1():
    log_w, log_h, origin_x, origin_y = 120, 124, 60, 78
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("Batt1Pad", (0.68, 0.68, 0.045), (0.0, 0.0, 0.022), mat=mats["hesco"], bevel=0.012, segs=2)
    kit.box("Batt1Box", (0.38, 0.46, 0.24), (0.0, 0.0, 0.16), mat=mats["steel"], bevel=0.016, segs=2)
    kit.box("Batt1Cap", (0.34, 0.42, 0.03), (0.0, 0.0, 0.29), mat=mats["gunmetal"], bevel=0.006, segs=1)
    kit.box("Batt1GlowX", (0.02, 0.18, 0.10), (0.188, 0.0, 0.17), mat=mats["cyan"], bevel=0.003, segs=1)
    kit.box("Batt1GlowY", (0.18, 0.02, 0.10), (0.0, -0.228, 0.17), mat=mats["cyan"], bevel=0.003, segs=1)

    add_shadow_catcher(size=2.3)
    key = "battery_lv1"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_battery_lv3():
    log_w, log_h, origin_x, origin_y = 124, 136, 62, 90
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("Batt3Pad", (0.88, 0.88, 0.06), (0.0, 0.0, 0.03), mat=mats["alloy_dark"], bevel=0.016, segs=2)
    for k, (bx, by) in enumerate(((-0.20, -0.18), (0.20, -0.18), (0.0, 0.18))):
        kit.cyl(f"CoreCol_{k}", r=0.14, r2=0.12, depth=0.46, loc=(bx, by, 0.28), mat=mats["steel"], verts=12)
        kit.cyl(f"CoreGlow_{k}", r=0.15, depth=0.22, loc=(bx, by, 0.28), mat=mats["cyan"], verts=16, smooth=True)
        kit.cyl(f"CoreCap_{k}", r=0.155, depth=0.05, loc=(bx, by, 0.52), mat=mats["copper"], verts=14)
    kit.cyl("Batt3CrownRing", r=0.26, depth=0.025, loc=(0.0, 0.0, 0.44), mat=mats["copper"], verts=18)

    add_shadow_catcher(size=2.5)
    key = "battery_lv3"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_field_tent_lv3():
    log_w, log_h, origin_x, origin_y = 128, 140, 64, 92
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("BarrackPad", (0.88, 0.88, 0.05), (0.0, 0.0, 0.025), mat=mats["hesco"], bevel=0.014, segs=2)
    kit.box("BarrackL1", (0.68, 0.62, 0.26), (0.0, 0.0, 0.175), mat=mats["olive"], bevel=0.016, segs=2)
    kit.box("BarrackL2", (0.58, 0.50, 0.22), (-0.04, 0.04, 0.415), mat=mats["steel"], bevel=0.016, segs=2)
    kit.box("BarrackRoof", (0.60, 0.52, 0.035), (-0.04, 0.04, 0.54), mat=mats["gunmetal"], bevel=0.008, segs=1)
    # Warm amber windows (zero cyan!)
    for lz in (0.19, 0.42):
        kit.box(f"BarrackWinX_{lz}", (0.02, 0.28, 0.07), (0.335 if lz < 0.3 else 0.245, 0.0, lz), mat=mats["amber"], bevel=0.003, segs=1)
        kit.box(f"BarrackWinY_{lz}", (0.28, 0.02, 0.07), (0.0, -0.305 if lz < 0.3 else -0.205, lz), mat=mats["amber"], bevel=0.003, segs=1)

    add_shadow_catcher(size=2.5)
    key = "field_tent_lv3"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_supply_workshop_lv2():
    log_w, log_h, origin_x, origin_y = 128, 136, 64, 88
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("DepotPad", (0.88, 0.88, 0.05), (0.0, 0.0, 0.025), mat=mats["hesco"], bevel=0.014, segs=2)
    kit.box("DepotHall", (0.70, 0.64, 0.38), (-0.04, 0.04, 0.235), mat=mats["steel"], bevel=0.016, segs=2)
    kit.box("DepotRoof", (0.74, 0.68, 0.05), (-0.04, 0.04, 0.445), mat=mats["olive"], bevel=0.010, segs=2)
    kit.box("DepotHvac", (0.24, 0.20, 0.09), (-0.14, 0.14, 0.51), mat=mats["gunmetal"], bevel=0.008, segs=2)
    for sx in (-0.18, 0.10):
        kit.box(f"DepotDoor_{sx}", (0.20, 0.03, 0.24), (sx, -0.285, 0.17), mat=mats["gunmetal"], bevel=0.005, segs=1)
        kit.box(f"DepotHaz_{sx}", (0.22, 0.02, 0.028), (sx, -0.298, 0.30), mat=mats["hazard"], bevel=0.002, segs=1)
    kit.box("DepotCrate", (0.20, 0.20, 0.16), (0.31, -0.24, 0.13), mat=mats["wood"], bevel=0.008, segs=2)

    add_shadow_catcher(size=2.5)
    key = "supply_workshop_lv2"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_research_lab_lv2():
    log_w, log_h, origin_x, origin_y = 128, 140, 64, 92
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("Lab2Pad", (0.88, 0.88, 0.05), (0.0, 0.0, 0.025), mat=mats["hesco"], bevel=0.014, segs=2)
    kit.box("Lab2Base", (0.72, 0.68, 0.34), (0.0, 0.0, 0.22), mat=mats["white_paint"], bevel=0.020, segs=2)
    kit.box("Lab2Upper", (0.48, 0.44, 0.18), (-0.06, 0.06, 0.46), mat=mats["steel"], bevel=0.014, segs=2)
    kit.box("Lab2WinX", (0.025, 0.38, 0.11), (0.355, 0.0, 0.24), mat=mats["rp_purple"], bevel=0.004, segs=1)
    kit.box("Lab2WinY", (0.38, 0.025, 0.11), (0.0, -0.335, 0.24), mat=mats["rp_purple"], bevel=0.004, segs=1)
    for dy in (-0.10, 0.14):
        kit.cyl(f"Lab2Dome_{dy}", r=0.10, r2=0.05, depth=0.07, loc=(-0.12, dy, 0.58), mat=mats["rp_purple"], verts=14)
    _add_roof_dish((0.18, -0.14, 0.39), 0.3, mats, scale=1.15)

    add_shadow_catcher(size=2.5)
    key = "research_lab_lv2"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_repair_bay_lv3():
    log_w, log_h, origin_x, origin_y = 128, 140, 64, 92
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_building_materials()

    kit.box("Rep3Pad", (0.88, 0.88, 0.05), (0.0, 0.0, 0.025), mat=mats["alloy_dark"], bevel=0.014, segs=2)
    kit.cyl("Rep3RingBase", r=0.31, depth=0.024, loc=(0.0, 0.0, 0.06), mat=mats["gunmetal"], verts=20)
    kit.cyl("Rep3NanoRing", r=0.26, depth=0.016, loc=(0.0, 0.0, 0.068), mat=mats["heal_green"], verts=20)
    for sx in (-0.20, 0.20):
        for sy in (-0.30, 0.30):
            kit.box(f"Rep3Col_{sx}_{sy}", (0.10, 0.08, 0.50), (sx, sy, 0.29), mat=mats["steel"], bevel=0.008, segs=2)
        kit.box(f"Rep3Arch_{sx}", (0.12, 0.70, 0.08), (sx, 0.0, 0.54), mat=mats["gunmetal"], bevel=0.008, segs=2)
    # Hovering green nano-repair drone in bay center
    kit.box("Rep3Drone", (0.20, 0.20, 0.09), (0.0, 0.0, 0.38), mat=mats["alloy_dark"], bevel=0.016, segs=2)
    kit.cyl("Rep3DroneCore", r=0.085, depth=0.05, loc=(0.0, 0.0, 0.43), mat=mats["heal_green"], verts=14)
    kit.cyl("Rep3TopBeacon", r=0.055, depth=0.06, loc=(-0.20, 0.0, 0.60), mat=mats["heal_green"], verts=14)

    add_shadow_catcher(size=2.5)
    key = "repair_bay_lv3"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def load_existing_manifest():
    if not os.path.exists(JS_OUT):
        return {}
    try:
        txt = open(JS_OUT, encoding="utf-8").read()
        marker = "ZS.MINIATURE_PILOT_BUILDINGS = "
        return json.loads(txt[txt.index(marker) + len(marker):].rstrip().rstrip(";\n\r "))
    except Exception:
        return {}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only_mode = None
    if "--only" in argv:
        idx = argv.index("--only")
        if idx + 1 < len(argv):
            only_mode = argv[idx + 1]

    os.makedirs(OUT_DIR, exist_ok=True)
    manifest = load_existing_manifest() if only_mode in ("step4", "step5", "step7") else {}

    if only_mode not in ("step4", "step5", "step7"):
        for mask in range(16):
            print(f"[PilotBldg] Rendering wall_m{mask}...", flush=True)
            manifest[f"wall_m{mask}"] = render_wall_mask(mask)

        for d in range(8):
            print(f"[PilotBldg] Rendering vulcan_d{d}...", flush=True)
            manifest[f"vulcan_d{d}"] = render_vulcan_dir(d)

        for d in range(8):
            print(f"[PilotBldg] Rendering missile_d{d}...", flush=True)
            manifest[f"missile_d{d}"] = render_missile_dir(d)

    if only_mode not in ("step5", "step7"):
        for lv in range(1, 6):
            print(f"[PilotBldg] Rendering hq_lv{lv}...", flush=True)
            manifest[f"hq_lv{lv}"] = render_hq_level(lv)

        for orient in ("ns", "ew"):
            print(f"[PilotBldg] Rendering gate_{orient}...", flush=True)
            manifest[f"gate_{orient}"] = render_tactical_gate(orient)

        print("[PilotBldg] Rendering razor_pad...", flush=True)
        manifest["razor_pad"] = render_razor_pad()

        for d in range(8):
            print(f"[PilotBldg] Rendering rifle_d{d}...", flush=True)
            manifest[f"rifle_d{d}"] = render_rifle_bunker_dir(d)

        for d in range(8):
            print(f"[PilotBldg] Rendering shotgun_d{d}...", flush=True)
            manifest[f"shotgun_d{d}"] = render_shotgun_post_dir(d)

        for d in range(8):
            print(f"[PilotBldg] Rendering sniper_d{d}...", flush=True)
            manifest[f"sniper_d{d}"] = render_sniper_tower_dir(d)

        print("[PilotBldg] Rendering emp_coil...", flush=True)
        manifest["emp_coil"] = render_emp_coil()

        print("[PilotBldg] Rendering solar_array...", flush=True)
        manifest["solar_array"] = render_solar_array()

    if only_mode in (None, "step5"):
        for f_idx in range(4):
            print(f"[PilotBldg] Rendering wind_f{f_idx}...", flush=True)
            manifest[f"wind_f{f_idx}"] = render_wind_turbine_frame(f_idx)

        for key, fn in (
            ("battery_bank", render_battery_bank),
            ("field_tent", render_field_tent),
            ("supply_workshop", render_supply_workshop),
            ("research_lab", render_research_lab),
            ("repair_bay", render_repair_bay),
            ("gas_heater", render_gas_heater),
            ("led_floodlight", render_led_floodlight),
            ("urban_planter", render_urban_planter),
            ("vending_machine", render_vending_machine),
            ("lounge_set", render_lounge_set),
            ("arcade_neon", render_arcade_neon),
            ("boss_trophy", render_boss_trophy),
        ):
            print(f"[PilotBldg] Rendering {key}...", flush=True)
            manifest[key] = fn()

    if only_mode in (None, "step7"):
        for mask in range(16):
            print(f"[PilotBldg] Rendering wall_lv1_m{mask}...", flush=True)
            manifest[f"wall_lv1_m{mask}"] = render_wall_lv1_mask(mask)

        for mask in range(16):
            print(f"[PilotBldg] Rendering wall_lv3_m{mask}...", flush=True)
            manifest[f"wall_lv3_m{mask}"] = render_wall_lv3_mask(mask)

        for orient in ("ns", "ew"):
            print(f"[PilotBldg] Rendering gate_lv1_{orient}...", flush=True)
            manifest[f"gate_lv1_{orient}"] = render_gate_lv1(orient)
            print(f"[PilotBldg] Rendering gate_lv3_{orient}...", flush=True)
            manifest[f"gate_lv3_{orient}"] = render_gate_lv3(orient)

        for f_idx in range(4):
            print(f"[PilotBldg] Rendering wind_lv3_f{f_idx}...", flush=True)
            manifest[f"wind_lv3_f{f_idx}"] = render_wind_lv3_frame(f_idx)

        for key, fn in (
            ("solar_lv1", render_solar_lv1),
            ("solar_lv3", render_solar_lv3),
            ("battery_lv1", render_battery_lv1),
            ("battery_lv3", render_battery_lv3),
            ("field_tent_lv3", render_field_tent_lv3),
            ("supply_workshop_lv2", render_supply_workshop_lv2),
            ("research_lab_lv2", render_research_lab_lv2),
            ("repair_bay_lv3", render_repair_bay_lv3),
        ):
            print(f"[PilotBldg] Rendering {key}...", flush=True)
            manifest[key] = fn()

    js_out = (
        "window.ZS = window.ZS || {};\n"
        "ZS.MINIATURE_PILOT_BUILDINGS = "
        + json.dumps(manifest, indent=2, ensure_ascii=False)
        + ";\n"
    )
    with open(JS_OUT, "w", encoding="utf-8") as f:
        f.write(js_out)
    print(f"[PilotBldg] Wrote {len(manifest)} sprites -> {JS_OUT}", flush=True)


if __name__ == "__main__":
    main()
