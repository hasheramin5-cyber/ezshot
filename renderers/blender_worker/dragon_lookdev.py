# SPDX-License-Identifier: GPL-3.0-or-later
"""Showcase look-dev for Artec 3D 'Dragon with pearl' (CC-BY-4.0) in red/black/white (v3).

Deep imperial crimson carved lacquer + obsidian crevices + crisp white highlights,
luminous pure-white pearl detected dynamically in world space (claws stay crimson-black
via AO masking), snout-anchored curved whiskers, wet obsidian floor, and backlit mist.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Vector

DEFAULT_ARTEC_GLB = (
    Path(__file__).resolve().parents[2]
    / ".ezshot_cache"
    / "assets"
    / "dragon_with_pearl"
    / "dragon_with_pearl.glb"
)
FALLBACK_PEARL_CENTER = Vector((0.275, 0.530, 3.015))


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


def _nearest_vertex(verts: list[Vector], target: Vector) -> Vector:
    return min(verts, key=lambda v: (v - target).length_squared)


def _detect_pearl_center(hero: bpy.types.Object) -> tuple[Vector, float]:
    """Detect the clasped pearl orb center and radius from its claw-free upper crown."""
    verts = [v.co for v in hero.data.vertices]
    # Use the upper crown above the clasping claws so fingers do not skew the sphere center.
    crown = [v for v in verts if v.z > 3.11 and v.y > 0.30 and v.x > 0.05]
    if not crown:
        return FALLBACK_PEARL_CENTER.copy(), 0.185
    px = [v.x for v in crown]
    py = [v.y for v in crown]
    radius = 0.185
    center = Vector(
        (
            (min(px) + max(px)) * 0.5,
            (min(py) + max(py)) * 0.5,
            max(v.z for v in crown) - radius,
        )
    )
    return center, radius


def _build_red_black_white_dragon_material(
    pearl_center: Vector,
    pearl_radius: float,
) -> bpy.types.Material:
    """Deep oxblood/crimson lacquer + pure obsidian crevices + luminous pure white pearl."""
    mat = bpy.data.materials.new("EzDragon_CrimsonLacquer")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Deep Ambient Occlusion carves pure obsidian black into every carved scale groove.
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.inputs["Distance"].default_value = 0.24

    ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ao_ramp.color_ramp.elements[0].position = 0.18
    ao_ramp.color_ramp.elements[0].color = (0.002, 0.000, 0.000, 1.0)  # pure obsidian crevice
    mid = ao_ramp.color_ramp.elements.new(0.55)
    mid.color = (0.085, 0.001, 0.001, 1.0)  # deep oxblood red
    ao_ramp.color_ramp.elements[2].position = 0.92
    ao_ramp.color_ramp.elements[2].color = (0.28, 0.003, 0.003, 1.0)  # rich imperial crimson
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    # Geometry pointiness highlights sharp carved ridges, claws, and scale rims cleanly.
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pt_ramp = nt.nodes.new("ShaderNodeValToRGB")
    pt_ramp.color_ramp.elements[0].position = 0.50
    pt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    pt_ramp.color_ramp.elements[1].position = 0.62
    pt_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(geom.outputs["Pointiness"], pt_ramp.inputs["Fac"])

    ridge_mix = nt.nodes.new("ShaderNodeMix")
    ridge_mix.data_type = "RGBA"
    ridge_mix.inputs["B"].default_value = (0.52, 0.012, 0.010, 1.0)  # intense crimson edge
    nt.links.new(pt_ramp.outputs["Color"], ridge_mix.inputs["Factor"])
    nt.links.new(ao_ramp.outputs["Color"], ridge_mix.inputs["A"])

    # Subtle micro-grain noise so close-ups feel like carved cinnabar lacquer, not plastic.
    micro_noise = nt.nodes.new("ShaderNodeTexNoise")
    micro_noise.inputs["Scale"].default_value = 95.0
    micro_noise.inputs["Detail"].default_value = 8.0
    micro_noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], micro_noise.inputs["Vector"])

    # Glossy lacquer peaks, velvety satin grooves.
    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.clamp = True
    rough_map.inputs["From Min"].default_value = 0.25
    rough_map.inputs["From Max"].default_value = 0.88
    rough_map.inputs["To Min"].default_value = 0.44
    rough_map.inputs["To Max"].default_value = 0.14
    nt.links.new(ao.outputs["AO"], rough_map.inputs["Value"])

    # Spatial distance mask turning the clasped pearl pure luminous white (#FFFFFF).
    # Use a monotonic 0->1 MapRange then explicit SUBTRACT from 1.0 to avoid clamp inversion.
    pearl_dist = nt.nodes.new("ShaderNodeVectorMath")
    pearl_dist.operation = "DISTANCE"
    pearl_dist.inputs[1].default_value = (pearl_center.x, pearl_center.y, pearl_center.z)
    nt.links.new(geom.outputs["Position"], pearl_dist.inputs[0])

    pearl_ramp = nt.nodes.new("ShaderNodeMapRange")
    pearl_ramp.clamp = True
    pearl_ramp.inputs["From Min"].default_value = pearl_radius * 0.88
    pearl_ramp.inputs["From Max"].default_value = pearl_radius * 1.07
    pearl_ramp.inputs["To Min"].default_value = 0.0
    pearl_ramp.inputs["To Max"].default_value = 1.0
    nt.links.new(pearl_dist.outputs["Value"], pearl_ramp.inputs["Value"])

    pearl_inv = nt.nodes.new("ShaderNodeMath")
    pearl_inv.operation = "SUBTRACT"
    pearl_inv.use_clamp = True
    pearl_inv.inputs[0].default_value = 1.0
    nt.links.new(pearl_ramp.outputs["Result"], pearl_inv.inputs[1])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    z_gate = nt.nodes.new("ShaderNodeMapRange")
    z_gate.clamp = True
    z_gate.inputs["From Min"].default_value = pearl_center.z - 0.24
    z_gate.inputs["From Max"].default_value = pearl_center.z - 0.16
    z_gate.inputs["To Min"].default_value = 0.0
    z_gate.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], z_gate.inputs["Value"])

    # Keep dark recessed crevices around the clasping claws crimson/obsidian.
    ao_gate = nt.nodes.new("ShaderNodeMapRange")
    ao_gate.clamp = True
    ao_gate.inputs["From Min"].default_value = 0.22
    ao_gate.inputs["From Max"].default_value = 0.52
    ao_gate.inputs["To Min"].default_value = 0.0
    ao_gate.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], ao_gate.inputs["Value"])

    pearl_fac_z = nt.nodes.new("ShaderNodeMath")
    pearl_fac_z.operation = "MULTIPLY"
    nt.links.new(pearl_inv.outputs["Value"], pearl_fac_z.inputs[0])
    nt.links.new(z_gate.outputs["Result"], pearl_fac_z.inputs[1])

    pearl_fac = nt.nodes.new("ShaderNodeMath")
    pearl_fac.operation = "MULTIPLY"
    nt.links.new(pearl_fac_z.outputs["Value"], pearl_fac.inputs[0])
    nt.links.new(ao_gate.outputs["Result"], pearl_fac.inputs[1])

    # Blend Base Color -> pure luminous pearl white inside mask.
    color_mix = nt.nodes.new("ShaderNodeMix")
    color_mix.data_type = "RGBA"
    color_mix.inputs["B"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(pearl_fac.outputs["Value"], color_mix.inputs["Factor"])
    nt.links.new(ridge_mix.outputs["Result"], color_mix.inputs["A"])
    nt.links.new(color_mix.outputs["Result"], bsdf.inputs["Base Color"])

    rough_mix = nt.nodes.new("ShaderNodeMix")
    rough_mix.data_type = "FLOAT"
    rough_mix.inputs["B"].default_value = 0.08
    nt.links.new(pearl_fac.outputs["Value"], rough_mix.inputs["Factor"])
    nt.links.new(rough_map.outputs["Result"], rough_mix.inputs["A"])
    nt.links.new(rough_mix.outputs["Result"], bsdf.inputs["Roughness"])

    emit_scale = nt.nodes.new("ShaderNodeMath")
    emit_scale.operation = "MULTIPLY"
    emit_scale.inputs[1].default_value = 1.85
    nt.links.new(pearl_fac.outputs["Value"], emit_scale.inputs[0])
    _set_input(bsdf, ("Emission Color",), (1.0, 1.0, 1.0, 1.0))
    nt.links.new(emit_scale.outputs["Value"], bsdf.inputs["Emission Strength"])

    # Carved crimson lacquer with zero pink subsurface wash.
    _set_input(bsdf, ("Metallic",), 0.16)
    _set_input(bsdf, ("Specular IOR Level",), 0.72)
    _set_input(bsdf, ("Coat Weight",), 0.72)
    _set_input(bsdf, ("Coat Roughness",), 0.09)
    _set_input(bsdf, ("Subsurface Weight",), 0.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.0025
    nt.links.new(micro_noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_obsidian_floor(coll: bpy.types.Collection) -> None:
    """Wet dark obsidian studio floor reflecting deep red and pure white rim highlights."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=24.0)
    mesh = bpy.data.meshes.new("EzDragon_ObsidianFloor")
    bm.to_mesh(mesh)
    bm.free()

    mat = bpy.data.materials.new("EzDragon_ObsidianMat")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        _set_input(bsdf, ("Base Color",), (0.005, 0.005, 0.006, 1.0))
        _set_input(bsdf, ("Metallic",), 0.22)
        _set_input(bsdf, ("Coat Weight",), 0.70)
        _set_input(bsdf, ("Coat Roughness",), 0.07)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 3.2
        noise.inputs["Detail"].default_value = 6.0
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = 0.30
        mr.inputs["From Max"].default_value = 0.72
        mr.inputs["To Min"].default_value = 0.07
        mr.inputs["To Max"].default_value = 0.28
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    obj = bpy.data.objects.new("EzDragon_ObsidianFloor", mesh)
    obj.location = (0.0, 0.0, 0.0)
    obj.data.materials.append(mat)
    _link(obj, coll)


