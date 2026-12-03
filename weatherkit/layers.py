import bpy

from . import materials
from .graph import Graph, pigment
from .shaders import CHANNELS, maximum, relief


# Display name, pigment, roughness, relief depth in metres.
EFFECTS = {
    "RUST": ("Brown Corrosion", "906045", .84, .0024),
    "OXIDE": ("Dark Oxidation", "302620", .68, .0013),
    "OIL": ("Oil and Grease", "684321", .34, .00022),
    "SOOT": ("Soot", "302c28", .86, .00032),
    "WATER": ("Water Film", "777e7b", .33, .00012),
    "MINERALS": ("Mineral Deposits", "c8bda6", .82, .00085),
    "MOSS": ("Moss", "586734", .87, .0024),
    "MOLD": ("Mold", "3a3930", .77, .00064),
    "DUST": ("Settled Dust", "9b8d75", .83, .00036),
    "FLAKES": ("Flaking Finish", "81746a", .74, .0018),
}

RECIPES = {
    "everyday": ("DUST",), "gentle": ("DUST",), "neutral": (),
    "rain": ("WATER",), "interior": ("FLAKES", "DUST", "MOLD"),
    "factory": ("FLAKES", "RUST", "OXIDE", "SOOT", "OIL"),
    "village": ("FLAKES", "MINERALS", "MOSS", "WATER"),
    "kitchen": ("SOOT", "OIL"), "coast": ("RUST", "MINERALS"),
    "desert": ("FLAKES", "DUST"), "tropical": ("MOSS", "MOLD", "WATER"),
    "horror": ("FLAKES", "OXIDE", "MOLD", "SOOT"),
}

PLACEMENTS = ("Natural", "Edges", "Lower Areas", "Upward Faces", "All Over")
CONTROLS = {
    "Enabled": ("NodeSocketBool", True, None, None, "Include this layer in the material"),
    "Intensity": ("NodeSocketFloat", .75, 0, 2, "Strength of the deposit and its surface response"),
    "Opacity": ("NodeSocketFloat", 1, 0, 1, "Blend all channels of this layer with the layer below"),
    "Color": ("NodeSocketColor", None, None, None, "Color of the deposit or worn surface"),
    "Scale": ("NodeSocketFloat", 1, .15, 12, "Higher values produce smaller details"),
    "Distribution": ("NodeSocketFloat", 0, 0, 4, "Choose where to concentrate the layer"),
    "Coverage": ("NodeSocketFloat", .64, 0, 1, "Increase how far the effect spreads within its placement"),
    "Deposit Roughness": ("NodeSocketFloat", None, 0, 1, "Surface roughness inside the deposit"),
    "Bump": ("NodeSocketFloat", 1, 0, 2, "Strength of fine raised or recessed detail"),
    "Seed": ("NodeSocketFloat", 0, 0, 1000, "Changes the pattern while keeping the placement and scale"),
    "Placement Mask": ("NodeSocketFloat", 1, 0, 1, "White allows weathering. Connect a painted mask to restrict this layer"),
}
MAX_LAYERS = 12
VERSION = 2


