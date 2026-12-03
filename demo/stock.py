"""Base materials and UVs for the archive and environment studies."""

from pathlib import Path

import bpy


def mapped_stock(
    material, directory, name, resolution, normal_strength=0.65, roughness_range=None, joint_channel=None
):
    tree = material.node_tree
    shader = tree.nodes.get("Principled BSDF")
    uv = tree.nodes.new("ShaderNodeTexCoord")
    uv.location = (-970, 150)
    maps = {}
    for index, channel in enumerate(
        ("diff", "rough", "nor_gl", *((joint_channel,) if joint_channel else ()))
    ):
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.label = {
            "diff": "Base color",
            "rough": "Scanned roughness",
            "nor_gl": "Tangent-space normal",
            "ao": "Recessed joints",
        }[channel]
        path = Path(directory) / f"{name}_{channel}_{resolution}.jpg"
        tex.image = bpy.data.images.load(str(path), check_existing=True)
        if channel != "diff":
            tex.image.colorspace_settings.name = "Non-Color"
        tree.links.new(uv.outputs["UV"], tex.inputs["Vector"])
        tex.location = (-730, 320 - 272 * index)
        maps[channel] = tex.outputs["Color"]
    tree.links.new(maps["diff"], shader.inputs["Base Color"])
    rough = maps["rough"]
    if roughness_range:
        remap = tree.nodes.new("ShaderNodeMapRange")
        remap.label = "Finish roughness range"
        remap.location = (-386, -10)
        remap.inputs["To Min"].default_value, remap.inputs["To Max"].default_value = roughness_range
        tree.links.new(rough, remap.inputs["Value"])
        rough = remap.outputs["Result"]
    tree.links.new(rough, shader.inputs["Roughness"])
    normal = tree.nodes.new("ShaderNodeNormalMap")
    normal.location = (-365, -315)
    normal.inputs["Strength"].default_value = normal_strength
    tree.links.new(maps["nor_gl"], normal.inputs["Color"])
    tree.links.new(normal.outputs["Normal"], shader.inputs["Normal"])
    return maps


def planar_uv(obj, width, horizontal=True, offset=(0.0, 0.0), along_x=False):
    """Use common metric UVs across objects or orient long grain along local X."""
    mesh = obj.data
    uv = mesh.uv_layers.active or mesh.uv_layers.new(name="Stock UV")
    matrix = obj.matrix_world
    for poly in mesh.polygons:
        axis = max(range(3), key=lambda index: abs(poly.normal[index]))
        for index in poly.loop_indices:
            local = mesh.vertices[mesh.loops[index].vertex_index].co
            if along_x:
                u, v = (local.y, local.x) if axis == 2 else (local.z, local.x if axis == 1 else local.y)
            else:
                world = matrix @ local
                u, v = (world.x, world.y) if horizontal else (world.x, world.z)
                if axis == 0:
                    u, v = world.y, world.z
                elif axis == 1 and horizontal:
                    u, v = world.x, world.z
            uv.data[index].uv = (u / width + offset[0], v / width + offset[1])


def joint_input(material, occlusion):
    layer = next(n for n in material.node_tree.nodes if n.get("wk_role") == "layer")
    tree = material.node_tree
    joint = tree.nodes.new("ShaderNodeMapRange")
    joint.label = "Existing recessed-joint map"
    joint.location = (-485, -710)
    joint.inputs["From Min"].default_value = 0.32
    joint.inputs["From Max"].default_value = 0.89
    joint.inputs["To Min"].default_value = 0.88
    joint.inputs["To Max"].default_value = 0.0
    tree.links.new(occlusion, joint.inputs["Value"])
    tree.links.new(joint.outputs["Result"], layer.inputs["Joint Mask"])
