import bpy
from bpy_extras.anim_utils import action_get_channelbag_for_slot

from .environments import environment_values
from .graph import Graph
from .presets import PROFILES, settings
from .shaders import CHANNELS, VERSION, shader_group


ROLE = "wk_role"
PROFILE = "wk_profile"
OWNER = "wk_insert"


def weather_node(material):
    if material and material.node_tree:
        return next((node for node in material.node_tree.nodes if node.get(ROLE) == "layer"), None)
    return None


def source(socket):
    return socket.links[0].from_socket if socket.is_linked else None


def supported_target(material):
    if not material or not material.node_tree:
        raise ValueError("Use a material with an active node tree")
    tree = material.node_tree
    outputs = [node for node in tree.nodes if node.type == "OUTPUT_MATERIAL" and node.is_active_output]
    inputs = [node.inputs["Surface"] for node in outputs]
    shader = source(inputs[0]) if len(inputs) == 1 else None
    if shader and shader.node.get(ROLE) == "preview":
        shader = source(shader.node.inputs[1])
    if not shader or shader.node.type != "BSDF_PRINCIPLED":
        raise ValueError("Connect one Principled BSDF directly to the active Material Output")
    return shader.node, inputs[0]


def slot_material(obj, index, isolate):
    slot = obj.material_slots[index]
    material = slot.material
    local = isolated_slot(obj, index)
    if not isolate or (local and not shared_slot(obj, index)):
        return material
    copy = material.copy()
    copy.name = f"{material.name} · {obj.name}"
    if not local:
        obj[f"wk_original_{index}"] = material
        obj[f"wk_slot_link_{index}"] = slot.link
    obj[f"wk_local_{index}"] = copy
    slot.link = "OBJECT"
    slot.material = copy
    return copy


def shared_slot(obj, index):
    slot = obj.material_slots[index]
    material = slot.material
    if slot.link == "DATA" and obj.data.users > 1:
        return True
    local = isolated_slot(obj, index)
    if material.users <= (2 if local else 1):
        return False
    return any(candidate.material == material for other in bpy.data.objects
               for idx, candidate in enumerate(other.material_slots) if other != obj or idx != index)


def isolated_slot(obj, index):
    return obj.get(f"wk_local_{index}") == obj.material_slots[index].material and (
        f"wk_local_{index}" in obj
    )


def restore_slot(obj, index):
    if not isolated_slot(obj, index):
        return False
    slot = obj.material_slots[index]
    if obj[f"wk_slot_link_{index}"] == "DATA":
        slot.link = "DATA"
    else:
        slot.material = obj[f"wk_original_{index}"]
    for key in ("wk_local", "wk_original", "wk_slot_link"):
        del obj[f"{key}_{index}"]
    return True


def rollback_slot(obj, index, previous, was_isolated):
    slot = obj.material_slots[index]
    if slot.material == previous:
        return
    abandoned = slot.material
    if was_isolated:
        obj[f"wk_local_{index}"] = previous
        slot.material = previous
    else:
        restore_slot(obj, index)
    if abandoned and abandoned.users == 0:
        bpy.data.materials.remove(abandoned)


def owned_node(tree, kind, role, location):
    node = tree.nodes.new(kind)
    node[OWNER] = True
    node[ROLE] = role
    node.label = f"WeatherKit · {role.title()}"
    node.location = location
    return node


def configure(node, key, environment):
    for name, value in settings(key, environment).items():
        if name in node.inputs:
            node.inputs[name].default_value = value
    node[PROFILE] = key
    node["wk_environment"] = environment
    node.label = f"WeatherKit · {PROFILES[key].label}"


def set_environment(node, key):
    if node.node_tree.get("wk_graph_version", 1) < VERSION:
        upgrade(node)
    for name, value in environment_values(key).items():
        node.inputs[name].default_value = value
    node["wk_environment"] = key


def insert_channel(node, target, name):
    tree = node.id_data
    original = source(target.inputs[name])
    if name == "Normal":
        node.inputs["Authored Normal"].default_value = bool(original and not original.node.get(OWNER))
    if not original and name in {"Normal", "Coat Normal"}:
        geom = next((n for n in tree.nodes if n.get(ROLE) == "normal"), None)
        if geom is None:
            x, y = target.location_absolute
            geom = owned_node(tree, "ShaderNodeNewGeometry", "normal", (x - 570, y - 340))
        original = geom.outputs["Normal"]
    if original:
        tree.links.new(original, node.inputs[name])
    else:
        node.inputs[name].default_value = target.inputs[name].default_value
    tree.links.new(node.outputs[name], target.inputs[name])


