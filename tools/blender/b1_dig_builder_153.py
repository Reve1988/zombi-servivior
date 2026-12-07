"""High-detail #153 B1 Geological Strata & Excavation Tile builder (10 sprites).

Faithful to:
  - share/design/underground/b1_dig_rock_t1_concept.jpg  (Tier 1 soft sandy sandstone)
  - share/design/underground/b1_dig_rock_t2_concept.jpg  (Tier 2 medium faceted granite)
  - share/design/underground/b1_dig_rock_t3_concept.jpg  (Tier 3 dark ironstone w/ rust-amber ore veins & nodules)
  - share/design/underground/b1_dig_bedrock_concept.jpg  (Tall interlocking dark obsidian-basalt bedrock columns)
  - share/design/underground/b1_dig_dug_dirt_concept.jpg (Excavated earthen dirt floor w/ scoops, cracks & pebbles)

Generates 10 4x RGBA WebP sprites (544x432, logW=136, logH=108, originX=68, originY=66):
  Catalog plinth sprites (with 2-stepped dark slate diorama base):
    b1_dig_rock_t1, b1_dig_rock_t2, b1_dig_rock_t3, b1_dig_bedrock, b1_dig_dug_dirt
  In-game B1 grid tile sprites (full 1x1 diamond footprint, plinth-free):
    b1_tile_rock_t1, b1_tile_rock_t2, b1_tile_rock_t3, b1_tile_bedrock, b1_tile_dug_dirt

Strict semantic color rule (AGENTS.md 3.3):
  - Zero #5EF2FF cyan anywhere; neutral-warm lighting + desaturated neutral/warm rock & earth shaders.
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Vector

import miniature_kit as kit
import battery_builder_153 as shared
import b1_elevator_builder_153 as elev_kit


def _track_objects(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def _set_flat_shading(objs):
    for obj in objs:
        if obj.type != "MESH" or not obj.data:
            continue
        polys = obj.data.polygons
        if len(polys) > 0:
            polys.foreach_set("use_smooth", [False] * len(polys))
        obj.data.update()


def _faceted_box(name, size, loc, rot=(0.0, 0.0, 0.0), mat=None, bevel=0.012, segs=1):
    obj = kit.box(name, size, loc, rot=rot, mat=mat, bevel=bevel, segs=segs)
    if segs <= 1:
        _set_flat_shading([obj])
    return obj


def _cragged_rock_block(name, sx, sy, z0, z1, bevel, segs, seed, mat, flat=False, jiggle=0.020, cap_flat=True):
    """Create a sculpted square rock block with organic corner chamfers, fissures & natural perimeter wobble."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    rng = random.Random(seed)
    hx, hy = sx * 0.5, sy * 0.5
    zc = (z0 + z1) * 0.5
    h = z1 - z0
    for v in bm.verts:
        vx = v.co.x * sx
        vy = v.co.y * sy
        vz = zc + v.co.z * h
        on_top = v.co.z > 0.38
        on_bot = v.co.z < -0.38
        edge_factor = max(abs(v.co.x), abs(v.co.y))
        if edge_factor > 0.38:
            # Slightly taper upper shoulder inward so rock silhouette looks weathered & chiseled
            if on_top:
                vx *= 0.94
                vy *= 0.94
            ang = math.atan2(vy, vx)
            wave1 = math.sin(ang * 5.0 + seed * 0.7) * 0.55 + math.cos(vx * 8.1 - vy * 6.4 + seed) * 0.45
            wave2 = math.sin(ang * 9.0 - seed * 1.3) * 0.40
            # Occasional localized V-fissure indentation on outer cliff perimeter
            fissure = -0.022 if (abs(math.sin(ang * 3.5 + seed * 0.4)) > 0.92 and not on_bot) else 0.0
            rad_delta = (wave1 * 0.7 + wave2 * 0.3) * jiggle + fissure
            dir_len = max(0.001, math.hypot(vx, vy))
            vx += (vx / dir_len) * rad_delta
            vy += (vy / dir_len) * rad_delta
            # Keep tile-grid bounds clean when jiggle is small
            vx = max(-hx - jiggle * 0.35, min(hx + jiggle * 0.35, vx))
            vy = max(-hy - jiggle * 0.35, min(hy + jiggle * 0.35, vy))
        if not (cap_flat and on_top) and not on_bot:
            vz += rng.uniform(-jiggle * 0.35, jiggle * 0.35)
        v.co = Vector((vx, vy, vz))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True)
    obj = kit.mesh_obj(name, bm, mat, smooth=not flat)
    if flat:
        _set_flat_shading([obj])
    return obj


