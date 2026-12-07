"""High-detail #153 Modular Floor Tile builder (19 sprites: asphalt m0..15 + steel_deck + lounge_tile + hazard_mat).

4x WebP sprites on 84x56 logical px canvas (336x224 px, origin 42, 28) matching
terrain/building iso scale, top-left warm lighting, and semantic palette (ZERO cyan px).

Bitmask convention (matching render_pilot_modular_terrain_153.py & miniature-bg.js):
  bit 1 (N, ty - 1) = +Y
  bit 2 (E, tx + 1) = +X
  bit 4 (S, ty + 1) = -Y
  bit 8 (W, tx - 1) = -X
"""

import bpy
import bmesh

import miniature_kit as kit


def build_floor_materials(prefix="Flr"):
    mats = {}

    # 1. Weathered tactical charcoal asphalt (#3A3E45 -> #464B53 + hairline crack bump)
    m_asp, nb, bsdf = kit.new_material(f"{prefix}_Asphalt")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 2.2, 2.2), 0.30, 0.70), kit.hex_lin("#3A3E45"), kit.hex_lin("#464B53"))
    agg = nb.mr(nb.voronoi(co, 34.0, "F1"), 0.08, 0.18, 1.0, 0.0)
    col = nb.mix(nb.math("MULTIPLY", agg, 0.16), col, kit.hex_lin("#2F333A"))
    crack = nb.mr(nb.voronoi(co, 4.8, "DISTANCE_TO_EDGE"), 0.008, 0.022, 1.0, 0.0)
    col = nb.mix(nb.math("MULTIPLY", crack, 0.40), col, kit.hex_lin("#272B31"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.90)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.22)
    nrm = nb.bump(nb.noise(co, 16.0, 2.0), 0.05, 0.005)
    nrm = nb.bump(crack, 0.16, 0.007, normal=nrm, invert=True)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    mats["asphalt"] = m_asp

    # 2. Precast concrete curb / sub-base (#78736A -> #8D887E)
    m_curb, nb, bsdf = kit.new_material(f"{prefix}_Curb")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 3.6, 2.2), 0.30, 0.70), kit.hex_lin("#78736A"), kit.hex_lin("#8D887E"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.28)
    col = nb.mix(edge, col, kit.hex_lin("#B7B1A4"), "SCREEN")
    ao = nb.ao(0.08, samples=8)
    col = nb.mix(nb.mr(ao, 0.0, 1.0, 0.42, 0.0), col, kit.hex_lin("#322E29"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.86)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.22)
    nrm = nb.bump(nb.noise(co, 11.0, 2.0), 0.06, 0.005)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    mats["curb"] = m_curb

    # 3. Weathered warm off-white lane paint (#CBC4B2) & tactical ochre guide (#B89B52)
    m_wht, nb, bsdf = kit.new_material(f"{prefix}_LaneWhite")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 8.0, 2.0), 0.3, 0.7), kit.hex_lin("#B9B29F"), kit.hex_lin("#D4CDBD"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.82)
    mats["paint_white"] = m_wht

    m_och, nb, bsdf = kit.new_material(f"{prefix}_TacticalOchre")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 8.0, 2.0), 0.3, 0.7), kit.hex_lin("#A68A45"), kit.hex_lin("#C4A55A"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.78)
    mats["paint_ochre"] = m_och

    # 4. Steel deck metals (frame, recessed plate, brass lugs)
    m_st_fr, nb, bsdf = kit.new_material(f"{prefix}_SteelFrame")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 4.5, 2.0), 0.30, 0.70), kit.hex_lin("#48515C"), kit.hex_lin("#5E6977"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.28)
    col = nb.mix(edge, col, kit.hex_lin("#8F9BA8"), "SCREEN")
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.46)
    kit.bsdf_set(bsdf, "Metallic", 0.52)
    mats["steel_frame"] = m_st_fr

    m_st_dk, nb, bsdf = kit.new_material(f"{prefix}_SteelDark")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 6.0, 2.0), 0.30, 0.70), kit.hex_lin("#353C46"), kit.hex_lin("#454E5A"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.52)
    kit.bsdf_set(bsdf, "Metallic", 0.48)
    mats["steel_dark"] = m_st_dk

    m_brass, nb, bsdf = kit.new_material(f"{prefix}_BrassLug")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#B5893A"))
    kit.bsdf_set(bsdf, "Roughness", 0.38)
    kit.bsdf_set(bsdf, "Metallic", 0.68)
    mats["brass"] = m_brass

    # 5. Lounge tile: cedar timber + travertine patio flagstones + limestone curb
    m_wood, nb, bsdf = kit.new_material(f"{prefix}_CedarPlank")
    co = nb.coord("Object")
    grain = nb.noise(nb.vmath("MULTIPLY", co, (2.2, 16.0, 1.0)), 3.2, 2.0)
    col = nb.mix(nb.mr(grain, 0.28, 0.72), kit.hex_lin("#886646"), kit.hex_lin("#A6825E"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.74)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.24)
    nrm = nb.bump(grain, 0.08, 0.005)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    mats["cedar"] = m_wood

    m_trav, nb, bsdf = kit.new_material(f"{prefix}_Travertine")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 5.2, 2.0), 0.30, 0.70), kit.hex_lin("#B4A895"), kit.hex_lin("#C8BFAE"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.20)
    col = nb.mix(edge, col, kit.hex_lin("#DFD7C8"), "SCREEN")
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.80)
    mats["travertine"] = m_trav

    # 6. Hazard mat: gunmetal frame + hazard ochre + ribbed dark rubber pad
    m_haz_y, nb, bsdf = kit.new_material(f"{prefix}_HazardOchre")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 9.0, 2.0), 0.3, 0.7), kit.hex_lin("#BE8E22"), kit.hex_lin("#DBA832"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.62)
    mats["hazard_ochre"] = m_haz_y

    m_rub, nb, bsdf = kit.new_material(f"{prefix}_RubberPad")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 12.0, 2.0), 0.3, 0.7), kit.hex_lin("#242930"), kit.hex_lin("#303640"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.88)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.16)
    mats["rubber_pad"] = m_rub

    m_char, nb, bsdf = kit.new_material(f"{prefix}_DarkStripe")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#1F2329"))
    kit.bsdf_set(bsdf, "Roughness", 0.76)
    mats["dark_stripe"] = m_char

    return mats


