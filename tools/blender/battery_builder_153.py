"""High-detail #153 Battery Bank Lv.1~3 procedural miniature builder + shared #153 infra helpers.

Faithful to share/design/battery_bank/battery_lv1..3_concept.jpg:
  - Camera: ortho 2:1 iso (+X, -Y, +Z), rotation (60, 0, 45) deg via setup_sprite_scene.
  - Dimensions: 118x102 logical px -> 472x408 native 4x WebP for uniform pad sizing across Lv.1~3.
  - Semantic color: Powered energy storage facility -> #5EF2FF cyan glowing charge bars ONLY.
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Vector

import miniature_kit as kit


# ---------------------------------------------------------------------------
# Shared PBR Materials & Geometric Kit (reused across battery/barracks/workshop/lab)
# ---------------------------------------------------------------------------

def build_infra_materials(prefix="Inf"):
    """Rich miniature model-kit PBR materials shared across all 4 concept-art infra builders."""
    mats = {}

    # 1. Weathered Warm Concrete Pad (micro-cracks + AO + pointiness wear)
    m, nb, bsdf = kit.new_material(f"{prefix}_ConcretePad")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.0, 2.5), 0.30, 0.72), kit.hex_lin("#747067"), kit.hex_lin("#959083"))
    crack = nb.mr(nb.voronoi(co, 2.5, "DISTANCE_TO_EDGE"), 0.0, 0.015, 1.0, 0.0)
    base = nb.mix(nb.math("MULTIPLY", crack, 0.54), base, kit.hex_lin("#403D38"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#B5AFA3"), "SCREEN")
    ao = nb.ao(0.16, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.54, 0.0), base, kit.hex_lin("#282622"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.86)
    nb.links.new(nb.bump(nb.noise(co, 14.0, 2.0), 0.11, 0.008), bsdf.inputs["Normal"])
    mats["concrete_pad"] = m

    # 2. Dark Structural Steel / Gunmetal (posts, racks, brackets, frames, chimneys, rails)
    m, nb, bsdf = kit.new_material(f"{prefix}_DarkSteel")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.0), 0.32, 0.70), kit.hex_lin("#282F38"), kit.hex_lin("#3F4854"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.59, 0.0, 0.48)
    base = nb.mix(edge, base, kit.hex_lin("#8591A0"), "SCREEN")
    ao = nb.ao(0.14, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.52, 0.0), base, kit.hex_lin("#12161B"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.44)
    kit.bsdf_set(bsdf, "Metallic", 0.64)
    mats["dark_steel"] = m

    # 3. Medium Grey Brushed Metal (container corners, aluminum handles, shutters, pipes)
    m, nb, bsdf = kit.new_material(f"{prefix}_SteelGrey")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.0), 0.30, 0.70), kit.hex_lin("#67707B"), kit.hex_lin("#8E97A2"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.59, 0.0, 0.42)
    base = nb.mix(edge, base, kit.hex_lin("#C4CDD6"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.46, 0.0), base, kit.hex_lin("#252A30"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.42)
    kit.bsdf_set(bsdf, "Metallic", 0.62)
    mats["steel_grey"] = m

    # 4. Light Grey Painted Steel (inverter/meter cabinets, HVAC condenser, cryo pipes)
    m, nb, bsdf = kit.new_material(f"{prefix}_LightMetal")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.0), 0.30, 0.70), kit.hex_lin("#9299A0"), kit.hex_lin("#BCC3CA"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.36)
    base = nb.mix(edge, base, kit.hex_lin("#DFE5EC"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.44, 0.0), base, kit.hex_lin("#383C42"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.46)
    kit.bsdf_set(bsdf, "Metallic", 0.45)
    mats["light_metal"] = m

    # 5. Olive-Drab Armor / Painted Metal (barracks & workshop walls, ammo boxes)
    m, nb, bsdf = kit.new_material(f"{prefix}_OliveMetal")
    co = nb.coord("Object")
    streaks = nb.noise(nb.vmath("MULTIPLY", co, (1.8, 1.8, 0.55)), 2.2, 2.5)
    base = nb.mix(nb.mr(streaks, 0.30, 0.72), kit.hex_lin("#566146"), kit.hex_lin("#73815E"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.40)
    base = nb.mix(edge, base, kit.hex_lin("#9DA984"), "SCREEN")
    ao = nb.ao(0.15, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.54, 0.0), base, kit.hex_lin("#24291E"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.60)
    kit.bsdf_set(bsdf, "Metallic", 0.18)
    nb.links.new(nb.bump(nb.noise(co, 12.0, 2.0), 0.07, 0.008), bsdf.inputs["Normal"])
    mats["olive_metal"] = m

    # 6. Warm Khaki-Tan / Olive-Grey Lid & Case (battery lids, military cases)
    m, nb, bsdf = kit.new_material(f"{prefix}_KhakiTan")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.0), 0.30, 0.70), kit.hex_lin("#7F7B64"), kit.hex_lin("#A39E81"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.36)
    base = nb.mix(edge, base, kit.hex_lin("#C8C2A2"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.48, 0.0), base, kit.hex_lin("#323026"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.62)
    kit.bsdf_set(bsdf, "Metallic", 0.14)
    mats["khaki_tan"] = m

    # 7. Copper Busbar & Terminals (#B86B3B)
    m, nb, bsdf = kit.new_material(f"{prefix}_Copper")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.2, 2.0), 0.32, 0.68), kit.hex_lin("#9B5831"), kit.hex_lin("#CE804D"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.42)
    base = nb.mix(edge, base, kit.hex_lin("#E8AE7D"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.36)
    kit.bsdf_set(bsdf, "Metallic", 0.85)
    mats["copper"] = m

    # 8. Diagonal Yellow-Black Hazard Stripes
    m, nb, bsdf = kit.new_material(f"{prefix}_HazardStripes")
    co = nb.coord("Object")
    x, y, z = nb.sep(co)
    diag = nb.math("ADD", nb.math("ADD", x, y), z)
    phase = nb.math("FRACT", nb.math("MULTIPLY", diag, 14.5))
    stripe = nb.mr(phase, 0.48, 0.52, 0.0, 1.0)
    col = nb.mix(stripe, kit.hex_lin("#1D2024"), kit.hex_lin("#E4A827"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.56)
    mats["hazard_stripes"] = m

    # 9. Solid Caution Yellow Paint (warning triangles)
    m, nb, bsdf = kit.new_material(f"{prefix}_CautionYellow")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#D99E26"))
    kit.bsdf_set(bsdf, "Roughness", 0.58)
    mats["caution_yellow"] = m

    # 10. Worn White Stencil Paint ("01" ~ "04")
    m, nb, bsdf = kit.new_material(f"{prefix}_StencilWhite")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 18.0, 2.0), 0.3, 0.7), kit.hex_lin("#CED4CC"), kit.hex_lin("#ECEFE8"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.78)
    mats["stencil_white"] = m

    # 11. Matte Burlap Sandbags
    m, nb, bsdf = kit.new_material(f"{prefix}_Sandbag")
    co = nb.coord("Object")
    r = nb.objrand()
    base = nb.mix(nb.mr(nb.noise(co, 2.4, 2.0), 0.30, 0.70), kit.hex_lin("#8B7859"), kit.hex_lin("#AD9872"))
    base = nb.hsv(base, 0.5, 0.96, nb.mr(r, 0.0, 1.0, 0.91, 1.08))
    ao = nb.ao(0.15, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.55, 0.0), base, kit.hex_lin("#3F3322"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.90)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.24)
    weave = nb.math(
        "ADD",
        nb.noise(nb.vmath("MULTIPLY", co, (28.0, 4.0, 4.0)), 1.0),
        nb.noise(nb.vmath("MULTIPLY", co, (4.0, 28.0, 4.0)), 1.0),
    )
    nb.links.new(nb.bump(weave, 0.26, 0.008), bsdf.inputs["Normal"])
    mats["sandbag"] = m

    # 12. Warm Timber / Pallets / Shed Plank Wood
    m, nb, bsdf = kit.new_material(f"{prefix}_WoodTimber")
    co = nb.coord("Object")
    grain = nb.noise(nb.vmath("MULTIPLY", co, (0.5, 6.5, 6.5)), 2.8, 2.5)
    base = nb.mix(nb.mr(grain, 0.28, 0.72), kit.hex_lin("#5E462E"), kit.hex_lin("#8D6D4B"))
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.50, 0.0), base, kit.hex_lin("#261B12"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.86)
    nb.links.new(nb.bump(grain, 0.16, 0.008), bsdf.inputs["Normal"])
    mats["wood"] = m

    # 13. Standing-Seam Dark Charcoal Roof Metal
    m, nb, bsdf = kit.new_material(f"{prefix}_RoofMetal")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.5), 0.30, 0.70), kit.hex_lin("#383E46"), kit.hex_lin("#4F5660"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.38)
    base = nb.mix(edge, base, kit.hex_lin("#86909C"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.48, 0.0), base, kit.hex_lin("#191C20"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.48)
    kit.bsdf_set(bsdf, "Metallic", 0.48)
    mats["roof_metal"] = m

    # 14. Clean Off-White Lab Panel Paint
    m, nb, bsdf = kit.new_material(f"{prefix}_WhiteLab")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.2, 2.0), 0.30, 0.70), kit.hex_lin("#ADB3AC"), kit.hex_lin("#D0D5CE"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#EBEEE9"), "SCREEN")
    ao = nb.ao(0.15, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.52, 0.0), base, kit.hex_lin("#454845"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.58)
    kit.bsdf_set(bsdf, "Metallic", 0.14)
    mats["white_lab"] = m

    # 15. Semantic Emissives (Strictly Separated!)
    #  - cyan (#5EF2FF): ONLY for battery_bank charge indicators! NEVER on tent/supply/lab!
    m, nb, bsdf = kit.new_material(f"{prefix}_CyanGlow")
    cy = kit.hex_lin("#38EEFF")
    nb._in(bsdf.inputs["Base Color"], cy)
    kit.bsdf_set(bsdf, "Roughness", 0.22)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), cy)
    kit.bsdf_set(bsdf, "Emission Strength", 2.3)
    mats["cyan"] = m

    #  - amber (#FF8C1A): tent & workshop interior glow / lanterns / windows
    m, nb, bsdf = kit.new_material(f"{prefix}_AmberGlow")
    amb = kit.hex_lin("#FF8C1A")
    nb._in(bsdf.inputs["Base Color"], amb)
    kit.bsdf_set(bsdf, "Roughness", 0.22)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), amb)
    kit.bsdf_set(bsdf, "Emission Strength", 4.5)
    mats["amber"] = m

    #  - violet (#A855F7 / #B972FF): research_lab bio-tech viewports
    m, nb, bsdf = kit.new_material(f"{prefix}_VioletGlow")
    vio = kit.hex_lin("#B972FF")
    nb._in(bsdf.inputs["Base Color"], vio)
    kit.bsdf_set(bsdf, "Roughness", 0.22)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), vio)
    kit.bsdf_set(bsdf, "Emission Strength", 4.0)
    mats["violet"] = m

    return mats


def add_stencil(num_str, mode, pos_xyz, mat):
    """Creates flat-on-slab ('flat') or vertical-on-SW-edge ('vert') white stencil digits ('01'..'04')."""
    segs_map = {
        "0": ("A", "B", "C", "D", "E", "F"),
        "1": ("B", "C"),
        "2": ("A", "B", "G", "E", "D"),
        "3": ("A", "B", "G", "C", "D"),
        "4": ("F", "G", "B", "C"),
    }
    dw, dh, st, thick = 0.032, 0.056, 0.009, 0.004
    hw, hh = dw * 0.5, dh * 0.5
    bar_specs = {
        "A": ((0.0, hh - st * 0.5), (dw, st)),
        "G": ((0.0, 0.0), (dw, st)),
        "D": ((0.0, -hh + st * 0.5), (dw, st)),
        "F": ((-hw + st * 0.5, hh * 0.5), (st, hh + st * 0.4)),
        "E": ((-hw + st * 0.5, -hh * 0.5), (st, hh + st * 0.4)),
        "B": ((hw - st * 0.5, hh * 0.5), (st, hh + st * 0.4)),
        "C": ((hw - st * 0.5, -hh * 0.5), (st, hh + st * 0.4)),
    }
    x0, y0, z0 = pos_xyz
    for idx, ch in enumerate(num_str):
        cx = x0 + idx * 0.044
        bm = bmesh.new()
        for seg in segs_map[ch]:
            (bx, by), (sx, sy) = bar_specs[seg]
            g = bmesh.ops.create_cube(bm, size=1.0)
            for v in g["verts"]:
                if mode == "flat":
                    v.co.x = v.co.x * sx + bx
                    v.co.y = v.co.y * sy + by
                    v.co.z = v.co.z * thick
                else:
                    v.co.x = v.co.x * sx + bx
                    v.co.y = v.co.y * thick
                    v.co.z = v.co.z * sy + by
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        obj = kit.mesh_obj(f"Stencil_{ch}_{idx}", bm, mat)
        obj.location = (cx, y0, z0)


def add_corner_bolts(slab_w, slab_h, mats):
    """4 washer + hex bolt fasteners near pad corners."""
    off = slab_w * 0.5 - 0.068
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            bx, by = sx * off, sy * off
            kit.cyl(f"PadWasher_{int(sx)}_{int(sy)}", r=0.021, depth=0.008, loc=(bx, by, slab_h + 0.004), mat=mats["dark_steel"], verts=12)
            kit.cyl(f"PadBolt_{int(sx)}_{int(sy)}", r=0.012, depth=0.015, loc=(bx, by, slab_h + 0.011), mat=mats["steel_grey"], verts=6, smooth=False)


def add_corner_brackets(slab_w, slab_h, mats):
    """4 bolted L-shaped dark steel armor corner brackets clamping Lv.3/Lv.4 pad corners."""
    half = slab_w * 0.5
    arm = 0.140
    thick = 0.020
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx, cy = sx * (half - arm * 0.42), sy * (half - arm * 0.42)
            kit.box(f"BracketCap_{int(sx)}_{int(sy)}", (arm, arm, 0.018), (cx, cy, slab_h + 0.004), mat=mats["dark_steel"], bevel=0.005, segs=2)
            kit.box(f"BracketFX_{int(sx)}_{int(sy)}", (arm, thick, slab_h + 0.008), (cx, sy * (half + 0.002), (slab_h + 0.004) * 0.5), mat=mats["dark_steel"], bevel=0.004, segs=1)
            kit.box(f"BracketFY_{int(sx)}_{int(sy)}", (thick, arm, slab_h + 0.008), (sx * (half + 0.002), cy, (slab_h + 0.004) * 0.5), mat=mats["dark_steel"], bevel=0.004, segs=1)
            for dx, dy in ((-0.034 * sx, -0.034 * sy), (-0.034 * sx, 0.020 * sy), (0.020 * sx, -0.034 * sy)):
                kit.cyl(f"BrBolt_{int(sx)}_{int(sy)}_{dx:.2f}", r=0.0085, depth=0.011, loc=(cx + dx, cy + dy, slab_h + 0.014), mat=mats["steel_grey"], verts=8)


def add_foundation_pad(slab_w, slab_h, mats, lv=1, stencil=None, stencil_pos=None, brackets=None):
    """Builds stepped dark-steel plinth + weathered concrete pad + corner hardware + stencil."""
    kit.box("PadPlinth", (slab_w + 0.036, slab_w + 0.036, 0.024), (0.0, 0.0, 0.012), mat=mats["dark_steel"], bevel=0.007, segs=2)
    kit.box("PadConcrete", (slab_w, slab_w, slab_h - 0.020), (0.0, 0.0, 0.020 + (slab_h - 0.020) * 0.5), mat=mats["concrete_pad"], bevel=0.011, segs=2)
    use_brackets = (lv >= 4) if brackets is None else brackets
    if use_brackets:
        add_corner_brackets(slab_w, slab_h, mats)
    else:
        add_corner_bolts(slab_w, slab_h, mats)
    if stencil:
        pos = stencil_pos or (-slab_w * 0.14, -slab_w * 0.42, slab_h + 0.002)
        add_stencil(stencil, "flat", pos, mats["stencil_white"])
    return slab_h


def add_pipe_path(name, pts, radius, mat, verts=12):
    """Connects polyline points with cylinder segments + rounded joint spheres."""
    for i in range(len(pts) - 1):
        p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
        vec = p1 - p0
        if vec.length < 1e-4:
            continue
        kit.cyl(f"{name}_S{i}", r=radius, depth=vec.length, loc=(p0 + p1) * 0.5, rot=vec.normalized().to_track_quat("Z", "Y").to_euler(), mat=mat, verts=verts)
    for j, p in enumerate(pts):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=verts, v_segments=8, radius=radius * 1.15)
        obj = kit.mesh_obj(f"{name}_J{j}", bm, mat, smooth=True)
        obj.location = p


def add_sandbag(name, sx, sy, sz, loc, rot_z, mat, seed):
    """Plump sculpted burlap sandbag."""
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


def add_point_light(name, loc, color=(1.0, 0.62, 0.18), energy=0.35, radius=0.05):
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color = color
    ld.energy = energy
    ld.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    return obj


def add_corrugated_container(name, center_xy, z0, size_xyz, body_mat, corner_mat):
    """ISO shipping container body with corrugated side/roof ribs + 8 corner castings."""
    cx, cy = center_xy
    sx, sy, sz = size_xyz
    zc = z0 + sz * 0.5
    kit.box(f"{name}_Core", (sx, sy, sz), (cx, cy, zc), mat=body_mat, bevel=0.008, segs=2)

    # Top & bottom horizontal perimeter rails
    for rz in (z0 + 0.018, z0 + sz - 0.018):
        kit.box(f"{name}_Rail_{rz:.2f}", (sx + 0.014, sy + 0.014, 0.032), (cx, cy, rz), mat=body_mat, bevel=0.004, segs=1)

    # Vertical corrugation ribs on -Y, +X, +Y, -X walls
    nx = max(4, int(round(sx / 0.068)))
    for i in range(1, nx):
        rx = cx - sx * 0.5 + (sx * i) / nx
        for sy_s in (-1.0, 1.0):
            kit.box(f"{name}_RibY_{sy_s}_{i}", (0.022, 0.012, sz - 0.068), (rx, cy + sy_s * (sy * 0.5 + 0.003), zc), mat=body_mat, bevel=0.002, segs=1)
    ny = max(4, int(round(sy / 0.068)))
    for j in range(1, ny):
        ry = cy - sy * 0.5 + (sy * j) / ny
        for sx_s in (-1.0, 1.0):
            kit.box(f"{name}_RibX_{sx_s}_{j}", (0.012, 0.022, sz - 0.068), (cx + sx_s * (sx * 0.5 + 0.003), ry, zc), mat=body_mat, bevel=0.002, segs=1)

    # Roof ribs
    for j in range(1, ny):
        ry = cy - sy * 0.5 + (sy * j) / ny
        kit.box(f"{name}_RoofRib_{j}", (sx - 0.06, 0.022, 0.012), (cx, ry, z0 + sz + 0.004), mat=body_mat, bevel=0.002, segs=1)

    # 8 Heavy corner castings
    cw = 0.048
    for sx_c in (-1.0, 1.0):
        for sy_c in (-1.0, 1.0):
            for sz_c in (z0 + 0.024, z0 + sz - 0.022):
                kit.box(
                    f"{name}_Corner_{int(sx_c)}_{int(sy_c)}_{sz_c:.2f}",
                    (cw, cw, 0.050),
                    (cx + sx_c * (sx * 0.5 - 0.010), cy + sy_c * (sy * 0.5 - 0.010), sz_c),
                    mat=corner_mat,
                    bevel=0.005,
                    segs=1,
                )


def add_gable_roof(name, center_xy, eave_z, span_x, len_y, pitch_h, overhang, roof_mat, trim_mat):
    """Pitched gable roof (ridge running along Y axis) + standing-seam ribs + fascia trim."""
    cx, cy = center_xy
    hx = span_x * 0.5 + overhang
    hy = len_y * 0.5 + overhang
    bm = bmesh.new()
    # Solid prism gable roof slab of thickness th=0.028
    th = 0.028
    # Bottom outer vertices (6 around gable cross-section at y = -hy and +hy)
    b0 = bm.verts.new((cx - hx, cy - hy, eave_z))
    b1 = bm.verts.new((cx, cy - hy, eave_z + pitch_h))
    b2 = bm.verts.new((cx + hx, cy - hy, eave_z))
    b3 = bm.verts.new((cx - hx, cy + hy, eave_z))
    b4 = bm.verts.new((cx, cy + hy, eave_z + pitch_h))
    b5 = bm.verts.new((cx + hx, cy + hy, eave_z))

    t0 = bm.verts.new((cx - hx, cy - hy, eave_z + th))
    t1 = bm.verts.new((cx, cy - hy, eave_z + pitch_h + th))
    t2 = bm.verts.new((cx + hx, cy - hy, eave_z + th))
    t3 = bm.verts.new((cx - hx, cy + hy, eave_z + th))
    t4 = bm.verts.new((cx, cy + hy, eave_z + pitch_h + th))
    t5 = bm.verts.new((cx + hx, cy + hy, eave_z + th))

    # Build closed gable shell faces
    bm.faces.new([b0, b1, t1, t0])
    bm.faces.new([b1, b2, t2, t1])
    bm.faces.new([b4, b3, t3, t4])
    bm.faces.new([b5, b4, t4, t5])
    bm.faces.new([t0, t1, t4, t3])
    bm.faces.new([t1, t2, t5, t4])
    bm.faces.new([b3, b4, b1, b0])
    bm.faces.new([b4, b5, b2, b1])
    bm.faces.new([b0, t0, t3, b3])
    bm.faces.new([t2, b2, b5, t5])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    roof = kit.mesh_obj(f"{name}_Deck", bm, roof_mat)
    kit.add_bevel(roof, 0.005, 1)

    # Ridge cap & standing-seam ribs along slopes
    kit.box(f"{name}_Ridge", (0.042, len_y + overhang * 2.0 + 0.01, 0.022), (cx, cy, eave_z + pitch_h + th + 0.004), mat=trim_mat, bevel=0.004, segs=1)
    slope_ang = math.atan2(pitch_h, hx)
    slope_len = math.hypot(hx, pitch_h)
    num_seams = max(3, int(round(len_y / 0.14)))
    for k in range(1, num_seams):
        sy = cy - len_y * 0.5 + (len_y * k) / num_seams
        for side in (-1.0, 1.0):
            kit.box(
                f"{name}_Seam_{int(side)}_{k}",
                (slope_len - 0.03, 0.014, 0.014),
                (cx + side * hx * 0.5, sy, eave_z + pitch_h * 0.5 + th + 0.002),
                rot=(0.0, side * slope_ang, 0.0),
                mat=trim_mat,
                bevel=0.002,
                segs=1,
            )


def add_gable_triangle_fill(name, center_xy, eave_z, span_x, pitch_h, wall_y, mat):
    """Fills triangular gable end wall under a pitched roof."""
    cx, _ = center_xy
    hx = span_x * 0.5
    th = 0.024
    bm = bmesh.new()
    v0 = bm.verts.new((cx - hx, wall_y - th * 0.5, eave_z))
    v1 = bm.verts.new((cx + hx, wall_y - th * 0.5, eave_z))
    v2 = bm.verts.new((cx, wall_y - th * 0.5, eave_z + pitch_h))
    v3 = bm.verts.new((cx - hx, wall_y + th * 0.5, eave_z))
    v4 = bm.verts.new((cx + hx, wall_y + th * 0.5, eave_z))
    v5 = bm.verts.new((cx, wall_y + th * 0.5, eave_z + pitch_h))
    bm.faces.new([v0, v1, v2])
    bm.faces.new([v4, v3, v5])
    bm.faces.new([v0, v3, v4, v1])
    bm.faces.new([v0, v2, v5, v3])
    bm.faces.new([v1, v4, v5, v2])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return kit.mesh_obj(name, bm, mat)


def add_mullioned_window(name, face, pos_xyz, w, h, cols, rows, frame_mat, glow_mat, energy=0.0):
    """Recessed hollow-perimeter framed window with horizontal/vertical mullions and exposed emissive glass."""
    px, py, pz = pos_xyz
    bt = 0.014
    fd = 0.026
    if face == "-Y":
        kit.box(f"{name}_FrameT", (w + bt * 2.0, fd, bt), (px, py - 0.008, pz + h * 0.5 + bt * 0.5), mat=frame_mat, bevel=0.002, segs=1)
        kit.box(f"{name}_FrameB", (w + bt * 2.0, fd, bt), (px, py - 0.008, pz - h * 0.5 - bt * 0.5), mat=frame_mat, bevel=0.002, segs=1)
        kit.box(f"{name}_FrameL", (bt, fd, h), (px - w * 0.5 - bt * 0.5, py - 0.008, pz), mat=frame_mat, bevel=0.002, segs=1)
        kit.box(f"{name}_FrameR", (bt, fd, h), (px + w * 0.5 + bt * 0.5, py - 0.008, pz), mat=frame_mat, bevel=0.002, segs=1)
        kit.box(f"{name}_Glass", (w, 0.012, h), (px, py - 0.009, pz), mat=glow_mat, bevel=0.0, segs=1)
        for c in range(1, cols):
            mx = px - w * 0.5 + (w * c) / cols
            kit.box(f"{name}_MCol_{c}", (0.010, 0.018, h), (mx, py - 0.014, pz), mat=frame_mat, bevel=0.001, segs=1)
        for r in range(1, rows):
            mz = pz - h * 0.5 + (h * r) / rows
            kit.box(f"{name}_MRow_{r}", (w, 0.018, 0.010), (px, py - 0.014, mz), mat=frame_mat, bevel=0.001, segs=1)
        if energy > 0:
            add_point_light(f"{name}_Pt", (px, py - 0.05, pz), color=(1.0, 0.65, 0.25), energy=energy, radius=0.04)
    else:  # "+X"
        kit.box(f"{name}_FrameT", (fd, w + bt * 2.0, bt), (px + 0.008, py, pz + h * 0.5 + bt * 0.5), mat=frame_mat, bevel=0.002, segs=1)
        kit.box(f"{name}_FrameB", (fd, w + bt * 2.0, bt), (px + 0.008, py, pz - h * 0.5 - bt * 0.5), mat=frame_mat, bevel=0.002, segs=1)
        kit.box(f"{name}_FrameL", (fd, bt, h), (px + 0.008, py - w * 0.5 - bt * 0.5, pz), mat=frame_mat, bevel=0.002, segs=1)
        kit.box(f"{name}_FrameR", (fd, bt, h), (px + 0.008, py + w * 0.5 + bt * 0.5, pz), mat=frame_mat, bevel=0.002, segs=1)
        kit.box(f"{name}_Glass", (0.012, w, h), (px + 0.009, py, pz), mat=glow_mat, bevel=0.0, segs=1)
        for c in range(1, cols):
            my = py - w * 0.5 + (w * c) / cols
            kit.box(f"{name}_MCol_{c}", (0.018, 0.010, h), (px + 0.014, my, pz), mat=frame_mat, bevel=0.001, segs=1)
        for r in range(1, rows):
            mz = pz - h * 0.5 + (h * r) / rows
            kit.box(f"{name}_MRow_{r}", (0.018, w, 0.010), (px + 0.014, py, mz), mat=frame_mat, bevel=0.001, segs=1)
        if energy > 0:
            add_point_light(f"{name}_Pt", (px + 0.05, py, pz), color=(1.0, 0.65, 0.25), energy=energy, radius=0.04)


def add_door_assembly(name, face, pos_xyz, door_w, door_h, frame_mat, door_mat, glow_mat=None, canopy=True, step=True):
    """Armored entrance door with frame, optional viewport slit, sloped canopy, and steel grate step."""
    px, py, z0 = pos_xyz
    zc = z0 + door_h * 0.5
    if face == "-Y":
        kit.box(f"{name}_Frame", (door_w + 0.032, 0.030, door_h + 0.018), (px, py - 0.008, zc + 0.006), mat=frame_mat, bevel=0.005, segs=1)
        kit.box(f"{name}_Leaf", (door_w - 0.006, 0.018, door_h - 0.008), (px, py - 0.016, zc), mat=door_mat, bevel=0.003, segs=1)
        kit.box(f"{name}_Handle", (0.022, 0.014, 0.010), (px + door_w * 0.26, py - 0.028, zc - 0.015), mat=frame_mat, bevel=0.002, segs=1)
        if glow_mat:
            kit.box(f"{name}_Slit", (door_w * 0.44, 0.010, 0.026), (px, py - 0.022, z0 + door_h * 0.72), mat=glow_mat, bevel=0.002, segs=1)
        if canopy:
            kit.box(f"{name}_Canopy", (door_w + 0.056, 0.085, 0.014), (px, py - 0.044, z0 + door_h + 0.018), rot=(0.24, 0.0, 0.0), mat=frame_mat, bevel=0.003, segs=1)
        if step:
            kit.box(f"{name}_Step", (door_w + 0.040, 0.075, 0.016), (px, py - 0.045, z0 + 0.008), mat=frame_mat, bevel=0.003, segs=1)
    else:  # "+X"
        kit.box(f"{name}_Frame", (0.030, door_w + 0.032, door_h + 0.018), (px + 0.008, py, zc + 0.006), mat=frame_mat, bevel=0.005, segs=1)
        kit.box(f"{name}_Leaf", (0.018, door_w - 0.006, door_h - 0.008), (px + 0.016, py, zc), mat=door_mat, bevel=0.003, segs=1)
        if glow_mat:
            kit.box(f"{name}_Slit", (0.010, door_w * 0.44, 0.026), (px + 0.022, py, z0 + door_h * 0.72), mat=glow_mat, bevel=0.002, segs=1)
        if canopy:
            kit.box(f"{name}_Canopy", (0.085, door_w + 0.056, 0.014), (px + 0.044, py, z0 + door_h + 0.018), rot=(0.0, 0.24, 0.0), mat=frame_mat, bevel=0.003, segs=1)


def add_capped_chimney(name, base_xyz, height, r, mats):
    """Metal stove chimney stack + conical weather cap."""
    x, y, z0 = base_xyz
    kit.cyl(f"{name}_Pipe", r=r, r2=r * 0.90, depth=height, loc=(x, y, z0 + height * 0.5), mat=mats["steel_grey"], verts=12)
    kit.cyl(f"{name}_Collar", r=r * 1.45, depth=0.016, loc=(x, y, z0 + 0.008), mat=mats["dark_steel"], verts=12)
    kit.cyl(f"{name}_Cap", r=r * 1.75, r2=0.004, depth=0.028, loc=(x, y, z0 + height + 0.022), mat=mats["dark_steel"], verts=14, smooth=False)


def add_ammo_crate(name, size_xyz, center_xyz, box_mat, trim_mat):
    sx, sy, sz = size_xyz
    kit.box(f"{name}_Body", (sx, sy, sz), center_xyz, mat=box_mat, bevel=0.006, segs=2)
    kit.box(f"{name}_Lid", (sx + 0.008, sy + 0.008, sz * 0.22), (center_xyz[0], center_xyz[1], center_xyz[2] + sz * 0.40), mat=trim_mat, bevel=0.003, segs=1)


def add_steel_drum(name, base_xyz, r, h, drum_mat, rib_mat):
    x, y, z0 = base_xyz
    kit.cyl(f"{name}_Body", r=r, depth=h, loc=(x, y, z0 + h * 0.5), mat=drum_mat, verts=16)
    for t in (0.04, 0.34, 0.66, 0.96):
        kit.cyl(f"{name}_Rib_{t:.2f}", r=r * 1.06, depth=0.010, loc=(x, y, z0 + h * t), mat=rib_mat, verts=16)


# ---------------------------------------------------------------------------
# Main Battery Bank Builder (Lv.1, Lv.2, Lv.3)
# ---------------------------------------------------------------------------

def render_battery_level_detailed(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 124, 102, 62, 74
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=128)
    mats = build_infra_materials("Bat")

    if lv == 1:
        pad_z = add_foundation_pad(0.94, 0.068, mats, lv=1, stencil="01", stencil_pos=(-0.035, -0.39, 0.070))

        # Centered heavy field battery pack
        bx, by, bz = 0.44, 0.42, 0.31
        kit.box("Bat1Core", (bx, by, bz), (0.0, 0.0, pad_z + bz * 0.5 + 0.006), mat=mats["olive_metal"], bevel=0.014, segs=2)
        kit.box("Bat1TopLid", (bx + 0.014, by + 0.014, 0.048), (0.0, 0.0, pad_z + bz + 0.010), mat=mats["khaki_tan"], bevel=0.012, segs=2)

        # 8 Rubberized Dark Steel Corner Bumpers
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (pad_z + 0.036, pad_z + bz + 0.002):
                    kit.box(f"Bat1Bump_{int(sx)}_{int(sy)}_{sz:.2f}", (0.088, 0.088, 0.072), (sx * (bx * 0.5 - 0.024), sy * (by * 0.5 - 0.024), sz), mat=mats["dark_steel"], bevel=0.008, segs=1)

        # Twin top U-shaped aluminum carry handles
        for sx in (-1.0, 1.0):
            hx = sx * 0.145
            kit.cyl(f"Bat1HPostA_{int(sx)}", r=0.012, depth=0.056, loc=(hx, -0.075, pad_z + bz + 0.058), mat=mats["light_metal"], verts=10)
            kit.cyl(f"Bat1HPostB_{int(sx)}", r=0.012, depth=0.056, loc=(hx, 0.075, pad_z + bz + 0.058), mat=mats["light_metal"], verts=10)
            kit.cyl(f"Bat1HBar_{int(sx)}", r=0.014, depth=0.175, loc=(hx, 0.0, pad_z + bz + 0.085), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["light_metal"], verts=12)

        # Front -Y face: slotted cooling louvres + warning triangle + copper(+) / steel(-) terminals + twin cables to pad
        for lx in (-0.085, 0.085):
            for zi in range(4):
                kit.box(f"Bat1Slit_{lx:.2f}_{zi}", (0.085, 0.014, 0.012), (lx, -(by * 0.5 + 0.004), pad_z + 0.105 + zi * 0.026), mat=mats["dark_steel"], bevel=0.002, segs=1)
        # Warning triangles
        kit.cyl("Bat1WarnTop", r=0.032, depth=0.010, loc=(0.0, -0.14, pad_z + bz + 0.036), mat=mats["caution_yellow"], verts=3, smooth=False)
        kit.cyl("Bat1WarnFront", r=0.028, depth=0.010, loc=(0.0, -(by * 0.5 + 0.006), pad_z + 0.245), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["caution_yellow"], verts=3, smooth=False)

        # Terminals & curved armored cables down into floor flange sockets
        for idx, (tx, tmat) in enumerate(((-0.105, mats["copper"]), (0.105, mats["steel_grey"]))):
            kit.cyl(f"Bat1Term_{idx}", r=0.024, depth=0.028, loc=(tx, -(by * 0.5 - 0.025), pad_z + bz + 0.042), mat=tmat, verts=12)
            kit.box(f"Bat1TermLug_{idx}", (0.034, 0.044, 0.020), (tx, -(by * 0.5 + 0.005), pad_z + bz + 0.030), mat=tmat, bevel=0.004, segs=1)
            add_pipe_path(
                f"Bat1Cable_{idx}",
                [
                    (tx, -(by * 0.5 + 0.018), pad_z + bz + 0.026),
                    (tx * 1.12, -(by * 0.5 + 0.068), pad_z + bz * 0.55),
                    (tx * 1.18, -(by * 0.5 + 0.095), pad_z + 0.020),
                ],
                radius=0.013,
                mat=mats["dark_steel"],
            )
            kit.cyl(f"Bat1CFlange_{idx}", r=0.032, depth=0.014, loc=(tx * 1.18, -(by * 0.5 + 0.095), pad_z + 0.007), mat=mats["steel_grey"], verts=14)

        # Side +X glowing #5EF2FF 3-bar battery status display
        kit.box("Bat1DispWrap", (0.022, 0.175, 0.100), (bx * 0.5 + 0.006, 0.0, pad_z + 0.185), mat=mats["dark_steel"], bevel=0.005, segs=1)
        for bi in range(3):
            kit.box(f"Bat1Bar_{bi}", (0.012, 0.034, 0.058), (bx * 0.5 + 0.016, -0.044 + bi * 0.044, pad_z + 0.185), mat=mats["cyan"], bevel=0.002, segs=1)
        kit.box("Bat1DispNub", (0.014, 0.014, 0.034), (bx * 0.5 + 0.014, 0.072, pad_z + 0.185), mat=mats["dark_steel"], bevel=0.002, segs=1)
        key = "battery_lv1"

    elif lv == 2:
        pad_z = add_foundation_pad(0.96, 0.070, mats, lv=2, stencil="02", stencil_pos=(-0.035, -0.405, 0.072))

        # Offset 2x3 rack holding 6 battery cells on (+X, +Y) zone, front-left meter box on (-X, -Y)
        cx_r, cy_r = 0.065, 0.035
        rack_w, rack_d = 0.56, 0.54
        # Dark steel rack upright posts & base rails
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                kit.box(f"Bat2Post_{int(sx)}_{int(sy)}", (0.036, 0.036, 0.345), (cx_r + sx * (rack_w * 0.5), cy_r + sy * (rack_d * 0.5), pad_z + 0.172), mat=mats["dark_steel"], bevel=0.005, segs=1)
                kit.box(f"Bat2Foot_{int(sx)}_{int(sy)}", (0.058, 0.058, 0.016), (cx_r + sx * (rack_w * 0.5), cy_r + sy * (rack_d * 0.5), pad_z + 0.008), mat=mats["dark_steel"], bevel=0.003, segs=1)
        for rz in (pad_z + 0.055, pad_z + 0.215):
            for sy in (-1.0, 1.0):
                kit.box(f"Bat2RailX_{rz:.2f}_{int(sy)}", (rack_w, 0.022, 0.022), (cx_r, cy_r + sy * (rack_d * 0.5), rz), mat=mats["dark_steel"], bevel=0.003, segs=1)
            for sx in (-1.0, 1.0):
                kit.box(f"Bat2RailY_{rz:.2f}_{int(sx)}", (0.022, rack_d, 0.022), (cx_r + sx * (rack_w * 0.5), cy_r, rz), mat=mats["dark_steel"], bevel=0.003, segs=1)

        # 6 Vertical battery modules (2 rows along X x 3 cols along Y)
        cell_xs = (cx_r - 0.13, cx_r + 0.13)
        cell_ys = (cy_r - 0.165, cy_r, cy_r + 0.165)
        for ix, cell_x in enumerate(cell_xs):
            for iy, cell_y in enumerate(cell_ys):
                kit.box(f"CellBody_{ix}_{iy}", (0.20, 0.135, 0.285), (cell_x, cell_y, pad_z + 0.165), mat=mats["olive_metal"], bevel=0.010, segs=2)
                kit.box(f"CellLid_{ix}_{iy}", (0.21, 0.145, 0.036), (cell_x, cell_y, pad_z + 0.312), mat=mats["khaki_tan"], bevel=0.008, segs=2)
                kit.box(f"CellGlow_{ix}_{iy}", (0.016, 0.072, 0.016), (cell_x + 0.102, cell_y, pad_z + 0.308), mat=mats["cyan"], bevel=0.002, segs=1)
                kit.cyl(f"CellTerm_{ix}_{iy}", r=0.016, depth=0.018, loc=(cell_x, cell_y, pad_z + 0.336), mat=mats["dark_steel"], verts=10)

        # Heavy copper rectangular busbar bridge over top of all 6 modules
        bus_z = pad_z + 0.352
        for ix, cell_x in enumerate(cell_xs):
            kit.box(f"BusLong_{ix}", (0.044, 0.37, 0.022), (cell_x, cy_r, bus_z), mat=mats["copper"], bevel=0.004, segs=1)
        for iy_e in (cell_ys[0], cell_ys[2]):
            kit.box(f"BusCross_{iy_e:.2f}", (0.31, 0.044, 0.022), (cx_r, iy_e, bus_z + 0.004), mat=mats["copper"], bevel=0.004, segs=1)
        kit.box("BusBridgeMid", (0.26, 0.034, 0.018), (cx_r, cy_r, bus_z + 0.006), mat=mats["copper"], bevel=0.003, segs=1)

        # Front-left (-X, -Y) Inverter / Monitor Cabinet with tall vertical #5EF2FF cyan meter + hazard skirt
        mx, my = -0.27, -0.22
        kit.box("MeterBox", (0.145, 0.180, 0.255), (mx, my, pad_z + 0.135), mat=mats["light_metal"], bevel=0.010, segs=2)
        kit.box("MeterHaz", (0.148, 0.183, 0.036), (mx, my, pad_z + 0.022), mat=mats["hazard_stripes"], bevel=0.004, segs=1)
        kit.box("MeterBarWrap", (0.056, 0.020, 0.148), (mx - 0.022, my - 0.088, pad_z + 0.148), mat=mats["dark_steel"], bevel=0.003, segs=1)
        for bi in range(6):
            kit.box(f"MeterSeg_{bi}", (0.036, 0.012, 0.016), (mx - 0.022, my - 0.095, pad_z + 0.094 + bi * 0.021), mat=mats["cyan"], bevel=0.001, segs=1)
        kit.box("MeterAmberDot", (0.016, 0.012, 0.016), (mx + 0.035, my - 0.092, pad_z + 0.175), mat=mats["amber"], bevel=0.002, segs=1)

        # Copper & black feeder cables between meter box, rack & floor perimeter conduit
        add_pipe_path("Bat2CopLead1", [(mx + 0.04, my, pad_z + 0.255), (cx_r - 0.13, my + 0.04, bus_z + 0.004)], 0.013, mats["copper"])
        add_pipe_path("Bat2BlkLead1", [(mx - 0.02, my, pad_z + 0.255), (cx_r - 0.13, cy_r - 0.165, bus_z + 0.004)], 0.012, mats["dark_steel"])
        add_pipe_path("Bat2ConduitLoop", [(mx + 0.02, my - 0.09, pad_z + 0.012), (mx + 0.02, -0.37, pad_z + 0.012), (0.28, -0.37, pad_z + 0.012), (0.28, -0.14, pad_z + 0.012)], 0.011, mats["dark_steel"])
        key = "battery_bank"

    else:  # lv == 3
        pad_z = add_foundation_pad(1.00, 0.074, mats, lv=3, brackets=True)
        add_stencil("03", "vert", (-0.065, -0.514, 0.044), mats["stencil_white"])

        # 2 Parallel Banks x 3 Deep Armored ESS Cabinets separated by central pipe alley
        bank_xs = (-0.215, 0.215)
        cab_ys = (-0.185, 0.040, 0.265)
        cab_w, cab_d, cab_h = 0.30, 0.205, 0.61
        for bi, bx in enumerate(bank_xs):
            for ci, cy in enumerate(cab_ys):
                kit.box(f"Cab3Body_{bi}_{ci}", (cab_w, cab_d, cab_h), (bx, cy, pad_z + cab_h * 0.5 + 0.018), mat=mats["olive_metal"], bevel=0.012, segs=2)
                kit.box(f"Cab3Plinth_{bi}_{ci}", (cab_w + 0.024, cab_d + 0.018, 0.032), (bx, cy, pad_z + 0.016), mat=mats["dark_steel"], bevel=0.004, segs=1)
                kit.box(f"Cab3Cap_{bi}_{ci}", (cab_w + 0.018, cab_d + 0.012, 0.032), (bx, cy, pad_z + cab_h + 0.022), mat=mats["dark_steel"], bevel=0.006, segs=1)

            # Front (-Y) tall glowing segmented #5EF2FF cyan column + flanking vertical hazard stripes
            fy = cab_ys[0] - cab_d * 0.5
            for sx in (-1.0, 1.0):
                kit.box(f"Cab3HazF_{bi}_{int(sx)}", (0.032, 0.018, cab_h - 0.06), (bx + sx * (cab_w * 0.38), fy - 0.004, pad_z + cab_h * 0.5 + 0.02), mat=mats["hazard_stripes"], bevel=0.003, segs=1)
            kit.box(f"Cab3MeterF_{bi}", (0.110, 0.022, cab_h * 0.68), (bx - 0.012, fy - 0.005, pad_z + cab_h * 0.50), mat=mats["dark_steel"], bevel=0.004, segs=1)
            for si in range(7):
                kit.box(f"Cab3SegF_{bi}_{si}", (0.072, 0.014, 0.040), (bx - 0.012, fy - 0.012, pad_z + 0.145 + si * 0.052), mat=mats["cyan"], bevel=0.002, segs=1)

            # Floor conduit channels connecting into lead face
            add_pipe_path(f"Cab3CondF_{bi}", [(bx - 0.03, fy - 0.02, pad_z + 0.016), (bx - 0.03, -0.38, pad_z + 0.014), (0.0, -0.38, pad_z + 0.014)], 0.013, mats["dark_steel"])

        # Right bank (+X) outer side panels: center cabinet gets tall #5EF2FF cyan column; front/rear get recessed doors + louvres
        rx_out = bank_xs[1] + cab_w * 0.5
        for ci, cy in enumerate(cab_ys):
            if ci == 1:
                kit.box("Cab3SideHazA", (0.018, 0.028, cab_h - 0.07), (rx_out + 0.004, cy - 0.075, pad_z + cab_h * 0.5 + 0.02), mat=mats["hazard_stripes"], bevel=0.003, segs=1)
                kit.box("Cab3SideHazB", (0.018, 0.028, cab_h - 0.07), (rx_out + 0.004, cy + 0.075, pad_z + cab_h * 0.5 + 0.02), mat=mats["hazard_stripes"], bevel=0.003, segs=1)
                kit.box("Cab3SideMeterWrap", (0.022, 0.092, cab_h * 0.68), (rx_out + 0.005, cy, pad_z + cab_h * 0.50), mat=mats["dark_steel"], bevel=0.004, segs=1)
                for si in range(7):
                    kit.box(f"Cab3SegS_{si}", (0.014, 0.060, 0.040), (rx_out + 0.012, cy, pad_z + 0.145 + si * 0.052), mat=mats["cyan"], bevel=0.002, segs=1)
            else:
                kit.box(f"Cab3SideDoor_{ci}", (0.016, 0.155, cab_h * 0.78), (rx_out + 0.004, cy, pad_z + cab_h * 0.50), mat=mats["steel_grey"], bevel=0.004, segs=1)
                kit.box(f"Cab3SideHandle_{ci}", (0.018, 0.016, 0.058), (rx_out + 0.012, cy - 0.052, pad_z + 0.40), mat=mats["dark_steel"], bevel=0.002, segs=1)
                for li in range(3):
                    kit.box(f"Cab3SideLouv_{ci}_{li}", (0.016, 0.095, 0.014), (rx_out + 0.012, cy + 0.01, pad_z + 0.14 + li * 0.028), mat=mats["dark_steel"], bevel=0.002, segs=1)

        # Central pipe manifold rising between the 2 banks
        add_pipe_path("Cab3CenterPipe", [(0.0, -0.34, pad_z + 0.015), (0.0, -0.18, pad_z + 0.34), (-0.06, -0.18, pad_z + 0.34)], 0.024, mats["steel_grey"])

        # Top twin copper busbar bridges + clamped pedestals + longitudinal tie bars
        bus_top_z = pad_z + cab_h + 0.056
        for cy_b in (-0.145, 0.215):
            for bx in bank_xs:
                kit.box(f"Cab3Clamp_{bx:.2f}_{cy_b:.2f}", (0.110, 0.092, 0.046), (bx, cy_b, bus_top_z - 0.010), mat=mats["dark_steel"], bevel=0.006, segs=1)
            kit.box(f"Cab3BusCross_{cy_b:.2f}", (0.48, 0.048, 0.028), (0.0, cy_b, bus_top_z + 0.014), mat=mats["copper"], bevel=0.005, segs=1)
        for bx in bank_xs:
            kit.box(f"Cab3BusTie_{bx:.2f}", (0.046, 0.42, 0.024), (bx, 0.035, bus_top_z + 0.010), mat=mats["copper"], bevel=0.004, segs=1)

        key = "battery_lv3"

    add_shadow_catcher_fn(size=2.4)
    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
