"""High-detail #153 Wind Turbine (Lv.1~3 x 4 rotor frames = 12 sprites) builder.

Faithful to share/design/wind_turbine/wind_lv1..3_concept.jpg:
  - Uniform canvas across Lv.1~3: 136x124 logical px (544x496 native 4x WebP, origin 68,94)
    so concrete pads 01..03 align consistently while showing tower height & nacelle scale progression.
  - Zero #5EF2FF cyan anywhere; safety ochre-yellow tips/tail markings, diagonal hazard stripes,
    and warm #FF8C1A amber aviation beacon + cabinet status LEDs only.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

import miniature_kit as kit
import battery_builder_153 as shared


def build_wind_materials(prefix="Wnd"):
    mats = shared.build_infra_materials(prefix)

    # Matte off-white painted turbine tower/nacelle/blade steel (#C8D0D8 .. #E7ECF0)
    m, nb, bsdf = kit.new_material(f"{prefix}_TurbineWhite")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.4, 2.0), 0.30, 0.72), kit.hex_lin("#C8D0D8"), kit.hex_lin("#E7ECF0"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.36)
    base = nb.mix(edge, base, kit.hex_lin("#F6F9FC"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.42, 0.0), base, kit.hex_lin("#545B64"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.42)
    kit.bsdf_set(bsdf, "Metallic", 0.16)
    mats["turbine_white"] = m

    # Matte safety ochre-yellow (#C7881E .. #E5A930) for blade tips & tail fin markings
    m, nb, bsdf = kit.new_material(f"{prefix}_OchreYellow")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.0), 0.30, 0.70), kit.hex_lin("#C7881E"), kit.hex_lin("#E5A930"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#F2C45A"), "SCREEN")
    ao = nb.ao(0.12, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.40, 0.0), base, kit.hex_lin("#593B0D"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.48)
    kit.bsdf_set(bsdf, "Metallic", 0.12)
    mats["ochre_yellow"] = m

    return mats


def _parent(obj, piv):
    obj.parent = piv
    return obj


def add_pad_square_plates(slab_w, slab_h, mats):
    """Foundation pad with 4 flat square bolted steel corner plates & '03' stencil for Lv.3."""
    kit.box("PadPlinth", (slab_w + 0.036, slab_w + 0.036, 0.024), (0.0, 0.0, 0.012), mat=mats["dark_steel"], bevel=0.007, segs=2)
    kit.box("PadConcrete", (slab_w, slab_w, slab_h - 0.020), (0.0, 0.0, 0.020 + (slab_h - 0.020) * 0.5), mat=mats["concrete_pad"], bevel=0.011, segs=2)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px, py = sx * 0.405, sy * 0.405
            kit.box(f"PadSqPlate_{int(sx)}_{int(sy)}", (0.115, 0.115, 0.014), (px, py, slab_h + 0.004), mat=mats["dark_steel"], bevel=0.004, segs=1)
            for bx in (-0.036, 0.036):
                for by in (-0.036, 0.036):
                    kit.cyl(f"PadSqBolt_{int(sx)}_{int(sy)}_{bx:.2f}_{by:.2f}", r=0.007, depth=0.012, loc=(px + bx, py + by, slab_h + 0.011), mat=mats["steel_grey"], verts=6, smooth=False)
    shared.add_stencil("03", "flat", (-slab_w * 0.14, -slab_w * 0.42, slab_h + 0.002), mats["stencil_white"])
    return slab_h


def add_bolted_flange(name, z, r, mats, studs=8):
    kit.cyl(f"{name}_Ring", r=r + 0.012, depth=0.018, loc=(0.0, 0.0, z), mat=mats["steel_grey"], verts=18)
    for i in range(studs):
        ang = i * (math.pi * 2.0 / studs)
        kit.cyl(
            f"{name}_Bolt_{i}",
            r=0.006,
            depth=0.024,
            loc=(math.cos(ang) * (r + 0.005), math.sin(ang) * (r + 0.005), z),
            mat=mats["dark_steel"],
            verts=6,
            smooth=False,
        )


def _swept_prism_x(name, x0, x1, z_bot0, z_top0, z_bot1, z_top1, thick, mat, bevel_amt=0.003):
    """Creates a clean vertical fin lying in XZ plane spanning x0..x1 with swept top/bottom."""
    bm = bmesh.new()
    hy = thick * 0.5
    pts = [
        (x0, -hy, z_bot0), (x1, -hy, z_bot1), (x1, -hy, z_top1), (x0, -hy, z_top0),
        (x0, +hy, z_bot0), (x1, +hy, z_bot1), (x1, +hy, z_top1), (x0, +hy, z_top0),
    ]
    vs = [bm.verts.new(p) for p in pts]
    bm.faces.new((vs[0], vs[1], vs[2], vs[3]))
    bm.faces.new((vs[7], vs[6], vs[5], vs[4]))
    bm.faces.new((vs[0], vs[4], vs[5], vs[1]))
    bm.faces.new((vs[1], vs[5], vs[6], vs[2]))
    bm.faces.new((vs[2], vs[6], vs[7], vs[3]))
    bm.faces.new((vs[3], vs[7], vs[4], vs[0]))
    if bevel_amt > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel_amt, segments=1, affect="EDGES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return kit.mesh_obj(name, bm, mat, smooth=True)


def _blade_segment_mesh(name, z0, z1, c0, c1, t0, t1, mat):
    """Tapered airfoil blade loft segment extending along local +Z."""
    bm = bmesh.new()
    # 6-point hexagonal airfoil cross-section in XY (broad chord along Y, thin thickness along X)
    def ring(z, c, t):
        hc, ht = c * 0.5, t * 0.5
        return [
            bm.verts.new((0.0, +hc, z)),
            bm.verts.new((+ht, +hc * 0.42, z)),
            bm.verts.new((+ht, -hc * 0.42, z)),
            bm.verts.new((0.0, -hc, z)),
            bm.verts.new((-ht, -hc * 0.42, z)),
            bm.verts.new((-ht, +hc * 0.42, z)),
        ]
    r0 = ring(z0, c0, t0)
    r1 = ring(z1, c1, t1)
    n = 6
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(reversed(r0))
    bm.faces.new(r1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return kit.mesh_obj(name, bm, mat, smooth=True)


def add_airfoil_blade(name, parent_arm, blade_len, chord, mats, double_tip=False):
    pitch = bpy.data.objects.new(f"{name}_Pitch", None)
    bpy.context.scene.collection.objects.link(pitch)
    pitch.parent = parent_arm
    pitch.rotation_euler = (0.0, 0.0, math.radians(16.0))

    _parent(kit.cyl(f"{name}_Cuff", r=chord * 0.30, depth=0.055, loc=(0.0, 0.0, 0.045), mat=mats["dark_steel"], verts=12), pitch)
    z_a = 0.062
    z_peak = blade_len * 0.28
    z_b = blade_len * (0.80 if double_tip else 0.83)
    c_peak = chord
    c_a = chord * 0.68
    c_b = chord * 0.52

    _parent(_blade_segment_mesh(f"{name}_Inner", z_a, z_peak, c_a, c_peak, 0.022, 0.024, mats["turbine_white"]), pitch)
    _parent(_blade_segment_mesh(f"{name}_Mid", z_peak, z_b, c_peak, c_b, 0.024, 0.017, mats["turbine_white"]), pitch)

    if not double_tip:
        _parent(_blade_segment_mesh(f"{name}_Tip", z_b, blade_len, c_b, chord * 0.28, 0.017, 0.011, mats["ochre_yellow"]), pitch)
    else:
        z_c = blade_len * 0.86
        z_d = blade_len * 0.895
        c_c = chord * 0.44
        c_d = chord * 0.40
        _parent(_blade_segment_mesh(f"{name}_TipBand", z_b, z_c, c_b, c_c, 0.017, 0.015, mats["ochre_yellow"]), pitch)
        _parent(_blade_segment_mesh(f"{name}_TipSep", z_c, z_d, c_c, c_d, 0.015, 0.014, mats["dark_steel"]), pitch)
        _parent(_blade_segment_mesh(f"{name}_TipCap", z_d, blade_len, c_d, chord * 0.26, 0.014, 0.010, mats["ochre_yellow"]), pitch)


def add_inverter_cabinet(name, loc_xyz, size_xyz, mats, two_stripes=False):
    w, d, h = size_xyz
    cx, cy, z0 = loc_xyz
    kit.box(f"{name}_Plinth", (w + 0.016, d + 0.016, 0.024), (cx, cy, z0 + 0.012), mat=mats["dark_steel"], bevel=0.004, segs=1)
    kit.box(f"{name}_Body", (w, d, h - 0.020), (cx, cy, z0 + 0.020 + (h - 0.020) * 0.5), mat=mats["light_metal"], bevel=0.008, segs=2)
    kit.box(f"{name}_Cap", (w + 0.010, d + 0.010, 0.016), (cx, cy, z0 + h + 0.006), mat=mats["steel_grey"], bevel=0.004, segs=1)

    # -Y narrow face cooling louver grille
    kit.box(f"{name}_LouverBack", (w * 0.62, 0.010, h * 0.34), (cx, cy - d * 0.5 + 0.002, z0 + h * 0.62), mat=mats["dark_steel"], bevel=0.002, segs=1)
    for li in range(5):
        lz = z0 + h * 0.49 + li * (h * 0.062)
        kit.box(f"{name}_Slat_{li}", (w * 0.58, 0.012, 0.007), (cx, cy - d * 0.5 - 0.002, lz), mat=mats["steel_grey"], bevel=0.001, segs=1)

    # +X front face recessed door, hazard stripes & amber status LED
    kit.box(f"{name}_Door", (0.010, d * 0.80, h * 0.80), (cx + w * 0.5 + 0.001, cy, z0 + h * 0.52), mat=mats["steel_grey"], bevel=0.002, segs=1)
    if two_stripes:
        kit.box(f"{name}_HazTop", (0.012, d * 0.78, h * 0.13), (cx + w * 0.5 + 0.004, cy, z0 + h * 0.58), mat=mats["hazard_stripes"], bevel=0.001, segs=1)
        kit.box(f"{name}_HazBot", (0.012, d * 0.78, h * 0.13), (cx + w * 0.5 + 0.004, cy, z0 + h * 0.24), mat=mats["hazard_stripes"], bevel=0.001, segs=1)
    else:
        kit.box(f"{name}_HazBot", (0.012, d * 0.78, h * 0.15), (cx + w * 0.5 + 0.004, cy, z0 + h * 0.22), mat=mats["hazard_stripes"], bevel=0.001, segs=1)

    # Amber status LED in upper-right (+Y side on +X face)
    kit.cyl(f"{name}_Led", r=0.009, depth=0.010, loc=(cx + w * 0.5 + 0.005, cy + d * 0.24, z0 + h * 0.82), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["amber"], verts=10)


def add_amber_beacon(name, parent_piv, local_xyz, world_approx_xyz, mats):
    lx, ly, lz = local_xyz
    _parent(kit.cyl(f"{name}_Base", r=0.025, depth=0.014, loc=(lx, ly, lz), mat=mats["dark_steel"], verts=12), parent_piv)
    _parent(kit.cyl(f"{name}_Dome", r=0.020, r2=0.015, depth=0.034, loc=(lx, ly, lz + 0.020), mat=mats["amber"], verts=12), parent_piv)
    shared.add_point_light(f"{name}_Pt", world_approx_xyz, color=(1.0, 0.65, 0.20), energy=0.65, radius=0.05)


def _add_streamlined_nacelle(name, parent_piv, length, width, height, mats):
    """Aerodynamic tapered turbine nacelle cowling centered along local X."""
    hx = length * 0.5
    front = kit.box(
        f"{name}_Front",
        (length * 0.66, width, height),
        (length * 0.12, 0.0, 0.0),
        mat=mats["turbine_white"],
        bevel=0.022,
        segs=2,
        taper_top=(0.94, 0.88),
    )
    rear = kit.box(
        f"{name}_Rear",
        (length * 0.54, width * 0.84, height * 0.82),
        (-hx * 0.44, 0.0, -height * 0.02),
        mat=mats["turbine_white"],
        bevel=0.022,
        segs=2,
        taper_top=(0.82, 0.72),
    )
    _parent(front, parent_piv)
    _parent(rear, parent_piv)


def render_wind_level_frames(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 136, 124, 68, 94
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=96)
    mats = build_wind_materials(f"Wnd{lv}")
    nac_yaw = math.radians(-7.0)

    if lv == 1:
        pad_z = shared.add_foundation_pad(0.96, 0.068, mats, lv=1, stencil="01")
        nac_z = pad_z + 0.66

        # Bolted dark steel base flange + gussets + slender dark pole + mid junction box & curved conduit
        kit.cyl("Wnd1BaseFlange", r=0.115, depth=0.018, loc=(0.0, 0.0, pad_z + 0.009), mat=mats["dark_steel"], verts=16)
        for i in range(6):
            ang = i * (math.pi * 2.0 / 6.0)
            kit.cyl(f"Wnd1BaseBolt_{i}", r=0.008, depth=0.016, loc=(math.cos(ang) * 0.092, math.sin(ang) * 0.092, pad_z + 0.018), mat=mats["steel_grey"], verts=6, smooth=False)
        kit.cyl("Wnd1BaseCollar", r=0.058, depth=0.095, loc=(0.0, 0.0, pad_z + 0.056), mat=mats["dark_steel"], verts=14)
        for i in range(4):
            ang = i * (math.pi * 0.5)
            fin = _swept_prism_x(f"Wnd1Gus_{i}", 0.050, 0.110, pad_z + 0.016, pad_z + 0.105, pad_z + 0.016, pad_z + 0.026, 0.014, mats["dark_steel"], bevel_amt=0.002)
            fin.rotation_euler = (0.0, 0.0, ang)

        kit.cyl("Wnd1Pole", r=0.042, r2=0.036, depth=0.58, loc=(0.0, 0.0, pad_z + 0.365), mat=mats["dark_steel"], verts=16)
        kit.cyl("Wnd1TopCollar", r=0.046, depth=0.045, loc=(0.0, 0.0, nac_z - 0.050), mat=mats["steel_grey"], verts=14)
        kit.box("Wnd1JBox", (0.062, 0.068, 0.084), (-0.042, -0.032, pad_z + 0.25), mat=mats["steel_grey"], bevel=0.006, segs=1)
        kit.box("Wnd1JDoor", (0.014, 0.054, 0.066), (-0.072, -0.032, pad_z + 0.25), mat=mats["dark_steel"], bevel=0.003, segs=1)
        shared.add_pipe_path("Wnd1Conduit", [(-0.042, -0.032, pad_z + 0.205), (-0.078, -0.058, pad_z + 0.135), (-0.095, -0.075, pad_z + 0.008)], 0.010, mats["dark_steel"], verts=10)

        # Boxy white nacelle + boom + ochre-yellow swept tail vane
        nac_piv = bpy.data.objects.new("Wnd1NacelleYaw", None)
        bpy.context.scene.collection.objects.link(nac_piv)
        nac_piv.location = (0.0, 0.0, nac_z)
        nac_piv.rotation_euler = (0.0, 0.0, nac_yaw)

        _parent(kit.box("Wnd1Nacelle", (0.23, 0.112, 0.112), (-0.01, 0.0, 0.0), mat=mats["turbine_white"], bevel=0.016, segs=2), nac_piv)
        _parent(kit.box("Wnd1NacCollar", (0.022, 0.104, 0.104), (0.105, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.005, segs=1), nac_piv)
        _parent(kit.box("Wnd1NacSeam", (0.010, 0.116, 0.116), (0.02, 0.0, 0.0), mat=mats["steel_grey"], bevel=0.002, segs=1), nac_piv)
        add_amber_beacon("Wnd1Bcn", nac_piv, (-0.02, 0.0, 0.062), (-0.02, 0.0, nac_z + 0.11), mats)

        _parent(kit.cyl("Wnd1Boom", r=0.013, depth=0.22, loc=(-0.225, 0.0, 0.006), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=10), nac_piv)
        _parent(kit.cyl("Wnd1Clamp", r=0.019, depth=0.024, loc=(-0.22, 0.0, 0.006), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=10), nac_piv)
        _parent(_swept_prism_x("Wnd1VaneTop", -0.34, -0.255, 0.012, 0.150, 0.012, 0.088, 0.012, mats["ochre_yellow"], bevel_amt=0.003), nac_piv)
        _parent(_swept_prism_x("Wnd1VaneBot", -0.33, -0.260, -0.068, 0.002, -0.042, 0.002, 0.012, mats["ochre_yellow"], bevel_amt=0.003), nac_piv)

        rotor_piv = bpy.data.objects.new("Wnd1Rotor", None)
        bpy.context.scene.collection.objects.link(rotor_piv)
        rotor_piv.parent = nac_piv
        rotor_piv.location = (0.125, 0.0, 0.0)
        _parent(kit.cyl("Wnd1Cone", r=0.048, r2=0.012, depth=0.090, loc=(0.042, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=16), rotor_piv)
        blade_len, chord, double_tip = 0.37, 0.054, False
        prefix = "wind_f"

    elif lv == 2:
        pad_z = shared.add_foundation_pad(0.98, 0.070, mats, lv=2, stencil="02")
        nac_z = pad_z + 0.91

        # Pedestal + 3 bolted white tapered sections
        kit.cyl("Wnd2Pedestal", r=0.135, r2=0.126, depth=0.115, loc=(0.0, 0.0, pad_z + 0.057), mat=mats["dark_steel"], verts=20)
        kit.box("Wnd2Hatch", (0.046, 0.018, 0.060), (0.068, -0.116, pad_z + 0.052), rot=(0.0, 0.0, math.radians(32.0)), mat=mats["steel_grey"], bevel=0.003, segs=1)
        secs = [(0.11, 0.37, 0.102, 0.085), (0.37, 0.63, 0.085, 0.069), (0.63, 0.88, 0.069, 0.055)]
        for idx, (z0, z1, r0, r1) in enumerate(secs):
            kit.cyl(f"Wnd2Sec_{idx}", r=r0, r2=r1, depth=z1 - z0, loc=(0.0, 0.0, pad_z + (z0 + z1) * 0.5), mat=mats["turbine_white"], verts=20)
        add_bolted_flange("Wnd2Flange0", pad_z + 0.37, 0.085, mats, studs=8)
        add_bolted_flange("Wnd2Flange1", pad_z + 0.63, 0.069, mats, studs=8)
        kit.cyl("Wnd2YawRing", r=0.064, depth=0.040, loc=(0.0, 0.0, nac_z - 0.052), mat=mats["dark_steel"], verts=16)

        # Single inverter cabinet + perimeter conduit loop
        add_inverter_cabinet("Wnd2Cab", (-0.27, -0.02, pad_z), (0.145, 0.215, 0.275), mats, two_stripes=True)
        shared.add_pipe_path("Wnd2PipeF", [(-0.27, -0.125, pad_z + 0.095), (-0.32, -0.18, pad_z + 0.05), (-0.32, -0.22, pad_z + 0.012), (0.04, -0.34, pad_z + 0.012), (0.26, -0.11, pad_z + 0.012), (0.10, -0.03, pad_z + 0.025)], 0.011, mats["dark_steel"], verts=10)
        shared.add_pipe_path("Wnd2PipeT", [(-0.10, -0.22, pad_z + 0.012), (-0.04, -0.12, pad_z + 0.028)], 0.011, mats["dark_steel"], verts=10)
        shared.add_pipe_path("Wnd2PipeR", [(-0.27, +0.085, pad_z + 0.10), (-0.27, +0.15, pad_z + 0.012), (-0.09, +0.08, pad_z + 0.025)], 0.011, mats["dark_steel"], verts=10)

        # Streamlined nacelle + side louver grille + striped tail fin
        nac_piv = bpy.data.objects.new("Wnd2NacelleYaw", None)
        bpy.context.scene.collection.objects.link(nac_piv)
        nac_piv.location = (0.0, 0.0, nac_z)
        nac_piv.rotation_euler = (0.0, 0.0, nac_yaw)

        _add_streamlined_nacelle("Wnd2Nac", nac_piv, 0.32, 0.145, 0.135, mats)
        _parent(kit.box("Wnd2VentBack", (0.115, 0.012, 0.044), (0.01, -0.072, -0.005), mat=mats["dark_steel"], bevel=0.002, segs=1), nac_piv)
        for vi in range(3):
            _parent(kit.box(f"Wnd2VentSlat_{vi}", (0.105, 0.014, 0.007), (0.01, -0.074, -0.017 + vi * 0.012), mat=mats["steel_grey"], bevel=0.001, segs=1), nac_piv)
        _parent(kit.cyl("Wnd2Collar", r=0.066, depth=0.030, loc=(0.148, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=16), nac_piv)
        add_amber_beacon("Wnd2Bcn", nac_piv, (-0.03, 0.0, 0.076), (-0.03, 0.0, nac_z + 0.12), mats)

        _parent(_swept_prism_x("Wnd2FinTop", -0.26, -0.145, 0.010, 0.175, 0.010, 0.090, 0.014, mats["turbine_white"], bevel_amt=0.003), nac_piv)
        _parent(_swept_prism_x("Wnd2FinBand", -0.258, -0.147, 0.068, 0.104, 0.042, 0.070, 0.016, mats["ochre_yellow"], bevel_amt=0.002), nac_piv)
        _parent(_swept_prism_x("Wnd2FinBot", -0.24, -0.155, -0.056, 0.006, -0.032, 0.006, 0.014, mats["turbine_white"], bevel_amt=0.003), nac_piv)

        rotor_piv = bpy.data.objects.new("Wnd2Rotor", None)
        bpy.context.scene.collection.objects.link(rotor_piv)
        rotor_piv.parent = nac_piv
        rotor_piv.location = (0.165, 0.0, 0.0)
        _parent(kit.cyl("Wnd2Cone", r=0.060, r2=0.014, depth=0.115, loc=(0.052, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=18), rotor_piv)
        blade_len, chord, double_tip = 0.45, 0.064, False
        prefix = "wind_lv2_f"

    else:  # lv == 3
        pad_z = add_pad_square_plates(1.00, 0.074, mats)
        nac_z = pad_z + 1.12

        # Heavy base drum + 4 diagonal gusset fins + 4 bolted white tapered tower sections
        kit.cyl("Wnd3Pedestal", r=0.142, r2=0.132, depth=0.135, loc=(0.0, 0.0, pad_z + 0.067), mat=mats["dark_steel"], verts=22)
        for gi, ang in enumerate((math.pi * 0.25, math.pi * 0.75, -math.pi * 0.75, -math.pi * 0.25)):
            fin = _swept_prism_x(f"Wnd3Gus_{gi}", 0.125, 0.225, pad_z + 0.002, pad_z + 0.135, pad_z + 0.002, pad_z + 0.025, 0.020, mats["dark_steel"], bevel_amt=0.003)
            fin.rotation_euler = (0.0, 0.0, ang)
        secs = [(0.13, 0.37, 0.114, 0.098), (0.37, 0.61, 0.098, 0.083), (0.61, 0.85, 0.083, 0.069), (0.85, 1.09, 0.069, 0.056)]
        for idx, (z0, z1, r0, r1) in enumerate(secs):
            kit.cyl(f"Wnd3Sec_{idx}", r=r0, r2=r1, depth=z1 - z0, loc=(0.0, 0.0, pad_z + (z0 + z1) * 0.5), mat=mats["turbine_white"], verts=22)
        add_bolted_flange("Wnd3Flange0", pad_z + 0.37, 0.098, mats, studs=10)
        add_bolted_flange("Wnd3Flange1", pad_z + 0.61, 0.083, mats, studs=10)
        add_bolted_flange("Wnd3Flange2", pad_z + 0.85, 0.069, mats, studs=8)
        kit.cyl("Wnd3YawRing", r=0.070, depth=0.044, loc=(0.0, 0.0, nac_z - 0.054), mat=mats["dark_steel"], verts=18)

        # Twin parallel inverter cabinets + bus link + heavy pad conduit
        add_inverter_cabinet("Wnd3CabA", (-0.285, -0.095, pad_z), (0.150, 0.180, 0.245), mats, two_stripes=False)
        add_inverter_cabinet("Wnd3CabB", (-0.285, +0.115, pad_z), (0.150, 0.180, 0.245), mats, two_stripes=False)
        shared.add_pipe_path("Wnd3Bus", [(-0.285, -0.005, pad_z + 0.10), (-0.285, +0.025, pad_z + 0.10)], 0.012, mats["dark_steel"], verts=10)
        shared.add_pipe_path("Wnd3Pipe", [(-0.285, -0.185, pad_z + 0.032), (-0.34, -0.24, pad_z + 0.013), (-0.08, -0.32, pad_z + 0.013), (-0.08, -0.15, pad_z + 0.025)], 0.013, mats["dark_steel"], verts=10)

        # Heavy streamlined nacelle + armored dark nose collar + radiator louvers + striped tail fin
        nac_piv = bpy.data.objects.new("Wnd3NacelleYaw", None)
        bpy.context.scene.collection.objects.link(nac_piv)
        nac_piv.location = (0.0, 0.0, nac_z)
        nac_piv.rotation_euler = (0.0, 0.0, nac_yaw)

        _add_streamlined_nacelle("Wnd3Nac", nac_piv, 0.37, 0.166, 0.154, mats)
        _parent(kit.cyl("Wnd3NoseArmor", r=0.078, r2=0.072, depth=0.058, loc=(0.165, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=18), nac_piv)
        _parent(kit.box("Wnd3VentBack", (0.135, 0.014, 0.052), (0.01, -0.082, -0.005), mat=mats["dark_steel"], bevel=0.002, segs=1), nac_piv)
        for vi in range(4):
            _parent(kit.box(f"Wnd3VentSlat_{vi}", (0.125, 0.016, 0.007), (0.01, -0.084, -0.022 + vi * 0.012), mat=mats["steel_grey"], bevel=0.001, segs=1), nac_piv)
        add_amber_beacon("Wnd3Bcn", nac_piv, (-0.04, 0.0, 0.086), (-0.04, 0.0, nac_z + 0.13), mats)

        _parent(_swept_prism_x("Wnd3FinTop", -0.30, -0.165, 0.012, 0.200, 0.012, 0.100, 0.016, mats["turbine_white"], bevel_amt=0.003), nac_piv)
        _parent(_swept_prism_x("Wnd3FinBand", -0.298, -0.167, 0.078, 0.118, 0.048, 0.080, 0.018, mats["ochre_yellow"], bevel_amt=0.002), nac_piv)
        _parent(_swept_prism_x("Wnd3FinBot", -0.275, -0.175, -0.066, 0.008, -0.038, 0.008, 0.016, mats["turbine_white"], bevel_amt=0.003), nac_piv)

        rotor_piv = bpy.data.objects.new("Wnd3Rotor", None)
        bpy.context.scene.collection.objects.link(rotor_piv)
        rotor_piv.parent = nac_piv
        rotor_piv.location = (0.205, 0.0, 0.0)
        _parent(kit.cyl("Wnd3HubCollar", r=0.076, depth=0.024, loc=(0.008, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=18), rotor_piv)
        _parent(kit.cyl("Wnd3Cone", r=0.072, r2=0.016, depth=0.135, loc=(0.070, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=20), rotor_piv)
        blade_len, chord, double_tip = 0.53, 0.074, True
        prefix = "wind_lv3_f"

    for k in range(3):
        b_arm = bpy.data.objects.new(f"Wnd{lv}_BladeArm_{k}", None)
        bpy.context.scene.collection.objects.link(b_arm)
        b_arm.parent = rotor_piv
        b_arm.rotation_euler = (k * (math.pi * 2.0 / 3.0), 0.0, 0.0)
        add_airfoil_blade(f"Wnd{lv}_Blade_{k}", b_arm, blade_len, chord, mats, double_tip=double_tip)

    add_shadow_catcher_fn(size=2.9)
    out = {}
    for f_idx in range(4):
        rotor_piv.rotation_euler = (math.radians(f_idx * 30.0), 0.0, 0.0)
        bpy.context.view_layer.update()
        key = f"{prefix}{f_idx}"
        bpy.context.scene.render.filepath = os.path.join(out_dir, f"{key}.webp")
        bpy.ops.render.render(write_still=True)
        out[key] = {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
    return out
