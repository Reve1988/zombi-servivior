"""High-detail #153 HQ Lv.1~5 procedural miniature builder faithful to share/design/hq/hq_lv1..5_concept.jpg.

Strict visual rules:
  - Camera: ortho 2:1 iso from (+X, -Y, +Z), rotation (60, 0, 45) deg via setup_sprite_scene.
  - Zero #5EF2FF cyan anywhere on unpowered command_hq; all lights/visors/rails use warm amber.
  - Dimensions: 136x148 logical px -> 544x592 native 4x WebP, filling 1 tile boldly with no clipping.
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Matrix, Vector

import miniature_kit as kit


def build_hq_materials():
    """High-contrast miniature model-kit PBR materials for HQ Lv.1~5."""
    mats = {}

    # 1. Olive Armored Hull (painted military olive with AO & subtle edge dry-brush)
    m_ol, nb, bsdf = kit.new_material("HQ_OliveArmor")
    co = nb.coord("Object")
    streaks = nb.noise(nb.vmath("MULTIPLY", co, (1.8, 1.8, 0.55)), 2.2, 2.5)
    base = nb.mix(nb.mr(streaks, 0.30, 0.72), kit.hex_lin("#515F42"), kit.hex_lin("#6D7D5A"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.42)
    base = nb.mix(edge, base, kit.hex_lin("#9BA882"), "SCREEN")
    ao = nb.ao(0.16, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.56, 0.0), base, kit.hex_lin("#23291D"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.62)
    kit.bsdf_set(bsdf, "Metallic", 0.16)
    nb.links.new(nb.bump(nb.noise(co, 12.0, 2.0), 0.07, 0.008), bsdf.inputs["Normal"])
    mats["olive_armor"] = m_ol

    # 2. Lighter Olive-Khaki Trim (turret housing, radar dishes, olive crates)
    m_oll, nb, bsdf = kit.new_material("HQ_OliveLight")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.0), 0.30, 0.70), kit.hex_lin("#687654"), kit.hex_lin("#87956E"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.40)
    base = nb.mix(edge, base, kit.hex_lin("#B0BD96"), "SCREEN")
    ao = nb.ao(0.14, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.48, 0.0), base, kit.hex_lin("#2A3022"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.56)
    kit.bsdf_set(bsdf, "Metallic", 0.22)
    mats["olive_light"] = m_oll

    # 3. Field Khaki-Tan Supply Crate (Lv.1 rooftop box)
    m_tan, nb, bsdf = kit.new_material("HQ_TanCrate")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.5, 2.0), 0.30, 0.70), kit.hex_lin("#8A7A56"), kit.hex_lin("#A9966D"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.32)
    base = nb.mix(edge, base, kit.hex_lin("#C4B38B"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.74)
    mats["tan_crate"] = m_tan

    # 4. Dark Structural Gunmetal Steel (cornice, buttresses, parapet, curbs, doorframe)
    m_st, nb, bsdf = kit.new_material("HQ_DarkSteel")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.4, 2.0), 0.32, 0.70), kit.hex_lin("#293038"), kit.hex_lin("#3F4854"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.59, 0.0, 0.48)
    base = nb.mix(edge, base, kit.hex_lin("#838F9E"), "SCREEN")
    ao = nb.ao(0.15, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.54, 0.0), base, kit.hex_lin("#12161B"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.45)
    kit.bsdf_set(bsdf, "Metallic", 0.62)
    mats["dark_steel"] = m_st

    # 5. Medium Blast Door Steel
    m_door, nb, bsdf = kit.new_material("HQ_BlastDoor")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.34, 0.68), kit.hex_lin("#3E4752"), kit.hex_lin("#56616E"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.38)
    base = nb.mix(edge, base, kit.hex_lin("#8D99A8"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.48)
    kit.bsdf_set(bsdf, "Metallic", 0.55)
    mats["blast_door"] = m_door

    # 6. Deep Gunmetal Barrel / Truss / Louvres
    m_bar, nb, bsdf = kit.new_material("HQ_BarrelMetal")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.4, 2.0), 0.35, 0.68), kit.hex_lin("#1B2026"), kit.hex_lin("#2D343E"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.46)
    base = nb.mix(edge, base, kit.hex_lin("#7A8594"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.33)
    kit.bsdf_set(bsdf, "Metallic", 0.82)
    mats["barrel_metal"] = m_bar

    # 7. Weathered Concrete Pad
    m_con, nb, bsdf = kit.new_material("HQ_ConcretePad")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 1.8, 2.5), 0.32, 0.70), kit.hex_lin("#6B675E"), kit.hex_lin("#868176"))
    crack = nb.mr(nb.voronoi(co, 2.4, "DISTANCE_TO_EDGE"), 0.0, 0.015, 1.0, 0.0)
    base = nb.mix(nb.math("MULTIPLY", crack, 0.55), base, kit.hex_lin("#3B3935"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.60, 0.0, 0.30)
    base = nb.mix(edge, base, kit.hex_lin("#A6A095"), "SCREEN")
    ao = nb.ao(0.18, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.55, 0.0), base, kit.hex_lin("#242320"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.86)
    nb.links.new(nb.bump(nb.noise(co, 12.0, 2.0), 0.12, 0.008), bsdf.inputs["Normal"])
    mats["concrete_pad"] = m_con

    # 8. Roof Deck Asphalt/Composite
    m_deck, nb, bsdf = kit.new_material("HQ_RoofDeck")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.2, 2.0), 0.32, 0.70), kit.hex_lin("#31353B"), kit.hex_lin("#444951"))
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.50, 0.0), base, kit.hex_lin("#191B1F"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.80)
    mats["roof_deck"] = m_deck

    # 9. Plump Burlap Sandbags
    m_bag, nb, bsdf = kit.new_material("HQ_SandbagBurlap")
    co = nb.coord("Object")
    r = nb.objrand()
    base = nb.mix(nb.mr(nb.noise(co, 2.4, 2.0), 0.30, 0.70), kit.hex_lin("#8D7A5A"), kit.hex_lin("#AF9973"))
    base = nb.hsv(base, 0.5, 0.96, nb.mr(r, 0.0, 1.0, 0.91, 1.08))
    ao = nb.ao(0.15, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.56, 0.0), base, kit.hex_lin("#403423"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.90)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.25)
    weave = nb.math(
        "ADD",
        nb.noise(nb.vmath("MULTIPLY", co, (30.0, 4.0, 4.0)), 1.0),
        nb.noise(nb.vmath("MULTIPLY", co, (4.0, 30.0, 4.0)), 1.0),
    )
    nb.links.new(nb.bump(weave, 0.28, 0.008), bsdf.inputs["Normal"])
    mats["sandbag_burlap"] = m_bag

    # 10. Diagonal Yellow-Black Hazard Stripes (threshold ramp & Lv.5 door frame)
    m_haz, nb, bsdf = kit.new_material("HQ_HazardStripes")
    co = nb.coord("Object")
    x, y, z = nb.sep(co)
    diag = nb.math("ADD", nb.math("ADD", x, y), z)
    phase = nb.math("FRACT", nb.math("MULTIPLY", diag, 13.5))
    stripe = nb.mr(phase, 0.48, 0.52, 0.0, 1.0)
    wear = nb.mr(nb.noise(co, 9.0, 2.0), 0.35, 0.75, 0.85, 1.0)
    col = nb.mix(stripe, kit.hex_lin("#1D2024"), kit.hex_lin("#E4A827"))
    col = nb.mix(0.25, col, nb.combine(wear, wear, wear), "MULTIPLY")
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.58)
    mats["hazard_stripes"] = m_haz

    # 11. Warm Tactical Amber Glow (saturated orange-amber for AgX, zero #5EF2FF cyan!)
    m_amb, nb, bsdf = kit.new_material("HQ_AmberGlow")
    amb = kit.hex_lin("#FF7A0A")
    nb._in(bsdf.inputs["Base Color"], amb)
    kit.bsdf_set(bsdf, "Roughness", 0.22)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), amb)
    kit.bsdf_set(bsdf, "Emission Strength", 4.2)
    mats["amber_glow"] = m_amb

    m_core, nb, bsdf = kit.new_material("HQ_AmberCore")
    core_c = kit.hex_lin("#FF8C1A")
    nb._in(bsdf.inputs["Base Color"], core_c)
    kit.bsdf_set(bsdf, "Roughness", 0.18)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), core_c)
    kit.bsdf_set(bsdf, "Emission Strength", 5.8)
    mats["amber_core"] = m_core

    # 12. Worn White Stencil Paint ("01" ~ "05")
    m_stenc, nb, bsdf = kit.new_material("HQ_StencilWhite")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 18.0, 2.0), 0.3, 0.7), kit.hex_lin("#CCD2C7"), kit.hex_lin("#ECEFE8"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.78)
    mats["stencil_white"] = m_stenc

    return mats


# ---------------------------------------------------------------------------
# Precision Geometric Helpers
# ---------------------------------------------------------------------------

def _chamfer_prism(name, bw, bd, tw, td, h, z0, corner_cut, mat, bevel=0.012, segs=2, cx=0.0, cy=0.0):
    """Creates a tapered rectangular/octagonal armor prism centered at (cx, cy, z0..z0+h)."""
    bm = bmesh.new()

    def make_ring(w, d, cut, z):
        hw, hd = w * 0.5, d * 0.5
        if cut > 0.001:
            c = min(cut, hw * 0.45, hd * 0.45)
            pts = [
                (-hw + c, -hd), (hw - c, -hd),
                (hw, -hd + c), (hw, hd - c),
                (hw - c, hd), (-hw + c, hd),
                (-hw, hd - c), (-hw, -hd + c),
            ]
        else:
            pts = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]
        return [bm.verts.new((cx + px, cy + py, z)) for px, py in pts]

    bot = make_ring(bw, bd, corner_cut, z0)
    top = make_ring(tw, td, corner_cut * (tw / max(0.01, bw)), z0 + h)
    n = len(bot)
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = kit.mesh_obj(name, bm, mat)
    if bevel > 0:
        kit.add_bevel(obj, bevel, segs)
    return obj


def _sandbag(name, sx, sy, sz, loc, rot_z, mat, seed):
    """Plump detailed burlap sandbag with middle stitch band."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        r_xz = math.hypot(x * 2.0, y * 2.0)
        dome = max(0.72, 1.0 - 0.17 * (r_xz ** 1.45))
        pinch = 1.0 - 0.09 * math.cos(x * math.pi * 2.0)
        v.co.x = x * sx
        v.co.y = y * sy * pinch
        v.co.z = (z * sz * dome) if z > 0 else (z * sz * 0.86)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = kit.mesh_obj(name, bm, mat, smooth=True)
    obj.location = loc
    obj.rotation_euler = (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), rot_z + rng.uniform(-0.04, 0.04))
    return obj