def _add_strata_subbase(prefix, w, z0, z1, mats):
    """Compacted warm brown earthen sub-strata base + dark horizontal bedding slots + embedded pebbles."""
    objs = []
    h = z1 - z0
    zc = (z0 + z1) * 0.5
    objs.append(_faceted_box(f"{prefix}_EarthBase", (w, w, h), (0.0, 0.0, zc), mat=mats["earth_strata"], bevel=0.008, segs=2))

    # Dark horizontal bedding slots on front-left (-Y) and front-right (+X) faces
    half = w * 0.5
    slot_z = z0 + h * 0.52
    slot_len = w * 0.74
    objs.append(_faceted_box(f"{prefix}_SlotY", (slot_len, 0.016, 0.013), (0.0, -half + 0.002, slot_z), mat=mats["earth_slot"], bevel=0.002, segs=1))
    objs.append(_faceted_box(f"{prefix}_SlotX", (0.016, slot_len, 0.013), (half - 0.002, 0.0, slot_z), mat=mats["earth_slot"], bevel=0.002, segs=1))

    # Embedded pebbles protruding cleanly from the earthen sub-strata
    pebble_coords = (
        (-0.30 * w, -half + 0.001, z0 + h * 0.74, 0.016),
        (-0.14 * w, -half + 0.001, z0 + h * 0.25, 0.012),
        (0.24 * w, -half + 0.001, z0 + h * 0.30, 0.014),
        (half - 0.001, -0.26 * w, z0 + h * 0.72, 0.015),
        (half - 0.001, 0.16 * w, z0 + h * 0.28, 0.012),
        (half - 0.001, 0.32 * w, z0 + h * 0.66, 0.011),
    )
    for idx, (px, py, pz, pr) in enumerate(pebble_coords):
        b = kit.boulder(f"{prefix}_Peb_{idx}", (pr * 1.4, pr * 1.2, pr), 400 + idx * 17, mats["pebble_grey"], cuts=6, cut_d=0.6, subsurf=0)
        b.location = (px, py, pz)
        _set_flat_shading([b])
        objs.append(b)
    return objs