def group(kind):
    for tree in bpy.data.node_groups:
        if tree.get("wk_effect_template") == kind and tree.get("wk_effect_version") == VERSION:
            return tree
    title, color, roughness, distance = EFFECTS[kind]
    g = Graph(f"WeatherKit · {title}")
    g.tree["wk_effect_template"] = kind
    g.tree["wk_effect_version"] = VERSION
    for name, (socket, default) in CHANNELS.items():
        g.socket(name, socket, default=default)
        g.socket(name, socket, output=True)
    g.socket("Coordinates", "NodeSocketVector")
    g.socket("Overall Strength", default=1)
    g.socket("Color Influence", default=1)
    for name, (socket, default, low, high, description) in CONTROLS.items():
        default = {"Color": pigment(color), "Deposit Roughness": roughness}.get(name, default)
        g.socket(name, socket, default=default, minimum=low, maximum=high, description=description)
    g.socket("Mask", output=True)
    g.socket("Previous Mask", default=0).hide_value = True
    g.socket("Combined Mask", output=True)
    i = g.node("NodeGroupInput").outputs
    o = g.node("NodeGroupOutput").inputs
    m = g.math

    def mul(a, b):
        return m("MULTIPLY", a, b)

    coords = i["Coordinates"]
    bounds = g.node("ShaderNodeTexCoord", "Object bounds for physical placement").outputs["Generated"]
    xyz = [g.separate(bounds, axis) for axis in "XYZ"]
    normals = g.node("ShaderNodeNewGeometry").outputs
    normal_z = g.separate(normals["True Normal"], "Z")
    up = g.ramp(normal_z, .26, .83)
    transform = g.node("ShaderNodeVectorTransform", "Object-space face orientation")
    transform.vector_type, transform.convert_from, transform.convert_to = "NORMAL", "WORLD", "OBJECT"
    g.put(transform.inputs[0], normals["True Normal"])
    local = transform.outputs[0]
    margins = [m("MINIMUM", v, m("SUBTRACT", 1, v)) for v in xyz]
    nearest = m("MINIMUM", margins[0], margins[1])
    side_axis = g.ramp(m("ABSOLUTE", g.separate(local, "X")), .32,.88)
    side = m("MINIMUM", g.mix(side_axis, margins[0], margins[1]), margins[2])
    top_axis = g.ramp(m("ABSOLUTE", g.separate(local, "Z")), .32,.88)
    edge = g.ramp(g.mix(top_axis, side, nearest), .009,.17,1,.01)
    low = g.ramp(xyz[2], .08, .52, 1, .035)
    pos = g.vec("ADD", g.vec("SCALE", coords, i["Scale"]), g.vec("SCALE", (.343,.583,.771), i["Seed"]))
    coarse = g.warp(pos, 11, .071, "Broken patch boundaries")
    grain = g.noise(pos, 118, 2, "Deposit microstructure")
    cells = g.cells(coarse, 12)

    if kind in {"RUST", "OXIDE"}:
        chips = g.cells(coarse, 27, "DISTANCE_TO_EDGE", "Fractured coating")
        texture = g.ramp(chips, .02, .16, 1, .11)
        shape = mul(texture, g.ramp(cells, .09, .61, 1, .10))
        if kind == "OXIDE":
            shape = mul(shape, g.ramp(grain, .27, .46, 1, .04))
        natural = maximum(g, edge, mul(low, .42), mul(texture, .27))
    elif kind in {"OIL", "WATER"}:
        puddle_pos = g.vec("MULTIPLY", coarse, (1, 1.25, .14))
        puddles = g.ramp(g.cells(puddle_pos, 3.6), .13, .50, 1, .035)
        runs = g.ramp(g.cells(g.vec("MULTIPLY", coarse, (7, 7, .28)), 8), .044,.23,1,0)
        drops = g.ramp(g.cells(coarse, 36), .055,.24, 1,.035)
        shape = g.mix(up, maximum(g, mul(runs, low), mul(drops, .87)), puddles)
        natural = g.mix(up, maximum(g, edge, mul(low,.72)), maximum(g, puddles, edge))
    elif kind in {"MOSS", "MOLD"}:
        colonies = g.ramp(cells, .10, .56, 1, .03)
        grain = g.ramp(g.cells(pos, 116 if kind == "MOSS" else 154), .099,.54,1,.11)
        shape = mul(colonies, g.ramp(grain, .08, .77, .37, 1))
        natural = maximum(g, mul(edge,.79), mul(low,.91))
    elif kind == "FLAKES":
        flakes = g.cells(coarse, 11, "DISTANCE_TO_EDGE")
        shape = mul(g.ramp(flakes,.024,.139,1,.12),g.ramp(cells,.14,.71,1,.37))
        natural = maximum(g, low, mul(edge,.86), .27)
    else:
        shape = g.ramp(cells, .11,.64,1,.21)
        if kind == "MINERALS":
            rim = g.cells(coarse, 8, "DISTANCE_TO_EDGE")
            shape = mul(shape, g.ramp(rim, .037,.17,1,.09))
        natural = maximum(g, edge, mul(up,.92), mul(low,.57))

    placement = natural
    for index, signal in enumerate((edge, low, up, 1), 1):
        placement = g.mix(g.ramp(i["Distribution"],index - .6,index - .4), placement, signal)
    threshold = m("SUBTRACT", 1, i["Coverage"])
    mask = g.ramp(mul(shape,placement), threshold, m("ADD", threshold, .24))
    mask = m("MINIMUM", 1, mul(mask, mul(i["Overall Strength"], i["Intensity"])))
    mask = mul(mask, mul(i["Placement Mask"], mul(i["Enabled"], i["Opacity"])))
    visible = mul(mask, i["Color Influence"])
    color = g.color("MIX", grain, g.color("MULTIPLY", .59, i["Color"], pigment("827e74")), i["Color"])
    wet = kind in {"OIL", "WATER"}
    color = g.color("MULTIPLY" if wet else "MIX", mul(visible, .56 if wet else .90), i["Base Color"], color)
    metal_target = 0 if not wet else i["Metallic"]
    height = mul(grain, mul(shape, -1 if kind in {"OXIDE", "FLAKES"} else 1))
    coat_target = maximum(g, i["Coat Weight"], .87) if wet else 0
    coat = g.mix(mask, i["Coat Weight"], coat_target)
    coat_roughness = g.mix(mask, i["Coat Roughness"], .065 if kind == "WATER" else .19) if wet else i["Coat Roughness"]
    if wet:
        coat_normal = g.vec("ADD", g.vec("SCALE", i["Coat Normal"], m("SUBTRACT", 1, mask)),
                           g.vec("SCALE", normals["Normal"], mask))
        normalize = g.node("ShaderNodeVectorMath")
        normalize.operation = "NORMALIZE"
        g.put(normalize.inputs[0], coat_normal)
        coat_normal = normalize.outputs["Vector"]
    else:
        coat_normal = i["Coat Normal"]
    values = (color, g.mix(mask, i["Roughness"], i["Deposit Roughness"]), g.mix(mask, i["Metallic"], metal_target),
              relief(g, i["Normal"], height, mask, mul(i["Bump"], distance)), coat, coat_roughness, coat_normal)
    for name, value in zip(CHANNELS, values):
        g.put(o[name], value)
    g.put(o["Mask"], mask)
    g.put(o["Combined Mask"], maximum(g, mask, i["Previous Mask"]))
    return g.finish()


