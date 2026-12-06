"""#153 step 6: pre-render all 7 infected archetypes as 8-dir x 3-frame WebP sprite sheets.

Usage (cwd = worktree root so Cycles caches stay local and can be removed):
  Set-Location .worktrees/exp-blender-miniature
  blender --background --python tools/blender/render_pilot_units_153.py

Generates:
  assets/miniature/pilot153/units/{walker,runner,brute,spitter,leaper,shocker,boss}.webp
  js/miniature-pilot-units.js
"""

import bpy
import json
import math
import os
import sys
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import miniature_kit as kit  # noqa: E402
import zombie_builder_153  # noqa: E402

REPO = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO, "assets", "miniature", "pilot153", "units")
JS_OUT = os.path.join(REPO, "js", "miniature-pilot-units.js")
ASSET_REL = "assets/miniature/pilot153/units/"
SPRITE_SCALE = 4  # 4x supersampled WebP RGBA (crisp at maxZoom 2.50 + HiDPI)


SPECS = {
    "walker":  {"logW": 68,  "logH": 76,  "originX": 34, "originY": 56, "scale": 1.00},
    "runner":  {"logW": 68,  "logH": 76,  "originX": 34, "originY": 56, "scale": 0.94},
    "brute":   {"logW": 68,  "logH": 76,  "originX": 34, "originY": 56, "scale": 1.24},
    "spitter": {"logW": 68,  "logH": 76,  "originX": 34, "originY": 56, "scale": 1.04},
    "leaper":  {"logW": 68,  "logH": 76,  "originX": 34, "originY": 56, "scale": 0.96},
    "shocker": {"logW": 68,  "logH": 76,  "originX": 34, "originY": 56, "scale": 1.14},
    "boss":    {"logW": 104, "logH": 116, "originX": 52, "originY": 86, "scale": 1.62},
}


def make_matte_mat(name, hex_dark, hex_light, rough=0.78, metallic=0.0):
    mat, nb, bsdf = kit.new_material(name)
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 5.5, 2.0), 0.30, 0.70), kit.hex_lin(hex_dark), kit.hex_lin(hex_light))
    ao = nb.ao(0.12, samples=8)
    col = nb.mix(nb.mr(ao, 0.0, 1.0, 0.45, 0.0), col, (0.03, 0.03, 0.03, 1.0))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", rough)
    kit.bsdf_set(bsdf, "Metallic", metallic)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.25)
    return mat


def make_emissive_mat(name, hex_col, strength=2.8):
    mat, nb, bsdf = kit.new_material(name)
    c = kit.hex_lin(hex_col)
    nb._in(bsdf.inputs["Base Color"], c)
    kit.bsdf_set(bsdf, "Roughness", 0.25)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), c)
    kit.bsdf_set(bsdf, "Emission Strength", strength)
    return mat


