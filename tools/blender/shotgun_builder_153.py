"""High-detail #153 Shotgun Post (Lv.1~3 x 8 dirs) procedural miniature builder.

Faithful to share/design/shotgun_post/shotgun_post_lv1..3_concept.jpg:
  - Fixed concrete pad ('01'..'03'), sandbags/HESCO/bastion shields & stairs, warm post lamps;
    rotating chibi breachers with pump/drum shotguns in 8 directions d0..d7.
  - Semantic color: Unpowered combat unit -> ZERO #5EF2FF cyan; warm #FF8C1A amber lights/visors.
  - Dimensions: 124x118 logical px -> 496x472 native 4x WebP.
"""

import math
import os
import bpy

import miniature_kit as kit
import battery_builder_153 as shared
import rifle_builder_153 as combat


def _add_post_lamp(name, base_xyz, height, mats, caged=False):
    x, y, z0 = base_xyz
    kit.cyl(f"{name}_Pole", r=0.015, depth=height, loc=(x, y, z0 + height * 0.5), mat=mats["steel_grey"], verts=10)
    if caged:
        kit.box(f"{name}_Head", (0.068, 0.072, 0.066), (x, y, z0 + height + 0.025), mat=mats["dark_steel"], bevel=0.008, segs=1)
        kit.cyl(f"{name}_Lens", r=0.028, depth=0.020, loc=(x + 0.032, y, z0 + height + 0.025), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["amber"], verts=12)
        shared.add_point_light(f"{name}_Pt", (x + 0.08, y - 0.04, z0 + height + 0.02), color=(1.0, 0.65, 0.22), energy=0.80, radius=0.06)
    else:
        kit.cyl(f"{name}_Bulb", r=0.026, depth=0.054, loc=(x, y, z0 + height + 0.025), mat=mats["amber"], verts=10)
        kit.cyl(f"{name}_Cap", r=0.032, r2=0.010, depth=0.022, loc=(x, y, z0 + height + 0.060), mat=mats["dark_steel"], verts=10)
        shared.add_point_light(f"{name}_Pt", (x + 0.05, y - 0.04, z0 + height + 0.03), color=(1.0, 0.65, 0.22), energy=0.65, radius=0.05)


