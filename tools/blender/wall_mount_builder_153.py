"""High-detail #153 Wall-Mountable Units (168 sprites) builder.

Faithful to the 24 wall-mounted concept arts:
  share/design/{rifle_bunker,shotgun_post,vulcan_turret,led_floodlight}/*_on_{hesco,concrete}_concept.jpg

Generates:
  - rifle_bunker   Lv.1~3 x {hesco, conc} x 8 dirs (d0..d7) = 48 sprites (0 cyan px)
  - shotgun_post   Lv.1~3 x {hesco, conc} x 8 dirs (d0..d7) = 48 sprites (0 cyan px)
  - vulcan_turret  Lv.1~3 x {hesco, conc} x 8 dirs (d0..d7) = 48 sprites (#5EF2FF cyan > 20 px)
  - led_floodlight Lv.1~3 x {hesco, conc} x 4 dirs (d0..d3) = 24 sprites (#5EF2FF cyan > 20 px)

Exact runtime calibration:
  - Canvas: 136x168 logical px (544x672 native 4x WebP), camera origin_y=120 -> ground (0,0,0) at (68,120).
  - Manifest originY = 120 - baseZ:
      * hesco (baseZ=15.2): originX=68, originY=104.8 (deck at z=0.456 BU cleanly caps HESCO center)
      * conc  (baseZ=25.4): originX=68, originY=94.6  (deck at z=0.568 BU cleanly caps Lv3_CCap)
  - Camera-only holdout pier + strictly 4-corner cantilevered knee braces (|x|,|y| >= 0.215) so
    downward struts never overlap N/E/S/W wall arms (wall_m0..15 / wall_lv3_m0..15).
"""

import math
import os
import bpy

import miniature_kit as kit
import battery_builder_153 as shared
import hq_builder_153 as hq_kit
import rifle_builder_153 as combat
import vulcan_builder_153 as vulcan_kit
import wind_builder_153 as wind_kit
import support_builder_153 as support_kit
import wall_builder_153 as wall_kit


LOG_W = 136
LOG_H = 168
CAM_ORIGIN_Y = 120.0
ORIGIN_X = 68

MOUNT_META = {
    "hesco": {"base_z_px": 15.2, "z_deck": 0.456, "z_hold": 0.412, "z_foot": 0.145, "pier_w": 0.425},
    "conc":  {"base_z_px": 25.4, "z_deck": 0.568, "z_hold": 0.522, "z_foot": 0.220, "pier_w": 0.430},
}


def _p(obj, parent):
    if obj is not None:
        obj.parent = parent
    return obj


def _add_pier_holdout(mount_kind):
    """Camera-only holdout pier mask so rear struts behind wall piers clip cleanly to alpha=0."""
    mm = MOUNT_META[mount_kind]
    pw = mm["pier_w"]
    zh = mm["z_hold"]
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, zh * 0.5))
    ob = bpy.context.active_object
    ob.name = f"WallPierHoldout_{mount_kind}"
    ob.scale = (pw, pw, zh)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.is_holdout = True
    ob.visible_diffuse = False
    ob.visible_glossy = False
    ob.visible_transmission = False
    ob.visible_volume_scatter = False
    ob.visible_shadow = False
    return ob


def _add_cantilever_platform(mount_kind, style, mats):
    """Builds cantilevered corner-braced platform matching hesco / conc concept arts.
    style in ('wood_post', 'conc_corbel', 'steel_deck').
    All braces stay inside 4 corner quadrants (|x|,|y| >= 0.215) so N/E/S/W wall arms stay 100% clear.
    """
    mm = MOUNT_META[mount_kind]
    z_deck = mm["z_deck"]
    z_foot = mm["z_foot"]
    z_slab_bot = z_deck - 0.044

    # 1. Deck slab + corner bracket gussets
    if style == "wood_post":
        kit.box("MountWoodFrame", (0.73, 0.73, 0.028), (0.0, 0.0, z_slab_bot + 0.014), mat=mats["dark_steel"], bevel=0.005, segs=1)
        for pi in range(8):
            py = -0.315 + pi * 0.090
            kit.box(f"MountPlank_{pi}", (0.72, 0.082, 0.022), (0.0, py, z_deck - 0.011), mat=mats["wood"], bevel=0.003, segs=1)
        brace_mat = mats["wood"]
        plate_mat = mats["dark_steel"]
    elif style == "conc_corbel":
        kit.box("MountConcSlab", (0.72, 0.72, 0.046), (0.0, 0.0, z_deck - 0.023), mat=mats["concrete_pad"], bevel=0.010, segs=2)
        kit.box("MountConcTrim", (0.74, 0.74, 0.016), (0.0, 0.0, z_slab_bot + 0.008), mat=mats["dark_steel"], bevel=0.003, segs=1)
        brace_mat = mats["dark_steel"]
        plate_mat = mats["steel_grey"]
    else:  # steel_deck
        kit.box("MountSteelSub", (0.68, 0.68, 0.026), (0.0, 0.0, z_slab_bot + 0.013), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("MountSteelTop", (0.74, 0.74, 0.024), (0.0, 0.0, z_deck - 0.012), mat=mats["steel_grey"], bevel=0.005, segs=1)
        # Perimeter bolt studs around cantilevered steel rim
        for sx in (-1.0, 1.0):
            for u in (-0.28, -0.10, 0.10, 0.28):
                kit.cyl(f"MBoltX_{sx:.0f}_{u:.2f}", r=0.006, depth=0.010, loc=(sx * 0.365, u, z_deck - 0.004), mat=mats["dark_steel"], verts=6)
                kit.cyl(f"MBoltY_{sx:.0f}_{u:.2f}", r=0.006, depth=0.010, loc=(u, sx * 0.365, z_deck - 0.004), mat=mats["dark_steel"], verts=6)
        brace_mat = mats["dark_steel"]
        plate_mat = mats["steel_grey"]

    # 2. Four diagonal corner knee-brace struts anchored into outer corner quadrants only (|x|,|y| >= 0.22)
    z_top_strut = z_slab_bot + 0.008
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            p_top = (sx * 0.315, sy * 0.315, z_top_strut)
            p_bot = (sx * 0.220, sy * 0.220, z_foot)
            shared.add_pipe_path(f"MBrace_{sx:.0f}_{sy:.0f}", [p_top, p_bot], 0.018, brace_mat, verts=8)
            kit.box(f"MShoeTop_{sx:.0f}_{sy:.0f}", (0.056, 0.056, 0.022), (sx * 0.320, sy * 0.320, z_slab_bot + 0.005), mat=plate_mat, bevel=0.003, segs=1)
            kit.box(f"MShoeBot_{sx:.0f}_{sy:.0f}", (0.044, 0.044, 0.052), (sx * 0.222, sy * 0.222, z_foot + 0.018), mat=plate_mat, bevel=0.003, segs=1)

    return z_deck


def _add_ladder(name, cx, cy, z_top, height, mats, yaw=0.0):
    piv = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = (cx, cy, z_top - height * 0.5)
    piv.rotation_euler = (0.0, -0.22, yaw)
    for sy in (-0.068, 0.068):
        _p(kit.box(f"{name}_Rail_{sy:.2f}", (0.016, 0.016, height), (0.0, sy, 0.0), mat=mats["steel_grey"], bevel=0.002, segs=1), piv)
    for ri in range(4):
        rz = -height * 0.35 + ri * (height * 0.23)
        _p(kit.box(f"{name}_Rung_{ri}", (0.014, 0.136, 0.014), (0.0, 0.0, rz), mat=mats["steel_grey"], bevel=0.002, segs=1), piv)


def _add_mount_shadow_catchers():
    """Tight exterior ground contact shadow catchers strictly clear of wall footprint."""
    for cx, cy, sx, sy in ((0.74, 0.0, 0.36, 0.88), (0.0, 0.74, 0.88, 0.36), (0.74, 0.74, 0.36, 0.36)):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(cx, cy, 0.0))
        pl = bpy.context.active_object
        pl.scale = (sx, sy, 1.0)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        pl.is_shadow_catcher = True


