"""High-detail #153 Natural Diorama Ground Board builder (26x26 playfield).

Harmonized with share/design/terrain/terrain_hill_concept2.jpg and modular terrain/buildings:
  - Zero hardcoded 12x12 pilot footprints (no baked concrete pads, parking lots, roads,
    tire tracks, manholes, puddles, or fallen poles) so any procedural map sits cleanly.
  - Warm sandy-taupe loam earth (#6A6053 -> #7B7060 -> #887C6B), subtly calmer/darker than
    hill tabletops (#8E7F68 ~ #9D8E77) to preserve crisp elevation separation.
  - Organic muted olive-ochre dry moss patches & scatter suppressed inside the central 3x3
    HQ starter plaza (max(|x|, |y|) < 2.4), plus subtle outer perimeter vignette.
  - Sculpted 2-course chiseled sedimentary limestone retaining rim around the board edge
    and a thick rounded-bevel gunmetal museum plinth (top z=0.0, plinth bottom >= -0.78 BU).
"""

import math
import random
import bpy
import bmesh
from mathutils import Vector, noise

import miniature_kit as kit


def _make_rim_stone_mat():
    m, nb, bsdf = kit.new_material("G_StrataRimRock")
    co = nb.coord("Object")
    strata = nb.noise(nb.vmath("MULTIPLY", co, (0.6, 0.6, 11.0)), 1.4, 2.0)
    col = nb.mix(nb.mr(nb.noise(co, 2.4, 2.2), 0.30, 0.70), kit.hex_lin("#787168"), kit.hex_lin("#91897D"))
    col = nb.mix(nb.mr(strata, 0.44, 0.72, 0.0, 0.38), col, kit.hex_lin("#9E9689"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.595, 0.0, 0.34)
    col = nb.mix(edge, col, kit.hex_lin("#BFB7A9"), "SCREEN")
    ao = nb.ao(0.14, samples=8)
    col = nb.mix(nb.mr(ao, 0.0, 1.0, 0.48, 0.0), col, kit.hex_lin("#2E2A25"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.86)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.24)
    nrm = nb.bump(strata, 0.14, 0.008)
    nrm = nb.bump(nb.noise(co, 9.5, 2.0), 0.06, 0.005, normal=nrm)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    return m


def _make_simple_rock_pebble_mat():
    m, nb, bsdf = kit.new_material("G_PebbleRock")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 12.0, 2.0), 0.25, 0.75), kit.hex_lin("#7D766D"), kit.hex_lin("#968E81"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.86)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.22)
    return m


def _make_dry_grass_tuft_mat():
    m, nb, bsdf = kit.new_material("G_DryGrassTuft")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 9.0, 2.0), 0.25, 0.75), kit.hex_lin("#5C6141"), kit.hex_lin("#797D54"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.92)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.14)
    return m


def _make_crevice_mat():
    m, nb, bsdf = kit.new_material("G_BoardCrevice")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 4.0, 2.0), 0.3, 0.7), kit.hex_lin("#2E2A25"), kit.hex_lin("#3B3630"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.96)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.12)
    return m


def _make_plinth_mat():
    m, nb, bsdf = kit.new_material("G_MuseumPlinth")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 0.45, 2.0), 0.30, 0.70), kit.hex_lin("#22262D"), kit.hex_lin("#323842"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.585, 0.0, 0.22)
    col = nb.mix(edge, col, kit.hex_lin("#454D59"), "SCREEN")
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.68)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.30)
    nrm = nb.bump(nb.noise(co, 5.0, 2.0), 0.025, 0.005)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    return m


