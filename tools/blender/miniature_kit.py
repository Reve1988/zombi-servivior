"""OUTPOST ZERO miniature diorama kit (#153 pilot).

Shared Blender module: calibration, style guide (palette / lighting / color management),
"painted model" material library, modern-ruin prop builders, framing rock clusters,
plateau + ramp builder and the thick rounded-bevel plinth.

Import from a render script:
    sys.path.insert(0, os.path.dirname(__file__)); import miniature_kit as kit

Style guide (single source of truth for the pilot):
  * Camera  : orthographic, rotation (60, 0, 45) deg, 2:1 iso exact to js/iso.js (68x34 tile).
  * Light   : ONE warm key Sun from screen upper-left/front-left + cool sky fill + weak cool
              area fill from the right.  Target face ratio top/left/right ~ 100/82/66.
  * Color   : AgX + "Base Contrast" look (never High Contrast), exposure 0.
  * Texture : large-scale "painted model" variation (macro noise 0.3-1.5 / BU),
              micro bump only as a hint; all hard edges beveled / rounded.
  * Value   : background (darkest) < ground (low-contrast mid) < buildings < units / FX.
"""

import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, noise

# ---------------------------------------------------------------------------
# 1. Calibration (js/iso.js + ensureTerrainCache in js/renderer-core.js)
# ---------------------------------------------------------------------------
N = 26
HALF_N = N * 0.5
TILE_W = 68.0
TILE_H = 34.0
Z_PX_PER_UNIT = 34.0 * math.sqrt(1.5)  # 41.64132562731403 screen px per Blender unit (Z)
SQRT2 = math.sqrt(2.0)
WORLD_MIN_X = -N * (TILE_W * 0.5) - 24.0
WORLD_MIN_Y = -24.0
WORLD_W = int(math.ceil((N * (TILE_W * 0.5) + 24.0) - WORLD_MIN_X))  # 1816
WORLD_H = int(math.ceil(((N + 0.4) * TILE_H + 36.0) - WORLD_MIN_Y))  # 958
PLATEAU_ELEV_PX = 10.0
PLATEAU_Z = PLATEAU_ELEV_PX / Z_PX_PER_UNIT  # 0.2401 BU


def grid_to_bl(gx, gy, z=0.0):
    """Board grid coordinate (tile corner space, 0..26) -> Blender XY (+gx=+X, +gy=-Y)."""
    return Vector((gx - HALF_N, HALF_N - gy, z))


def tile_center(tx, ty, z=0.0):
    return grid_to_bl(tx + 0.5, ty + 0.5, z)


def bl_to_world_px(co):
    """Blender point -> game world pixel (wx, wy) as used by ZS.Iso.gridToScreen before camera."""
    gx = co.x + HALF_N
    gy = HALF_N - co.y
    wx = (gx - gy) * (TILE_W * 0.5)
    wy = (gx + gy) * (TILE_H * 0.5) - co.z * Z_PX_PER_UNIT
    return wx, wy


# ---------------------------------------------------------------------------
# 2. Palette (sRGB hex) - modern post-apocalyptic miniature, low-saturation ground
# ---------------------------------------------------------------------------
PALETTE = {
    # background / plinth (darkest tier)
    "bg_center": "#1E2C40",
    "bg_edge": "#0B121D",
    "plinth": "#23272D",
    "plinth_edge": "#3A3F46",
    "strata_top": "#4F4537",
    "strata_low": "#3A332A",
    # ground (low-contrast mid tier)
    "asphalt": "#45484B",
    "asphalt_dark": "#383B3E",
    "asphalt_patch": "#2F3235",
    "asphalt_crack": "#26282B",
    "lane_white": "#B9B3A0",
    "lane_yellow": "#A88E4E",
    "concrete": "#7B7870",
    "concrete_warm": "#857F74",
    "concrete_stain": "#5E5B55",
    "dirt": "#69625A",
    "dirt_dark": "#524C45",
    "dirt_light": "#7C746A",
    "grass": "#6E6A4D",
    "grass_dark": "#585941",
    "straw": "#857A59",
    "gravel": "#77726A",
    # rocks (warm grey family)
    "rock": "#6B655C",
    "rock_dark": "#4F4A43",
    "rock_light": "#847D71",
    "rock_dust": "#958A76",
    "rock_moss": "#5E6546",
    # metal / props (building tier accents, still muted)
    "rust": "#7A4A31",
    "rust_dark": "#5A3424",
    "steel": "#8B9196",
    "olive": "#5E6A50",
    "container_red": "#80412F",
    "car_teal": "#5D7A76",
    "char": "#2C2825",
    "ash": "#6A645C",
    "wood": "#5D4A36",
    "rubber": "#252729",
    "glass": "#1F272D",
    "water": "#26303A",
    "lamp_warm": "#FFC98A",
}