def _add_inset_square_cap(prefix, w, z0, z1, bevel, segs, mat, notch_seed, flat=False):
    """Inset square plateau cap with sculpted edge chip notches carved directly into its rim."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    rng = random.Random(notch_seed)
    zc = (z0 + z1) * 0.5
    h = z1 - z0
    notch_spots = (
        (-0.18 * w, -0.5 * w, 0.022),
        ( 0.16 * w, -0.5 * w, 0.018),
        ( 0.5 * w, -0.14 * w, 0.022),
        ( 0.5 * w,  0.19 * w, 0.016),
    )
    for v in bm.verts:
        vx = v.co.x * w
        vy = v.co.y * w
        vz = zc + v.co.z * h
        edge_factor = max(abs(v.co.x), abs(v.co.y))
        if edge_factor > 0.38:
            # Subtle chip indentation right at selected rim points instead of protruding boxes
            for nx, ny, ndep in notch_spots:
                d = math.hypot(vx - nx, vy - ny)
                if d < 0.085 * w:
                    factor = (1.0 - d / (0.085 * w)) * ndep
                    vx -= (vx / max(0.01, abs(vx))) * (factor if abs(nx) > abs(ny) else factor * 0.3)
                    vy -= (vy / max(0.01, abs(vy))) * (factor if abs(ny) > abs(nx) else factor * 0.3)
            vx += rng.uniform(-0.003, 0.003)
            vy += rng.uniform(-0.003, 0.003)
        v.co = Vector((vx, vy, vz))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True)
    obj = kit.mesh_obj(f"{prefix}_CapPlate", bm, mat, smooth=not flat)
    if flat:
        _set_flat_shading([obj])
    return [obj]


def _add_ore_vein_ribbon(name, pts, radius, mat):
    """Wrapper around battery_builder_153.add_pipe_path for branching iron-ore veins."""
    return shared.add_pipe_path(name, pts, radius, mat, verts=8)


def build_dig_materials(prefix="B1G"):
    """Neutral-warm rock, soil, iron-ore & dark basalt shaders (strictly 0 #5EF2FF cyan)."""
    mats = {}

    # 1. Catalog Display Plinth (2-stepped dark slate-charcoal, neutral-warm balanced)
    m, nb, bsdf = kit.new_material(f"{prefix}_PlinthDark")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.4, 2.2), 0.30, 0.70), kit.hex_lin("#262A30"), kit.hex_lin("#353A42"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#585F68"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.76)
    kit.bsdf_set(bsdf, "Metallic", 0.18)
    mats["plinth_dark"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_PlinthRim")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.2), 0.30, 0.70), kit.hex_lin("#373C44"), kit.hex_lin("#484F58"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.36)
    base = nb.mix(edge, base, kit.hex_lin("#6F7782"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.78)
    kit.bsdf_set(bsdf, "Metallic", 0.14)
    mats["plinth_rim"] = m

    # 2. Earth Sub-Strata + Dark Bedding Slot
    m, nb, bsdf = kit.new_material(f"{prefix}_EarthStrata")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.5), 0.28, 0.72), kit.hex_lin("#503925"), kit.hex_lin("#694C33"))
    ao = nb.ao(0.12, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.45, 0.0), base, kit.hex_lin("#23180E"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.90)
    nb.links.new(nb.bump(nb.noise(co, 14.0, 2.0), 0.10, 0.008), bsdf.inputs["Normal"])
    mats["earth_strata"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_EarthSlot")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#24180F"))
    kit.bsdf_set(bsdf, "Roughness", 0.95)
    mats["earth_slot"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_PebbleGrey")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 4.5, 2.0), 0.30, 0.70), kit.hex_lin("#7A736A"), kit.hex_lin("#999085"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.85)
    mats["pebble_grey"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_PebbleTan")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 4.5, 2.0), 0.30, 0.70), kit.hex_lin("#A48C6C"), kit.hex_lin("#C4AC8A"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.84)
    mats["pebble_tan"] = m

    # Helper: warped coordinate for organic jagged geological cracks (instead of straight polygon Voronoi)
    def _warped_crack(nb_obj, c_node, scale_v=3.4):
        warp = nb_obj.noise(c_node, 2.8, 2.0)
        co_j = nb_obj.mix(0.22, c_node, warp)
        return nb_obj.mr(nb_obj.voronoi(co_j, scale_v, "DISTANCE_TO_EDGE"), 0.004, 0.015, 1.0, 0.0)

    # 3. Tier 1 Soft Sandstone (#95764F .. #BC9D73)
    m, nb, bsdf = kit.new_material(f"{prefix}_RockT1")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.5), 0.28, 0.72), kit.hex_lin("#94754F"), kit.hex_lin("#BA9B71"))
    crack = _warped_crack(nb, co, 3.2)
    base = nb.mix(nb.math("MULTIPLY", crack, 0.34), base, kit.hex_lin("#584229"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#DEC39D"), "SCREEN")
    ao = nb.ao(0.14, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.48, 0.0), base, kit.hex_lin("#3A2A19"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.86)
    nrm = nb.bump(nb.noise(co, 12.0, 2.0), 0.10, 0.008)
    nrm = nb.bump(crack, 0.14, 0.007, normal=nrm, invert=True)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    mats["rock_t1"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_RockT1Cap")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.4, 2.2), 0.30, 0.70), kit.hex_lin("#A2825A"), kit.hex_lin("#C4A77D"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#E4CAA4"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.84)
    nb.links.new(nb.bump(nb.noise(co, 10.0, 2.0), 0.08, 0.006), bsdf.inputs["Normal"])
    mats["rock_t1_cap"] = m

    # 4. Tier 2 Medium Neutral-Warm Granite (#5C6268 .. #7A8087 — R~G~B so ZERO cyan!)
    m, nb, bsdf = kit.new_material(f"{prefix}_RockT2")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.5), 0.28, 0.72), kit.hex_lin("#5B6066"), kit.hex_lin("#797F86"))
    crack = _warped_crack(nb, co, 3.6)
    base = nb.mix(nb.math("MULTIPLY", crack, 0.40), base, kit.hex_lin("#33373B"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.585, 0.0, 0.42)
    base = nb.mix(edge, base, kit.hex_lin("#A7ADB4"), "SCREEN")
    ao = nb.ao(0.15, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.52, 0.0), base, kit.hex_lin("#212428"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.80)
    nrm = nb.bump(nb.noise(co, 14.0, 2.0), 0.09, 0.007)
    nrm = nb.bump(crack, 0.16, 0.007, normal=nrm, invert=True)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    mats["rock_t2"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_RockT2Cap")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.5, 2.2), 0.30, 0.70), kit.hex_lin("#676D74"), kit.hex_lin("#848B92"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.59, 0.0, 0.40)
    base = nb.mix(edge, base, kit.hex_lin("#B5BBC2"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.78)
    nb.links.new(nb.bump(nb.noise(co, 11.0, 2.0), 0.07, 0.005), bsdf.inputs["Normal"])
    mats["rock_t2_cap"] = m

    # 5. Tier 3 Dark Ironstone + Recessed Warped-Voronoi Rust-Amber Iron-Ore Veins
    def _add_rock_t3_ore_veins(nb_obj, co_node, base_col, roughness_base, metallic_base):
        co_v = nb_obj.mix(0.28, nb_obj.vmath("ADD", co_node, (0.35, -0.22, 0.15)), nb_obj.noise(co_node, 2.4, 2.5))
        d_vein = nb_obj.voronoi(co_v, 2.2, "DISTANCE_TO_EDGE")
        patch = nb_obj.mr(nb_obj.noise(co_node, 1.9, 2.0), 0.34, 0.54, 0.0, 1.0)
        rim = nb_obj.math("MULTIPLY", nb_obj.mr(d_vein, 0.016, 0.034, 1.0, 0.0), patch)
        ore = nb_obj.math("MULTIPLY", nb_obj.mr(d_vein, 0.000, 0.018, 1.0, 0.0), patch)
        col_out = nb_obj.mix(rim, base_col, kit.hex_lin("#171A1E"))
        col_out = nb_obj.mix(ore, col_out, kit.hex_lin("#DE882E"))
        rgh_out = nb_obj.mr(ore, 0.0, 1.0, roughness_base, 0.34)
        met_out = nb_obj.mr(ore, 0.0, 1.0, metallic_base, 0.62)
        em_str = nb_obj.math("MULTIPLY", ore, 0.24)
        return col_out, rgh_out, met_out, em_str, rim

    m, nb, bsdf = kit.new_material(f"{prefix}_RockT3")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.5), 0.28, 0.72), kit.hex_lin("#3E4349"), kit.hex_lin("#565D65"))
    crack = _warped_crack(nb, co, 4.0)
    base = nb.mix(nb.math("MULTIPLY", crack, 0.44), base, kit.hex_lin("#1D2024"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.585, 0.0, 0.44)
    base = nb.mix(edge, base, kit.hex_lin("#868D96"), "SCREEN")
    ao = nb.ao(0.16, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.55, 0.0), base, kit.hex_lin("#15181B"))
    col_v, rgh_v, met_v, em_v, rim_v = _add_rock_t3_ore_veins(nb, co, base, 0.76, 0.10)
    nb.links.new(col_v, bsdf.inputs["Base Color"])
    nb.links.new(rgh_v, bsdf.inputs["Roughness"])
    nb.links.new(met_v, bsdf.inputs["Metallic"])
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), kit.hex_lin("#DF852B"))
    nb.links.new(em_v, bsdf.inputs["Emission Strength"])
    nrm = nb.bump(nb.noise(co, 14.0, 2.0), 0.10, 0.007)
    nrm = nb.bump(crack, 0.16, 0.007, normal=nrm, invert=True)
    nrm = nb.bump(rim_v, 0.22, 0.009, normal=nrm, invert=True)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    mats["rock_t3"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_RockT3Cap")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.2), 0.30, 0.70), kit.hex_lin("#484E55"), kit.hex_lin("#60676F"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.59, 0.0, 0.42)
    base = nb.mix(edge, base, kit.hex_lin("#9097A0"), "SCREEN")
    col_vc, rgh_vc, met_vc, em_vc, rim_vc = _add_rock_t3_ore_veins(nb, co, base, 0.74, 0.10)
    nb.links.new(col_vc, bsdf.inputs["Base Color"])
    nb.links.new(rgh_vc, bsdf.inputs["Roughness"])
    nb.links.new(met_vc, bsdf.inputs["Metallic"])
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), kit.hex_lin("#DF852B"))
    nb.links.new(em_vc, bsdf.inputs["Emission Strength"])
    nrm_c = nb.bump(nb.noise(co, 11.0, 2.0), 0.07, 0.005)
    nrm_c = nb.bump(rim_vc, 0.22, 0.009, normal=nrm_c, invert=True)
    nb.links.new(nrm_c, bsdf.inputs["Normal"])
    mats["rock_t3_cap"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_IronVein")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 5.2, 2.2), 0.28, 0.72), kit.hex_lin("#BA691F"), kit.hex_lin("#E8963A"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.35)
    base = nb.mix(edge, base, kit.hex_lin("#FFBE68"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.34)
    kit.bsdf_set(bsdf, "Metallic", 0.62)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), kit.hex_lin("#D97D26"))
    kit.bsdf_set(bsdf, "Emission Strength", 0.22)
    mats["iron_vein"] = m

    # 6. Bedrock Dark Obsidian-Basalt Columns
    m, nb, bsdf = kit.new_material(f"{prefix}_BedrockCol")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.4), 0.28, 0.72), kit.hex_lin("#25292F"), kit.hex_lin("#383E46"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.585, 0.0, 0.46)
    base = nb.mix(edge, base, kit.hex_lin("#646B74"), "SCREEN")
    ao = nb.ao(0.18, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.60, 0.0), base, kit.hex_lin("#0E1013"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.66)
    kit.bsdf_set(bsdf, "Metallic", 0.18)
    nb.links.new(nb.bump(nb.noise(co, 15.0, 2.0), 0.11, 0.008), bsdf.inputs["Normal"])
    mats["bedrock_col"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_BedrockCap")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.2), 0.30, 0.70), kit.hex_lin("#2F343C"), kit.hex_lin("#424952"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.59, 0.0, 0.42)
    base = nb.mix(edge, base, kit.hex_lin("#737A84"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.64)
    kit.bsdf_set(bsdf, "Metallic", 0.16)
    mats["bedrock_cap"] = m

    # 7. Dug Dirt Pad (Cracked Compacted Excavated Soil)
    m, nb, bsdf = kit.new_material(f"{prefix}_DugDirt")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.2, 2.4), 0.28, 0.72), kit.hex_lin("#554130"), kit.hex_lin("#6F5741"))
    crack = _warped_crack(nb, co, 3.6)
    base = nb.mix(nb.math("MULTIPLY", crack, 0.52), base, kit.hex_lin("#2A1D13"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.24)
    base = nb.mix(edge, base, kit.hex_lin("#907459"), "SCREEN")
    ao = nb.ao(0.10, samples=4)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.42, 0.0), base, kit.hex_lin("#23180F"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.93)
    nrm = nb.bump(nb.noise(co, 13.0, 2.0), 0.11, 0.008)
    nrm = nb.bump(crack, 0.20, 0.009, normal=nrm, invert=True)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    mats["dug_dirt"] = m

    m, nb, bsdf = kit.new_material(f"{prefix}_DugDirtPit")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 4.0, 2.0), 0.30, 0.70), kit.hex_lin("#403022"), kit.hex_lin("#574331"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.95)
    mats["dug_dirt_pit"] = m

    return mats