# ---------------------------------------------------------------------------
# 1. Rifle Bunker on Wall (Lv.1~3 x {hesco, conc} x 8 dirs)
# ---------------------------------------------------------------------------

def _build_mounted_rifle(lv, mount_kind, z_deck, mats):
    sc = 0.85
    # Scaled container empty anchored at (0, 0, z_deck) for fixed bunker shell
    base_piv = bpy.data.objects.new("MountRifleFixed", None)
    bpy.context.scene.collection.objects.link(base_piv)
    base_piv.location = (0.0, 0.0, z_deck)
    base_piv.scale = (sc, sc, sc)

    if lv == 1:
        _add_ladder("RflMLad", -0.35, 0.15, z_deck + 0.02, 0.17, mats, yaw=0.0)
        half_w = 0.345
        for tier in range(3):
            tz = 0.020 + tier * 0.040
            for idx, u in enumerate((-0.20, 0.0, 0.20)):
                _p(shared.add_sandbag(f"MRfl1S_{tier}_{idx}", 0.19, 0.11, 0.045, (u, -half_w, tz), 0.0, mats["sandbag"], 3100 + tier * 31 + idx), base_piv)
                _p(shared.add_sandbag(f"MRfl1N_{tier}_{idx}", 0.19, 0.11, 0.045, (u, half_w, tz), 0.0, mats["sandbag"], 3200 + tier * 31 + idx), base_piv)
                _p(shared.add_sandbag(f"MRfl1W_{tier}_{idx}", 0.11, 0.19, 0.045, (-half_w, u, tz), 0.0, mats["sandbag"], 3300 + tier * 31 + idx), base_piv)
                _p(shared.add_sandbag(f"MRfl1E_{tier}_{idx}", 0.11, 0.19, 0.045, (half_w, u, tz), 0.0, mats["sandbag"], 3400 + tier * 31 + idx), base_piv)
        for sy in (-half_w, half_w):
            _p(kit.box(f"MRfl1SillX_{sy:.2f}", (0.70, 0.046, 0.024), (0.0, sy, 0.145), mat=mats["wood"], bevel=0.003, segs=1), base_piv)
        for sx in (-half_w, half_w):
            _p(kit.box(f"MRfl1SillY_{sx:.2f}", (0.046, 0.70, 0.024), (sx, 0.0, 0.145), mat=mats["wood"], bevel=0.003, segs=1), base_piv)
        p_h = 0.54
        for sx in (-half_w, half_w):
            for sy in (-half_w, half_w):
                _p(kit.box(f"MRfl1Post_{sx:.2f}_{sy:.2f}", (0.050, 0.050, p_h), (sx, sy, p_h * 0.5), mat=mats["wood"], bevel=0.004, segs=1), base_piv)
        _p(kit.cyl("MRfl1LanternW", r=0.006, depth=0.055, loc=(-0.20, -half_w + 0.045, 0.455), mat=mats["dark_steel"], verts=8), base_piv)
        _p(kit.cyl("MRfl1LanternG", r=0.025, depth=0.048, loc=(-0.20, -half_w + 0.045, 0.412), mat=mats["amber"], verts=12), base_piv)
        shared.add_point_light("MRfl1Pt", (-0.10, -0.15, z_deck + 0.30), color=(1.0, 0.65, 0.22), energy=1.10, radius=0.07)

        rx_t = 0.14
        roof_z = p_h + 0.020
        _p(kit.box("MRfl1RF", (0.78, 0.78, 0.024), (0.0, 0.0, roof_z - 0.012), rot=(rx_t, 0.0, 0.0), mat=mats["wood"], bevel=0.004, segs=1), base_piv)
        _p(kit.box("MRfl1RT", (0.84, 0.84, 0.016), (0.0, 0.0, roof_z + 0.006), rot=(rx_t, 0.0, 0.0), mat=mats["galv_rust"], bevel=0.003, segs=1), base_piv)
        for ri in range(8):
            rx = -0.35 + (0.70 * ri) / 7.0
            _p(kit.box(f"MRfl1C_{ri}", (0.024, 0.84, 0.014), (rx, 0.0, roof_z + 0.015), rot=(rx_t, 0.0, 0.0), mat=mats["galv_rust"], bevel=0.002, segs=1), base_piv)
        _p(kit.box("MRfl1Bat", (0.80, 0.044, 0.022), (0.0, 0.0, roof_z + 0.023), rot=(rx_t, 0.0, 0.0), mat=mats["wood"], bevel=0.003, segs=1), base_piv)
        for sy_r in (-0.08, 0.06):
            for bi, bx in enumerate((-0.17, 0.0, 0.17)):
                _p(shared.add_sandbag(f"MRfl1TB_{sy_r:.2f}_{bi}", 0.145, 0.10, 0.040, (bx, sy_r, roof_z + 0.036 - sy_r * rx_t), 0.10, mats["sandbag"], 3500 + bi * 7), base_piv)

        yaw_piv = bpy.data.objects.new("MRfl1YawPivot", None)
        bpy.context.scene.collection.objects.link(yaw_piv)
        yaw_piv.parent = base_piv
        yaw_piv.location = (0.0, 0.0, 0.015)
        combat.add_chibi_soldier("MRfl1SolA", yaw_piv, (0.06, 0.085, 0.0), "rifle", mats, amber_visor=False, local_yaw=0.0, scale=1.06)
        combat.add_chibi_soldier("MRfl1SolB", yaw_piv, (-0.065, -0.065, 0.0), "rifle", mats, amber_visor=False, local_yaw=-math.pi * 0.5, scale=1.06)
        return yaw_piv, (0.0, 0.0, 0.015), 0.0

    elif lv == 2:
        _p(hq_kit._chamfer_prism("MRfl2Skirt", 0.68, 0.68, 0.66, 0.66, 0.070, 0.0, 0.095, mats["olive_metal"], bevel=0.008, segs=2), base_piv)
        _p(hq_kit._chamfer_prism("MRfl2Hull", 0.66, 0.66, 0.63, 0.63, 0.145, 0.066, 0.090, mats["concrete_pad"], bevel=0.012, segs=2), base_piv)
        _p(hq_kit._chamfer_prism("MRfl2Sill", 0.655, 0.655, 0.655, 0.655, 0.016, 0.208, 0.092, mats["dark_steel"], bevel=0.004, segs=1), base_piv)
        _p(kit.box("MRfl2DoorFr", (0.19, 0.030, 0.188), (-0.02, -0.324, 0.094), mat=mats["dark_steel"], bevel=0.005, segs=1), base_piv)
        _p(kit.box("MRfl2DoorLf", (0.15, 0.020, 0.164), (-0.02, -0.332, 0.090), mat=mats["steel_grey"], bevel=0.004, segs=1), base_piv)

        _p(kit.box("MRfl2IntFl", (0.56, 0.56, 0.020), (0.0, 0.0, 0.214), mat=mats["interior_dark"], bevel=0.002, segs=1), base_piv)
        _p(kit.box("MRfl2IntCe", (0.56, 0.56, 0.020), (0.0, 0.0, 0.326), mat=mats["interior_dark"], bevel=0.002, segs=1), base_piv)
        for px, py in ((-0.258, -0.258), (0.258, -0.258), (0.258, 0.258), (-0.258, 0.258)):
            _p(kit.box(f"MRfl2Pier_{px:.2f}_{py:.2f}", (0.050, 0.050, 0.108), (px, py, 0.273), rot=(0.0, 0.0, math.pi * 0.25), mat=mats["dark_steel"], bevel=0.005, segs=1), base_piv)
        for nm, loc, sz in (
            ("MRfl2HE", (0.322, 0.0, 0.318), (0.042, 0.44, 0.018)),
            ("MRfl2HW", (-0.322, 0.0, 0.318), (0.042, 0.44, 0.018)),
            ("MRfl2HS", (0.0, -0.322, 0.318), (0.44, 0.042, 0.018)),
            ("MRfl2HN", (0.0, 0.322, 0.318), (0.44, 0.042, 0.018)),
        ):
            _p(kit.box(nm, sz, loc, mat=mats["dark_steel"], bevel=0.003, segs=1), base_piv)
        shared.add_point_light("MRfl2IntPt", (0.10, -0.10, z_deck + 0.25), color=(1.0, 0.62, 0.20), energy=1.05, radius=0.06)

        _p(hq_kit._chamfer_prism("MRfl2Upper", 0.65, 0.65, 0.60, 0.60, 0.050, 0.322, 0.090, mats["concrete_pad"], bevel=0.010, segs=2), base_piv)
        _p(hq_kit._chamfer_prism("MRfl2Roof", 0.54, 0.54, 0.54, 0.54, 0.026, 0.370, 0.080, mats["roof_metal"], bevel=0.006, segs=2), base_piv)
        _p(kit.cyl("MRfl2Vent", r=0.055, r2=0.042, depth=0.036, loc=(-0.12, -0.06, 0.414), mat=mats["steel_grey"], verts=14), base_piv)
        _p(kit.box("MRfl2Crate", (0.13, 0.085, 0.044), (0.04, 0.12, 0.418), mat=mats["olive_metal"], bevel=0.005, segs=1), base_piv)
        _p(kit.box("MRfl2Peri", (0.070, 0.062, 0.042), (0.08, -0.06, 0.414), mat=mats["dark_steel"], bevel=0.004, segs=1), base_piv)
        _p(kit.cyl("MRfl2Ant", r=0.007, depth=0.22, loc=(0.15, 0.14, 0.505), mat=mats["steel_grey"], verts=8), base_piv)

        # Twin rotating heavy MG barrels protruding out active firing slit
        yaw_piv = bpy.data.objects.new("MRfl2YawPivot", None)
        bpy.context.scene.collection.objects.link(yaw_piv)
        yaw_piv.parent = base_piv
        yaw_piv.location = (0.0, 0.0, 0.270)
        for my_o in (-0.095, 0.095):
            _p(kit.box(f"MRfl2MGBx_{my_o:.2f}", (0.14, 0.048, 0.042), (0.18, my_o, 0.0), mat=mats["gunmetal"], bevel=0.004, segs=1), yaw_piv)
            _p(kit.cyl(f"MRfl2MGBar_{my_o:.2f}", r=0.011, depth=0.24, loc=(0.35, my_o, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=10), yaw_piv)
            _p(kit.cyl(f"MRfl2MGMuz_{my_o:.2f}", r=0.014, depth=0.030, loc=(0.465, my_o, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=10), yaw_piv)
        return yaw_piv, (0.0, 0.0, 0.270), 0.125

    else:  # lv == 3
        _p(hq_kit._chamfer_prism("MRfl3Skirt", 0.70, 0.70, 0.68, 0.68, 0.062, 0.0, 0.096, mats["dark_steel"], bevel=0.008, segs=2), base_piv)
        _p(hq_kit._chamfer_prism("MRfl3Hull", 0.68, 0.68, 0.63, 0.63, 0.160, 0.058, 0.092, mats["olive_metal"], bevel=0.012, segs=2), base_piv)
        _p(hq_kit._chamfer_prism("MRfl3Sill", 0.665, 0.665, 0.665, 0.665, 0.018, 0.216, 0.094, mats["dark_steel"], bevel=0.005, segs=1), base_piv)
        _p(kit.box("MRfl3IntFl", (0.58, 0.58, 0.020), (0.0, 0.0, 0.224), mat=mats["interior_dark"], bevel=0.002, segs=1), base_piv)
        _p(kit.box("MRfl3IntCe", (0.58, 0.58, 0.020), (0.0, 0.0, 0.338), mat=mats["interior_dark"], bevel=0.002, segs=1), base_piv)
        for px, py in ((-0.265, -0.265), (0.265, -0.265), (0.265, 0.265), (-0.265, 0.265)):
            _p(kit.box(f"MRfl3Rib_{px:.2f}_{py:.2f}", (0.052, 0.052, 0.380), (px, py, 0.196), rot=(0.0, 0.0, math.atan2(py, px)), mat=mats["dark_steel"], bevel=0.005, segs=1, taper_top=(0.82, 0.82)), base_piv)
        for nm, loc, sz in (
            ("MRfl3BE", (0.328, 0.0, 0.330), (0.048, 0.45, 0.020)),
            ("MRfl3BW", (-0.328, 0.0, 0.330), (0.048, 0.45, 0.020)),
            ("MRfl3BS", (0.0, -0.328, 0.330), (0.45, 0.048, 0.020)),
            ("MRfl3BN", (0.0, 0.328, 0.330), (0.45, 0.048, 0.020)),
        ):
            _p(kit.box(nm, sz, loc, mat=mats["dark_steel"], bevel=0.004, segs=1), base_piv)
        shared.add_point_light("MRfl3IntPt", (0.10, -0.10, z_deck + 0.25), color=(1.0, 0.62, 0.20), energy=1.15, radius=0.06)

        _p(hq_kit._chamfer_prism("MRfl3Upper", 0.64, 0.64, 0.60, 0.60, 0.042, 0.334, 0.088, mats["olive_metal"], bevel=0.008, segs=2), base_piv)
        _p(hq_kit._chamfer_prism("MRfl3Roof", 0.59, 0.59, 0.59, 0.59, 0.026, 0.374, 0.082, mats["dark_steel"], bevel=0.006, segs=2), base_piv)
        _p(kit.box("MRfl3Deck", (0.48, 0.48, 0.012), (0.0, 0.0, 0.404), mat=mats["roof_metal"], bevel=0.002, segs=1), base_piv)
        _p(kit.box("MRfl3ParaW", (0.040, 0.40, 0.050), (-0.22, 0.0, 0.430), mat=mats["olive_metal"], bevel=0.004, segs=1), base_piv)
        _p(kit.box("MRfl3ParaS", (0.40, 0.040, 0.050), (0.0, -0.22, 0.430), mat=mats["olive_metal"], bevel=0.004, segs=1), base_piv)
        for si, sy in enumerate((-0.12, 0.0, 0.12)):
            _p(shared.add_sandbag(f"MRfl3Bag_{si}", 0.090, 0.118, 0.036, (0.20, sy, 0.424), 0.0, mats["sandbag"], 3800 + si * 5), base_piv)
        _p(kit.cyl("MRfl3Cupola", r=0.078, r2=0.068, depth=0.065, loc=(-0.08, -0.05, 0.440), mat=mats["olive_metal"], verts=14), base_piv)
        _p(kit.box("MRfl3CupLens", (0.048, 0.044, 0.024), (-0.02, -0.05, 0.445), mat=mats["amber"], bevel=0.002, segs=1), base_piv)
        _p(kit.box("MRfl3Spot", (0.044, 0.044, 0.042), (0.08, -0.08, 0.436), mat=mats["dark_steel"], bevel=0.004, segs=1), base_piv)
        _p(kit.cyl("MRfl3SpotAmb", r=0.018, depth=0.014, loc=(0.105, -0.08, 0.436), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["amber"], verts=10), base_piv)
        for ai, (ax, ay, ah) in enumerate(((-0.14, 0.16, 0.22), (-0.08, 0.19, 0.28))):
            _p(kit.cyl(f"MRfl3Ant_{ai}", r=0.007, depth=ah, loc=(ax, ay, 0.410 + ah * 0.5), mat=mats["steel_grey"], verts=8), base_piv)

        # Triple perforated-shroud machine-gun barrels protruding from active embrasure
        yaw_piv = bpy.data.objects.new("MRfl3YawPivot", None)
        bpy.context.scene.collection.objects.link(yaw_piv)
        yaw_piv.parent = base_piv
        yaw_piv.location = (0.0, 0.0, 0.280)
        for my_o in (-0.115, 0.0, 0.115):
            _p(kit.box(f"MRfl3MGBx_{my_o:.2f}", (0.14, 0.044, 0.044), (0.18, my_o, 0.0), mat=mats["gunmetal"], bevel=0.004, segs=1), yaw_piv)
            _p(kit.cyl(f"MRfl3MGBar_{my_o:.2f}", r=0.012, depth=0.25, loc=(0.35, my_o, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=10), yaw_piv)
            _p(kit.cyl(f"MRfl3MGShr_{my_o:.2f}", r=0.018, depth=0.12, loc=(0.31, my_o, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=10), yaw_piv)
        return yaw_piv, (0.0, 0.0, 0.280), 0.130


# ---------------------------------------------------------------------------
# 2. Shotgun Post on Wall (Lv.1~3 x {hesco, conc} x 8 dirs)
# ---------------------------------------------------------------------------

def _add_post_lamp_parented(name, base_xyz, height, mats, parent, caged=False):
    x, y, z0 = base_xyz
    _p(kit.cyl(f"{name}_Pole", r=0.014, depth=height, loc=(x, y, z0 + height * 0.5), mat=mats["steel_grey"], verts=10), parent)
    if caged:
        _p(kit.box(f"{name}_Head", (0.065, 0.070, 0.064), (x, y, z0 + height + 0.025), mat=mats["dark_steel"], bevel=0.008, segs=1), parent)
        _p(kit.cyl(f"{name}_Lens", r=0.027, depth=0.020, loc=(x + 0.030, y, z0 + height + 0.025), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["amber"], verts=12), parent)
    else:
        _p(kit.cyl(f"{name}_Bulb", r=0.025, depth=0.052, loc=(x, y, z0 + height + 0.024), mat=mats["amber"], verts=10), parent)
        _p(kit.cyl(f"{name}_Cap", r=0.031, r2=0.010, depth=0.022, loc=(x, y, z0 + height + 0.058), mat=mats["dark_steel"], verts=10), parent)


def _build_mounted_shotgun(lv, mount_kind, z_deck, mats):
    sc = 0.85
    base_piv = bpy.data.objects.new("MountShtFixed", None)
    bpy.context.scene.collection.objects.link(base_piv)
    base_piv.location = (0.0, 0.0, z_deck)
    base_piv.scale = (sc, sc, sc)

    if lv == 1:
        _add_ladder("ShtMLad", -0.35, 0.15, z_deck + 0.02, 0.17, mats, yaw=0.0)
        hw = 0.34
        for tier in range(4):
            tz = 0.020 + tier * 0.038
            for idx, u in enumerate((-0.20, 0.0, 0.20)):
                _p(shared.add_sandbag(f"MSht1N_{tier}_{idx}", 0.185, 0.105, 0.044, (u, hw, tz), 0.0, mats["sandbag"], 4100 + tier * 29 + idx), base_piv)
                if tier < 3:
                    _p(shared.add_sandbag(f"MSht1E_{tier}_{idx}", 0.105, 0.185, 0.044, (hw, u, tz), 0.0, mats["sandbag"], 4200 + tier * 29 + idx), base_piv)
            for idx, yv in enumerate((0.0, 0.20)):
                _p(shared.add_sandbag(f"MSht1W_{tier}_{idx}", 0.105, 0.185, 0.044, (-hw, yv, tz), 0.0, mats["sandbag"], 4300 + tier * 29 + idx), base_piv)
            if tier < 3:
                for idx, xv in enumerate((0.0, 0.20)):
                    _p(shared.add_sandbag(f"MSht1S_{tier}_{idx}", 0.185, 0.105, 0.044, (xv, -hw, tz), 0.0, mats["sandbag"], 4400 + tier * 29 + idx), base_piv)
        for sx, sy in ((-hw - 0.045, 0.0), (-hw - 0.045, hw), (hw, -hw - 0.045), (hw, hw), (0.0, -hw - 0.045)):
            _p(kit.box(f"MSht1Stk_{sx:.2f}_{sy:.2f}", (0.024, 0.024, 0.19), (sx, sy, 0.095), mat=mats["wood"], bevel=0.002, segs=1), base_piv)
        for pi in range(2):
            _p(kit.box(f"MSht1Plk_{pi}", (0.016, 0.35, 0.040), (hw + 0.052, 0.10, 0.045 + pi * 0.054), mat=mats["wood"], bevel=0.002, segs=1), base_piv)

        _p(shared.add_ammo_crate("MSht1Crate", (0.15, 0.13, 0.11), (-0.16, 0.06, 0.055), mats["wood"], mats["dark_steel"]), base_piv)
        _p(kit.box("MSht1Tray", (0.075, 0.064, 0.024), (-0.16, 0.06, 0.120), mat=mats["khaki_tan"], bevel=0.002, segs=1), base_piv)
        for sx in (-0.016, 0.0, 0.016):
            for sy in (-0.013, 0.013):
                _p(kit.cyl(f"MSht1Sh_{sx:.2f}_{sy:.2f}", r=0.007, depth=0.020, loc=(-0.16 + sx, 0.06 + sy, 0.136), mat=mats["shell_red"], verts=8), base_piv)

        yaw_piv = bpy.data.objects.new("MSht1YawPivot", None)
        bpy.context.scene.collection.objects.link(yaw_piv)
        yaw_piv.parent = base_piv
        yaw_piv.location = (0.04, -0.02, 0.0)
        combat.add_chibi_soldier("MSht1Breacher", yaw_piv, (0.0, 0.0, 0.0), "shotgun_pump", mats, amber_visor=False, shell_rig=True, scale=1.06)
        return yaw_piv, (0.04, -0.02, 0.0), 0.0

    elif lv == 2:
        wh = 0.215
        _p(kit.box("MSht2WallW", (0.115, 0.72, wh), (-0.31, 0.0, wh * 0.5), mat=mats["khaki_tan"], bevel=0.010, segs=2), base_piv)
        _p(kit.box("MSht2WallN", (0.72, 0.115, wh), (0.0, 0.31, wh * 0.5), mat=mats["khaki_tan"], bevel=0.010, segs=2), base_piv)
        _p(kit.box("MSht2WallE", (0.115, 0.72, wh * 0.88), (0.31, 0.0, wh * 0.44), mat=mats["olive_metal"], bevel=0.008, segs=2), base_piv)
        _p(kit.box("MSht2WallS", (0.72, 0.115, wh * 0.88), (0.0, -0.31, wh * 0.44), mat=mats["olive_metal"], bevel=0.008, segs=2), base_piv)
        _add_post_lamp_parented("MSht2Lamp", (-0.31, -0.22, wh), 0.26, mats, base_piv, caged=False)
        shared.add_point_light("MSht2LampPt", (-0.24, -0.20, z_deck + (wh + 0.28) * sc), color=(1.0, 0.65, 0.22), energy=0.65, radius=0.06)
        _p(shared.add_ammo_crate("MSht2Crate0", (0.10, 0.095, 0.048), (-0.18, 0.19, 0.024), mats["olive_metal"], mats["dark_steel"]), base_piv)
        _p(shared.add_ammo_crate("MSht2Crate1", (0.095, 0.088, 0.046), (-0.18, 0.19, 0.072), mats["khaki_tan"], mats["dark_steel"]), base_piv)

        yaw_piv = bpy.data.objects.new("MSht2YawPivot", None)
        bpy.context.scene.collection.objects.link(yaw_piv)
        yaw_piv.parent = base_piv
        yaw_piv.location = (0.0, 0.0, 0.015)
        combat.add_chibi_soldier("MSht2OpA", yaw_piv, (0.0, -0.105, 0.0), "shotgun_pump", mats, amber_visor=True, pauldrons=True, shell_rig=True, scale=0.98)
        combat.add_chibi_soldier("MSht2OpB", yaw_piv, (0.0, +0.135, 0.0), "shotgun_pump", mats, amber_visor=True, pauldrons=True, shell_rig=True, scale=0.98)
        return yaw_piv, (0.0, 0.0, 0.015), 0.0

    else:  # lv == 3
        _add_ladder("Sht3MLad", -0.35, -0.14, z_deck + 0.02, 0.17, mats, yaw=0.0)
        wh = 0.240
        _p(kit.box("MSht3WallW", (0.115, 0.72, wh * 1.15), (-0.31, 0.0, wh * 0.575), mat=mats["olive_metal"], bevel=0.010, segs=2, taper_top=(0.86, 0.96)), base_piv)
        _p(kit.box("MSht3WallN", (0.72, 0.115, wh * 1.15), (0.0, 0.31, wh * 0.575), mat=mats["olive_metal"], bevel=0.010, segs=2, taper_top=(0.96, 0.86)), base_piv)
        _p(kit.box("MSht3WallE", (0.125, 0.72, wh * 0.90), (0.31, 0.0, wh * 0.45), mat=mats["olive_metal"], bevel=0.010, segs=2), base_piv)
        _p(kit.box("MSht3WallS", (0.72, 0.125, wh * 0.90), (0.0, -0.31, wh * 0.45), mat=mats["olive_metal"], bevel=0.010, segs=2), base_piv)
        _p(kit.box("MSht3Locker", (0.115, 0.125, 0.20), (-0.17, 0.19, 0.10), mat=mats["olive_metal"], bevel=0.005, segs=1), base_piv)
        _p(shared.add_ammo_crate("MSht3Cr0", (0.095, 0.09, 0.048), (-0.04, 0.20, 0.024), mats["olive_metal"], mats["dark_steel"]), base_piv)
        _p(shared.add_ammo_crate("MSht3Cr1", (0.090, 0.085, 0.045), (-0.04, 0.20, 0.072), mats["khaki_tan"], mats["dark_steel"]), base_piv)
        _add_post_lamp_parented("MSht3Lamp", (-0.30, -0.22, wh * 1.12), 0.27, mats, base_piv, caged=True)
        shared.add_point_light("MSht3LampPt", (-0.22, -0.20, z_deck + (wh + 0.30) * sc), color=(1.0, 0.65, 0.22), energy=0.80, radius=0.06)

        yaw_piv = bpy.data.objects.new("MSht3YawPivot", None)
        bpy.context.scene.collection.objects.link(yaw_piv)
        yaw_piv.parent = base_piv
        yaw_piv.location = (0.0, 0.0, 0.015)
        combat.add_chibi_soldier("MSht3OpA", yaw_piv, (0.0, -0.105, 0.0), "shotgun_drum", mats, amber_visor=True, pauldrons=True, shell_rig=True, scale=1.00)
        combat.add_chibi_soldier("MSht3OpB", yaw_piv, (0.0, +0.135, 0.0), "shotgun_drum", mats, amber_visor=True, pauldrons=True, shell_rig=True, scale=1.00)
        return yaw_piv, (0.0, 0.0, 0.015), 0.0


# ---------------------------------------------------------------------------
# 3. Vulcan Turret on Wall (Lv.1~3 x {hesco, conc} x 8 dirs)
# ---------------------------------------------------------------------------

def _build_mounted_vulcan(lv, mount_kind, z_deck, mats):
    sc = 0.85
    base_piv = bpy.data.objects.new("MountVulFixed", None)
    bpy.context.scene.collection.objects.link(base_piv)
    base_piv.location = (0.0, 0.0, z_deck)
    base_piv.scale = (sc, sc, sc)

    # Compact wall-mount pedestal & fixed powered cyan junction relay + ammo crate
    _p(kit.box("MVulAmmo", (0.10, 0.065, 0.056), (-0.28, 0.26, 0.028), mat=mats["olive_metal"], bevel=0.005, segs=1), base_piv)
    _p(kit.box("MVulJunc", (0.095, 0.075, 0.048), (0.20, -0.30, 0.024), mat=mats["steel_grey"], bevel=0.004, segs=1), base_piv)
    _p(kit.box("MVulJCyanT", (0.065, 0.044, 0.012), (0.20, -0.30, 0.050), mat=mats["cyan"], bevel=0.002, segs=1), base_piv)
    _p(kit.box("MVulJCyanS", (0.055, 0.012, 0.020), (0.20, -0.338, 0.026), mat=mats["cyan"], bevel=0.002, segs=1), base_piv)

    yaw_piv = bpy.data.objects.new("MVulYawPivot", None)
    bpy.context.scene.collection.objects.link(yaw_piv)
    yaw_piv.parent = base_piv

    if lv == 1:
        _p(kit.cyl("MVul1Ped", r=0.31, r2=0.29, depth=0.048, loc=(0.0, 0.0, 0.024), mat=mats["blue_steel"], verts=24), base_piv)
        _p(kit.cyl("MVul1Top", r=0.265, r2=0.26, depth=0.028, loc=(0.0, 0.0, 0.060), mat=mats["dark_steel"], verts=24), base_piv)
        d_z = 0.072
        _p(kit.cyl("MVul1Deck", r=0.255, r2=0.248, depth=0.022, loc=(0.0, 0.0, d_z + 0.011), mat=mats["blue_steel"], verts=24), yaw_piv)
        for side in (-1.0, 1.0):
            _p(kit.box(f"MVul1Yoke_{side}", (0.20, 0.086, 0.305), (-0.01, side * 0.155, d_z + 0.168), mat=mats["blue_steel"], bevel=0.012, segs=2, taper_top=(0.68, 0.72)), yaw_piv)
            _p(kit.box(f"MVul1Hat_{side}", (0.088, 0.014, 0.090), (-0.01, side * 0.194, d_z + 0.220), mat=mats["steel_grey"], bevel=0.003, segs=1), yaw_piv)
        gz = d_z + 0.290
        _p(kit.box("MVul1Rec", (0.27, 0.195, 0.145), (0.02, 0.0, gz), mat=mats["blue_steel"], bevel=0.014, segs=2), yaw_piv)
        _p(kit.cyl("MVul1BufT", r=0.065, depth=0.17, loc=(-0.17, 0.042, gz + 0.038), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["ceramic_white"], verts=16), yaw_piv)
        _p(kit.cyl("MVul1BufL", r=0.042, depth=0.15, loc=(-0.18, -0.038, gz - 0.030), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=14), yaw_piv)
        _p(kit.box("MVul1RCyan", (0.020, 0.090, 0.026), (-0.265, 0.0, gz + 0.032), mat=mats["cyan"], bevel=0.002, segs=1), yaw_piv)
        _p(kit.box("MVul1Shroud", (0.23, 0.120, 0.110), (0.25, 0.0, gz), mat=mats["steel_grey"], bevel=0.015, segs=2), yaw_piv)
        _p(kit.cyl("MVul1Bar", r=0.023, depth=0.23, loc=(0.43, 0.0, gz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=14), yaw_piv)
        for ri in range(6):
            _p(kit.cyl(f"MVul1Rib_{ri}", r=0.034, depth=0.012, loc=(0.37 + ri * 0.022, 0.0, gz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=14), yaw_piv)
        _p(kit.box("MVul1Muz", (0.100, 0.088, 0.068), (0.56, 0.0, gz), mat=mats["gunmetal"], bevel=0.008, segs=2), yaw_piv)
        _p(kit.box("MVul1Opt", (0.090, 0.084, 0.090), (0.02, -0.092, gz + 0.105), mat=mats["blue_steel"], bevel=0.008, segs=1), yaw_piv)
        _p(kit.box("MVul1OptCyan", (0.022, 0.056, 0.056), (0.068, -0.092, gz + 0.107), mat=mats["cyan"], bevel=0.003, segs=1), yaw_piv)
        _p(kit.box("MVul1OptRear", (0.018, 0.046, 0.024), (-0.028, -0.092, gz + 0.110), mat=mats["cyan"], bevel=0.002, segs=1), yaw_piv)
        shared.add_point_light("MVul1GlowPt", (0.16, -0.10, z_deck + (gz + 0.10) * sc), color=(0.28, 0.94, 1.0), energy=0.80, radius=0.07)

    elif lv == 2:
        _p(kit.cyl("MVul2DrumP", r=0.33, r2=0.32, depth=0.048, loc=(0.0, 0.0, 0.024), mat=mats["dark_steel"], verts=28), base_piv)
        _p(kit.cyl("MVul2Haz", r=0.31, r2=0.295, depth=0.022, loc=(0.0, 0.0, 0.058), mat=mats["hazard_stripes"], verts=28), base_piv)
        _p(kit.cyl("MVul2DeckP", r=0.288, r2=0.28, depth=0.020, loc=(0.0, 0.0, 0.078), mat=mats["steel_grey"], verts=28), base_piv)
        d_z = 0.086
        gz = d_z + 0.165
        for side in (-1.0, 1.0):
            _p(kit.box(f"MVul2Chk_{side}", (0.26, 0.080, 0.28), (-0.02, side * 0.170, d_z + 0.145), mat=mats["ceramic_white"], bevel=0.014, segs=2, taper_top=(0.76, 0.80)), yaw_piv)
            _p(kit.cyl(f"MVul2Dr_{side}", r=0.100, depth=0.064, loc=(-0.10, side * 0.215, gz + 0.015), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["ceramic_white"], verts=20), yaw_piv)
            _p(kit.cyl(f"MVul2DrIn_{side}", r=0.064, depth=0.072, loc=(-0.10, side * 0.215, gz + 0.015), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["gunmetal"], verts=18), yaw_piv)
            _p(kit.box(f"MVul2Shd_{side}", (0.19, 0.052, 0.20), (0.14, side * 0.130, d_z + 0.130), rot=(0.0, math.radians(-14.0), side * math.radians(-10.0)), mat=mats["ceramic_white"], bevel=0.010, segs=2), yaw_piv)
        _p(kit.box("MVul2Hull", (0.32, 0.23, 0.21), (-0.02, 0.0, gz + 0.020), mat=mats["ceramic_white"], bevel=0.016, segs=2), yaw_piv)
        _p(kit.box("MVul2Bus", (0.13, 0.18, 0.14), (-0.22, 0.0, gz + 0.050), mat=mats["ceramic_white"], bevel=0.012, segs=2), yaw_piv)
        _p(kit.box("MVul2RCyan", (0.020, 0.11, 0.030), (-0.29, 0.0, gz + 0.050), mat=mats["cyan"], bevel=0.002, segs=1), yaw_piv)
        _p(kit.box("MVul2Hood", (0.13, 0.14, 0.084), (-0.01, 0.0, gz + 0.155), mat=mats["ceramic_white"], bevel=0.012, segs=2, taper_top=(0.76, 0.78)), yaw_piv)
        _p(kit.box("MVul2HoodCF", (0.024, 0.090, 0.042), (0.054, 0.0, gz + 0.155), mat=mats["cyan"], bevel=0.003, segs=1), yaw_piv)
        _p(kit.box("MVul2HoodCB", (0.020, 0.080, 0.024), (-0.078, 0.0, gz + 0.158), mat=mats["cyan"], bevel=0.002, segs=1), yaw_piv)
        _p(kit.cyl("MVul2Hub", r=0.064, r2=0.056, depth=0.095, loc=(0.16, 0.0, gz - 0.008), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=16), yaw_piv)
        for bi in range(6):
            ang = bi * (math.pi / 3.0)
            _p(kit.cyl(f"MVul2Bar_{bi}", r=0.010, depth=0.37, loc=(0.37, math.cos(ang) * 0.033, gz - 0.008 + math.sin(ang) * 0.033), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=10), yaw_piv)
        _p(kit.cyl("MVul2Muz", r=0.050, depth=0.10, loc=(0.52, 0.0, gz - 0.008), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=18), yaw_piv)
        shared.add_point_light("MVul2GlowPt", (0.15, 0.0, z_deck + (gz + 0.16) * sc), color=(0.28, 0.94, 1.0), energy=0.85, radius=0.08)

    else:  # lv == 3
        _p(kit.box("MVul3Oct", (0.62, 0.62, 0.044), (0.0, 0.0, 0.022), mat=mats["blue_steel"], bevel=0.052, segs=1), base_piv)
        _p(kit.cyl("MVul3Ring", r=0.28, r2=0.27, depth=0.040, loc=(0.0, 0.0, 0.062), mat=mats["dark_steel"], verts=28), base_piv)
        d_z = 0.080
        gz = d_z + 0.175
        for side in (-1.0, 1.0):
            _p(kit.box(f"MVul3Yk_{side}", (0.25, 0.10, 0.34), (-0.01, side * 0.180, d_z + 0.170), mat=mats["blue_steel"], bevel=0.012, segs=2, taper_top=(0.76, 0.78)), yaw_piv)
            _p(kit.box(f"MVul3Hat_{side}", (0.105, 0.014, 0.10), (-0.01, side * 0.228, d_z + 0.205), mat=mats["steel_grey"], bevel=0.003, segs=1), yaw_piv)
        _p(kit.box("MVul3CBox", (0.23, 0.25, 0.21), (-0.03, 0.0, d_z + 0.265), mat=mats["blue_steel"], bevel=0.014, segs=2), yaw_piv)
        _p(kit.cyl("MVul3Drum", r=0.078, depth=0.18, loc=(0.06, 0.0, d_z + 0.115), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=18), yaw_piv)
        _p(kit.cyl("MVul3Hub", r=0.060, depth=0.075, loc=(0.22, 0.0, gz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=16), yaw_piv)
        for bi in range(6):
            ang = bi * (math.pi / 3.0)
            _p(kit.cyl(f"MVul3Bar_{bi}", r=0.010, depth=0.36, loc=(0.40, math.cos(ang) * 0.032, gz + math.sin(ang) * 0.032), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=10), yaw_piv)
        _p(kit.cyl("MVul3Muz", r=0.050, depth=0.10, loc=(0.54, 0.0, gz), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["gunmetal"], verts=18), yaw_piv)

        rad_z0 = d_z + 0.370
        _p(kit.box("MVul3Col", (0.27, 0.27, 0.050), (-0.02, 0.0, rad_z0 + 0.020), mat=mats["steel_grey"], bevel=0.008, segs=1), yaw_piv)
        _p(kit.cyl("MVul3RadB", r=0.136, depth=0.31, loc=(-0.02, 0.0, rad_z0 + 0.195), mat=mats["ceramic_white"], verts=28), yaw_piv)
        vulcan_kit.add_hemisphere_dome("MVul3Dome", 0.136, (-0.02, 0.0, rad_z0 + 0.350), mats["ceramic_white"], parent=yaw_piv)
        _p(kit.box("MVul3RadCB", (0.018, 0.10, 0.026), (-0.160, 0.0, rad_z0 + 0.052), mat=mats["cyan"], bevel=0.002, segs=1), yaw_piv)
        _p(kit.box("MVul3FlirB", (0.11, 0.084, 0.088), (0.03, -0.170, rad_z0 + 0.270), mat=mats["steel_grey"], bevel=0.010, segs=1), yaw_piv)
        _p(kit.cyl("MVul3FlirL", r=0.036, depth=0.022, loc=(0.088, -0.170, rad_z0 + 0.272), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan"], verts=16), yaw_piv)
        _p(kit.cyl("MVul3FlirC", r=0.020, depth=0.025, loc=(0.091, -0.170, rad_z0 + 0.272), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan_core"], verts=14), yaw_piv)
        _p(kit.box("MVul3FlirR", (0.016, 0.042, 0.020), (-0.030, -0.170, rad_z0 + 0.272), mat=mats["cyan"], bevel=0.002, segs=1), yaw_piv)
        shared.add_point_light("MVul3GlowPt", (0.16, -0.14, z_deck + (rad_z0 + 0.27) * sc), color=(0.28, 0.94, 1.0), energy=0.95, radius=0.08)

    return yaw_piv, (0.0, 0.0, 0.0), 0.0


# ---------------------------------------------------------------------------
# 4. LED Floodlight on Wall (Lv.1~3 x {hesco, conc} x 4 dirs)
# ---------------------------------------------------------------------------

def _build_mounted_floodlight(lv, mount_kind, z_deck, mats):
    sc = 0.80
    whole_piv = bpy.data.objects.new("MountFldWhole", None)
    bpy.context.scene.collection.objects.link(whole_piv)
    whole_piv.location = (0.0, 0.0, z_deck)
    whole_piv.scale = (sc, sc, sc)

    pre_objs = set(bpy.data.objects)
    if lv == 1:
        mx, my = 0.03, -0.02
        _p(kit.cyl("MFld1ML", r=0.028, depth=0.31, loc=(mx, my, 0.21), mat=mats["dark_steel"], verts=12), whole_piv)
        _p(kit.cyl("MFld1MU", r=0.021, depth=0.27, loc=(mx, my, 0.42), mat=mats["steel_grey"], verts=12), whole_piv)
        for li, deg in enumerate((-35.0, 85.0, -155.0)):
            rad = math.radians(deg)
            fx, fy = mx + math.cos(rad) * 0.21, my + math.sin(rad) * 0.21
            _p(kit.box(f"MFld1Ft_{li}", (0.054, 0.054, 0.014), (fx, fy, 0.007), rot=(0.0, 0.0, rad), mat=mats["dark_steel"], bevel=0.002, segs=1), whole_piv)
            shared.add_pipe_path(f"MFld1Leg_{li}", [(mx, my, 0.34), (fx, fy, 0.014)], 0.014, mats["steel_grey"], verts=10)
        _p(kit.box("MFld1Bat", (0.14, 0.17, 0.11), (-0.19, 0.07, 0.055), mat=mats["ochre_yellow"], bevel=0.008, segs=2), whole_piv)
        _p(kit.box("MFld1BatT", (0.148, 0.178, 0.024), (-0.19, 0.07, 0.110), mat=mats["dark_steel"], bevel=0.004, segs=1), whole_piv)
        _p(kit.box("MFld1BatC", (0.050, 0.026, 0.014), (-0.19, 0.07, 0.125), mat=mats["cyan"], bevel=0.002, segs=1), whole_piv)
        support_kit._build_torus_ring("MFld1Coil", (-0.22, -0.09, 0.009), 0.088, 0.0085, 0.95, mats["dark_steel"], maj_segs=18, min_segs=8)
        support_kit._add_rect_flood_head("MFld1Head", (mx, my, 0.60), (0.11, 0.26, 0.165), math.radians(15.0), math.radians(-8.0), mats, caged=True)
        shared.add_point_light("MFld1GlowPt", (0.24, -0.06, 0.25), color=(0.35, 0.94, 1.0), energy=1.20, radius=0.08)

    elif lv == 2:
        mx, my = 0.02, 0.0
        _p(kit.cyl("MFld2Base", r=0.140, depth=0.022, loc=(mx, my, 0.011), mat=mats["dark_steel"], verts=18), whole_piv)
        for si, (z0, z1, r) in enumerate(((0.02, 0.28, 0.054), (0.28, 0.52, 0.044), (0.52, 0.74, 0.036))):
            _p(kit.cyl(f"MFld2Pole_{si}", r=r, depth=z1 - z0, loc=(mx, my, (z0 + z1) * 0.5), mat=mats["olive_metal"], verts=16), whole_piv)
            _p(kit.cyl(f"MFld2Col_{si}", r=r + 0.008, depth=0.022, loc=(mx, my, z1), mat=mats["dark_steel"], verts=16), whole_piv)
        support_kit._add_flood_cabinet("MFld2Cab", (-0.25, -0.02, 0.0), (0.14, 0.20, 0.255), mats, two_stripes=True, dual_led=False)
        shared.add_pipe_path("MFld2Pipe", [(-0.25, -0.12, 0.08), (-0.12, -0.20, 0.012), (0.04, -0.06, 0.020)], 0.010, mats["dark_steel"], verts=8)
        top_z = 0.76
        _p(kit.box("MFld2Bar", (0.044, 0.46, 0.042), (mx, my, top_z), rot=(0.0, 0.0, math.radians(-8.0)), mat=mats["steel_grey"], bevel=0.005, segs=1), whole_piv)
        for sy in (-0.145, 0.145):
            px = mx - math.sin(math.radians(-8.0)) * sy
            py = my + math.cos(math.radians(-8.0)) * sy
            support_kit._add_rect_flood_head(f"MFld2Head_{sy:.2f}", (px + 0.01, py, top_z + 0.10), (0.11, 0.20, 0.14), math.radians(15.0), math.radians(-8.0), mats, caged=False)
        shared.add_point_light("MFld2GlowPt", (0.26, -0.05, 0.34), color=(0.35, 0.94, 1.0), energy=1.25, radius=0.08)

    else:  # lv == 3
        b_hw, t_hw, th = 0.110, 0.054, 0.78
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                p0 = (sx * b_hw, sy * b_hw, 0.0)
                p1 = (sx * t_hw, sy * t_hw, th)
                _p(kit.box(f"MFld3Ft_{int(sx)}_{int(sy)}", (0.050, 0.050, 0.022), (p0[0], p0[1], 0.011), mat=mats["dark_steel"], bevel=0.003, segs=1), whole_piv)
                shared.add_pipe_path(f"MFld3Leg_{int(sx)}_{int(sy)}", [p0, p1], 0.015, mats["olive_metal"], verts=8)
        for ti in range(4):
            frac0 = ti / 4.0
            frac1 = (ti + 1) / 4.0
            z0 = frac0 * th
            z1 = frac1 * th
            hw0 = b_hw + (t_hw - b_hw) * frac0
            hw1 = b_hw + (t_hw - b_hw) * frac1
            ring = [(-hw1, -hw1, z1), (hw1, -hw1, z1), (hw1, hw1, z1), (-hw1, hw1, z1)]
            for ei in range(4):
                c0, c1 = ring[ei], ring[(ei + 1) % 4]
                shared.add_pipe_path(f"MFld3H_{ti}_{ei}", [c0, c1], 0.009, mats["olive_metal"], verts=6)
                b0 = [(-hw0, -hw0, z0), (hw0, -hw0, z0), (hw0, hw0, z0), (-hw0, hw0, z0)][ei]
                b1 = [(-hw0, -hw0, z0), (hw0, -hw0, z0), (hw0, hw0, z0), (-hw0, hw0, z0)][(ei + 1) % 4]
                shared.add_pipe_path(f"MFld3XA_{ti}_{ei}", [b0, c1], 0.006, mats["dark_steel"], verts=6)
                shared.add_pipe_path(f"MFld3XB_{ti}_{ei}", [b1, c0], 0.006, mats["dark_steel"], verts=6)
        support_kit._add_flood_cabinet("MFld3CabA", (-0.26, -0.09, 0.0), (0.145, 0.175, 0.235), mats, two_stripes=False, dual_led=True)
        support_kit._add_flood_cabinet("MFld3CabB", (-0.26, +0.11, 0.0), (0.145, 0.175, 0.235), mats, two_stripes=False, dual_led=False)
        shared.add_pipe_path("MFld3Pipe", [(-0.26, -0.175, 0.030), (-0.31, -0.22, 0.012), (-0.11, -0.22, 0.012), (-0.11, -0.11, 0.022)], 0.011, mats["dark_steel"], verts=8)

        bank_piv = bpy.data.objects.new("MFld3BankPivot", None)
        bpy.context.scene.collection.objects.link(bank_piv)
        bank_piv.parent = whole_piv
        bank_piv.location = (0.01, 0.0, 0.87)
        bank_piv.rotation_euler = (0.0, 0.0, math.radians(-8.0))
        _p(kit.box("MFld3Spine", (0.072, 0.076, 0.24), (-0.01, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.006, segs=1), bank_piv)
        for sy in (-0.125, 0.125):
            _p(kit.box(f"MFld3Arm_{sy:.2f}", (0.048, 0.12, 0.042), (0.0, sy * 0.55, 0.0), mat=mats["steel_grey"], bevel=0.004, segs=1), bank_piv)
            for sz in (-0.098, 0.098):
                hpiv = bpy.data.objects.new(f"MFld3Drum_{sy:.2f}_{sz:.2f}", None)
                bpy.context.scene.collection.objects.link(hpiv)
                hpiv.parent = bank_piv
                hpiv.location = (0.04, sy, sz)
                hpiv.rotation_euler = (0.0, math.radians(14.0), 0.0)
                _p(kit.box(f"MFld3U_{sy:.2f}_{sz:.2f}", (0.044, 0.175, 0.020), (0.0, 0.0, -0.088), mat=mats["dark_steel"], bevel=0.002, segs=1), hpiv)
                _p(kit.cyl(f"MFld3Cas_{sy:.2f}_{sz:.2f}", r=0.074, r2=0.064, depth=0.14, loc=(0.0, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=18), hpiv)
                _p(kit.cyl(f"MFld3Bez_{sy:.2f}_{sz:.2f}", r=0.080, depth=0.030, loc=(0.068, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=18), hpiv)
                _p(kit.cyl(f"MFld3LR_{sy:.2f}_{sz:.2f}", r=0.064, depth=0.014, loc=(0.080, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan"], verts=18), hpiv)
                _p(kit.cyl(f"MFld3LC_{sy:.2f}_{sz:.2f}", r=0.042, depth=0.016, loc=(0.081, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan_core"], verts=16), hpiv)
                _p(kit.box(f"MFld3Vis_{sy:.2f}_{sz:.2f}", (0.058, 0.105, 0.022), (0.096, 0.0, 0.068), mat=mats["steel_grey"], bevel=0.006, segs=1), hpiv)
                _p(kit.cyl(f"MFld3BkC_{sy:.2f}_{sz:.2f}", r=0.026, depth=0.016, loc=(-0.090, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan"], verts=14), hpiv)
        shared.add_point_light("MFld3GlowPt", (0.30, -0.05, 0.42), color=(0.35, 0.94, 1.0), energy=1.45, radius=0.09)

    for obj in list(bpy.data.objects):
        if obj not in pre_objs and obj != whole_piv and obj.parent is None:
            obj.parent = whole_piv

    return whole_piv


# ---------------------------------------------------------------------------
# Entrypoint: Render All 168 Wall-Mounted Sprites
# ---------------------------------------------------------------------------

def render_wall_mount_family(unit_id, lv, mount_kind, setup_sprite_scene_fn, out_dir, asset_rel):
    mm = MOUNT_META[mount_kind]
    origin_y = round(CAM_ORIGIN_Y - mm["base_z_px"], 2)

    setup_sprite_scene_fn(LOG_W, LOG_H, CAM_ORIGIN_Y, samples=72)
    _add_pier_holdout(mount_kind)
    _add_mount_shadow_catchers()

    if unit_id == "vulcan_turret":
        mats = vulcan_kit.build_turret_materials(f"MVul{lv}{mount_kind}")
        platform_style = "steel_deck"
    elif unit_id == "led_floodlight":
        mats = wind_kit.build_wind_materials(f"MFld{lv}{mount_kind}")
        m_c, nb_c, bsdf_c = kit.new_material(f"MFld{lv}{mount_kind}_CyanCore")
        ccol = kit.hex_lin("#A6FAFF")
        nb_c._in(bsdf_c.inputs["Base Color"], ccol)
        kit.bsdf_set(bsdf_c, "Roughness", 0.12)
        kit.bsdf_set(bsdf_c, ("Emission Color", "Emission"), ccol)
        kit.bsdf_set(bsdf_c, "Emission Strength", 5.2)
        mats["cyan_core"] = m_c
        platform_style = "steel_deck"
    else:
        mats = combat.build_combat_materials(f"MCbt{unit_id[:3]}{lv}{mount_kind}")
        if lv == 1:
            platform_style = "wood_post"
        elif unit_id == "rifle_bunker" and lv == 2 and mount_kind == "conc":
            platform_style = "conc_corbel"
        else:
            platform_style = "steel_deck"

    z_deck = _add_cantilever_platform(mount_kind, platform_style, mats)

    if unit_id == "rifle_bunker":
        yaw_piv, base_piv_loc, fwd_r = _build_mounted_rifle(lv, mount_kind, z_deck, mats)
        lv_tok = "" if lv == 1 else f"_lv{lv}"
        prefix = f"rifle{lv_tok}_{mount_kind}_d"
        n_dirs = 8
    elif unit_id == "shotgun_post":
        yaw_piv, base_piv_loc, fwd_r = _build_mounted_shotgun(lv, mount_kind, z_deck, mats)
        lv_tok = "" if lv == 1 else f"_lv{lv}"
        prefix = f"shotgun{lv_tok}_{mount_kind}_d"
        n_dirs = 8
    elif unit_id == "vulcan_turret":
        yaw_piv, base_piv_loc, fwd_r = _build_mounted_vulcan(lv, mount_kind, z_deck, mats)
        lv_tok = "" if lv == 1 else f"_lv{lv}"
        prefix = f"vulcan{lv_tok}_{mount_kind}_d"
        n_dirs = 8
    else:  # led_floodlight
        yaw_piv = _build_mounted_floodlight(lv, mount_kind, z_deck, mats)
        base_piv_loc = (0.0, 0.0, z_deck)
        fwd_r = 0.0
        lv_tok = "" if lv == 1 else f"_lv{lv}"
        prefix = f"led_floodlight{lv_tok}_{mount_kind}_d"
        n_dirs = 4

    out = {}
    step_ang = (math.pi * 0.5) if n_dirs == 4 else (math.pi * 0.25)
    for d_idx in range(n_dirs):
        ang = -d_idx * step_ang
        if fwd_r > 0.0:
            r_eff = fwd_r if (d_idx % 2 == 0) else (fwd_r + 0.025)
            yaw_piv.location = (base_piv_loc[0] + math.cos(ang) * r_eff, base_piv_loc[1] + math.sin(ang) * r_eff, base_piv_loc[2])
        yaw_piv.rotation_euler = (0.0, 0.0, ang)
        bpy.context.view_layer.update()
        key = f"{prefix}{d_idx}"
        bpy.context.scene.render.filepath = os.path.join(out_dir, f"{key}.webp")
        bpy.ops.render.render(write_still=True)
        out[key] = {"src": asset_rel + f"{key}.webp", "logW": LOG_W, "logH": LOG_H, "originX": ORIGIN_X, "originY": origin_y}
    return out


def render_all_wall_mounts(setup_sprite_scene_fn, out_dir, asset_rel):
    manifest = {}
    for unit_id in ("rifle_bunker", "shotgun_post", "vulcan_turret", "led_floodlight"):
        for lv in (1, 2, 3):
            for mount_kind in ("hesco", "conc"):
                print(f"[WallMount] Rendering {unit_id} Lv.{lv} on {mount_kind}...", flush=True)
                manifest.update(render_wall_mount_family(unit_id, lv, mount_kind, setup_sprite_scene_fn, out_dir, asset_rel))
    return manifest