def hex_lin(h, a=1.0):
    s = h.lstrip("#")
    vals = [int(s[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in vals) + (a,)


def P(name, a=1.0):
    return hex_lin(PALETTE[name], a)


# ---------------------------------------------------------------------------
# 3. Render / color management / lighting / camera presets
# ---------------------------------------------------------------------------
LIGHTING = {
    # direction TO the sun (Blender space). -X/-Y = screen left, slightly front -> warm key
    "sun_dir": (-0.62, -0.42, 0.78),
    "sun_energy": 3.1,
    "sun_color": (1.0, 0.92, 0.80),   # ~#FFEBCC warm key
    "sun_angle_deg": 3.0,
    "sky_color": (0.34, 0.44, 0.62),  # cool ambient fill
    "sky_strength": 0.42,
    "fill_color": (0.62, 0.74, 1.0),  # cool area fill from screen right
    "fill_energy": 520.0,
    "fill_loc": (24.0, 8.0, 14.0),
    "exposure": 0.0,
    "look": "Base Contrast",
}


def setup_render(scene, samples=128):
    scene.render.engine = "CYCLES"
    use_gpu = False
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type == dev_type]
                if gpus:
                    for d in prefs.devices:
                        d.use = (d.type == dev_type)
                    scene.cycles.device = "GPU"
                    use_gpu = True
                    print(f"[kit] GPU: {dev_type}", flush=True)
                    break
            except Exception:
                pass
    except Exception:
        pass
    if not use_gpu:
        scene.cycles.device = "CPU"
        print("[kit] CPU render", flush=True)

    c = scene.cycles
    c.samples = max(96, samples)
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.01
    c.use_denoising = True
    for attr, val in (("denoiser", "OPENIMAGEDENOISE"), ("denoising_input_passes", "RGB_ALBEDO_NORMAL"),
                      ("denoising_prefilter", "ACCURATE")):
        try:
            setattr(c, attr, val)
        except Exception:
            pass
    c.max_bounces = 6
    c.diffuse_bounces = 3
    c.glossy_bounces = 2
    c.transmission_bounces = 2
    c.transparent_max_bounces = 8
    scene.render.film_transparent = True

    scene.view_settings.view_transform = "AgX"
    look_set = None
    for cand in (LIGHTING["look"], "AgX - " + LIGHTING["look"]):
        try:
            scene.view_settings.look = cand
            look_set = cand
            break
        except Exception:
            continue
    print(f"[kit] AgX look = {look_set}", flush=True)
    scene.view_settings.exposure = LIGHTING["exposure"]
    scene.view_settings.gamma = 1.0


def setup_lights(scene):
    world = bpy.data.worlds.new("KitWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = LIGHTING["sky_color"] + (1.0,)
        bg.inputs["Strength"].default_value = LIGHTING["sky_strength"]

    sun = bpy.data.lights.new("KeySun", type="SUN")
    sun.energy = LIGHTING["sun_energy"]
    sun.color = LIGHTING["sun_color"]
    sun.angle = math.radians(LIGHTING["sun_angle_deg"])
    so = bpy.data.objects.new("KeySun", sun)
    scene.collection.objects.link(so)
    so.rotation_euler = Vector(LIGHTING["sun_dir"]).normalized().to_track_quat("Z", "Y").to_euler()

    fill = bpy.data.lights.new("CoolFill", type="AREA")
    fill.energy = LIGHTING["fill_energy"]
    fill.color = LIGHTING["fill_color"]
    fill.size = 20.0
    fo = bpy.data.objects.new("CoolFill", fill)
    scene.collection.objects.link(fo)
    fo.location = LIGHTING["fill_loc"]
    fo.rotation_euler = Vector(LIGHTING["fill_loc"]).normalized().to_track_quat("Z", "Y").to_euler()
    return so, fo


def setup_board_camera(scene, px_scale):
    """Full-board ortho camera, frame == ensureTerrainCache world rect (1816 x 958 logical px)."""
    cam_data = bpy.data.cameras.new("IsoCam")
    cam_data.type = "ORTHO"
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.ortho_scale = (WORLD_W / TILE_W) * SQRT2
    cam_data.clip_start = 0.5
    cam_data.clip_end = 300.0
    cam = bpy.data.objects.new("IsoCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    origin_y = (HALF_N + HALF_N) * (TILE_H * 0.5) - WORLD_MIN_Y  # board centre (13,13) in image px
    z_look = (origin_y - WORLD_H * 0.5) / Z_PX_PER_UNIT
    dist = 80.0
    cam.location = (dist * 0.6123724357, -dist * 0.6123724357, z_look + dist * 0.5)
    cam.rotation_euler = (math.radians(60.0), 0.0, math.radians(45.0))
    set_resolution(scene, px_scale)
    return cam


def set_resolution(scene, px_scale):
    scene.render.resolution_x = int(round(WORLD_W * px_scale))
    scene.render.resolution_y = int(round(WORLD_H * px_scale))
    scene.render.resolution_percentage = 100


def set_output(scene, fmt="WEBP", quality=86, rgba=True):
    s = scene.render.image_settings
    try:
        s.media_type = "IMAGE"
    except Exception:
        pass
    s.file_format = fmt
    s.color_mode = "RGBA" if rgba else "RGB"
    if fmt == "PNG":
        s.color_depth = "8"
        s.compression = 90
    else:
        try:
            s.quality = quality
        except Exception:
            pass


# ---------------------------------------------------------------------------
# 4. Node builder + material library ("painted model")
# ---------------------------------------------------------------------------
class NB:
    def __init__(self, mat):
        self.nt = mat.node_tree
        self.nodes = self.nt.nodes
        self.links = self.nt.links

    def _in(self, sock, v):
        if v is None:
            return
        if isinstance(v, (int, float)):
            sock.default_value = v
        elif isinstance(v, tuple):
            sock.default_value = v
        else:
            self.links.new(v, sock)

    def new(self, t):
        return self.nodes.new(t)

    def coord(self, kind="Object"):
        n = self.new("ShaderNodeTexCoord")
        return n.outputs[kind]

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        self._in(n.inputs[0], a)
        if b is not None:
            self._in(n.inputs[1], b)
        if c is not None:
            self._in(n.inputs[2], c)
        return n.outputs["Value"]

    def mr(self, v, fmin, fmax, tmin=0.0, tmax=1.0, clamp=True, smooth=False):
        n = self.new("ShaderNodeMapRange")
        n.clamp = clamp
        if smooth:
            n.interpolation_type = "SMOOTHSTEP"
        self._in(n.inputs["Value"], v)
        n.inputs["From Min"].default_value = fmin
        n.inputs["From Max"].default_value = fmax
        n.inputs["To Min"].default_value = tmin
        n.inputs["To Max"].default_value = tmax
        return n.outputs["Result"]

    def noise(self, vec, scale, detail=2.0, rough=0.5, distort=0.0, out="Fac"):
        n = self.new("ShaderNodeTexNoise")
        self._in(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = distort
        return n.outputs[out]

    def voronoi(self, vec, scale, feature="F1", out="Distance", rand=1.0):
        n = self.new("ShaderNodeTexVoronoi")
        n.feature = feature
        self._in(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        if "Randomness" in n.inputs:
            n.inputs["Randomness"].default_value = rand
        return n.outputs[out]

    def mix(self, fac, a, b, blend="MIX"):
        m = self.new("ShaderNodeMix")
        m.data_type = "RGBA"
        m.blend_type = blend
        self._in(m.inputs[0], fac)
        self._in(m.inputs[6], a)
        self._in(m.inputs[7], b)
        return m.outputs[2]

    def vmath(self, op, a, b=None, scale=None):
        n = self.new("ShaderNodeVectorMath")
        n.operation = op
        self._in(n.inputs[0], a)
        if b is not None:
            self._in(n.inputs[1], b)
        if scale is not None:
            n.inputs["Scale"].default_value = scale
        if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE"):
            return n.outputs["Value"]
        return n.outputs["Vector"]

    def sep(self, vec):
        n = self.new("ShaderNodeSeparateXYZ")
        self._in(n.inputs[0], vec)
        return n.outputs["X"], n.outputs["Y"], n.outputs["Z"]

    def combine(self, x, y, z):
        n = self.new("ShaderNodeCombineXYZ")
        self._in(n.inputs[0], x)
        self._in(n.inputs[1], y)
        self._in(n.inputs[2], z)
        return n.outputs[0]

    def ao(self, dist, samples=8):
        n = self.new("ShaderNodeAmbientOcclusion")
        n.samples = samples
        n.inputs["Distance"].default_value = dist
        return n.outputs["AO"]

    def geom(self, out):
        n = self.new("ShaderNodeNewGeometry")
        return n.outputs[out]

    def objrand(self):
        n = self.new("ShaderNodeObjectInfo")
        return n.outputs["Random"]

    def hsv(self, col, h=0.5, s=1.0, v=1.0):
        n = self.new("ShaderNodeHueSaturation")
        self._in(n.inputs["Hue"], h)
        self._in(n.inputs["Saturation"], s)
        self._in(n.inputs["Value"], v)
        self._in(n.inputs["Color"], col)
        return n.outputs["Color"]

    def bump(self, height, strength, distance=0.02, normal=None, invert=False):
        n = self.new("ShaderNodeBump")
        n.invert = invert
        n.inputs["Strength"].default_value = strength
        n.inputs["Distance"].default_value = distance
        self._in(n.inputs["Height"], height)
        if normal is not None:
            self._in(n.inputs["Normal"], normal)
        return n.outputs["Normal"]

    def image(self, img, vec, interp="Cubic", out="Color"):
        n = self.new("ShaderNodeTexImage")
        n.image = img
        n.interpolation = interp
        n.extension = "EXTEND"
        self._in(n.inputs["Vector"], vec)
        return n.outputs[out]


def new_material(name):
    mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, NB(mat), bsdf


def bsdf_set(bsdf, name, val):
    for n in (name,) if isinstance(name, str) else name:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = val
            return


_MATS = {}


def cached(key, fn):
    if key not in _MATS:
        _MATS[key] = fn()
    return _MATS[key]


def reset_material_cache():
    _MATS.clear()


def mat_asphalt(marks="lanes"):
    """Cracked asphalt with faded lane marks (expects road UV: U = distance BU, V = 0..1 across).
    marks: 'lanes' (centre dash + edge lines) | 'stalls' (parking stall lines) | 'none'."""
    mat, nb, bsdf = new_material("K_Asphalt_" + marks)
    co = nb.coord("Object")
    uv = nb.coord("UV")
    base = nb.mix(nb.mr(nb.noise(co, 0.45, 2.0), 0.35, 0.68), P("asphalt_dark"), P("asphalt"))
    base = nb.mix(nb.mr(nb.noise(co, 1.6, 1.0), 0.40, 0.70), base, P("asphalt_dark"))
    # rectangular-ish repair patches
    patch = nb.mr(nb.noise(nb.vmath("MULTIPLY", co, (1.0, 2.2, 1.0)), 0.9, 0.0), 0.60, 0.63)
    base = nb.mix(nb.math("MULTIPLY", patch, 0.85), base, P("asphalt_patch"))
    # cracks: voronoi edges masked by large noise
    edge = nb.voronoi(co, 2.6, "DISTANCE_TO_EDGE")
    crack_line = nb.mr(edge, 0.0, 0.03, 1.0, 0.0)
    crack_mask = nb.mr(nb.noise(co, 0.9, 2.0), 0.45, 0.62)
    crack = nb.math("MULTIPLY", crack_line, crack_mask)
    base = nb.mix(nb.math("MULTIPLY", crack, 0.9), base, P("asphalt_crack"))
    # lane marks
    u, v, _ = nb.sep(uv)
    dv = nb.math("ABSOLUTE", nb.math("SUBTRACT", v, 0.5))
    if marks == "stalls":
        stall = nb.mr(nb.math("FRACT", nb.math("MULTIPLY", u, 1.0 / 0.62)), 0.0, 0.035, 1.0, 0.0)
        center = nb.math("MULTIPLY", stall, nb.mr(v, 0.04, 0.06))
        center = nb.math("MULTIPLY", center, nb.mr(v, 0.40, 0.42, 1.0, 0.0))
        edge_l = nb.math("MULTIPLY", nb.mr(v, 0.405, 0.415), nb.mr(v, 0.425, 0.435, 1.0, 0.0))
    elif marks == "none":
        center = 0.0
        edge_l = 0.0
    else:
        center = nb.mr(dv, 0.016, 0.024, 1.0, 0.0)
        dash = nb.mr(nb.math("FRACT", nb.math("MULTIPLY", u, 1.15)), 0.50, 0.54, 1.0, 0.0)
        center = nb.math("MULTIPLY", center, dash)
        edge_l = nb.math("MULTIPLY", nb.mr(dv, 0.385, 0.392), nb.mr(dv, 0.408, 0.415, 1.0, 0.0))
    fade = nb.mr(nb.noise(co, 2.2, 3.0, 0.6), 0.38, 0.66, 0.0, 0.82)
    fade = nb.math("MULTIPLY", fade, nb.math("SUBTRACT", 1.0, crack))
    paint_c = nb.math("MULTIPLY", center, fade)
    paint_e = nb.math("MULTIPLY", edge_l, fade)
    col = nb.mix(paint_c, base, P("lane_white" if marks == "stalls" else "lane_yellow"))
    col = nb.mix(paint_e, col, P("lane_white"))
    ao = nb.ao(0.25)
    col = nb.mix(nb.mr(ao, 0.0, 1.0, 0.35, 0.0), col, (0.0, 0.0, 0.0, 1.0))
    nb.links.new(col, bsdf.inputs["Base Color"])
    bsdf_set(bsdf, "Roughness", 0.86)
    bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.3)
    n1 = nb.bump(nb.noise(co, 14.0, 2.0), 0.06, 0.01)
    n2 = nb.bump(crack, 0.35, 0.02, normal=n1, invert=True)
    nb.links.new(n2, bsdf.inputs["Normal"])
    return mat


def mat_concrete(tone="concrete"):
    mat, nb, bsdf = new_material("K_Concrete_" + tone)
    co = nb.coord("Object")
    r = nb.objrand()
    base = nb.mix(nb.mr(nb.noise(co, 0.7, 2.0), 0.35, 0.65), P(tone), P("concrete_warm"))
    base = nb.hsv(base, 0.5, 0.95, nb.mr(r, 0.0, 1.0, 0.90, 1.06))
    stain = nb.mr(nb.noise(co, 1.3, 3.0, 0.55), 0.52, 0.72, 0.0, 0.55)
    base = nb.mix(stain, base, P("concrete_stain"))
    # occasional hairline crack on some slabs
    crack_on = nb.mr(r, 0.62, 0.66)
    crack = nb.math("MULTIPLY", nb.mr(nb.voronoi(co, 1.7, "DISTANCE_TO_EDGE"), 0.0, 0.018, 1.0, 0.0), crack_on)
    base = nb.mix(nb.math("MULTIPLY", crack, 0.8), base, P("asphalt_crack"))
    # chipped light edges (pointiness) + contact AO
    pt = nb.mr(nb.geom("Pointiness"), 0.53, 0.62, 0.0, 0.18)
    base = nb.mix(pt, base, P("concrete_warm"), "SCREEN")
    ao = nb.ao(0.18)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.45, 0.0), base, (0.05, 0.05, 0.05, 1.0))
    nb.links.new(base, bsdf.inputs["Base Color"])
    bsdf_set(bsdf, "Roughness", 0.84)
    bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.3)
    nrm = nb.bump(nb.noise(co, 9.0, 2.0), 0.05, 0.01)
    nrm = nb.bump(crack, 0.3, 0.015, normal=nrm, invert=True)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    return mat


def mat_ground(mask_img):
    """Board ground: dirt base + dry grass (mask R) + gravel (mask G) + compacted/dark dirt (mask B).
    Mask image covers the 26x26 board: u = gx/26, v = 1 - gy/26 (object space of an origin object)."""
    mat, nb, bsdf = new_material("K_Ground")
    co = nb.coord("Object")
    warp = nb.vmath("SUBTRACT", nb.noise(co, 1.1, 2.0, out="Color"), (0.5, 0.5, 0.5))
    co_w = nb.vmath("ADD", co, nb.vmath("SCALE", warp, scale=0.28))
    uvm = nb.new("ShaderNodeMapping")
    uvm.inputs["Location"].default_value = (0.5, 0.5, 0.0)
    uvm.inputs["Scale"].default_value = (1.0 / N, 1.0 / N, 1.0)
    nb.links.new(co_w, uvm.inputs["Vector"])
    img = nb.new("ShaderNodeTexImage")
    img.image = mask_img
    img.interpolation = "Cubic"
    img.extension = "EXTEND"
    nb.links.new(uvm.outputs["Vector"], img.inputs["Vector"])
    sep = nb.new("ShaderNodeSeparateColor")
    nb.links.new(img.outputs["Color"], sep.inputs["Color"])
    m_grass, m_gravel, m_comp = sep.outputs[0], sep.outputs[1], sep.outputs[2]

    # dirt base (large painted variation)
    n_macro = nb.noise(co, 0.32, 2.0, 0.5)
    dirt = nb.mix(nb.mr(n_macro, 0.25, 0.75, 0.35, 1.0), P("dirt_dark"), P("dirt"))
    dirt = nb.mix(nb.mr(nb.noise(co, 1.4, 2.0), 0.55, 0.75, 0.0, 0.6), dirt, P("dirt_light"))
    # compacted / dark dirt (around pads, plateau skirts, road shoulders)
    dirt = nb.mix(nb.math("MULTIPLY", m_comp, 0.75), dirt, P("dirt_dark"))

    # gravel speckle
    pebble = nb.mr(nb.voronoi(co, 26.0, "F1"), 0.10, 0.20, 1.0, 0.0)
    grav_col = nb.mix(nb.mr(nb.noise(co, 6.0), 0.3, 0.7), P("gravel"), P("rock_light"))
    grav_amt = nb.mr(nb.math("ADD", m_gravel, nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(co, 3.0), 0.5), 0.6)), 0.25, 0.65)
    col = nb.mix(nb.math("MULTIPLY", grav_amt, 0.55), dirt, P("gravel"))
    col = nb.mix(nb.math("MULTIPLY", grav_amt, pebble), col, grav_col)

    # dry grass patches with broken edges
    g_edge = nb.math("ADD", m_grass, nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(co, 2.4, 3.0, 0.6), 0.5), 0.9))
    g_amt = nb.mr(g_edge, 0.42, 0.62, 0.0, 1.0, smooth=True)
    grass = nb.mix(nb.mr(nb.noise(co, 0.9, 2.0), 0.3, 0.7), P("grass_dark"), P("grass"))
    grass = nb.mix(nb.mr(nb.noise(co, 5.5, 2.0), 0.55, 0.8, 0.0, 0.7), grass, P("straw"))
    col = nb.mix(g_amt, col, grass)

    # soft outer vignette so the playfield edge sinks slightly (value hierarchy)
    x, y, _ = nb.sep(co)
    edge_d = nb.math("MAXIMUM", nb.math("ABSOLUTE", x), nb.math("ABSOLUTE", y))
    vig = nb.mr(edge_d, 9.5, 13.0, 1.0, 0.86)
    col = nb.mix(1.0, col, nb.combine(vig, vig, vig), "MULTIPLY")
    ao = nb.ao(0.35)
    col = nb.mix(nb.mr(ao, 0.0, 1.0, 0.55, 0.0), col, (0.03, 0.03, 0.03, 1.0))
    nb.links.new(col, bsdf.inputs["Base Color"])
    bsdf_set(bsdf, "Roughness", 0.93)
    bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.25)
    nrm = nb.bump(nb.noise(co, 7.0, 2.0), 0.08, 0.01)
    nrm = nb.bump(nb.math("MULTIPLY", pebble, grav_amt), 0.25, 0.01, normal=nrm)
    nrm = nb.bump(nb.math("MULTIPLY", g_amt, nb.noise(co, 22.0, 1.0)), 0.18, 0.01, normal=nrm)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    return mat


