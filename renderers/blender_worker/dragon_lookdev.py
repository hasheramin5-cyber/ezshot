# SPDX-License-Identifier: GPL-3.0-or-later
"""Hybrid Chinese dragon (loong) anatomical hero and storm-cloud look-dev builder (v2).

Builds a unified lofted serpentine loong with multi-layer overlapping dark
emerald-jade and burnished bronze-gold scales, ventral belly plates, unified
lofted snout/skull/jaws with fangs, fierce recessed molten amber slit eyes,
branching aged-bone antlers, long flowing S-curved golden whiskers, layered
deep-crimson flowing mane sweeping backward, dorsal crest, clawed forearms,
and dark moody volumetric mountain clouds hiding the horizon.
"""

from __future__ import annotations

import math
import random
from typing import Any

import bmesh
import bpy
from mathutils import Matrix, Vector


def _link(obj: bpy.types.Object, coll: bpy.types.Collection) -> bpy.types.Object:
    coll.objects.link(obj)
    return obj


def _smooth_mesh(mesh: bpy.types.Mesh) -> None:
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.update()


def _set_input(node: bpy.types.Node, names: tuple[str, ...], value: Any) -> None:
    for name in names:
        sock = node.inputs.get(name)
        if sock is not None:
            sock.default_value = value
            return