def _build_rock_t1_assembly(mats, show_plinth):
    objs = []
    if show_plinth:
        w_sub, z_sub0, z_sub1 = 0.88, 0.000, 0.088
        w_rock, z_r0, z_r1 = 0.89, 0.088, 0.248
        w_cap, z_c0, z_c1 = 0.58, 0.248, 0.284
    else:
        w_sub, z_sub0, z_sub1 = 1.002, 0.000, 0.098
        w_rock, z_r0, z_r1 = 0.996, 0.098, 0.264  # 11.0 px B1_ROCK_Z, strictly inside 1x1 tile
        w_cap, z_c0, z_c1 = 0.66, 0.264, 0.300

    objs.extend(_add_strata_subbase("T1", w_sub, z_sub0, z_sub1, mats))
    objs.append(_cragged_rock_block("T1_Body", w_rock, w_rock, z_r0, z_r1, bevel=0.024, segs=3, seed=101, mat=mats["rock_t1"], flat=False, jiggle=0.022 if show_plinth else 0.010))

    # Scattered weathered sandstone pebbles around plateau margin
    for pi, (px, py, pr) in enumerate(((-0.34, -0.34, 0.015), (-0.31, -0.37, 0.010), (0.35, -0.32, 0.014), (0.37, -0.28, 0.009), (0.32, 0.34, 0.013), (-0.36, 0.28, 0.011))):
        b = kit.boulder(f"T1_SandPeb_{pi}", (pr * 1.4, pr * 1.2, pr * 0.8), 510 + pi * 13, mats["rock_t1_cap"], cuts=6, cut_d=0.5, subsurf=1)
        b.location = (px * w_rock, py * w_rock, z_r1 + 0.001)
        objs.append(b)

    objs.extend(_add_inset_square_cap("T1", w_cap, z_c0, z_c1, bevel=0.012, segs=2, mat=mats["rock_t1_cap"], notch_seed=12, flat=False))
    return objs