def render_shotgun_level_dirs(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 124, 118, 62, 88
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=96)
    mats = combat.build_combat_materials("Sht")
    pivots = []

    if lv == 1:
        pad_z = shared.add_foundation_pad(0.94, 0.068, mats, lv=1)
        shared.add_stencil("01", "vert", (-0.04, -0.488, 0.036), mats["stencil_white"])

        # U-shaped 4-tier sandbag rear + 3-tier front revetment so operator & pump shotgun read clearly
        hw = 0.34
        for tier in range(4):
            tz = pad_z + 0.020 + tier * 0.040
            for idx, u in enumerate((-0.20, 0.0, 0.20)):
                shared.add_sandbag(f"Sht1N_{tier}_{idx}", 0.19, 0.11, 0.045, (u, hw, tz), 0.0, mats["sandbag"], 4100 + tier * 29 + idx)
                if tier < 3:
                    shared.add_sandbag(f"Sht1E_{tier}_{idx}", 0.11, 0.19, 0.045, (hw, u, tz), 0.0, mats["sandbag"], 4200 + tier * 29 + idx)
            for idx, yv in enumerate((0.0, 0.20)):
                shared.add_sandbag(f"Sht1W_{tier}_{idx}", 0.11, 0.19, 0.045, (-hw, yv, tz), 0.0, mats["sandbag"], 4300 + tier * 29 + idx)
            if tier < 3:
                for idx, xv in enumerate((0.0, 0.20)):
                    shared.add_sandbag(f"Sht1S_{tier}_{idx}", 0.19, 0.11, 0.045, (xv, -hw, tz), 0.0, mats["sandbag"], 4400 + tier * 29 + idx)

        for sx, sy in ((-hw - 0.05, 0.0), (-hw - 0.05, hw), (hw, -hw - 0.05), (hw, hw), (0.0, -hw - 0.05)):
            kit.box(f"Sht1Stake_{sx:.2f}_{sy:.2f}", (0.026, 0.026, 0.20), (sx, sy, pad_z + 0.10), mat=mats["wood"], bevel=0.002, segs=1)
        for pi in range(2):
            kit.box(f"Sht1Plank_{pi}", (0.016, 0.36, 0.042), (hw + 0.055, 0.10, pad_z + 0.048 + pi * 0.056), mat=mats["wood"], bevel=0.002, segs=1)

        # Open shell ammo crate
        shared.add_ammo_crate("Sht1Crate", (0.16, 0.14, 0.115), (-0.16, 0.07, pad_z + 0.058), mats["wood"], mats["dark_steel"])
        kit.box("Sht1ShellTray", (0.078, 0.068, 0.026), (-0.16, 0.07, pad_z + 0.128), mat=mats["khaki_tan"], bevel=0.002, segs=1)
        for sx in (-0.018, 0.0, 0.018):
            for sy in (-0.014, 0.014):
                kit.cyl(f"Sht1Red_{sx:.2f}_{sy:.2f}", r=0.007, depth=0.022, loc=(-0.16 + sx, 0.07 + sy, pad_z + 0.144), mat=mats["shell_red"], verts=8)

        piv = bpy.data.objects.new("Sht1YawPivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (0.04, -0.02, pad_z)
        combat.add_chibi_soldier("Sht1Breacher", piv, (0.0, 0.0, 0.0), "shotgun_pump", mats, amber_visor=False, shell_rig=True, scale=1.06)
        pivots.append(piv)
        prefix = "shotgun_d"

    elif lv == 2:
        pad_z = shared.add_foundation_pad(0.98, 0.070, mats, lv=2)
        shared.add_stencil("02", "vert", (-0.04, -0.508, 0.038), mats["stencil_white"])

        # Khaki HESCO gabion bastion walls around -X, +Y, +X & partial -Y + raised firing platform
        wh = 0.23
        kit.box("Sht2Floor", (0.76, 0.76, 0.095), (0.0, 0.0, pad_z + 0.048), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("Sht2WallW", (0.12, 0.80, wh), (-0.34, 0.0, pad_z + wh * 0.5), mat=mats["khaki_tan"], bevel=0.010, segs=2)
        kit.box("Sht2WallN", (0.80, 0.12, wh), (0.0, 0.34, pad_z + wh * 0.5), mat=mats["khaki_tan"], bevel=0.010, segs=2)
        kit.box("Sht2WallE", (0.12, 0.80, wh), (0.34, 0.0, pad_z + wh * 0.5), mat=mats["khaki_tan"], bevel=0.010, segs=2)
        kit.box("Sht2WallSR", (0.44, 0.12, wh), (0.18, -0.34, pad_z + wh * 0.5), mat=mats["khaki_tan"], bevel=0.010, segs=2)

        # -Y 2-step steel entrance stair + flanked sloped steel cheek guards
        for st_i in range(2):
            kit.box(f"Sht2Step_{st_i}", (0.18, 0.068, 0.036), (-0.16, -0.37 + st_i * 0.06, pad_z + 0.020 + st_i * 0.036), mat=mats["steel_grey"], bevel=0.003, segs=1)
        for sx_c in (-0.275, -0.045):
            kit.box(f"Sht2Cheek_{sx_c:.2f}", (0.055, 0.135, 0.245), (sx_c, -0.345, pad_z + 0.12), mat=mats["olive_metal"], bevel=0.006, segs=1, taper_top=(0.82, 0.65))

        # +X twin U-notched steel gun shields (left/right side wings + low central embrasure sill)
        for sy_s in (-0.145, 0.145):
            kit.box(f"Sht2ShieldSill_{sy_s:.2f}", (0.044, 0.225, 0.042), (0.375, sy_s, pad_z + wh + 0.018), mat=mats["steel_grey"], bevel=0.005, segs=1)
            for dy_w in (-0.088, 0.088):
                kit.box(f"Sht2ShieldW_{sy_s:.2f}_{dy_w:.2f}", (0.044, 0.048, 0.092), (0.375, sy_s + dy_w, pad_z + wh + 0.080), mat=mats["steel_grey"], bevel=0.004, segs=1)

        # Post lamp + stacked interior ammo boxes
        _add_post_lamp("Sht2Lamp", (-0.34, -0.22, pad_z + wh), 0.28, mats, caged=False)
        for ci, (cx, cy, cz, cm) in enumerate(((-0.18, 0.18, pad_z + 0.125, "olive_metal"), (-0.04, 0.20, pad_z + 0.125, "olive_metal"), (-0.04, 0.20, pad_z + 0.185, "khaki_tan"))):
            shared.add_ammo_crate(f"Sht2Crate_{ci}", (0.12, 0.10, 0.056), (cx, cy, cz), mats[cm], mats["dark_steel"])

        for si, sy in enumerate((-0.145, 0.145)):
            piv = bpy.data.objects.new(f"Sht2YawPivot_{si}", None)
            bpy.context.scene.collection.objects.link(piv)
            piv.location = (0.095, sy, pad_z + 0.095)
            combat.add_chibi_soldier(f"Sht2Breacher_{si}", piv, (0.0, 0.0, 0.0), "shotgun_pump", mats, amber_visor=True, pauldrons=True, shell_rig=True, scale=0.98)
            pivots.append(piv)
        prefix = "shotgun_lv2_d"

    else:  # lv == 3
        pad_z = shared.add_foundation_pad(1.00, 0.074, mats, lv=3)
        shared.add_stencil("03", "vert", (-0.04, -0.518, 0.042), mats["stencil_white"])
        for idx, (bx, by, rz) in enumerate(((-0.40, -0.37, 0.45), (0.28, -0.40, 0.0), (0.38, -0.35, 0.45), (0.40, 0.37, 0.45))):
            shared.add_sandbag(f"Sht3Cor_{idx}", 0.15, 0.095, 0.042, (bx, by, pad_z + 0.020), rz, mats["sandbag"], 4500 + idx * 7)

        wh = 0.27
        kit.box("Sht3Deck", (0.78, 0.78, 0.115), (0.0, 0.0, pad_z + 0.058), mat=mats["dark_steel"], bevel=0.006, segs=1)
        kit.box("Sht3WallW", (0.12, 0.80, wh), (-0.34, 0.0, pad_z + wh * 0.5), mat=mats["olive_metal"], bevel=0.010, segs=2, taper_top=(0.86, 0.96))
        kit.box("Sht3WallN", (0.80, 0.12, wh), (0.0, 0.34, pad_z + wh * 0.5), mat=mats["olive_metal"], bevel=0.010, segs=2, taper_top=(0.96, 0.86))
        kit.box("Sht3WallE", (0.14, 0.80, wh), (0.34, 0.0, pad_z + wh * 0.5), mat=mats["olive_metal"], bevel=0.010, segs=2)
        kit.box("Sht3WallSR", (0.44, 0.14, wh), (0.18, -0.34, pad_z + wh * 0.5), mat=mats["olive_metal"], bevel=0.010, segs=2)
        for px, py in ((0.35, -0.35), (0.35, 0.35), (-0.35, 0.35)):
            kit.box(f"Sht3Col_{px:.2f}_{py:.2f}", (0.11, 0.11, wh + 0.04), (px, py, pad_z + (wh + 0.04) * 0.5), mat=mats["dark_steel"], bevel=0.008, segs=1)

        # -Y stair entry with hazard stripe top edge & buttresses
        for st_i in range(2):
            kit.box(f"Sht3Step_{st_i}", (0.18, 0.068, 0.042), (-0.16, -0.37 + st_i * 0.06, pad_z + 0.022 + st_i * 0.042), mat=mats["steel_grey"], bevel=0.003, segs=1)
        kit.box("Sht3Haz", (0.18, 0.036, 0.016), (-0.16, -0.255, pad_z + 0.118), mat=mats["hazard_stripes"], bevel=0.002, segs=1)
        for sx_c in (-0.28, -0.04):
            kit.box(f"Sht3Butt_{sx_c:.2f}", (0.060, 0.145, 0.28), (sx_c, -0.35, pad_z + 0.14), mat=mats["dark_steel"], bevel=0.006, segs=1, taper_top=(0.78, 0.62))

        # +X twin U-notched heavy gun shields
        for sy_s in (-0.145, 0.145):
            kit.box(f"Sht3ShieldSill_{sy_s:.2f}", (0.046, 0.225, 0.044), (0.375, sy_s, pad_z + wh + 0.020), mat=mats["dark_steel"], bevel=0.005, segs=1)
            for dy_w in (-0.088, 0.088):
                kit.box(f"Sht3ShieldW_{sy_s:.2f}_{dy_w:.2f}", (0.046, 0.048, 0.098), (0.375, sy_s + dy_w, pad_z + wh + 0.086), mat=mats["dark_steel"], bevel=0.004, segs=1)

        _add_post_lamp("Sht3Lamp", (-0.34, -0.20, pad_z + wh), 0.27, mats, caged=True)
        kit.box("Sht3Locker", (0.12, 0.14, 0.23), (-0.10, 0.20, pad_z + 0.115 + 0.115), mat=mats["olive_metal"], bevel=0.006, segs=1)
        for ci, (cx, cy, cz) in enumerate(((-0.22, 0.15, pad_z + 0.145), (-0.22, 0.15, pad_z + 0.205), (-0.22, -0.02, pad_z + 0.145))):
            shared.add_ammo_crate(f"Sht3Crate_{ci}", (0.11, 0.10, 0.056), (cx, cy, cz), mats["olive_metal"], mats["dark_steel"])

        for si, sy in enumerate((-0.145, 0.145)):
            piv = bpy.data.objects.new(f"Sht3YawPivot_{si}", None)
            bpy.context.scene.collection.objects.link(piv)
            piv.location = (0.095, sy, pad_z + 0.115)
            combat.add_chibi_soldier(f"Sht3Breacher_{si}", piv, (0.0, 0.0, 0.0), "shotgun_drum", mats, amber_visor=True, pauldrons=True, shell_rig=True, scale=0.98)
            pivots.append(piv)
        prefix = "shotgun_lv3_d"

    add_shadow_catcher_fn(size=2.5)
    out = {}
    for d_idx in range(8):
        ang = -d_idx * (math.pi * 0.25)
        for piv in pivots:
            piv.rotation_euler = (0.0, 0.0, ang)
        bpy.context.view_layer.update()
        key = f"{prefix}{d_idx}"
        bpy.context.scene.render.filepath = os.path.join(out_dir, f"{key}.webp")
        bpy.ops.render.render(write_still=True)
        out[key] = {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
    return out