def _build_mist_volumes(coll: bpy.types.Collection, preset: str) -> None:
    """Subtle dark charcoal/crimson-rimmed volumetric mist wisps without washing out scales."""

    def _cloud_mat(name: str, color: tuple[float, float, float], density: float, scale: float):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        vol = nt.nodes.new("ShaderNodeVolumePrincipled")
        _set_input(vol, ("Color",), (*color, 1.0))
        _set_input(vol, ("Anisotropy",), 0.58)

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
        falloff.inputs["From Min"].default_value = 0.14
        falloff.inputs["From Max"].default_value = 0.48
        falloff.inputs["To Min"].default_value = 0.0
        falloff.inputs["To Max"].default_value = 1.0
        nt.links.new(length.outputs["Value"], falloff.inputs["Value"])

        falloff_inv = nt.nodes.new("ShaderNodeMath")
        falloff_inv.operation = "SUBTRACT"
        falloff_inv.use_clamp = True
        falloff_inv.inputs[0].default_value = 1.0
        nt.links.new(falloff.outputs["Result"], falloff_inv.inputs[1])

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.68
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

        remap = nt.nodes.new("ShaderNodeMapRange")
        remap.clamp = True
        remap.inputs["From Min"].default_value = 0.44
        remap.inputs["From Max"].default_value = 0.78
        remap.inputs["To Min"].default_value = 0.0
        remap.inputs["To Max"].default_value = density
        nt.links.new(noise.outputs["Fac"], remap.inputs["Value"])

        mult = nt.nodes.new("ShaderNodeMath")
        mult.operation = "MULTIPLY"
        nt.links.new(remap.outputs["Result"], mult.inputs[0])
        nt.links.new(falloff_inv.outputs["Value"], mult.inputs[1])
        nt.links.new(mult.outputs["Value"], vol.inputs["Density"])
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
        return mat

    back_mat = _cloud_mat("EzDragon_MistBack", (0.42, 0.42, 0.45), 0.11, 1.15)
    low_mat = _cloud_mat(
        "EzDragon_MistLow",
        (0.26, 0.04, 0.04),
        0.11 if preset == "storm_serpent_rim" else 0.06,
        0.85,
    )

    for name, loc, sc, mat in (
        ("Mist_BackHalo", (-2.2, 2.8, 2.45), (7.5, 4.5, 4.4), back_mat),
        ("Mist_LowCurl", (0.0, 0.4, 0.42), (9.5, 8.0, 1.6), low_mat),
    ):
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