def _shadow_rect(x0, x1, y0, y1):
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    sx, sy = (x1 - x0), (y1 - y0)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(cx, cy, 0.0))
    pl = bpy.context.active_object
    pl.scale = (sx, sy, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    pl.is_shadow_catcher = True
    return pl


def build_asphalt_tile(conn_mask, mats):
    """1x1 neighbor-aware curbed asphalt tile (N=1:+Y, E=2:+X, S=4:-Y, W=8:-X)."""
    has_n = bool(conn_mask & 1)
    has_e = bool(conn_mask & 2)
    has_s = bool(conn_mask & 4)
    has_w = bool(conn_mask & 8)

    pad = 0.012
    inset = 0.488
    x0 = -(0.5 + pad) if has_w else -inset
    x1 = (0.5 + pad) if has_e else inset
    y0 = -(0.5 + pad) if has_s else -inset
    y1 = (0.5 + pad) if has_n else inset

    # Trim shadow catcher on connected sides so adjacent tiles never double-darken
    _shadow_rect(
        -0.48 if has_w else -0.545,
         0.48 if has_e else  0.545,
        -0.48 if has_s else -0.545,
         0.48 if has_n else  0.545,
    )

    z_top = 0.026
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    kit.box("AsphaltSlab", (x1 - x0, y1 - y0, z_top), (cx, cy, z_top * 0.5), mat=mats["asphalt"], bevel=0.002, segs=1)

    # Segmented precast concrete curbs strictly along exposed sides
    curb_w = 0.058
    curb_h = 0.036
    curb_zc = curb_h * 0.5

    def add_curb_strip(axis, fixed_pos, t_start, t_end, segs=3):
        span = t_end - t_start
        if span <= 0.05:
            return
        sub_len = span / segs
        for k in range(segs):
            tc = t_start + (k + 0.5) * sub_len
            blen = sub_len - 0.008
            if axis == "X":
                kit.box(f"Curb_{axis}_{fixed_pos:.2f}_{k}", (blen, curb_w, curb_h), (tc, fixed_pos, curb_zc), mat=mats["curb"], bevel=0.007, segs=2)
            else:
                kit.box(f"Curb_{axis}_{fixed_pos:.2f}_{k}", (curb_w, blen, curb_h), (fixed_pos, tc, curb_zc), mat=mats["curb"], bevel=0.007, segs=2)

    if not has_n:
        xa = -(inset - curb_w) if not has_w else -0.500
        xb = (inset - curb_w) if not has_e else 0.500
        add_curb_strip("X", inset - curb_w * 0.5, xa, xb, 3)
    if not has_s:
        xa = -(inset - curb_w) if not has_w else -0.500
        xb = (inset - curb_w) if not has_e else 0.500
        add_curb_strip("X", -(inset - curb_w * 0.5), xa, xb, 3)
    if not has_e:
        ya = -(inset - curb_w) if not has_s else -0.500
        yb = (inset - curb_w) if not has_n else 0.500
        add_curb_strip("Y", inset - curb_w * 0.5, ya, yb, 3)
    if not has_w:
        ya = -(inset - curb_w) if not has_s else -0.500
        yb = (inset - curb_w) if not has_n else 0.500
        add_curb_strip("Y", -(inset - curb_w * 0.5), ya, yb, 3)

    # Corner curb cap stones wherever two exposed sides meet
    for sx, cx_ok in ((1.0, not has_e), (-1.0, not has_w)):
        for sy, cy_ok in ((1.0, not has_n), (-1.0, not has_s)):
            if cx_ok and cy_ok:
                kit.box(f"CurbCorner_{sx:.0f}_{sy:.0f}", (curb_w, curb_w, curb_h), (sx * (inset - curb_w * 0.5), sy * (inset - curb_w * 0.5), curb_zc), mat=mats["curb"], bevel=0.007, segs=2)

    # Tactical lane markings flush at z_top + 0.0012
    mz = z_top + 0.0012
    mh = 0.003
    if conn_mask == 10:  # E + W straight
        for dx in (-0.19, 0.19):
            kit.box(f"DashEW_{dx:.2f}", (0.22, 0.036, mh), (dx, 0.0, mz), mat=mats["paint_white"], bevel=0.001, segs=1)
    elif conn_mask == 5:  # N + S straight
        for dy in (-0.19, 0.19):
            kit.box(f"DashNS_{dy:.2f}", (0.036, 0.22, mh), (0.0, dy, mz), mat=mats["paint_white"], bevel=0.001, segs=1)
    elif conn_mask in (3, 6, 12, 9):  # L-corners: N+E=3, E+S=6, S+W=12, W+N=9
        sx = 1.0 if (conn_mask & 2) else -1.0
        sy = 1.0 if (conn_mask & 1) else -1.0
        kit.box("CornerMarkX", (0.14, 0.028, mh), (sx * 0.12, 0.0, mz), mat=mats["paint_ochre"], bevel=0.001, segs=1)
        kit.box("CornerMarkY", (0.028, 0.14, mh), (0.0, sy * 0.12, mz), mat=mats["paint_ochre"], bevel=0.001, segs=1)
    elif conn_mask in (1, 2, 4, 8):  # Dead-end stop-bar tick on connected approach
        if has_e:
            kit.box("StopE", (0.034, 0.34, mh), (0.24, 0.0, mz), mat=mats["paint_white"], bevel=0.001, segs=1)
        elif has_w:
            kit.box("StopW", (0.034, 0.34, mh), (-0.24, 0.0, mz), mat=mats["paint_white"], bevel=0.001, segs=1)
        elif has_n:
            kit.box("StopN", (0.34, 0.034, mh), (0.0, 0.24, mz), mat=mats["paint_white"], bevel=0.001, segs=1)
        elif has_s:
            kit.box("StopS", (0.34, 0.034, mh), (0.0, -0.24, mz), mat=mats["paint_white"], bevel=0.001, segs=1)
    elif conn_mask == 0:  # Single helipad/pad corner ticks
        for sx in (-0.24, 0.24):
            for sy in (-0.24, 0.24):
                kit.box(f"PadTick_{sx:.2f}_{sy:.2f}", (0.08, 0.024, mh), (sx, sy, mz), mat=mats["paint_ochre"], bevel=0.001, segs=1)
    else:
        # T-junction / 4-way plaza: subtle crosshair junction center marker
        kit.box("JuncH", (0.18, 0.026, mh), (0.0, 0.0, mz), mat=mats["paint_white"], bevel=0.001, segs=1)
        kit.box("JuncV", (0.026, 0.18, mh), (0.0, 0.0, mz), mat=mats["paint_white"], bevel=0.001, segs=1)


def build_steel_deck_tile(mats):
    """Heavy industrial bolted checker steel deck over precast concrete sub-base."""
    _shadow_rect(-0.545, 0.545, -0.545, 0.545)
    kit.box("SteelSubBase", (0.97, 0.97, 0.020), (0.0, 0.0, 0.010), mat=mats["curb"], bevel=0.006, segs=2)
    kit.box("SteelFrame", (0.92, 0.92, 0.018), (0.0, 0.0, 0.029), mat=mats["steel_frame"], bevel=0.005, segs=2)

    # 2x2 recessed dark-steel deck panels w/ raised 3D tread lugs & perimeter corner bolts
    for qx in (-0.205, 0.205):
        for qy in (-0.205, 0.205):
            kit.box(f"DeckQuad_{qx:.2f}_{qy:.2f}", (0.38, 0.38, 0.006), (qx, qy, 0.039), mat=mats["steel_dark"], bevel=0.002, segs=1)
            for bx in (-0.11, 0.0, 0.11):
                for by in (-0.11, 0.0, 0.11):
                    ang = 0.785 if ((int(round(bx * 10)) + int(round(by * 10))) % 2 == 0) else -0.785
                    kit.box(f"Tread_{qx:.2f}_{qy:.2f}_{bx:.2f}_{by:.2f}", (0.052, 0.016, 0.004), (qx + bx, qy + by, 0.043), rot=(0.0, 0.0, ang), mat=mats["steel_frame"], bevel=0.001, segs=1)

    for bx in (-0.415, 0.415):
        for by in (-0.415, 0.415):
            kit.cyl(f"DeckBolt_{bx:.2f}_{by:.2f}", r=0.018, depth=0.006, loc=(bx, by, 0.040), mat=mats["steel_frame"], verts=8)

    for lx, ly in ((0.0, 0.425), (0.0, -0.425), (0.425, 0.0), (-0.425, 0.0)):
        kit.box(f"BrassLug_{lx:.2f}_{ly:.2f}", (0.055 if ly != 0 else 0.028, 0.028 if ly != 0 else 0.055, 0.008), (lx, ly, 0.040), mat=mats["brass"], bevel=0.002, segs=1)


def build_lounge_tile(mats):
    """Warm terrace deck (timber planks + travertine flagstones + chiseled limestone perimeter curb)."""
    _shadow_rect(-0.545, 0.545, -0.545, 0.545)
    kit.box("TerraceBase", (0.97, 0.97, 0.022), (0.0, 0.0, 0.011), mat=mats["curb"], bevel=0.006, segs=2)

    # Segmented limestone perimeter curb blocks around terrace edge
    cw = 0.072
    ch = 0.036
    edge = 0.485 - cw * 0.5
    for k in (-1, 0, 1):
        tc = k * 0.255
        kit.box(f"CurbN_{k}", (0.245, cw, ch), (tc,  edge, ch * 0.5), mat=mats["curb"], bevel=0.007, segs=2)
        kit.box(f"CurbS_{k}", (0.245, cw, ch), (tc, -edge, ch * 0.5), mat=mats["curb"], bevel=0.007, segs=2)
        kit.box(f"CurbE_{k}", (cw, 0.245, ch), ( edge, tc, ch * 0.5), mat=mats["curb"], bevel=0.007, segs=2)
        kit.box(f"CurbW_{k}", (cw, 0.245, ch), (-edge, tc, ch * 0.5), mat=mats["curb"], bevel=0.007, segs=2)
    for sx in (-edge, edge):
        for sy in (-edge, edge):
            kit.box(f"CurbC_{sx:.2f}_{sy:.2f}", (cw, cw, ch), (sx, sy, ch * 0.5), mat=mats["curb"], bevel=0.007, segs=2)

    # Outer travertine paver frame + warm cedar timber deck planks inside
    for qx in (-0.315, -0.105, 0.105, 0.315):
        for qy in (-0.315, 0.315):
            kit.box(f"PaverY_{qx:.2f}_{qy:.2f}", (0.195, 0.155, 0.010), (qx, qy, 0.027), mat=mats["travertine"], bevel=0.003, segs=1)
    for qx in (-0.315, 0.315):
        for qy in (-0.115, 0.115):
            kit.box(f"PaverX_{qx:.2f}_{qy:.2f}", (0.155, 0.215, 0.010), (qx, qy, 0.027), mat=mats["travertine"], bevel=0.003, segs=1)

    for pi in range(5):
        py = -0.192 + pi * 0.096
        kit.box(f"CedarPlank_{pi}", (0.44, 0.086, 0.011), (0.0, py, 0.0285), mat=mats["cedar"], bevel=0.003, segs=1)


def build_hazard_mat_tile(mats):
    """Gunmetal frame + 4 corner hazard chevron plates + ribbed non-slip tactical recoil pad."""
    _shadow_rect(-0.545, 0.545, -0.545, 0.545)
    kit.box("HazFrame", (0.97, 0.97, 0.028), (0.0, 0.0, 0.014), mat=mats["steel_dark"], bevel=0.006, segs=2)

    # 4 corner ochre hazard warning plates + diagonal dark chevron bands
    for cx in (-0.37, 0.37):
        for cy in (-0.37, 0.37):
            kit.box(f"HazPlate_{cx:.2f}_{cy:.2f}", (0.175, 0.175, 0.008), (cx, cy, 0.030), mat=mats["hazard_ochre"], bevel=0.002, segs=1)
            kit.box(f"HazDiag_{cx:.2f}_{cy:.2f}", (0.165, 0.036, 0.004), (cx, cy, 0.0345), rot=(0.0, 0.0, 0.785 if cx * cy > 0 else -0.785), mat=mats["dark_stripe"], bevel=0.001, segs=1)

    # Central recessed ribbed dark rubber pad + 4 steel anchor clamps
    kit.box("RecoilPad", (0.68, 0.68, 0.012), (0.0, 0.0, 0.030), mat=mats["rubber_pad"], bevel=0.004, segs=2)
    for ri in range(-2, 3):
        kit.box(f"PadRib_{ri}", (0.54, 0.034, 0.005), (0.0, ri * 0.115, 0.0375), mat=mats["steel_dark"], bevel=0.001, segs=1)
    for lx, ly in ((0.0, 0.425), (0.0, -0.425), (0.425, 0.0), (-0.425, 0.0)):
        kit.box(f"HazClamp_{lx:.2f}_{ly:.2f}", (0.12 if ly != 0 else 0.05, 0.05 if ly != 0 else 0.12, 0.010), (lx, ly, 0.033), mat=mats["steel_frame"], bevel=0.002, segs=1)