def mat_dirt(dark=False):
    mat, nb, bsdf = new_material("K_Dirt" + ("Dark" if dark else ""))
    co = nb.coord("Object")
    a, b = ("dirt_dark", "dirt") if not dark else ("rock_dark", "dirt_dark")
    col = nb.mix(nb.mr(nb.noise(co, 0.9, 2.0), 0.3, 0.7), P(a), P(b))
    peb = nb.mr(nb.voronoi(co, 30.0, "F1"), 0.08, 0.16, 1.0, 0.0)
    col = nb.mix(nb.math("MULTIPLY", peb, 0.45), col, P("gravel"))
    ao = nb.ao(0.2)
    col = nb.mix(nb.mr(ao, 0.0, 1.0, 0.5, 0.0), col, (0.03, 0.03, 0.03, 1.0))
    nb.links.new(col, bsdf.inputs["Base Color"])
    bsdf_set(bsdf, "Roughness", 0.95)
    nb.links.new(nb.bump(nb.noise(co, 10.0, 2.0), 0.15, 0.01), bsdf.inputs["Normal"])
    return mat


def mat_rock():
    """Warm grey #6B655C family; dust/moss on up-facing surfaces; soft painted edge highlight."""
    mat, nb, bsdf = new_material("K_Rock")
    co = nb.coord("Object")
    r = nb.objrand()
    co2 = nb.vmath("ADD", co, nb.combine(nb.math("MULTIPLY", r, 37.0), 0.0, 0.0))
    base = nb.mix(nb.mr(nb.noise(co2, 1.2, 3.0, 0.55), 0.30, 0.72), P("rock_dark"), P("rock"))
    strata = nb.noise(nb.vmath("MULTIPLY", co2, (0.6, 0.6, 7.0)), 1.0, 2.0)
    base = nb.mix(nb.mr(strata, 0.55, 0.75, 0.0, 0.45), base, P("rock_light"))
    nz = nb.sep(nb.geom("Normal"))[2]
    top = nb.mr(nb.math("ADD", nz, nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(co2, 3.0), 0.5), 0.5)), 0.55, 0.85, smooth=True)
    moss_sel = nb.mr(nb.noise(co2, 0.8, 2.0), 0.48, 0.62)
    top_col = nb.mix(moss_sel, P("rock_dust"), P("rock_moss"))
    base = nb.mix(nb.math("MULTIPLY", top, 0.85), base, top_col)
    edge = nb.mr(nb.geom("Pointiness"), 0.53, 0.62, 0.0, 0.40)
    base = nb.mix(edge, base, P("rock_light"), "SCREEN")
    ao = nb.ao(0.22)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.6, 0.0), base, (0.02, 0.02, 0.02, 1.0))
    nb.links.new(base, bsdf.inputs["Base Color"])
    bsdf_set(bsdf, "Roughness", 0.88)
    bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.3)
    nrm = nb.bump(nb.noise(co2, 4.0, 3.0, 0.55), 0.22, 0.02)
    nrm = nb.bump(nb.voronoi(co2, 3.0, "DISTANCE_TO_EDGE"), 0.12, 0.02, normal=nrm)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    return mat