def nodes(core):
    return sorted((n for n in core.id_data.nodes if n.get(materials.ROLE) == "effect"),
                  key=lambda n: n["wk_order"])


def combined_mask(core):
    stack = nodes(core)
    return stack[-1].outputs.get("Combined Mask", core.outputs["Mask"]) if stack else core.outputs["Mask"]


def upgrade(core):
    stack = nodes(core)
    tree = core.id_data
    for node in stack:
        if node.node_tree.get("wk_effect_version") == VERSION:
            continue
        incoming = [(socket.name, materials.source(socket)) for socket in node.inputs if socket.is_linked]
        values = [(socket.name, tuple(socket.default_value) if socket.type in {"VECTOR", "RGBA"}
                   else socket.default_value) for socket in node.inputs]
        outgoing = [(socket.name, link.to_socket) for socket in node.outputs for link in socket.links]
        node.node_tree = group(node["wk_effect"])
        for name, value in values:
            node.inputs[name].default_value = value
        for name, origin in incoming:
            tree.links.new(origin, node.inputs[name])
        for name, destination in outgoing:
            tree.links.new(node.outputs[name], destination)
    if stack:
        rebuild(core, stack, stack)


def rebuild(core, new, old):
    tree = core.id_data
    previous = old[-1] if old else core
    destinations = {name: [link.to_socket for link in previous.outputs[name].links
                          if link.to_node.get(materials.ROLE) != "effect"] for name in CHANNELS}
    last = core
    previous_mask = core.outputs["Mask"]
    coords = materials.source(core.inputs["Coordinates"])
    emission = next((n for n in tree.nodes if n.get(materials.ROLE) == "emission"), None)
    preview = materials.source(emission.inputs["Color"]) if emission else None
    show_combined = preview == previous.outputs.get("Combined Mask", core.outputs["Mask"]) if preview else False
    for index, node in enumerate(new):
        node["wk_order"] = index
        node.location = (core.location.x, core.location.y - 480 - index * 460)
        for name in CHANNELS:
            tree.links.new(last.outputs[name], node.inputs[name])
        if coords:
            tree.links.new(coords, node.inputs["Coordinates"])
        tree.links.new(core.outputs["Layer Enable"], node.inputs["Overall Strength"])
        tree.links.new(core.outputs["Layer Color"], node.inputs["Color Influence"])
        tree.links.new(previous_mask, node.inputs["Previous Mask"])
        previous_mask = node.outputs["Combined Mask"]
        last = node
    for name, sockets in destinations.items():
        for socket in sockets:
            tree.links.new(last.outputs[name], socket)
    if show_combined:
        tree.links.new(previous_mask, emission.inputs["Color"])
    for node in old:
        if node not in new:
            tree.nodes.remove(node)


def replace(core, configs, append=False):
    old = nodes(core)
    if len(configs) + (len(old) if append else 0) > MAX_LAYERS:
        raise ValueError(f"Use up to {MAX_LAYERS} weathering layers per material")
    materials.upgrade(core)
    if any(node.node_tree.get("wk_effect_version") != VERSION for node in old):
        upgrade(core)
    new = []
    for index, config in enumerate(configs):
        kind = config["effect"]
        node = materials.owned_node(core.id_data, "ShaderNodeGroup", "effect", (0, 0))
        node.node_tree = group(kind)
        node.label = EFFECTS[kind][0]
        node["wk_effect"] = kind
        if append:
            node.inputs["Seed"].default_value = ((len(old) + len(new)) * 17) % 101
        for name, value in config.get("values", {}).items():
            node.inputs[name].default_value = value
        if not append and index < len(old) and old[index]["wk_effect"] == kind:
            previous_mask = materials.source(old[index].inputs["Placement Mask"])
            if previous_mask and previous_mask.node not in old:
                core.id_data.links.new(previous_mask, node.inputs["Placement Mask"])
        new.append(node)
    rebuild(core, old + new if append else new, old)
    return new


def snapshot(core):
    return [{"effect": node["wk_effect"], "values": {
        name: list(node.inputs[name].default_value) if name == "Color" else node.inputs[name].default_value
        for name in CONTROLS if name in node.inputs
    }} for node in nodes(core)]