def _build_rock_t2_assembly(mats, show_plinth):
    objs = []
    if show_plinth:
        w_sub, z_sub0, z_sub1 = 0.88, 0.000, 0.088
        w_rock, z_r0, z_r1 = 0.89, 0.088, 0.262
        w_cap, z_c0, z_c1 = 0.58, 0.262, 0.298
    else:
        w_sub, z_sub0, z_sub1 = 1.002, 0.000, 0.098
        w_rock, z_r0, z_r1 = 0.996, 0.098, 0.264
        w_cap, z_c0, z_c1 = 0.66, 0.264, 0.300

    objs.extend(_add_strata_subbase("T2", w_sub, z_sub0, z_sub1, mats))
    objs.append(_cragged_rock_block("T2_Body", w_rock, w_rock, z_r0, z_r1, bevel=0.014, segs=1, seed=202, mat=mats["rock_t2"], flat=True, jiggle=0.018 if show_plinth else 0.010))

    # Flush stepped granite ledge along right (+X) face without dark protruding crack bricks
    hw = w_rock * 0.5
    objs.append(_faceted_box("T2_StepE", (0.14 * w_rock, 0.34 * w_rock, 0.068), (hw - 0.065, -0.02 * w_rock, z_r0 + 0.044), mat=mats["rock_t2"], bevel=0.010, segs=1))

    objs.extend(_add_inset_square_cap("T2", w_cap, z_c0, z_c1, bevel=0.010, segs=1, mat=mats["rock_t2_cap"], notch_seed=22, flat=True))
    _set_flat_shading(objs)
    return objs


