"""High-detail #153 Sculpted Infected Zombies builder (7 archetypes x 8 dirs x 3 frames).

Faithful to share/design/zombies/{walker,runner,leaper,spitter,shocker,boss}_concept.jpg
plus cohesive sculpted armor for brute:
  - ~2.3-head chibi-horror miniature proportions w/ sculpted cranium, brow ridge, sunken sockets,
    emissive eyes, open jaw w/ ivory teeth, tattered jackets/coats, knee-patched trousers,
    laced combat boots, and 3-fingered hands/claws.
  - Strict semantic color invariant: ZERO #5EF2FF cyan pixels on all 7 archetypes
    (shocker uses violet #B85CFF coils + yellow #FFE44D electrodes/lightning;
     spitter uses lime-yellow #B4F22E acid blisters + drool;
     boss uses magenta #F04BFF chest core, dorsal crystals, crystal gauntlet & veins).
"""

import math
import bpy
import bmesh
from mathutils import Vector

import miniature_kit as kit


def make_sculpt_mat(name, hex_dark, hex_light, rough=0.76, metallic=0.0, bump_str=0.08, bump_scale=7.0):
    mat, nb, bsdf = kit.new_material(name)
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 5.2, 2.2), 0.28, 0.72), kit.hex_lin(hex_dark), kit.hex_lin(hex_light))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.26)
    col = nb.mix(edge, col, kit.hex_lin("#E4DED5"), "SCREEN")
    ao = nb.ao(0.11, samples=8)
    col = nb.mix(nb.mr(ao, 0.0, 1.0, 0.46, 0.0), col, (0.025, 0.022, 0.022, 1.0))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", rough)
    kit.bsdf_set(bsdf, "Metallic", metallic)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.24)
    if bump_str > 0.0:
        nrm = nb.bump(nb.noise(co, bump_scale, 2.0), bump_str, 0.005)
        nb.links.new(nrm, bsdf.inputs["Normal"])
    return mat


def make_emissive_mat(name, hex_col, strength=3.0):
    mat, nb, bsdf = kit.new_material(name)
    c = kit.hex_lin(hex_col)
    nb._in(bsdf.inputs["Base Color"], c)
    kit.bsdf_set(bsdf, "Roughness", 0.20)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), c)
    kit.bsdf_set(bsdf, "Emission Strength", strength)
    return mat


def build_unit_materials(z_type):
    m = {
        "pants": make_sculpt_mat(f"{z_type}_Pants", "#22272E", "#363D47", rough=0.86, bump_str=0.06),
        "boots": make_sculpt_mat(f"{z_type}_Boots", "#1E1917", "#362C27", rough=0.72, bump_str=0.05),
        "shirt_dirty": make_sculpt_mat(f"{z_type}_Undershirt", "#82786B", "#ADA08F", rough=0.88),
        "teeth": make_sculpt_mat(f"{z_type}_Teeth", "#BEB49E", "#ECE3CE", rough=0.52, bump_str=0.0),
        "mouth_dark": make_sculpt_mat(f"{z_type}_Mouth", "#1D1014", "#2E191E", rough=0.92, bump_str=0.0),
        "steel": make_sculpt_mat(f"{z_type}_Steel", "#313640", "#525A68", rough=0.42, metallic=0.68, bump_str=0.04),
        "hair_dark": make_sculpt_mat(f"{z_type}_Hair", "#1F1D1B", "#34302C", rough=0.82),
    }
    if z_type == "walker":
        m["coat"] = make_sculpt_mat("W_Coat", "#551F2B", "#7E3143", rough=0.82, bump_str=0.08)
        m["skin"] = make_sculpt_mat("W_Skin", "#AE9C9E", "#D6C4C6", rough=0.74, bump_str=0.04)
        m["eye"] = make_emissive_mat("W_Eye", "#FF2A6D", 3.4)
    elif z_type == "runner":
        m["coat"] = make_sculpt_mat("R_Coat", "#7A1826", "#B32B3D", rough=0.74, bump_str=0.05)
        m["skin"] = make_sculpt_mat("R_Skin", "#B8A494", "#DECABB", rough=0.72, bump_str=0.04)
        m["accent"] = make_sculpt_mat("R_Accent", "#C8671E", "#ED842C", rough=0.66, bump_str=0.03)
        m["eye"] = make_emissive_mat("R_Eye", "#FF8E1F", 3.5)
    elif z_type == "brute":
        m["coat"] = make_sculpt_mat("Br_Coat", "#2B1020", "#4A1C37", rough=0.74)
        m["armor"] = make_sculpt_mat("Br_Armor", "#703E57", "#A36182", rough=0.42, metallic=0.50, bump_str=0.04)
        m["armor_dark"] = make_sculpt_mat("Br_ArmorDk", "#32222B", "#4F3745", rough=0.48, metallic=0.58)
        m["skin"] = make_sculpt_mat("Br_Skin", "#AA8796", "#D2AFBE", rough=0.74)
        m["eye"] = make_emissive_mat("Br_Eye", "#FF3366", 3.5)
    elif z_type == "spitter":
        m["coat"] = make_sculpt_mat("Sp_Coat", "#401C39", "#652E5A", rough=0.82, bump_str=0.07)
        m["apron"] = make_sculpt_mat("Sp_Apron", "#252726", "#3A3E3C", rough=0.86)
        m["skin"] = make_sculpt_mat("Sp_Skin", "#B29F8E", "#D8C6B5", rough=0.74, bump_str=0.04)
        m["sac"] = make_emissive_mat("Sp_Sac", "#B0F024", 2.3)
        m["eye"] = make_emissive_mat("Sp_Eye", "#C0F832", 3.6)
    elif z_type == "leaper":
        m["coat"] = make_sculpt_mat("Lp_Coat", "#5E1C2B", "#892C41", rough=0.80, bump_str=0.07)
        m["pants"] = make_sculpt_mat("Lp_Shorts", "#3E3128", "#5A493D", rough=0.86)
        m["skin"] = make_sculpt_mat("Lp_Skin", "#C2A698", "#E6CCB9", rough=0.70, bump_str=0.05)
        m["bone"] = make_sculpt_mat("Lp_Bone", "#CEC1A2", "#EFE5CC", rough=0.52, bump_str=0.04)
        m["eye"] = make_emissive_mat("Lp_Eye", "#FF2E63", 3.6)
    elif z_type == "shocker":
        m["coat"] = make_sculpt_mat("Sh_Coat", "#272044", "#433870", rough=0.76, bump_str=0.07)
        m["pack"] = make_sculpt_mat("Sh_Pack", "#272936", "#3E4152", rough=0.46, metallic=0.48)
        m["copper"] = make_sculpt_mat("Sh_Copper", "#9C5B32", "#C97D49", rough=0.40, metallic=0.68)
        m["skin"] = make_sculpt_mat("Sh_Skin", "#A498B8", "#CFC3E0", rough=0.74, bump_str=0.04)
        m["coil"] = make_emissive_mat("Sh_Coil", "#B85CFF", 2.8)
        m["eye"] = make_emissive_mat("Sh_Spark", "#FFE44D", 3.8)
    elif z_type == "boss":
        m["coat"] = make_sculpt_mat("Bs_Pants", "#431D47", "#69306E", rough=0.78, bump_str=0.06)
        m["skin"] = make_sculpt_mat("Bs_Skin", "#B8A2C2", "#DFCBE8", rough=0.68, bump_str=0.05)
        m["horn"] = make_sculpt_mat("Bs_Horn", "#4E3B31", "#785D4E", rough=0.62, bump_str=0.08)
        m["leather"] = make_sculpt_mat("Bs_Gauntlet", "#3B2E2C", "#594542", rough=0.60, metallic=0.18)
        m["crystal"] = make_emissive_mat("Bs_Crystal", "#E040FB", 3.0)
        m["eye"] = make_emissive_mat("Bs_Eye", "#FF2E6D", 3.8)
    return m