def mat_metal(paint="olive", rust=0.35, name=None, streak_z=True):
    mat, nb, bsdf = new_material(name or ("K_Metal_" + paint))
    co = nb.coord("Object")
    r = nb.objrand()
    paint_col = nb.hsv(P(paint), 0.5, 0.9, nb.mr(r, 0.0, 1.0, 0.92, 1.05))
    paint_col = nb.mix(nb.mr(nb.noise(co, 1.1, 2.0), 0.3, 0.7, 0.0, 0.25), paint_col, P("ash"))
    vec = nb.vmath("MULTIPLY", co, (1.0, 1.0, 0.25)) if streak_z else co
    rn = nb.noise(vec, 3.0, 3.0, 0.6)
    rust_amt = nb.mr(rn, 0.72 - rust * 0.35, 0.80 - rust * 0.35)
    edge = nb.mr(nb.geom("Pointiness"), 0.52, 0.60)
    rust_amt = nb.math("MAXIMUM", rust_amt, nb.math("MULTIPLY", edge, rust))
    rust_col = nb.mix(nb.mr(nb.noise(co, 8.0), 0.3, 0.7), P("rust_dark"), P("rust"))
    col = nb.mix(rust_amt, paint_col, rust_col)
    ao = nb.ao(0.12)
    col = nb.mix(nb.mr(ao, 0.0, 1.0, 0.5, 0.0), col, (0.02, 0.02, 0.02, 1.0))
    nb.links.new(col, bsdf.inputs["Base Color"])
    nb.links.new(nb.mr(rust_amt, 0.0, 1.0, 0.55, 0.9), bsdf.inputs["Roughness"])
    bsdf_set(bsdf, "Metallic", 0.15)
    nb.links.new(nb.bump(nb.math("MULTIPLY", rust_amt, nb.noise(co, 20.0)), 0.25, 0.01), bsdf.inputs["Normal"])
    return mat


def mat_simple(name, hexname, rough=0.8, metallic=0.0, emission=None, strength=0.0):
    mat, nb, bsdf = new_material("K_" + name)
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 2.0), 0.3, 0.7, 0.0, 0.18), P(hexname), (0.0, 0.0, 0.0, 1.0))
    nb.links.new(col, bsdf.inputs["Base Color"])
    bsdf_set(bsdf, "Roughness", rough)
    bsdf_set(bsdf, "Metallic", metallic)
    if emission:
        bsdf_set(bsdf, ("Emission Color", "Emission"), P(emission))
        bsdf_set(bsdf, "Emission Strength", strength)
    return mat


def mat_char():
    mat, nb, bsdf = new_material("K_Char")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 3.0), 0.3, 0.7), P("char"), P("rock_dark"))
    cracks = nb.mr(nb.voronoi(nb.vmath("MULTIPLY", co, (3.0, 3.0, 0.6)), 6.0, "DISTANCE_TO_EDGE"), 0.0, 0.06, 1.0, 0.0)
    col = nb.mix(nb.math("MULTIPLY", cracks, 0.7), col, (0.01, 0.01, 0.01, 1.0))
    nz = nb.sep(nb.geom("Normal"))[2]
    col = nb.mix(nb.mr(nz, 0.4, 0.9, 0.0, 0.6), col, P("ash"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    bsdf_set(bsdf, "Roughness", 0.92)
    nb.links.new(nb.bump(cracks, 0.4, 0.01, invert=True), bsdf.inputs["Normal"])
    return mat


def mat_wood():
    mat, nb, bsdf = new_material("K_Wood")
    co = nb.coord("Object")
    grain = nb.noise(nb.vmath("MULTIPLY", co, (0.4, 6.0, 6.0)), 3.0, 3.0)
    col = nb.mix(nb.mr(grain, 0.3, 0.7), P("char"), P("wood"))
    col = nb.mix(nb.mr(nb.noise(co, 1.0), 0.4, 0.7, 0.0, 0.4), col, P("ash"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    bsdf_set(bsdf, "Roughness", 0.9)
    nb.links.new(nb.bump(grain, 0.2, 0.01), bsdf.inputs["Normal"])
    return mat


def mat_water():
    mat, nb, bsdf = new_material("K_Water")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 1.5), 0.3, 0.7), P("water"), P("asphalt_patch"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    bsdf_set(bsdf, "Roughness", 0.06)
    bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.7)
    nb.links.new(nb.bump(nb.noise(co, 6.0, 1.0), 0.03, 0.01), bsdf.inputs["Normal"])
    return mat


def mat_chainlink():
    mat, nb, bsdf = new_material("K_ChainLink")
    co = nb.coord("Object")
    x, _, z = nb.sep(co)
    s = math.pi / 0.075
    d1 = nb.math("ABSOLUTE", nb.math("SINE", nb.math("MULTIPLY", nb.math("ADD", x, z), s)))
    d2 = nb.math("ABSOLUTE", nb.math("SINE", nb.math("MULTIPLY", nb.math("SUBTRACT", x, z), s)))
    w = nb.math("MAXIMUM", nb.mr(d1, 0.80, 0.93), nb.mr(d2, 0.80, 0.93))
    holes = nb.mr(nb.noise(co, 3.0, 2.0), 0.66, 0.70, 1.0, 0.0)
    alpha = nb.math("MULTIPLY", w, holes)
    col = nb.mix(nb.mr(nb.noise(co, 4.0), 0.4, 0.7), P("steel"), P("rust"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    nb.links.new(alpha, bsdf.inputs["Alpha"])
    bsdf_set(bsdf, "Roughness", 0.5)
    bsdf_set(bsdf, "Metallic", 0.6)
    return mat


def mat_plinth():
    mat, nb, bsdf = new_material("K_Plinth")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 0.6, 2.0), 0.3, 0.7, 0.0, 0.5), P("plinth"), P("plinth_edge"))
    edge = nb.mr(nb.geom("Pointiness"), 0.51, 0.56, 0.0, 0.5)
    col = nb.mix(edge, col, P("plinth_edge"), "SCREEN")
    nb.links.new(col, bsdf.inputs["Base Color"])
    bsdf_set(bsdf, "Roughness", 0.55)
    bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.4)
    return mat