def build_unit_materials(z_type):
    m = {
        "cloth_dark": make_matte_mat(f"{z_type}_DarkCloth", "#1E1921", "#2D2632", rough=0.88),
        "steel": make_matte_mat(f"{z_type}_Steel", "#2C323B", "#464F5C", rough=0.45, metallic=0.60),
    }
    if z_type == "walker":
        m["coat"] = make_matte_mat("W_Coat", "#51142D", "#7A2346", rough=0.84)
        m["skin"] = make_matte_mat("W_Skin", "#B89397", "#DEC0C4", rough=0.74)
        m["eye"] = make_emissive_mat("W_Eye", "#FF4D6D", 3.0)
    elif z_type == "runner":
        m["coat"] = make_matte_mat("R_Coat", "#751322", "#AA2337", rough=0.80)
        m["skin"] = make_matte_mat("R_Skin", "#CCAFA4", "#EDD4CA", rough=0.72)
        m["accent"] = make_matte_mat("R_Accent", "#CC6B42", "#FF9466", rough=0.68)
        m["eye"] = make_emissive_mat("R_Eye", "#FFB347", 3.2)
    elif z_type == "brute":
        m["coat"] = make_matte_mat("Br_Coat", "#2B0B1E", "#4A1634", rough=0.72)
        m["armor"] = make_matte_mat("Br_Armor", "#8F4F6C", "#C97A9E", rough=0.44, metallic=0.45)
        m["skin"] = make_matte_mat("Br_Skin", "#AD8498", "#D7AEC2", rough=0.74)
        m["eye"] = make_emissive_mat("Br_Eye", "#FF4D6D", 3.2)
    elif z_type == "spitter":
        m["coat"] = make_matte_mat("Sp_Coat", "#381533", "#5C2754", rough=0.84)
        m["skin"] = make_matte_mat("Sp_Skin", "#BFA796", "#E5D0BF", rough=0.74)
        m["sac"] = make_emissive_mat("Sp_Sac", "#A9DE2C", 2.1)
        m["eye"] = make_emissive_mat("Sp_Eye", "#C8F542", 3.2)
    elif z_type == "leaper":
        m["coat"] = make_matte_mat("Lp_Coat", "#591727", "#88283F", rough=0.78)
        m["skin"] = make_matte_mat("Lp_Skin", "#C8ACA2", "#EDD2C8", rough=0.72)
        m["bone"] = make_matte_mat("Lp_Bone", "#C9BEA9", "#F4EBDD", rough=0.58)
        m["eye"] = make_emissive_mat("Lp_Eye", "#FF4D6D", 3.4)
    elif z_type == "shocker":
        m["coat"] = make_matte_mat("Sh_Coat", "#20123A", "#3B2466", rough=0.74)
        m["pack"] = make_matte_mat("Sh_Pack", "#2C1E48", "#4B3875", rough=0.50, metallic=0.38)
        m["skin"] = make_matte_mat("Sh_Skin", "#B0A2C2", "#D9CCE8", rough=0.74)
        m["coil"] = make_emissive_mat("Sh_Coil", "#B26BFF", 2.6)
        m["eye"] = make_emissive_mat("Sh_Spark", "#FFE14D", 3.5)
    elif z_type == "boss":
        m["coat"] = make_matte_mat("Bs_Coat", "#3F0B3F", "#6B196B", rough=0.72)
        m["skin"] = make_matte_mat("Bs_Skin", "#CCA8D4", "#F2D2FA", rough=0.70)
        m["crystal"] = make_emissive_mat("Bs_Crystal", "#E040FB", 2.9)
        m["eye"] = make_emissive_mat("Bs_Eye", "#FF4D6D", 3.6)
    return m


def _empty(name, parent, loc=(0.0, 0.0, 0.0)):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    return ob


def _attach(obj, parent):
    obj.parent = parent
    return obj


def setup_unit_scene(log_w, log_h, origin_y, samples=64):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit.reset_material_cache()
    scene = bpy.context.scene
    kit.setup_render(scene, samples=samples)
    kit.setup_lights(scene)
    kit.set_output(scene, fmt="PNG", quality=95, rgba=True)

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

    # Small ground contact shadow catcher
    bpy.ops.mesh.primitive_plane_add(size=1.8, location=(0.0, 0.0, 0.0))
    sc = bpy.context.active_object
    sc.is_shadow_catcher = True
    return scene