def _build_hybrid_whiskers(hero: bpy.types.Object, coll: bpy.types.Collection) -> None:
    """Upper-nostril anchored tapered crimson lacquer whiskers curving clear of eye and mouth."""
    mat = bpy.data.materials.new("EzDragon_WhiskerLacquer")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_input(bsdf, ("Base Color",), (0.22, 0.008, 0.008, 1.0))
        _set_input(bsdf, ("Metallic",), 0.22)
        _set_input(bsdf, ("Roughness",), 0.16)
        _set_input(bsdf, ("Coat Weight",), 0.75)
        _set_input(bsdf, ("Coat Roughness",), 0.09)

    verts = [v.co for v in hero.data.vertices]
    # Restrict strictly to the upper snout dome above the open mouth, isolated from the pearl.
    head_pts = [
        v for v in verts if 2.88 < v.z < 3.06 and -0.45 < v.x < -0.05 and -0.18 < v.y < 0.22
    ]
    if not head_pts:
        return

    near_anchor = _nearest_vertex(head_pts, Vector((-0.17, -0.06, 2.95)))
    far_anchor = _nearest_vertex(head_pts, Vector((-0.16, 0.14, 2.96)))
    snout_core = Vector((-0.26, 0.04, 2.94))
    near_root = near_anchor.lerp(snout_core, 0.10)
    far_root = far_anchor.lerp(snout_core, 0.10)

    whisker_defs = (
        (
            "Whisker_L",
            [
                (near_root, 1.0),
                (near_anchor + Vector((-0.07, -0.13, 0.04)), 0.65),
                (near_anchor + Vector((-0.24, -0.25, 0.02)), 0.38),
                (near_anchor + Vector((-0.46, -0.34, 0.09)), 0.18),
                (near_anchor + Vector((-0.70, -0.40, 0.01)), 0.03),
            ],
        ),
        (
            "Whisker_R",
            [
                (far_root, 1.0),
                (far_anchor + Vector((-0.09, 0.14, 0.05)), 0.65),
                (far_anchor + Vector((-0.27, 0.28, 0.03)), 0.38),
                (far_anchor + Vector((-0.50, 0.38, 0.10)), 0.18),
                (far_anchor + Vector((-0.74, 0.45, 0.02)), 0.03),
            ],
        ),
    )
    for name, pts in whisker_defs:
        cdata = bpy.data.curves.new(name, type="CURVE")
        cdata.dimensions = "3D"
        cdata.resolution_u = 20
        cdata.bevel_depth = 0.0068
        cdata.bevel_resolution = 6
        cdata.use_fill_caps = True
        sp = cdata.splines.new("NURBS")
        sp.points.add(len(pts) - 1)
        for idx, (pt, rad) in enumerate(pts):
            sp.points[idx].co = (pt.x, pt.y, pt.z, 1.0)
            sp.points[idx].radius = max(0.03, rad)
        sp.use_endpoint_u = True
        obj = bpy.data.objects.new(name, cdata)
        obj.data.materials.append(mat)
        _link(obj, coll)


