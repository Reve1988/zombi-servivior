"""High-detail #153 Research Lab Lv.1~4 procedural miniature builder.

Faithful to share/design/research_lab/research_lab_lv1..4_concept.jpg:
  - Camera: ortho 2:1 iso (+X, -Y, +Z), rotation (60, 0, 45) deg via setup_sprite_scene.
  - Dimensions: 128x132 logical px -> 512x528 native 4x WebP for uniform pad sizing across Lv.1~4.
  - Semantic color: Unpowered RP research lab -> ZERO #5EF2FF cyan; bio-tech violet #B972FF.
"""

import math
import os
import bpy
import bmesh

import miniature_kit as kit
import battery_builder_153 as shared


def _add_chamfered_window(name, face, pos_xyz, w, h, cols, mats):
    """Chamfered dark-steel octagonal bezel window glowing RP violet (#B972FF)."""
    px, py, pz = pos_xyz
    shared.add_mullioned_window(name, face, pos_xyz, w, h, cols, 1, mats["dark_steel"], mats["violet"], energy=0.0)
    # Corner chamfer plates
    if face == "-Y":
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                kit.box(f"{name}_Chamf_{int(sx)}_{int(sz)}", (0.024, 0.030, 0.024), (px + sx * (w * 0.5 + 0.008), py - 0.008, pz + sz * (h * 0.5 + 0.008)), rot=(0.0, math.pi * 0.25, 0.0), mat=mats["dark_steel"], bevel=0.002, segs=1)
    else:
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                kit.box(f"{name}_Chamf_{int(sy)}_{int(sz)}", (0.030, 0.024, 0.024), (px + 0.008, py + sy * (w * 0.5 + 0.008), pz + sz * (h * 0.5 + 0.008)), rot=(math.pi * 0.25, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.002, segs=1)


def _add_gas_cylinder(name, base_xyz, r, h, mats):
    x, y, z0 = base_xyz
    kit.cyl(f"{name}_Tank", r=r, depth=h * 0.80, loc=(x, y, z0 + h * 0.40), mat=mats["light_metal"], verts=14)
    kit.cyl(f"{name}_Dome", r=r, r2=r * 0.28, depth=h * 0.16, loc=(x, y, z0 + h * 0.86), mat=mats["light_metal"], verts=14)
    kit.cyl(f"{name}_Valve", r=r * 0.24, depth=h * 0.10, loc=(x, y, z0 + h * 0.96), mat=mats["dark_steel"], verts=10)


def _add_comms_mast(name, base_xyz, h, mats):
    """Multi-dipole telemetry antenna mast."""
    x, y, z0 = base_xyz
    kit.cyl(f"{name}_Base", r=0.032, depth=0.024, loc=(x, y, z0 + 0.012), mat=mats["dark_steel"], verts=12)
    kit.cyl(f"{name}_Pole", r=0.011, r2=0.005, depth=h, loc=(x, y, z0 + h * 0.5), mat=mats["steel_grey"], verts=10)
    for dt in (0.42, 0.70):
        dz = z0 + h * dt
        kit.box(f"{name}_Cross_{dt:.2f}", (0.075, 0.010, 0.010), (x, y, dz), mat=mats["dark_steel"], bevel=0.001, segs=1)
        for sx in (-0.036, 0.036):
            kit.cyl(f"{name}_Dip_{dt:.2f}_{sx:.2f}", r=0.005, depth=0.075, loc=(x + sx, y, dz), mat=mats["light_metal"], verts=8)


def _add_flat_radar(name, base_xyz, tilt_deg, mats):
    x, y, z0 = base_xyz
    kit.cyl(f"{name}_Ped", r=0.036, depth=0.055, loc=(x, y, z0 + 0.028), mat=mats["dark_steel"], verts=12)
    kit.box(f"{name}_Back", (0.145, 0.030, 0.135), (x, y, z0 + 0.095), rot=(-math.radians(tilt_deg), 0.0, 0.35), mat=mats["dark_steel"], bevel=0.006, segs=1)
    kit.box(f"{name}_Face", (0.125, 0.018, 0.115), (x - 0.006, y - 0.010, z0 + 0.095), rot=(-math.radians(tilt_deg), 0.0, 0.35), mat=mats["light_metal"], bevel=0.004, segs=1)


def _add_roof_louver_bank(name, loc_xyz, size_xyz, mats):
    x, y, z0 = loc_xyz
    sx, sy, sz = size_xyz
    kit.box(f"{name}_Box", (sx, sy, sz), (x, y, z0 + sz * 0.5), rot=(0.0, -0.18, 0.0), mat=mats["dark_steel"], bevel=0.006, segs=1)
    n_sl = 6
    for i in range(n_sl):
        tx = x - sx * 0.38 + (sx * 0.76 * i) / (n_sl - 1)
        kit.box(f"{name}_Sl_{i}", (0.014, sy - 0.04, 0.020), (tx, y, z0 + sz + 0.006), rot=(0.0, 0.25, 0.0), mat=mats["light_metal"], bevel=0.002, segs=1)


def render_lab_level_detailed(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 128, 132, 64, 104
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=128)
    mats = shared.build_infra_materials("Lab")

    if lv == 1:
        pad_z = shared.add_foundation_pad(0.94, 0.068, mats, lv=1, stencil="01", stencil_pos=(-0.035, -0.405, 0.070))

        # Off-white arched-rib bio-research tent along Y
        cx, cy, hx, hy, wall_h, arch_h = -0.02, 0.02, 0.30, 0.33, 0.16, 0.21
        bm = bmesh.new()
        def arch_ring(y):
            pts = [
                (-hx, 0.0),
                (-hx, wall_h),
                (-hx * 0.72, wall_h + arch_h * 0.65),
                (0.0, wall_h + arch_h),
                (hx * 0.72, wall_h + arch_h * 0.65),
                (hx, wall_h),
                (hx, 0.0),
            ]
            return [bm.verts.new((cx + px, cy + y, pad_z + pz)) for px, pz in pts]
        r0, r1 = arch_ring(-hy), arch_ring(hy)
        for i in range(len(r0) - 1):
            bm.faces.new([r0[i], r0[i + 1], r1[i + 1], r1[i]])
        bm.faces.new(r0)
        bm.faces.new(list(reversed(r1)))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        tent = kit.mesh_obj("Lab1TentShell", bm, mats["white_lab"], smooth=True)
        kit.add_bevel(tent, 0.010, 2)

        # 3 external curved tubular ribs + ridge pole + corner guy ropes
        for ry in (-hy + 0.02, 0.0, hy - 0.02):
            pts = [
                (cx - hx - 0.01, cy + ry, pad_z + 0.01),
                (cx - hx - 0.01, cy + ry, pad_z + wall_h),
                (cx - hx * 0.74, cy + ry, pad_z + wall_h + arch_h * 0.67),
                (cx, cy + ry, pad_z + wall_h + arch_h + 0.01),
                (cx + hx * 0.74, cy + ry, pad_z + wall_h + arch_h * 0.67),
                (cx + hx + 0.01, cy + ry, pad_z + wall_h),
                (cx + hx + 0.01, cy + ry, pad_z + 0.01),
            ]
            shared.add_pipe_path(f"Lab1Rib_{ry:.2f}", pts, 0.011, mats["steel_grey"], verts=10)

        for sx in (-1.0, 1.0):
            for sy in (-0.82, 0.82):
                shared.add_pipe_path(f"Lab1Guy_{int(sx)}_{sy:.2f}", [(cx + sx * hx, cy + sy * hy, pad_z + wall_h), (cx + sx * (hx + 0.11), cy + sy * hy, pad_z + 0.015)], 0.0055, mats["dark_steel"], verts=8)

        # -Y Airlock grey zippered door + rolled awning cylinder + violet inner seam glow
        kit.box("Lab1DoorFrame", (0.21, 0.032, 0.23), (cx, cy - hy - 0.004, pad_z + 0.115), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("Lab1DoorGrey", (0.17, 0.022, 0.21), (cx, cy - hy - 0.010, pad_z + 0.11), mat=mats["steel_grey"], bevel=0.003, segs=1)
        kit.box("Lab1ZipGlowL", (0.014, 0.012, 0.195), (cx - 0.092, cy - hy - 0.014, pad_z + 0.108), mat=mats["violet"], bevel=0.002, segs=1)
        kit.box("Lab1ZipGlowR", (0.014, 0.012, 0.195), (cx + 0.092, cy - hy - 0.014, pad_z + 0.108), mat=mats["violet"], bevel=0.002, segs=1)
        kit.cyl("Lab1DoorRoll", r=0.024, depth=0.22, loc=(cx, cy - hy - 0.018, pad_z + 0.238), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["white_lab"], verts=12)
        shared.add_point_light("Lab1DoorVioPt", (cx, cy - hy - 0.075, pad_z + 0.12), color=(0.74, 0.32, 1.0), energy=0.35, radius=0.05)

        # +X Two violet glowing windows with rolled top flaps + 2 strapped silver gas cylinders + tripod antenna
        rx = cx + hx
        for wy in (cy - 0.12, cy + 0.12):
            shared.add_mullioned_window(f"Lab1Win_{wy:.2f}", "+X", (rx, wy, pad_z + 0.12), 0.145, 0.095, 2, 1, mats["dark_steel"], mats["violet"])
            kit.cyl(f"Lab1WinRoll_{wy:.2f}", r=0.015, depth=0.155, loc=(rx + 0.014, wy, pad_z + 0.180), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["white_lab"], verts=10)
        shared.add_point_light("Lab1SideVioPt", (rx + 0.08, cy, pad_z + 0.12), color=(0.74, 0.32, 1.0), energy=0.30, radius=0.05)
        kit.box("Lab1CylRack", (0.075, 0.13, 0.026), (rx + 0.055, cy - 0.23, pad_z + 0.013), mat=mats["dark_steel"], bevel=0.003, segs=1)
        _add_gas_cylinder("Lab1CylA", (rx + 0.055, cy - 0.26, pad_z + 0.026), 0.026, 0.155, mats)
        _add_gas_cylinder("Lab1CylB", (rx + 0.055, cy - 0.20, pad_z + 0.026), 0.026, 0.155, mats)

        # Tripod telemetry antenna mast on rear-right (+X, +Y) corner of pad
        ax, ay = 0.36, 0.29
        _add_comms_mast("Lab1Ant", (ax, ay, pad_z + 0.14), 0.28, mats)
        for li in range(3):
            ang = li * (math.pi * 2.0 / 3.0)
            shared.add_pipe_path(f"Lab1TriLeg_{li}", [(ax, ay, pad_z + 0.15), (ax + math.cos(ang) * 0.065, ay + math.sin(ang) * 0.065, pad_z + 0.008)], 0.007, mats["steel_grey"], verts=8)
        key = "research_lab"

    elif lv == 2:
        pad_z = shared.add_foundation_pad(0.94, 0.068, mats, lv=2, stencil="02", stencil_pos=(-0.035, -0.405, 0.070))

        cx, cy = -0.03, 0.03
        sx, sy, sz = 0.66, 0.64, 0.36
        shared.add_corrugated_container("Lab2Cont", (cx, cy), pad_z, (sx, sy, sz), mats["white_lab"], mats["dark_steel"])

        # -Y Airlock vault door with 4-spoke circular wheel & small violet viewport
        fy = cy - sy * 0.5
        shared.add_door_assembly("Lab2Door", "-Y", (cx - 0.10, fy, pad_z), 0.18, 0.26, mats["dark_steel"], mats["steel_grey"], mats["violet"], canopy=False, step=True)
        kit.cyl("Lab2Wheel", r=0.044, depth=0.016, loc=(cx - 0.10, fy - 0.024, pad_z + 0.125), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["dark_steel"], verts=14)

        # +X Two violet windows + HVAC filtration unit with twin ribbed ducts curving into wall
        rx = cx + sx * 0.5
        shared.add_mullioned_window("Lab2WinA", "+X", (rx, cy - 0.14, pad_z + 0.22), 0.145, 0.125, 2, 1, mats["dark_steel"], mats["violet"])
        shared.add_mullioned_window("Lab2WinB", "+X", (rx, cy + 0.14, pad_z + 0.22), 0.145, 0.125, 2, 1, mats["dark_steel"], mats["violet"])
        kit.box("Lab2Hvac", (0.11, 0.14, 0.13), (rx + 0.065, cy + 0.01, pad_z + 0.072), mat=mats["light_metal"], bevel=0.008, segs=1)
        shared.add_pipe_path("Lab2DuctL", [(rx + 0.04, cy - 0.06, pad_z + 0.09), (rx + 0.06, cy - 0.13, pad_z + 0.11), (rx, cy - 0.13, pad_z + 0.11)], 0.018, mats["steel_grey"])
        shared.add_pipe_path("Lab2DuctR", [(rx + 0.04, cy + 0.08, pad_z + 0.09), (rx + 0.06, cy + 0.15, pad_z + 0.11), (rx, cy + 0.15, pad_z + 0.11)], 0.018, mats["steel_grey"])

        # Rooftop louvred skylight bank + parabolic comms dish
        roof_z = pad_z + sz + 0.010
        _add_roof_louver_bank("Lab2Louv", (cx - 0.06, cy + 0.02, roof_z), (0.24, 0.28, 0.085), mats)
        kit.cyl("Lab2DishPed", r=0.024, depth=0.055, loc=(cx + 0.17, cy + 0.14, roof_z + 0.028), mat=mats["dark_steel"], verts=10)
        kit.cyl("Lab2DishBowl", r=0.092, r2=0.018, depth=0.042, loc=(cx + 0.17, cy + 0.14, roof_z + 0.085), rot=(-0.65, 0.55, 0.0), mat=mats["light_metal"], verts=18)
        kit.cyl("Lab2DishFeed", r=0.008, depth=0.065, loc=(cx + 0.19, cy + 0.11, roof_z + 0.10), rot=(-0.65, 0.55, 0.0), mat=mats["dark_steel"], verts=8)
        key = "research_lab_lv2"

    elif lv == 3:
        pad_z = shared.add_foundation_pad(0.96, 0.070, mats, lv=3, stencil="03", stencil_pos=(-0.035, -0.415, 0.072))

        cx, cy = -0.04, 0.02
        sx, sy, wall_h, pitch_h = 0.68, 0.66, 0.35, 0.20
        kit.box("Lab3Hull", (sx, sy, wall_h), (cx, cy, pad_z + wall_h * 0.5), mat=mats["white_lab"], bevel=0.012, segs=2)
        for px_s in (-1.0, 1.0):
            for py_s in (-1.0, 1.0):
                kit.box(f"Lab3Col_{int(px_s)}_{int(py_s)}", (0.040, 0.040, wall_h), (cx + px_s * (sx * 0.5 - 0.004), cy + py_s * (sy * 0.5 - 0.004), pad_z + wall_h * 0.5), mat=mats["dark_steel"], bevel=0.004, segs=1)

        eave_z = pad_z + wall_h
        shared.add_gable_triangle_fill("Lab3GableF", (cx, cy), eave_z, sx - 0.02, pitch_h, cy - sy * 0.5 + 0.012, mats["white_lab"])
        shared.add_gable_triangle_fill("Lab3GableB", (cx, cy), eave_z, sx - 0.02, pitch_h, cy + sy * 0.5 - 0.012, mats["white_lab"])
        shared.add_gable_roof("Lab3Roof", (cx, cy), eave_z, sx, sy, pitch_h, 0.045, mats["roof_metal"], mats["dark_steel"])

        # -Y Chamfered airlock door + chamfered octagonal-bezel violet window
        fy = cy - sy * 0.5
        shared.add_door_assembly("Lab3Door", "-Y", (cx - 0.14, fy, pad_z), 0.17, 0.25, mats["dark_steel"], mats["steel_grey"], mats["violet"], canopy=False, step=True)
        _add_chamfered_window("Lab3WinF", "-Y", (cx + 0.125, fy, pad_z + 0.185), 0.195, 0.125, 1, mats)

        # +X Panoramic chamfered violet window + rack of 6 silver specimen canisters (3+3) + chiller box
        rx = cx + sx * 0.5
        _add_chamfered_window("Lab3WinS", "+X", (rx, cy - 0.02, pad_z + 0.195), 0.42, 0.14, 1, mats)
        kit.box("Lab3CanRack", (0.055, 0.34, 0.032), (rx + 0.040, cy - 0.06, pad_z + 0.042), mat=mats["dark_steel"], bevel=0.003, segs=1)
        for ci, cy_off in enumerate((-0.20, -0.145, -0.09, -0.005, 0.05, 0.105)):
            _add_gas_cylinder(f"Lab3Can_{ci}", (rx + 0.042, cy + cy_off, pad_z + 0.018), 0.022, 0.105, mats)
        kit.box("Lab3Chiller", (0.105, 0.105, 0.115), (rx + 0.058, cy + 0.22, pad_z + 0.058), mat=mats["steel_grey"], bevel=0.006, segs=1)

        # Rooftop slope louvre + single whip antenna mast
        kit.box("Lab3RoofVent", (0.10, 0.10, 0.028), (cx + 0.12, cy + 0.06, eave_z + pitch_h * 0.62), rot=(0.0, 0.45, 0.0), mat=mats["dark_steel"], bevel=0.003, segs=1)
        kit.cyl("Lab3WhipPole", r=0.009, depth=0.26, loc=(cx + 0.05, cy + 0.25, eave_z + pitch_h + 0.12), mat=mats["steel_grey"], verts=10)
        key = "research_lab_lv3"

    else:  # lv == 4
        pad_z = shared.add_foundation_pad(0.98, 0.072, mats, lv=4, stencil="04", stencil_pos=(-0.055, -0.425, 0.074))

        cx, cy = -0.04, 0.02
        sx, sy = 0.66, 0.64
        h1, belt_h, h2 = 0.34, 0.055, 0.33
        z_f2 = pad_z + h1 + belt_h
        roof_z = z_f2 + h2

        # 1F core + heavy bolted mid-story steel belt + 2F core
        kit.box("Lab4F1", (sx, sy, h1), (cx, cy, pad_z + h1 * 0.5), mat=mats["white_lab"], bevel=0.010, segs=2)
        kit.box("Lab4Belt", (sx + 0.024, sy + 0.024, belt_h), (cx, cy, pad_z + h1 + belt_h * 0.5), mat=mats["dark_steel"], bevel=0.006, segs=1)
        kit.box("Lab4F2", (sx, sy, h2), (cx, cy, z_f2 + h2 * 0.5), mat=mats["white_lab"], bevel=0.010, segs=2)
        # Heavy 4-corner vertical steel exo-frame columns + mid-joint collar blocks
        for px_s in (-1.0, 1.0):
            for py_s in (-1.0, 1.0):
                px_c = cx + px_s * (sx * 0.5 - 0.004)
                py_c = cy + py_s * (sy * 0.5 - 0.004)
                kit.box(f"Lab4Col_{int(px_s)}_{int(py_s)}", (0.056, 0.056, h1 + belt_h + h2 + 0.02), (px_c, py_c, pad_z + (h1 + belt_h + h2) * 0.5), mat=mats["dark_steel"], bevel=0.006, segs=1)
                kit.box(f"Lab4Joint_{int(px_s)}_{int(py_s)}", (0.074, 0.074, 0.070), (px_c, py_c, pad_z + h1 + belt_h * 0.5), mat=mats["steel_grey"], bevel=0.005, segs=1)

        # 2F Cantilevered forward-angled white observation bay overhanging -Y face
        fy = cy - sy * 0.5
        kit.box("Lab4Overhang", (sx - 0.04, 0.13, 0.25), (cx, fy - 0.032, z_f2 + 0.18), mat=mats["white_lab"], bevel=0.010, segs=2, taper_top=(1.02, 1.18))
        shared.add_mullioned_window("Lab4WinF2", "-Y", (cx, fy - 0.095, z_f2 + 0.18), 0.45, 0.135, 3, 1, mats["dark_steel"], mats["violet"])

        # -Y 1F split chamfered airlock door + grate step + flanking low violet windows
        shared.add_door_assembly("Lab4DoorF1", "-Y", (cx - 0.01, fy, pad_z), 0.18, 0.24, mats["dark_steel"], mats["steel_grey"], None, canopy=False, step=True)
        kit.box("Lab4DoorSeam", (0.010, 0.014, 0.20), (cx - 0.01, fy - 0.020, pad_z + 0.115), mat=mats["dark_steel"], bevel=0.001, segs=1)
        shared.add_mullioned_window("Lab4WinF1L", "-Y", (cx - 0.21, fy, pad_z + 0.14), 0.11, 0.095, 1, 1, mats["dark_steel"], mats["violet"])
        shared.add_mullioned_window("Lab4WinF1R", "-Y", (cx + 0.19, fy, pad_z + 0.14), 0.11, 0.095, 1, 1, mats["dark_steel"], mats["violet"])

        # +X 2F chamfered 3-pane violet window + vertical exhaust pipe + full-height roof ladder + 1F cryo tanks bay
        rx = cx + sx * 0.5
        _add_chamfered_window("Lab4WinS2", "+X", (rx, cy - 0.02, z_f2 + 0.18), 0.40, 0.125, 3, mats)
        # Pipe manifold entering wall at 2F base
        shared.add_pipe_path("Lab4SidePipe", [(rx + 0.035, cy - 0.18, pad_z + 0.012), (rx + 0.035, cy - 0.18, z_f2 + 0.06), (rx, cy - 0.18, z_f2 + 0.06)], 0.022, mats["steel_grey"])
        # 1F Open Cryo cylinders alcove (open +X side so 3 silver cylinders are clearly visible!)
        kit.box("Lab4CryoRoof", (0.110, 0.24, 0.032), (rx + 0.052, cy + 0.16, pad_z + 0.258), mat=mats["white_lab"], bevel=0.006, segs=1)
        kit.box("Lab4CryoCheekL", (0.105, 0.024, 0.25), (rx + 0.050, cy + 0.052, pad_z + 0.13), mat=mats["white_lab"], bevel=0.004, segs=1)
        kit.box("Lab4CryoCheekR", (0.105, 0.024, 0.25), (rx + 0.050, cy + 0.268, pad_z + 0.13), mat=mats["white_lab"], bevel=0.004, segs=1)
        kit.box("Lab4CryoBack", (0.014, 0.20, 0.24), (rx + 0.006, cy + 0.16, pad_z + 0.125), mat=mats["dark_steel"], bevel=0.002, segs=1)
        for ti in range(3):
            _add_gas_cylinder(f"Lab4Cryo_{ti}", (rx + 0.058, cy + 0.095 + ti * 0.065, pad_z + 0.012), 0.026, 0.220, mats)

        # Vertical steel ladder ascending +X wall from pad up to roof parapet
        lad_y = cy - 0.03
        lad_x = rx + 0.038
        for sy_l in (-0.035, 0.035):
            kit.cyl(f"Lab4LadRail_{sy_l:.2f}", r=0.007, depth=roof_z - pad_z + 0.12, loc=(lad_x, lad_y + sy_l, pad_z + (roof_z - pad_z + 0.10) * 0.5), mat=mats["dark_steel"], verts=8)
        for ri in range(11):
            rz = pad_z + 0.055 + ri * ((roof_z - pad_z + 0.03) / 10.0)
            kit.cyl(f"Lab4LadRung_{ri}", r=0.005, depth=0.070, loc=(lad_x, lad_y, rz), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["dark_steel"], verts=8)

        # Rooftop parapet slab + perimeter safety guardrail + flat-panel radar + vent louver + tall multi-dipole mast
        kit.box("Lab4RoofCap", (sx + 0.05, sy + 0.08, 0.036), (cx, cy - 0.02, roof_z + 0.018), mat=mats["dark_steel"], bevel=0.006, segs=1)
        kit.box("Lab4RoofDeck", (sx - 0.02, sy, 0.012), (cx, cy, roof_z + 0.038), mat=mats["roof_metal"], bevel=0.002, segs=1)
        r_top = roof_z + 0.044
        rx_h, ry_h = sx * 0.48, sy * 0.46
        for px_r in (-rx_h, 0.0, rx_h):
            for py_r in (-ry_h, ry_h):
                kit.cyl(f"Lab4RPostX_{px_r:.2f}_{py_r:.2f}", r=0.007, depth=0.105, loc=(cx + px_r, cy + py_r, r_top + 0.052), mat=mats["dark_steel"], verts=8)
        for py_r in (0.0,):
            for px_r in (-rx_h, rx_h):
                kit.cyl(f"Lab4RPostY_{px_r:.2f}", r=0.007, depth=0.105, loc=(cx + px_r, cy, r_top + 0.052), mat=mats["dark_steel"], verts=8)
        for rh in (0.055, 0.102):
            for sy_s in (-1.0, 1.0):
                kit.box(f"Lab4RailX_{rh:.2f}_{int(sy_s)}", (rx_h * 2.0, 0.011, 0.011), (cx, cy + sy_s * ry_h, r_top + rh), mat=mats["dark_steel"], bevel=0.002, segs=1)
            for sx_s in (-1.0, 1.0):
                kit.box(f"Lab4RailY_{rh:.2f}_{int(sx_s)}", (0.011, ry_h * 2.0, 0.011), (cx + sx_s * rx_h, cy, r_top + rh), mat=mats["dark_steel"], bevel=0.002, segs=1)

        _add_flat_radar("Lab4Radar", (cx - 0.06, cy - 0.12, r_top), 24.0, mats)
        _add_roof_louver_bank("Lab4RoofVent", (cx + 0.16, cy - 0.06, r_top), (0.14, 0.16, 0.036), mats)
        _add_comms_mast("Lab4Mast", (cx - 0.14, cy + 0.18, r_top), 0.34, mats)
        key = "research_lab_lv4"

    add_shadow_catcher_fn(size=2.6)
    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