def mat_strata():
    mat, nb, bsdf = new_material("K_Strata")
    co = nb.coord("Object")
    _, _, z = nb.sep(co)
    band = nb.noise(nb.vmath("MULTIPLY", co, (0.5, 0.5, 14.0)), 1.0, 3.0)
    col = nb.mix(nb.mr(z, -0.16, 0.0), P("strata_low"), P("strata_top"))
    col = nb.mix(nb.mr(band, 0.4, 0.7, 0.0, 0.5), col, P("dirt_dark"))
    peb = nb.mr(nb.voronoi(co, 34.0, "F1"), 0.08, 0.15, 1.0, 0.0)
    col = nb.mix(nb.math("MULTIPLY", peb, 0.5), col, P("gravel"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    bsdf_set(bsdf, "Roughness", 0.95)
    nb.links.new(nb.bump(peb, 0.3, 0.01), bsdf.inputs["Normal"])
    return mat


def mats():
    """Material library (6 core + support)."""
    return {
        "asphalt": cached("asphalt", mat_asphalt),
        "asphalt_stalls": cached("asphalt_stalls", lambda: mat_asphalt("stalls")),
        "asphalt_plain": cached("asphalt_plain", lambda: mat_asphalt("none")),
        "concrete": cached("concrete", lambda: mat_concrete("concrete")),
        "dirt": cached("dirt", mat_dirt),
        "dirt_dark": cached("dirt_dark", lambda: mat_dirt(True)),
        "rock": cached("rock", mat_rock),
        "metal_olive": cached("metal_olive", lambda: mat_metal("olive", 0.35)),
        "metal_red": cached("metal_red", lambda: mat_metal("container_red", 0.5)),
        "metal_car": cached("metal_car", lambda: mat_metal("car_teal", 0.6, streak_z=False)),
        "steel": cached("steel", lambda: mat_metal("steel", 0.25, name="K_Steel")),
        "char": cached("char", mat_char),
        "wood": cached("wood", mat_wood),
        "water": cached("water", mat_water),
        "chainlink": cached("chainlink", mat_chainlink),
        "rubber": cached("rubber", lambda: mat_simple("Rubber", "rubber", 0.85)),
        "glass": cached("glass", lambda: mat_simple("Glass", "glass", 0.18)),
        "iron": cached("iron", lambda: mat_simple("Iron", "asphalt_patch", 0.6, 0.5)),
        "lamp": cached("lamp", lambda: mat_simple("Lamp", "lamp_warm", 0.4, 0.0, "lamp_warm", 6.0)),
        "plinth": cached("plinth", mat_plinth),
        "strata": cached("strata", mat_strata),
        "grass": cached("grass", lambda: mat_simple("GrassTuft", "straw", 0.9)),
    }


# ---------------------------------------------------------------------------
# 5. Geometry helpers
# ---------------------------------------------------------------------------
def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def mesh_obj(name, bm, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    obj = link(bpy.data.objects.new(name, me))
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def add_bevel(obj, width, segs=3, angle=35.0):
    bv = obj.modifiers.new("Bevel", "BEVEL")
    bv.width = width
    bv.segments = segs
    bv.limit_method = "ANGLE"
    bv.angle_limit = math.radians(angle)
    bv.use_clamp_overlap = True
    return bv


def box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.01, segs=3, taper_top=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
        if taper_top and v.co.z > 0:
            v.co.x *= taper_top[0]
            v.co.y *= taper_top[1]
    obj = mesh_obj(name, bm, mat)
    obj.location = loc
    obj.rotation_euler = rot
    if bevel > 0:
        add_bevel(obj, bevel, segs)
    return obj


def cyl(name, r, depth, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, verts=16, r2=None, bevel=0.0, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts,
                          radius1=r, radius2=(r if r2 is None else r2), depth=depth)
    obj = mesh_obj(name, bm, mat, smooth=smooth)
    obj.location = loc
    obj.rotation_euler = rot
    if bevel > 0:
        add_bevel(obj, bevel, 2, 50)
    return obj


def place(objs, pos_bl, rot_deg):
    """Move a prop built around local origin to Blender position + Z rotation."""
    M = Matrix.Translation(pos_bl) @ Matrix.Rotation(math.radians(rot_deg), 4, "Z")
    for o in objs:
        o.matrix_basis = M @ o.matrix_basis
    return objs


def boulder(name, size, seed, mat, cuts=9, cut_d=0.80, subsurf=1):
    """Chunky faceted boulder: icosphere blob cut by random planes -> flat painted facets, rounded."""
    rng = random.Random(seed)
    bm = bmesh.new()
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    except TypeError:
        bmesh.ops.create_icosphere(bm, subdivisions=3, diameter=1.0)
    off = Vector((rng.uniform(-50, 50), rng.uniform(-50, 50), rng.uniform(-50, 50)))
    planes = []
    for i in range(cuts):
        th = rng.uniform(0, math.tau)
        ph = rng.uniform(-0.25, 1.0)  # bias toward sides / top
        n = Vector((math.cos(th) * math.cos(ph), math.sin(th) * math.cos(ph), math.sin(ph))).normalized()
        planes.append((n, rng.uniform(cut_d - 0.08, cut_d + 0.06)))
    planes.append((Vector((0, 0, 1)), rng.uniform(0.70, 0.82)))  # flatter top
    for v in bm.verts:
        p = v.co.copy()
        p *= 1.0 + 0.10 * noise.noise(p * 1.3 + off)
        for n, d in planes:
            dd = p.dot(n) - d
            if dd > 0:
                p -= n * dd
        v.co = Vector((p.x * size[0] * 0.5, p.y * size[1] * 0.5, p.z * size[2] * 0.5))
    obj = mesh_obj(name, bm, mat, smooth=True)
    if subsurf:
        ss = obj.modifiers.new("Sub", "SUBSURF")
        ss.levels = subsurf
        ss.render_levels = subsurf
    return obj


def pebble_meshes(mat, count=4, seed=7):
    out = []
    for i in range(count):
        o = boulder(f"PebbleSrc{i}", (1.0, 0.85, 0.6), seed + i * 13, mat, cuts=6, cut_d=0.7, subsurf=0)
        o.hide_render = True
        out.append(o)
    return out


def scatter_instances(srcs, points, name, rng, size_range=(0.03, 0.07), bury=0.35, flat=0.6, mat=None):
    objs = []
    for i, (x, y, z) in enumerate(points):
        src = srcs[rng.randrange(len(srcs))]
        o = bpy.data.objects.new(f"{name}{i}", src.data)
        link(o)
        s = rng.uniform(*size_range)
        o.scale = (s, s * rng.uniform(0.8, 1.2), s * flat)
        o.rotation_euler = (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, math.tau))
        o.location = (x, y, z + s * flat * (0.5 - bury))
        objs.append(o)
    return objs


def grass_tuft_meshes(mat, count=3, seed=5):
    out = []
    for i in range(count):
        rng = random.Random(seed + i)
        bm = bmesh.new()
        for b in range(rng.randint(6, 9)):
            h = rng.uniform(0.6, 1.0)
            geom = bmesh.ops.create_cone(bm, cap_ends=False, segments=4, radius1=0.10, radius2=0.0, depth=h)
            ang = rng.uniform(0, math.tau)
            tilt = rng.uniform(0.15, 0.55)
            M = Matrix.Translation((math.cos(ang) * 0.18, math.sin(ang) * 0.18, h * 0.45)) @ \
                Matrix.Rotation(tilt, 4, Vector((-math.sin(ang), math.cos(ang), 0)))
            bmesh.ops.transform(bm, matrix=M, verts=geom["verts"])
        o = mesh_obj(f"TuftSrc{i}", bm, mat, smooth=False)
        o.hide_render = True
        out.append(o)
    return out


# ---------------------------------------------------------------------------
# 6. Board: ground slab + thick rounded-bevel plinth
# ---------------------------------------------------------------------------
def build_board(ground_mat, M, shadow=True):
    objs = []
    # soil layer (top face = ground material, sides = strata cross-section)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= N
        v.co.y *= N
        v.co.z = 0.0 if v.co.z > 0 else -0.16
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges], cuts=8, use_grid_fill=True)
    soil = mesh_obj("BoardSoil", bm, ground_mat)
    soil.data.materials.append(M["strata"])
    for poly in soil.data.polygons:
        poly.material_index = 0 if poly.normal.z > 0.9 else 1
    add_bevel(soil, 0.025, 2, 60)
    objs.append(soil)
    # dark plinth body with a rounded lip
    plinth = box("BoardPlinth", (N + 0.36, N + 0.36, 0.66), (0, 0, -0.16 - 0.33), mat=M["plinth"], bevel=0.12, segs=5)
    objs.append(plinth)
    if shadow:
        bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0, 0, -0.84))
        sc = bpy.context.active_object
        sc.name = "ShadowCatcher"
        sc.is_shadow_catcher = True
        objs.append(sc)
    return objs