def _retarget_pearl_light(pearl_center: Vector) -> None:
    """Keep the white pearl glow light positioned immediately beside the detected pearl."""
    light = bpy.data.objects.get("showcase_pearl_glow")
    if light is not None:
        # Offset slightly toward the front-right 3/4 camera (+X, -Y) so it illuminates the face.
        light.location = pearl_center + Vector((0.18, -0.22, 0.02))


def _import_and_normalize_artec_dragon(
    glb_path: Path,
    coll: bpy.types.Collection,
) -> bpy.types.Object:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in imported:
        o.select_set(True)
    bpy.context.view_layer.objects.active = imported[0]
    if len(imported) > 1:
        bpy.ops.object.join()
    hero = bpy.context.view_layer.objects.active
    hero.name = "EzDragon_ArtecHero"
    # Preserve the glTF parent's visual pose, then bake matrix_world into mesh vertices.
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    bb = [Vector(c) for c in hero.bound_box]
    mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    size = mx - mn
    scale_f = 3.2 / max(size.x, size.y, size.z)
    center = (mn + mx) * 0.5
    hero.location = (-center.x * scale_f, -center.y * scale_f, -mn.z * scale_f)
    hero.scale = (scale_f, scale_f, scale_f)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Unparent while preserving world transform so v.co, Geometry Position, and world align.
    if hero.parent is not None:
        mw = hero.matrix_world.copy()
        old_parent = hero.parent
        hero.parent = None
        hero.matrix_world = mw
        bpy.ops.object.select_all(action="DESELECT")
        hero.select_set(True)
        bpy.context.view_layer.objects.active = hero
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if old_parent.type == "EMPTY" and len(old_parent.children) == 0:
            bpy.data.objects.remove(old_parent, do_unlink=True)

    # Re-ground base cleanly to z = 0.0 in true world space.
    world_min_z = min(v.co.z for v in hero.data.vertices)
    if abs(world_min_z) > 1e-4:
        hero.location.z -= world_min_z
        bpy.ops.object.select_all(action="DESELECT")
        hero.select_set(True)
        bpy.context.view_layer.objects.active = hero
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    for old_coll in list(hero.users_collection):
        old_coll.objects.unlink(hero)
    _link(hero, coll)
    _smooth_mesh(hero.data)
    return hero