def _add_point_light(name, loc, color=(1.0, 0.62, 0.16), energy=0.35, radius=0.05):
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color = color
    ld.energy = energy
    ld.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    return obj


def _add_stencil_digits(lv, wall_bw, wall_td_b, wall_t, wall_h, wall_z0, mat):
    """Builds crisp 3D stencil digits '01'..'05' flush on upper-right SW (-Y) bunker face."""
    half_b = wall_bw * 0.5
    half_t = wall_t * 0.5
    slope_ang = math.atan2(half_b - half_t, wall_h)

    # 7-segment bitmask: A(top), B(tr), C(br), D(bot), E(bl), F(tl), G(mid)
    segs_map = {
        "0": ("A", "B", "C", "D", "E", "F"),
        "1": ("B", "C"),
        "2": ("A", "B", "G", "E", "D"),
        "3": ("A", "B", "G", "C", "D"),
        "4": ("F", "G", "B", "C"),
        "5": ("A", "F", "G", "C", "D"),
    }

    dw = 0.030
    dh = 0.052
    st = 0.0085
    thick = 0.0045
    hw = dw * 0.5
    hh = dh * 0.5

    bar_specs = {
        "A": ((0.0, hh - st * 0.5), (dw, st)),
        "G": ((0.0, 0.0), (dw, st)),
        "D": ((0.0, -hh + st * 0.5), (dw, st)),
        "F": ((-hw + st * 0.5, hh * 0.5), (st, hh + st * 0.4)),
        "E": ((-hw + st * 0.5, -hh * 0.5), (st, hh + st * 0.4)),
        "B": ((hw - st * 0.5, hh * 0.5), (st, hh + st * 0.4)),
        "C": ((hw - st * 0.5, -hh * 0.5), (st, hh + st * 0.4)),
    }

    z_mid = wall_z0 + wall_h * 0.63
    t_frac = (z_mid - wall_z0) / wall_h
    y_surf = -(half_b * (1.0 - t_frac) + half_t * t_frac)

    code = f"0{lv}"
    x_start = 0.155 if lv < 5 else 0.145
    for idx, ch in enumerate(code):
        cx = x_start + idx * 0.042
        bm = bmesh.new()
        for seg in segs_map[ch]:
            (bx, bz), (sx, sz) = bar_specs[seg]
            g = bmesh.ops.create_cube(bm, size=1.0)
            for v in g["verts"]:
                v.co.x = v.co.x * sx + bx
                v.co.y = v.co.y * thick
                v.co.z = v.co.z * sz + bz
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        obj = kit.mesh_obj(f"Stencil_{ch}_{idx}", bm, mat)
        obj.location = (cx, y_surf - 0.0085, z_mid)
        obj.rotation_euler = (-slope_ang, 0.0, 0.0)