def build_ground_material():
    """Concept-2-harmonized sandy-loam earth + organic dry moss patches + central HQ calm zone + perimeter vignette."""
    mat, nb, bsdf = kit.new_material("G_Concept2Soil")
    co = nb.coord("Object")
    x, y, _ = nb.sep(co)
    max_xy = nb.math("MAXIMUM", nb.math("ABSOLUTE", x), nb.math("ABSOLUTE", y))

    # Multi-scale warm sandy-taupe loam base (#6A6053 -> #7B7060 -> #887C6B)
    warp = nb.vmath("SUBTRACT", nb.noise(co, 0.35, 2.0, out="Color"), (0.5, 0.5, 0.5))
    co_w = nb.vmath("ADD", co, nb.vmath("SCALE", warp, scale=0.65))

    dirt = nb.mix(nb.mr(nb.noise(co_w, 0.22, 2.5, 0.52), 0.32, 0.68), kit.hex_lin("#6A6053"), kit.hex_lin("#7B7060"))
    dirt = nb.mix(nb.mr(nb.noise(co_w, 0.85, 2.2, 0.50), 0.48, 0.76, 0.0, 0.45), dirt, kit.hex_lin("#887C6B"))
    dirt = nb.mix(nb.mr(nb.noise(co, 4.5, 2.0, 0.50), 0.38, 0.66, 0.0, 0.22), dirt, kit.hex_lin("#5F564B"))

    # Subtle Voronoi micro-gravel speckle (<= 0.18 blend)
    peb = nb.mr(nb.voronoi(co, 24.0, "F1"), 0.08, 0.18, 1.0, 0.0)
    grav_col = nb.mix(nb.mr(nb.noise(co, 3.2), 0.3, 0.7), kit.hex_lin("#5F564B"), kit.hex_lin("#8D8475"))
    col = nb.mix(nb.math("MULTIPLY", peb, 0.18), dirt, grav_col)

    # Broken-edge dry olive-ochre moss patches (#5B6042 -> #6F7450), suppressed near central 3x3 HQ zone (max_xy < 2.2)
    hq_clear = nb.mr(max_xy, 1.6, 2.9, 0.0, 1.0, clamp=True, smooth=True)
    rim_clear = nb.mr(max_xy, 12.1, 12.85, 1.0, 0.0, clamp=True, smooth=True)
    moss_macro = nb.noise(co_w, 0.20, 2.4, 0.52)
    moss_break = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(co, 1.45, 3.0, 0.55), 0.5), 0.42)
    moss_raw = nb.mr(nb.math("ADD", moss_macro, moss_break), 0.53, 0.69, 0.0, 0.82, clamp=True, smooth=True)
    moss_amt = nb.math("MULTIPLY", moss_raw, nb.math("MULTIPLY", hq_clear, rim_clear))
    moss_col = nb.mix(nb.mr(nb.noise(co, 1.2, 2.0), 0.30, 0.70), kit.hex_lin("#5B6042"), kit.hex_lin("#6F7450"))
    col = nb.mix(moss_amt, col, moss_col)

    # Gentle outer vignette (0.88x outside max(|x|,|y|) > 10.5) for perimeter breach clarity
    vig = nb.mr(max_xy, 10.5, 13.0, 1.0, 0.88, clamp=True, smooth=True)
    col = nb.mix(1.0, col, nb.combine(vig, vig, vig), "MULTIPLY")

    ao = nb.ao(0.28, samples=8)
    col = nb.mix(nb.mr(ao, 0.0, 1.0, 0.42, 0.0), col, (0.025, 0.022, 0.020, 1.0))

    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.94)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.18)

    nrm = nb.bump(nb.noise(co, 7.5, 2.0), 0.07, 0.008)
    nrm = nb.bump(peb, 0.14, 0.008, normal=nrm)
    nrm = nb.bump(nb.math("MULTIPLY", moss_amt, nb.noise(co, 18.0, 1.5)), 0.12, 0.008, normal=nrm)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    return mat


def _build_stone_rim_course(side_name, z0, z1, r_out, r_in, count, seed, mat):
    """2-course chiseled running-bond sedimentary stone blocks lining one board side."""
    rng = random.Random(seed)
    half = kit.HALF_N
    h = z1 - z0
    zc = (z0 + z1) * 0.5
    thick = r_out - r_in
    bm = bmesh.new()

    is_x_edge = side_name in ("E", "W")
    sgn = 1.0 if side_name in ("N", "E") else -1.0
    span = kit.N + r_out * 0.4
    seg_len = span / count

    for i in range(count):
        t0 = -span * 0.5 + i * seg_len
        t1 = t0 + seg_len
        tc = (t0 + t1) * 0.5
        blen = seg_len * rng.uniform(0.92, 0.97)
        depth = thick * rng.uniform(0.86, 1.12)
        c_mid = sgn * (half - r_in - depth * 0.5)
        jitter_z = rng.uniform(-0.003, 0.003)

        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        sx = depth if is_x_edge else blen
        sy = blen if is_x_edge else depth
        sz = h
        for v in sub.verts:
            v.co.x *= sx
            v.co.y *= sy
            v.co.z *= sz
            # Slight top-face inward taper & organic chisel jitter
            if v.co.z > 0:
                v.co.x *= 0.92
                v.co.y *= 0.92
            v.co.x += rng.uniform(-0.008, 0.008)
            v.co.y += rng.uniform(-0.008, 0.008)
            if is_x_edge:
                v.co += Vector((c_mid, tc, zc + jitter_z))
            else:
                v.co += Vector((tc, c_mid, zc + jitter_z))
        # Chamfer vertical/top corners cleanly
        bmesh.ops.bevel(sub, geom=list(sub.edges), offset=0.014, segments=1, affect="EDGES", clamp_overlap=True)
        # Merge into batched course mesh
        vmap = {}
        for v in sub.verts:
            vmap[v.index] = bm.verts.new(v.co)
        for f in sub.faces:
            try:
                bm.faces.new([vmap[v.index] for v in f.verts])
            except ValueError:
                pass
        sub.free()

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return kit.mesh_obj(f"BoardRim_{side_name}_{z0:.2f}", bm, mat, smooth=False)