def install(material, key, environment="everyday", use_uv=True):
    existing = weather_node(material)
    family = PROFILES[key].family
    if existing and existing.node_tree.get("wk_family") == family:
        if existing.node_tree.get("wk_graph_version", 1) < VERSION:
            upgrade(existing)
        if existing[PROFILE] != key:
            configure(existing, key, environment)
        elif existing["wk_environment"] != environment:
            set_environment(existing, environment)
        return existing

    target, _ = supported_target(material)
    group = shader_group(family)
    stack = []
    masks = []
    if existing:
        from . import layers
        stack = layers.snapshot(existing)
        for layer in layers.nodes(existing):
            socket = layer.inputs.get("Placement Mask")
            origin = source(socket) if socket is not None else None
            masks.append(origin if origin and not origin.node.get(OWNER) else None)
        remove(material)
    tree = material.node_tree
    x, y = target.location_absolute
    node = owned_node(tree, "ShaderNodeGroup", "layer", (x - 310, y))
    node.width = 250
    node.node_tree = group
    for name in CHANNELS:
        insert_channel(node, target, name)
    coords = owned_node(tree, "ShaderNodeTexCoord", "coordinates", (x - 570, y))
    tree.links.new(coords.outputs["UV" if family in {"paper", "fabric"} and use_uv else "Generated"],
                   node.inputs["Coordinates"])
    if family == "paper":
        artwork = source(node.inputs["Base Color"])
        if (artwork and artwork.node.type == "TEX_IMAGE" and artwork.name == "Color"
                and artwork.node.image and artwork.node.projection == "FLAT"
                and artwork.node.image.source in {"FILE", "GENERATED", "TILED"}):
            add_bleed_samples(tree, node, artwork.node, coords.outputs["UV"], x, y)
    configure(node, key, environment)
    if stack:
        for layer, origin in zip(layers.replace(node, stack), masks):
            if origin:
                tree.links.new(origin, layer.inputs["Placement Mask"])
    return node


def upgrade(node):
    old_version = node.node_tree.get("wk_graph_version", 1)
    if old_version == VERSION:
        return node
    key, environment = node[PROFILE], node["wk_environment"]
    group = shader_group(PROFILES[key].family)
    saved_inputs = []
    for socket in node.inputs:
        value = socket.default_value
        saved_inputs.append((socket.name, value if isinstance(value, (bool, float, int)) else tuple(value),
                             source(socket), socket.path_from_id("default_value")))
    saved_outputs = [(socket.name, link.to_socket) for socket in node.outputs for link in socket.links]
    tree = node.id_data
    node.node_tree = group
    configure(node, key, environment)
    old_asphalt = key == "asphalt" and old_version == 1
    redirects = {"Edge Wear": "Chipped Edges", "Dirt": "Dirt Accumulation", "Rain Streaks": "Water Stains"}
    paths = {}
    for name, value, linked, old_path in saved_inputs:
        name = redirects.get(name, name) if old_asphalt else name
        if name not in node.inputs:
            continue
        if old_version == 1 and name in {"Ink Mask", "Edge Mask"}:
            node.inputs[f"Manual {name}"].default_value = bool(linked) or value >= 0
            value = max(0, value)
        if linked or old_version >= 6 or not name.startswith("Env "):
            node.inputs[name].default_value = value
        paths[old_path] = node.inputs[name].path_from_id("default_value")
        if linked and source(node.inputs[name]) != linked:
            tree.links.new(linked, node.inputs[name])
    for name, destination in saved_outputs:
        if name in node.outputs and source(destination) != node.outputs[name]:
            tree.links.new(node.outputs[name], destination)
    normal = source(node.inputs["Normal"])
    node.inputs["Authored Normal"].default_value = bool(normal and not normal.node.get(OWNER))
    target = next((destination.node for name, destination in saved_outputs
                   if name == "Coat Weight" and destination.node.type == "BSDF_PRINCIPLED"), None)
    if target and old_version < 4:
        for name in ("Coat Roughness", "Coat Normal"):
            insert_channel(node, target, name)
    animation = tree.animation_data
    if animation and any(old != new for old, new in paths.items()):
        bag = action_get_channelbag_for_slot(animation.action, animation.action_slot)
        curves = list(animation.drivers)
        if bag:
            curves.extend(bag.fcurves)
        for curve in curves:
            if curve.data_path in paths:
                curve.data_path = paths[curve.data_path]
    from . import layers
    layers.upgrade(node)
    return node


