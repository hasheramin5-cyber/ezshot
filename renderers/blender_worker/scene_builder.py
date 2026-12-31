# SPDX-License-Identifier: GPL-3.0-or-later
"""General Blender 5.2 scene builder for EzShot (GPL-3.0-or-later subprocess).

Translates declarative EzShot JSON project descriptions into Blender objects,
materials, worlds, lights, cameras, volumetric effects, and keyframed animation.
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Vector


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
    if len(mesh.polygons) > 0:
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


def _ease_progress(u: float, mode: str) -> float:
    x = max(0.0, min(1.0, u))
    if mode == "linear":
        return x
    if mode == "ease_in":
        return x * x
    if mode == "ease_out":
        return 1.0 - (1.0 - x) * (1.0 - x)
    return x * x * (3.0 - 2.0 * x)


def _eval_keyframes(keyframes: list[dict[str, Any]], at_seconds: float, default: Any) -> Any:
    if not keyframes:
        return default
    ordered = sorted(keyframes, key=lambda k: float(k["t"]))
    if at_seconds <= float(ordered[0]["t"]):
        return ordered[0]["value"]
    if at_seconds >= float(ordered[-1]["t"]):
        return ordered[-1]["value"]
    for idx in range(len(ordered) - 1):
        k0 = ordered[idx]
        k1 = ordered[idx + 1]
        t0 = float(k0["t"])
        t1 = float(k1["t"])
        if t0 <= at_seconds <= t1:
            span = max(1e-6, t1 - t0)
            u = _ease_progress((at_seconds - t0) / span, str(k0.get("easing", "smoothstep")))
            v0 = k0["value"]
            v1 = k1["value"]
            if isinstance(v0, list) and isinstance(v1, list):
                return [float(a) + (float(b) - float(a)) * u for a, b in zip(v0, v1, strict=True)]
            return float(v0) + (float(v1) - float(v0)) * u
    return ordered[-1]["value"]


def _rgba(rgb: list[float] | tuple[float, ...], alpha: float = 1.0) -> tuple[float, ...]:
    return (float(rgb[0]), float(rgb[1]), float(rgb[2]), float(alpha))


def _resolve_asset_files(
    asset_id: str | None,
    assets: dict[str, dict[str, str]],
) -> dict[str, str]:
    if not asset_id:
        return {}
    return assets.get(asset_id) or {}


def _build_material(
    spec: dict[str, Any],
    assets: dict[str, dict[str, str]],
) -> bpy.types.Material:
    mat_id = str(spec["id"])
    kind = str(spec.get("kind", "pbr"))
    mat = bpy.data.materials.new(f"EzMat_{mat_id}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    base_col = _rgba(spec.get("base_color", [0.7, 0.7, 0.7]))
    sec_col = _rgba(spec["secondary_color"]) if spec.get("secondary_color") else base_col
    rough = float(spec.get("roughness", 0.35))
    metallic = float(spec.get("metallic", 0.0))
    noise_scale = float(spec.get("noise_scale", 8.0))
    bump_strength = float(spec.get("bump_strength", 0.2))

    if kind == "volume":
        vol = nt.nodes.new("ShaderNodeVolumePrincipled")
        _set_input(vol, ("Color",), _rgba(spec.get("volume_color", [0.9, 0.92, 0.96])))
        _set_input(vol, ("Density",), float(spec.get("volume_density", 0.15)))
        _set_input(vol, ("Anisotropy",), float(spec.get("volume_anisotropy", 0.5)))

        texcoord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.name = f"EzVolMap_{mat_id}"
        nt.links.new(texcoord.outputs["Object"], mapping.inputs["Vector"])

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.62
        nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.clamp = True
        ramp.inputs["From Min"].default_value = 0.40
        ramp.inputs["From Max"].default_value = 0.78
        ramp.inputs["To Min"].default_value = 0.0
        ramp.inputs["To Max"].default_value = float(spec.get("volume_density", 0.15))
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
        nt.links.new(ramp.outputs["Result"], vol.inputs["Density"])
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
        return mat

    if kind == "emission":
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.inputs["Color"].default_value = _rgba(spec.get("emission_color", [1.0, 1.0, 1.0]))
        emit.inputs["Strength"].default_value = max(0.01, float(spec.get("emission_strength", 4.0)))
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
        return mat

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _set_input(bsdf, ("Base Color",), base_col)
    _set_input(bsdf, ("Metallic",), 1.0 if kind == "metal" else metallic)
    _set_input(bsdf, ("Roughness",), rough)
    _set_input(bsdf, ("IOR",), float(spec.get("ior", 1.5)))
    _set_input(
        bsdf,
        ("Transmission Weight",),
        1.0 if kind == "glass" else float(spec.get("transmission", 0.0)),
    )
    _set_input(bsdf, ("Coat Weight",), float(spec.get("coat_weight", 0.0)))
    _set_input(bsdf, ("Coat Roughness",), float(spec.get("coat_roughness", 0.1)))
    _set_input(bsdf, ("Subsurface Weight",), float(spec.get("subsurface_weight", 0.0)))

    emit_strength = float(spec.get("emission_strength", 0.0))
    if emit_strength > 0.0:
        _set_input(bsdf, ("Emission Color",), _rgba(spec.get("emission_color", [1.0, 1.0, 1.0])))
        _set_input(bsdf, ("Emission Strength",), emit_strength)

    # Image PBR maps (direct file paths or cached Poly Haven asset_id)
    asset_files = _resolve_asset_files(spec.get("texture_asset_id"), assets)
    diff_path = spec.get("texture_diffuse") or asset_files.get("diffuse")
    rough_path = spec.get("texture_roughness") or asset_files.get("roughness")
    norm_path = spec.get("texture_normal") or asset_files.get("normal")

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    tex_scale = float(spec.get("texture_scale", 1.0))
    mapping.inputs["Scale"].default_value = (tex_scale, tex_scale, tex_scale)
    nt.links.new(texcoord.outputs["Object"], mapping.inputs["Vector"])

    diff_img = _load_image_safe(diff_path, "sRGB")
    if diff_img is not None:
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = diff_img
        tex_d.projection = "BOX"
        tex_d.projection_blend = 0.15
        nt.links.new(mapping.outputs["Vector"], tex_d.inputs["Vector"])
        nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    rough_img = _load_image_safe(rough_path, "Non-Color")
    if rough_img is not None:
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = rough_img
        tex_r.projection = "BOX"
        tex_r.projection_blend = 0.15
        nt.links.new(mapping.outputs["Vector"], tex_r.inputs["Vector"])
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    norm_img = _load_image_safe(norm_path, "Non-Color")
    if norm_img is not None:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = norm_img
        tex_n.projection = "BOX"
        tex_n.projection_blend = 0.15
        nt.links.new(mapping.outputs["Vector"], tex_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = max(0.0, bump_strength * 2.5)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    if kind == "procedural_wood" and diff_img is None:
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.inputs["Scale"].default_value = noise_scale
        wave.inputs["Distortion"].default_value = 9.0
        wave.inputs["Detail"].default_value = 6.0
        nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = base_col
        ramp.color_ramp.elements[1].color = sec_col
        nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif kind == "procedural_stone" and diff_img is None:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.65
        nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = base_col
        ramp.color_ramp.elements[1].color = sec_col
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif kind == "procedural_scales" and diff_img is None:
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = noise_scale
        vor.inputs["Randomness"].default_value = 0.35
        nt.links.new(mapping.outputs["Vector"], vor.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = sec_col
        ramp.color_ramp.elements[1].color = base_col
        nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = max(0.35, bump_strength)
        bump.inputs["Distance"].default_value = 0.03
        nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif bump_strength > 0.001 and kind not in {"glass"} and diff_img is None:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 4.0
        nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength * 0.4
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _create_primitive_object(spec: dict[str, Any]) -> bpy.types.Object:
    obj_id = str(spec["id"])
    kind = str(spec.get("kind", "cube"))
    size = float(spec.get("size", 1.0))
    radius = float(spec.get("radius", 0.5))
    radius_minor = float(spec.get("radius_minor", 0.15))
    depth = float(spec.get("depth", 1.0))
    segments = int(spec.get("segments", 48))
    bevel_w = float(spec.get("bevel_width", 0.0))

    if kind == "curve_tube":
        curve_data = bpy.data.curves.new(f"EzCurve_{obj_id}", type="CURVE")
        curve_data.dimensions = "3D"
        curve_data.resolution_u = int(spec.get("curve_resolution", 16))
        curve_data.bevel_depth = float(spec.get("curve_bevel_depth", 0.04))
        curve_data.bevel_resolution = 6
        curve_data.use_fill_caps = True
        pts = spec.get("points") or [[0.0, 0.0, 0.0, 1.0], [1.0, 0.0, 0.5, 0.5]]
        spline = curve_data.splines.new("NURBS")
        spline.points.add(len(pts) - 1)
        for idx, pt in enumerate(pts):
            x, y, z = float(pt[0]), float(pt[1]), float(pt[2])
            r = float(pt[3]) if len(pt) >= 4 else 1.0
            spline.points[idx].co = (x, y, z, 1.0)
            spline.points[idx].radius = max(0.01, r)
        spline.use_endpoint_u = True
        return bpy.data.objects.new(obj_id, curve_data)

    if kind == "text_3d":
        txt_data = bpy.data.curves.new(f"EzText_{obj_id}", type="FONT")
        txt_data.body = str(spec.get("text") or "EZSHOT")
        txt_data.size = float(spec.get("font_size", 0.4))
        txt_data.extrude = float(spec.get("extrude", 0.04))
        txt_data.align_x = "CENTER"
        txt_data.align_y = "CENTER"
        return bpy.data.objects.new(obj_id, txt_data)

    bm = bmesh.new()
    if kind == "plane":
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size * 0.5)
    elif kind == "cube" or kind == "volumetric_cloud":
        bmesh.ops.create_cube(bm, size=size)
    elif kind == "sphere":
        bmesh.ops.create_uvsphere(
            bm, u_segments=segments, v_segments=max(16, segments // 2), radius=radius
        )
    elif kind == "cylinder":
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segments,
            radius1=radius,
            radius2=radius,
            depth=depth,
        )
    elif kind == "cone":
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segments,
            radius1=radius,
            radius2=0.0,
            depth=depth,
        )
    elif kind == "torus":
        bm.free()
        bpy.ops.mesh.primitive_torus_add(
            major_radius=radius,
            minor_radius=radius_minor,
            major_segments=segments,
            minor_segments=max(12, segments // 2),
        )
        obj = bpy.context.active_object
        obj.name = obj_id
        _smooth_mesh(obj.data)
        return obj
    else:
        bmesh.ops.create_cube(bm, size=size)

    if bevel_w > 0.0 and kind in {"cube", "cylinder", "cone"}:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_w,
            segments=3,
            affect="EDGES",
            clamp_overlap=True,
        )
    mesh = bpy.data.meshes.new(f"EzMesh_{obj_id}")
    bm.to_mesh(mesh)
    bm.free()
    if kind not in {"plane", "cube"} or bevel_w > 0.0:
        _smooth_mesh(mesh)
    return bpy.data.objects.new(obj_id, mesh)


def _create_scatter_object(
    spec: dict[str, Any],
    coll: bpy.types.Collection,
    mat: bpy.types.Material | None,
) -> bpy.types.Object:
    obj_id = str(spec["id"])
    count = int(spec.get("scatter_count", 100))
    bounds = spec.get("scatter_bounds") or [[-5.0, -5.0, -5.0], [5.0, 5.0, 5.0]]
    rng = random.Random(int(spec.get("scatter_seed", 42)))
    shape = str(spec.get("scatter_shape", "sphere"))
    s_min, s_max = (
        float(spec.get("scatter_scale_range", [0.01, 0.04])[0]),
        float(spec.get("scatter_scale_range", [0.01, 0.04])[1]),
    )

    bm = bmesh.new()
    for _ in range(max(1, count)):
        px = rng.uniform(float(bounds[0][0]), float(bounds[1][0]))
        py = rng.uniform(float(bounds[0][1]), float(bounds[1][1]))
        pz = rng.uniform(float(bounds[0][2]), float(bounds[1][2]))
        sc = rng.uniform(s_min, s_max)
        if shape == "streak":
            ret = bmesh.ops.create_cube(bm, size=1.0)
            for v in ret["verts"]:
                v.co.x = v.co.x * sc * 0.14 + px
                v.co.y = v.co.y * sc * 0.14 + py
                v.co.z = v.co.z * sc * 5.2 + pz
        elif shape == "cube":
            ret = bmesh.ops.create_cube(bm, size=sc)
            for v in ret["verts"]:
                v.co.x += px
                v.co.y += py
                v.co.z += pz
        else:
            ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=sc)
            for v in ret["verts"]:
                v.co.x += px
                v.co.y += py
                v.co.z += pz

    mesh = bpy.data.meshes.new(f"EzScatter_{obj_id}")
    bm.to_mesh(mesh)
    bm.free()
    _smooth_mesh(mesh)
    obj = bpy.data.objects.new(obj_id, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    return _link(obj, coll)


def _import_mesh_file(
    spec: dict[str, Any],
    coll: bpy.types.Collection,
    assets: dict[str, dict[str, str]],
) -> bpy.types.Object | None:
    obj_id = str(spec["id"])
    asset_files = _resolve_asset_files(spec.get("model_asset_id"), assets)
    raw_path = spec.get("file_path") or asset_files.get("gltf") or asset_files.get("glb")
    if not raw_path or not Path(raw_path).is_file():
        return None

    path = Path(raw_path)
    ext = path.suffix.lower()
    before = set(bpy.data.objects)
    if ext in {".glb", ".gltf"}:
        bpy.ops.import_scene.gltf(filepath=str(path))
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(path))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path))
    else:
        return None

    imported = [o for o in bpy.data.objects if o not in before]
    if not imported:
        return None

    root = bpy.data.objects.new(obj_id, None)
    _link(root, coll)
    for o in imported:
        if o.parent is None:
            o.parent = root

    bpy.context.view_layer.update()
    pts: list[Vector] = []
    for o in imported:
        if o.type == "MESH":
            for corner in o.bound_box:
                pts.append(o.matrix_world @ Vector(corner))

    if pts:
        min_z = min(p.z for p in pts)
        max_z = max(p.z for p in pts)
        height = max(1e-5, max_z - min_z)
        target_h = spec.get("normalize_height_m")
        scale_factor = float(target_h) / height if target_h else 1.0
        if target_h:
            root.scale = (scale_factor, scale_factor, scale_factor)
            bpy.context.view_layer.update()
            min_z = min(
                (o.matrix_world @ Vector(c)).z
                for o in imported
                if o.type == "MESH"
                for c in o.bound_box
            )
        if spec.get("ground_to_z") is not None:
            delta_z = float(spec["ground_to_z"]) - min_z
            root.location.z += delta_z
    return root


def _setup_world(
    scene: bpy.types.Scene, world_cfg: dict[str, Any], assets: dict[str, dict[str, str]]
) -> None:
    world = bpy.data.worlds.new("EzShot_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    asset_files = _resolve_asset_files(world_cfg.get("hdri_asset_id"), assets)
    hdri_path = world_cfg.get("hdri_path") or asset_files.get("hdri")
    hdri_img = _load_image_safe(hdri_path, "Linear Rec.709") if hdri_path else None
    if hdri_img is None and hdri_path:
        hdri_img = _load_image_safe(hdri_path, "Non-Color")

    sky_preset = str(world_cfg.get("sky_preset", "none"))
    if hdri_img is not None:
        texcoord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Rotation"].default_value = (
            0.0,
            0.0,
            math.radians(float(world_cfg.get("hdri_rotation_deg", 0.0))),
        )
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = hdri_img
        nt.links.new(texcoord.outputs["Generated"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = float(world_cfg.get("hdri_strength", 1.0))
    elif sky_preset == "nishita":
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.sky_type = "NISHITA"
        sky.sun_disc = True
        sky.sun_elevation = math.radians(float(world_cfg.get("sun_elevation_deg", 18.0)))
        sky.sun_rotation = math.radians(float(world_cfg.get("sun_rotation_deg", 35.0)))
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = float(world_cfg.get("background_strength", 0.35))
    elif sky_preset == "night":
        bg.inputs["Color"].default_value = (0.004, 0.006, 0.015, 1.0)
        bg.inputs["Strength"].default_value = float(world_cfg.get("background_strength", 0.25))
    elif sky_preset == "studio":
        bg.inputs["Color"].default_value = (0.03, 0.03, 0.035, 1.0)
        bg.inputs["Strength"].default_value = float(world_cfg.get("background_strength", 0.35))
    else:
        bg.inputs["Color"].default_value = _rgba(
            world_cfg.get("background_color", [0.02, 0.025, 0.035])
        )
        bg.inputs["Strength"].default_value = float(world_cfg.get("background_strength", 0.2))

    fog_density = float(world_cfg.get("fog_density", 0.0))
    if fog_density > 0.0:
        vol = nt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = _rgba(world_cfg.get("fog_color", [0.68, 0.76, 0.88]))
        vol.inputs["Anisotropy"].default_value = float(world_cfg.get("fog_anisotropy", 0.45))

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        cam_pos = nt.nodes.new("ShaderNodeCameraData")
        dist_map = nt.nodes.new("ShaderNodeMapRange")
        dist_map.clamp = True
        dist_map.inputs["From Min"].default_value = float(world_cfg.get("fog_end_m", 40.0))
        dist_map.inputs["From Max"].default_value = float(world_cfg.get("fog_end_m", 40.0)) * 1.4
        dist_map.inputs["To Min"].default_value = fog_density
        dist_map.inputs["To Max"].default_value = 0.0
        _ = geom
        nt.links.new(cam_pos.outputs["View Z Depth"], dist_map.inputs["Value"])
        nt.links.new(dist_map.outputs["Result"], vol.inputs["Density"])
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])


def _build_light(coll: bpy.types.Collection, spec: dict[str, Any]) -> bpy.types.Object:
    lid = str(spec["id"])
    kind = str(spec.get("kind", "area")).upper()
    ldata = bpy.data.lights.new(f"EzLight_{lid}", type=kind)
    ldata.energy = float(spec.get("energy", 100.0))

    if kind == "AREA":
        ldata.size = float(spec.get("size_m", 1.0))
        if hasattr(ldata, "spread"):
            ldata.spread = math.radians(float(spec.get("spread_deg", 110.0)))
    elif kind == "SPOT":
        ldata.spot_size = math.radians(float(spec.get("spot_size_deg", 45.0)))
        ldata.spot_blend = float(spec.get("spot_blend", 0.35))
        ldata.shadow_soft_size = float(spec.get("size_m", 0.25))
    elif kind == "POINT":
        ldata.shadow_soft_size = float(spec.get("size_m", 0.2))
    elif kind == "SUN":
        ldata.angle = math.radians(max(0.2, float(spec.get("size_m", 1.5))))

    if spec.get("temp_k") is not None:
        ldata.use_nodes = True
        emit = ldata.node_tree.nodes.get("Emission")
        if emit is not None:
            bb = ldata.node_tree.nodes.new("ShaderNodeBlackbody")
            bb.inputs["Temperature"].default_value = float(spec["temp_k"])
            ldata.node_tree.links.new(bb.outputs["Color"], emit.inputs["Color"])
    elif spec.get("color") is not None:
        col = spec["color"]
        ldata.color = (float(col[0]), float(col[1]), float(col[2]))

    obj = bpy.data.objects.new(lid, ldata)
    loc = Vector(spec.get("location", [2.0, -2.0, 3.0]))
    obj.location = loc
    if spec.get("target") is not None:
        direction = Vector(spec["target"]) - loc
        if direction.length > 1e-5:
            obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    else:
        rot = spec.get("rotation_deg", [0.0, 0.0, 0.0])
        obj.rotation_euler = Euler(tuple(math.radians(float(a)) for a in rot))
    return _link(obj, coll)


def _setup_camera(
    scene: bpy.types.Scene,
    coll: bpy.types.Collection,
    cam_cfg: dict[str, Any],
    duration_s: float,
    at_seconds: float,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("EzShot_Camera")
    cam_data.sensor_width = float(cam_cfg.get("sensor_width_mm", 36.0))
    cam_data.clip_start = 0.05
    cam_data.clip_end = 500.0
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = float(cam_cfg.get("f_stop", 2.8))
    cam_obj = bpy.data.objects.new("EzShot_Camera", cam_data)
    scene.camera = _link(cam_obj, coll)
    _apply_camera_at_time(scene, cam_cfg, duration_s, at_seconds)
    return cam_obj


def _apply_camera_at_time(
    scene: bpy.types.Scene,
    cam_cfg: dict[str, Any],
    duration_s: float,
    at_seconds: float,
) -> None:
    cam_obj = scene.camera
    if cam_obj is None:
        return
    t = 0.0 if duration_s <= 0.0 else max(0.0, min(1.0, at_seconds / duration_s))
    ease = t * t * (3.0 - 2.0 * t)

    if cam_cfg.get("animate_location"):
        pos = Vector(_eval_keyframes(cam_cfg["animate_location"], at_seconds, cam_cfg["start_pos"]))
    else:
        p0 = Vector(cam_cfg.get("start_pos", [0.0, -4.0, 1.5]))
        p1 = Vector(cam_cfg["end_pos"]) if cam_cfg.get("end_pos") else p0
        pos = p0.lerp(p1, ease)

    if cam_cfg.get("animate_target"):
        target = Vector(_eval_keyframes(cam_cfg["animate_target"], at_seconds, cam_cfg["target"]))
    else:
        target = Vector(cam_cfg.get("target", [0.0, 0.0, 0.8]))

    lens = float(
        _eval_keyframes(
            cam_cfg.get("animate_lens_mm") or [],
            at_seconds,
            float(cam_cfg.get("lens_mm", 50.0)),
        )
    )
    cam_obj.data.lens = lens
    cam_obj.location = pos
    direction = target - pos
    if direction.length > 1e-5:
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    if cam_cfg.get("focus_distance_m") is not None:
        focus = float(cam_cfg["focus_distance_m"])
    elif cam_cfg.get("focus_object_id") and bpy.data.objects.get(cam_cfg["focus_object_id"]):
        f_obj = bpy.data.objects[cam_cfg["focus_object_id"]]
        focus = (f_obj.matrix_world.translation - pos).length
    else:
        focus = direction.length
    cam_obj.data.dof.focus_distance = max(0.1, focus + float(cam_cfg.get("focus_offset_m", 0.0)))


def _apply_object_and_light_time(project: dict[str, Any], at_seconds: float) -> None:
    scene_cfg = project.get("scene", {})
    for spec in scene_cfg.get("objects", []):
        obj = bpy.data.objects.get(str(spec["id"]))
        if obj is None:
            continue
        base_loc = list(spec.get("location", [0.0, 0.0, 0.0]))
        if spec.get("animate_location"):
            loc = list(_eval_keyframes(spec["animate_location"], at_seconds, base_loc))
        else:
            loc = base_loc
        if spec.get("drift_velocity"):
            dv = spec["drift_velocity"]
            loc = [
                loc[0] + float(dv[0]) * at_seconds,
                loc[1] + float(dv[1]) * at_seconds,
                loc[2] + float(dv[2]) * at_seconds,
            ]
        wm = spec.get("wave_motion")
        if wm:
            axis_idx = {"x": 0, "y": 1, "z": 2}.get(str(wm.get("axis", "z")), 2)
            offset = float(wm.get("amplitude", 0.15)) * math.sin(
                at_seconds
                * float(wm.get("speed", 1.0))
                * 2.0
                * math.pi
                * float(wm.get("frequency", 1.0))
                + float(wm.get("phase_offset", 0.0))
            )
            loc[axis_idx] += offset
        obj.location = Vector(loc)

        if spec.get("animate_rotation_deg"):
            rot_deg = _eval_keyframes(
                spec["animate_rotation_deg"], at_seconds, spec.get("rotation_deg", [0.0, 0.0, 0.0])
            )
            obj.rotation_euler = Euler(tuple(math.radians(float(a)) for a in rot_deg))
        if spec.get("animate_scale"):
            sc = _eval_keyframes(
                spec["animate_scale"], at_seconds, spec.get("scale", [1.0, 1.0, 1.0])
            )
            obj.scale = Vector(sc)

    for mat_spec in scene_cfg.get("materials", []):
        if str(mat_spec.get("kind")) == "volume":
            mat = bpy.data.materials.get(f"EzMat_{mat_spec['id']}")
            if mat and mat.use_nodes and mat.node_tree:
                mp = mat.node_tree.nodes.get(f"EzVolMap_{mat_spec['id']}")
                if mp is not None:
                    mp.inputs["Location"].default_value = (
                        -at_seconds * 0.18,
                        0.0,
                        -at_seconds * 0.08,
                    )

    for lspec in scene_cfg.get("lights", []):
        lobj = bpy.data.objects.get(str(lspec["id"]))
        if lobj is None:
            continue
        if lspec.get("animate_location"):
            loc = Vector(_eval_keyframes(lspec["animate_location"], at_seconds, lspec["location"]))
            lobj.location = loc
            if lspec.get("target") is not None:
                d = Vector(lspec["target"]) - loc
                if d.length > 1e-5:
                    lobj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        if lspec.get("animate_energy"):
            lobj.data.energy = float(
                _eval_keyframes(lspec["animate_energy"], at_seconds, lspec.get("energy", 100.0))
            )


def _setup_color(scene: bpy.types.Scene, grade_cfg: dict[str, Any]) -> None:
    scene.view_settings.view_transform = str(grade_cfg.get("view_transform", "AgX"))
    try:
        scene.view_settings.look = str(grade_cfg.get("look", "AgX - Medium High Contrast"))
    except TypeError:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = float(grade_cfg.get("exposure", 0.0))
    scene.view_settings.gamma = 1.0


def _resolve_eevee_engine_id() -> str:
    enum_items = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    ids = {item.identifier for item in enum_items}
    return "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in ids else "BLENDER_EEVEE"


def _configure_render_engine(scene: bpy.types.Scene, profile: dict[str, Any], fps: int) -> None:
    mode = str(profile.get("engine", "cycles"))
    if mode == "eevee":
        scene.render.engine = _resolve_eevee_engine_id()
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 32
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = True
    else:
        from device_manager import configure_cycles_device

        scene.render.engine = "CYCLES"
        device_info = configure_cycles_device(scene, preference=str(profile.get("device", "auto")))
        scene["_ezshot_device_info"] = device_info
        if mode == "cycles_fast":
            samples = min(int(profile["samples"]), 48)
            scene.cycles.samples = samples
            scene.cycles.use_adaptive_sampling = True
            scene.cycles.adaptive_threshold = 0.03
            if hasattr(scene.cycles, "adaptive_min_samples"):
                scene.cycles.adaptive_min_samples = max(4, samples // 4)
            scene.cycles.max_bounces = 6
            scene.cycles.diffuse_bounces = 2
            scene.cycles.glossy_bounces = 4
            scene.cycles.transmission_bounces = 6
            scene.cycles.volume_bounces = 1
            scene.cycles.transparent_max_bounces = 6
            scene.cycles.sample_clamp_indirect = 6.0
            scene.cycles.caustics_reflective = False
            scene.cycles.caustics_refractive = False
            if hasattr(scene.cycles, "volume_step_rate"):
                scene.cycles.volume_step_rate = 1.5
        else:
            samples = int(profile["samples"])
            scene.cycles.samples = samples
            scene.cycles.use_adaptive_sampling = True
            scene.cycles.adaptive_threshold = float(profile["adaptive_threshold"])
            if hasattr(scene.cycles, "adaptive_min_samples"):
                scene.cycles.adaptive_min_samples = max(8, samples // 4)
            scene.cycles.max_bounces = int(profile["max_bounces"])
            scene.cycles.diffuse_bounces = 4
            scene.cycles.glossy_bounces = 6
            scene.cycles.transmission_bounces = int(profile["transmission_bounces"])
            scene.cycles.volume_bounces = 2
            scene.cycles.transparent_max_bounces = 8
            scene.cycles.sample_clamp_indirect = 8.0
            if hasattr(scene.cycles, "volume_step_rate"):
                scene.cycles.volume_step_rate = 1.0

        if hasattr(scene.cycles, "use_light_tree"):
            scene.cycles.use_light_tree = True
        if hasattr(scene.cycles, "auto_scrambling_distance"):
            scene.cycles.auto_scrambling_distance = True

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


def update_scene_for_time(
    scene: bpy.types.Scene,
    project: dict[str, Any],
    at_seconds: float,
) -> None:
    """Update animated camera, objects, lights, and drifting volumes without rebuilding."""
    _apply_object_and_light_time(project, at_seconds)
    _apply_camera_at_time(
        scene,
        project["camera"],
        float(project["output"]["duration_seconds"]),
        at_seconds,
    )


def build_scene(
    project: dict[str, Any],
    profile: dict[str, Any],
    at_seconds: float,
    assets: dict[str, dict[str, str]] | None = None,
) -> bpy.types.Scene:
    """Build any general EzShot scene described in project['scene']."""
    _clear_scene()
    scene = bpy.context.scene
    coll = _ensure_collection("EzShot_Scene")
    asset_map = assets or {}
    scene_cfg = project.get("scene", {})

    _setup_world(scene, scene_cfg.get("world", {}), asset_map)

    materials: dict[str, bpy.types.Material] = {}
    for mat_spec in scene_cfg.get("materials", []):
        materials[str(mat_spec["id"])] = _build_material(mat_spec, asset_map)

    created_objects: dict[str, bpy.types.Object] = {}
    for obj_spec in scene_cfg.get("objects", []):
        obj_id = str(obj_spec["id"])
        kind = str(obj_spec.get("kind", "cube"))
        mat = materials.get(str(obj_spec["material"])) if obj_spec.get("material") else None

        if kind == "mesh_file":
            obj = _import_mesh_file(obj_spec, coll, asset_map)
            if obj is None:
                continue
            if mat is not None:
                for child in obj.children_recursive:
                    if child.type == "MESH" and not child.data.materials:
                        child.data.materials.append(mat)
        elif kind == "scatter":
            obj = _create_scatter_object(obj_spec, coll, mat)
        else:
            obj = _create_primitive_object(obj_spec)
            if mat is not None and hasattr(obj.data, "materials"):
                obj.data.materials.append(mat)
            _link(obj, coll)

        if not obj_spec.get("cast_shadow", True):
            obj.visible_shadow = False
        obj.location = Vector(obj_spec.get("location", [0.0, 0.0, 0.0]))
        rot = obj_spec.get("rotation_deg", [0.0, 0.0, 0.0])
        obj.rotation_euler = Euler(tuple(math.radians(float(a)) for a in rot))
        if kind != "mesh_file" or obj_spec.get("normalize_height_m") is None:
            obj.scale = Vector(obj_spec.get("scale", [1.0, 1.0, 1.0]))
        created_objects[obj_id] = obj

    for obj_spec in scene_cfg.get("objects", []):
        parent_id = obj_spec.get("parent")
        if parent_id and str(obj_spec["id"]) in created_objects and parent_id in created_objects:
            created_objects[str(obj_spec["id"])].parent = created_objects[parent_id]

    for light_spec in scene_cfg.get("lights", []):
        _build_light(coll, light_spec)

    if scene_cfg.get("dragon_preset"):
        from dragon_lookdev import build_dragon_hero

        build_dragon_hero(coll, preset=str(scene_cfg["dragon_preset"]))

    _setup_camera(
        scene, coll, project["camera"], float(project["output"]["duration_seconds"]), at_seconds
    )
    _apply_object_and_light_time(project, at_seconds)
    _configure_render_engine(scene, profile, int(project["output"]["fps"]))
    _setup_color(scene, project.get("grade", {}))
    return scene