# ---------------------------------------------------------------------------
# 7. Modern ruin props (local origin = footprint centre on ground, +X = length axis)
# ---------------------------------------------------------------------------
def prop_jersey_barrier(M, seed=0, length=0.82):
    rng = random.Random(seed)
    h, hw = 0.21, 0.085
    prof = [(-hw, 0.0), (hw, 0.0), (hw, 0.03), (hw * 0.62, 0.07), (hw * 0.30, h), (-hw * 0.30, h), (-hw * 0.62, 0.07), (-hw, 0.03)]
    bm = bmesh.new()
    a = [bm.verts.new((-length * 0.5, y, z)) for (y, z) in prof]
    b = [bm.verts.new((length * 0.5, y, z)) for (y, z) in prof]
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(a)))
    bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj("JerseyBarrier", bm, M["concrete"])
    add_bevel(o, 0.012, 3, 25)
    o.rotation_euler = (0, 0, rng.uniform(-0.05, 0.05))
    # faded hazard band
    band = box("JerseyBand", (length * 0.98, hw * 0.66, 0.025), (0, 0, 0.115), mat=M["metal_red"], bevel=0.004, segs=1, taper_top=(1.0, 0.85))
    band.rotation_euler = o.rotation_euler
    return [o, band]


def prop_wrecked_car(M, seed=0):
    rng = random.Random(seed)
    objs = []
    body = box("CarBody", (1.08, 0.46, 0.15), (0, 0, 0.125), mat=M["metal_car"], bevel=0.05, segs=4)
    cabin = box("CarCabin", (0.58, 0.42, 0.14), (-0.06, 0, 0.255), mat=M["glass"], bevel=0.04, segs=3, taper_top=(0.78, 0.86))
    roof = box("CarRoof", (0.44, 0.38, 0.03), (-0.08, 0, 0.33), mat=M["metal_car"], bevel=0.014, segs=2)
    pillar_f = box("CarPillarF", (0.03, 0.40, 0.12), (0.19, 0, 0.26), mat=M["metal_car"], bevel=0.008, segs=1)
    pillar_b = box("CarPillarB", (0.05, 0.40, 0.12), (-0.33, 0, 0.26), mat=M["metal_car"], bevel=0.008, segs=1)
    bumper_f = box("CarBumperF", (0.04, 0.47, 0.05), (0.55, 0, 0.09), mat=M["iron"], bevel=0.012, segs=2)
    bumper_b = box("CarBumperB", (0.04, 0.47, 0.05), (-0.55, 0, 0.09), mat=M["iron"], bevel=0.012, segs=2)
    objs += [body, cabin, roof, pillar_f, pillar_b, bumper_f, bumper_b]
    missing = rng.randrange(4)
    k = 0
    for sx in (0.34, -0.34):
        for sy in (0.215, -0.215):
            if k != missing:
                objs.append(cyl("CarWheel", 0.075, 0.06, (sx, sy, 0.072), (math.pi / 2, 0, 0), M["rubber"], 16, bevel=0.01))
            k += 1
    # sag towards the missing wheel + rust stain on the ground handled by ground pass
    sx = 0.34 if missing < 2 else -0.34
    sy = 0.215 if missing % 2 == 0 else -0.215
    tilt = Matrix.Translation((0, 0, 0)) @ Matrix.Rotation(-0.06 * (1 if sy > 0 else -1), 4, "X") @ Matrix.Rotation(0.05 * (1 if sx > 0 else -1), 4, "Y")
    for o in objs:
        o.matrix_basis = tilt @ o.matrix_basis
    return objs


def prop_container(M, seed=0, length=1.42):
    objs = []
    w, h = 0.56, 0.58
    shell = box("Container", (length, w, h), (0, 0, h * 0.5 + 0.01), mat=M["metal_red"], bevel=0.018, segs=2)
    objs.append(shell)
    # corrugation ribs on both long sides (array)
    for side in (1, -1):
        rib = box("ContainerRib", (0.028, 0.012, h * 0.86), (-length * 0.5 + 0.06, side * (w * 0.5 + 0.004), h * 0.5 + 0.01),
                  mat=M["metal_red"], bevel=0.004, segs=1)
        arr = rib.modifiers.new("Arr", "ARRAY")
        arr.count = int((length - 0.1) / 0.07)
        arr.use_relative_offset = False
        arr.use_constant_offset = True
        arr.constant_offset_displace = (0.07, 0, 0)
        objs.append(rib)
    # corner posts + top rails
    for sx in (1, -1):
        for sy in (1, -1):
            objs.append(box("ContainerPost", (0.045, 0.045, h + 0.012), (sx * (length * 0.5 - 0.02), sy * (w * 0.5 - 0.02), h * 0.5 + 0.01),
                            mat=M["metal_olive"], bevel=0.006, segs=1))
    for sy in (1, -1):
        objs.append(box("ContainerRail", (length, 0.04, 0.035), (0, sy * (w * 0.5 - 0.02), h + 0.0), mat=M["metal_red"], bevel=0.006, segs=1))
    # door bars on +X end
    for sy in (0.09, -0.09):
        objs.append(cyl("ContainerDoorBar", 0.008, h * 0.82, (length * 0.5 + 0.012, sy, h * 0.5 + 0.01), (0, 0, 0), M["steel"], 8))
    return objs


def prop_burnt_tree(M, seed=0):
    rng = random.Random(seed)
    objs = []
    trunk_h = 0.78
    objs.append(cyl("TreeFlare", 0.13, 0.10, (0, 0, 0.04), (0, 0, 0), M["char"], 10, r2=0.07))
    trunk = cyl("TreeTrunk", 0.075, trunk_h, (0, 0, trunk_h * 0.5), (0, 0, 0), M["char"], 10, r2=0.035)
    lean = Matrix.Rotation(rng.uniform(0.04, 0.10), 4, Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized())
    trunk.matrix_basis = lean @ trunk.matrix_basis
    objs.append(trunk)

    def branch(base, direction, length, radius, depth):
        d = direction.normalized()
        mid = base + d * (length * 0.5)
        o = cyl("TreeBranch", radius, length, mid, (0, 0, 0), M["char"], 8, r2=radius * 0.55)
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        objs.append(o)
        if depth > 0:
            tip = base + d * length
            for _ in range(rng.randint(1, 2)):
                nd = (d + Vector((rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), rng.uniform(0.0, 0.6)))).normalized()
                branch(base + d * length * rng.uniform(0.6, 0.95), nd, length * rng.uniform(0.45, 0.65), radius * 0.6, depth - 1)

    top = lean @ Vector((0, 0, trunk_h))
    for i in range(5):
        t = rng.uniform(0.45, 0.95)
        base = lean @ Vector((0, 0, trunk_h * t))
        ang = i * (math.tau / 5) + rng.uniform(-0.4, 0.4)
        d = Vector((math.cos(ang), math.sin(ang), rng.uniform(0.5, 1.1)))
        branch(base, d, rng.uniform(0.24, 0.36), 0.026, 1)
    branch(top - Vector((0, 0, 0.05)), Vector((0.1, 0.05, 1.0)), 0.22, 0.024, 1)
    return objs