def _moss_field_score(x, y):
    """Deterministic Python mirror approximating where soil moss/gravel tufts cluster outside central plaza."""
    hq_dist = max(abs(x), abs(y))
    if hq_dist < 2.4 or hq_dist > kit.HALF_N - 0.35:
        return 0.0
    v = noise.noise(Vector((x * 0.22, y * 0.22, 1.3)))
    return max(0.0, min(1.0, (v + 0.12) * 1.4))


def build_diorama_board(scene):
    ground_mat = build_ground_material()
    rim_mat = _make_rim_stone_mat()
    crevice_mat = _make_crevice_mat()
    plinth_mat = _make_plinth_mat()
    pebble_mat = _make_simple_rock_pebble_mat()
    tuft_mat = _make_dry_grass_tuft_mat()

    objs = []

    # 1. Main soil top slab (exact 26x26 surface at z = 0.0 down to -0.18)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= kit.N
        v.co.y *= kit.N
        v.co.z = 0.0 if v.co.z > 0 else -0.18
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=8, use_grid_fill=True)
    soil = kit.mesh_obj("BoardSoil", bm, ground_mat, smooth=False)
    soil.data.materials.append(crevice_mat)
    for poly in soil.data.polygons:
        poly.material_index = 0 if poly.normal.z > 0.9 else 1
    kit.add_bevel(soil, 0.022, 2, 60)
    objs.append(soil)

    # 2. 2-course chiseled sedimentary limestone retaining rim around all 4 edges
    courses = (
        (-0.182, -0.092, 0.044, -0.025, 22),
        (-0.095, -0.006, 0.030, -0.032, 24),
    )
    for si, side in enumerate(("N", "S", "E", "W")):
        for ci, (z0, z1, r_out, r_in, cnt) in enumerate(courses):
            objs.append(_build_stone_rim_course(side, z0, z1, r_out, r_in, cnt, 700 + si * 31 + ci * 13, rim_mat))

    # 3. Thick rounded-bevel dark gunmetal museum plinth (z = -0.18 .. -0.78 -> total z >= -0.80 BU)
    plinth = kit.box("BoardPlinth", (kit.N + 0.42, kit.N + 0.42, 0.60), (0.0, 0.0, -0.48), mat=plinth_mat, bevel=0.10, segs=4)
    objs.append(plinth)

    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0.0, 0.0, -0.80))
    sc = bpy.context.active_object
    sc.name = "BoardShadowCatcher"
    sc.is_shadow_catcher = True
    objs.append(sc)

    # 4. Flat-shaded angular pebbles & dry olive-ochre tufts (excluding central 3x3 HQ plaza max(|x|,|y|) < 2.4)
    rng = random.Random(153)
    pebs = kit.pebble_meshes(pebble_mat, count=5, seed=19)
    for p_obj in pebs:
        polys = p_obj.data.polygons
        if len(polys) > 0:
            polys.foreach_set("use_smooth", [False] * len(polys))
        p_obj.data.update()
    tufts = kit.grass_tuft_meshes(tuft_mat, count=3, seed=29)

    pebble_pts = []
    tries = 0
    while len(pebble_pts) < 450 and tries < 18000:
        tries += 1
        x = rng.uniform(-(kit.HALF_N - 0.35), kit.HALF_N - 0.35)
        y = rng.uniform(-(kit.HALF_N - 0.35), kit.HALF_N - 0.35)
        if max(abs(x), abs(y)) < 2.4:
            continue
        if rng.random() < 0.25 + 0.45 * _moss_field_score(x, y):
            pebble_pts.append((x, y, 0.0))

    tuft_pts = []
    tries = 0
    while len(tuft_pts) < 480 and tries < 20000:
        tries += 1
        x = rng.uniform(-(kit.HALF_N - 0.35), kit.HALF_N - 0.35)
        y = rng.uniform(-(kit.HALF_N - 0.35), kit.HALF_N - 0.35)
        if max(abs(x), abs(y)) < 2.4:
            continue
        sc_m = _moss_field_score(x, y)
        if sc_m > 0.12 and rng.random() < sc_m * 0.92:
            tuft_pts.append((x, y, 0.0))

    objs += kit.scatter_instances(pebs, pebble_pts, "BoardPebble", rng, (0.020, 0.044), bury=0.38, flat=0.58)
    objs += kit.scatter_instances(tufts, tuft_pts, "BoardTuft", rng, (0.040, 0.068), bury=0.10, flat=0.95)
    return objs


def build_ground_scene(samples=96, px_scale=4.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit.reset_material_cache()
    scene = bpy.context.scene
    kit.setup_render(scene, samples=samples)
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    kit.setup_lights(scene)
    kit.setup_board_camera(scene, px_scale)
    objs = build_diorama_board(scene)
    return scene, objs