def build_dragon_hero(
    coll: bpy.types.Collection,
    preset: str = "golden_cloud_break",
) -> None:
    """Build the Artec 3D red/black/white showcase dragon hero with mist and whiskers."""
    ext_root = bpy.data.objects.get("dragon_external_hero")
    pearl_center = FALLBACK_PEARL_CENTER.copy()
    pearl_radius = 0.185

    if ext_root is not None:
        dragon_mat = _build_red_black_white_dragon_material(pearl_center, pearl_radius)
        for child in ext_root.children_recursive:
            if child.type == "MESH":
                child.data.materials.clear()
                child.data.materials.append(dragon_mat)
                _smooth_mesh(child.data)
    elif DEFAULT_ARTEC_GLB.is_file():
        hero = _import_and_normalize_artec_dragon(DEFAULT_ARTEC_GLB, coll)
        pearl_center, pearl_radius = _detect_pearl_center(hero)
        dragon_mat = _build_red_black_white_dragon_material(pearl_center, pearl_radius)
        hero.data.materials.clear()
        hero.data.materials.append(dragon_mat)
        _build_hybrid_whiskers(hero, coll)
        _retarget_pearl_light(pearl_center)
    else:
        dragon_mat = _build_red_black_white_dragon_material(pearl_center, pearl_radius)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.9)
        mesh = bpy.data.meshes.new("EzDragon_Fallback")
        bm.to_mesh(mesh)
        bm.free()
        _smooth_mesh(mesh)
        obj = bpy.data.objects.new("EzDragon_Fallback", mesh)
        obj.location = (0.0, 0.0, 1.5)
        obj.data.materials.append(dragon_mat)
        _link(obj, coll)

    _build_obsidian_floor(coll)
    _build_mist_volumes(coll, preset)
