"""High-detail #153 Decor Facilities: Boss Trophy, Lounge Set, Urban Planter (3 sprites).

Faithful to:
  - share/design/boss_trophy/boss_trophy_concept.jpg (124x114 -> 496x456 4x)
  - share/design/lounge_set/lounge_set_concept.jpg    (124x106 -> 496x424 4x)
  - share/design/urban_planter/urban_planter_concept.jpg (124x112 -> 496x448 4x)
All 3 are unpowered -> ZERO #5EF2FF cyan pixels (R_lin >= B_lin across all shaders).
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Vector

import miniature_kit as kit
import battery_builder_153 as shared
import hq_builder_153 as hq_kit


def _build_decor_materials(prefix="Dec"):
    mats = shared.build_infra_materials(prefix)

    # Brushed bronze-gold metal (#9E7432 .. #D9AA52, highlight #F4D284)
    m, nb, bsdf = kit.new_material(f"{prefix}_GoldBronze")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.0), 0.30, 0.72), kit.hex_lin("#9E7432"), kit.hex_lin("#D9AA52"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.44)
    base = nb.mix(edge, base, kit.hex_lin("#F4D284"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.48, 0.0), base, kit.hex_lin("#4B3412"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.32)
    kit.bsdf_set(bsdf, "Metallic", 0.86)
    mats["gold_bronze"] = m

    # Dark sculpted bronze core
    m, nb, bsdf = kit.new_material(f"{prefix}_DarkBronze")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#563E1B"))
    kit.bsdf_set(bsdf, "Roughness", 0.48)
    kit.bsdf_set(bsdf, "Metallic", 0.72)
    mats["dark_bronze"] = m

    # Warm gold glow (#FFB028)
    m, nb, bsdf = kit.new_material(f"{prefix}_GoldGlow")
    gcol = kit.hex_lin("#FFB028")
    nb._in(bsdf.inputs["Base Color"], gcol)
    kit.bsdf_set(bsdf, "Roughness", 0.18)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), gcol)
    kit.bsdf_set(bsdf, "Emission Strength", 4.0)
    mats["gold_glow"] = m

    # Warm cedar/oak timber planks (#7C5333 .. #A67349)
    m, nb, bsdf = kit.new_material(f"{prefix}_WoodWarm")
    co = nb.coord("Object")
    grain = nb.noise(nb.vmath("MULTIPLY", co, (1.2, 6.0, 1.2)), 3.2, 2.0)
    base = nb.mix(nb.mr(grain, 0.28, 0.72), kit.hex_lin("#7C5333"), kit.hex_lin("#A67349"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.30)
    base = nb.mix(edge, base, kit.hex_lin("#C7986E"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.74)
    mats["wood_warm"] = m

    # Tree bark (#5E422C .. #7C593E)
    m, nb, bsdf = kit.new_material(f"{prefix}_Bark")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 4.5, 2.5), 0.30, 0.72), kit.hex_lin("#4F3724"), kit.hex_lin("#7C593E"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.90)
    nb.links.new(nb.bump(nb.noise(co, 10.0, 2.5), 0.20, 0.010), bsdf.inputs["Normal"])
    mats["bark"] = m

    # Light park concrete (#9E9A8E .. #BCB7A9)
    m, nb, bsdf = kit.new_material(f"{prefix}_ConcreteLight")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.2, 2.0), 0.30, 0.72), kit.hex_lin("#9E9A8E"), kit.hex_lin("#BCB7A9"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.32)
    base = nb.mix(edge, base, kit.hex_lin("#DDD8CB"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.45, 0.0), base, kit.hex_lin("#58544C"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.84)
    mats["concrete_light"] = m

    # Warm sandstone flagstones (#A68960 .. #C7AB7E)
    m, nb, bsdf = kit.new_material(f"{prefix}_Sandstone")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.30, 0.72), kit.hex_lin("#A68960"), kit.hex_lin("#C7AB7E"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.86)
    mats["sandstone"] = m

    # Rich dark garden soil (#423124)
    m, nb, bsdf = kit.new_material(f"{prefix}_Soil")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#423124"))
    kit.bsdf_set(bsdf, "Roughness", 0.96)
    mats["soil"] = m

    # Sunlit olive-sage foliage (upper) & shaded forest green (lower) — both strictly R_lin > B_lin
    for nm, c_dark, c_light in (
        ("foliage_light", "#69893A", "#90B052"),
        ("foliage_dark", "#3E5929", "#5C7D3A"),
    ):
        m, nb, bsdf = kit.new_material(f"{prefix}_{nm}")
        co = nb.coord("Object")
        base = nb.mix(nb.mr(nb.noise(co, 4.0, 2.5), 0.25, 0.75), kit.hex_lin(c_dark), kit.hex_lin(c_light))
        ao = nb.ao(0.18, samples=10)
        base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.50, 0.0), base, kit.hex_lin("#202E14"))
        nb.links.new(base, bsdf.inputs["Base Color"])
        kit.bsdf_set(bsdf, "Roughness", 0.88)
        mats[nm] = m

    # Cream/white mugs & tiny yellow wildflowers
    m, nb, bsdf = kit.new_material(f"{prefix}_Cream")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#DCD4C2"))
    kit.bsdf_set(bsdf, "Roughness", 0.45)
    mats["cream"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_FlowerGold")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#E8BF46"))
    kit.bsdf_set(bsdf, "Roughness", 0.70)
    mats["flower_gold"] = m

    return mats


# ---------------------------------------------------------------------------
# 1. Boss Trophy (496x456 4x WebP)
# ---------------------------------------------------------------------------

def render_boss_trophy(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 124, 114, 62, 84
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=96)
    mats = _build_decor_materials("Trp")

    # 3-tier stepped architectural plinth
    hq_kit._chamfer_prism("TrpStep1", 0.94, 0.94, 0.92, 0.92, 0.072, 0.0, 0.068, mats["concrete_pad"], bevel=0.008, segs=2)
    shared.add_corner_brackets(0.94, 0.072, {**mats, "dark_steel": mats["gold_bronze"], "steel_grey": mats["dark_bronze"]})
    hq_kit._chamfer_prism("TrpStep2", 0.74, 0.74, 0.72, 0.72, 0.064, 0.072, 0.056, mats["concrete_pad"], bevel=0.007, segs=2)
    hq_kit._chamfer_prism("TrpStep3", 0.54, 0.54, 0.52, 0.52, 0.058, 0.136, 0.044, mats["dark_steel"], bevel=0.006, segs=2)

    # Corner studs on Step 2 + dual recessed golden light slots on each riser face
    for sx in (-0.31, 0.31):
        for sy in (-0.31, 0.31):
            kit.cyl(f"TrpS2Stud_{sx:.2f}_{sy:.2f}", r=0.018, depth=0.012, loc=(sx, sy, 0.140), mat=mats["gold_glow"], verts=10)
    for d in (-1, 1):
        for off in (-0.11, 0.11):
            kit.box(f"TrpSlot2X_{d}_{off:.2f}", (0.012, 0.052, 0.018), (d * 0.365, off, 0.104), mat=mats["gold_glow"], bevel=0.002, segs=1)
            kit.box(f"TrpSlot2Y_{d}_{off:.2f}", (0.052, 0.012, 0.018), (off, d * 0.365, 0.104), mat=mats["gold_glow"], bevel=0.002, segs=1)
            kit.box(f"TrpSlot3X_{d}_{off:.2f}", (0.012, 0.042, 0.016), (d * 0.265, off, 0.165), mat=mats["gold_glow"], bevel=0.002, segs=1)
            kit.box(f"TrpSlot3Y_{d}_{off:.2f}", (0.042, 0.012, 0.016), (off, d * 0.265, 0.165), mat=mats["gold_glow"], bevel=0.002, segs=1)

    # Glowing golden ring collar at obelisk base
    kit.cyl("TrpBaseRing", r=0.215, depth=0.022, loc=(0.0, 0.0, 0.205), mat=mats["gold_bronze"], verts=28)
    kit.cyl("TrpGlowRing", r=0.185, depth=0.026, loc=(0.0, 0.0, 0.206), mat=mats["gold_glow"], verts=28)
    kit.cyl("TrpInnerPlinth", r=0.148, depth=0.030, loc=(0.0, 0.0, 0.210), mat=mats["dark_bronze"], verts=24)

    # Tapered 4-sided bronze-gold armored obelisk core (z = 0.22 .. 0.88)
    hq_kit._chamfer_prism("TrpObCore", 0.24, 0.24, 0.125, 0.125, 0.66, 0.22, 0.022, mats["dark_bronze"], bevel=0.004, segs=1)
    hq_kit._chamfer_prism("TrpObCap", 0.128, 0.128, 0.045, 0.045, 0.055, 0.88, 0.012, mats["gold_bronze"], bevel=0.003, segs=1)

    # Geometric beveled relief plates on each of the 4 obelisk faces (placed proudly outside dark bronze core)
    for fi in range(4):
        ang = fi * (math.pi * 0.5)
        f_piv = bpy.data.objects.new(f"TrpFacePiv_{fi}", None)
        bpy.context.scene.collection.objects.link(f_piv)
        f_piv.rotation_euler = (0.0, 0.0, ang)
        for ti, (z_mid, h, w0, w1) in enumerate((
            (0.310, 0.155, 0.175, 0.155),
            (0.515, 0.215, 0.150, 0.125),
            (0.750, 0.210, 0.120, 0.095),
        )):
            # Half-width of TrpObCore at z_mid: lerp(0.12 -> 0.0625 across z=0.22..0.88)
            frac = (z_mid - 0.22) / 0.66
            x_face = 0.120 + (0.0625 - 0.120) * frac + 0.008
            pl = kit.box(
                f"TrpPl_{fi}_{ti}",
                (0.022, w0, h),
                (x_face, 0.0, z_mid),
                rot=(0.0, math.radians(-5.0), 0.0),
                mat=mats["gold_bronze"],
                bevel=0.004,
                segs=1,
                taper_top=(0.82, w1 / w0),
            )
            pl.parent = f_piv
        # Diamond center medallion between lower & mid plates
        frac_d = (0.405 - 0.22) / 0.66
        xd = 0.120 + (0.0625 - 0.120) * frac_d + 0.012
        dm = kit.box(f"TrpDiam_{fi}", (0.018, 0.068, 0.068), (xd, 0.0, 0.405), rot=(math.radians(45.0), math.radians(-5.0), 0.0), mat=mats["gold_bronze"], bevel=0.003, segs=1)
        dm.parent = f_piv

    # Top chalice stem, radiant golden orb, and twin swept wing blades aligned along (1,1) screen horizontal
    kit.cyl("TrpFinialPed", r=0.036, r2=0.018, depth=0.065, loc=(0.0, 0.0, 0.960), mat=mats["gold_bronze"], verts=14)
    bm_orb = bmesh.new()
    bmesh.ops.create_uvsphere(bm_orb, u_segments=18, v_segments=12, radius=0.044)
    orb = kit.mesh_obj("TrpOrb", bm_orb, mats["gold_glow"], smooth=True)
    orb.location = (0.0, 0.0, 1.035)
    shared.add_point_light("TrpOrbPt", (0.05, -0.05, 1.05), color=(1.0, 0.72, 0.22), energy=0.95, radius=0.06)

    wing_piv = bpy.data.objects.new("TrpWingPiv", None)
    bpy.context.scene.collection.objects.link(wing_piv)
    wing_piv.location = (0.0, 0.0, 0.96)
    wing_piv.rotation_euler = (0.0, 0.0, math.radians(45.0))
    for sx in (-1.0, 1.0):
        bm_w = bmesh.new()
        hy = 0.010
        pts = [
            (sx * 0.018, -hy, 0.0), (sx * 0.068, -hy, 0.042), (sx * 0.095, -hy, 0.105),
            (sx * 0.045, -hy, 0.168), (sx * 0.042, -hy, 0.095), (sx * 0.025, -hy, 0.038),
        ]
        f_verts = [bm_w.verts.new(p) for p in pts]
        b_verts = [bm_w.verts.new((p[0], +hy, p[2])) for p in pts]
        bm_w.faces.new(f_verts if sx > 0 else list(reversed(f_verts)))
        bm_w.faces.new(list(reversed(b_verts)) if sx > 0 else b_verts)
        for idx in range(len(pts)):
            nxt = (idx + 1) % len(pts)
            q = (f_verts[idx], f_verts[nxt], b_verts[nxt], b_verts[idx])
            bm_w.faces.new(q if sx > 0 else list(reversed(q)))
        bmesh.ops.bevel(bm_w, geom=bm_w.edges[:], offset=0.0025, segments=1, affect="EDGES")
        bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces[:])
        w_obj = kit.mesh_obj(f"TrpWing_{int(sx)}", bm_w, mats["gold_bronze"], smooth=True)
        w_obj.parent = wing_piv

    add_shadow_catcher_fn(size=2.6)
    key = "boss_trophy"
    bpy.context.scene.render.filepath = os.path.join(out_dir, f"{key}.webp")
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


# ---------------------------------------------------------------------------
# 2. Lounge Set (496x424 4x WebP)
# ---------------------------------------------------------------------------

def render_lounge_set(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 124, 106, 62, 76
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=96)
    mats = _build_decor_materials("Lng")

    # Stepped stone plinth + perimeter curb + 12 warm wood deck planks
    kit.box("LngStoneBase", (0.96, 0.96, 0.042), (0.0, 0.0, 0.021), mat=mats["dark_steel"], bevel=0.008, segs=2)
    kit.box("LngDeckBed", (0.86, 0.86, 0.018), (0.0, 0.0, 0.045), mat=mats["wood"], bevel=0.003, segs=1)
    for pi in range(12):
        py = -0.385 + (0.77 * pi) / 11.0
        kit.box(f"LngPlank_{pi}", (0.82, 0.062, 0.016), (0.0, py, 0.058), mat=mats["wood_warm"], bevel=0.002, segs=1)
    for sy in (-0.445, 0.445):
        kit.box(f"LngCurbX_{sy:.2f}", (0.94, 0.055, 0.036), (0.0, sy, 0.052), mat=mats["concrete_pad"], bevel=0.006, segs=1)
    for sx in (-0.445, 0.445):
        kit.box(f"LngCurbY_{sx:.2f}", (0.055, 0.84, 0.036), (sx, 0.0, 0.052), mat=mats["concrete_pad"], bevel=0.006, segs=1)

    # Picnic table + 2 benches + thermos & stoneware mugs
    z_deck = 0.066
    kit.box("LngTableFrame", (0.39, 0.39, 0.028), (0.0, 0.0, z_deck + 0.165), mat=mats["dark_steel"], bevel=0.004, segs=1)
    for ti in range(5):
        ty = -0.145 + (0.29 * ti) / 4.0
        kit.box(f"LngTPlank_{ti}", (0.34, 0.062, 0.016), (0.0, ty, z_deck + 0.175), mat=mats["wood_warm"], bevel=0.002, segs=1)
    for lx in (-0.165, 0.165):
        for ly in (-0.165, 0.165):
            kit.box(f"LngTLeg_{lx:.2f}_{ly:.2f}", (0.026, 0.026, 0.165), (lx, ly, z_deck + 0.082), mat=mats["dark_steel"], bevel=0.002, segs=1)
    kit.cyl("LngUmbrellaFoot", r=0.052, depth=0.022, loc=(0.0, 0.0, z_deck + 0.011), mat=mats["dark_steel"], verts=14)

    for by in (-0.255, 0.255):
        for bi in range(2):
            kit.box(f"LngBenchPl_{by:.2f}_{bi}", (0.37, 0.052, 0.018), (0.0, by - 0.029 + bi * 0.058, z_deck + 0.086), mat=mats["wood_warm"], bevel=0.002, segs=1)
        for bx in (-0.145, 0.145):
            kit.box(f"LngBLeg_{by:.2f}_{bx:.2f}", (0.024, 0.108, 0.078), (bx, by, z_deck + 0.039), mat=mats["dark_steel"], bevel=0.002, segs=1)

    kit.cyl("LngThermos", r=0.022, depth=0.072, loc=(-0.075, -0.045, z_deck + 0.218), mat=mats["olive_metal"], verts=12)
    kit.cyl("LngThermosCap", r=0.020, depth=0.022, loc=(-0.075, -0.045, z_deck + 0.262), mat=mats["cream"], verts=12)
    for mi, (mx, my) in enumerate(((0.04, -0.09), (0.095, 0.05))):
        kit.cyl(f"LngMug_{mi}", r=0.016, depth=0.028, loc=(mx, my, z_deck + 0.197), mat=mats["cream"], verts=12)

    # 2 square wooden planter boxes with leafy bushes at (-0.33, -0.33) and (+0.33, +0.33)
    rng = random.Random(710)
    for pi, (px, py) in enumerate(((-0.32, -0.32), (0.32, 0.32))):
        kit.box(f"LngPBox_{pi}", (0.165, 0.165, 0.095), (px, py, z_deck + 0.048), mat=mats["wood_warm"], bevel=0.005, segs=1)
        kit.box(f"LngPSoil_{pi}", (0.135, 0.135, 0.015), (px, py, z_deck + 0.092), mat=mats["soil"], bevel=0.002, segs=1)
        for sx in (-0.068, 0.068):
            for sy in (-0.068, 0.068):
                kit.box(f"LngPPost_{pi}_{sx:.2f}_{sy:.2f}", (0.022, 0.022, 0.105), (px + sx, py + sy, z_deck + 0.052), mat=mats["wood"], bevel=0.002, segs=1)
        for bi in range(10):
            ang = bi * (math.pi * 2.0 / 10.0)
            rr = 0.028 if bi % 2 == 0 else 0.052
            bm_p = bmesh.new()
            bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=rng.uniform(0.032, 0.046))
            p_obj = kit.mesh_obj(f"LngLeaf_{pi}_{bi}", bm_p, mats["foliage_light" if bi % 2 == 0 else "foliage_dark"], smooth=True)
            p_obj.location = (px + math.cos(ang) * rr, py + math.sin(ang) * rr, z_deck + rng.uniform(0.115, 0.155))

    # Octagonal market umbrella + 8-rib vent cap + festoon string lights
    kit.cyl("LngPole", r=0.018, depth=0.70, loc=(0.0, 0.0, z_deck + 0.35), mat=mats["dark_steel"], verts=12)
    z_eave, z_peak, r_umb = z_deck + 0.50, z_deck + 0.67, 0.42
    bm_u = bmesh.new()
    v_top = bm_u.verts.new((0.0, 0.0, z_peak))
    rim_vs = []
    for k in range(8):
        ang = k * (math.pi * 0.25) + math.pi * 0.125
        rim_vs.append(bm_u.verts.new((math.cos(ang) * r_umb, math.sin(ang) * r_umb, z_eave)))
    for k in range(8):
        bm_u.faces.new((v_top, rim_vs[k], rim_vs[(k + 1) % 8]))
    bmesh.ops.solidify(bm_u, geom=bm_u.faces[:], thickness=0.014)
    bmesh.ops.recalc_face_normals(bm_u, faces=bm_u.faces[:])
    kit.mesh_obj("LngCanopy", bm_u, mats["khaki_tan"], smooth=False)

    kit.cyl("LngVentCap", r=0.13, r2=0.022, depth=0.055, loc=(0.0, 0.0, z_peak + 0.018), mat=mats["khaki_tan"], verts=8, smooth=False)
    kit.cyl("LngFinial", r=0.020, depth=0.032, loc=(0.0, 0.0, z_peak + 0.056), mat=mats["steel_grey"], verts=10)

    for k in range(12):
        ang = k * (2.0 * math.pi / 12.0)
        bx, by = math.cos(ang) * 0.37, math.sin(ang) * 0.37
        bm_b = bmesh.new()
        bmesh.ops.create_uvsphere(bm_b, u_segments=10, v_segments=8, radius=0.014)
        b_obj = kit.mesh_obj(f"LngBulb_{k}", bm_b, mats["amber"], smooth=True)
        b_obj.location = (bx, by, z_eave - 0.025)
    shared.add_point_light("LngWarmPt", (0.04, -0.04, z_deck + 0.42), color=(1.0, 0.68, 0.24), energy=1.15, radius=0.08)

    add_shadow_catcher_fn(size=2.5)
    key = "lounge_set"
    bpy.context.scene.render.filepath = os.path.join(out_dir, f"{key}.webp")
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


# ---------------------------------------------------------------------------
# 3. Urban Planter (496x448 4x WebP)
# ---------------------------------------------------------------------------

def render_urban_planter(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 124, 112, 62, 82
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=96)
    mats = _build_decor_materials("Pln")

    # Chamfered light-concrete base slab + +X tan flagstone walkway
    pad_z = 0.068
    hq_kit._chamfer_prism("PlnBasePlinth", 0.97, 0.97, 0.96, 0.96, 0.020, 0.0, 0.082, mats["dark_steel"], bevel=0.005, segs=1)
    hq_kit._chamfer_prism("PlnBaseSlab", 0.95, 0.95, 0.94, 0.94, 0.048, 0.020, 0.080, mats["concrete_light"], bevel=0.008, segs=2)

    # +X sandstone flagstone strip
    kit.box("PlnMortar", (0.24, 0.78, 0.010), (0.31, 0.0, pad_z + 0.002), mat=mats["dark_steel"], bevel=0.002, segs=1)
    rng = random.Random(840)
    for fi in range(7):
        fy = -0.33 + fi * 0.11
        for fx_off, fw, fd in ((-0.052, 0.095, 0.092), (0.052, 0.098, 0.096)):
            kit.box(f"PlnFlag_{fi}_{fx_off:.2f}", (fw, fd, 0.014), (0.31 + fx_off, fy + rng.uniform(-0.008, 0.008), pad_z + 0.006), rot=(0.0, 0.0, rng.uniform(-0.08, 0.08)), mat=mats["sandstone"], bevel=0.004, segs=1)

    # Raised hollow chamfered planter bed centered at (-0.11, 0.0) so dark soil shows cleanly inside concrete rim
    px, py = -0.11, 0.0
    pl_base = hq_kit._chamfer_prism("PlnBedOut", 0.62, 0.72, 0.61, 0.71, 0.085, pad_z, 0.052, mats["concrete_light"], bevel=0.008, segs=2)
    pl_base.location = (px, py, 0.0)
    kit.box("PlnSoil", (0.53, 0.63, 0.036), (px, py, pad_z + 0.092), mat=mats["soil"], bevel=0.004, segs=1)
    for sx in (-0.282, 0.282):
        kit.box(f"PlnRimX_{sx:.2f}", (0.056, 0.64, 0.052), (px + sx, py, pad_z + 0.110), mat=mats["concrete_light"], bevel=0.006, segs=1)
    for sy in (-0.332, 0.332):
        kit.box(f"PlnRimY_{sy:.2f}", (0.56, 0.056, 0.052), (px, py + sy, pad_z + 0.110), mat=mats["concrete_light"], bevel=0.006, segs=1)

    # Sculpted branching park tree trunk + 5 branches
    tx, ty, z_s = px + 0.01, py + 0.02, pad_z + 0.112
    kit.cyl("PlnTrunk", r=0.050, r2=0.028, depth=0.38, loc=(tx, ty, z_s + 0.18), mat=mats["bark"], verts=14)
    branches = [
        ((tx, ty, z_s + 0.26), (tx - 0.17, ty - 0.09, z_s + 0.44)),
        ((tx, ty, z_s + 0.28), (tx + 0.16, ty - 0.12, z_s + 0.45)),
        ((tx, ty, z_s + 0.31), (tx + 0.13, ty + 0.16, z_s + 0.51)),
        ((tx, ty, z_s + 0.30), (tx - 0.14, ty + 0.13, z_s + 0.50)),
        ((tx, ty, z_s + 0.34), (tx, ty, z_s + 0.60)),
    ]
    for bi, (p0, p1) in enumerate(branches):
        shared.add_pipe_path(f"PlnBr_{bi}", [p0, p1], 0.019, mats["bark"], verts=10)

    # Tiered organic foliage tufts with visible branch gaps matching urban_planter_concept.jpg
    crown_clusters = [
        (tx - 0.18, ty - 0.10, z_s + 0.47, 0.098),
        (tx + 0.17, ty - 0.13, z_s + 0.48, 0.095),
        (tx + 0.14, ty + 0.16, z_s + 0.54, 0.102),
        (tx - 0.15, ty + 0.14, z_s + 0.55, 0.100),
        (tx - 0.07, ty - 0.04, z_s + 0.64, 0.108),
        (tx + 0.08, ty + 0.05, z_s + 0.68, 0.102),
        (tx, ty + 0.01, z_s + 0.78, 0.092),
    ]
    for ci, (cx, cy, cz, rad) in enumerate(crown_clusters):
        for si in range(6):
            ox = cx + rng.uniform(-rad * 0.50, rad * 0.50)
            oy = cy + rng.uniform(-rad * 0.50, rad * 0.50)
            oz = cz + rng.uniform(-rad * 0.28, rad * 0.32)
            bm_f = bmesh.new()
            bmesh.ops.create_icosphere(bm_f, subdivisions=2, radius=rad * rng.uniform(0.55, 0.78))
            mat_f = mats["foliage_light"] if (oz >= cz or si % 2 == 0) else mats["foliage_dark"]
            f_obj = kit.mesh_obj(f"PlnFol_{ci}_{si}", bm_f, mat_f, smooth=True)
            f_obj.scale = (1.12, 1.12, 0.86)
            f_obj.location = (ox, oy, oz)

    # River stones around trunk + 5 corner boxwood shrubs + wildflowers
    for ri in range(8):
        ang = ri * (2.0 * math.pi / 8.0)
        rk = kit.boulder(f"PlnStone_{ri}", (0.068, 0.056, 0.038), 900 + ri, mats["concrete_light"], cuts=5, cut_d=0.65, subsurf=1)
        rk.location = (tx + math.cos(ang) * 0.095, ty + math.sin(ang) * 0.095, z_s + 0.008)
    for si, (sx, sy, rr) in enumerate((
        (px - 0.16, py - 0.21, 0.082),
        (px + 0.15, py - 0.20, 0.075),
        (px - 0.16, py + 0.20, 0.078),
        (px + 0.15, py + 0.20, 0.078),
        (px - 0.01, py - 0.23, 0.070),
    )):
        for sub in range(3):
            bm_s = bmesh.new()
            bmesh.ops.create_icosphere(bm_s, subdivisions=2, radius=rr * rng.uniform(0.70, 0.92))
            so = kit.mesh_obj(f"PlnShr_{si}_{sub}", bm_s, mats["foliage_light" if sub == 0 else "foliage_dark"], smooth=True)
            so.location = (sx + rng.uniform(-0.025, 0.025), sy + rng.uniform(-0.025, 0.025), z_s + 0.040 + sub * 0.014)
    for fi, (fx, fy) in enumerate(((px - 0.06, py - 0.14), (px + 0.07, py - 0.16), (px + 0.08, py + 0.12), (px - 0.09, py + 0.12))):
        kit.cyl(f"PlnFlw_{fi}", r=0.011, depth=0.010, loc=(fx, fy, z_s + 0.012), mat=mats["flower_gold"], verts=8)

    # Slatted park bench on +X walkway facing +X
    bx, by = 0.27, -0.08
    for bi in range(3):
        kit.box(f"PlnBenchSeat_{bi}", (0.032, 0.26, 0.014), (bx - 0.03 + bi * 0.036, by, pad_z + 0.078), mat=mats["wood_warm"], bevel=0.002, segs=1)
        kit.box(f"PlnBenchBack_{bi}", (0.014, 0.26, 0.028), (bx - 0.058, by, pad_z + 0.115 + bi * 0.032), rot=(0.0, -0.20, 0.0), mat=mats["wood_warm"], bevel=0.002, segs=1)
    for bly in (by - 0.11, by + 0.11):
        kit.box(f"PlnBLeg_{bly:.2f}", (0.10, 0.018, 0.078), (bx, bly, pad_z + 0.039), mat=mats["dark_steel"], bevel=0.002, segs=1)
        kit.box(f"PlnBPost_{bly:.2f}", (0.018, 0.018, 0.125), (bx - 0.050, bly, pad_z + 0.125), rot=(0.0, -0.20, 0.0), mat=mats["dark_steel"], bevel=0.002, segs=1)

    # Warm bollard path lamp beside bench
    lx, ly = 0.30, 0.20
    kit.cyl("PlnBolBase", r=0.034, depth=0.016, loc=(lx, ly, pad_z + 0.014), mat=mats["dark_steel"], verts=12)
    kit.cyl("PlnBolBody", r=0.024, depth=0.145, loc=(lx, ly, pad_z + 0.088), mat=mats["dark_steel"], verts=12)
    kit.cyl("PlnBolGlow", r=0.022, depth=0.048, loc=(lx, ly, pad_z + 0.180), mat=mats["amber"], verts=12)
    kit.cyl("PlnBolCap", r=0.028, depth=0.016, loc=(lx, ly, pad_z + 0.212), mat=mats["dark_steel"], verts=12)
    shared.add_point_light("PlnBolPt", (lx + 0.02, ly - 0.02, pad_z + 0.19), color=(1.0, 0.66, 0.22), energy=0.85, radius=0.06)

    add_shadow_catcher_fn(size=2.5)
    key = "urban_planter"
    bpy.context.scene.render.filepath = os.path.join(out_dir, f"{key}.webp")
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