def prop_chainlink_fence(M, seed=0, segments=3, broken=(1,)):
    rng = random.Random(seed)
    objs = []
    h = 0.46
    x0 = -segments * 0.5
    for i in range(segments + 1):
        px = x0 + i
        lean = 0.0
        if (i in broken) or (i - 1 in broken and i == segments):
            lean = rng.uniform(0.12, 0.22)
        post = cyl("FencePost", 0.017, h, (px, 0, h * 0.5), (lean, 0, 0), M["steel"], 10)
        objs.append(post)
    for i in range(segments):
        cx = x0 + i + 0.5
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=6, y_segments=4, size=0.5)
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.98, 0.0, (v.co.y + 0.5) * (h - 0.04) + 0.02))
        panel = mesh_obj("FencePanel", bm, M["chainlink"])
        panel.location = (cx, 0, 0)
        if i in broken:
            panel.rotation_euler = (rng.uniform(0.55, 0.85), 0, rng.uniform(-0.08, 0.08))
        else:
            rail = cyl("FenceRail", 0.009, 1.0, (cx, 0, h - 0.01), (0, math.pi / 2, 0), M["steel"], 8)
            objs.append(rail)
        objs.append(panel)
    return objs


def prop_street_lamp(M, seed=0):
    objs = []
    hgt = 1.22
    objs.append(box("LampBase", (0.09, 0.09, 0.06), (0, 0, 0.03), mat=M["concrete"], bevel=0.012, segs=2))
    objs.append(cyl("LampPole", 0.02, hgt, (0, 0, hgt * 0.5), (0, 0, 0), M["metal_olive"], 12, r2=0.014))
    objs.append(cyl("LampArm", 0.011, 0.30, (0.14, 0, hgt - 0.02), (0, math.pi / 2 - 0.12, 0), M["metal_olive"], 8))
    objs.append(box("LampHead", (0.13, 0.065, 0.032), (0.29, 0, hgt + 0.0), mat=M["metal_olive"], bevel=0.01, segs=2))
    objs.append(box("LampBulb", (0.09, 0.045, 0.008), (0.29, 0, hgt - 0.018), mat=M["lamp"], bevel=0.0))
    return objs


def ground_manhole(M, pos_bl, z=0.0):
    objs = [cyl("ManholeRim", 0.10, 0.012, (pos_bl.x, pos_bl.y, z + 0.004), (0, 0, 0), M["concrete"], 24),
            cyl("ManholeLid", 0.082, 0.012, (pos_bl.x, pos_bl.y, z + 0.007), (0, 0, 0), M["iron"], 24)]
    return objs


def ground_puddle(M, pos_bl, radius, seed, z=0.0):
    rng = random.Random(seed)
    bm = bmesh.new()
    segs = 36
    off = rng.uniform(0, 100)
    verts = []
    for i in range(segs):
        a = i / segs * math.tau
        rr = radius * (1.0 + 0.32 * noise.noise(Vector((math.cos(a) * 1.4 + off, math.sin(a) * 1.4, 0.0))))
        verts.append(bm.verts.new((math.cos(a) * rr * 1.3, math.sin(a) * rr, 0.0)))
    bm.faces.new(verts)
    o = mesh_obj("Puddle", bm, M["water"])
    o.location = (pos_bl.x, pos_bl.y, z + 0.004)
    o.rotation_euler = (0, 0, rng.uniform(0, math.pi))
    return [o]


def ground_fallen_pole(M, a_bl, b_bl):
    d = b_bl - a_bl
    L = d.length
    ang = math.atan2(d.y, d.x)
    mid = (a_bl + b_bl) * 0.5
    objs = [cyl("PoleLog", 0.042, L, (0, 0, 0.04), (0, math.pi / 2, 0), M["wood"], 12, r2=0.032)]
    objs.append(box("PoleCrossarm", (0.035, 0.46, 0.035), (L * 0.42, 0, 0.03), mat=M["wood"], bevel=0.006, segs=1))
    for sy in (0.19, -0.19, 0.07):
        objs.append(cyl("PoleInsul", 0.012, 0.035, (L * 0.42 + 0.03, sy, 0.03), (0, math.pi / 2, 0), M["glass"], 8))
    place(objs, Vector((mid.x, mid.y, 0.0)), math.degrees(ang))
    # drooping wire on the ground
    for k, sy in enumerate((0.19, -0.19)):
        cu = bpy.data.curves.new(f"Wire{k}", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 0.0045
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(2)
        base = Matrix.Translation((mid.x, mid.y, 0)) @ Matrix.Rotation(ang, 4, "Z")
        pts = [Vector((L * 0.42 + 0.03, sy, 0.03)), Vector((L * 0.42 + 0.35, sy * 2.2, 0.004)), Vector((L * 0.42 + 0.7, sy * 1.2 + 0.25, 0.004))]
        for bp, p in zip(sp.bezier_points, pts):
            bp.co = base @ p
            bp.handle_left_type = bp.handle_right_type = "AUTO"
        wo = link(bpy.data.objects.new(f"Wire{k}", cu))
        wo.data.materials.append(M["rubber"])
        objs.append(wo)
    return objs


PROP_BUILDERS = {
    "jersey_barrier": prop_jersey_barrier,
    "wrecked_car": prop_wrecked_car,
    "container": prop_container,
    "burnt_tree": prop_burnt_tree,
    "chainlink_fence": prop_chainlink_fence,
    "street_lamp": prop_street_lamp,
}


# ---------------------------------------------------------------------------
# 8. Framing rock cluster (edge / cliff base only): 1 large + 2-3 medium + gravel, 25% buried
# ---------------------------------------------------------------------------
def rock_cluster(M, cells, peak, seed):
    rng = random.Random(seed)
    rocks = []
    pk = tile_center(*peak)
    big = boulder("RockLarge", (1.12, 1.0, 1.25), seed, M["rock"], cuts=10, cut_d=0.80)
    h = 1.25
    big.location = (pk.x + rng.uniform(-0.06, 0.06), pk.y + rng.uniform(-0.06, 0.06), h * 0.5 - h * 0.27)
    big.rotation_euler = (rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), rng.uniform(0, math.tau))
    rocks.append(big)
    others = [c for c in cells if tuple(c) != tuple(peak)]
    for i, c in enumerate(others):
        cc = tile_center(*c)
        hh = rng.uniform(0.62, 0.8)
        m = boulder(f"RockMed{i}", (rng.uniform(0.72, 0.86), rng.uniform(0.62, 0.74), hh), seed + 31 * (i + 1), M["rock"], cuts=9)
        m.location = (cc.x + rng.uniform(-0.12, 0.12), cc.y + rng.uniform(-0.12, 0.12), hh * 0.5 - hh * 0.25)
        m.rotation_euler = (rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), rng.uniform(0, math.tau))
        rocks.append(m)
        # a small companion stone at the cluster front
        hs = rng.uniform(0.18, 0.26)
        s = boulder(f"RockSmall{i}", (hs * 1.4, hs * 1.2, hs), seed + 77 * (i + 1), M["rock"], cuts=7)
        s.location = (cc.x + rng.uniform(0.18, 0.32), cc.y - rng.uniform(0.18, 0.32), hs * 0.5 - hs * 0.3)
        s.rotation_euler = (0, 0, rng.uniform(0, math.tau))
        rocks.append(s)
    return rocks


def dirt_skirt(M, centers_bl, radius, seed, name="Skirt"):
    """Low dirt mound disc (ground pass) under rocks / tree / car."""
    rng = random.Random(seed)
    objs = []
    for i, c in enumerate(centers_bl):
        bm = bmesh.new()
        segs = 28
        center = bm.verts.new((0, 0, 0.022))
        ring = []
        off = rng.uniform(0, 100)
        for k in range(segs):
            a = k / segs * math.tau
            rr = radius * (1.0 + 0.28 * noise.noise(Vector((math.cos(a) * 1.6 + off, math.sin(a) * 1.6, 0))))
            ring.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, -0.004)))
        for k in range(segs):
            bm.faces.new((center, ring[k], ring[(k + 1) % segs]))
        o = mesh_obj(f"{name}{i}", bm, M["dirt_dark"], smooth=True)
        o.location = (c.x, c.y, 0.0)
        objs.append(o)
    return objs