def build_zombie_rig(z_type, mats, sc):
    """Articulated miniature infected figurine facing local +X with animated limb pivots."""
    root = _empty("RootPivot", None, (0.0, 0.0, 0.0))

    is_quad = (z_type == "leaper")
    is_boss = (z_type == "boss")
    is_brute = (z_type == "brute")

    hip_z = 0.21 * sc if not is_quad else 0.16 * sc
    torso_piv = _empty("TorsoPiv", root, (0.0, 0.0, hip_z))

    leg_l = _empty("LegL", root, (0.0, 0.075 * sc, hip_z))
    leg_r = _empty("LegR", root, (0.0, -0.075 * sc, hip_z))
    arm_l = _empty("ArmL", torso_piv, (0.02 * sc, 0.145 * sc, 0.19 * sc))
    arm_r = _empty("ArmR", torso_piv, (0.02 * sc, -0.145 * sc, 0.19 * sc))

    # Legs (two heavy miniature boots/trousers)
    leg_w = 0.095 * sc if (is_brute or is_boss) else 0.076 * sc
    leg_len = hip_z * 0.96
    _attach(kit.box("LegMeshL", (leg_w, leg_w, leg_len), (0.0, 0.0, -leg_len * 0.5), mat=mats["cloth_dark"], bevel=0.015 * sc, segs=2), leg_l)
    _attach(kit.box("LegMeshR", (leg_w, leg_w, leg_len), (0.0, 0.0, -leg_len * 0.5), mat=mats["cloth_dark"], bevel=0.015 * sc, segs=2), leg_r)

    # Torso dimensions tailored by archetype silhouette
    if is_quad:
        t_sx, t_sy, t_sz = 0.26 * sc, 0.20 * sc, 0.16 * sc
        torso_loc = (0.03 * sc, 0.0, 0.07 * sc)
        torso_lean = (0.0, 0.52, 0.0)
    elif z_type == "runner":
        t_sx, t_sy, t_sz = 0.16 * sc, 0.21 * sc, 0.23 * sc
        torso_loc = (0.02 * sc, 0.0, 0.12 * sc)
        torso_lean = (0.0, 0.34, 0.0)
    elif is_brute or is_boss:
        t_sx, t_sy, t_sz = (0.24 * sc, 0.30 * sc, 0.28 * sc)
        torso_loc = (0.0, 0.0, 0.15 * sc)
        torso_lean = (0.0, 0.12, 0.0)
    else:
        t_sx, t_sy, t_sz = (0.17 * sc, 0.23 * sc, 0.24 * sc)
        torso_loc = (0.0, 0.0, 0.12 * sc)
        torso_lean = (0.0, 0.20 if z_type == "spitter" else 0.12, 0.0)

    _attach(kit.box("Torso", (t_sx, t_sy, t_sz), torso_loc, rot=torso_lean, mat=mats["coat"], bevel=0.028 * sc, segs=2, taper_top=(1.08, 1.08)), torso_piv)

    # Head + glowing twin eyes facing +X
    hd_w = 0.17 * sc if not (is_brute or is_boss) else 0.19 * sc
    hd_loc = (0.11 * sc if (is_quad or z_type == "runner") else 0.04 * sc, 0.0, t_sz + 0.08 * sc if not is_quad else 0.16 * sc)
    _attach(kit.box("Head", (hd_w, hd_w * 0.96, hd_w * 1.04), hd_loc, mat=mats["skin"], bevel=0.032 * sc, segs=2), torso_piv)
    for ey in (-0.040 * sc, 0.040 * sc):
        _attach(kit.box(f"Eye_{ey:.2f}", (0.026 * sc, 0.034 * sc, 0.028 * sc), (hd_loc[0] + hd_w * 0.46, ey, hd_loc[2] + 0.012 * sc), mat=mats["eye"], bevel=0.004 * sc, segs=1), torso_piv)

    # Arms reaching forward (+X)
    arm_w = 0.085 * sc if (is_brute or is_boss) else 0.064 * sc
    arm_len = 0.23 * sc if not is_quad else 0.26 * sc
    _attach(kit.box("ArmMeshL", (arm_len, arm_w, arm_w), (arm_len * 0.42, 0.0, -0.02 * sc), rot=(0.0, 0.22, 0.0), mat=mats["coat"], bevel=0.015 * sc, segs=2), arm_l)
    _attach(kit.box("HandL", (0.07 * sc, arm_w * 0.9, arm_w * 0.9), (arm_len * 0.88, 0.0, -0.04 * sc), mat=mats["skin"], bevel=0.012 * sc, segs=1), arm_l)

    r_arm_scale = 1.35 if is_boss else 1.0
    _attach(kit.box("ArmMeshR", (arm_len * r_arm_scale, arm_w * r_arm_scale, arm_w * r_arm_scale), (arm_len * 0.42 * r_arm_scale, 0.0, -0.02 * sc), rot=(0.0, 0.22, 0.0), mat=mats["coat"], bevel=0.015 * sc, segs=2), arm_r)
    _attach(kit.box("HandR", (0.09 * sc * r_arm_scale, arm_w * r_arm_scale, arm_w * r_arm_scale), (arm_len * 0.88 * r_arm_scale, 0.0, -0.04 * sc), mat=mats["crystal"] if is_boss else mats["skin"], bevel=0.012 * sc, segs=1), arm_r)

    # Archetype silhouettes (unmistakable at 0.7x overview zoom!)
    if z_type == "runner":
        _attach(kit.box("RunnerStripe", (0.14 * sc, 0.23 * sc, 0.06 * sc), (0.02 * sc, 0.0, 0.20 * sc), rot=torso_lean, mat=mats["accent"], bevel=0.012 * sc, segs=1), torso_piv)
    elif z_type == "brute":
        # Riot helmet + massive rose-steel shoulder pauldrons & chest plate
        _attach(kit.box("BruteHelmet", (hd_w * 1.15, hd_w * 1.12, hd_w * 0.65), (hd_loc[0], 0.0, hd_loc[2] + 0.05 * sc), mat=mats["armor"], bevel=0.024 * sc, segs=2), torso_piv)
        _attach(kit.box("BruteVest", (t_sx * 1.12, t_sy * 1.08, t_sz * 0.72), (0.01 * sc, 0.0, 0.16 * sc), mat=mats["armor"], bevel=0.022 * sc, segs=2), torso_piv)
        for sy in (-0.17 * sc, 0.17 * sc):
            _attach(kit.box(f"Pauldron_{sy:.2f}", (0.14 * sc, 0.11 * sc, 0.12 * sc), (0.0, sy, 0.23 * sc), mat=mats["armor"], bevel=0.020 * sc, segs=2), torso_piv)
    elif z_type == "spitter":
        # Huge glowing acid-green dorsal bile sac bulging on back
        _attach(kit.boulder("BileSac1", (0.24 * sc, 0.24 * sc, 0.24 * sc), 51, mats["sac"], cuts=8, cut_d=0.6, subsurf=1), torso_piv).location = (-0.10 * sc, 0.0, 0.21 * sc)
        _attach(kit.boulder("BileSac2", (0.14 * sc, 0.16 * sc, 0.14 * sc), 52, mats["sac"], cuts=6, cut_d=0.6, subsurf=1), torso_piv).location = (-0.12 * sc, 0.07 * sc, 0.11 * sc)
    elif z_type == "leaper":
        # Bone dorsal blades + extended fore-claws
        for k, bx in enumerate((-0.07 * sc, 0.01 * sc, 0.08 * sc)):
            _attach(kit.cyl(f"Spine_{k}", r=0.032 * sc, r2=0.005 * sc, depth=0.14 * sc, loc=(bx, 0.0, 0.20 * sc), rot=(0.0, -0.45, 0.0), mat=mats["bone"], verts=6, smooth=False), torso_piv)
        for side, arm_p in (("L", arm_l), ("R", arm_r)):
            _attach(kit.cyl(f"Claw_{side}", r=0.022 * sc, r2=0.003 * sc, depth=0.14 * sc, loc=(arm_len * 1.05, 0.0, -0.05 * sc), rot=(0.0, math.pi * 0.52, 0.0), mat=mats["bone"], verts=6, smooth=False), arm_p)
    elif z_type == "shocker":
        # Twin high-voltage EMP capacitor rods on backpack (violet coils + yellow sparks, zero cyan!)
        _attach(kit.box("EmpPack", (0.12 * sc, 0.22 * sc, 0.22 * sc), (-0.12 * sc, 0.0, 0.16 * sc), mat=mats["pack"], bevel=0.014 * sc, segs=2), torso_piv)
        for sy in (-0.075 * sc, 0.075 * sc):
            _attach(kit.cyl(f"Rod_{sy:.2f}", r=0.022 * sc, r2=0.016 * sc, depth=0.22 * sc, loc=(-0.13 * sc, sy, 0.34 * sc), mat=mats["steel"], verts=10), torso_piv)
            _attach(kit.cyl(f"Coil_{sy:.2f}", r=0.036 * sc, depth=0.05 * sc, loc=(-0.13 * sc, sy, 0.30 * sc), mat=mats["coil"], verts=12), torso_piv)
            _attach(kit.cyl(f"Spark_{sy:.2f}", r=0.030 * sc, depth=0.036 * sc, loc=(-0.13 * sc, sy, 0.45 * sc), mat=mats["eye"], verts=10), torso_piv)
    elif z_type == "boss":
        # Glowing magenta chest core + jagged dorsal titan crystals
        _attach(kit.box("BossChestCore", (0.04 * sc, 0.14 * sc, 0.12 * sc), (0.12 * sc, 0.0, 0.16 * sc), mat=mats["crystal"], bevel=0.008 * sc, segs=1), torso_piv)
        for k, (bx, by, bz, tilt) in enumerate(((-0.10, 0.0, 0.34, -0.35), (-0.13, -0.09, 0.28, -0.45), (-0.13, 0.09, 0.28, -0.45), (-0.02, -0.13, 0.30, -0.25), (-0.02, 0.13, 0.30, -0.25))):
            _attach(kit.cyl(f"BossCrystal_{k}", r=0.048 * sc, r2=0.008 * sc, depth=0.24 * sc, loc=(bx * sc, by * sc, bz * sc), rot=(0.0, tilt, 0.0), mat=mats["crystal"], verts=5, smooth=False), torso_piv)

    return {"root": root, "torso": torso_piv, "leg_l": leg_l, "leg_r": leg_r, "arm_l": arm_l, "arm_r": arm_r, "hip_z": hip_z}