def _add_armored_visor(name_prefix, face, center_coord, width, height, mats, energy=0.32):
    """Builds deep shrouded armored visor housing with glowing amber light core on -Y or +X wall."""
    cx, cy, cz, slope_rad = center_coord
    is_sw = (face == "-Y")

    # Outer dark steel shroud (recessed inner pocket + proud top hood)
    if is_sw:
        kit.box(f"{name_prefix}_Frame", (width, 0.048, height + 0.022), (cx, cy - 0.010, cz), rot=(-slope_rad, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.006, segs=2)
        kit.box(f"{name_prefix}_Hood", (width + 0.014, 0.062, 0.018), (cx, cy - 0.018, cz + height * 0.5 + 0.006), rot=(-slope_rad, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box(f"{name_prefix}_Glow", (width - 0.030, 0.022, height - 0.012), (cx, cy - 0.024, cz), rot=(-slope_rad, 0.0, 0.0), mat=mats["amber_core"], bevel=0.003, segs=1)
        _add_point_light(f"{name_prefix}_Pt", (cx, cy - 0.09, cz), energy=energy, radius=0.04)
    else:
        kit.box(f"{name_prefix}_Frame", (0.048, width, height + 0.022), (cx + 0.010, cy, cz), rot=(0.0, -slope_rad, 0.0), mat=mats["dark_steel"], bevel=0.006, segs=2)
        kit.box(f"{name_prefix}_Hood", (0.062, width + 0.014, 0.018), (cx + 0.018, cy, cz + height * 0.5 + 0.006), rot=(0.0, -slope_rad, 0.0), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box(f"{name_prefix}_Glow", (0.022, width - 0.030, height - 0.012), (cx + 0.024, cy, cz), rot=(0.0, -slope_rad, 0.0), mat=mats["amber_core"], bevel=0.003, segs=1)
        _add_point_light(f"{name_prefix}_Pt", (cx + 0.09, cy, cz), energy=energy * 0.85, radius=0.04)


def _add_louvre_vent(name, loc, slope_rad, mats, w=0.068, h=0.072):
    """Recessed rectangular wall vent with angled horizontal slats on +X SE wall."""
    x, y, z = loc
    kit.box(f"{name}_Housing", (0.024, w, h), (x + 0.002, y, z), rot=(0.0, -slope_rad, 0.0), mat=mats["dark_steel"], bevel=0.004, segs=1)
    for k in range(5):
        sz = z - h * 0.34 + k * (h * 0.17)
        kit.box(f"{name}_Slat_{k}", (0.016, w - 0.014, 0.008), (x + 0.009, y, sz), rot=(0.0, -slope_rad - 0.32, 0.0), mat=mats["barrel_metal"], bevel=0.001, segs=1)


def _add_crate(name, size, loc, rot_z, mat_body, mat_trim):
    """Ribbed military equipment crate with corner bumpers & lid clasp."""
    sx, sy, sz = size
    kit.box(name, size, loc, rot=(0.0, 0.0, rot_z), mat=mat_body, bevel=0.007, segs=2)
    kit.box(f"{name}_Lid", (sx * 1.03, sy * 1.03, sz * 0.18), (loc[0], loc[1], loc[2] + sz * 0.42), rot=(0.0, 0.0, rot_z), mat=mat_trim, bevel=0.004, segs=1)
    for off in (-0.30, 0.30):
        ox = off * sx * math.cos(rot_z)
        oy = off * sx * math.sin(rot_z)
        kit.box(f"{name}_Band_{off:.1f}", (sx * 0.10, sy * 1.04, sz * 0.96), (loc[0] + ox, loc[1] + oy, loc[2]), rot=(0.0, 0.0, rot_z), mat=mat_trim, bevel=0.002, segs=1)


def _add_roof_hatch(name, loc, mats):
    """Armored rooftop access hatch with perimeter coaming, lid & hinge/handle."""
    x, y, z = loc
    kit.box(f"{name}_Coaming", (0.145, 0.145, 0.028), (x, y, z + 0.014), mat=mats["dark_steel"], bevel=0.005, segs=2)
    kit.box(f"{name}_Lid", (0.118, 0.118, 0.020), (x, y, z + 0.032), mat=mats["blast_door"], bevel=0.005, segs=2)
    kit.box(f"{name}_Handle", (0.044, 0.014, 0.012), (x + 0.024, y - 0.024, z + 0.046), mat=mats["barrel_metal"], bevel=0.002, segs=1)
    kit.box(f"{name}_Hinge", (0.075, 0.020, 0.016), (x - 0.058, y, z + 0.034), mat=mats["dark_steel"], bevel=0.002, segs=1)


def _add_radar_dish(name, loc, aim_az, tilt_deg, scale, mats):
    """Parabolic military comms radar dish with stepped pedestal, yoke arm, spun dish & tripod feed."""
    x, y, z = loc
    # Pedestal & azimuth collar
    kit.box(f"{name}_Base", (0.095 * scale, 0.095 * scale, 0.032 * scale), (x, y, z + 0.016 * scale), rot=(0.0, 0.0, aim_az), mat=mats["dark_steel"], bevel=0.005, segs=2)
    kit.cyl(f"{name}_Collar", r=0.032 * scale, r2=0.028 * scale, depth=0.036 * scale, loc=(x, y, z + 0.048 * scale), mat=mats["olive_light"], verts=14)
    kit.box(f"{name}_Yoke", (0.032 * scale, 0.048 * scale, 0.065 * scale), (x, y, z + 0.080 * scale), rot=(0.0, 0.0, aim_az), mat=mats["dark_steel"], bevel=0.004, segs=1)

    # Build spun concave parabolic dish along +X local axis, then orient by tilt & aim_az
    piv = bpy.data.objects.new(f"{name}_Pivot", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = (x, y, z + 0.112 * scale)
    piv.rotation_euler = (0.0, math.radians(-tilt_deg), aim_az)

    bm = bmesh.new()
    rings = 5
    segs = 20
    r_max = 0.088 * scale
    depth_max = 0.034 * scale
    ring_verts = []
    # Front inner concave rings -> rim -> back outer bowl
    for ri in range(rings + 1):
        u = ri / rings
        rr = 0.005 * scale + (r_max - 0.005 * scale) * u
        dx = depth_max * (u * u)
        ring_verts.append([bm.verts.new((dx, rr * math.cos(2 * math.pi * s / segs), rr * math.sin(2 * math.pi * s / segs))) for s in range(segs)])
    back_rim = [bm.verts.new((depth_max - 0.008 * scale, r_max * 1.03 * math.cos(2 * math.pi * s / segs), r_max * 1.03 * math.sin(2 * math.pi * s / segs))) for s in range(segs)]
    back_hub = [bm.verts.new((-0.016 * scale, 0.022 * scale * math.cos(2 * math.pi * s / segs), 0.022 * scale * math.sin(2 * math.pi * s / segs))) for s in range(segs)]

    for ri in range(rings):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new([ring_verts[ri][s], ring_verts[ri + 1][s], ring_verts[ri + 1][sn], ring_verts[ri][sn]])
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new([ring_verts[-1][s], back_rim[s], back_rim[sn], ring_verts[-1][sn]])
        bm.faces.new([back_rim[s], back_hub[s], back_hub[sn], back_rim[sn]])
    bm.faces.new(ring_verts[0])
    bm.faces.new(list(reversed(back_hub)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    dish = kit.mesh_obj(f"{name}_Dish", bm, mats["olive_light"], smooth=True)
    dish.parent = piv

    # Central feed horn + 3 support struts
    horn = kit.cyl(f"{name}_Horn", r=0.012 * scale, r2=0.007 * scale, depth=0.072 * scale, loc=(0.038 * scale, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=10)
    horn.parent = piv
    for k in range(3):
        ang = k * (math.tau / 3.0) + 0.3
        p0 = Vector((0.026 * scale, 0.070 * scale * math.cos(ang), 0.070 * scale * math.sin(ang)))
        p1 = Vector((0.068 * scale, 0.0, 0.0))
        mid = (p0 + p1) * 0.5
        vec = p1 - p0
        strut = kit.cyl(f"{name}_Strut_{k}", r=0.004 * scale, depth=vec.length, loc=mid, rot=vec.to_track_quat("Z", "Y").to_euler(), mat=mats["dark_steel"], verts=6)
        strut.parent = piv


def _add_pole_beacon(loc, height, mats, energy=0.55):
    """Lv.1 / Lv.2 stepped cylindrical mast + warm amber beacon dome."""
    x, y, z = loc
    kit.cyl("MastFlange", r=0.026, r2=0.022, depth=0.028, loc=(x, y, z + 0.014), mat=mats["dark_steel"], verts=14)
    kit.cyl("MastLow", r=0.015, r2=0.012, depth=height * 0.42, loc=(x, y, z + 0.024 + height * 0.21), mat=mats["dark_steel"], verts=12)
    kit.cyl("MastUp", r=0.010, r2=0.008, depth=height * 0.58, loc=(x, y, z + 0.024 + height * 0.71), mat=mats["barrel_metal"], verts=12)
    top_z = z + 0.024 + height
    kit.cyl("BeaconCollar", r=0.020, r2=0.016, depth=0.018, loc=(x, y, top_z + 0.009), mat=mats["dark_steel"], verts=14)
    kit.cyl("BeaconCap", r=0.017, r2=0.012, depth=0.028, loc=(x, y, top_z + 0.030), mat=mats["amber_core"], verts=14)
    _add_point_light("BeaconLight", (x, y, top_z + 0.042), energy=energy, radius=0.06)


def _add_lattice_tower(loc, height, base_w, top_w, levels, mats, energy=0.70):
    """Lv.3~5 true 3D 4-leg tapered steel lattice tower with X-bracing & beacon."""
    x0, y0, z0 = loc
    bm = bmesh.new()

    def add_bar(p0, p1, r):
        v = p1 - p0
        length = v.length
        if length < 1e-4:
            return
        rot = v.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        mat_xform = Matrix.Translation((p0 + p1) * 0.5) @ rot
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=r, radius2=r, depth=length, matrix=mat_xform)

    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    rings = []
    for i in range(levels + 1):
        t = i / levels
        hw = (base_w * (1.0 - t) + top_w * t) * 0.5
        zz = z0 + height * t
        rings.append([Vector((x0 + sx * hw, y0 + sy * hw, zz)) for sx, sy in corners])

    for i in range(levels):
        r0, r1 = rings[i], rings[i + 1]
        for c in range(4):
            cn = (c + 1) % 4
            add_bar(r0[c], r1[c], 0.0075)
            add_bar(r1[c], r1[cn], 0.0048)
            add_bar(r0[c], r1[cn], 0.0038)
            add_bar(r0[cn], r1[c], 0.0038)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    kit.mesh_obj("HqLatticeTower", bm, mats["barrel_metal"], smooth=False)
    kit.box("LatticePlinth", (base_w + 0.025, base_w + 0.025, 0.022), (x0, y0, z0 + 0.011), mat=mats["dark_steel"], bevel=0.004, segs=1)

    top_z = z0 + height
    kit.cyl("BeaconPlate", r=top_w * 0.85, r2=top_w * 0.72, depth=0.022, loc=(x0, y0, top_z + 0.011), mat=mats["dark_steel"], verts=14)
    kit.cyl("BeaconDome", r=0.021, r2=0.015, depth=0.032, loc=(x0, y0, top_z + 0.035), mat=mats["amber_core"], verts=16)
    _add_point_light("BeaconLight", (x0, y0, top_z + 0.055), energy=energy, radius=0.065)


def _add_exhaust_stacks(loc, mats):
    """Lv.3~4 twin vertical dark-steel exhaust pipes on right terrace."""
    x, y, z = loc
    for idx, (ox, oy, h) in enumerate(((-0.024, -0.020, 0.088), (0.024, 0.018, 0.074))):
        kit.cyl(f"ExBase_{idx}", r=0.024, depth=0.016, loc=(x + ox, y + oy, z + 0.008), mat=mats["dark_steel"], verts=12)
        kit.cyl(f"ExPipe_{idx}", r=0.018, r2=0.016, depth=h, loc=(x + ox, y + oy, z + 0.014 + h * 0.5), mat=mats["barrel_metal"], verts=12)
        kit.cyl(f"ExLip_{idx}", r=0.021, depth=0.010, loc=(x + ox, y + oy, z + 0.014 + h), mat=mats["dark_steel"], verts=12)


def _add_lv1_hvac(loc, mats):
    """Lv.1 boxy louvered HVAC condenser unit + rear curved exhaust pipe elbow."""
    x, y, z = loc
    kit.box("Hvac1Body", (0.165, 0.145, 0.088), (x, y, z + 0.044), mat=mats["olive_light"], bevel=0.008, segs=2)
    kit.box("Hvac1Grille", (0.125, 0.016, 0.058), (x, y - 0.072, z + 0.042), mat=mats["barrel_metal"], bevel=0.002, segs=1)
    for k in range(4):
        sz = z + 0.022 + k * 0.013
        kit.box(f"Hvac1Slat_{k}", (0.114, 0.020, 0.005), (x, y - 0.076, sz), mat=mats["dark_steel"], bevel=0.001, segs=1)
    kit.cyl("Hvac1PipeV", r=0.018, depth=0.056, loc=(x + 0.065, y + 0.072, z + 0.028), mat=mats["dark_steel"], verts=12)
    kit.cyl("Hvac1PipeCap", r=0.022, depth=0.022, loc=(x + 0.065, y + 0.072, z + 0.056), rot=(math.radians(35.0), 0.0, 0.0), mat=mats["barrel_metal"], verts=12)


def _add_lv2_chiller(loc, mats):
    """Lv.2 dark-steel industrial fan chiller unit."""
    x, y, z = loc
    kit.box("ChillerBody", (0.165, 0.145, 0.098), (x, y, z + 0.049), mat=mats["dark_steel"], bevel=0.008, segs=2)
    # Side louvre on -Y face
    for k in range(4):
        kit.box(f"ChillerSlat_{k}", (0.112, 0.018, 0.006), (x, y - 0.074, z + 0.026 + k * 0.015), mat=mats["barrel_metal"], bevel=0.001, segs=1)
    # Recessed circular cooling fan shroud on +X face
    kit.cyl("ChillerFanShroud", r=0.036, depth=0.016, loc=(x + 0.080, y, z + 0.050), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["barrel_metal"], verts=16)
    kit.cyl("ChillerFanHub", r=0.012, depth=0.022, loc=(x + 0.084, y, z + 0.050), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["olive_light"], verts=12)
    for bi in range(6):
        ang = bi * (math.tau / 6.0)
        kit.box(
            f"ChillerBlade_{bi}",
            (0.006, 0.026, 0.008),
            (x + 0.086, y + 0.016 * math.cos(ang), z + 0.050 + 0.016 * math.sin(ang)),
            rot=(ang, 0.0, 0.0),
            mat=mats["olive_light"],
            bevel=0.001,
            segs=1,
        )


def _add_lv2_pintle_mg(loc, mats):
    """Lv.2 pintle-mounted heavy machine gun aiming SE (+X, toward lower-right)."""
    x, y, z = loc
    kit.cyl("MgBase", r=0.036, r2=0.028, depth=0.016, loc=(x, y, z + 0.008), mat=mats["dark_steel"], verts=14)
    kit.cyl("MgPost", r=0.014, depth=0.082, loc=(x, y, z + 0.052), mat=mats["barrel_metal"], verts=10)
    piv = bpy.data.objects.new("MgPivot", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = (x, y, z + 0.100)
    piv.rotation_euler = (0.0, math.radians(-8.0), 0.08)

    def link_p(o):
        o.parent = piv
        return o

    link_p(kit.box("MgRec", (0.105, 0.038, 0.040), (0.0, 0.0, 0.0), mat=mats["barrel_metal"], bevel=0.005, segs=2))
    link_p(kit.box("MgAmmoBox", (0.044, 0.034, 0.046), (0.005, -0.036, -0.006), mat=mats["olive_light"], bevel=0.004, segs=1))
    link_p(kit.cyl("MgShroud", r=0.011, depth=0.072, loc=(0.086, 0.0, 0.004), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=12))
    link_p(kit.cyl("MgBarrel", r=0.006, depth=0.145, loc=(0.125, 0.0, 0.004), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["barrel_metal"], verts=10))
    link_p(kit.cyl("MgMuzzle", r=0.009, depth=0.018, loc=(0.194, 0.0, 0.004), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=10))
    link_p(kit.box("MgGrips", (0.022, 0.040, 0.026), (-0.062, 0.0, 0.006), mat=mats["dark_steel"], bevel=0.003, segs=1))


def _add_cupola_turret(lv, loc, mats):
    """Lv.3 twin autocannon, Lv.4 angular optical pod turret, Lv.5 twin glowing-channel railgun turret."""
    x, y, z = loc
    # Stepped circular armored turret ring
    kit.cyl("TurretRing1", r=0.145 if lv >= 5 else 0.128, r2=0.132 if lv >= 5 else 0.118, depth=0.028, loc=(x, y, z + 0.014), mat=mats["dark_steel"], verts=24)
    kit.cyl("TurretRing2", r=0.112 if lv >= 5 else 0.098, depth=0.024, loc=(x, y, z + 0.038), mat=mats["barrel_metal"], verts=20)

    piv = bpy.data.objects.new("TurretYaw", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = (x, y, z + 0.050)
    piv.rotation_euler = (0.0, 0.0, -0.05 if lv < 5 else 0.0)

    def lp(o):
        o.parent = piv
        return o

    # Main turret body (angular tapered armor)
    if lv == 3:
        lp(_chamfer_prism("TurretHull", 0.21, 0.18, 0.175, 0.155, 0.105, 0.0, 0.022, mats["olive_light"], bevel=0.012, segs=2))
        lp(kit.box("TurretBustle", (0.085, 0.085, 0.044), (-0.035, 0.055, 0.115), mat=mats["olive_armor"], bevel=0.006, segs=2))
        # Center amber sensor optics window
        lp(kit.box("TurretEyeWrap", (0.022, 0.038, 0.032), (0.092, 0.0, 0.068), mat=mats["dark_steel"], bevel=0.003, segs=1))
        lp(kit.box("TurretEye", (0.014, 0.024, 0.020), (0.098, 0.0, 0.068), mat=mats["amber_core"], bevel=0.002, segs=1))
        # Twin perforated autocannon barrels
        for by in (-0.042, 0.042):
            lp(kit.cyl(f"BarrelRoot_{by:.2f}", r=0.018, depth=0.065, loc=(0.115, by, 0.048), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=14))
            lp(kit.cyl(f"BarrelMain_{by:.2f}", r=0.012, depth=0.225, loc=(0.205, by, 0.048), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["barrel_metal"], verts=14))
            for ri in range(4):
                lp(kit.cyl(f"BarrelRing_{by:.2f}_{ri}", r=0.0145, depth=0.014, loc=(0.155 + ri * 0.032, by, 0.048), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=12))
            lp(kit.cyl(f"BarrelTip_{by:.2f}", r=0.015, depth=0.024, loc=(0.312, by, 0.048), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=12))

    elif lv == 4:
        lp(_chamfer_prism("TurretHull", 0.23, 0.20, 0.185, 0.165, 0.115, 0.0, 0.032, mats["olive_light"], bevel=0.012, segs=2))
        lp(kit.box("TurretMantlet", (0.055, 0.135, 0.065), (0.095, 0.0, 0.048), mat=mats["dark_steel"], bevel=0.008, segs=2))
        # Top-right armored targeting pod with 3 recessed optical lenses
        lp(kit.box("SensorPod", (0.088, 0.068, 0.052), (0.010, 0.068, 0.128), mat=mats["olive_armor"], bevel=0.007, segs=2))
        for ly in (0.052, 0.072):
            lp(kit.cyl(f"PodLens_{ly:.2f}", r=0.010, depth=0.016, loc=(0.054, ly, 0.132), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["amber_glow"], verts=10))
        lp(kit.box("TurretEyeWrap", (0.024, 0.042, 0.034), (0.112, 0.0, 0.082), mat=mats["dark_steel"], bevel=0.004, segs=1))
        lp(kit.box("TurretEye", (0.016, 0.028, 0.022), (0.118, 0.0, 0.082), mat=mats["amber_core"], bevel=0.002, segs=1))
        # Twin heavy autocannon barrels with perforated cooling jackets & muzzle brakes
        for by in (-0.045, 0.045):
            lp(kit.cyl(f"BarrelBase_{by:.2f}", r=0.020, depth=0.075, loc=(0.125, by, 0.046), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=14))
            lp(kit.cyl(f"BarrelMain_{by:.2f}", r=0.013, depth=0.255, loc=(0.230, by, 0.046), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["barrel_metal"], verts=14))
            for ri in range(4):
                lp(kit.cyl(f"BarrelCol_{by:.2f}_{ri}", r=0.016, depth=0.016, loc=(0.175 + ri * 0.036, by, 0.046), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=12))
            lp(kit.box(f"MuzzleBrake_{by:.2f}", (0.032, 0.030, 0.030), (0.352, by, 0.046), mat=mats["dark_steel"], bevel=0.004, segs=1))

    else:  # lv == 5: Heavy Twin-Railgun Turret with amber glowing channels
        lp(_chamfer_prism("TurretHull", 0.27, 0.24, 0.21, 0.19, 0.125, 0.0, 0.038, mats["olive_light"], bevel=0.014, segs=2))
        lp(kit.box("TurretTopDeck", (0.14, 0.14, 0.024), (-0.02, 0.0, 0.132), mat=mats["dark_steel"], bevel=0.005, segs=2))
        lp(kit.box("TurretMantlet", (0.068, 0.175, 0.074), (0.112, 0.0, 0.052), mat=mats["dark_steel"], bevel=0.009, segs=2))
        lp(kit.box("TurretEyeWrap", (0.024, 0.046, 0.036), (0.128, 0.0, 0.094), mat=mats["dark_steel"], bevel=0.004, segs=1))
        lp(kit.box("TurretEye", (0.016, 0.030, 0.024), (0.134, 0.0, 0.094), mat=mats["amber_core"], bevel=0.002, segs=1))
        # Twin rectangular electromagnetic railgun barrels + recessed warm amber plasma channels
        for by in (-0.056, 0.056):
            lp(kit.box(f"RailBreech_{by:.2f}", (0.088, 0.054, 0.056), (0.135, by, 0.052), mat=mats["dark_steel"], bevel=0.006, segs=2))
            lp(kit.box(f"RailArmTop_{by:.2f}", (0.30, 0.044, 0.015), (0.285, by, 0.067), mat=mats["olive_light"], bevel=0.003, segs=1))
            lp(kit.box(f"RailArmBot_{by:.2f}", (0.30, 0.044, 0.015), (0.285, by, 0.037), mat=mats["olive_light"], bevel=0.003, segs=1))
            lp(kit.box(f"RailCoreGlow_{by:.2f}", (0.275, 0.048, 0.014), (0.280, by, 0.052), mat=mats["amber_core"], bevel=0.002, segs=1))
            lp(kit.box(f"RailTipCap_{by:.2f}", (0.026, 0.050, 0.048), (0.432, by, 0.052), mat=mats["dark_steel"], bevel=0.004, segs=1))


# ---------------------------------------------------------------------------
# Main Detailed HQ Renderer
# ---------------------------------------------------------------------------

def render_hq_level_detailed(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 130, 124, 65, 98
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=128)
    mats = build_hq_materials()

    # 1. Stepped Foundation Plinth & Concrete Slab (z = 0 .. 0.092)
    if lv < 5:
        _chamfer_prism("HqSteelPlinth", 1.02, 1.02, 1.01, 1.01, 0.042, 0.0, 0.0, mats["dark_steel"], bevel=0.010, segs=2)
        _chamfer_prism("HqConcretePad", 0.95, 0.95, 0.94, 0.94, 0.050, 0.042, 0.0, mats["concrete_pad"], bevel=0.012, segs=2)
    else:
        _chamfer_prism("HqSteelPlinth", 1.10, 1.10, 1.08, 1.08, 0.048, 0.0, 0.075, mats["dark_steel"], bevel=0.012, segs=2)
        _chamfer_prism("HqConcretePad", 1.02, 1.02, 1.00, 1.00, 0.054, 0.048, 0.068, mats["concrete_pad"], bevel=0.012, segs=2)
        # Front SW entrance 2-step concrete stairs projecting neatly on -Y rim
        kit.box("HqStairStep1", (0.28, 0.09, 0.026), (0.0, -0.535, 0.048 + 0.013), mat=mats["concrete_pad"], bevel=0.005, segs=1)
        kit.box("HqStairStep2", (0.26, 0.07, 0.050), (0.0, -0.505, 0.048 + 0.025), mat=mats["concrete_pad"], bevel=0.005, segs=1)
        kit.box("HqStairCheekL", (0.032, 0.11, 0.058), (-0.155, -0.515, 0.048 + 0.029), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("HqStairCheekR", (0.032, 0.11, 0.058), (0.155, -0.515, 0.048 + 0.029), mat=mats["dark_steel"], bevel=0.004, segs=1)

    pad_z = 0.092 if lv < 5 else 0.102

    # 2. Corner Burlap Sandbag Revetments
    if lv < 5:
        corner_bags = [
            ((-0.405, -0.355), math.pi * 0.25),
            ((-0.355, -0.405), math.pi * 0.25),
            ((0.395, -0.395), -math.pi * 0.25),
            ((0.405, 0.355), math.pi * 0.25),
            ((-0.395, 0.395), -math.pi * 0.25),
        ]
        for idx, ((bx, by), rz) in enumerate(corner_bags):
            for tier in range(2):
                _sandbag(f"Bag_{idx}_{tier}", 0.165, 0.105, 0.050, (bx, by, pad_z + 0.022 + tier * 0.042), rz, mats["sandbag_burlap"], 1100 + lv * 37 + idx * 7 + tier)
    else:
        # Lv.5 dense L-shaped stacked corner revetments
        clusters = [
            # Screen-left (-X, -Y)
            [(-0.43, -0.28, 1.48), (-0.42, -0.38, 0.92), (-0.34, -0.44, 0.18)],
            # Screen-bottom / front apex (+X, -Y)
            [(0.28, -0.45, 0.04), (0.39, -0.42, 0.72), (0.45, -0.32, 1.42)],
            # Screen-right (+X, +Y)
            [(0.44, 0.30, 1.52), (0.41, 0.40, 0.85), (0.32, 0.44, 0.08)],
            # Screen-top (-X, +Y)
            [(-0.36, 0.41, 0.78), (-0.42, 0.32, 1.50)],
        ]
        for ci, cl in enumerate(clusters):
            for bi, (bx, by, rz) in enumerate(cl):
                for tier in range(2):
                    _sandbag(f"Bag5_{ci}_{bi}_{tier}", 0.150, 0.095, 0.046, (bx + tier * 0.005, by + tier * 0.004, pad_z + 0.020 + tier * 0.039), rz, mats["sandbag_burlap"], 2500 + ci * 29 + bi * 5 + tier)

    # 3. Sloped Armored 1st-Story Bunker Hull
    hull_bw = 0.72 if lv < 5 else 0.78
    hull_tw = 0.63 if lv < 5 else 0.72
    hull_h = 0.405 if lv < 5 else 0.430
    hull_cut = 0.0 if lv < 5 else 0.065
    _chamfer_prism("HqLowerHull", hull_bw, hull_bw, hull_tw, hull_tw, hull_h, pad_z, hull_cut, mats["olive_armor"], bevel=0.016, segs=2)

    slope_ang = math.atan2((hull_bw - hull_tw) * 0.5, hull_h)
    half_b = hull_bw * 0.5
    half_t = hull_tw * 0.5

    def wall_y_at(z):
        t = (z - pad_z) / hull_h
        return -(half_b * (1.0 - t) + half_t * t)

    def wall_x_at(z):
        t = (z - pad_z) / hull_h
        return half_b * (1.0 - t) + half_t * t

    # Armor panel horizontal seam strips + vertical dividers + 3D rivets
    seam_z = pad_z + hull_h * 0.77
    seam_w = hull_bw * (1.0 - 0.77) + hull_tw * 0.77 + 0.008
    kit.box("HqUpperBandSW", (seam_w * 0.92, 0.014, 0.012), (0.0, wall_y_at(seam_z) - 0.002, seam_z), rot=(-slope_ang, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.002, segs=1)
    kit.box("HqUpperBandSE", (0.014, seam_w * 0.92, 0.012), (wall_x_at(seam_z) + 0.002, 0.0, seam_z), rot=(0.0, -slope_ang, 0.0), mat=mats["dark_steel"], bevel=0.002, segs=1)
    # Vertical center seam on +X SE wall & right half of -Y wall
    v_z = pad_z + hull_h * 0.50
    kit.box("HqVSeamSE", (0.012, 0.010, hull_h * 0.88), (wall_x_at(v_z) + 0.001, 0.0, v_z), rot=(0.0, -slope_ang, 0.0), mat=mats["dark_steel"], bevel=0.002, segs=1)
    kit.box("HqVSeamSW", (0.010, 0.012, hull_h * 0.88), (0.115, wall_y_at(v_z) - 0.001, v_z), rot=(-slope_ang, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.002, segs=1)

    # Rivets along the upper armor band
    for rx in (-0.28, -0.14, 0.04, 0.22, 0.29):
        kit.cyl(f"RivetSW_{rx:.2f}", r=0.0055, depth=0.010, loc=(rx, wall_y_at(seam_z + 0.028) - 0.003, seam_z + 0.028), rot=(math.pi * 0.5 - slope_ang, 0.0, 0.0), mat=mats["dark_steel"], verts=6)
    for ry in (-0.26, -0.10, 0.10, 0.26):
        kit.cyl(f"RivetSE_{ry:.2f}", r=0.0055, depth=0.010, loc=(wall_x_at(seam_z + 0.028) + 0.003, ry, seam_z + 0.028), rot=(0.0, math.pi * 0.5 - slope_ang, 0.0), mat=mats["dark_steel"], verts=6)

    # 4. SW (-Y) Blast Entrance Door, Hazard Ramp, Hooded Amber Visor & Stencil Number
    door_w = 0.25 if lv < 5 else 0.29
    door_h = 0.225 if lv < 5 else 0.240
    door_cx = -0.055 if lv < 5 else -0.045
    door_zc = pad_z + door_h * 0.5
    door_y = wall_y_at(door_zc) - 0.010

    # Chamfered outer doorframe arch + hazard surround on Lv.5
    if lv == 5:
        kit.box("HqDoorHazFrame", (door_w + 0.056, 0.036, door_h + 0.028), (door_cx, door_y - 0.004, door_zc + 0.012), rot=(-slope_ang, 0.0, 0.0), mat=mats["hazard_stripes"], bevel=0.006, segs=2)
    kit.box("HqDoorArch", (door_w + 0.032, 0.044, door_h + 0.014), (door_cx, door_y - 0.008, door_zc + 0.006), rot=(-slope_ang, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.008, segs=2)
    # Recessed blast door leaves
    if lv <= 3:
        # Interlocking stepped blast door seam
        kit.box("DoorLeafL", (door_w * 0.45, 0.024, door_h - 0.018), (door_cx - door_w * 0.22, door_y - 0.020, door_zc - 0.002), rot=(-slope_ang, 0.0, 0.0), mat=mats["blast_door"], bevel=0.004, segs=1)
        kit.box("DoorLeafR", (door_w * 0.45, 0.024, door_h - 0.018), (door_cx + door_w * 0.22, door_y - 0.020, door_zc - 0.002), rot=(-slope_ang, 0.0, 0.0), mat=mats["blast_door"], bevel=0.004, segs=1)
        kit.box("DoorDogLock", (0.036, 0.028, 0.055), (door_cx, door_y - 0.023, door_zc + 0.010), rot=(-slope_ang, 0.0, 0.0), mat=mats["barrel_metal"], bevel=0.003, segs=1)
    else:
        kit.box("DoorLeafL", (door_w * 0.43, 0.024, door_h - 0.018), (door_cx - door_w * 0.225, door_y - 0.020, door_zc - 0.002), rot=(-slope_ang, 0.0, 0.0), mat=mats["blast_door"], bevel=0.004, segs=1)
        kit.box("DoorLeafR", (door_w * 0.43, 0.024, door_h - 0.018), (door_cx + door_w * 0.225, door_y - 0.020, door_zc - 0.002), rot=(-slope_ang, 0.0, 0.0), mat=mats["blast_door"], bevel=0.004, segs=1)
        kit.box("DoorCenterSeal", (0.014, 0.028, door_h - 0.020), (door_cx, door_y - 0.022, door_zc - 0.002), rot=(-slope_ang, 0.0, 0.0), mat=mats["barrel_metal"], bevel=0.002, segs=1)
        for rz in (-0.065, -0.015, 0.035, 0.075):
            kit.box(f"DoorBoltL_{rz:.2f}", (0.012, 0.008, 0.010), (door_cx - 0.028, door_y - 0.032, door_zc + rz), rot=(-slope_ang, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.001, segs=1)
            kit.box(f"DoorBoltR_{rz:.2f}", (0.012, 0.008, 0.010), (door_cx + 0.028, door_y - 0.032, door_zc + rz), rot=(-slope_ang, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.001, segs=1)
        if lv == 5:
            # Right-side armored keypad access panel + amber status button
            kit.box("HqKeypad", (0.032, 0.020, 0.056), (door_cx + door_w * 0.68, wall_y_at(pad_z + 0.14) - 0.008, pad_z + 0.14), rot=(-slope_ang, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.003, segs=1)
            kit.box("HqKeypadDot", (0.012, 0.010, 0.012), (door_cx + door_w * 0.68, wall_y_at(pad_z + 0.15) - 0.016, pad_z + 0.15), rot=(-slope_ang, 0.0, 0.0), mat=mats["amber_core"], bevel=0.001, segs=1)

    # Diagonal yellow/black hazard threshold ramp plate in front of door
    ramp_y = -(half_b + 0.042)
    kit.box("HqDoorRamp", (door_w + 0.018, 0.105, 0.014), (door_cx, ramp_y, pad_z + 0.006), rot=(0.08, 0.0, 0.0), mat=mats["hazard_stripes"], bevel=0.003, segs=1)

    # Amber observation visor above door + stencil number "01".."05"
    visor_z = pad_z + hull_h * 0.69 if lv < 5 else pad_z + hull_h * 0.72
    visor_cx = door_cx + (0.010 if lv < 5 else 0.0)
    visor_w = 0.275 if lv < 5 else 0.220
    _add_armored_visor("VisorSW", "-Y", (visor_cx, wall_y_at(visor_z), visor_z, slope_ang), visor_w, 0.036, mats, energy=0.35)
    if lv == 5:
        # Secondary smaller amber strip directly over blast door lintel
        z_sub = pad_z + door_h + 0.036
        kit.box("VisorSWSubFrame", (0.145, 0.032, 0.024), (door_cx, wall_y_at(z_sub) - 0.008, z_sub), rot=(-slope_ang, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.003, segs=1)
        kit.box("VisorSWSubGlow", (0.120, 0.018, 0.012), (door_cx, wall_y_at(z_sub) - 0.016, z_sub), rot=(-slope_ang, 0.0, 0.0), mat=mats["amber_core"], bevel=0.002, segs=1)

    _add_stencil_digits(lv, hull_bw, hull_bw, hull_tw, hull_h, pad_z, mats["stencil_white"])

    # 5. SE (+X) Wide Observation Amber Slit & Flanking Louvre Vents
    se_z = pad_z + hull_h * 0.56 if lv < 5 else pad_z + hull_h * 0.62
    se_w = 0.365 if lv < 5 else 0.440
    _add_armored_visor("VisorSE", "+X", (wall_x_at(se_z), 0.0, se_z, slope_ang), se_w, 0.044 if lv < 5 else 0.052, mats, energy=0.32)
    if lv < 5:
        v_z_se = pad_z + hull_h * 0.67
        _add_louvre_vent("VentSEFront", (wall_x_at(v_z_se), -0.235, v_z_se), slope_ang, mats)
        _add_louvre_vent("VentSERear", (wall_x_at(v_z_se), 0.235, v_z_se), slope_ang, mats)

    # 6. Overhanging 1st-Story Steel Roof Cornice & Roof Deck
    roof_z = pad_z + hull_h
    cornice_w = hull_tw + (0.065 if lv < 5 else 0.095)
    _chamfer_prism("HqRoofCornice", cornice_w, cornice_w, cornice_w, cornice_w, 0.044, roof_z - 0.006, hull_cut, mats["dark_steel"], bevel=0.010, segs=2)
    deck_w = cornice_w - 0.068
    _chamfer_prism("HqRoofDeck", deck_w, deck_w, deck_w, deck_w, 0.014, roof_z + 0.032, hull_cut * 0.85, mats["roof_deck"], bevel=0.003, segs=1)
    deck_z = roof_z + 0.046

    # 7. Level-Specific Superstructures, Buttresses, Parapets, Dishes & Turrets
    if lv == 1:
        _add_pole_beacon((-0.225, -0.225, deck_z), 0.45, mats, energy=0.55)
        _add_lv1_hvac((-0.075, 0.115, deck_z), mats)
        _add_crate("CrateLv1", (0.125, 0.095, 0.068), (0.135, 0.105, deck_z + 0.034), 0.0, mats["tan_crate"], mats["dark_steel"])
        _add_roof_hatch("HatchLv1", (0.145, -0.105, deck_z), mats)

    elif lv == 2:
        _add_pole_beacon((-0.230, -0.230, deck_z), 0.56, mats, energy=0.60)
        _add_lv2_chiller((-0.070, 0.120, deck_z), mats)
        _add_crate("CrateLv2", (0.115, 0.088, 0.062), (0.115, 0.135, deck_z + 0.031), 0.0, mats["olive_light"], mats["dark_steel"])
        _add_radar_dish("RadarLv2", (0.195, 0.015, deck_z), aim_az=math.radians(30.0), tilt_deg=36.0, scale=0.95, mats=mats)
        _add_lv2_pintle_mg((0.055, -0.155, deck_z), mats)

    elif lv >= 3:
        # Rear-center 2nd-story sloped casemate
        up_b = 0.43 if lv == 3 else (0.45 if lv == 4 else 0.48)
        up_t = 0.37 if lv == 3 else (0.39 if lv == 4 else 0.42)
        up_h = 0.21 if lv < 5 else 0.23
        ux, uy = (-0.035, 0.035) if lv < 5 else (-0.030, 0.030)
        _chamfer_prism("HqUpperCasemate", up_b, up_b, up_t, up_t, up_h, deck_z, 0.0 if lv < 5 else 0.030, mats["olive_armor"], bevel=0.012, segs=2, cx=ux, cy=uy)
        up_slope = math.atan2((up_b - up_t) * 0.5, up_h)
        up_mid_b = (up_b + up_t) * 0.25 + up_t * 0.25  # face offset at z = 62%
        up_face_off = (up_b * 0.38 + up_t * 0.62) * 0.5
        up_slit_z = deck_z + up_h * 0.60
        _add_armored_visor("UpVisorSW", "-Y", (ux, uy - up_face_off, up_slit_z, up_slope), up_t * 0.52, 0.034, mats, energy=0.28)
        _add_armored_visor("UpVisorSE", "+X", (ux + up_face_off, uy, up_slit_z, up_slope), up_t * 0.52, 0.034, mats, energy=0.28)

        up_cap_w = up_t + 0.048
        _chamfer_prism("HqUpperCap", up_cap_w, up_cap_w, up_cap_w, up_cap_w, 0.036, deck_z + up_h - 0.004, 0.0 if lv < 5 else 0.025, mats["dark_steel"], bevel=0.008, segs=2, cx=ux, cy=uy)
        _chamfer_prism("HqUpperDeck", up_cap_w - 0.052, up_cap_w - 0.052, up_cap_w - 0.052, up_cap_w - 0.052, 0.010, deck_z + up_h + 0.028, 0.0, mats["roof_deck"], bevel=0.002, segs=1, cx=ux, cy=uy)
        up_top_z = deck_z + up_h + 0.038

        # Twin-cannon cupola / railgun turret mounted on upper deck
        _add_cupola_turret(lv, (ux, uy, up_top_z), mats)

        # Terrace equipment + radar dishes + rear lattice tower
        front_radar_pos = (0.155, -0.255, deck_z) if lv == 5 else (0.135, -0.235, deck_z)
        _add_radar_dish("RadarFront", front_radar_pos, aim_az=math.radians(-18.0), tilt_deg=34.0, scale=0.86 if lv == 3 else 0.90, mats=mats)
        _add_crate("TerraceCrateSW", (0.095, 0.072, 0.052), (-0.155, -0.245, deck_z + 0.026), 0.0, mats["olive_light"], mats["dark_steel"])

        if lv == 3:
            _add_roof_hatch("HatchLv3", (-0.015, -0.235, deck_z), mats)
            _add_crate("TerraceCrateSE", (0.088, 0.068, 0.050), (0.220, -0.035, deck_z + 0.025), math.pi * 0.5, mats["olive_light"], mats["dark_steel"])
            _add_exhaust_stacks((0.235, 0.115, deck_z), mats)
            _add_lattice_tower((-0.205, 0.215, deck_z), height=0.66, base_w=0.088, top_w=0.042, levels=6, mats=mats, energy=0.68)

        elif lv == 4:
            # 4 Heavy Vertical Steel Corner Buttresses clamping 1st-story corners
            bx_pos = half_b - 0.008
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    kit.box(
                        f"HqButtress_{int(sx)}_{int(sy)}",
                        (0.110, 0.110, hull_h + 0.095),
                        (sx * bx_pos, sy * bx_pos, pad_z + (hull_h + 0.095) * 0.5),
                        mat=mats["dark_steel"],
                        bevel=0.010,
                        segs=2,
                    )
            _add_radar_dish("RadarLeft", (-0.268, -0.185, deck_z), aim_az=math.radians(-118.0), tilt_deg=34.0, scale=0.82, mats=mats)
            _add_roof_hatch("HatchLv4", (-0.015, -0.235, deck_z), mats)
            _add_crate("TerraceCrateSE", (0.092, 0.070, 0.054), (0.225, -0.030, deck_z + 0.027), math.pi * 0.5, mats["olive_light"], mats["dark_steel"])
            _add_exhaust_stacks((0.240, 0.115, deck_z), mats)
            _add_lattice_tower((-0.210, 0.215, deck_z), height=0.72, base_w=0.092, top_w=0.042, levels=7, mats=mats, energy=0.74)

        else:  # lv == 5: Octagonal Heavy Bastion Buttresses + Crenellated Parapet + Dense Terrace Gear
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    # Twin flanking vertical steel ribs + angled outer corner pillar
                    kit.box(f"BastionPillarA_{int(sx)}_{int(sy)}", (0.082, 0.115, hull_h + 0.120), (sx * (half_b - 0.004), sy * (half_b - 0.095), pad_z + (hull_h + 0.120) * 0.5), mat=mats["dark_steel"], bevel=0.010, segs=2)
                    kit.box(f"BastionPillarB_{int(sx)}_{int(sy)}", (0.115, 0.082, hull_h + 0.120), (sx * (half_b - 0.095), sy * (half_b - 0.004), pad_z + (hull_h + 0.120) * 0.5), mat=mats["dark_steel"], bevel=0.010, segs=2)
            # Continuous thick crenellated dark steel roof parapet wall
            p_rad = cornice_w * 0.465
            p_h = 0.088
            p_z = deck_z + p_h * 0.5 - 0.012
            p_len = cornice_w - 0.165
            for sign in (-1.0, 1.0):
                kit.box(f"ParapetX_{int(sign)}", (p_len, 0.046, p_h), (0.0, sign * p_rad, p_z), mat=mats["dark_steel"], bevel=0.007, segs=2)
                kit.box(f"ParapetY_{int(sign)}", (0.046, p_len, p_h), (sign * p_rad, 0.0, p_z), mat=mats["dark_steel"], bevel=0.007, segs=2)
            # Raised octagonal corner merlons
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    kit.box(f"Merlon_{int(sx)}_{int(sy)}", (0.115, 0.115, 0.112), (sx * (p_rad - 0.025), sy * (p_rad - 0.025), deck_z + 0.042), rot=(0.0, 0.0, math.pi * 0.25), mat=mats["dark_steel"], bevel=0.008, segs=2)

            # Twin radar dishes + armored terrace comms/cooling cabinets & crates
            _add_radar_dish("RadarLeft5", (-0.290, -0.175, deck_z), aim_az=math.radians(-118.0), tilt_deg=34.0, scale=0.84, mats=mats)
            _add_crate("CabSW1", (0.098, 0.068, 0.056), (-0.030, -0.260, deck_z + 0.028), 0.0, mats["olive_armor"], mats["dark_steel"])
            _add_crate("CabSE1", (0.072, 0.105, 0.058), (0.265, -0.055, deck_z + 0.029), 0.0, mats["olive_light"], mats["dark_steel"])
            _add_crate("CabSE2", (0.072, 0.105, 0.070), (0.265, 0.075, deck_z + 0.035), 0.0, mats["olive_armor"], mats["dark_steel"])
            _add_lattice_tower((-0.240, 0.240, deck_z), height=0.80, base_w=0.102, top_w=0.044, levels=8, mats=mats, energy=0.82)

    add_shadow_catcher_fn(size=2.8)
    key = f"hq_lv{lv}"
    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