def _build_rock_t3_assembly(mats, show_plinth):
    objs = []
    if show_plinth:
        w_sub, z_sub0, z_sub1 = 0.88, 0.000, 0.088
        w_rock, z_r0, z_r1 = 0.89, 0.088, 0.270
        w_cap, z_c0, z_c1 = 0.58, 0.270, 0.306
    else:
        w_sub, z_sub0, z_sub1 = 1.002, 0.000, 0.098
        w_rock, z_r0, z_r1 = 0.996, 0.098, 0.264
        w_cap, z_c0, z_c1 = 0.66, 0.264, 0.300

    objs.extend(_add_strata_subbase("T3", w_sub, z_sub0, z_sub1, mats))
    objs.append(_cragged_rock_block("T3_Body", w_rock, w_rock, z_r0, z_r1, bevel=0.016, segs=1, seed=303, mat=mats["rock_t3"], flat=True, jiggle=0.020 if show_plinth else 0.010))

    hw = w_rock * 0.5
    objs.append(_faceted_box("T3_StepE", (0.14 * w_rock, 0.32 * w_rock, 0.072), (hw - 0.065, 0.02 * w_rock, z_r0 + 0.044), mat=mats["rock_t3"], bevel=0.010, segs=1))
    objs.extend(_add_inset_square_cap("T3", w_cap, z_c0, z_c1, bevel=0.010, segs=1, mat=mats["rock_t3_cap"], notch_seed=33, flat=True))

    # Clusters of small metallic iron-ore nodules on corners & cap pocket (vein fissures come from shader inlay)
    s = w_rock / 0.89
    nodule_clusters = (
        (-0.36 * s, -0.30 * s, z_r1 + 0.004),
        (-0.04 * s, -0.40 * s, z_r1 - 0.038),
        ( 0.22 * s, -0.18 * s, z_c1 + 0.003),
        ( 0.39 * s, -0.08 * s, z_r1 - 0.035),
    )
    for ci, (cx, cy, cz) in enumerate(nodule_clusters):
        for ni, (dx, dy, dz, nr) in enumerate(((0.0, 0.0, 0.0, 0.014), (0.022, -0.014, 0.002, 0.010), (-0.016, 0.018, -0.002, 0.009), (0.010, 0.020, 0.001, 0.007))):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=nr * s, location=(cx + dx * s, cy + dy * s, cz + dz))
            nd = bpy.context.active_object
            nd.name = f"T3_OreNod_{ci}_{ni}"
            nd.data.materials.append(mats["iron_vein"])
            objs.append(nd)

    return objs


def _build_bedrock_assembly(mats, show_plinth):
    objs = []
    if show_plinth:
        w_sub, z_sub0, z_sub1 = 0.88, 0.000, 0.088
        w_rock, z_r0, z_r1 = 0.88, 0.088, 0.445
        w_cap, z_c0, z_c1 = 0.56, 0.445, 0.480
    else:
        w_sub, z_sub0, z_sub1 = 1.002, 0.000, 0.098
        w_rock, z_r0, z_r1 = 0.996, 0.098, 0.352  # Tall fortress monolith (~14.6 px on map)
        w_cap, z_c0, z_c1 = 0.65, 0.352, 0.388

    objs.extend(_add_strata_subbase("Bed", w_sub, z_sub0, z_sub1, mats))

    # Central dark basalt monolith core
    objs.append(_faceted_box("Bed_Core", (w_rock * 0.84, w_rock * 0.84, z_r1 - z_r0), (0.0, 0.0, (z_r0 + z_r1) * 0.5), mat=mats["bedrock_col"], bevel=0.018, segs=1))

    # Interlocking perimeter vertical basalt columns strictly within [-0.495*w_rock, +0.495*w_rock]
    h_base = z_r1 - z_r0
    col_specs = [
        # (cx_frac, cy_frac, sx_frac, sy_frac, h_frac, z_off_frac) relative to w_rock
        (-0.345, -0.345, 0.30, 0.30, 0.94, 0.0),
        (-0.04,  -0.355, 0.32, 0.28, 0.97, 0.0),
        ( 0.315, -0.340, 0.35, 0.31, 0.99, 0.0),
        # Front-right (+X) stacked & split basalt blocks
        ( 0.355, -0.02,  0.28, 0.31, 0.54, 0.0),
        ( 0.345, -0.02,  0.28, 0.30, 0.43, 0.53),
        ( 0.345,  0.31,  0.30, 0.33, 0.95, 0.0),
        # Back-left (-X) columns
        (-0.355, -0.02,  0.28, 0.33, 0.96, 0.0),
        (-0.345,  0.32,  0.30, 0.31, 0.93, 0.0),
        # Back-right (+Y) columns
        (-0.02,   0.355, 0.33, 0.28, 0.95, 0.0),
    ]
    for ci, (cx, cy, bsx, bsy, hf, zof) in enumerate(col_specs):
        ch = h_base * hf
        cz = z_r0 + h_base * zof + ch * 0.5
        objs.append(_faceted_box(f"Bed_Col_{ci}", (bsx * w_rock, bsy * w_rock, ch), (cx * w_rock, cy * w_rock, cz), mat=mats["bedrock_col"], bevel=0.016 * (w_rock / 0.88), segs=1))

    objs.extend(_add_inset_square_cap("Bed", w_cap, z_c0, z_c1, bevel=0.010, segs=1, mat=mats["bedrock_cap"], notch_seed=44, flat=True))
    _set_flat_shading(objs)
    return objs