# ---------------------------------------------------------------------------
# 9. Plateau (rock-faced terrace, top = PLATEAU_Z) + integrated ramp
# ---------------------------------------------------------------------------
def build_plateau(M, ground_mat, cells, ramps, seed):
    rng = random.Random(seed)
    cellset = {tuple(c) for c in cells}
    rampset = {tuple(r["cell"]) for r in ramps}
    objs = []
    bm = bmesh.new()
    sub = 4
    for (tx, ty) in cells:
        for i in range(sub):
            for j in range(sub):
                x0 = tx + i / sub
                y0 = ty + j / sub
                vs = [bm.verts.new(grid_to_bl(x0 + dx / sub, y0 + dy / sub, PLATEAU_Z)) for (dx, dy) in ((0, 0), (1, 0), (1, 1), (0, 1))]
                bm.faces.new(vs)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    boundary = [e for e in bm.edges if e.is_boundary]
    ext = bmesh.ops.extrude_edge_only(bm, edges=boundary)
    for v in [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]:
        v.co.z = -0.03
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    top = mesh_obj("PlateauTop", bm, ground_mat)
    top.data.materials.append(M["rock"])
    for poly in top.data.polygons:
        poly.material_index = 0 if poly.normal.z > 0.5 else 1
    add_bevel(top, 0.03, 3, 40)
    objs.append(top)

    # exposed edges -> rock face boulders (skip edges shared with ramps)
    dirs = ((1, 0), (-1, 0), (0, 1), (0, -1))
    for (tx, ty) in cells:
        for dx, dy in dirs:
            nb = (tx + dx, ty + dy)
            if nb in cellset or nb in rampset:
                continue
            count = 2
            for k in range(count):
                t = (k + 0.5) / count + rng.uniform(-0.07, 0.07)
                if dx != 0:
                    ex = tx + (1.0 if dx > 0 else 0.0)
                    gx, gy = ex + dx * rng.uniform(0.04, 0.09), ty + t
                else:
                    ey = ty + (1.0 if dy > 0 else 0.0)
                    gx, gy = tx + t, ey + dy * rng.uniform(0.04, 0.09)
                hh = PLATEAU_Z * rng.uniform(1.55, 2.0)
                sx = rng.uniform(0.52, 0.64)
                b = boulder("CliffRock", (sx, rng.uniform(0.30, 0.38), hh), rng.randrange(10000), M["rock"], cuts=9, cut_d=0.80)
                p = grid_to_bl(gx, gy, 0.0)
                b.location = (p.x, p.y, hh * 0.5 - hh * 0.30)
                yaw = 0.0 if dy != 0 else math.pi / 2
                b.rotation_euler = (rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), yaw + rng.uniform(-0.25, 0.25))
                objs.append(b)

    for r in ramps:
        objs += build_ramp(M, r["cell"], r["dir"], rng)
    return objs


def build_ramp(M, cell, direction, rng):
    tx, ty = cell
    dx, dy = direction
    objs = []
    sub = 6

    def elev(fx, fy):
        if dx == 1:
            u = fx
        elif dx == -1:
            u = 1 - fx
        elif dy == 1:
            u = fy
        else:
            u = 1 - fy
        return u * PLATEAU_Z

    bm = bmesh.new()
    grid = {}
    inset = 0.10
    for i in range(sub + 1):
        for j in range(sub + 1):
            fx = i / sub
            fy = j / sub
            # lateral inset so timber edges + side stones sit inside the tile
            if dx != 0:
                fyy = inset + fy * (1 - 2 * inset)
                fxx = fx
            else:
                fxx = inset + fx * (1 - 2 * inset)
                fyy = fy
            grid[(i, j)] = bm.verts.new(grid_to_bl(tx + fxx, ty + fyy, elev(fxx, fyy) + 0.004))
    for i in range(sub):
        for j in range(sub):
            bm.faces.new((grid[(i, j)], grid[(i + 1, j)], grid[(i + 1, j + 1)], grid[(i, j + 1)]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    boundary = [e for e in bm.edges if e.is_boundary]
    ext = bmesh.ops.extrude_edge_only(bm, edges=boundary)
    for v in [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]:
        v.co.z = -0.02
    ramp = mesh_obj("Ramp", bm, M["dirt"])
    add_bevel(ramp, 0.012, 2, 40)
    objs.append(ramp)

    # timber edge logs + small side stones along both lateral edges
    for side in (inset * 0.5, 1 - inset * 0.5):
        if dx != 0:
            a = grid_to_bl(tx + 0.0, ty + side, elev(0.0, side) + 0.03)
            b = grid_to_bl(tx + 1.0, ty + side, elev(1.0, side) + 0.03)
        else:
            a = grid_to_bl(tx + side, ty + 0.0, elev(side, 0.0) + 0.03)
            b = grid_to_bl(tx + side, ty + 1.0, elev(side, 1.0) + 0.03)
        d = b - a
        log = cyl("RampLog", 0.035, d.length, (a + b) * 0.5, (0, 0, 0), M["wood"], 10)
        log.rotation_euler = d.normalized().to_track_quat("Z", "Y").to_euler()
        objs.append(log)
        for k in range(2):
            t = 0.25 + 0.5 * k + rng.uniform(-0.08, 0.08)
            p = a + d * t
            hs = rng.uniform(0.10, 0.15)
            s = boulder("RampStone", (hs * 1.5, hs * 1.3, hs), rng.randrange(10000), M["rock"], cuts=7)
            s.location = (p.x, p.y, max(0.0, p.z - 0.05))
            objs.append(s)
    return objs


# ---------------------------------------------------------------------------
# 10. Vehicle tread tracks (ground decal strips, data-driven polylines)
# ---------------------------------------------------------------------------
def mat_tread():
    mat, nb, bsdf = new_material("K_Tread")
    co = nb.coord("Object")
    uv = nb.coord("UV")
    _, v, _ = nb.sep(uv)
    dv = nb.math("ABSOLUTE", nb.math("SUBTRACT", v, 0.5))
    edge = nb.mr(dv, 0.25, 0.5, 1.0, 0.0, smooth=True)
    brk = nb.mr(nb.noise(co, 1.6, 2.0), 0.35, 0.6)
    alpha = nb.math("MULTIPLY", nb.math("MULTIPLY", edge, brk), 0.75)
    col = nb.mix(nb.mr(nb.noise(co, 5.0), 0.3, 0.7), P("dirt_dark"), P("rock_dark"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    nb.links.new(alpha, bsdf.inputs["Alpha"])
    bsdf_set(bsdf, "Roughness", 0.95)
    return mat


def ground_track(points_bl, width=0.11, gauge=0.30, name="Track"):
    """Pair of rut strips along a polyline of Blender XY points."""
    mat = cached("tread", mat_tread)
    objs = []
    for side in (-0.5, 0.5):
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new("UVMap")
        prev = None
        dist = 0.0
        rows = []
        dense = []
        for i in range(len(points_bl) - 1):
            a, b = points_bl[i], points_bl[i + 1]
            steps = max(2, int((b - a).length / 0.15))
            for s in range(steps):
                dense.append(a.lerp(b, s / steps))
        dense.append(points_bl[-1])
        for i, p in enumerate(dense):
            q = dense[min(i + 1, len(dense) - 1)] - dense[max(i - 1, 0)]
            d = Vector((q.x, q.y, 0.0)).normalized()
            perp = Vector((-d.y, d.x, 0.0))
            if prev is not None:
                dist += (p - prev).length
            prev = p
            c = p + perp * (side * gauge)
            l = bm.verts.new((c - perp * width * 0.5).to_tuple())
            r = bm.verts.new((c + perp * width * 0.5).to_tuple())
            l.co.z = r.co.z = 0.0025
            rows.append((l, r, dist))
        for i in range(len(rows) - 1):
            a, b = rows[i], rows[i + 1]
            f = bm.faces.new((a[0], b[0], b[1], a[1]))
            for loop, uvv in zip(f.loops, ((a[2], 0.0), (b[2], 0.0), (b[2], 1.0), (a[2], 1.0))):
                loop[uvl].uv = uvv
        o = mesh_obj(name, bm, mat)
        objs.append(o)
    return objs
