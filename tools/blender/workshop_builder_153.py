"""High-detail #153 Supply Workshop Lv.1~4 procedural miniature builder.

Faithful to share/design/supply_workshop/supply_workshop_lv1..4_concept.jpg:
  - Camera: ortho 2:1 iso (+X, -Y, +Z), rotation (60, 0, 45) deg via setup_sprite_scene.
  - Dimensions: 128x128 logical px -> 512x512 native 4x WebP for uniform pad sizing across Lv.1~4.
  - Semantic color: Unpowered logistics facility -> ZERO #5EF2FF cyan; warm #FF8C1A amber glow.
"""

import math
import os
import bpy

import miniature_kit as kit
import battery_builder_153 as shared


def _build_workshop_materials():
    mats = shared.build_infra_materials("Sup")

    # Corrugated weathered slate-blue metal roof (Lv.1 open shed & Lv.2 ribs/awning)
    m, nb, bsdf = kit.new_material("Sup_GalvRust")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.5), 0.30, 0.70), kit.hex_lin("#3B5270"), kit.hex_lin("#537196"))
    rust = nb.mr(nb.noise(co, 4.2, 3.0, 0.6), 0.60, 0.78, 0.0, 0.34)
    base = nb.mix(rust, base, kit.hex_lin("#764B32"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.24)
    base = nb.mix(edge, base, kit.hex_lin("#748EB0"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.44, 0.0), base, kit.hex_lin("#1E2B3B"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.56)
    kit.bsdf_set(bsdf, "Metallic", 0.32)
    mats["galv_rust"] = m

    # Blue-grey steel container paint (Lv.2 mobile container workshop)
    m, nb, bsdf = kit.new_material("Sup_ContBlueGrey")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.4, 2.5), 0.30, 0.72), kit.hex_lin("#465668"), kit.hex_lin("#60748B"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.36)
    base = nb.mix(edge, base, kit.hex_lin("#8CA0B5"), "SCREEN")
    ao = nb.ao(0.15, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.50, 0.0), base, kit.hex_lin("#1F2730"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.54)
    kit.bsdf_set(bsdf, "Metallic", 0.32)
    mats["cont_bluegrey"] = m

    # Subtle slate-blue painted standing-seam roof & trim (Lv.2 roof cap, Lv.3 & Lv.4 gable roofs)
    m, nb, bsdf = kit.new_material("Sup_RoofSlateBlue")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.4), 0.30, 0.72), kit.hex_lin("#364D6B"), kit.hex_lin("#506F96"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.32)
    base = nb.mix(edge, base, kit.hex_lin("#7896BA"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.46, 0.0), base, kit.hex_lin("#1B2636"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.48)
    kit.bsdf_set(bsdf, "Metallic", 0.34)
    mats["roof_slate_blue"] = m

    m, nb, bsdf = kit.new_material("Sup_RoofTrimBlue")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.0), 0.32, 0.68), kit.hex_lin("#26364B"), kit.hex_lin("#384E6B"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.30)
    base = nb.mix(edge, base, kit.hex_lin("#607A9B"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.50)
    kit.bsdf_set(bsdf, "Metallic", 0.38)
    mats["roof_trim_blue"] = m

    return mats


def _add_rolling_shutter(name, face, pos_xyz, w, h, mats, light=True):
    """Corrugated dark rolling shutter door with yellow-black hazard header + warm bulkhead lamp."""
    px, py, z0 = pos_xyz
    zc = z0 + h * 0.5
    n_slats = 7
    if face == "-Y":
        kit.box(f"{name}_Frame", (w + 0.036, 0.030, h + 0.022), (px, py - 0.008, zc + 0.008), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box(f"{name}_Door", (w, 0.016, h), (px, py - 0.014, zc), mat=mats["steel_grey"], bevel=0.002, segs=1)
        for si in range(1, n_slats):
            sz = z0 + (h * si) / n_slats
            kit.box(f"{name}_Slat_{si}", (w - 0.008, 0.022, 0.010), (px, py - 0.016, sz), mat=mats["dark_steel"], bevel=0.001, segs=1)
        kit.box(f"{name}_Haz", (w + 0.040, 0.026, 0.032), (px, py - 0.014, z0 + h + 0.026), mat=mats["hazard_stripes"], bevel=0.003, segs=1)
        if light:
            kit.box(f"{name}_LampWrap", (0.072, 0.024, 0.034), (px, py - 0.018, z0 + h + 0.068), mat=mats["dark_steel"], bevel=0.004, segs=1)
            kit.box(f"{name}_LampGlow", (0.052, 0.018, 0.022), (px, py - 0.024, z0 + h + 0.068), mat=mats["amber"], bevel=0.002, segs=1)
            shared.add_point_light(f"{name}_Pt", (px, py - 0.08, z0 + h + 0.04), color=(1.0, 0.64, 0.20), energy=0.35, radius=0.05)
    else:  # "+X"
        kit.box(f"{name}_Frame", (0.030, w + 0.036, h + 0.022), (px + 0.008, py, zc + 0.008), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box(f"{name}_Door", (0.016, w, h), (px + 0.014, py, zc), mat=mats["steel_grey"], bevel=0.002, segs=1)
        for si in range(1, n_slats):
            sz = z0 + (h * si) / n_slats
            kit.box(f"{name}_Slat_{si}", (0.022, w - 0.008, 0.010), (px + 0.016, py, sz), mat=mats["dark_steel"], bevel=0.001, segs=1)
        kit.box(f"{name}_Haz", (0.026, w + 0.040, 0.032), (px + 0.014, py, z0 + h + 0.026), mat=mats["hazard_stripes"], bevel=0.003, segs=1)
        if light:
            kit.box(f"{name}_LampWrap", (0.024, 0.072, 0.034), (px + 0.018, py, z0 + h + 0.068), mat=mats["dark_steel"], bevel=0.004, segs=1)
            kit.box(f"{name}_LampGlow", (0.018, 0.052, 0.022), (px + 0.024, py, z0 + h + 0.068), mat=mats["amber"], bevel=0.002, segs=1)
            shared.add_point_light(f"{name}_Pt", (px + 0.08, py, z0 + h + 0.04), color=(1.0, 0.64, 0.20), energy=0.35, radius=0.05)


def _add_pallet_with_crates(name, base_xyz, mats, boxes=3, drums=0):
    px, py, z0 = base_xyz
    kit.box(f"{name}_Pal", (0.21, 0.17, 0.024), (px, py, z0 + 0.012), mat=mats["wood"], bevel=0.003, segs=1)
    top_z = z0 + 0.024
    if boxes >= 1:
        shared.add_ammo_crate(f"{name}_B1", (0.078, 0.062, 0.054), (px - 0.042, py - 0.028, top_z + 0.027), mats["olive_metal"], mats["dark_steel"])
    if boxes >= 2:
        shared.add_ammo_crate(f"{name}_B2", (0.078, 0.062, 0.054), (px + 0.045, py + 0.024, top_z + 0.027), mats["olive_metal"], mats["dark_steel"])
    if boxes >= 3:
        shared.add_ammo_crate(f"{name}_B3", (0.074, 0.058, 0.050), (px - 0.028, py + 0.005, top_z + 0.078), mats["olive_metal"], mats["dark_steel"])
    for di in range(drums):
        shared.add_steel_drum(f"{name}_Dr_{di}", (px + 0.035 + di * 0.052, py - 0.035, top_z), 0.026, 0.068, mats["olive_metal"], mats["dark_steel"])


def _add_turbine_vent(name, loc_xyz, mats):
    """Spherical ribbed rooftop rotary turbine ventilator on square base curb."""
    x, y, z0 = loc_xyz
    kit.box(f"{name}_Base", (0.10, 0.10, 0.048), (x, y, z0 + 0.024), mat=mats["steel_grey"], bevel=0.004, segs=1)
    kit.cyl(f"{name}_Neck", r=0.040, depth=0.034, loc=(x, y, z0 + 0.060), mat=mats["dark_steel"], verts=14)
    kit.cyl(f"{name}_Rotor", r=0.062, r2=0.044, depth=0.072, loc=(x, y, z0 + 0.108), mat=mats["light_metal"], verts=12, smooth=False)
    kit.cyl(f"{name}_Cap", r=0.048, r2=0.012, depth=0.018, loc=(x, y, z0 + 0.150), mat=mats["dark_steel"], verts=12)


def render_workshop_level_detailed(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 128, 128, 64, 100
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=128)
    mats = _build_workshop_materials()

    if lv == 1:
        pad_z = shared.add_foundation_pad(0.94, 0.068, mats, lv=1, stencil="01", stencil_pos=(-0.035, -0.405, 0.070))

        # Open-front timber shed on rear-left (-X, +Y) leaving -Y open & +X exterior storage zone
        sx0, sx1 = -0.34, 0.14
        sy0, sy1 = -0.18, 0.34
        cx_s, cy_s = (sx0 + sx1) * 0.5, (sy0 + sy1) * 0.5
        h_front, h_back = 0.44, 0.34

        # 4 heavy timber corner posts
        for px, py, ph in ((sx0, sy0, h_front), (sx1, sy0, h_front), (sx0, sy1, h_back), (sx1, sy1, h_back)):
            kit.box(f"WoodPost_{px:.2f}_{py:.2f}", (0.048, 0.048, ph), (px, py, pad_z + ph * 0.5), mat=mats["wood"], bevel=0.005, segs=1)
        # Plank back wall (+Y) & right wall (+X) with exterior X/Z timber braces
        kit.box("ShedWallBack", (sx1 - sx0, 0.028, h_back), (cx_s, sy1, pad_z + h_back * 0.5), mat=mats["wood"], bevel=0.004, segs=1)
        kit.box("ShedWallRight", (0.028, sy1 - sy0, (h_front + h_back) * 0.5), (sx1, cy_s, pad_z + (h_front + h_back) * 0.25), mat=mats["wood"], bevel=0.004, segs=1)
        kit.box("ShedBraceH", (0.036, sy1 - sy0, 0.034), (sx1 + 0.010, cy_s, pad_z + h_back * 0.52), mat=mats["wood"], bevel=0.003, segs=1)
        kit.box("ShedBraceDiag", (0.034, (sy1 - sy0) * 1.10, 0.030), (sx1 + 0.010, cy_s, pad_z + h_back * 0.52), rot=(0.56, 0.0, 0.0), mat=mats["wood"], bevel=0.003, segs=1)

        # Sloped corrugated galvanized iron roof tilting down toward +Y (rear) & slightly overhanging -Y
        roof_tilt = math.atan2(h_front - h_back, sy1 - sy0)
        roof_z = pad_z + (h_front + h_back) * 0.5 + 0.024
        kit.box("ShedRoofBeam", (sx1 - sx0 + 0.14, sy1 - sy0 + 0.14, 0.028), (cx_s, cy_s, roof_z - 0.014), rot=(-roof_tilt, 0.0, 0.0), mat=mats["wood"], bevel=0.004, segs=1)
        kit.box("ShedRoofIron", (sx1 - sx0 + 0.18, sy1 - sy0 + 0.18, 0.016), (cx_s, cy_s, roof_z + 0.006), rot=(-roof_tilt, 0.0, 0.0), mat=mats["galv_rust"], bevel=0.003, segs=1)
        for ri in range(8):
            rx = (sx0 - 0.07) + ((sx1 - sx0 + 0.14) * ri) / 7.0
            kit.box(f"RoofCorr_{ri}", (0.022, sy1 - sy0 + 0.18, 0.014), (rx, cy_s, roof_z + 0.016), rot=(-roof_tilt, 0.0, 0.0), mat=mats["galv_rust"], bevel=0.002, segs=1)

        # Interior workbench + iron bench vise + back wall tool silhouettes + warm caged pendant light
        kit.box("BenchTop", (0.28, 0.14, 0.024), (cx_s - 0.02, cy_s - 0.02, pad_z + 0.155), mat=mats["wood"], bevel=0.004, segs=1)
        for lx in (cx_s - 0.13, cx_s + 0.09):
            kit.box(f"BenchLeg_{lx:.2f}", (0.030, 0.11, 0.145), (lx, cy_s - 0.02, pad_z + 0.072), mat=mats["wood"], bevel=0.002, segs=1)
        kit.box("BenchVise", (0.048, 0.046, 0.048), (cx_s + 0.05, cy_s - 0.06, pad_z + 0.185), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("ToolRack", (0.26, 0.020, 0.018), (cx_s - 0.02, sy1 - 0.022, pad_z + 0.245), mat=mats["wood"], bevel=0.002, segs=1)
        for ti, tx in enumerate((cx_s - 0.11, cx_s - 0.06, cx_s - 0.01, cx_s + 0.04)):
            kit.box(f"Tool_{ti}", (0.014, 0.012, 0.068), (tx, sy1 - 0.028, pad_z + 0.215), mat=mats["steel_grey"], bevel=0.002, segs=1)
        kit.cyl("PendantCord", r=0.006, depth=0.105, loc=(cx_s - 0.01, cy_s - 0.05, pad_z + 0.32), mat=mats["dark_steel"], verts=8)
        kit.cyl("PendantBulb", r=0.028, depth=0.054, loc=(cx_s - 0.01, cy_s - 0.05, pad_z + 0.255), mat=mats["amber"], verts=12)
        shared.add_point_light("ShedWarmPt", (cx_s - 0.01, cy_s - 0.06, pad_z + 0.245), color=(1.0, 0.62, 0.18), energy=1.10, radius=0.06)

        # +X Exterior pallet with ammo crates, steel pipes bundle, and weathered 200L drum
        _add_pallet_with_crates("Sup1Pal", (0.29, -0.18, pad_z), mats, boxes=3, drums=0)
        for pi in range(3):
            for pj in range(2 - (pi % 2)):
                kit.cyl(f"PipeSt_{pi}_{pj}", r=0.014, depth=0.16, loc=(0.27 + (pj - 0.5) * 0.028, 0.04, pad_z + 0.018 + pi * 0.024), rot=(math.pi * 0.5, 0.0, 0.35), mat=mats["steel_grey"], verts=10)
        shared.add_steel_drum("Sup1Drum", (0.31, 0.26, pad_z), 0.072, 0.18, mats["olive_metal"], mats["dark_steel"])
        key = "supply_workshop"

    elif lv == 2:
        pad_z = shared.add_foundation_pad(0.94, 0.068, mats, lv=2, stencil="02", stencil_pos=(-0.035, -0.405, 0.070))

        cx, cy = -0.04, 0.03
        sx, sy, sz = 0.68, 0.64, 0.36
        shared.add_corrugated_container("Sup2Cont", (cx, cy), pad_z, (sx, sy, sz), mats["cont_bluegrey"], mats["steel_grey"])

        # -Y steel door (with bottom hazard strip) + upper louver vent
        fy = cy - sy * 0.5
        shared.add_door_assembly("Sup2Door", "-Y", (cx - 0.09, fy, pad_z), 0.175, 0.255, mats["dark_steel"], mats["steel_grey"], None, canopy=False, step=True)
        kit.box("Sup2DoorHaz", (0.165, 0.014, 0.028), (cx - 0.09, fy - 0.020, pad_z + 0.030), mat=mats["hazard_stripes"], bevel=0.002, segs=1)
        kit.box("Sup2SideVent", (0.09, 0.018, 0.075), (cx - 0.24, fy - 0.006, pad_z + 0.24), mat=mats["dark_steel"], bevel=0.002, segs=1)

        # +X open service counter hatch, propped awning, hazard counter trim, bench vise, warm interior glow
        rx = cx + sx * 0.5
        kit.box("Sup2HatchInterior", (0.04, 0.40, 0.19), (rx - 0.01, cy - 0.02, pad_z + 0.195), mat=mats["amber"], bevel=0.002, segs=1)
        kit.box("Sup2Counter", (0.055, 0.42, 0.026), (rx + 0.018, cy - 0.02, pad_z + 0.115), mat=mats["wood"], bevel=0.003, segs=1)
        kit.box("Sup2CounterHaz", (0.020, 0.42, 0.028), (rx + 0.038, cy - 0.02, pad_z + 0.115), mat=mats["hazard_stripes"], bevel=0.002, segs=1)
        kit.box("Sup2Vise", (0.036, 0.038, 0.042), (rx + 0.024, cy - 0.16, pad_z + 0.145), mat=mats["dark_steel"], bevel=0.003, segs=1)
        kit.box("Sup2Awning", (0.175, 0.44, 0.016), (rx + 0.082, cy - 0.02, pad_z + 0.305), rot=(0.0, 0.32, 0.0), mat=mats["galv_rust"], bevel=0.003, segs=1)
        kit.box("Sup2RoofSheet", (sx - 0.036, sy - 0.036, 0.008), (cx, cy, pad_z + sz + 0.002), mat=mats["roof_slate_blue"], bevel=0.002, segs=1)
        for o in bpy.data.objects:
            if o.name.startswith("Sup2Cont_RoofRib_") and o.data and len(o.data.materials) > 0:
                o.data.materials[0] = mats["galv_rust"]
        shared.add_point_light("Sup2HatchPt", (rx + 0.08, cy - 0.02, pad_z + 0.20), color=(1.0, 0.62, 0.18), energy=0.65, radius=0.05)
        _add_pallet_with_crates("Sup2Pal", (rx + 0.12, cy - 0.18, pad_z), mats, boxes=2, drums=2)

        # Rooftop pivoting yellow-black hazard jib crane + capped chimney + khaki gear box
        roof_z = pad_z + sz + 0.010
        kit.box("CraneBase", (0.11, 0.11, 0.026), (cx - 0.16, cy + 0.16, roof_z + 0.013), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("CraneMast", (0.055, 0.055, 0.25), (cx - 0.16, cy + 0.16, roof_z + 0.145), mat=mats["steel_grey"], bevel=0.005, segs=1)
        kit.box("CraneJib", (0.28, 0.048, 0.044), (cx - 0.04, cy + 0.16, roof_z + 0.265), rot=(0.0, -0.18, 0.0), mat=mats["hazard_stripes"], bevel=0.004, segs=1)
        kit.cyl("CranePiston", r=0.014, depth=0.17, loc=(cx - 0.10, cy + 0.16, roof_z + 0.175), rot=(0.0, 0.58, 0.0), mat=mats["light_metal"], verts=10)
        kit.cyl("CraneChain", r=0.006, depth=0.145, loc=(cx + 0.085, cy + 0.16, roof_z + 0.210), mat=mats["dark_steel"], verts=8)
        kit.box("CraneHookBlock", (0.028, 0.024, 0.036), (cx + 0.085, cy + 0.16, roof_z + 0.132), mat=mats["caution_yellow"], bevel=0.004, segs=1)
        shared.add_capped_chimney("Sup2Chim", (cx + 0.14, cy + 0.20, roof_z), 0.19, 0.022, mats)
        shared.add_ammo_crate("Sup2RoofCase", (0.13, 0.15, 0.078), (cx + 0.17, cy - 0.06, roof_z + 0.039), mats["khaki_tan"], mats["dark_steel"])
        key = "supply_workshop_lv2"

    elif lv == 3:
        pad_z = shared.add_foundation_pad(0.96, 0.070, mats, lv=3, stencil="03", stencil_pos=(-0.035, -0.415, 0.072))

        cx, cy = -0.05, 0.02
        sx, sy, wall_h, pitch_h = 0.68, 0.68, 0.36, 0.20
        kit.box("Sup3Wainscot", (sx + 0.012, sy + 0.012, 0.09), (cx, cy, pad_z + 0.045), mat=mats["concrete_pad"], bevel=0.006, segs=1)
        kit.box("Sup3Hull", (sx, sy, wall_h - 0.07), (cx, cy, pad_z + 0.09 + (wall_h - 0.07) * 0.5), mat=mats["olive_metal"], bevel=0.010, segs=2)
        eave_z = pad_z + wall_h
        shared.add_gable_triangle_fill("Sup3GableF", (cx, cy), eave_z, sx - 0.02, pitch_h, cy - sy * 0.5 + 0.012, mats["olive_metal"])
        shared.add_gable_triangle_fill("Sup3GableB", (cx, cy), eave_z, sx - 0.02, pitch_h, cy + sy * 0.5 - 0.012, mats["olive_metal"])
        shared.add_gable_roof("Sup3Roof", (cx, cy), eave_z, sx, sy, pitch_h, 0.045, mats["roof_slate_blue"], mats["roof_trim_blue"])

        # -Y rolling shutter + projecting I-beam hoist rail under gable peak
        _add_rolling_shutter("Sup3Shutter", "-Y", (cx, cy - sy * 0.5, pad_z), 0.34, 0.255, mats, light=True)
        kit.box("Sup3HoistBeam", (0.048, 0.22, 0.064), (cx - 0.02, cy - sy * 0.5 - 0.075, eave_z + 0.05), mat=mats["steel_grey"], bevel=0.004, segs=1)

        # +X 6-pane warm clerestory window strip + exterior crates pallet & 2 steel drums
        shared.add_mullioned_window("Sup3SideWin", "+X", (cx + sx * 0.5, cy, pad_z + 0.245), 0.48, 0.11, 6, 1, mats["dark_steel"], mats["amber"], energy=0.22)
        _add_pallet_with_crates("Sup3Pal", (0.37, -0.06, pad_z), mats, boxes=3, drums=0)
        shared.add_steel_drum("Sup3DrumA", (0.37, 0.18, pad_z), 0.060, 0.16, mats["steel_grey"], mats["dark_steel"])
        shared.add_steel_drum("Sup3DrumB", (0.37, 0.31, pad_z), 0.060, 0.16, mats["steel_grey"], mats["dark_steel"])

        # Roof louvered skylights + chimney
        for sx_l in (-0.13, 0.13):
            for sy_l in (-0.14, 0.14):
                kit.box(f"Sup3Vent_{sx_l:.2f}_{sy_l:.2f}", (0.10, 0.10, 0.026), (cx + sx_l, cy + sy_l, eave_z + pitch_h * 0.58), rot=(0.0, 0.45 if sx_l > 0 else -0.45, 0.0), mat=mats["dark_steel"], bevel=0.003, segs=1)
        shared.add_capped_chimney("Sup3Chim", (cx + 0.13, cy + 0.24, eave_z + pitch_h * 0.54), 0.22, 0.024, mats)
        key = "supply_workshop_lv3"

    else:  # lv == 4
        pad_z = shared.add_foundation_pad(0.98, 0.072, mats, lv=4, stencil="04", stencil_pos=(-0.055, -0.425, 0.074))

        cx, cy = -0.06, -0.02
        sx, sy = 0.64, 0.64
        h1, belt_h, h2, pitch_h = 0.34, 0.055, 0.32, 0.19
        z_f2 = pad_z + h1 + belt_h
        eave_z = z_f2 + h2

        kit.box("Sup4F1", (sx, sy, h1), (cx, cy, pad_z + h1 * 0.5), mat=mats["olive_metal"], bevel=0.010, segs=2)
        kit.box("Sup4Belt", (sx + 0.022, sy + 0.022, belt_h), (cx, cy, pad_z + h1 + belt_h * 0.5), mat=mats["dark_steel"], bevel=0.005, segs=1)
        kit.box("Sup4F2", (sx, sy, h2), (cx, cy, z_f2 + h2 * 0.5), mat=mats["olive_metal"], bevel=0.010, segs=2)
        for px_s in (-1.0, 1.0):
            for py_s in (-1.0, 1.0):
                kit.box(f"Sup4Col_{int(px_s)}_{int(py_s)}", (0.042, 0.042, h1 + belt_h + h2), (cx + px_s * (sx * 0.5 - 0.004), cy + py_s * (sy * 0.5 - 0.004), pad_z + (h1 + belt_h + h2) * 0.5), mat=mats["dark_steel"], bevel=0.004, segs=1)

        shared.add_gable_triangle_fill("Sup4GableF", (cx, cy), eave_z, sx - 0.02, pitch_h, cy - sy * 0.5 + 0.012, mats["olive_metal"])
        shared.add_gable_triangle_fill("Sup4GableB", (cx, cy), eave_z, sx - 0.02, pitch_h, cy + sy * 0.5 - 0.012, mats["olive_metal"])
        shared.add_gable_roof("Sup4Roof", (cx, cy), eave_z, sx, sy, pitch_h, 0.045, mats["roof_slate_blue"], mats["roof_trim_blue"])

        # -Y twin 1F rolling shutters + 2F multi-pane ribbon window
        fy = cy - sy * 0.5
        _add_rolling_shutter("Sup4ShutL", "-Y", (cx - 0.16, fy, pad_z), 0.22, 0.23, mats, light=True)
        _add_rolling_shutter("Sup4ShutR", "-Y", (cx + 0.15, fy, pad_z), 0.22, 0.23, mats, light=True)
        shared.add_mullioned_window("Sup4WinF2", "-Y", (cx, fy, z_f2 + 0.165), 0.48, 0.15, 7, 2, mats["dark_steel"], mats["amber"], energy=0.24)
        _add_pallet_with_crates("Sup4PalF", (cx - 0.16, fy - 0.11, pad_z), mats, boxes=3, drums=0)

        # +X 1F wide shutter + pallets/drums, 2F clerestory window + projecting crane truss boom & pulley
        rx = cx + sx * 0.5
        _add_rolling_shutter("Sup4ShutS", "+X", (rx, cy + 0.02, pad_z), 0.32, 0.24, mats, light=True)
        shared.add_mullioned_window("Sup4SideWinF2", "+X", (rx, cy - 0.10, z_f2 + 0.195), 0.34, 0.105, 5, 2, mats["dark_steel"], mats["amber"], energy=0.22)
        _add_pallet_with_crates("Sup4PalS1", (rx + 0.12, cy - 0.18, pad_z), mats, boxes=2, drums=2)
        _add_pallet_with_crates("Sup4PalS2", (rx + 0.12, cy + 0.20, pad_z), mats, boxes=0, drums=3)

        # 2F side loading hatch with protruding steel crane beam, cable & hook
        kit.box("Sup4CraneBay", (0.028, 0.13, 0.14), (rx + 0.008, cy + 0.17, z_f2 + 0.10), mat=mats["dark_steel"], bevel=0.003, segs=1)
        kit.box("Sup4CraneBoom", (0.30, 0.038, 0.038), (rx + 0.14, cy + 0.17, z_f2 + 0.115), mat=mats["steel_grey"], bevel=0.003, segs=1)
        kit.cyl("Sup4CraneCable", r=0.0055, depth=0.21, loc=(rx + 0.26, cy + 0.17, z_f2 + 0.010), mat=mats["dark_steel"], verts=8)
        kit.box("Sup4CraneHook", (0.026, 0.026, 0.036), (rx + 0.26, cy + 0.17, z_f2 - 0.095), mat=mats["dark_steel"], bevel=0.004, segs=1)

        # Rooftop twin rotary turbine vents + twin chimneys
        _add_turbine_vent("Sup4TurbA", (cx - 0.13, cy - 0.09, eave_z + pitch_h * 0.56), mats)
        _add_turbine_vent("Sup4TurbB", (cx - 0.13, cy + 0.12, eave_z + pitch_h * 0.56), mats)
        shared.add_capped_chimney("Sup4ChimA", (cx + 0.12, cy + 0.14, eave_z + pitch_h * 0.52), 0.21, 0.021, mats)
        shared.add_capped_chimney("Sup4ChimB", (cx + 0.12, cy + 0.23, eave_z + pitch_h * 0.52), 0.20, 0.021, mats)
        key = "supply_workshop_lv4"

    add_shadow_catcher_fn(size=2.6)
    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