def _build_dug_dirt_assembly(mats, show_plinth):
    objs = []
    if show_plinth:
        w = 0.88
        h_rim = 0.092
        w_in = 0.72
        h_in = 0.076
        bev = 0.018
    else:
        w = 1.012
        h_rim = 0.018
        w_in = 0.84
        h_in = 0.013
        bev = 0.005

    s = w / 0.88
    # Outer beveled earthen rim strips surrounding slightly recessed excavated inner pad
    rim_w = (w - w_in) * 0.5 + 0.010 * s
    edge = (w - rim_w) * 0.5
    for idx, (rx, ry, rsx, rsy) in enumerate((
        (0.0, -edge, w, rim_w),
        (0.0,  edge, w, rim_w),
        (-edge, 0.0, rim_w, w - rim_w * 0.8),
        ( edge, 0.0, rim_w, w - rim_w * 0.8),
    )):
        objs.append(_faceted_box(f"Dirt_Rim_{idx}", (rsx, rsy, h_rim), (rx, ry, h_rim * 0.5), mat=mats["dug_dirt"], bevel=bev, segs=2))

    # Central excavated dirt pad with carved concave shovel craters & subtle scrape troughs
    bm_pad = bmesh.new()
    bmesh.ops.create_cube(bm_pad, size=1.0)
    bmesh.ops.subdivide_edges(bm_pad, edges=bm_pad.edges[:], cuts=10, use_grid_fill=True)
    pw = w_in + 0.02 * s
    craters = (
        (-0.08 * s, -0.06 * s, 0.090 * s, 0.011 * s),
        ( 0.09 * s,  0.08 * s, 0.075 * s, 0.009 * s),
        ( 0.16 * s, -0.14 * s, 0.065 * s, 0.008 * s),
    )
    for v in bm_pad.verts:
        vx = v.co.x * pw
        vy = v.co.y * pw
        vz = h_in * 0.5 + v.co.z * h_in
        if v.co.z > 0.35:
            # Concave scoop bowls
            for cx, cy, cr, cdepth in craters:
                d2 = (vx - cx) ** 2 + (vy - cy) ** 2
                if d2 < (cr * 1.35) ** 2:
                    t = 1.0 - d2 / ((cr * 1.35) ** 2)
                    vz -= cdepth * (t * t)
            # Subtle parallel scrape furrows on upper-left and lower-right corners
            u_a = (vx + 0.14 * s) * math.cos(-0.18) + (vy - 0.16 * s) * math.sin(-0.18)
            v_a = -(vx + 0.14 * s) * math.sin(-0.18) + (vy - 0.16 * s) * math.cos(-0.18)
            if abs(u_a) < 0.12 * s and abs(v_a) < 0.065 * s:
                vz -= (0.0022 * s) * max(0.0, math.cos(v_a * (math.pi / (0.016 * s))))
            u_b = (vx - 0.15 * s) * math.cos(-0.18) + (vy + 0.17 * s) * math.sin(-0.18)
            v_b = -(vx - 0.15 * s) * math.sin(-0.18) + (vy + 0.17 * s) * math.cos(-0.18)
            if abs(u_b) < 0.11 * s and abs(v_b) < 0.060 * s:
                vz -= (0.0020 * s) * max(0.0, math.cos(v_b * (math.pi / (0.016 * s))))
        v.co = Vector((vx, vy, vz))
    bmesh.ops.recalc_face_normals(bm_pad, faces=bm_pad.faces[:])
    bmesh.ops.bevel(bm_pad, geom=[e for e in bm_pad.edges if max(abs(v.co.x) for v in e.verts) > pw * 0.48 or max(abs(v.co.y) for v in e.verts) > pw * 0.48], offset=0.004 * s, segments=2, affect="EDGES", clamp_overlap=True)
    objs.append(kit.mesh_obj("Dirt_Pad", bm_pad, mats["dug_dirt"], smooth=True))

    # Scattered small pale tan pebbles near corners
    for pi, (px, py, pr) in enumerate((
        (-0.27, -0.05, 0.016), (-0.29, -0.09, 0.010),
        ( 0.01, -0.26, 0.018), ( 0.05, -0.28, 0.011),
        ( 0.04,  0.27, 0.017), ( 0.08,  0.25, 0.010),
        ( 0.25,  0.02, 0.015), ( 0.28, -0.02, 0.009),
    )):
        b = kit.boulder(f"Dirt_Peb_{pi}", (pr * 1.45 * s, pr * 1.25 * s, pr * 0.9 * s), 700 + pi * 19, mats["pebble_tan"], cuts=6, cut_d=0.55, subsurf=0)
        b.location = (px * s, py * s, h_in + pr * 0.35 * s)
        _set_flat_shading([b])
        objs.append(b)

    return objs


