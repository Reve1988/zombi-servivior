"""High-detail #153 Sniper Tower (Lv.1~3 x 8 dirs) procedural miniature builder.

Faithful to share/design/sniper_tower/sniper_tower_lv1..3_concept.jpg:
  - Fixed pad ('01'..'03'), tower legs, braces, ladders, parapet, roof canopy & roof sensors;
    rotating chibi sniper + spotter crews on the upper observation deck in 8 directions d0..d7.
  - Semantic color: Unpowered combat unit -> ZERO #5EF2FF cyan; warm #FF8C1A amber lamps/visors.
  - Dimensions: 132x164 logical px -> 528x656 native 4x WebP.
"""

import math
import os
import bpy

import miniature_kit as kit
import battery_builder_153 as shared
import rifle_builder_153 as combat
import hq_builder_153 as hq_kit


def _add_ladder(name, x, y0, y1, z0, z1, width, mat, hoops=False):
    for sx in (-width * 0.5, width * 0.5):
        shared.add_pipe_path(f"{name}_Rail_{sx:.2f}", [(x + sx, y0, z0), (x + sx, y1, z1)], 0.0085, mat, verts=8)
    n_rungs = 8
    for i in range(1, n_rungs + 1):
        t = i / (n_rungs + 1)
        shared.add_pipe_path(
            f"{name}_Rung_{i}",
            [(x - width * 0.5, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t),
             (x + width * 0.5, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t)],
            0.006,
            mat,
            verts=8,
        )
    if hoops:
        for t in (0.45, 0.68, 0.88):
            hz = z0 + (z1 - z0) * t
            hy = y0 + (y1 - y0) * t
            kit.cyl(f"{name}_Hoop_{t:.2f}", r=0.055, depth=0.010, loc=(x, hy - 0.032, hz), mat=mat, verts=12)