def _empty(name, parent, loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0)):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def _attach(obj, parent):
    obj.parent = parent
    return obj


def _sphere(name, scale_xyz, loc, mat, parent=None, subdiv=2, smooth=True, rot=(0.0, 0.0, 0.0)):
    bm = bmesh.new()
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    except TypeError:
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, diameter=2.0)
    for v in bm.verts:
        v.co.x *= scale_xyz[0]
        v.co.y *= scale_xyz[1]
        v.co.z *= scale_xyz[2]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = kit.mesh_obj(name, bm, mat, smooth=smooth)
    ob.location = loc
    ob.rotation_euler = rot
    if parent is not None:
        ob.parent = parent
    return ob


def _sculpt_torso(name, waist_xy, chest_xy, height, hunch_x, mat, parent=None, loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), segs=14):
    """Organic 5-ring lofted torso (pelvis -> waist -> ribcage -> traps -> neck) with zero box corners."""
    bm = bmesh.new()
    specs = (
        (waist_xy[0] * 0.92, waist_xy[1] * 0.95, 0.0,            -height * 0.48),
        (waist_xy[0] * 0.86, waist_xy[1] * 0.88, hunch_x * 0.20, -height * 0.22),
        (chest_xy[0],        chest_xy[1],        hunch_x * 0.65,  height * 0.14),
        (chest_xy[0] * 0.90, chest_xy[1] * 0.94, hunch_x * 0.95,  height * 0.38),
        (chest_xy[0] * 0.46, chest_xy[1] * 0.48, hunch_x * 1.05,  height * 0.50),
    )
    rings = []
    for rx, ry, x_off, z_off in specs:
        ring = []
        for k in range(segs):
            a = k * (math.tau / segs)
            ring.append(bm.verts.new((x_off + math.cos(a) * rx, math.sin(a) * ry, z_off)))
        rings.append(ring)
    bm.faces.new(list(reversed(rings[0])))
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for k in range(segs):
            nk = (k + 1) % segs
            bm.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = kit.mesh_obj(name, bm, mat, smooth=True)
    ob.location = loc
    ob.rotation_euler = rot
    if parent is not None:
        ob.parent = parent
    return ob


def _scythe_blade(name, sc, arm_r, mat, parent, side_sgn):
    """Curved 4-section bone mantis scythe sweeping from the forearm toward back-outward."""
    bm = bmesh.new()
    # Profile stations in arm-local coordinates (keeping z well clear of ground & <= 0.40 radial XY)
    pts = (
        (arm_r * 1.60, side_sgn * arm_r * 0.50, -0.025 * sc, arm_r * 0.42, 0.018 * sc),
        (arm_r * 0.90, side_sgn * arm_r * 0.90,  0.030 * sc, arm_r * 0.34, 0.015 * sc),
        (-0.045 * sc,  side_sgn * 0.055 * sc,    0.078 * sc, arm_r * 0.24, 0.011 * sc),
        (-0.125 * sc,  side_sgn * 0.045 * sc,    0.095 * sc, 0.004 * sc,   0.004 * sc),
    )
    rings = []
    for px, py, pz, cw, th in pts:
        v0 = bm.verts.new((px + cw * 0.55, py, pz + th * 0.5))
        v1 = bm.verts.new((px - cw * 0.55, py + side_sgn * th * 0.6, pz))
        v2 = bm.verts.new((px + cw * 0.55, py, pz - th * 0.5))
        v3 = bm.verts.new((px + cw * 0.10, py - side_sgn * th * 0.6, pz))
        rings.append([v0, v1, v2, v3])
    bm.faces.new(list(reversed(rings[0])))
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = kit.mesh_obj(name, bm, mat, smooth=False)
    ob.parent = parent
    return ob