def apply_pose(rig, z_type, dir_idx, frame_idx):
    # frame_idx: 0 (left stride fwd), 1 (neutral), 2 (right stride fwd)
    stride = -1.0 if frame_idx == 0 else (1.0 if frame_idx == 2 else 0.0)
    swing = 0.58 if z_type in ("runner", "leaper") else (0.38 if z_type in ("brute", "boss") else 0.46)
    bob = abs(stride) * 0.022

    rig["root"].rotation_euler = (0.0, 0.0, -dir_idx * (math.pi * 0.25))
    rig["root"].location = (0.0, 0.0, bob)
    rig["leg_l"].rotation_euler = (0.0, stride * swing, 0.0)
    rig["leg_r"].rotation_euler = (0.0, -stride * swing, 0.0)
    rig["arm_l"].rotation_euler = (0.0, -stride * swing * 0.55, 0.0)
    rig["arm_r"].rotation_euler = (0.0, stride * swing * 0.55, 0.0)
    rig["torso"].rotation_euler = (stride * 0.05, 0.0, stride * 0.07)


def render_archetype_sheet(z_type):
    sp = SPECS[z_type]
    log_w, log_h, origin_x, origin_y = sp["logW"], sp["logH"], sp["originX"], sp["originY"]
    cell_w = int(log_w * SPRITE_SCALE)
    cell_h = int(log_h * SPRITE_SCALE)
    cols, rows = 8, 3

    scene = setup_unit_scene(log_w, log_h, origin_y, samples=64)
    mats = zombie_builder_153.build_unit_materials(z_type)
    rig = zombie_builder_153.build_zombie_rig(z_type, mats, sp["scale"])

    tmp_png = os.path.join(OUT_DIR, f"_tmp_{z_type}.png")
    sheet = np.zeros((rows * cell_h, cols * cell_w, 4), dtype=np.float32)

    for f_idx in range(rows):
        for d_idx in range(cols):
            zombie_builder_153.apply_pose(rig, z_type, d_idx, f_idx)
            scene.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)

            img = bpy.data.images.load(tmp_png)
            img.colorspace_settings.name = "Non-Color"
            buf = np.empty(cell_w * cell_h * 4, dtype=np.float32)
            img.pixels.foreach_get(buf)
            bpy.data.images.remove(img)
            cell_arr = buf.reshape((cell_h, cell_w, 4))

            # Blender bottom-up rows: canvas row 0 (f=0) belongs at the top of the Blender buffer
            r_bl = rows - 1 - f_idx
            y0, y1 = r_bl * cell_h, (r_bl + 1) * cell_h
            x0, x1 = d_idx * cell_w, (d_idx + 1) * cell_w
            sheet[y0:y1, x0:x1, :] = cell_arr

    if os.path.exists(tmp_png):
        os.remove(tmp_png)

    total_w = cols * cell_w
    total_h = rows * cell_h
    out_img = bpy.data.images.new(f"Sheet_{z_type}", total_w, total_h, alpha=True)
    out_img.colorspace_settings.name = "Non-Color"
    out_img.pixels.foreach_set(sheet.ravel())

    out_path = os.path.join(OUT_DIR, f"{z_type}.webp")
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.quality = 92
    out_img.filepath_raw = out_path
    out_img.file_format = "WEBP"
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"[PilotUnits] Wrote {out_path} ({total_w}x{total_h})", flush=True)

    return {
        "src": ASSET_REL + f"{z_type}.webp",
        "cols": cols,
        "rows": rows,
        "cellW": cell_w,
        "cellH": cell_h,
        "logW": log_w,
        "logH": log_h,
        "originX": origin_x,
        "originY": origin_y,
    }


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    manifest = {}
    for z_type in ("walker", "runner", "brute", "spitter", "leaper", "shocker", "boss"):
        print(f"[PilotUnits] Rendering {z_type} (8x3 poses)...", flush=True)
        manifest[z_type] = render_archetype_sheet(z_type)

    js_out = (
        "window.ZS = window.ZS || {};\n"
        "ZS.MINIATURE_PILOT_UNITS = "
        + json.dumps(manifest, indent=2, ensure_ascii=False)
        + ";\n"
    )
    with open(JS_OUT, "w", encoding="utf-8") as f:
        f.write(js_out)
    print(f"[PilotUnits] Wrote {len(manifest)} atlases -> {JS_OUT}", flush=True)


if __name__ == "__main__":
    main()