def render_b1_dig_sprites(setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel, only_dirt=False, only_t3=False):
    log_w, log_h, origin_x, origin_y = 136, 108, 68, 66
    scene = setup_sprite_scene_fn(log_w, log_h, origin_y, samples=96)
    elev_kit._neutralize_cool_world_and_fill(scene)
    mats = build_dig_materials("B1G")

    sc_catalog = add_shadow_catcher_fn(size=2.4)
    sc_tile = add_shadow_catcher_fn(size=1.24)

    # 2-stepped dark slate diorama display plinth (z = -0.068 .. 0.000) for catalog cards only
    plinth_objs = _track_objects(lambda: (
        _faceted_box("B1DigPlinthBot", (1.02, 1.02, 0.040), (0.0, 0.0, -0.048), mat=mats["plinth_dark"], bevel=0.008, segs=2),
        _faceted_box("B1DigPlinthTop", (0.93, 0.93, 0.028), (0.0, 0.0, -0.014), mat=mats["plinth_rim"], bevel=0.007, segs=2),
    ))

    cat_t1 = _track_objects(lambda: _build_rock_t1_assembly(mats, show_plinth=True))
    cat_t2 = _track_objects(lambda: _build_rock_t2_assembly(mats, show_plinth=True))
    cat_t3 = _track_objects(lambda: _build_rock_t3_assembly(mats, show_plinth=True))
    cat_bed = _track_objects(lambda: _build_bedrock_assembly(mats, show_plinth=True))
    cat_dirt = _track_objects(lambda: _build_dug_dirt_assembly(mats, show_plinth=True))

    tile_t1 = _track_objects(lambda: _build_rock_t1_assembly(mats, show_plinth=False))
    tile_t2 = _track_objects(lambda: _build_rock_t2_assembly(mats, show_plinth=False))
    pivot_t3 = bpy.data.objects.new("B1TileT3Pivot", None)
    scene.collection.objects.link(pivot_t3)
    tile_t3 = _track_objects(lambda: _build_rock_t3_assembly(mats, show_plinth=False))
    for o in tile_t3:
        o.parent = pivot_t3
    tile_bed = _track_objects(lambda: _build_bedrock_assembly(mats, show_plinth=False))
    tile_dirt = _track_objects(lambda: _build_dug_dirt_assembly(mats, show_plinth=False))

    all_groups = (cat_t1, cat_t2, cat_t3, cat_bed, cat_dirt, tile_t1, tile_t2, tile_t3, tile_bed, tile_dirt)

    def _set_vis(objs, visible):
        for o in objs:
            o.hide_render = not visible

    variants = (
        ("b1_dig_rock_t1", cat_t1, True, True, 0.0),
        ("b1_dig_rock_t2", cat_t2, True, True, 0.0),
        ("b1_dig_rock_t3", cat_t3, True, True, 0.0),
        ("b1_dig_bedrock", cat_bed, True, True, 0.0),
        ("b1_dig_dug_dirt", cat_dirt, True, True, 0.0),
        ("b1_tile_rock_t1", tile_t1, False, True, 0.0),
        ("b1_tile_rock_t2", tile_t2, False, True, 0.0),
        ("b1_tile_rock_t3", tile_t3, False, True, 0.0),
        ("b1_tile_rock_t3_v1", tile_t3, False, True, math.pi * 0.5),
        ("b1_tile_rock_t3_v2", tile_t3, False, True, math.pi),
        ("b1_tile_rock_t3_v3", tile_t3, False, True, math.pi * 1.5),
        ("b1_tile_bedrock", tile_bed, False, True, 0.0),
        ("b1_tile_dug_dirt", tile_dirt, False, False, 0.0),
    )

    out = {}
    for key, active_objs, show_plinth, show_shadow, rot_z in variants:
        meta = {
            "src": asset_rel + f"{key}.webp",
            "logW": log_w,
            "logH": log_h,
            "originX": origin_x,
            "originY": origin_y,
        }
        if only_dirt and "dug_dirt" not in key:
            out[key] = meta
            continue
        if only_t3 and "rock_t3" not in key:
            out[key] = meta
            continue
        for grp in all_groups:
            _set_vis(grp, grp is active_objs)
        _set_vis(plinth_objs, show_plinth)
        pivot_t3.rotation_euler = (0.0, 0.0, rot_z)
        sc_catalog.hide_render = not (show_plinth and show_shadow)
        sc_catalog.location.z = -0.068
        sc_tile.hide_render = not ((not show_plinth) and show_shadow)
        sc_tile.location.z = 0.0
        bpy.context.view_layer.update()
        out_path = os.path.join(out_dir, f"{key}.webp")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        out[key] = meta

    return out