def render_sniper_level_dirs(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 148, 164, 74, 132
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=96)
    mats = combat.build_combat_materials("Snp")
    pivots = []

    if lv == 1:
        pad_z = shared.add_foundation_pad(0.94, 0.068, mats, lv=1)
        shared.add_stencil("01", "vert", (-0.04, -0.488, 0.036), mats["stencil_white"])
        for idx, (bx, by, rz) in enumerate(((-0.36, -0.34, 0.45), (0.36, -0.34, -0.45), (0.36, 0.34, 0.45), (-0.36, 0.34, -0.45))):
            for tier in range(2):
                shared.add_sandbag(f"Snp1Cor_{idx}_{tier}", 0.145, 0.092, 0.042, (bx, by, pad_z + 0.020 + tier * 0.038), rz, mats["sandbag"], 5100 + idx * 9 + tier)

        # 4 tapered timber legs + timber X-braces supporting wooden deck at z = pad_z + 0.54
        deck_z = pad_z + 0.54
        r_bot, r_top = 0.32, 0.27
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                shared.add_pipe_path(
                    f"Snp1Leg_{int(sx)}_{int(sy)}",
                    [(sx * r_bot, sy * r_bot, pad_z + 0.01), (sx * r_top, sy * r_top, deck_z)],
                    0.026,
                    mats["wood"],
                    verts=8,
                )
        for bx in (-1.0, 1.0):
            shared.add_pipe_path(f"Snp1BrX1_{int(bx)}", [(bx * r_bot, -r_bot, pad_z + 0.06), (bx * r_top, r_top, deck_z - 0.04)], 0.015, mats["wood"], verts=6)
            shared.add_pipe_path(f"Snp1BrX2_{int(bx)}", [(bx * r_bot, r_bot, pad_z + 0.06), (bx * r_top, -r_top, deck_z - 0.04)], 0.015, mats["wood"], verts=6)
        for by in (-1.0, 1.0):
            shared.add_pipe_path(f"Snp1BrY1_{int(by)}", [(-r_bot, by * r_bot, pad_z + 0.06), (r_top, by * r_top, deck_z - 0.04)], 0.015, mats["wood"], verts=6)
            shared.add_pipe_path(f"Snp1BrY2_{int(by)}", [(r_bot, by * r_bot, pad_z + 0.06), (-r_top, by * r_top, deck_z - 0.04)], 0.015, mats["wood"], verts=6)

        _add_ladder("Snp1Lad", -0.10, -0.37, -0.28, pad_z + 0.01, deck_z + 0.01, 0.13, mats["wood"], hoops=False)

        # Timber deck, rear wood plank parapet, sandbag rest, deck crate
        kit.box("Snp1Deck", (0.64, 0.64, 0.036), (0.0, 0.0, deck_z), mat=mats["wood"], bevel=0.005, segs=1)
        kit.box("Snp1ParaW", (0.030, 0.58, 0.125), (-0.30, 0.0, deck_z + 0.080), mat=mats["wood"], bevel=0.003, segs=1)
        kit.box("Snp1ParaN", (0.58, 0.030, 0.125), (0.0, 0.30, deck_z + 0.080), mat=mats["wood"], bevel=0.003, segs=1)
        for si, sy in enumerate((-0.14, 0.06)):
            shared.add_sandbag(f"Snp1DeckBag_{si}", 0.095, 0.165, 0.045, (0.285, sy, deck_z + 0.042), 0.0, mats["sandbag"], 5200 + si * 7)
            shared.add_sandbag(f"Snp1DeckBagTop_{si}", 0.090, 0.155, 0.042, (0.285, sy, deck_z + 0.082), 0.0, mats["sandbag"], 5250 + si * 7)
        shared.add_ammo_crate("Snp1Crate", (0.14, 0.10, 0.068), (-0.12, 0.18, deck_z + 0.052), mats["olive_metal"], mats["wood"])

        # 4 tall corner wood posts + sloped corrugated iron roof opening cleanly toward camera (+X,-Y)
        can_h = 0.48
        for sx in (-0.28, 0.28):
            for sy in (-0.28, 0.28):
                kit.box(f"Snp1Post_{sx:.2f}_{sy:.2f}", (0.032, 0.032, can_h), (sx, sy, deck_z + can_h * 0.5), mat=mats["wood"], bevel=0.003, segs=1)
        rz_top = deck_z + can_h + 0.014
        kit.box("Snp1Roof", (0.68, 0.68, 0.022), (0.0, 0.0, rz_top), rot=(0.12, -0.04, 0.0), mat=mats["galv_rust"], bevel=0.004, segs=1)
        kit.box("Snp1ValF", (0.60, 0.016, 0.055), (0.0, -0.285, rz_top - 0.032), mat=mats["canvas_olive"], bevel=0.004, segs=1)
        kit.box("Snp1ValR", (0.016, 0.60, 0.055), (0.285, 0.0, rz_top - 0.032), mat=mats["canvas_olive"], bevel=0.004, segs=1)
        shared.add_point_light("Snp1CabPt", (0.04, -0.04, deck_z + 0.28), color=(1.0, 0.72, 0.36), energy=0.55, radius=0.08)

        piv = bpy.data.objects.new("Snp1YawPivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (0.03, -0.02, deck_z + 0.032)
        combat.add_chibi_soldier("Snp1Shooter", piv, (0.0, 0.0, 0.0), "sniper_bolt", mats, amber_visor=True, cape=True, scale=1.02)
        pivots.append(piv)
        prefix = "sniper_d"

    elif lv == 2:
        pad_z = shared.add_foundation_pad(0.96, 0.070, mats, lv=2)
        shared.add_stencil("02", "vert", (-0.04, -0.498, 0.038), mats["stencil_white"])

        deck_z = pad_z + 0.62
        r_bot, r_top = 0.33, 0.28
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                kit.box(f"Snp2Foot_{int(sx)}_{int(sy)}", (0.115, 0.115, 0.052), (sx * r_bot, sy * r_bot, pad_z + 0.026), mat=mats["concrete_pad"], bevel=0.006, segs=1)
                shared.add_sandbag(f"Snp2FootBag_{int(sx)}_{int(sy)}", 0.145, 0.095, 0.042, (sx * (r_bot + 0.06), sy * r_bot, pad_z + 0.020), 0.3 * sx * sy, mats["sandbag"], 5300 + int(sx * 11 + sy * 5))
                shared.add_pipe_path(f"Snp2Leg_{int(sx)}_{int(sy)}", [(sx * r_bot, sy * r_bot, pad_z + 0.045), (sx * r_top, sy * r_top, deck_z)], 0.026, mats["steel_grey"], verts=8)
        for hz in (pad_z + 0.26, pad_z + 0.48):
            kit.box(f"Snp2TieX_{hz:.2f}", (0.60, 0.024, 0.024), (0.0, -r_bot * 0.92, hz), mat=mats["dark_steel"], bevel=0.002, segs=1)
            kit.box(f"Snp2TieX2_{hz:.2f}", (0.60, 0.024, 0.024), (0.0, r_bot * 0.92, hz), mat=mats["dark_steel"], bevel=0.002, segs=1)
            kit.box(f"Snp2TieY_{hz:.2f}", (0.024, 0.60, 0.024), (r_bot * 0.92, 0.0, hz), mat=mats["dark_steel"], bevel=0.002, segs=1)
            kit.box(f"Snp2TieY2_{hz:.2f}", (0.024, 0.60, 0.024), (-r_bot * 0.92, 0.0, hz), mat=mats["dark_steel"], bevel=0.002, segs=1)

        _add_ladder("Snp2Lad", -0.13, -0.34, -0.32, pad_z + 0.01, deck_z + 0.08, 0.125, mats["dark_steel"], hoops=True)

        # Steel deck + olive-steel parapet walls + warm corner lantern
        kit.box("Snp2Deck", (0.66, 0.66, 0.040), (0.0, 0.0, deck_z), mat=mats["steel_grey"], bevel=0.006, segs=1)
        kit.box("Snp2ParaW", (0.032, 0.62, 0.145), (-0.315, 0.0, deck_z + 0.090), mat=mats["olive_metal"], bevel=0.004, segs=1)
        kit.box("Snp2ParaN", (0.62, 0.032, 0.145), (0.0, 0.315, deck_z + 0.090), mat=mats["olive_metal"], bevel=0.004, segs=1)
        kit.box("Snp2ParaE", (0.032, 0.62, 0.105), (0.315, 0.0, deck_z + 0.070), mat=mats["olive_metal"], bevel=0.004, segs=1)
        kit.box("Snp2ParaS", (0.38, 0.032, 0.105), (0.12, -0.315, deck_z + 0.070), mat=mats["olive_metal"], bevel=0.004, segs=1)
        shared.add_sandbag("Snp2RestBag", 0.095, 0.175, 0.046, (0.295, -0.02, deck_z + 0.138), 0.0, mats["sandbag"], 5410)
        shared.add_ammo_crate("Snp2Crate", (0.13, 0.10, 0.068), (-0.18, 0.18, deck_z + 0.054), mats["olive_metal"], mats["dark_steel"])

        kit.cyl("Snp2LampPole", r=0.013, depth=0.14, loc=(-0.28, -0.26, deck_z + 0.18), mat=mats["steel_grey"], verts=8)
        kit.cyl("Snp2LampGlow", r=0.024, depth=0.046, loc=(-0.28, -0.26, deck_z + 0.258), mat=mats["amber"], verts=10)
        shared.add_point_light("Snp2LampPt", (-0.25, -0.24, deck_z + 0.26), color=(1.0, 0.64, 0.20), energy=0.70, radius=0.05)

        can_h = 0.48
        for sx in (-0.28, 0.28):
            for sy in (-0.28, 0.28):
                kit.box(f"Snp2Post_{sx:.2f}_{sy:.2f}", (0.034, 0.034, can_h), (sx, sy, deck_z + can_h * 0.5), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("Snp2Roof", (0.66, 0.66, 0.030), (0.0, 0.0, deck_z + can_h + 0.015), mat=mats["olive_metal"], bevel=0.008, segs=2)

        piv_sn = bpy.data.objects.new("Snp2SniperPivot", None)
        piv_sp = bpy.data.objects.new("Snp2SpotterPivot", None)
        for pv, loc_p, wk, av in ((piv_sn, (0.07, -0.05, deck_z + 0.035), "sniper_bolt", True), (piv_sp, (-0.13, 0.09, deck_z + 0.035), "binoculars", False)):
            bpy.context.scene.collection.objects.link(pv)
            pv.location = loc_p
            combat.add_chibi_soldier(f"Snp2Crew_{wk}", pv, (0.0, 0.0, 0.0), wk, mats, amber_visor=av, pauldrons=True, scale=0.98)
            pivots.append(pv)
        prefix = "sniper_lv2_d"

    else:  # lv == 3
        pad_z = shared.add_foundation_pad(0.98, 0.072, mats, lv=3)
        shared.add_stencil("03", "vert", (-0.04, -0.508, 0.040), mats["stencil_white"])

        deck_z = pad_z + 0.66
        r_bot, r_top = 0.33, 0.27
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                kit.box(f"Snp3BasePl_{int(sx)}_{int(sy)}", (0.145, 0.145, 0.032), (sx * r_bot, sy * r_bot, pad_z + 0.016), mat=mats["steel_grey"], bevel=0.004, segs=1)
                kit.box(f"Snp3Collar_{int(sx)}_{int(sy)}", (0.095, 0.095, 0.105), (sx * r_bot, sy * r_bot, pad_z + 0.068), mat=mats["dark_steel"], bevel=0.005, segs=1)
                shared.add_pipe_path(f"Snp3Leg_{int(sx)}_{int(sy)}", [(sx * r_bot, sy * r_bot, pad_z + 0.08), (sx * r_top, sy * r_top, deck_z)], 0.034, mats["olive_metal"], verts=8)
        for hz in (pad_z + 0.30, pad_z + 0.54):
            kit.box(f"Snp3RingX_{hz:.2f}", (0.60, 0.030, 0.028), (0.0, -r_bot * 0.88, hz), mat=mats["dark_steel"], bevel=0.003, segs=1)
            kit.box(f"Snp3RingY_{hz:.2f}", (0.030, 0.60, 0.028), (r_bot * 0.88, 0.0, hz), mat=mats["dark_steel"], bevel=0.003, segs=1)

        # Central ladder shaft
        kit.box("Snp3Shaft", (0.18, 0.18, deck_z - pad_z), (-0.03, 0.03, pad_z + (deck_z - pad_z) * 0.5), mat=mats["dark_steel"], bevel=0.006, segs=1)
        _add_ladder("Snp3Lad", -0.03, -0.075, -0.075, pad_z + 0.02, deck_z - 0.02, 0.115, mats["steel_grey"], hoops=False)

        # Hollow perimeter sloped crow's-nest armor parapet + elevated deck (clear view of sniper & spotter!)
        kit.box("Snp3Deck", (0.68, 0.68, 0.044), (0.0, 0.0, deck_z), mat=mats["dark_steel"], bevel=0.006, segs=1)
        kit.box("Snp3InteriorFloor", (0.60, 0.60, 0.036), (0.0, 0.0, deck_z + 0.032), mat=mats["roof_metal"], bevel=0.002, segs=1)
        kit.box("Snp3WallN", (0.72, 0.046, 0.145), (0.0, 0.34, deck_z + 0.088), rot=(-0.14, 0.0, 0.0), mat=mats["olive_metal"], bevel=0.006, segs=1)
        kit.box("Snp3WallW", (0.046, 0.72, 0.145), (-0.34, 0.0, deck_z + 0.088), rot=(0.0, -0.14, 0.0), mat=mats["olive_metal"], bevel=0.006, segs=1)
        kit.box("Snp3WallS", (0.72, 0.046, 0.125), (0.0, -0.34, deck_z + 0.078), rot=(0.14, 0.0, 0.0), mat=mats["olive_metal"], bevel=0.006, segs=1)
        kit.box("Snp3WallE", (0.046, 0.72, 0.125), (0.34, 0.0, deck_z + 0.078), rot=(0.0, 0.14, 0.0), mat=mats["olive_metal"], bevel=0.006, segs=1)
        kit.box("Snp3ParaCapN", (0.74, 0.052, 0.030), (0.0, 0.35, deck_z + 0.162), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("Snp3ParaCapW", (0.052, 0.74, 0.030), (-0.35, 0.0, deck_z + 0.162), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("Snp3ParaCapS", (0.70, 0.052, 0.024), (0.0, -0.35, deck_z + 0.142), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("Snp3ParaCapE", (0.052, 0.70, 0.024), (0.35, 0.0, deck_z + 0.142), mat=mats["dark_steel"], bevel=0.004, segs=1)

        # Tall 4 heavy corner roof columns + thick beveled dark steel roof + anemometer + searchlight
        can_h = 0.46
        for sx in (-0.28, 0.28):
            for sy in (-0.28, 0.28):
                kit.box(f"Snp3Col_{sx:.2f}_{sy:.2f}", (0.046, 0.046, can_h), (sx, sy, deck_z + can_h * 0.5), mat=mats["dark_steel"], bevel=0.005, segs=1)
        rz_top = deck_z + can_h + 0.022
        kit.box("Snp3RoofCap", (0.72, 0.72, 0.046), (0.0, 0.0, rz_top), mat=mats["dark_steel"], bevel=0.012, segs=2)
        kit.box("Snp3RoofDeck", (0.60, 0.60, 0.014), (0.0, 0.0, rz_top + 0.025), mat=mats["roof_metal"], bevel=0.002, segs=1)

        # Anemometer mast + 3 cups (-0.19, 0.19)
        ax, ay, az = -0.19, 0.19, rz_top + 0.030
        kit.cyl("Snp3AnemPole", r=0.011, depth=0.145, loc=(ax, ay, az + 0.072), mat=mats["steel_grey"], verts=10)
        for ci in range(3):
            cang = ci * (math.pi * 2.0 / 3.0)
            kit.cyl(f"Snp3Cup_{ci}", r=0.018, depth=0.018, loc=(ax + math.cos(cang) * 0.042, ay + math.sin(cang) * 0.042, az + 0.135), mat=mats["light_metal"], verts=10)
        # Searchlight (0.18, -0.18)
        kit.box("Snp3SpotPod", (0.068, 0.068, 0.065), (0.18, -0.18, rz_top + 0.058), mat=mats["dark_steel"], bevel=0.006, segs=1)
        kit.cyl("Snp3SpotLens", r=0.028, depth=0.022, loc=(0.214, -0.18, rz_top + 0.058), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["amber"], verts=12)
        shared.add_point_light("Snp3CabPt", (0.02, -0.02, deck_z + 0.30), color=(1.0, 0.68, 0.28), energy=0.95, radius=0.09)

        piv_sn = bpy.data.objects.new("Snp3SniperPivot", None)
        piv_sp = bpy.data.objects.new("Snp3SpotterPivot", None)
        for pv, loc_p, wk in ((piv_sn, (0.07, -0.05, deck_z + 0.052), "sniper_amr"), (piv_sp, (-0.13, 0.09, deck_z + 0.052), "spotting_scope")):
            bpy.context.scene.collection.objects.link(pv)
            pv.location = loc_p
            combat.add_chibi_soldier(f"Snp3Crew_{wk}", pv, (0.0, 0.0, 0.0), wk, mats, amber_visor=True, pauldrons=True, scale=0.98)
            pivots.append(pv)
        prefix = "sniper_lv3_d"

    add_shadow_catcher_fn(size=2.3)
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
