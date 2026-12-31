# SPDX-License-Identifier: GPL-3.0-or-later
"""Photorealistic glass cup of tea on a wooden table (Cycles, real-world meters).

Supports real CC0 photo textures, interior HDRI, and background .gltf props
passed through the `assets` dict from the Apache-2.0 EzShot core, with clean
procedural fallbacks when offline. All units are meters, Z up, tabletop z = 0.0.
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


def _clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _ensure_collection(name: str) -> bpy.types.Collection:
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    return coll


def _link(obj: bpy.types.Object, coll: bpy.types.Collection) -> bpy.types.Object:
    coll.objects.link(obj)
    return obj


def _set_input(node: bpy.types.Node, names: tuple[str, ...], value: Any) -> None:
    for name in names:
        sock = node.inputs.get(name)
        if sock is not None:
            sock.default_value = value
            return


def _smooth_mesh(mesh: bpy.types.Mesh) -> None:
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()


def _load_image_safe(path: str | None, colorspace: str = "sRGB") -> bpy.types.Image | None:
    if not path or not Path(path).is_file():
        return None
    try:
        img = bpy.data.images.load(path, check_existing=True)
        img.colorspace_settings.name = colorspace
        return img
    except Exception:
        return None


def _create_lathed_mesh(
    name: str,
    profile_rz: list[tuple[float, float]],
    segments: int = 96,
) -> bpy.types.Mesh:
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    center_verts: dict[int, bmesh.types.BMVert] = {}

    for idx, (r, z) in enumerate(profile_rz):
        if r <= 1e-6:
            center_verts[idx] = bm.verts.new((0.0, 0.0, z))
            rings.append([])
        else:
            ring = [
                bm.verts.new(
                    (
                        r * math.cos(2.0 * math.pi * s / segments),
                        r * math.sin(2.0 * math.pi * s / segments),
                        z,
                    )
                )
                for s in range(segments)
            ]
            rings.append(ring)

    for idx in range(len(profile_rz) - 1):
        r0, _ = profile_rz[idx]
        r1, _ = profile_rz[idx + 1]
        if r0 <= 1e-6 and r1 > 1e-6:
            c = center_verts[idx]
            ring = rings[idx + 1]
            for s in range(segments):
                bm.faces.new((c, ring[(s + 1) % segments], ring[s]))
        elif r0 > 1e-6 and r1 <= 1e-6:
            c = center_verts[idx + 1]
            ring = rings[idx]
            for s in range(segments):
                bm.faces.new((ring[s], ring[(s + 1) % segments], c))
        elif r0 > 1e-6 and r1 > 1e-6:
            ring_a = rings[idx]
            ring_b = rings[idx + 1]
            for s in range(segments):
                sn = (s + 1) % segments
                bm.faces.new((ring_a[s], ring_a[sn], ring_b[sn], ring_b[s]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    _smooth_mesh(mesh)
    return mesh


def _build_wood_material(
    wood_tone: str,
    base_roughness: float,
    wood_assets: dict[str, str] | None = None,
) -> bpy.types.Material:
    """Real CC0 photo wood PBR shader with subtle cup-ring wear, or procedural fallback."""
    mat = bpy.data.materials.new("EzShot_WoodTable")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(bsdf, ("Specular IOR Level",), 0.54)
    _set_input(bsdf, ("Coat Weight",), 0.22)
    _set_input(bsdf, ("Coat Roughness",), 0.20)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    diff_img = _load_image_safe((wood_assets or {}).get("diffuse"), "sRGB")
    rough_img = _load_image_safe((wood_assets or {}).get("roughness"), "Non-Color")
    norm_img = _load_image_safe((wood_assets or {}).get("normal"), "Non-Color")

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")

    offset_scale = nt.nodes.new("ShaderNodeVectorMath")
    offset_scale.operation = "SCALE"
    offset_scale.inputs["Scale"].default_value = 0.72
    comb_rand = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(obj_info.outputs["Random"], comb_rand.inputs["X"])
    nt.links.new(obj_info.outputs["Random"], comb_rand.inputs["Y"])
    nt.links.new(comb_rand.outputs["Vector"], offset_scale.inputs[0])

    # Faint lived-in circular cup ring around world origin (tea moisture patina)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_w = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_w.inputs["Vector"])
    wx2 = nt.nodes.new("ShaderNodeMath")
    wx2.operation = "MULTIPLY"
    wy2 = nt.nodes.new("ShaderNodeMath")
    wy2.operation = "MULTIPLY"
    nt.links.new(sep_w.outputs["X"], wx2.inputs[0])
    nt.links.new(sep_w.outputs["X"], wx2.inputs[1])
    nt.links.new(sep_w.outputs["Y"], wy2.inputs[0])
    nt.links.new(sep_w.outputs["Y"], wy2.inputs[1])
    wr2 = nt.nodes.new("ShaderNodeMath")
    wr2.operation = "ADD"
    nt.links.new(wx2.outputs["Value"], wr2.inputs[0])
    nt.links.new(wy2.outputs["Value"], wr2.inputs[1])
    wr = nt.nodes.new("ShaderNodeMath")
    wr.operation = "SQRT"
    nt.links.new(wr2.outputs["Value"], wr.inputs[0])

    ring_sub = nt.nodes.new("ShaderNodeMath")
    ring_sub.operation = "SUBTRACT"
    ring_sub.inputs[1].default_value = 0.047
    nt.links.new(wr.outputs["Value"], ring_sub.inputs[0])
    ring_abs = nt.nodes.new("ShaderNodeMath")
    ring_abs.operation = "ABSOLUTE"
    nt.links.new(ring_sub.outputs["Value"], ring_abs.inputs[0])
    ring_mask = nt.nodes.new("ShaderNodeMapRange")
    ring_mask.clamp = True
    ring_mask.inputs["From Min"].default_value = 0.001
    ring_mask.inputs["From Max"].default_value = 0.007
    ring_mask.inputs["To Min"].default_value = 0.30
    ring_mask.inputs["To Max"].default_value = 0.0
    nt.links.new(ring_abs.outputs["Value"], ring_mask.inputs["Value"])

    # Break up the ring slightly with fine noise so it looks organic
    wear_noise = nt.nodes.new("ShaderNodeTexNoise")
    wear_noise.inputs["Scale"].default_value = 38.0
    wear_noise.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], wear_noise.inputs["Vector"])
    ring_mod = nt.nodes.new("ShaderNodeMath")
    ring_mod.operation = "MULTIPLY"
    nt.links.new(ring_mask.outputs["Result"], ring_mod.inputs[0])
    nt.links.new(wear_noise.outputs["Fac"], ring_mod.inputs[1])

    if diff_img is not None:
        uv_add = nt.nodes.new("ShaderNodeVectorMath")
        uv_add.operation = "ADD"
        nt.links.new(texcoord.outputs["Object"], uv_add.inputs[0])
        nt.links.new(offset_scale.outputs["Vector"], uv_add.inputs[1])

        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (1.55, 1.55, 1.55)
        nt.links.new(uv_add.outputs["Vector"], mapping.inputs["Vector"])

        diff_tex = nt.nodes.new("ShaderNodeTexImage")
        diff_tex.image = diff_img
        diff_tex.projection = "BOX"
        diff_tex.projection_blend = 0.12
        nt.links.new(mapping.outputs["Vector"], diff_tex.inputs["Vector"])

        tone_val = {"warm_oak": 0.90, "walnut": 0.42, "dark_walnut": 0.26}.get(wood_tone, 0.42)
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 1.22
        hsv.inputs["Value"].default_value = tone_val
        nt.links.new(diff_tex.outputs["Color"], hsv.inputs["Color"])

        wear_mix = nt.nodes.new("ShaderNodeMix")
        wear_mix.data_type = "RGBA"
        wear_mix.blend_type = "MULTIPLY"
        wear_mix.inputs["B"].default_value = (0.55, 0.40, 0.30, 1.0)
        nt.links.new(ring_mod.outputs["Value"], wear_mix.inputs["Factor"])
        nt.links.new(hsv.outputs["Color"], wear_mix.inputs["A"])
        nt.links.new(wear_mix.outputs["Result"], bsdf.inputs["Base Color"])

        if rough_img is not None:
            rough_tex = nt.nodes.new("ShaderNodeTexImage")
            rough_tex.image = rough_img
            rough_tex.projection = "BOX"
            rough_tex.projection_blend = 0.12
            nt.links.new(mapping.outputs["Vector"], rough_tex.inputs["Vector"])

            rough_map = nt.nodes.new("ShaderNodeMapRange")
            rough_map.clamp = True
            rough_map.inputs["From Min"].default_value = 0.12
            rough_map.inputs["From Max"].default_value = 0.88
            rough_map.inputs["To Min"].default_value = max(0.14, base_roughness - 0.11)
            rough_map.inputs["To Max"].default_value = min(0.76, base_roughness + 0.28)
            nt.links.new(rough_tex.outputs["Color"], rough_map.inputs["Value"])

            ring_rough = nt.nodes.new("ShaderNodeMix")
            ring_rough.data_type = "FLOAT"
            ring_rough.inputs["B"].default_value = 0.12
            nt.links.new(ring_mod.outputs["Value"], ring_rough.inputs["Factor"])
            nt.links.new(rough_map.outputs["Result"], ring_rough.inputs["A"])
            nt.links.new(ring_rough.outputs["Result"], bsdf.inputs["Roughness"])
        else:
            _set_input(bsdf, ("Roughness",), base_roughness)

        if norm_img is not None:
            norm_tex = nt.nodes.new("ShaderNodeTexImage")
            norm_tex.image = norm_img
            norm_tex.projection = "BOX"
            norm_tex.projection_blend = 0.12
            nt.links.new(mapping.outputs["Vector"], norm_tex.inputs["Vector"])
            norm_map = nt.nodes.new("ShaderNodeNormalMap")
            norm_map.inputs["Strength"].default_value = 0.85
            nt.links.new(norm_tex.outputs["Color"], norm_map.inputs["Color"])
            nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    # Procedural fallback when CC0 assets are unavailable
    palettes = {
        "warm_oak": (
            (0.11, 0.058, 0.024, 1.0),
            (0.21, 0.118, 0.052, 1.0),
            (0.045, 0.022, 0.010, 1.0),
        ),
        "walnut": (
            (0.052, 0.024, 0.011, 1.0),
            (0.125, 0.062, 0.028, 1.0),
            (0.018, 0.008, 0.004, 1.0),
        ),
        "dark_walnut": (
            (0.026, 0.012, 0.006, 1.0),
            (0.068, 0.032, 0.014, 1.0),
            (0.010, 0.004, 0.002, 1.0),
        ),
    }
    dark_col, light_col, pore_col = palettes.get(wood_tone, palettes["walnut"])
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.6, 12.0, 10.0)
    nt.links.new(texcoord.outputs["Object"], mapping.inputs["Vector"])
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 3.2
    wave.inputs["Distortion"].default_value = 11.5
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = pore_col
    ramp.color_ramp.elements[1].color = light_col
    mid = ramp.color_ramp.elements.new(0.42)
    mid.color = dark_col
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    _set_input(bsdf, ("Roughness",), base_roughness)
    return mat


def _build_wooden_table(
    coll: bpy.types.Collection,
    scene_cfg: dict[str, Any],
    assets: dict[str, dict[str, str]] | None = None,
) -> None:
    mat = _build_wood_material(
        scene_cfg["wood_tone"],
        float(scene_cfg["wood_roughness"]),
        wood_assets=(assets or {}).get("brown_planks_09"),
    )
    rng = random.Random(42)

    plank_width = 0.165
    gap = 0.0014
    plank_length = 2.4
    plank_thickness = 0.038
    num_planks = 9
    y_start = -0.58

    for idx in range(num_planks):
        y_center = y_start + (idx + 0.5) * plank_width
        z_jitter = rng.uniform(-0.0003, 0.0003)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(
            bm,
            vec=(plank_length, plank_width - gap, plank_thickness),
            verts=bm.verts,
        )
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=0.0018,
            segments=3,
            affect="EDGES",
            clamp_overlap=True,
        )
        mesh = bpy.data.meshes.new(f"EzShot_Plank_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        _smooth_mesh(mesh)

        obj = bpy.data.objects.new(f"EzShot_Plank_{idx}", mesh)
        obj.location = (rng.uniform(-0.06, 0.06), y_center, -plank_thickness / 2.0 + z_jitter)
        obj.data.materials.append(mat)
        _link(obj, coll)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(
        bm,
        vec=(plank_length + 0.1, num_planks * plank_width + 0.1, 0.01),
        verts=bm.verts,
    )
    sub_mesh = bpy.data.meshes.new("EzShot_TableSubBase")
    bm.to_mesh(sub_mesh)
    bm.free()
    sub_mat = bpy.data.materials.new("EzShot_SubBase")
    sub_mat.use_nodes = True
    bsdf = sub_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.015, 0.01, 0.007, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.9
    sub_obj = bpy.data.objects.new("EzShot_TableSubBase", sub_mesh)
    sub_obj.location = (0.0, y_start + (num_planks * plank_width) / 2.0, -plank_thickness - 0.004)
    sub_obj.data.materials.append(sub_mat)
    _link(sub_obj, coll)


def _cup_outer_radius(z: float, height: float) -> float:
    t = max(0.0, min(1.0, z / height))
    return 0.0315 + 0.0082 * (t**0.82) + 0.0012 * math.sin(t * math.pi)


def _build_glass_material(tea_height_z: float) -> bpy.types.Material:
    mat = bpy.data.materials.new("EzShot_ClearTeaGlass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(bsdf, ("Base Color",), (0.985, 0.996, 0.990, 1.0))
    _set_input(bsdf, ("Transmission Weight",), 1.0)
    _set_input(bsdf, ("IOR",), 1.518)
    _set_input(bsdf, ("Specular IOR Level",), 0.55)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    vol_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol_abs.inputs["Color"].default_value = (0.94, 0.985, 0.96, 1.0)
    vol_abs.inputs["Density"].default_value = 2.8
    nt.links.new(vol_abs.outputs["Volume"], out.inputs["Volume"])

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(texcoord.outputs["Object"], sep.inputs["Vector"])

    band_low = nt.nodes.new("ShaderNodeMapRange")
    band_low.clamp = True
    band_low.inputs["From Min"].default_value = tea_height_z + 0.001
    band_low.inputs["From Max"].default_value = tea_height_z + 0.006
    band_low.inputs["To Min"].default_value = 0.0
    band_low.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], band_low.inputs["Value"])

    band_high = nt.nodes.new("ShaderNodeMapRange")
    band_high.clamp = True
    band_high.inputs["From Min"].default_value = tea_height_z + 0.012
    band_high.inputs["From Max"].default_value = tea_height_z + 0.022
    band_high.inputs["To Min"].default_value = 1.0
    band_high.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], band_high.inputs["Value"])

    band_mask = nt.nodes.new("ShaderNodeMath")
    band_mask.operation = "MULTIPLY"
    nt.links.new(band_low.outputs["Result"], band_mask.inputs[0])
    nt.links.new(band_high.outputs["Result"], band_mask.inputs[1])

    mist_noise = nt.nodes.new("ShaderNodeTexNoise")
    mist_noise.inputs["Scale"].default_value = 180.0
    mist_noise.inputs["Detail"].default_value = 6.0
    nt.links.new(texcoord.outputs["Object"], mist_noise.inputs["Vector"])

    micro_noise = nt.nodes.new("ShaderNodeTexNoise")
    micro_noise.inputs["Scale"].default_value = 45.0
    micro_noise.inputs["Detail"].default_value = 4.0
    nt.links.new(texcoord.outputs["Object"], micro_noise.inputs["Vector"])

    base_rough = nt.nodes.new("ShaderNodeMapRange")
    base_rough.clamp = True
    base_rough.inputs["To Min"].default_value = 0.006
    base_rough.inputs["To Max"].default_value = 0.018
    nt.links.new(micro_noise.outputs["Fac"], base_rough.inputs["Value"])

    mist_amount = nt.nodes.new("ShaderNodeMath")
    mist_amount.operation = "MULTIPLY"
    nt.links.new(band_mask.outputs["Value"], mist_amount.inputs[0])
    nt.links.new(mist_noise.outputs["Fac"], mist_amount.inputs[1])

    mist_scale = nt.nodes.new("ShaderNodeMapRange")
    mist_scale.clamp = True
    mist_scale.inputs["From Min"].default_value = 0.35
    mist_scale.inputs["From Max"].default_value = 0.85
    mist_scale.inputs["To Min"].default_value = 0.0
    mist_scale.inputs["To Max"].default_value = 0.075
    nt.links.new(mist_amount.outputs["Value"], mist_scale.inputs["Value"])

    rough_add = nt.nodes.new("ShaderNodeMath")
    rough_add.operation = "ADD"
    rough_add.use_clamp = True
    nt.links.new(base_rough.outputs["Result"], rough_add.inputs[0])
    nt.links.new(mist_scale.outputs["Result"], rough_add.inputs[1])
    nt.links.new(rough_add.outputs["Value"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.012
    bump.inputs["Distance"].default_value = 0.0002
    nt.links.new(micro_noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_tea_material(absorption_density: float, scatter_density: float) -> bpy.types.Material:
    mat = bpy.data.materials.new("EzShot_SteepedTea")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(bsdf, ("Base Color",), (1.0, 1.0, 1.0, 1.0))
    _set_input(bsdf, ("Transmission Weight",), 1.0)
    _set_input(bsdf, ("IOR",), 1.333)
    _set_input(bsdf, ("Roughness",), 0.012)
    _set_input(bsdf, ("Specular IOR Level",), 0.5)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    vol_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol_abs.inputs["Color"].default_value = (0.78, 0.29, 0.022, 1.0)
    vol_abs.inputs["Density"].default_value = absorption_density

    if scatter_density > 0.01:
        vol_sct = nt.nodes.new("ShaderNodeVolumeScatter")
        vol_sct.inputs["Color"].default_value = (0.85, 0.36, 0.05, 1.0)
        vol_sct.inputs["Density"].default_value = scatter_density
        vol_sct.inputs["Anisotropy"].default_value = 0.72
        vol_add = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(vol_abs.outputs["Volume"], vol_add.inputs[0])
        nt.links.new(vol_sct.outputs["Volume"], vol_add.inputs[1])
        nt.links.new(vol_add.outputs["Shader"], out.inputs["Volume"])
    else:
        nt.links.new(vol_abs.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_handle(
    coll: bpy.types.Collection,
    height: float,
    glass_mat: bpy.types.Material,
    wall_thick: float,
) -> bpy.types.Object:
    z_top = height * 0.77
    z_bot = height * 0.25
    r_top = _cup_outer_radius(z_top, height) - wall_thick * 0.55
    r_bot = _cup_outer_radius(z_bot, height) - wall_thick * 0.55

    curve_pts = [
        Vector((r_top, 0.0, z_top)),
        Vector((r_top + 0.022, 0.0, z_top + 0.004)),
        Vector((r_top + 0.030, 0.0, (z_top + z_bot) * 0.54)),
        Vector((r_bot + 0.025, 0.0, z_bot + 0.002)),
        Vector((r_bot, 0.0, z_bot)),
    ]

    def _bezier(pts: list[Vector], t: float) -> Vector:
        n = len(pts) - 1
        acc = Vector((0.0, 0.0, 0.0))
        for i, p in enumerate(pts):
            coeff = math.comb(n, i) * ((1.0 - t) ** (n - i)) * (t**i)
            acc += p * coeff
        return acc

    steps = 36
    ring_segs = 18
    rx = 0.0042
    ry = 0.0060

    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(steps + 1):
        t = i / steps
        pos = _bezier(curve_pts, t)
        dt = 0.005
        p_prev = _bezier(curve_pts, max(0.0, t - dt))
        p_next = _bezier(curve_pts, min(1.0, t + dt))
        tangent = (p_next - p_prev).normalized()
        side = Vector((0.0, 1.0, 0.0))
        normal = tangent.cross(side).normalized()
        flare = 1.0 + 0.35 * ((2.0 * abs(t - 0.5)) ** 4)
        ring = []
        for s in range(ring_segs):
            ang = 2.0 * math.pi * s / ring_segs
            pt = pos + normal * (rx * flare * math.cos(ang)) + side * (ry * math.sin(ang))
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    for i in range(steps):
        ra = rings[i]
        rb = rings[i + 1]
        for s in range(ring_segs):
            sn = (s + 1) % ring_segs
            bm.faces.new((ra[s], ra[sn], rb[sn], rb[s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("EzShot_CupHandle")
    bm.to_mesh(mesh)
    bm.free()
    _smooth_mesh(mesh)

    obj = bpy.data.objects.new("EzShot_CupHandle", mesh)
    obj.data.materials.append(glass_mat)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(-22.0)))
    return _link(obj, coll)


def _build_cup_and_tea(coll: bpy.types.Collection, scene_cfg: dict[str, Any]) -> float:
    height = 0.096
    base_thick = 0.0125
    wall_thick = float(scene_cfg["glass_thickness_mm"]) / 1000.0
    tea_level = float(scene_cfg["tea_level"])
    tea_z = base_thick + (height - base_thick) * tea_level

    profile: list[tuple[float, float]] = [
        (0.0, 0.0012),
        (0.016, 0.0008),
        (0.0255, 0.0000),
        (0.0298, 0.0000),
        (0.0312, 0.0012),
        (0.0318, 0.0040),
    ]
    n_wall = 28
    for i in range(1, n_wall):
        z = 0.0040 + (height - 0.0040 - 0.0022) * (i / n_wall)
        profile.append((_cup_outer_radius(z, height), z))

    lip_outer_r = _cup_outer_radius(height - 0.0018, height)
    lip_inner_r = lip_outer_r - wall_thick
    lip_mid_r = 0.5 * (lip_outer_r + lip_inner_r)
    lip_rad = 0.5 * wall_thick
    for k in range(7):
        ang = math.pi * (k / 6.0)
        profile.append(
            (lip_mid_r + lip_rad * math.cos(ang), height - 0.0018 + lip_rad * math.sin(ang))
        )

    for i in range(n_wall - 1, -1, -1):
        z = base_thick + (height - 0.0018 - base_thick) * (i / n_wall)
        inner_r = _cup_outer_radius(z, height) - wall_thick
        if i == 0:
            profile.append((inner_r - 0.0028, base_thick + 0.0024))
            profile.append((inner_r - 0.0070, base_thick + 0.0004))
        else:
            profile.append((inner_r, z))
    profile.append((0.0, base_thick))

    glass_mat = _build_glass_material(tea_z)
    cup_mesh = _create_lathed_mesh("EzShot_GlassCup", profile, segments=96)
    cup_obj = bpy.data.objects.new("EzShot_GlassCup", cup_mesh)
    cup_obj.data.materials.append(glass_mat)
    _link(cup_obj, coll)

    if scene_cfg.get("glass_has_handle", True):
        _build_handle(coll, height, glass_mat, wall_thick)

    overlap = 0.00018
    tea_profile: list[tuple[float, float]] = [(0.0, base_thick - 0.0001)]
    r_inner_bot = _cup_outer_radius(base_thick + 0.002, height) - wall_thick + overlap
    tea_profile.append((r_inner_bot - 0.004, base_thick + 0.0002))
    tea_profile.append((r_inner_bot, base_thick + 0.003))

    for i in range(1, 14):
        z = (base_thick + 0.003) + (tea_z - (base_thick + 0.003)) * (i / 13.0)
        tea_profile.append((_cup_outer_radius(z, height) - wall_thick + overlap, z))

    r_top = _cup_outer_radius(tea_z, height) - wall_thick + overlap
    meniscus_rise = 0.0019
    for k in range(1, 9):
        frac = k / 8.0
        r = r_top - 0.0038 * frac
        z = tea_z + meniscus_rise * ((1.0 - frac) ** 2.6)
        tea_profile.append((r, z))

    for k in range(1, 10):
        frac = k / 9.0
        r = (r_top - 0.0038) * (1.0 - frac)
        ripple = 0.00014 * math.sin(frac * math.pi * 3.0)
        tea_profile.append((r, tea_z + ripple))
    tea_profile.append((0.0, tea_z + 0.00008))

    tea_mat = _build_tea_material(
        absorption_density=float(scene_cfg["tea_absorption_density"]),
        scatter_density=float(scene_cfg["tea_scatter_density"]),
    )
    tea_mesh = _create_lathed_mesh("EzShot_TeaLiquid", tea_profile, segments=96)
    tea_obj = bpy.data.objects.new("EzShot_TeaLiquid", tea_mesh)
    tea_obj.data.materials.append(tea_mat)
    _link(tea_obj, coll)

    bubble_mat = bpy.data.materials.new("EzShot_TeaBubble")
    bubble_mat.use_nodes = True
    bsdf = bubble_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_input(bsdf, ("Base Color",), (0.98, 0.85, 0.62, 1.0))
        _set_input(bsdf, ("Transmission Weight",), 0.72)
        _set_input(bsdf, ("Roughness",), 0.08)
        _set_input(bsdf, ("IOR",), 1.33)
        _set_input(bsdf, ("Coat Weight",), 0.5)

    rng = random.Random(101)
    bubble_bm = bmesh.new()
    for base_ang in (math.radians(35), math.radians(155), math.radians(248)):
        for _ in range(9):
            ang = base_ang + rng.gauss(0.0, 0.16)
            rad = r_top - rng.uniform(0.0012, 0.0038)
            size = rng.uniform(0.00045, 0.00115)
            mat_loc = Matrix.Translation(
                (rad * math.cos(ang), rad * math.sin(ang), tea_z + 0.00045)
            ) @ Matrix.Diagonal((size, size, size * 0.62, 1.0))
            bmesh.ops.create_icosphere(bubble_bm, subdivisions=2, radius=1.0, matrix=mat_loc)
    b_mesh = bpy.data.meshes.new("EzShot_RimBubbles")
    bubble_bm.to_mesh(b_mesh)
    bubble_bm.free()
    _smooth_mesh(b_mesh)
    b_obj = bpy.data.objects.new("EzShot_RimBubbles", b_mesh)
    b_obj.data.materials.append(bubble_mat)
    _link(b_obj, coll)
    return tea_z


def _build_teaspoon(coll: bpy.types.Collection) -> None:
    """Sculpt a thin-walled stamped stainless-steel teaspoon with deep concave bowl."""
    mat = bpy.data.materials.new("EzShot_BrushedSteel")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        _set_input(bsdf, ("Base Color",), (0.80, 0.79, 0.77, 1.0))
        _set_input(bsdf, ("Metallic",), 1.0)
        texcoord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (12.0, 120.0, 12.0)
        nt.links.new(texcoord.outputs["Object"], mapping.inputs["Vector"])
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 3.8
        noise.inputs["Detail"].default_value = 7.0
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 0.14
        mr.inputs["To Max"].default_value = 0.29
        nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # Build continuous single-sheet loft from spoon tip (s=0) through bowl, neck, and handle (s=1)
    # x spans -0.068 (bowl tip) to +0.068 (handle end); SOLIDIFY + SUBSURF add 1.0mm rim.
    u_steps = 38
    v_steps = 12
    bm = bmesh.new()
    rows: list[list[bmesh.types.BMVert]] = []

    for i in range(u_steps + 1):
        u = i / u_steps
        x = -0.068 + 0.136 * u
        if u <= 0.34:
            # Elliptical concave spoon bowl (deep stamped scoop)
            bu = (u / 0.34) * 2.0 - 1.0  # -1 at tip, +1 at bowl/neck transition
            oval = math.sqrt(max(0.0, 1.0 - (bu**2)))
            half_w = 0.0138 * (oval**0.88) + 0.0006
            # Spine curve: bottom of bowl rests at z = 0.0009 (so solidify bottom sits at z = 0.0)
            center_z = 0.0010 + 0.0068 * ((bu * 0.85) ** 2)
            cup_depth = 0.0056 * (oval**1.15)
        elif u <= 0.50:
            # Graceful narrow curved neck rising slightly over the table
            tu = (u - 0.34) / 0.16
            smooth = tu * tu * (3.0 - 2.0 * tu)
            half_w = 0.0036 * (1.0 - 0.42 * math.sin(tu * math.pi)) + 0.0006
            center_z = 0.0059 + 0.0030 * math.sin(tu * math.pi * 0.85) - 0.0020 * smooth
            cup_depth = 0.0006 * (1.0 - smooth)
        else:
            # Gently arched contoured teardrop handle touching table at tail
            tu = (u - 0.50) / 0.50
            end_taper = math.sqrt(max(0.0, 1.0 - max(0.0, (tu - 0.86) / 0.14) ** 2))
            half_w = (0.0026 + 0.0038 * (tu**1.35)) * max(0.18, end_taper)
            center_z = 0.0052 * ((1.0 - tu) ** 1.35) + 0.0010 + 0.0018 * math.sin(tu * math.pi)
            cup_depth = -0.00045 * math.sin(tu * math.pi)  # subtle crowned handle ridge

        row: list[bmesh.types.BMVert] = []
        for j in range(v_steps + 1):
            v = (j / v_steps) * 2.0 - 1.0  # -1..+1 across spoon width
            y = half_w * v
            # Concave bowl / subtle crowned handle cross-section
            z = center_z + cup_depth * (v**2)
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)

    for i in range(u_steps):
        for j in range(v_steps):
            bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("EzShot_Teaspoon")
    bm.to_mesh(mesh)
    bm.free()
    _smooth_mesh(mesh)

    obj = bpy.data.objects.new("EzShot_Teaspoon", mesh)
    obj.location = (-0.095, 0.012, 0.0)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(114.0)))
    obj.data.materials.append(mat)

    solid = obj.modifiers.new("Solidify", "SOLIDIFY")
    solid.thickness = 0.0010
    solid.offset = -1.0
    subsurf = obj.modifiers.new("Subsurf", "SUBSURF")
    subsurf.levels = 2
    subsurf.render_levels = 2
    _link(obj, coll)


def _build_steam(
    coll: bpy.types.Collection,
    tea_z: float,
    steam_density: float,
    at_seconds: float,
) -> None:
    """Create organically curling backlit hot-tea steam wisps (no straight stripes)."""
    if steam_density <= 0.001:
        return

    vol_height = 0.21
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=36,
        radius1=0.042,
        radius2=0.105,
        depth=vol_height,
    )
    mesh = bpy.data.meshes.new("EzShot_SteamVolume")
    bm.to_mesh(mesh)
    bm.free()
    _smooth_mesh(mesh)

    obj = bpy.data.objects.new("EzShot_SteamVolume", mesh)
    obj.location = (0.012, 0.0, tea_z + vol_height * 0.5 + 0.007)
    obj.visible_shadow = False

    mat = bpy.data.materials.new("EzShot_SteamMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (1.0, 0.96, 0.90, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.56
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(texcoord.outputs["Generated"], sep.inputs["Vector"])

    # Height-scaled organic curl + cross-breeze drift (breaks vertical straightness)
    drift_noise = nt.nodes.new("ShaderNodeTexNoise")
    drift_noise.inputs["Scale"].default_value = 2.6
    drift_noise.inputs["Detail"].default_value = 4.0
    drift_noise.inputs["Distortion"].default_value = 1.9
    nt.links.new(texcoord.outputs["Generated"], drift_noise.inputs["Vector"])

    z_pow = nt.nodes.new("ShaderNodeMath")
    z_pow.operation = "POWER"
    z_pow.inputs[1].default_value = 1.45
    nt.links.new(sep.outputs["Z"], z_pow.inputs[0])

    # Sine curl along height
    z_freq = nt.nodes.new("ShaderNodeMath")
    z_freq.operation = "MULTIPLY"
    z_freq.inputs[1].default_value = 7.2
    nt.links.new(sep.outputs["Z"], z_freq.inputs[0])
    z_sin = nt.nodes.new("ShaderNodeMath")
    z_sin.operation = "SINE"
    nt.links.new(z_freq.outputs["Value"], z_sin.inputs[0])
    curl_amp = nt.nodes.new("ShaderNodeMath")
    curl_amp.operation = "MULTIPLY"
    nt.links.new(z_sin.outputs["Value"], curl_amp.inputs[0])
    nt.links.new(z_pow.outputs["Value"], curl_amp.inputs[1])

    curl_scale = nt.nodes.new("ShaderNodeMath")
    curl_scale.operation = "MULTIPLY"
    curl_scale.inputs[1].default_value = 0.16
    nt.links.new(curl_amp.outputs["Value"], curl_scale.inputs[0])

    # Gentle breeze lean to the right
    breeze = nt.nodes.new("ShaderNodeMath")
    breeze.operation = "MULTIPLY"
    breeze.inputs[1].default_value = 0.14
    nt.links.new(z_pow.outputs["Value"], breeze.inputs[0])

    # Center coordinates with curl & drift offset
    dx_raw = nt.nodes.new("ShaderNodeMath")
    dx_raw.operation = "SUBTRACT"
    dx_raw.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], dx_raw.inputs[0])
    dx_curl = nt.nodes.new("ShaderNodeMath")
    dx_curl.operation = "SUBTRACT"
    nt.links.new(dx_raw.outputs["Value"], dx_curl.inputs[0])
    nt.links.new(curl_scale.outputs["Value"], dx_curl.inputs[1])
    dx = nt.nodes.new("ShaderNodeMath")
    dx.operation = "SUBTRACT"
    nt.links.new(dx_curl.outputs["Value"], dx.inputs[0])
    nt.links.new(breeze.outputs["Value"], dx.inputs[1])

    dy = nt.nodes.new("ShaderNodeMath")
    dy.operation = "SUBTRACT"
    dy.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["Y"], dy.inputs[0])

    dx2 = nt.nodes.new("ShaderNodeMath")
    dx2.operation = "MULTIPLY"
    dy2 = nt.nodes.new("ShaderNodeMath")
    dy2.operation = "MULTIPLY"
    nt.links.new(dx.outputs["Value"], dx2.inputs[0])
    nt.links.new(dx.outputs["Value"], dx2.inputs[1])
    nt.links.new(dy.outputs["Value"], dy2.inputs[0])
    nt.links.new(dy.outputs["Value"], dy2.inputs[1])
    r2 = nt.nodes.new("ShaderNodeMath")
    r2.operation = "ADD"
    nt.links.new(dx2.outputs["Value"], r2.inputs[0])
    nt.links.new(dy2.outputs["Value"], r2.inputs[1])

    rad_fade = nt.nodes.new("ShaderNodeMapRange")
    rad_fade.clamp = True
    rad_fade.interpolation_type = "SMOOTHSTEP"
    rad_fade.inputs["From Min"].default_value = 0.015
    rad_fade.inputs["From Max"].default_value = 0.19
    rad_fade.inputs["To Min"].default_value = 1.0
    rad_fade.inputs["To Max"].default_value = 0.0
    nt.links.new(r2.outputs["Value"], rad_fade.inputs["Value"])

    z_in = nt.nodes.new("ShaderNodeMapRange")
    z_in.clamp = True
    z_in.inputs["From Min"].default_value = 0.0
    z_in.inputs["From Max"].default_value = 0.14
    z_in.inputs["To Min"].default_value = 0.0
    z_in.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], z_in.inputs["Value"])

    z_out = nt.nodes.new("ShaderNodeMapRange")
    z_out.clamp = True
    z_out.interpolation_type = "SMOOTHSTEP"
    z_out.inputs["From Min"].default_value = 0.25
    z_out.inputs["From Max"].default_value = 0.96
    z_out.inputs["To Min"].default_value = 1.0
    z_out.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], z_out.inputs["Value"])

    z_fade = nt.nodes.new("ShaderNodeMath")
    z_fade.operation = "MULTIPLY"
    nt.links.new(z_in.outputs["Result"], z_fade.inputs[0])
    nt.links.new(z_out.outputs["Result"], z_fade.inputs[1])

    mask = nt.nodes.new("ShaderNodeMath")
    mask.operation = "MULTIPLY"
    nt.links.new(rad_fade.outputs["Result"], mask.inputs[0])
    nt.links.new(z_fade.outputs["Value"], mask.inputs[1])

    # Warped 3D swirling wisp texture
    warp_add = nt.nodes.new("ShaderNodeVectorMath")
    warp_add.operation = "ADD"
    drift_scale = nt.nodes.new("ShaderNodeVectorMath")
    drift_scale.operation = "SCALE"
    drift_scale.inputs["Scale"].default_value = 0.42
    nt.links.new(drift_noise.outputs["Color"], drift_scale.inputs[0])
    nt.links.new(texcoord.outputs["Generated"], warp_add.inputs[0])
    nt.links.new(drift_scale.outputs["Vector"], warp_add.inputs[1])

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.name = "EzShot_SteamMapping"
    mapping.inputs["Location"].default_value = (0.0, 0.0, -at_seconds * 0.40)
    mapping.inputs["Scale"].default_value = (3.1, 3.1, 2.2)
    nt.links.new(warp_add.outputs["Vector"], mapping.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.6
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.64
    noise.inputs["Distortion"].default_value = 2.4
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    wisp_ramp = nt.nodes.new("ShaderNodeMapRange")
    wisp_ramp.clamp = True
    wisp_ramp.inputs["From Min"].default_value = 0.56
    wisp_ramp.inputs["From Max"].default_value = 0.85
    wisp_ramp.inputs["To Min"].default_value = 0.0
    wisp_ramp.inputs["To Max"].default_value = steam_density * 3.8
    nt.links.new(noise.outputs["Fac"], wisp_ramp.inputs["Value"])

    density_out = nt.nodes.new("ShaderNodeMath")
    density_out.operation = "MULTIPLY"
    nt.links.new(mask.outputs["Value"], density_out.inputs[0])
    nt.links.new(wisp_ramp.outputs["Result"], density_out.inputs[1])
    nt.links.new(density_out.outputs["Value"], vol.inputs["Density"])

    obj.data.materials.append(mat)
    _link(obj, coll)


def _import_gltf_prop(
    coll: bpy.types.Collection,
    gltf_path: str | None,
    location: tuple[float, float, float],
    target_height: float,
    rotation_z_deg: float = 0.0,
) -> None:
    """Import a CC0 .gltf model, normalize its height, and seat its bottom cleanly on z."""
    if not gltf_path or not Path(gltf_path).is_file():
        return
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=gltf_path)
    except Exception:
        return
    imported = [obj for obj in bpy.data.objects if obj not in before]
    if not imported:
        return

    # Compute combined world bounding box across mesh objects
    meshes = [o for o in imported if o.type == "MESH"]
    if not meshes:
        return
    bpy.context.view_layer.update()
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    for m in meshes:
        for corner in m.bound_box:
            wc = m.matrix_world @ Vector(corner)
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
    height = max(zs) - min(zs)
    if height <= 1e-5:
        return
    scale = target_height / height
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    min_z = min(zs)

    parent = bpy.data.objects.new(f"EzShot_Prop_{Path(gltf_path).stem}", None)
    _link(parent, coll)
    for o in imported:
        if o.parent is None:
            o.parent = parent
    parent.scale = (scale, scale, scale)
    parent.rotation_euler = Euler((0.0, 0.0, math.radians(rotation_z_deg)))
    parent.location = (
        location[0] - cx * scale,
        location[1] - cy * scale,
        location[2] - min_z * scale,
    )


def _build_room_and_window(
    coll: bpy.types.Collection,
    light_cfg: dict[str, Any],
    assets: dict[str, dict[str, str]] | None = None,
) -> None:
    """Create a real CC0 clay-plaster interior wall, background props, and window mullions."""
    plaster_assets = (assets or {}).get("clay_plaster")
    plaster_mat = bpy.data.materials.new("EzShot_WarmPlaster")
    plaster_mat.use_nodes = True
    nt = plaster_mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        diff_img = _load_image_safe((plaster_assets or {}).get("diffuse"), "sRGB")
        rough_img = _load_image_safe((plaster_assets or {}).get("roughness"), "Non-Color")
        norm_img = _load_image_safe((plaster_assets or {}).get("normal"), "Non-Color")
        texcoord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (1.8, 1.8, 1.8)
        nt.links.new(texcoord.outputs["Object"], mapping.inputs["Vector"])

        if diff_img is not None:
            dtex = nt.nodes.new("ShaderNodeTexImage")
            dtex.image = diff_img
            dtex.projection = "BOX"
            nt.links.new(mapping.outputs["Vector"], dtex.inputs["Vector"])
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Value"].default_value = 0.42
            hsv.inputs["Saturation"].default_value = 0.85
            nt.links.new(dtex.outputs["Color"], hsv.inputs["Color"])
            nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            _set_input(bsdf, ("Base Color",), (0.09, 0.075, 0.062, 1.0))

        if rough_img is not None:
            rtex = nt.nodes.new("ShaderNodeTexImage")
            rtex.image = rough_img
            rtex.projection = "BOX"
            nt.links.new(mapping.outputs["Vector"], rtex.inputs["Vector"])
            nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
        else:
            _set_input(bsdf, ("Roughness",), 0.90)

        if norm_img is not None:
            ntex = nt.nodes.new("ShaderNodeTexImage")
            ntex.image = norm_img
            ntex.projection = "BOX"
            nt.links.new(mapping.outputs["Vector"], ntex.inputs["Vector"])
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = 0.5
            nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # Warm textured back plaster wall
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(6.5, 0.1, 3.6), verts=bm.verts)
    wall_mesh = bpy.data.meshes.new("EzShot_BackWall")
    bm.to_mesh(wall_mesh)
    bm.free()
    wall_obj = bpy.data.objects.new("EzShot_BackWall", wall_mesh)
    wall_obj.location = (0.0, 2.25, 1.05)
    wall_obj.data.materials.append(plaster_mat)
    _link(wall_obj, coll)

    # Real CC0 out-of-focus background props on the far edge of the wooden table
    vase_gltf = ((assets or {}).get("ceramic_vase_02") or {}).get("gltf")
    plant_gltf = ((assets or {}).get("potted_plant_02") or {}).get("gltf")
    _import_gltf_prop(
        coll, vase_gltf, location=(-0.21, 0.72, 0.0), target_height=0.155, rotation_z_deg=24.0
    )
    _import_gltf_prop(
        coll, plant_gltf, location=(0.155, 0.78, 0.0), target_height=0.35, rotation_z_deg=-35.0
    )

    # Window mullions (gobo bars casting soft window shadows)
    az = math.radians(float(light_cfg["key_azimuth_deg"]))
    el = math.radians(float(light_cfg["key_elevation_deg"]))
    dist = 1.40
    key_dir = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    win_center = key_dir * dist + Vector((0.0, 0.0, 0.06))
    rot_quat = (-key_dir).to_track_quat("-Z", "Y")

    if light_cfg.get("window_mullions", True):
        gobo_mat = bpy.data.materials.new("EzShot_WindowMullion")
        gobo_mat.use_nodes = True
        g_bsdf = gobo_mat.node_tree.nodes.get("Principled BSDF")
        if g_bsdf:
            _set_input(g_bsdf, ("Base Color",), (0.03, 0.022, 0.018, 1.0))
            _set_input(g_bsdf, ("Roughness",), 0.8)

        gobo_pos = key_dir * 0.92 + Vector((0.0, 0.0, 0.06))
        for bar_name, scale, local_offset in (
            ("Mullion_V", (0.048, 0.95, 0.02), Vector((0.09, 0.0, 0.0))),
            ("Mullion_H", (0.95, 0.045, 0.02), Vector((0.0, -0.02, 0.0))),
        ):
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
            m = bpy.data.meshes.new(bar_name)
            bm.to_mesh(m)
            bm.free()
            obj = bpy.data.objects.new(bar_name, m)
            obj.location = gobo_pos + (rot_quat @ local_offset)
            obj.rotation_euler = rot_quat.to_euler()
            obj.data.materials.append(gobo_mat)
            _link(obj, coll)

    card_mat = bpy.data.materials.new("EzShot_WindowSkyCard")
    card_mat.use_nodes = True
    nt = card_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    bb = nt.nodes.new("ShaderNodeBlackbody")
    bb.inputs["Temperature"].default_value = float(light_cfg["key_temp_k"]) + 350.0
    emit.inputs["Strength"].default_value = 0.95
    nt.links.new(bb.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.52)
    card_mesh = bpy.data.meshes.new("EzShot_WindowCard")
    bm.to_mesh(card_mesh)
    bm.free()
    card_obj = bpy.data.objects.new("EzShot_WindowCard", card_mesh)
    card_obj.location = win_center + key_dir * 0.28
    card_obj.rotation_euler = rot_quat.to_euler()
    card_obj.visible_shadow = False
    card_obj.data.materials.append(card_mat)
    _link(card_obj, coll)


def _add_blackbody_area_light(
    coll: bpy.types.Collection,
    name: str,
    location: Vector,
    target: Vector,
    energy: float,
    temp_k: float,
    size_m: float,
    spread_deg: float = 110.0,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.shape = "RECTANGLE"
    ldata.size = size_m
    ldata.size_y = size_m * 1.15
    ldata.energy = energy
    if hasattr(ldata, "spread"):
        ldata.spread = math.radians(spread_deg)
    ldata.use_nodes = True
    nt = ldata.node_tree
    emit = nt.nodes.get("Emission")
    if emit is not None:
        bb = nt.nodes.new("ShaderNodeBlackbody")
        bb.inputs["Temperature"].default_value = temp_k
        nt.links.new(bb.outputs["Color"], emit.inputs["Color"])

    obj = bpy.data.objects.new(name, ldata)
    obj.location = location
    direction = target - location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return _link(obj, coll)


def _setup_lighting(
    coll: bpy.types.Collection,
    light_cfg: dict[str, Any],
    assets: dict[str, dict[str, str]] | None = None,
) -> None:
    target = Vector((0.0, 0.0, 0.052))

    # Real CC0 interior HDRI for natural room reflections and soft ambient depth
    world = bpy.data.worlds.new("EzShot_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    hdri_path = ((assets or {}).get("comfy_cafe") or {}).get("hdri")
    hdri_img = _load_image_safe(hdri_path, "Linear Rec.709") if hdri_path else None
    if hdri_img is None and hdri_path:
        hdri_img = _load_image_safe(hdri_path, "Non-Color")

    if hdri_img is not None:
        texcoord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(125.0))
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = hdri_img
        nt.links.new(texcoord.outputs["Generated"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.10
    else:
        bg.inputs["Color"].default_value = (0.045, 0.062, 0.095, 1.0)
        bg.inputs["Strength"].default_value = float(light_cfg["ambient_strength"])

    az = math.radians(float(light_cfg["key_azimuth_deg"]))
    el = math.radians(float(light_cfg["key_elevation_deg"]))
    key_dir = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    key_loc = key_dir * 1.40 + Vector((0.0, 0.0, 0.06))

    _add_blackbody_area_light(
        coll,
        "EzShot_KeyWindowSun",
        key_loc,
        target,
        energy=float(light_cfg["key_energy"]),
        temp_k=float(light_cfg["key_temp_k"]),
        size_m=float(light_cfg["key_size_m"]),
        spread_deg=44.0,
    )

    # Gentle warm bounce illuminating plaster wall & background props for room depth
    _add_blackbody_area_light(
        coll,
        "EzShot_BgDepthFill",
        Vector((0.85, 0.35, 0.72)),
        Vector((-0.05, 1.45, 0.22)),
        energy=7.5,
        temp_k=3900.0,
        size_m=0.95,
        spread_deg=115.0,
    )

    fill_az = az + math.radians(155.0)
    fill_loc = Vector((math.sin(fill_az) * 1.45, -math.cos(fill_az) * 1.45, 0.68))
    _add_blackbody_area_light(
        coll,
        "EzShot_CoolSkyFill",
        fill_loc,
        target,
        energy=float(light_cfg["fill_energy"]),
        temp_k=float(light_cfg["fill_temp_k"]),
        size_m=1.25,
        spread_deg=140.0,
    )

    rim_az = az + math.radians(-85.0)
    rim_loc = Vector((math.sin(rim_az) * 1.05, -math.cos(rim_az) * 1.05, 0.44))
    _add_blackbody_area_light(
        coll,
        "EzShot_GlassRim",
        rim_loc,
        Vector((0.0, 0.0, 0.068)),
        energy=float(light_cfg["rim_energy"]),
        temp_k=float(light_cfg["key_temp_k"]) + 600.0,
        size_m=0.35,
        spread_deg=70.0,
    )


def _setup_camera(
    coll: bpy.types.Collection,
    cam_cfg: dict[str, Any],
    duration_seconds: float,
    at_seconds: float,
) -> bpy.types.Object:
    t = 0.0 if duration_seconds <= 0 else max(0.0, min(1.0, at_seconds / duration_seconds))
    ease = t * t * (3.0 - 2.0 * t)
    p0 = Vector(cam_cfg["start_pos"])
    p1 = Vector(cam_cfg["end_pos"])
    pos = p0.lerp(p1, ease)
    target = Vector(cam_cfg["target"])

    cam_data = bpy.data.cameras.new("EzShot_Camera")
    cam_data.lens = float(cam_cfg["lens_mm"])
    cam_data.sensor_width = float(cam_cfg["sensor_width_mm"])
    cam_data.clip_start = 0.01
    cam_data.clip_end = 50.0
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = float(cam_cfg["f_stop"])
    focus_dist = (target - pos).length + float(cam_cfg["focus_offset_m"])
    cam_data.dof.focus_distance = max(0.08, focus_dist)

    cam_obj = bpy.data.objects.new("EzShot_Camera", cam_data)
    cam_obj.location = pos
    cam_obj.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = _link(cam_obj, coll)
    return cam_obj


def _setup_compositor_and_color(
    scene: bpy.types.Scene,
    grade_cfg: dict[str, Any],
    profile: dict[str, Any],
) -> None:
    scene.view_settings.view_transform = grade_cfg["view_transform"]
    try:
        scene.view_settings.look = grade_cfg["look"]
    except TypeError:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = float(grade_cfg["exposure"])
    scene.view_settings.gamma = 1.0

    if not profile.get("compositor_polish", False):
        return
    glare_mix = float(grade_cfg.get("glare_mix", 0.0))
    if glare_mix <= 0.0:
        return
    try:
        if hasattr(scene, "use_nodes"):
            scene.use_nodes = True
        tree = getattr(scene, "node_tree", None)
        if tree is None:
            return
        tree.nodes.clear()
        rl = tree.nodes.new("CompositorNodeRLayers")
        glare = tree.nodes.new("CompositorNodeGlare")
        glare.glare_type = "FOG_GLOW"
        glare.quality = "HIGH"
        glare.mix = glare_mix - 1.0
        glare.threshold = 1.6
        glare.size = 7
        comp = tree.nodes.new("CompositorNodeComposite")
        tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
        tree.links.new(glare.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass


def _resolve_eevee_engine_id() -> str:
    enum_items = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    ids = {item.identifier for item in enum_items}
    return "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in ids else "BLENDER_EEVEE"


def _configure_eevee_materials() -> None:
    for mat in bpy.data.materials:
        if mat.name in {"EzShot_ClearTeaGlass", "EzShot_SteepedTea", "EzShot_TeaBubble"}:
            if hasattr(mat, "use_raytrace_refraction"):
                mat.use_raytrace_refraction = True
            if hasattr(mat, "surface_render_method"):
                try:
                    mat.surface_render_method = "DITHERED"
                except TypeError:
                    pass


def _configure_render_engine(scene: bpy.types.Scene, profile: dict[str, Any], fps: int) -> None:
    mode = str(profile.get("engine", "cycles"))
    if mode == "eevee":
        scene.render.engine = _resolve_eevee_engine_id()
        eevee = scene.eevee
        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = 32
        if hasattr(eevee, "use_raytracing"):
            eevee.use_raytracing = True
        if hasattr(eevee, "use_shadows"):
            eevee.use_shadows = True
        _configure_eevee_materials()
    else:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        if mode == "cycles_fast":
            scene.cycles.samples = min(int(profile["samples"]), 48)
            scene.cycles.use_adaptive_sampling = True
            scene.cycles.adaptive_threshold = 0.03
            scene.cycles.max_bounces = 6
            scene.cycles.diffuse_bounces = 2
            scene.cycles.glossy_bounces = 4
            scene.cycles.transmission_bounces = 6
            scene.cycles.volume_bounces = 1
            scene.cycles.transparent_max_bounces = 6
            scene.cycles.sample_clamp_indirect = 6.0
            scene.cycles.caustics_reflective = False
            scene.cycles.caustics_refractive = False
            if hasattr(scene.cycles, "blur_glossy"):
                scene.cycles.blur_glossy = 1.0
            if hasattr(scene.cycles, "volume_step_rate"):
                scene.cycles.volume_step_rate = 2.0
        else:
            scene.cycles.samples = int(profile["samples"])
            scene.cycles.use_adaptive_sampling = True
            scene.cycles.adaptive_threshold = float(profile["adaptive_threshold"])
            scene.cycles.max_bounces = int(profile["max_bounces"])
            scene.cycles.diffuse_bounces = 4
            scene.cycles.glossy_bounces = 6
            scene.cycles.transmission_bounces = int(profile["transmission_bounces"])
            scene.cycles.volume_bounces = 2
            scene.cycles.transparent_max_bounces = 8
            scene.cycles.sample_clamp_indirect = 8.0
            scene.cycles.caustics_reflective = True
            scene.cycles.caustics_refractive = True

        # Fixed sampling seed reduces frame-to-frame denoising flicker on slow push-ins.
        if hasattr(scene.cycles, "use_animated_seed"):
            scene.cycles.use_animated_seed = False
        if hasattr(scene.cycles, "seed"):
            scene.cycles.seed = 42

        if profile.get("use_denoising", True):
            scene.cycles.use_denoising = True
            try:
                scene.cycles.denoiser = "OPENIMAGEDENOISE"
                scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
                scene.cycles.denoising_prefilter = "ACCURATE"
            except Exception:
                pass

    scene.render.resolution_x = int(profile["width"])
    scene.render.resolution_y = int(profile["height"])
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.use_motion_blur = bool(profile.get("motion_blur", False))
    scene.render.motion_blur_shutter = 0.5


def update_tea_scene_for_time(
    scene: bpy.types.Scene,
    project: dict[str, Any],
    at_seconds: float,
) -> None:
    """Update only camera pose and steam drift for frame at_seconds without rebuilding."""
    cam_cfg = project["camera"]
    duration = float(project["output"]["duration_seconds"])
    t = 0.0 if duration <= 0 else max(0.0, min(1.0, at_seconds / duration))
    ease = t * t * (3.0 - 2.0 * t)
    p0 = Vector(cam_cfg["start_pos"])
    p1 = Vector(cam_cfg["end_pos"])
    pos = p0.lerp(p1, ease)
    target = Vector(cam_cfg["target"])

    cam_obj = scene.camera
    if cam_obj is not None:
        cam_obj.location = pos
        cam_obj.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
        focus_dist = (target - pos).length + float(cam_cfg["focus_offset_m"])
        cam_obj.data.dof.focus_distance = max(0.08, focus_dist)

    steam_mat = bpy.data.materials.get("EzShot_SteamMat")
    if steam_mat and steam_mat.use_nodes and steam_mat.node_tree:
        mapping = steam_mat.node_tree.nodes.get("EzShot_SteamMapping")
        if mapping is not None:
            mapping.inputs["Location"].default_value = (
                -at_seconds * 0.12,
                0.0,
                -at_seconds * 0.40,
            )


def build_tea_scene(
    project: dict[str, Any],
    profile: dict[str, Any],
    at_seconds: float,
    assets: dict[str, dict[str, str]] | None = None,
) -> bpy.types.Scene:
    """Build the tea-table scene at at_seconds using CC0 photo assets when provided."""
    _clear_scene()
    scene = bpy.context.scene
    coll = _ensure_collection("EzShot_TeaShot")

    _build_wooden_table(coll, project["scene"], assets=assets)
    tea_z = _build_cup_and_tea(coll, project["scene"])
    if project["scene"].get("show_spoon", True):
        _build_teaspoon(coll)
    _build_steam(coll, tea_z, float(project["scene"]["steam_density"]), at_seconds)
    _build_room_and_window(coll, project["lighting"], assets=assets)
    _setup_lighting(coll, project["lighting"], assets=assets)
    _setup_camera(
        coll,
        project["camera"],
        float(project["output"]["duration_seconds"]),
        at_seconds,
    )
    _configure_render_engine(scene, profile, int(project["output"]["fps"]))
    _setup_compositor_and_color(scene, project["grade"], profile)
    return scene