def _facet_crystal(name, r_base, height, loc, rot, mat, parent=None, sides=5):
    bm = bmesh.new()
    ring_bot = []
    ring_mid = []
    for k in range(sides):
        a = k * (math.tau / sides)
        jitter = 0.85 if k % 2 == 0 else 1.05
        ring_bot.append(bm.verts.new((math.cos(a) * r_base * jitter, math.sin(a) * r_base * jitter, 0.0)))
        ring_mid.append(bm.verts.new((math.cos(a) * r_base * 0.72 * jitter, math.sin(a) * r_base * 0.72 * jitter, height * 0.62)))
    v_tip = bm.verts.new((0.0, 0.0, height))
    bm.faces.new(list(reversed(ring_bot)))
    for k in range(sides):
        nk = (k + 1) % sides
        bm.faces.new((ring_bot[k], ring_bot[nk], ring_mid[nk], ring_mid[k]))
        bm.faces.new((ring_mid[k], ring_mid[nk], v_tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = kit.mesh_obj(name, bm, mat, smooth=False)
    ob.location = loc
    ob.rotation_euler = rot
    if parent is not None:
        ob.parent = parent
    return ob


def _sculpt_torso(name, waist_xy, chest_xy, height, hunch_x, mat, parent=None, loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), segs=14):
    """Organic 5-ring lofted torso (pelvis -> waist -> ribcage -> traps -> neck) with zero box corners."""
    bm = bmesh.new()
    specs = (
        (waist_xy[0] * 0.92, waist_xy[1] * 0.95, 0.0,            -height * 0.48),
        (waist_xy[0] * 0.86, waist_xy[1] * 0.88, hunch_x * 0.20, -height * 0.22),
        (chest_xy[0],        chest_xy[1],        hunch_x * 0.65,  height * 0.14),
        (chest_xy[0] * 0.90, chest_xy[1] * 0.94, hunch_x * 0.95,  height * 0.38),
        (chest_xy[0] * 0.46, chest_xy[1] * 0.48, hunch_x * 1.05,  height * 0.50),
    )
    rings = []
    for rx, ry, x_off, z_off in specs:
        ring = []
        for k in range(segs):
            a = k * (math.tau / segs)
            ring.append(bm.verts.new((x_off + math.cos(a) * rx, math.sin(a) * ry, z_off)))
        rings.append(ring)
    bm.faces.new(list(reversed(rings[0])))
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for k in range(segs):
            nk = (k + 1) % segs
            bm.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = kit.mesh_obj(name, bm, mat, smooth=True)
    ob.location = loc
    ob.rotation_euler = rot
    if parent is not None:
        ob.parent = parent
    return ob


def _scythe_blade(name, sc, arm_r, mat, parent, side_sgn):
    """Curved 4-section bone mantis scythe sweeping from the forearm toward back-outward."""
    bm = bmesh.new()
    # Profile stations in arm-local coordinates (keeping z well clear of ground & <= 0.40 radial XY)
    pts = (
        (arm_r * 1.60, side_sgn * arm_r * 0.50, -0.025 * sc, arm_r * 0.42, 0.018 * sc),
        (arm_r * 0.90, side_sgn * arm_r * 0.90,  0.030 * sc, arm_r * 0.34, 0.015 * sc),
        (-0.045 * sc,  side_sgn * 0.055 * sc,    0.078 * sc, arm_r * 0.24, 0.011 * sc),
        (-0.125 * sc,  side_sgn * 0.045 * sc,    0.095 * sc, 0.004 * sc,   0.004 * sc),
    )
    rings = []
    for px, py, pz, cw, th in pts:
        v0 = bm.verts.new((px + cw * 0.55, py, pz + th * 0.5))
        v1 = bm.verts.new((px - cw * 0.55, py + side_sgn * th * 0.6, pz))
        v2 = bm.verts.new((px + cw * 0.55, py, pz - th * 0.5))
        v3 = bm.verts.new((px + cw * 0.10, py - side_sgn * th * 0.6, pz))
        rings.append([v0, v1, v2, v3])
    bm.faces.new(list(reversed(rings[0])))
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = kit.mesh_obj(name, bm, mat, smooth=False)
    ob.parent = parent
    return ob


def _build_boot_leg(name, parent, w, leg_len, sc, mats, bare_claw=False, trousers_mat=None):
    t_mat = trousers_mat or mats["pants"]
    upper_h = leg_len * 0.62
    _attach(kit.cyl(f"{name}_Leg", r=w * 0.62, r2=w * 0.54, depth=upper_h, loc=(0.0, 0.0, -upper_h * 0.5), mat=t_mat, verts=10), parent)
    if bare_claw:
        # Feral bare calf + clawed foot
        _sphere(f"{name}_Paw", (w * 0.82, w * 0.62, w * 0.42), (w * 0.20, 0.0, -leg_len + w * 0.36), mats["skin"], parent=parent, subdiv=2)
        for dy in (-w * 0.30, 0.0, w * 0.30):
            _attach(kit.cyl(f"{name}_Toe_{dy:.2f}", r=0.013 * sc, r2=0.002 * sc, depth=0.055 * sc, loc=(w * 0.90, dy, -leg_len + 0.015 * sc), rot=(0.0, math.pi * 0.48, 0.0), mat=mats["bone"], verts=6, smooth=False), parent)
    else:
        # Torn knee patch + chunky laced combat boot
        _attach(kit.box(f"{name}_Patch", (w * 0.32, w * 0.72, w * 0.36), (w * 0.48, 0.0, -upper_h * 0.55), mat=mats["skin"], bevel=0.004 * sc, segs=1), parent)
        boot_z = -leg_len + w * 0.45
        _attach(kit.cyl(f"{name}_Cuff", r=w * 0.66, depth=w * 0.72, loc=(0.0, 0.0, boot_z + w * 0.22), mat=mats["boots"], verts=10), parent)
        _attach(kit.box(f"{name}_Boot", (w * 1.48, w * 1.10, w * 0.72), (w * 0.24, 0.0, boot_z - w * 0.08), mat=mats["boots"], bevel=0.016 * sc, segs=2), parent)


def _build_arm_hand(name, parent, arm_len, arm_r, sleeve_mat, hand_mat, sc, blade_mat=None, gauntlet_mat=None, delt_mat=None, side_sgn=1.0, extra_gauntlet_r=1.0):
    _sphere(f"{name}_Delt", (arm_r * 1.38, arm_r * 1.28, arm_r * 1.28), (0.0, 0.0, 0.0), delt_mat or sleeve_mat, parent=parent, subdiv=2)
    _attach(kit.cyl(f"{name}_Upper", r=arm_r * 1.05, r2=arm_r * 0.88, depth=arm_len * 0.54, loc=(arm_len * 0.24, 0.0, 0.0), rot=(0.0, math.pi * 0.5 + 0.16, 0.0), mat=sleeve_mat, verts=12), parent)
    _attach(kit.cyl(f"{name}_Fore", r=arm_r * 0.88 * extra_gauntlet_r, r2=arm_r * 0.78 * extra_gauntlet_r, depth=arm_len * 0.48, loc=(arm_len * 0.68, 0.0, -0.028 * sc), rot=(0.0, math.pi * 0.5 + 0.26, 0.0), mat=gauntlet_mat or hand_mat, verts=12), parent)
    hx = arm_len * 0.94
    hz = -0.055 * sc
    _sphere(f"{name}_Palm", (arm_r * 1.20 * extra_gauntlet_r, arm_r * 1.08 * extra_gauntlet_r, arm_r * 0.92 * extra_gauntlet_r), (hx, 0.0, hz), gauntlet_mat or hand_mat, parent=parent, subdiv=2)
    for dy in (-arm_r * 0.62, 0.0, arm_r * 0.62):
        _attach(kit.cyl(f"{name}_Fin_{dy:.2f}", r=arm_r * 0.28, r2=arm_r * 0.14, depth=0.045 * sc, loc=(hx + arm_r * 0.95, dy, hz - 0.008 * sc), rot=(0.0, math.pi * 0.45, 0.0), mat=hand_mat, verts=6), parent)
    if blade_mat is not None:
        _scythe_blade(f"{name}_Scythe", sc, arm_r, blade_mat, parent, side_sgn)
        # Forward curving claw extension on wrist
        _attach(kit.cyl(f"{name}_ClawFwd", r=arm_r * 0.34, r2=0.004 * sc, depth=0.11 * sc, loc=(hx + 0.04 * sc, side_sgn * arm_r * 0.5, hz + 0.01 * sc), rot=(0.0, math.pi * 0.38, side_sgn * 0.18), mat=blade_mat, verts=6, smooth=False), parent)


def _build_zombie_head(parent, hd_loc, hd_r, sc, mats, open_jaw=True, jaw_mat=None):
    hx, hy, hz = hd_loc
    hpiv = _empty("HeadPiv", parent, (hx, hy, hz))
    # Sculpted rounded cranium + slight brow bulge
    _sphere("Cranium", (hd_r * 1.02, hd_r * 0.94, hd_r * 0.98), (0.0, 0.0, 0.04 * sc), mats["skin"], parent=hpiv, subdiv=3)
    _attach(kit.box("BrowRidge", (hd_r * 0.72, hd_r * 1.38, hd_r * 0.30), (hd_r * 0.48, 0.0, 0.045 * sc), mat=mats["skin"], bevel=0.018 * sc, segs=2), hpiv)
    for ey_s in (-1.0, 1.0):
        # Ears & recessed dark sockets + glowing eyes
        _sphere(f"Ear_{ey_s:.0f}", (hd_r * 0.24, hd_r * 0.18, hd_r * 0.34), (-0.01 * sc, ey_s * hd_r * 0.96, 0.02 * sc), mats["skin"], parent=hpiv, subdiv=1)
        _sphere(f"Socket_{ey_s:.0f}", (hd_r * 0.22, hd_r * 0.28, hd_r * 0.22), (hd_r * 0.84, ey_s * hd_r * 0.38, 0.015 * sc), mats["mouth_dark"], parent=hpiv, subdiv=1)
        _sphere(f"Eye_{ey_s:.0f}", (hd_r * 0.18, hd_r * 0.20, hd_r * 0.17), (hd_r * 0.92, ey_s * hd_r * 0.37, 0.015 * sc), mats["eye"], parent=hpiv, subdiv=1)
    if open_jaw:
        _attach(kit.box("LowerJaw", (hd_r * 0.82, hd_r * 1.10, hd_r * 0.44), (hd_r * 0.26, 0.0, -hd_r * 0.62), mat=jaw_mat or mats["skin"], bevel=0.020 * sc, segs=2), hpiv)
        _attach(kit.box("MouthCav", (hd_r * 0.38, hd_r * 0.78, hd_r * 0.30), (hd_r * 0.62, 0.0, -hd_r * 0.44), mat=mats["mouth_dark"], bevel=0.008 * sc, segs=1), hpiv)
        for ti, ty in enumerate((-hd_r * 0.28, -hd_r * 0.10, hd_r * 0.10, hd_r * 0.28)):
            _attach(kit.box(f"ToothU_{ti}", (hd_r * 0.14, hd_r * 0.13, hd_r * 0.14), (hd_r * 0.78, ty, -hd_r * 0.31), mat=mats["teeth"], bevel=0.002 * sc, segs=1), hpiv)
            _attach(kit.box(f"ToothL_{ti}", (hd_r * 0.13, hd_r * 0.12, hd_r * 0.13), (hd_r * 0.74, ty * 0.9, -hd_r * 0.56), mat=mats["teeth"], bevel=0.002 * sc, segs=1), hpiv)
    return hpiv


def build_zombie_rig(z_type, mats, sc):
    """Articulated sculpted miniature infected figurine facing local +X."""
    root = _empty("RootPivot", None, (0.0, 0.0, 0.0))

    is_quad = (z_type == "leaper")
    is_boss = (z_type == "boss")
    is_brute = (z_type == "brute")

    hip_z = 0.215 * sc if not is_quad else 0.155 * sc
    torso_piv = _empty("TorsoPiv", root, (0.0, 0.0, hip_z))
    leg_l = _empty("LegL", root, (0.0, 0.072 * sc if not is_boss else 0.088 * sc, hip_z))
    leg_r = _empty("LegR", root, (0.0, -(0.072 * sc if not is_boss else 0.088 * sc), hip_z))

    # 1. Legs & boots/paws
    leg_w = 0.068 * sc if (is_brute or is_boss) else 0.052 * sc
    _build_boot_leg("LegL", leg_l, leg_w, hip_z, sc, mats, bare_claw=is_quad)
    _build_boot_leg("LegR", leg_r, leg_w, hip_z, sc, mats, bare_claw=is_quad)

    # 2. Organic sculpted torso dimensions & posture (pelvis sphere + 5-ring sculpted torso)
    if z_type == "walker":
        waist_xy, chest_xy = (0.072 * sc, 0.098 * sc), (0.088 * sc, 0.125 * sc)
        t_h, hunch_x = 0.255 * sc, 0.030 * sc
        torso_loc = (0.01 * sc, 0.0, 0.12 * sc)
        torso_lean = (0.0, 0.18, 0.0)
        hd_loc = (0.075 * sc, 0.0, 0.30 * sc)
        hd_r = 0.106 * sc
    elif z_type == "runner":
        waist_xy, chest_xy = (0.066 * sc, 0.088 * sc), (0.082 * sc, 0.112 * sc)
        t_h, hunch_x = 0.240 * sc, 0.042 * sc
        torso_loc = (0.04 * sc, 0.0, 0.115 * sc)
        torso_lean = (0.0, 0.46, 0.0)
        hd_loc = (0.145 * sc, 0.0, 0.265 * sc)
        hd_r = 0.102 * sc
    elif z_type == "leaper":
        waist_xy, chest_xy = (0.064 * sc, 0.076 * sc), (0.094 * sc, 0.114 * sc)
        t_h, hunch_x = 0.250 * sc, 0.036 * sc
        torso_loc = (0.03 * sc, 0.0, 0.085 * sc)
        torso_lean = (0.0, 0.68, 0.0)
        hd_loc = (0.155 * sc, 0.0, 0.165 * sc)
        hd_r = 0.100 * sc
    elif z_type == "spitter":
        waist_xy, chest_xy = (0.086 * sc, 0.112 * sc), (0.106 * sc, 0.136 * sc)
        t_h, hunch_x = 0.265 * sc, 0.048 * sc
        torso_loc = (0.02 * sc, 0.0, 0.12 * sc)
        torso_lean = (0.0, 0.34, 0.0)
        hd_loc = (0.135 * sc, 0.0, 0.225 * sc)
        hd_r = 0.106 * sc
    elif z_type == "shocker":
        waist_xy, chest_xy = (0.074 * sc, 0.100 * sc), (0.092 * sc, 0.128 * sc)
        t_h, hunch_x = 0.255 * sc, 0.028 * sc
        torso_loc = (0.01 * sc, 0.0, 0.12 * sc)
        torso_lean = (0.0, 0.20, 0.0)
        hd_loc = (0.082 * sc, 0.0, 0.30 * sc)
        hd_r = 0.104 * sc
    elif z_type == "boss":
        waist_xy, chest_xy = (0.115 * sc, 0.135 * sc), (0.185 * sc, 0.245 * sc)
        t_h, hunch_x = 0.320 * sc, 0.040 * sc
        torso_loc = (0.01 * sc, 0.0, 0.155 * sc)
        torso_lean = (0.0, 0.16, 0.0)
        hd_loc = (0.105 * sc, 0.0, 0.345 * sc)
        hd_r = 0.102 * sc
    else:  # brute
        waist_xy, chest_xy = (0.096 * sc, 0.124 * sc), (0.126 * sc, 0.168 * sc)
        t_h, hunch_x = 0.280 * sc, 0.024 * sc
        torso_loc = (0.01 * sc, 0.0, 0.140 * sc)
        torso_lean = (0.0, 0.14, 0.0)
        hd_loc = (0.072 * sc, 0.0, 0.320 * sc)
        hd_r = 0.106 * sc

    t_sx, t_sy, t_sz = chest_xy[0] * 2.0, chest_xy[1] * 2.0, t_h
    torso_mat = mats["skin"] if is_boss else mats["coat"]
    _sphere("Pelvis", (waist_xy[0] * 0.95, waist_xy[1] * 0.98, 0.065 * sc), (0.0, 0.0, 0.01 * sc), mats["coat"] if is_boss else mats["pants"], parent=torso_piv, subdiv=2)
    _sculpt_torso("Torso", waist_xy, chest_xy, t_h, hunch_x, torso_mat, parent=torso_piv, loc=torso_loc, rot=torso_lean, segs=14)

    # Rounded inner undershirt / apron chest patch wrapping curved front
    if not is_boss and not is_quad:
        _sphere("InnerShirt", (chest_xy[0] * 0.56, chest_xy[1] * 0.44, t_h * 0.38), (torso_loc[0] + chest_xy[0] * 0.62, 0.0, torso_loc[2] + 0.01 * sc), mats["apron"] if z_type == "spitter" else mats["shirt_dirty"], parent=torso_piv, subdiv=2, rot=torso_lean)

    # 3. Sculpted Head
    hpiv = _build_zombie_head(torso_piv, hd_loc, hd_r, sc, mats, open_jaw=(not is_brute))

    # 4. Arms & Archetype-Specific Details
    sh_z = 0.205 * sc if not is_quad else 0.115 * sc
    sh_y = (chest_xy[1] * 1.06)
    arm_l = _empty("ArmL", torso_piv, (0.02 * sc, sh_y, sh_z))
    arm_r = _empty("ArmR", torso_piv, (0.02 * sc, -sh_y, sh_z))
    arm_r_val = 0.040 * sc if not (is_boss or is_brute) else 0.058 * sc
    arm_len = 0.23 * sc if not is_quad else 0.27 * sc

    if z_type == "walker":
        # Open burgundy jacket coat flaps, lapels, torn shoulder rip, outstretched pale hands
        for sy in (-1.0, 1.0):
            _sphere(f"WCoatFlap_{sy:.0f}", (0.070 * sc, 0.048 * sc, 0.105 * sc), (0.03 * sc, sy * chest_xy[1] * 0.72, 0.095 * sc), mats["coat"], parent=torso_piv, subdiv=2, rot=torso_lean)
            _attach(kit.box(f"WCollar_{sy:.0f}", (0.042 * sc, 0.045 * sc, 0.062 * sc), (0.08 * sc, sy * 0.055 * sc, 0.215 * sc), rot=(0.0, 0.25, sy * 0.18), mat=mats["coat"], bevel=0.008 * sc, segs=1), torso_piv)
        _sphere("WRipSkin", (0.036 * sc, 0.040 * sc, 0.042 * sc), (0.02 * sc, -sh_y - 0.005 * sc, sh_z + 0.015 * sc), mats["skin"], parent=torso_piv, subdiv=2)
        _build_arm_hand("ArmL", arm_l, arm_len, arm_r_val, mats["coat"], mats["skin"], sc, side_sgn=1.0)
        _build_arm_hand("ArmR", arm_r, arm_len, arm_r_val, mats["coat"], mats["skin"], sc, side_sgn=-1.0)

    elif z_type == "runner":
        # Full 10-spike charcoal hair crown (front + sides + back) & glowing orange chest/sleeve stripes
        hair_specs = (
            (0.0, 0.0, 0.11, -0.25), (-0.04, 0.04, 0.10, -0.55), (-0.04, -0.04, 0.10, -0.55),
            (0.05, 0.03, 0.10, 0.28), (0.05, -0.03, 0.10, 0.28),
            (-0.08, 0.0, 0.07, -0.95), (-0.06, 0.07, 0.06, -0.75), (-0.06, -0.07, 0.06, -0.75),
            (0.01, 0.08, 0.07, -0.15), (0.01, -0.08, 0.07, -0.15),
        )
        for hi, (hx, hy, hz, hrot) in enumerate(hair_specs):
            _attach(kit.cyl(f"RHair_{hi}", r=0.034 * sc, r2=0.005 * sc, depth=0.088 * sc, loc=(hx * sc, hy * sc, hz * sc), rot=(0.0, hrot, 0.0), mat=mats["hair_dark"], verts=6, smooth=False), hpiv)
        _sphere("RStripeBelt", (0.034 * sc, chest_xy[1] * 0.96, 0.022 * sc), (torso_loc[0] + chest_xy[0] * 0.66, 0.0, torso_loc[2] + 0.015 * sc), mats["accent"], parent=torso_piv, subdiv=1, rot=torso_lean)
        for sy in (-0.048 * sc, 0.048 * sc):
            _attach(kit.box(f"RStripeV_{sy:.2f}", (0.028 * sc, 0.028 * sc, t_h * 0.65), (torso_loc[0] + chest_xy[0] * 0.78, sy, torso_loc[2] + 0.025 * sc), rot=(0.0, 0.46, sy * -1.4), mat=mats["accent"], bevel=0.005 * sc, segs=1), torso_piv)
        _build_arm_hand("ArmL", arm_l, arm_len, arm_r_val, mats["coat"], mats["skin"], sc, side_sgn=1.0)
        _build_arm_hand("ArmR", arm_r, arm_len, arm_r_val, mats["coat"], mats["skin"], sc, side_sgn=-1.0)
        for arm_p, anm in ((arm_l, "L"), (arm_r, "R")):
            _attach(kit.box(f"RSleeveStripe_{anm}", (arm_len * 0.46, 0.018 * sc, 0.018 * sc), (arm_len * 0.25, 0.0, arm_r_val * 0.92), rot=(0.0, 0.16, 0.0), mat=mats["accent"], bevel=0.004 * sc, segs=1), arm_p)

    elif z_type == "leaper":
        # Sculpted brown torn shorts + exposed muscular flesh deltoids/biceps + 4 bold ivory dorsal spines + curved forearm scythes
        _sphere("LpShorts", (waist_xy[0] * 1.05, waist_xy[1] * 1.08, 0.072 * sc), (0.0, 0.0, 0.01 * sc), mats["pants"], parent=torso_piv, subdiv=2)
        for k, (bx, bz, tilt) in enumerate(((-0.095, 0.155, -0.62), (-0.030, 0.195, -0.50), (0.035, 0.195, -0.38), (0.095, 0.160, -0.22))):
            _attach(kit.cyl(f"LpSpine_{k}", r=0.035 * sc, r2=0.004 * sc, depth=0.190 * sc, loc=(bx * sc, 0.0, bz * sc), rot=(0.0, tilt, 0.0), mat=mats["bone"], verts=7, smooth=False), torso_piv)
        _build_arm_hand("ArmL", arm_l, arm_len, arm_r_val * 1.18, mats["skin"], mats["skin"], sc, blade_mat=mats["bone"], side_sgn=1.0)
        _build_arm_hand("ArmR", arm_r, arm_len, arm_r_val * 1.18, mats["skin"], mats["skin"], sc, blade_mat=mats["bone"], side_sgn=-1.0)

    elif z_type == "spitter":
        # High bulging glowing acid-lime dorsal pustule cluster visible from front & back + chin goiter + dripping drool
        for sy in (-1.0, 1.0):
            _sphere(f"SpCoatFlap_{sy:.0f}", (0.075 * sc, 0.052 * sc, 0.115 * sc), (0.02 * sc, sy * chest_xy[1] * 0.72, 0.085 * sc), mats["coat"], parent=torso_piv, subdiv=2, rot=torso_lean)
        sac_specs = (
            (-0.040, -0.020, 0.285, (0.145, 0.135, 0.130)),
            (-0.085,  0.075, 0.240, (0.085, 0.080, 0.080)),
            (-0.095, -0.085, 0.205, (0.078, 0.074, 0.072)),
            ( 0.020, -0.095, 0.270, (0.070, 0.068, 0.068)),
            ( 0.015,  0.085, 0.265, (0.065, 0.062, 0.064)),
        )
        for si, (sx, sy, sz, (rx, ry, rz)) in enumerate(sac_specs):
            _sphere(f"SpSac_{si}", (rx * sc, ry * sc, rz * sc), (sx * sc, sy * sc, sz * sc), mats["sac"], parent=torso_piv, subdiv=2)
        _sphere("SpGoiter", (0.068 * sc, 0.072 * sc, 0.056 * sc), (hd_loc[0] + 0.010 * sc, 0.0, hd_loc[2] - hd_r * 0.90), mats["sac"], parent=torso_piv, subdiv=2)
        _attach(kit.cyl("SpDrool", r=0.015 * sc, r2=0.008 * sc, depth=0.110 * sc, loc=(hd_r * 0.88, 0.0, -hd_r * 0.98), mat=mats["sac"], verts=8), hpiv)
        _sphere("SpDropTip", (0.018 * sc, 0.018 * sc, 0.020 * sc), (hd_r * 0.88, 0.0, -hd_r * 1.54), mats["sac"], parent=hpiv, subdiv=1)
        _build_arm_hand("ArmL", arm_l, arm_len * 0.96, arm_r_val * 1.12, mats["coat"], mats["skin"], sc, side_sgn=1.0)
        _build_arm_hand("ArmR", arm_r, arm_len * 0.96, arm_r_val * 1.12, mats["coat"], mats["skin"], sc, side_sgn=-1.0)

    elif z_type == "shocker":
        # Rounded transformer backpack + 4-ring violet coils + larger yellow orbs + thicker arc + wide cables + chunky copper gauntlets
        _attach(kit.box("ShPack", (0.125 * sc, 0.21 * sc, 0.23 * sc), (-0.11 * sc, 0.0, 0.17 * sc), mat=mats["pack"], bevel=0.028 * sc, segs=2), torso_piv)
        coil_tops = []
        for sy in (-0.076 * sc, 0.076 * sc):
            tilt_x = 0.16 if sy > 0 else -0.16
            cx_p, cy_p, cz_p = -0.135 * sc, sy, 0.365 * sc
            _attach(kit.cyl(f"ShRod_{sy:.2f}", r=0.022 * sc, r2=0.016 * sc, depth=0.22 * sc, loc=(cx_p, cy_p, cz_p), rot=(tilt_x, -0.15, 0.0), mat=mats["steel"], verts=10), torso_piv)
            for ri in range(4):
                rz = 0.29 * sc + ri * 0.036 * sc
                _attach(kit.cyl(f"ShCoil_{sy:.2f}_{ri}", r=0.036 * sc, depth=0.018 * sc, loc=(cx_p - (ri - 1) * 0.005 * sc, cy_p, rz), rot=(tilt_x, -0.15, 0.0), mat=mats["coil"], verts=12), torso_piv)
            tip_loc = (-0.155 * sc, sy * 1.28, 0.48 * sc)
            _sphere(f"ShOrb_{sy:.2f}", (0.038 * sc, 0.038 * sc, 0.038 * sc), tip_loc, mats["eye"], parent=torso_piv, subdiv=2)
            coil_tops.append(tip_loc)
        arc_pts = [coil_tops[0], (-0.17 * sc, -0.035 * sc, 0.515 * sc), (-0.145 * sc, 0.035 * sc, 0.465 * sc), coil_tops[1]]
        for ai in range(len(arc_pts) - 1):
            p0, p1 = Vector(arc_pts[ai]), Vector(arc_pts[ai + 1])
            dv = p1 - p0
            _attach(kit.cyl(f"ShArc_{ai}", r=0.012 * sc, depth=dv.length, loc=(p0 + p1) * 0.5, rot=dv.normalized().to_track_quat("Z", "Y").to_euler(), mat=mats["eye"], verts=6), torso_piv)
        for side, sgn in (("L", 1.0), ("R", -1.0)):
            _attach(kit.cyl(f"ShGland_{side}", r=0.024 * sc, depth=0.03 * sc, loc=(-0.11 * sc, sgn * 0.115 * sc, 0.12 * sc), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["steel"], verts=8), torso_piv)
            c_pts = [(-0.11 * sc, sgn * 0.12 * sc, 0.12 * sc), (-0.05 * sc, sgn * 0.19 * sc, 0.035 * sc), (0.09 * sc, sgn * 0.165 * sc, 0.125 * sc)]
            for ci in range(len(c_pts) - 1):
                p0, p1 = Vector(c_pts[ci]), Vector(c_pts[ci + 1])
                dv = p1 - p0
                _attach(kit.cyl(f"ShCord_{side}_{ci}", r=0.015 * sc, depth=dv.length, loc=(p0 + p1) * 0.5, rot=dv.normalized().to_track_quat("Z", "Y").to_euler(), mat=mats["pack"], verts=8), torso_piv)
        _build_arm_hand("ArmL", arm_l, arm_len, arm_r_val, mats["coat"], mats["skin"], sc, gauntlet_mat=mats["copper"], side_sgn=1.0, extra_gauntlet_r=1.18)
        _build_arm_hand("ArmR", arm_r, arm_len, arm_r_val, mats["coat"], mats["skin"], sc, gauntlet_mat=mats["copper"], side_sgn=-1.0, extra_gauntlet_r=1.18)

    elif z_type == "boss":
        # Heroic V-tapered Crystal Titan: purple trousers & belt, sculpted pecs & giant delts, thick curved bull horns, diamond core + veins, 5 bold dorsal crystals, oversized crystal gauntlet + left steel shackle
        _sphere("BossTrouser", (waist_xy[0] * 1.04, waist_xy[1] * 1.08, 0.068 * sc), (0.0, 0.0, 0.01 * sc), mats["coat"], parent=torso_piv, subdiv=2)
        _attach(kit.cyl("BossBelt", r=waist_xy[1] * 1.04, r2=waist_xy[1] * 1.06, depth=0.044 * sc, loc=(0.005 * sc, 0.0, 0.035 * sc), mat=mats["leather"], verts=14), torso_piv)
        _attach(kit.box("BossBuckle", (0.03 * sc, 0.065 * sc, 0.052 * sc), (waist_xy[0] * 1.02, 0.0, 0.035 * sc), mat=mats["steel"], bevel=0.006 * sc, segs=1), torso_piv)
        for sy in (-1.0, 1.0):
            _sphere(f"BossPec_{sy:.0f}", (0.068 * sc, 0.095 * sc, 0.072 * sc), (chest_xy[0] * 0.62, sy * 0.095 * sc, 0.195 * sc), mats["skin"], parent=torso_piv, subdiv=2)
            _sphere(f"BossLat_{sy:.0f}", (0.090 * sc, 0.072 * sc, 0.098 * sc), (-0.015 * sc, sy * chest_xy[1] * 0.85, 0.215 * sc), mats["skin"], parent=torso_piv, subdiv=2)
            # 3-segment curved bull/demon horns
            _attach(kit.cyl(f"BossHornA_{sy:.0f}", r=0.038 * sc, r2=0.026 * sc, depth=0.085 * sc, loc=(0.00 * sc, sy * hd_r * 0.90, 0.075 * sc), rot=(-sy * 0.75, 0.12, 0.0), mat=mats["horn"], verts=10), hpiv)
            _attach(kit.cyl(f"BossHornB_{sy:.0f}", r=0.026 * sc, r2=0.015 * sc, depth=0.085 * sc, loc=(0.02 * sc, sy * hd_r * 1.38, 0.135 * sc), rot=(-sy * 0.25, 0.26, 0.0), mat=mats["horn"], verts=10), hpiv)
            _attach(kit.cyl(f"BossHornC_{sy:.0f}", r=0.015 * sc, r2=0.004 * sc, depth=0.075 * sc, loc=(0.04 * sc, sy * hd_r * 1.44, 0.205 * sc), rot=(sy * 0.22, 0.36, 0.0), mat=mats["horn"], verts=10), hpiv)
        for bx_c, by_c, bz_c, rc_h in ((hd_r * 0.68, 0.0, 0.095, 0.048), (hd_r * 0.56, -0.042 * sc, 0.088, 0.036), (hd_r * 0.56, 0.042 * sc, 0.088, 0.036)):
            _facet_crystal(f"BossHeadCry_{by_c:.2f}", 0.018 * sc, rc_h * sc, (bx_c, by_c, bz_c * sc), (by_c * 2.5, 0.45, 0.0), mats["crystal"], parent=hpiv, sides=5)
        # Large faceted magenta chest core + 4 glowing vein ridges across chest/shoulders
        _facet_crystal("BossCore", 0.058 * sc, 0.042 * sc, (chest_xy[0] * 0.88, 0.0, 0.195 * sc), (0.0, math.pi * 0.5, 0.0), mats["crystal"], parent=torso_piv, sides=4)
        for vi, (vx, vy, vz, r0, r1) in enumerate((
            (0.14,  0.10, 0.23, -0.6, 0.3),
            (0.14, -0.10, 0.23,  0.6, 0.3),
            (0.12,  0.13, 0.15, -0.9, 0.2),
            (0.12, -0.13, 0.15,  0.9, 0.2),
        )):
            _attach(kit.box(f"BossVein_{vi}", (0.024 * sc, 0.085 * sc, 0.016 * sc), (vx * sc, vy * sc, vz * sc), rot=(r0, r1, 0.0), mat=mats["crystal"], bevel=0.002 * sc, segs=1), torso_piv)
        # 5 bold faceted dorsal crystals erupting from upper back & traps
        for k, (bx, by, bz, rot_y, rad_c, h_c) in enumerate((
            (-0.08,  0.0,  0.30, -0.35, 0.048, 0.25),
            (-0.10, -0.11, 0.26, -0.46, 0.038, 0.19),
            (-0.10,  0.11, 0.26, -0.46, 0.038, 0.19),
            (-0.02, -0.17, 0.27, -0.24, 0.032, 0.15),
            (-0.02,  0.17, 0.27, -0.24, 0.032, 0.15),
        )):
            _facet_crystal(f"BossBackCry_{k}", rad_c * sc, h_c * sc, (bx * sc, by * sc, bz * sc), (by * 1.1, rot_y, 0.0), mats["crystal"], parent=torso_piv, sides=5)
        # Giant muscular delts + left shackle arm (w/ hanging chain links) + oversized right crystal gauntlet
        _sphere("BossDeltL", (0.090 * sc, 0.090 * sc, 0.086 * sc), (0.0, 0.0, 0.01 * sc), mats["skin"], parent=arm_l, subdiv=2)
        _build_arm_hand("ArmL", arm_l, arm_len, arm_r_val, mats["skin"], mats["skin"], sc, delt_mat=mats["skin"], side_sgn=1.0)
        _attach(kit.cyl("BossShackle", r=arm_r_val * 1.28, depth=0.060 * sc, loc=(arm_len * 0.70, 0.0, -0.03 * sc), rot=(0.0, math.pi * 0.5 + 0.26, 0.0), mat=mats["steel"], verts=12), arm_l)
        for ci, dz in enumerate((-0.075 * sc, -0.110 * sc, -0.145 * sc)):
            _attach(kit.box(f"BossChain_{ci}", (0.016 * sc, 0.020 * sc, 0.030 * sc), (arm_len * 0.70, arm_r_val * 1.20, dz), rot=(0.0, 0.15 * ci, 0.4 * (ci % 2)), mat=mats["steel"], bevel=0.004 * sc, segs=1), arm_l)
        _sphere("BossDeltR", (0.098 * sc, 0.098 * sc, 0.094 * sc), (0.0, 0.0, 0.01 * sc), mats["skin"], parent=arm_r, subdiv=2)
        _build_arm_hand("ArmR", arm_r, arm_len * 1.24, arm_r_val * 1.38, mats["skin"], mats["skin"], sc, gauntlet_mat=mats["leather"], delt_mat=mats["skin"], side_sgn=-1.0, extra_gauntlet_r=1.08)
        for gi, (gx, gy, gz, g_h) in enumerate(((0.14, -0.04, 0.03, 0.11), (0.20, -0.05, 0.04, 0.14), (0.25, -0.03, 0.02, 0.11))):
            _facet_crystal(f"BossGauntSpike_{gi}", 0.024 * sc, g_h * sc, (gx * sc, gy * sc, gz * sc), (-0.45, -0.22, 0.0), mats["crystal"], parent=arm_r, sides=5)
        for dy in (-0.042 * sc, -0.014 * sc, 0.014 * sc, 0.042 * sc):
            _facet_crystal(f"BossKnuck_{dy:.3f}", 0.015 * sc, 0.042 * sc, (arm_len * 1.24 * 0.99, dy, -0.052 * sc), (0.0, 1.15, 0.0), mats["crystal"], parent=arm_r, sides=4)

    else:  # brute: rounded dome riot helmet + sculpted cuirass armor + rounded pauldrons + heavy vambraces
        _sphere("BruteHelmetDome", (hd_r * 1.18, hd_r * 1.12, hd_r * 1.05), (0.0, 0.0, 0.045 * sc), mats["armor_dark"], parent=hpiv, subdiv=3)
        _attach(kit.cyl("BruteHelRim", r=hd_r * 1.18, r2=hd_r * 1.12, depth=0.050 * sc, loc=(0.0, 0.0, 0.020 * sc), rot=(0.0, 0.10, 0.0), mat=mats["armor"], verts=14), hpiv)
        _sphere("BruteChinGuard", (hd_r * 0.84, hd_r * 0.98, hd_r * 0.44), (hd_r * 0.24, 0.0, -hd_r * 0.56), mats["armor_dark"], parent=hpiv, subdiv=2)
        _attach(kit.box("BruteVisor", (0.028 * sc, hd_r * 1.22, 0.034 * sc), (hd_r * 1.08, 0.0, 0.016 * sc), mat=mats["eye"], bevel=0.006 * sc, segs=1), hpiv)
        _sculpt_torso("BruteCuirass", (waist_xy[0] * 1.08, waist_xy[1] * 1.08), (chest_xy[0] * 1.12, chest_xy[1] * 1.10), t_h * 0.84, hunch_x, mats["armor"], parent=torso_piv, loc=(torso_loc[0] + 0.008 * sc, 0.0, torso_loc[2] + 0.01 * sc), rot=torso_lean, segs=14)
        _attach(kit.box("BruteSternum", (0.035 * sc, 0.045 * sc, t_h * 0.68), (torso_loc[0] + chest_xy[0] * 1.02, 0.0, torso_loc[2] + 0.015 * sc), rot=torso_lean, mat=mats["armor_dark"], bevel=0.008 * sc, segs=1), torso_piv)
        for sy in (-1.0, 1.0):
            _sphere(f"Pauldron_{sy:.0f}", (0.088 * sc, 0.072 * sc, 0.082 * sc), (0.01 * sc, sy * sh_y, sh_z + 0.025 * sc), mats["armor"], parent=torso_piv, subdiv=2)
            _attach(kit.cyl(f"PauldronBand_{sy:.0f}", r=0.078 * sc, depth=0.022 * sc, loc=(0.01 * sc, sy * sh_y, sh_z - 0.005 * sc), rot=(sy * 0.25, 0.0, 0.0), mat=mats["armor_dark"], verts=12), torso_piv)
        _build_arm_hand("ArmL", arm_l, arm_len, arm_r_val, mats["armor_dark"], mats["skin"], sc, gauntlet_mat=mats["armor"], delt_mat=mats["armor_dark"], side_sgn=1.0)
        _build_arm_hand("ArmR", arm_r, arm_len, arm_r_val, mats["armor_dark"], mats["skin"], sc, gauntlet_mat=mats["armor"], delt_mat=mats["armor_dark"], side_sgn=-1.0)

    return {"root": root, "torso": torso_piv, "leg_l": leg_l, "leg_r": leg_r, "arm_l": arm_l, "arm_r": arm_r, "hip_z": hip_z}


def apply_pose(rig, z_type, dir_idx, frame_idx):
    # frame_idx: 0 (left stride fwd), 1 (neutral), 2 (right stride fwd)
    stride = -1.0 if frame_idx == 0 else (1.0 if frame_idx == 2 else 0.0)
    swing = 0.66 if z_type in ("runner", "leaper") else (0.38 if z_type in ("brute", "boss") else 0.48)
    bob = abs(stride) * 0.022
    # Pitch arms forward (-Y raises outstretched arm closer to horizontal) or downward (+Y) for quadruped leaper
    base_arm_pitch = 0.36 if z_type == "leaper" else (-0.18 if z_type in ("walker", "shocker") else -0.06)
    out_yaw = 0.16 if z_type == "leaper" else 0.0

    rig["root"].rotation_euler = (0.0, 0.0, -dir_idx * (math.pi * 0.25))
    rig["root"].location = (0.0, 0.0, bob)
    rig["leg_l"].rotation_euler = (0.0, stride * swing, 0.0)
    rig["leg_r"].rotation_euler = (0.0, -stride * swing, 0.0)
    rig["arm_l"].rotation_euler = (0.0, base_arm_pitch - stride * swing * 0.55, out_yaw)
    rig["arm_r"].rotation_euler = (0.0, base_arm_pitch + stride * swing * 0.55, -out_yaw)
    rig["torso"].rotation_euler = (stride * 0.05, 0.0, stride * 0.07)