def add_bleed_samples(tree, layer, image, uv, x, y):
    g = Graph("WeatherKit · Ink Neighbors")
    g.socket("Coordinates", "NodeSocketVector")
    g.socket("Width", default=.0017, minimum=0, maximum=.025)
    g.socket("Color", "NodeSocketColor", output=True)
    i = g.node("NodeGroupInput").outputs
    o = g.node("NodeGroupOutput").inputs
    neighbors = []
    for offset in ((1, .37, 0), (-.71, .82, 0), (.2, -1, 0)):
        sample = g.node("ShaderNodeTexImage")
        sample.image = image.image
        sample.interpolation = image.interpolation
        sample.extension = image.extension
        delta = g.vec("SCALE", offset, i["Width"])
        g.put(sample.inputs["Vector"], g.vec("ADD", i["Coordinates"], delta))
        neighbors.append(sample.outputs["Color"])
    a, b, c = neighbors
    g.put(o["Color"], g.color("MIX", 1 / 3, g.color("MIX", .5, a, b), c))
    neighbor_node = owned_node(tree, "ShaderNodeGroup", "ink neighbors", (x - 570, y - 670))
    neighbor_node.node_tree = g.finish()
    g.tree["wk_ink_samples"] = True
    tree.links.new(source(image.inputs[0]) or uv, neighbor_node.inputs["Coordinates"])
    tree.links.new(neighbor_node.outputs["Color"], layer.inputs["Bleed Sample"])
    layer.inputs["Has Bleed Sample"].default_value = 1.0


def set_preview(material, enabled, mask=None):
    tree = material.node_tree
    preview = next((node for node in tree.nodes if node.get(ROLE) == "preview"), None)
    if not enabled:
        if preview:
            original = source(preview.inputs[1])
            for outlet in list(preview.outputs[0].links):
                if original:
                    tree.links.new(original, outlet.to_socket)
            for node in tuple(tree.nodes):
                if node.get(ROLE) in {"preview", "emission"}:
                    tree.nodes.remove(node)
        return
    from . import layers
    if mask is None:
        mask = layers.combined_mask(weather_node(material))
    if preview:
        emission = next(node for node in tree.nodes if node.get(ROLE) == "emission")
        tree.links.new(mask, emission.inputs["Color"])
        return
    target, surface = supported_target(material)
    x, y = target.location_absolute
    emission = owned_node(tree, "ShaderNodeEmission", "emission", (x + 15, y - 630))
    preview = owned_node(tree, "ShaderNodeMixShader", "preview", (x + 220, y - 220))
    preview.inputs[0].default_value = 1
    tree.links.new(target.outputs[0], preview.inputs[1])
    tree.links.new(mask, emission.inputs["Color"])
    tree.links.new(emission.outputs[0], preview.inputs[2])
    tree.links.new(preview.outputs[0], surface)


def wood_displacement(material):
    return next((node for node in material.node_tree.nodes if node.get(ROLE) == "wood displacement"), None)


def set_wood_displacement(material, enabled):
    tree = material.node_tree
    node = wood_displacement(material)
    layer = weather_node(material)
    if not enabled:
        if node:
            if material.displacement_method == "BOTH":
                material.displacement_method = node["wk_previous_method"]
            if layer and "Mesh Relief" in layer.inputs:
                layer.inputs["Mesh Relief"].default_value = False
            tree.nodes.remove(node)
        return
    if node:
        return
    if not layer or layer.node_tree.get("wk_family") != "wood":
        raise ValueError("Apply a WeatherKit wood preset first")
    _, surface = supported_target(material)
    target = surface.node.inputs["Displacement"]
    if target.is_linked:
        raise ValueError("This material already has an authored displacement connection")
    upgrade(layer)
    x, y = surface.node.location_absolute
    node = owned_node(tree, "ShaderNodeDisplacement", "wood displacement", (x - 230, y - 300))
    node["wk_previous_method"] = material.displacement_method
    node.inputs["Midlevel"].default_value = 0
    node.inputs["Scale"].default_value = 1
    tree.links.new(layer.outputs["Wood Displacement"], node.inputs["Height"])
    tree.links.new(node.outputs[0], target)
    layer.inputs["Mesh Relief"].default_value = True
    material.displacement_method = "BOTH"


def remove(material):
    layer = weather_node(material)
    if not layer:
        return False
    tree = material.node_tree
    set_preview(material, False)
    set_wood_displacement(material, False)
    from . import layers
    effects = layers.nodes(layer)
    if effects:
        layers.rebuild(layer, [], effects)
    for name in CHANNELS:
        if name not in layer.inputs or name not in layer.outputs:
            continue
        original = source(layer.inputs[name])
        for link in list(layer.outputs[name].links):
            if original and not original.node.get(OWNER):
                tree.links.new(original, link.to_socket)
            else:
                tree.links.remove(link)
    for node in tuple(tree.nodes):
        if node.get(OWNER):
            group = node.node_tree if node.type == "GROUP" and node.node_tree else None
            tree.nodes.remove(node)
            if group and group.get("wk_ink_samples") and group.users == 0:
                bpy.data.node_groups.remove(group)
    return True