def _build_scale_material() -> bpy.types.Material:
    """Rich dark iridescent emerald-jade and burnished antique gold scales."""
    mat = bpy.data.materials.new("EzDragon_Scales")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(bsdf, ("Metallic",), 0.72)
    _set_input(bsdf, ("Coat Weight",), 0.35)
    _set_input(bsdf, ("Coat Roughness",), 0.24)
    _set_input(bsdf, ("Specular IOR Level",), 0.7)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (11.5, 11.5, 11.5)
    mp.inputs["Rotation"].default_value = (0.0, math.radians(45.0), 0.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.distance = "EUCLIDEAN"
    vor.inputs["Scale"].default_value = 3.0
    vor.inputs["Randomness"].default_value = 0.20
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])

    macro_noise = nt.nodes.new("ShaderNodeTexNoise")
    macro_noise.inputs["Scale"].default_value = 3.4
    macro_noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], macro_noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.06
    ramp.color_ramp.elements[0].color = (0.36, 0.24, 0.05, 1.0)  # antique bronze-gold crown
    mid = ramp.color_ramp.elements.new(0.38)
    mid.color = (0.015, 0.085, 0.055, 1.0)  # deep imperial emerald jade
    ramp.color_ramp.elements[2].position = 0.78
    ramp.color_ramp.elements[2].color = (0.004, 0.012, 0.010, 1.0)  # dark scale crevice
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.45
    nt.links.new(ramp.outputs["Color"], ao.inputs["Color"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.75
    nt.links.new(ao.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.clamp = True
    rough_map.inputs["From Min"].default_value = 0.05
    rough_map.inputs["From Max"].default_value = 0.80
    rough_map.inputs["To Min"].default_value = 0.20
    rough_map.inputs["To Max"].default_value = 0.62
    nt.links.new(vor.outputs["Distance"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

    bump_inv = nt.nodes.new("ShaderNodeMapRange")
    bump_inv.inputs["From Min"].default_value = 0.0
    bump_inv.inputs["From Max"].default_value = 0.85
    bump_inv.inputs["To Min"].default_value = 1.0
    bump_inv.inputs["To Max"].default_value = 0.0
    nt.links.new(vor.outputs["Distance"], bump_inv.inputs["Value"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.95
    bump.inputs["Distance"].default_value = 0.05
    nt.links.new(bump_inv.outputs["Result"], bump.inputs["Height"])

    micro = nt.nodes.new("ShaderNodeBump")
    micro.inputs["Strength"].default_value = 0.28
    micro.inputs["Distance"].default_value = 0.01
    nt.links.new(macro_noise.outputs["Fac"], micro.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], micro.inputs["Normal"])
    nt.links.new(micro.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_belly_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("EzDragon_BellyGold")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_input(bsdf, ("Base Color",), (0.34, 0.20, 0.05, 1.0))
        _set_input(bsdf, ("Metallic",), 0.58)
        _set_input(bsdf, ("Roughness",), 0.34)
        _set_input(bsdf, ("Coat Weight",), 0.22)
    return mat


def _build_antler_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("EzDragon_AntlerBone")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        _set_input(bsdf, ("Base Color",), (0.24, 0.18, 0.11, 1.0))
        _set_input(bsdf, ("Roughness",), 0.48)
        _set_input(bsdf, ("Metallic",), 0.12)
        _set_input(bsdf, ("Subsurface Weight",), 0.10)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 18.0
        noise.inputs["Detail"].default_value = 8.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.45
        bump.inputs["Distance"].default_value = 0.015
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_mane_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("EzDragon_ManeCrimsonGold")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_input(bsdf, ("Base Color",), (0.18, 0.018, 0.008, 1.0))
        _set_input(bsdf, ("Roughness",), 0.42)
        _set_input(bsdf, ("Coat Weight",), 0.28)
        _set_input(bsdf, ("Subsurface Weight",), 0.18)
        _set_input(bsdf, ("Sheen Weight",), 0.55)
    return mat


def _build_whisker_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("EzDragon_Whiskers")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_input(bsdf, ("Base Color",), (0.58, 0.38, 0.10, 1.0))
        _set_input(bsdf, ("Roughness",), 0.26)
        _set_input(bsdf, ("Metallic",), 0.42)
    return mat


def _build_eye_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("EzDragon_MoltenEye")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (1.0, 0.38, 0.02, 1.0)
    emit.inputs["Strength"].default_value = 12.0
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def _build_pupil_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("EzDragon_Pupil")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_input(bsdf, ("Base Color",), (0.002, 0.002, 0.002, 1.0))
        _set_input(bsdf, ("Roughness",), 0.05)
    return mat


def _build_ivory_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("EzDragon_Ivory")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_input(bsdf, ("Base Color",), (0.58, 0.48, 0.34, 1.0))
        _set_input(bsdf, ("Roughness",), 0.28)
        _set_input(bsdf, ("Subsurface Weight",), 0.14)
    return mat


def _build_cloud_material(
    name: str,
    density: float,
    color: tuple[float, float, float],
    scale: float,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    _set_input(vol, ("Color",), (*color, 1.0))
    _set_input(vol, ("Anisotropy",), 0.48)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(tc.outputs["Generated"], sub.inputs[0])

    length = nt.nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    nt.links.new(sub.outputs["Vector"], length.inputs[0])

    falloff = nt.nodes.new("ShaderNodeMapRange")
    falloff.clamp = True
    falloff.inputs["From Min"].default_value = 0.18
    falloff.inputs["From Max"].default_value = 0.49
    falloff.inputs["To Min"].default_value = 1.0
    falloff.inputs["To Max"].default_value = 0.0
    nt.links.new(length.outputs["Value"], falloff.inputs["Value"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    remap = nt.nodes.new("ShaderNodeMapRange")
    remap.clamp = True
    remap.inputs["From Min"].default_value = 0.36
    remap.inputs["From Max"].default_value = 0.78
    remap.inputs["To Min"].default_value = 0.0
    remap.inputs["To Max"].default_value = density
    nt.links.new(noise.outputs["Fac"], remap.inputs["Value"])

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"
    nt.links.new(remap.outputs["Result"], mult.inputs[0])
    nt.links.new(falloff.outputs["Result"], mult.inputs[1])
    nt.links.new(mult.outputs["Value"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _spine_point(t: float) -> Vector:
    x = -1.85 * math.sin(t * math.pi * 2.45) - 1.25 * t
    y = 0.15 + 6.8 * t + 0.95 * math.sin(t * math.pi * 1.5)
    z = 2.42 - 0.58 * math.sin(t * math.pi * 2.65) + 0.95 * (t**1.35) - 0.30 * t
    return Vector((x, y, z))


def _spine_frame(t: float) -> tuple[Vector, Vector, Vector, Vector]:
    p = _spine_point(t)
    dt = 0.004
    fwd = (_spine_point(min(1.0, t + dt)) - _spine_point(max(0.0, t - dt))).normalized()
    right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    up = right.cross(fwd).normalized()
    return p, fwd, right, up


def _body_radius(t: float) -> float:
    base = 0.44 * (1.0 - 0.78 * (t**0.90))
    neck_swell = 0.05 * math.exp(-(((t - 0.09) / 0.10) ** 2))
    return max(0.045, base + neck_swell)


def _create_curve_tube(
    name: str,
    points: list[tuple[Vector, float]],
    bevel_depth: float,
    mat: bpy.types.Material,
    coll: bpy.types.Collection,
    res_u: int = 12,
) -> bpy.types.Object:
    cdata = bpy.data.curves.new(name, type="CURVE")
    cdata.dimensions = "3D"
    cdata.resolution_u = res_u
    cdata.bevel_depth = bevel_depth
    cdata.bevel_resolution = 5
    cdata.use_fill_caps = True
    spline = cdata.splines.new("NURBS")
    spline.points.add(len(points) - 1)
    for idx, (pt, rad) in enumerate(points):
        spline.points[idx].co = (pt.x, pt.y, pt.z, 1.0)
        spline.points[idx].radius = max(0.01, rad)
    spline.use_endpoint_u = True
    obj = bpy.data.objects.new(name, cdata)
    obj.data.materials.append(mat)
    return _link(obj, coll)


def _build_lofted_tube(
    name: str,
    slices: list[tuple[float, float, float, float]],
    radial: int,
    mat: bpy.types.Material,
    coll: bpy.types.Collection,
    ridge_amp: float = 0.0,
) -> bpy.types.Object:
    """Create a smooth unified lofted mesh from (y, z_center, width_x, height_z) slices."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for y, zc, wx, hz in slices:
        ring: list[bmesh.types.BMVert] = []
        for s in range(radial):
            ang = 2.0 * math.pi * s / radial
            ca = math.cos(ang)
            sa = math.sin(ang)
            ridge = 1.0 + ridge_amp * max(0.0, sa) ** 6 if ridge_amp > 0 else 1.0
            # Flatten bottom slightly for fierce reptilian jaw/snout plane.
            z_mod = 0.62 if sa < 0.0 else 1.0
            x = wx * ca
            z = zc + hz * sa * z_mod * ridge
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for i in range(len(rings) - 1):
        ra = rings[i]
        rb = rings[i + 1]
        for s in range(radial):
            sn = (s + 1) % radial
            bm.faces.new((ra[s], ra[sn], rb[sn], rb[s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    _smooth_mesh(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    return _link(obj, coll)


def _build_serpentine_body(
    coll: bpy.types.Collection,
    scale_mat: bpy.types.Material,
    belly_mat: bpy.types.Material,
    mane_mat: bpy.types.Material,
) -> None:
    steps = 128
    radial = 28
    bm = bmesh.new()
    belly_bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []

    for i in range(steps + 1):
        t = i / float(steps)
        center, fwd, right, up = _spine_frame(t)
        rad = _body_radius(t)
        rib = 1.0 + 0.04 * math.sin(t * 96.0)
        ring: list[bmesh.types.BMVert] = []
        for s in range(radial):
            ang = 2.0 * math.pi * s / radial
            rx = rad * rib * 0.92 * math.cos(ang)
            rz = rad * rib * (0.76 if math.sin(ang) < 0 else 1.06) * math.sin(ang)
            ring.append(bm.verts.new(center + right * rx + up * rz))
        rings.append(ring)

        if i % 2 == 0 and i < steps - 4:
            sc_pos = center - up * (rad * 0.72)
            mat_loc = Matrix.Translation(sc_pos) @ Matrix(
                (
                    (right.x * rad * 0.74, fwd.x * rad * 0.34, up.x * rad * 0.14, 0.0),
                    (right.y * rad * 0.74, fwd.y * rad * 0.34, up.y * rad * 0.14, 0.0),
                    (right.z * rad * 0.74, fwd.z * rad * 0.34, up.z * rad * 0.14, 0.0),
                    (0.0, 0.0, 0.0, 1.0),
                )
            )
            bmesh.ops.create_icosphere(belly_bm, subdivisions=2, radius=1.0, matrix=mat_loc)

    for i in range(steps):
        ra = rings[i]
        rb = rings[i + 1]
        for s in range(radial):
            sn = (s + 1) % radial
            bm.faces.new((ra[s], ra[sn], rb[sn], rb[s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    body_mesh = bpy.data.meshes.new("EzDragon_Body")
    bm.to_mesh(body_mesh)
    bm.free()
    _smooth_mesh(body_mesh)
    body_obj = bpy.data.objects.new("EzDragon_Body", body_mesh)
    body_obj.data.materials.append(scale_mat)
    _link(body_obj, coll)

    belly_mesh = bpy.data.meshes.new("EzDragon_BellyPlates")
    belly_bm.to_mesh(belly_mesh)
    belly_bm.free()
    _smooth_mesh(belly_mesh)
    belly_obj = bpy.data.objects.new("EzDragon_BellyPlates", belly_mesh)
    belly_obj.data.materials.append(belly_mat)
    _link(belly_obj, coll)

    rng = random.Random(77)
    for i in range(4, 78, 2):
        t = i / 112.0
        center, fwd, right, up = _spine_frame(t)
        rad = _body_radius(t)
        crest_len = 0.56 * (1.0 - 0.65 * t)
        p0 = center + up * (rad * 0.85)
        p1 = p0 + up * (crest_len * 0.50) + fwd * (crest_len * 0.68)
        p2 = (
            p1
            + up * (crest_len * 0.16)
            + fwd * (crest_len * 0.95)
            + right * rng.uniform(-0.06, 0.06)
        )
        _create_curve_tube(
            f"EzDragon_Dorsal_{i}",
            [(p0, 1.0), (p1, 0.52), (p2, 0.04)],
            bevel_depth=0.052 * (1.0 - 0.55 * t),
            mat=mane_mat,
            coll=coll,
            res_u=8,
        )


def _build_head_and_features(
    coll: bpy.types.Collection,
    scale_mat: bpy.types.Material,
    belly_mat: bpy.types.Material,
    antler_mat: bpy.types.Material,
    mane_mat: bpy.types.Material,
    whisker_mat: bpy.types.Material,
    eye_mat: bpy.types.Material,
    pupil_mat: bpy.types.Material,
    ivory_mat: bpy.types.Material,
) -> None:
    head_origin = _spine_point(0.0)
    head_root = bpy.data.objects.new("EzDragon_HeadRoot", None)
    head_root.location = head_origin
    head_root.rotation_euler = (math.radians(-4.0), math.radians(2.0), math.radians(16.0))
    _link(head_root, coll)

    def _attach(obj: bpy.types.Object) -> bpy.types.Object:
        obj.parent = head_root
        return obj

    # Unified sleek sculpted upper skull & elongated dragon snout (no detached blob spheres).
    upper_slices = [
        (-1.24, 0.01, 0.10, 0.07),
        (-1.12, 0.04, 0.22, 0.17),
        (-0.96, 0.06, 0.25, 0.20),
        (-0.74, 0.06, 0.22, 0.19),
        (-0.48, 0.08, 0.28, 0.22),
        (-0.22, 0.11, 0.36, 0.27),
        (0.06, 0.12, 0.43, 0.32),
        (0.32, 0.08, 0.44, 0.34),
        (0.56, 0.02, 0.42, 0.34),
    ]
    _attach(
        _build_lofted_tube("Head_UpperSkull", upper_slices, 32, scale_mat, coll, ridge_amp=0.16)
    )

    # Unified sculpted parted lower jaw sweeping cleanly beneath the snout.
    jaw_slices = [
        (-1.05, -0.34, 0.10, 0.06),
        (-0.88, -0.31, 0.19, 0.11),
        (-0.60, -0.25, 0.23, 0.13),
        (-0.28, -0.19, 0.29, 0.14),
        (0.06, -0.12, 0.36, 0.16),
        (0.34, -0.06, 0.37, 0.17),
    ]
    _attach(_build_lofted_tube("Head_LowerJaw", jaw_slices, 24, belly_mat, coll))

    for side in (-1.0, 1.0):
        # Sweeping sharp brow ridge curling backward toward antlers
        _attach(
            _create_curve_tube(
                f"BrowRidge_{side}",
                [
                    (Vector((side * 0.24, -0.44, 0.18)), 0.55),
                    (Vector((side * 0.35, -0.16, 0.27)), 1.0),
                    (Vector((side * 0.42, 0.16, 0.24)), 0.72),
                    (Vector((side * 0.48, 0.44, 0.20)), 0.18),
                ],
                bevel_depth=0.068,
                mat=scale_mat,
                coll=coll,
                res_u=12,
            )
        )
        # Sculpted nostril ridge integrated cleanly on snout tip
        _attach(
            _create_curve_tube(
                f"NostrilCurl_{side}",
                [
                    (Vector((side * 0.12, -1.16, 0.08)), 0.65),
                    (Vector((side * 0.22, -1.04, 0.16)), 0.85),
                    (Vector((side * 0.18, -0.90, 0.13)), 0.40),
                ],
                bevel_depth=0.045,
                mat=scale_mat,
                coll=coll,
                res_u=10,
            )
        )

        # Glowing molten amber eye with crisp vertical slit pupil clearly visible in 3/4 view.
        for ename, loc, sc, emat in (
            (f"Eye_{side}", (side * 0.33, -0.18, 0.15), (0.088, 0.088, 0.082), eye_mat),
            (f"Pupil_{side}", (side * 0.405, -0.22, 0.15), (0.015, 0.030, 0.064), pupil_mat),
        ):
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
            mesh = bpy.data.meshes.new(ename)
            bm.to_mesh(mesh)
            bm.free()
            _smooth_mesh(mesh)
            obj = bpy.data.objects.new(ename, mesh)
            obj.location = loc
            obj.scale = sc
            obj.data.materials.append(emat)
            _attach(_link(obj, coll))

        # Curved ivory upper & lower fangs
        for idx, (fy, fz, flen) in enumerate(
            ((-0.96, -0.05, 0.20), (-0.70, -0.06, 0.14), (-0.46, -0.06, 0.11))
        ):
            _attach(
                _create_curve_tube(
                    f"FangUp_{side}_{idx}",
                    [
                        (Vector((side * 0.16, fy, fz)), 1.0),
                        (Vector((side * 0.165, fy - 0.02, fz - flen * 0.55)), 0.48),
                        (Vector((side * 0.15, fy, fz - flen)), 0.05),
                    ],
                    bevel_depth=0.032 if idx == 0 else 0.022,
                    mat=ivory_mat,
                    coll=coll,
                    res_u=8,
                )
            )

        # Sweeping branching deer-like antlers
        _attach(
            _create_curve_tube(
                f"AntlerMain_{side}",
                [
                    (Vector((side * 0.22, 0.22, 0.28)), 1.0),
                    (Vector((side * 0.42, 0.64, 0.68)), 0.72),
                    (Vector((side * 0.58, 1.18, 1.12)), 0.45),
                    (Vector((side * 0.74, 1.66, 1.48)), 0.14),
                ],
                0.068,
                antler_mat,
                coll,
            )
        )
        _attach(
            _create_curve_tube(
                f"AntlerForkA_{side}",
                [
                    (Vector((side * 0.42, 0.64, 0.68)), 0.75),
                    (Vector((side * 0.68, 0.58, 1.06)), 0.40),
                    (Vector((side * 0.80, 0.48, 1.38)), 0.10),
                ],
                0.044,
                antler_mat,
                coll,
            )
        )
        _attach(
            _create_curve_tube(
                f"AntlerForkB_{side}",
                [
                    (Vector((side * 0.58, 1.18, 1.12)), 0.64),
                    (Vector((side * 0.48, 1.42, 1.54)), 0.30),
                    (Vector((side * 0.42, 1.64, 1.80)), 0.08),
                ],
                0.036,
                antler_mat,
                coll,
            )
        )

        # Long graceful golden whiskers streaming backward
        _attach(
            _create_curve_tube(
                f"Whisker_{side}",
                [
                    (Vector((side * 0.22, -1.04, 0.03)), 1.0),
                    (Vector((side * 0.70, -0.78, -0.14)), 0.74),
                    (Vector((side * 1.18, -0.05, 0.14)), 0.48),
                    (Vector((side * 1.52, 0.92, -0.10)), 0.28),
                    (Vector((side * 1.82, 1.80, 0.12)), 0.06),
                ],
                0.024,
                whisker_mat,
                coll,
                res_u=16,
            )
        )
        _attach(
            _create_curve_tube(
                f"JawTendril_{side}",
                [
                    (Vector((side * 0.22, -0.56, -0.20)), 1.0),
                    (Vector((side * 0.54, -0.16, -0.34)), 0.58),
                    (Vector((side * 0.88, 0.46, -0.22)), 0.14),
                ],
                0.018,
                whisker_mat,
                coll,
                res_u=12,
            )
        )

    # Flowing layered crimson mane streaming BACK along the neck (no stiff radial spikes).
    rng = random.Random(2026)
    for idx in range(52):
        ang = (idx / 52.0) * 2.0 * math.pi
        r_x = 0.40 * math.cos(ang)
        r_z = 0.30 * math.sin(ang) + 0.05
        length = rng.uniform(1.15, 2.05)
        swirl = rng.uniform(-0.22, 0.22)
        p0 = Vector((r_x, 0.30 + rng.uniform(-0.08, 0.14), r_z))
        p1 = p0 + Vector(
            (math.cos(ang) * 0.18 + swirl * 0.4, length * 0.45, math.sin(ang) * 0.14 + 0.08)
        )
        p2 = p1 + Vector((math.cos(ang) * 0.12 - swirl, length * 0.58, rng.uniform(-0.18, 0.22)))
        _attach(
            _create_curve_tube(
                f"ManeLock_{idx}",
                [(p0, 1.0), (p1, 0.62), (p2, 0.04)],
                bevel_depth=rng.uniform(0.032, 0.058),
                mat=mane_mat,
                coll=coll,
                res_u=10,
            )
        )


def _build_clawed_forelimbs(
    coll: bpy.types.Collection,
    scale_mat: bpy.types.Material,
    ivory_mat: bpy.types.Material,
) -> None:
    for side in (-1.0, 1.0):
        base, fwd, right, up = _spine_frame(0.18)
        shoulder = base + right * (side * 0.34) - up * 0.12
        elbow = shoulder + right * (side * 0.56) - up * 0.42 - fwd * 0.30
        wrist = elbow + right * (side * 0.20) - up * 0.36 - fwd * 0.52
        _create_curve_tube(
            f"Forelimb_{side}",
            [(shoulder, 1.0), (elbow, 0.72), (wrist, 0.50)],
            bevel_depth=0.14,
            mat=scale_mat,
            coll=coll,
        )
        for idx, spread in enumerate((-0.42, -0.14, 0.14, 0.42)):
            dir_v = Vector((spread * 0.75, -0.85, -0.45)).normalized()
            c0 = wrist + right * (spread * 0.18)
            c1 = c0 + dir_v * 0.25
            c2 = c1 + (dir_v + Vector((0.0, 0.0, -0.55))).normalized() * 0.22
            _create_curve_tube(
                f"Claw_{side}_{idx}",
                [(c0, 1.0), (c1, 0.52), (c2, 0.05)],
                bevel_depth=0.040,
                mat=ivory_mat,
                coll=coll,
                res_u=8,
            )


def _build_cloud_layers(coll: bpy.types.Collection, preset: str) -> None:
    """Wide seamless dark storm cloud sea hiding the shoreline and cradling the coils."""
    warm_cloud = _build_cloud_material("EzDragon_CloudWarm", 0.32, (0.58, 0.42, 0.30), 0.45)
    storm_cloud = _build_cloud_material(
        "EzDragon_CloudStorm",
        0.55 if preset == "storm_serpent_rim" else 0.42,
        (0.14, 0.18, 0.26),
        0.42,
    )
    placements = [
        ("Cloud_SeaBase", (0.0, 3.0, 0.4), (32.0, 26.0, 4.4), storm_cloud),
        ("Cloud_BackWall", (-3.5, 9.5, 3.2), (34.0, 12.0, 11.0), storm_cloud),
        ("Cloud_GoldenBreak", (-4.8, 4.8, 3.4), (10.5, 8.0, 5.2), warm_cloud),
        ("Cloud_MidCurl", (2.8, 3.5, 1.4), (11.0, 9.0, 3.8), storm_cloud),
    ]
    for name, loc, sc, mat in placements:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        obj.location = loc
        obj.scale = sc
        obj.data.materials.append(mat)
        _link(obj, coll)


def build_dragon_hero(
    coll: bpy.types.Collection,
    preset: str = "golden_cloud_break",
) -> None:
    """Build the procedural Chinese dragon hero and surrounding volumetric storm clouds."""
    scale_mat = _build_scale_material()
    belly_mat = _build_belly_material()
    antler_mat = _build_antler_material()
    mane_mat = _build_mane_material()
    whisker_mat = _build_whisker_material()
    eye_mat = _build_eye_material()
    pupil_mat = _build_pupil_material()
    ivory_mat = _build_ivory_material()

    if bpy.data.objects.get("dragon_external_hero") is None:
        _build_serpentine_body(coll, scale_mat, belly_mat, mane_mat)
        _build_head_and_features(
            coll,
            scale_mat,
            belly_mat,
            antler_mat,
            mane_mat,
            whisker_mat,
            eye_mat,
            pupil_mat,
            ivory_mat,
        )
        _build_clawed_forelimbs(coll, scale_mat, ivory_mat)

    _build_cloud_layers(coll, preset)
