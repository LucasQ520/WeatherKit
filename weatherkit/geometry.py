import bpy

from .graph import Graph


EFFECTS = ("Curl", "Wrinkles", "Torn Edge", "Peel")
TEAR_SIDES = ("Tear Bottom", "Tear Top", "Tear Left", "Tear Right")
PARAMETERS = ("Subdivisions", *EFFECTS, "Edge", "Seed", *TEAR_SIDES, "Fray")
DEFAULTS = {"Subdivisions": 2, "Curl": .22, "Wrinkles": .10, "Torn Edge": 0,
            "Peel": 0, "Edge": 0, "Seed": 0}
TAG = "wk_paper_geometry"
TEAR_ATTRIBUTE = "wk_torn_edge"
VERSION = 2
BOARD_TAG = "wk_board_geometry"
BOARD_VERSION = 2
BOARD_INPUTS = ("Compression", "Denting", "Subdivisions")
BASIN_TAG = "wk_basin_geometry"
BASIN_INPUTS = ("Across", "Along", "Radius", "Depth", "Subdivisions")


def geometry_group():
    for group in bpy.data.node_groups:
        if group.get(TAG) == VERSION:
            return group
    g = Graph("WeatherKit · Paper Shape", "GeometryNodeTree")
    g.tree[TAG] = VERSION
    g.socket("Geometry", "NodeSocketGeometry")
    g.socket("Geometry", "NodeSocketGeometry", output=True)
    for name, unit, maximum, description in (
        ("Subdivisions", "NodeSocketInt", 6, "Linear subdivisions before shaping"),
        ("Curl", "NodeSocketFloat", 1, "Lift the corner opposite the attachment edge"),
        ("Wrinkles", "NodeSocketFloat", 1, "Small folds in the unsupported part of the sheet"),
        ("Torn Edge", "NodeSocketFloat", 1, "Trim the free edge along a ragged tear"),
        ("Peel", "NodeSocketFloat", 1, "Lift the detached lip of a pasted sheet"),
        ("Edge", "NodeSocketInt", 3, "Free edge in local space: 0 bottom, 1 top, 2 left, 3 right"),
        ("Seed", "NodeSocketInt", 1000, "Change the wrinkles and tear shape"),
    ):
        g.socket(name, unit, default=DEFAULTS[name], minimum=0, maximum=maximum,
                 description=description)
    for name in TEAR_SIDES:
        g.socket(name, default=0.0, minimum=0, maximum=1)
    g.socket("Fray", default=0.0, minimum=0, maximum=1,
             description="Fine fiber strands along genuinely torn margins")

    i = g.node("NodeGroupInput").outputs
    o = g.node("NodeGroupOutput").inputs
    m = g.math
    bounds = g.node("GeometryNodeBoundBox")
    g.put(bounds.inputs["Geometry"], i["Geometry"])
    dimensions = g.vec("SUBTRACT", bounds.outputs["Max"], bounds.outputs["Min"])
    position = g.node("GeometryNodeInputPosition").outputs[0]
    relative = g.vec("SUBTRACT", position, bounds.outputs["Min"])
    width = m("MAXIMUM", g.separate(dimensions, "X"), .00001)
    height = m("MAXIMUM", g.separate(dimensions, "Y"), .00001)
    u = m("DIVIDE", g.separate(relative, "X"), width)
    v = m("DIVIDE", g.separate(relative, "Y"), height)
    horizontal = m("LESS_THAN", i["Edge"], 1.5)
    alongside = g.mix(horizontal, v, u)
    inward = g.mix(horizontal, u, v)
    flip = m("MAXIMUM", m("COMPARE", i["Edge"], 1), m("COMPARE", i["Edge"], 3))
    inward = g.mix(flip, inward, m("SUBTRACT", 1, inward), "Distance from free edge")
    t = g.combine(alongside, inward, m("MULTIPLY", i["Seed"], .247))

    tissue = g.noise(g.vec("MULTIPLY", t, (2.7, .65, 1)), 9, 2, "Uneven paper tension")
    corner = g.ramp(alongside, .43, 1, .04, 1)
    lift_length = g.mix(i["Curl"], .25, .53)
    lift = g.ramp(inward, 0, lift_length, 1, 0, "Long bend from the attachment")
    curl = m("MULTIPLY", m("MULTIPLY", corner, m("POWER", lift, 1.68)), m("MULTIPLY", i["Curl"], .24))
    wrinkle = m("MULTIPLY", m("SUBTRACT", tissue, .5), m("MULTIPLY", i["Wrinkles"], .085))
    wrinkle = m("MULTIPLY", wrinkle, g.ramp(inward, .10, .84, 1, 0))
    glue = g.ramp(g.noise(t, 4.6, 2), .27, .72, .20, 1, "Uneven adhesion front")
    adhesion = m("MULTIPLY", g.ramp(alongside, .12, .92, .14, 1),
                 g.ramp(inward, 0, m("MULTIPLY", glue, .35), 1, 0, "Pasted edge lift"))
    peel = m("MULTIPLY", adhesion, m("MULTIPLY", i["Peel"], .18))
    metric = m("MINIMUM", width, height)
    subdivide = g.node("GeometryNodeSubdivideMesh")
    g.put(subdivide.inputs["Mesh"], i["Geometry"])
    g.put(subdivide.inputs["Level"], i["Subdivisions"])
    neighbors = g.node("GeometryNodeInputMeshEdgeNeighbors")
    edge_domain = g.node("GeometryNodeFieldOnDomain", "Identify the remaining open boundary")
    edge_domain.data_type = "FLOAT"
    edge_domain.domain = "EDGE"
    g.put(edge_domain.inputs["Value"], m("LESS_THAN", neighbors.outputs["Face Count"], 1.5))
    boundary = m("GREATER_THAN", edge_domain.outputs["Value"], .1)
    marked = 0.0
    removed = 0.0
    retreat = []
    for index, (name, side, distance) in enumerate(zip(
        TEAR_SIDES, (u, m("SUBTRACT", 1, u), m("SUBTRACT", 1, v), v),
        (v, m("SUBTRACT", 1, v), u, m("SUBTRACT", 1, u)),
    )):
        use = m("COMPARE", i["Edge"], index)
        amount = m("MAXIMUM", i[name], m("MULTIPLY", use, i["Torn Edge"]))
        seed = m("ADD", m("MULTIPLY", i["Seed"], .371), index * 7.71)
        path = g.combine(side, seed, 0)
        lobes = g.ramp(g.noise(path, 3.6, 2), .28, .69, .013, .183, "Large ripped sections")
        notches = g.ramp(g.noise(path, 13.7, 2), .39, .74, 0, .055, "Secondary notches")
        grain = m("MULTIPLY", g.noise(path, 57, 1), .013)
        extent = m("MULTIPLY", amount, m("ADD", m("ADD", lobes, notches), grain))
        delta = m("SUBTRACT", extent, distance)
        removed = m("MAXIMUM", removed, m("GREATER_THAN", delta, .0002))
        close = g.ramp(m("ABSOLUTE", delta), .018, .038, 1, 0)
        cut = m("MULTIPLY", m("MULTIPLY", boundary, close), g.ramp(extent, .0008, .015))
        marked = m("MAXIMUM", marked, cut)
        retreat.append(m("MULTIPLY", delta, cut))
    delete = g.node("GeometryNodeDeleteGeometry", "Trim torn faces")
    delete.domain = "FACE"
    g.put(delete.inputs["Geometry"], subdivide.outputs[0])
    g.put(delete.inputs["Selection"], removed)
    tuck = m("MULTIPLY", m("ADD", curl, peel), .34)
    tuck = m("MULTIPLY", tuck, g.mix(flip, 1, -1))
    dx = m("MULTIPLY", m("ADD", m("SUBTRACT", retreat[2], retreat[3]), g.mix(horizontal, tuck, 0)), width)
    dy = m("MULTIPLY", m("ADD", m("SUBTRACT", retreat[0], retreat[1]), g.mix(horizontal, 0, tuck)), height)
    dz = m("MULTIPLY", m("ADD", m("ADD", curl, wrinkle), peel), metric)
    shape = g.node("GeometryNodeSetPosition")
    g.put(shape.inputs["Offset"], g.combine(dx, dy, dz))
    mark = g.node("GeometryNodeStoreNamedAttribute", "Mark exposed torn fibers")
    mark.data_type = "FLOAT"
    mark.domain = "POINT"
    g.put(mark.inputs["Geometry"], delete.outputs[0])
    g.put(mark.inputs["Name"], TEAR_ATTRIBUTE)
    g.put(mark.inputs["Value"], marked)
    g.put(shape.inputs["Geometry"], mark.outputs[0])
    enabled = g.node("GeometryNodeSwitch", "Pass through an unchanged mesh at zero")
    enabled.input_type = "GEOMETRY"
    active = i[EFFECTS[0]]
    for name in (*EFFECTS[1:], *TEAR_SIDES):
        active = m("MAXIMUM", active, i[name])
    g.put(enabled.inputs["Switch"], m("GREATER_THAN", active, 0))
    g.put(enabled.inputs["False"], i["Geometry"])
    g.put(enabled.inputs["True"], frayed_geometry(g, shape.outputs[0], position, i["Fray"], metric))
    g.put(o["Geometry"], enabled.outputs[0])
    return g.finish()


def frayed_geometry(g, mesh, position, fray, metric):
    m = g.math
    attr = g.node("GeometryNodeInputNamedAttribute", "Only fray torn paper")
    attr.data_type = "FLOAT"
    attr.inputs["Name"].default_value = TEAR_ATTRIBUTE
    variation = g.noise(position, 931, 1, "Sparse edge fibers")
    selected = m("MULTIPLY", m("GREATER_THAN", attr.outputs[0], .65),
                 m("GREATER_THAN", variation, m("SUBTRACT", .91, m("MULTIPLY", fray, .40))))
    selected = m("MULTIPLY", selected, m("GREATER_THAN", fray, .001))
    line = g.node("GeometryNodeCurvePrimitiveLine")
    line.inputs["Start"].default_value = (-.15, 0, 0)
    line.inputs["End"].default_value = (1.0, 0, .28)
    curve = g.node("GeometryNodeCurvePrimitiveCircle")
    curve.inputs["Resolution"].default_value = 3
    curve.inputs["Radius"].default_value = .033
    tube = g.node("GeometryNodeCurveToMesh")
    g.put(tube.inputs["Curve"], line.outputs[0])
    g.put(tube.inputs["Profile Curve"], curve.outputs[0])
    fiber = g.node("GeometryNodeSetMaterial")
    material = bpy.data.materials.get("WeatherKit · Exposed paper pulp")
    if material is None:
        material = bpy.data.materials.new("WeatherKit · Exposed paper pulp")
        material.diffuse_color = (.55, .40, .24, 1)
        material.roughness = .89
    fiber.inputs["Material"].default_value = material
    g.put(fiber.inputs["Geometry"], tube.outputs[0])
    strands = g.node("GeometryNodeInstanceOnPoints")
    g.put(strands.inputs["Points"], mesh)
    g.put(strands.inputs["Selection"], selected)
    g.put(strands.inputs["Instance"], fiber.outputs[0])
    g.put(strands.inputs["Rotation"], g.combine(z=m("MULTIPLY", variation, 34.0)))
    length = m("MULTIPLY", metric, g.ramp(variation, .29, .91, .0016, .006))
    g.put(strands.inputs["Scale"], g.combine(length, length, length))
    realize = g.node("GeometryNodeRealizeInstances")
    g.put(realize.inputs["Geometry"], strands.outputs[0])
    join = g.node("GeometryNodeJoinGeometry")
    g.put(join.inputs["Geometry"], mesh)
    g.put(join.inputs["Geometry"], realize.outputs[0])
    return join.outputs[0]


def modifiers(obj):
    return [mod for mod in obj.modifiers
            if mod.type == "NODES" and mod.node_group and mod.node_group.get(TAG)]


def add_geometry(obj):
    existing = modifiers(obj)
    if existing:
        return existing[0]
    if obj.type != "MESH" or not obj.data.polygons:
        raise ValueError("Paper Shape needs a mesh sheet")
    lo = [min(v[axis] for v in obj.bound_box) for axis in range(3)]
    hi = [max(v[axis] for v in obj.bound_box) for axis in range(3)]
    x, y, z = (b - a for a, b in zip(lo, hi))
    if min(x, y) < .00001 or z > min(x, y) * .40:
        raise ValueError("Use a thin mesh oriented in its local XY plane")
    group = geometry_group()
    mod = obj.modifiers.new("WeatherKit Paper Shape", "NODES")
    mod.node_group = group
    for index, candidate in enumerate(obj.modifiers):
        if candidate.type == "SOLIDIFY":
            obj.modifiers.move(len(obj.modifiers) - 1, index)
            break
    return mod


def add_board_shape(obj):
    if obj.type != "MESH" or not obj.data.polygons:
        raise ValueError("Board Shape needs a mesh carton or paperboard panel")
    existing = next((mod for mod in obj.modifiers if mod.type == "NODES" and mod.node_group
                     and mod.node_group.get(BOARD_TAG)), None)
    if existing:
        return existing
    modifier = obj.modifiers.new("WeatherKit Board Shape", "NODES")
    modifier.node_group = board_group()
    return modifier


def board_group():
    for group in bpy.data.node_groups:
        if group.get(BOARD_TAG) == BOARD_VERSION:
            return group
    g = Graph("WeatherKit · Board Shape", "GeometryNodeTree")
    g.tree[BOARD_TAG] = BOARD_VERSION
    g.socket("Geometry", "NodeSocketGeometry")
    g.socket("Geometry", "NodeSocketGeometry", output=True)
    g.socket("Compression", default=.36, minimum=0, maximum=1)
    g.socket("Denting", default=.29, minimum=0, maximum=1)
    g.socket("Subdivisions", "NodeSocketInt", default=3, minimum=0, maximum=5)
    ins = g.node("NodeGroupInput").outputs
    out = g.node("NodeGroupOutput").inputs
    m = g.math
    bounds = g.node("GeometryNodeBoundBox")
    g.put(bounds.inputs["Geometry"], ins["Geometry"])
    axes = g.vec("SUBTRACT", bounds.outputs["Max"], bounds.outputs["Min"])
    axes = g.vec("MAXIMUM", axes, (.0001, .0001, .0001))
    position = g.node("GeometryNodeInputPosition").outputs[0]
    local = g.vec("DIVIDE", g.vec("SUBTRACT", position, bounds.outputs["Min"]), axes)
    x, y, z = (g.separate(local, axis) for axis in "XYZ")
    corner = m("MULTIPLY", g.ramp(x, .67, 1), g.ramp(y, 0, .29, 1, 0))
    compression = m("MULTIPLY", ins["Compression"], m("MULTIPLY", corner, g.ramp(z, .36, 1)))
    warped = g.warp(local, 9.5, .17, "Buckled carton wall")
    dent = m("MULTIPLY", ins["Denting"], g.ramp(g.vec("DISTANCE", warped, (.81, .055, .27)),
                                              .045, .36, 1, 0, "Localized impact"))
    span = m("MINIMUM", g.separate(axes, "X"), g.separate(axes, "Y"))
    normal = g.node("GeometryNodeInputNormal").outputs[0]
    buckle = m("MULTIPLY", compression, g.ramp(g.separate(warped,"Z"), .47,.78,1,0))
    push = g.vec("SCALE", normal, m("MULTIPLY", span, m("ADD",m("MULTIPLY", dent, -.18),
                                                       m("MULTIPLY",buckle,.093))))
    crush = g.combine(z=m("MULTIPLY", g.separate(axes, "Z"), m("MULTIPLY", compression, -.27)))
    subdivide = g.node("GeometryNodeSubdivideMesh")
    g.put(subdivide.inputs[0], ins["Geometry"])
    g.put(subdivide.inputs["Level"], ins["Subdivisions"])
    move = g.node("GeometryNodeSetPosition")
    g.put(move.inputs["Geometry"], subdivide.outputs[0])
    g.put(move.inputs["Offset"], g.vec("ADD", push, crush))
    smooth = g.node("GeometryNodeSetShadeSmooth", "Smooth the buckled panels")
    smooth.domain = "FACE"
    g.put(smooth.inputs["Geometry"], move.outputs[0])
    angles = g.node("GeometryNodeInputMeshEdgeAngle", "Retain the carton folds")
    folds = g.node("GeometryNodeSetShadeSmooth")
    folds.domain = "EDGE"
    g.put(folds.inputs["Geometry"], smooth.outputs[0])
    g.put(folds.inputs["Shade Smooth"], m("LESS_THAN", angles.outputs["Unsigned Angle"], .78))
    enabled = g.node("GeometryNodeSwitch")
    enabled.input_type = "GEOMETRY"
    g.put(enabled.inputs["Switch"], m("GREATER_THAN", m("ADD", ins["Compression"], ins["Denting"]), 0))
    g.put(enabled.inputs["False"], ins["Geometry"])
    g.put(enabled.inputs["True"], folds.outputs[0])
    g.put(out["Geometry"], enabled.outputs[0])
    return g.finish()


def add_basin(obj):
    if obj.type != "MESH" or not obj.data.polygons:
        raise ValueError("Puddle Basin needs a ground mesh in local XY")
    modifier = next((mod for mod in obj.modifiers if mod.type == "NODES" and mod.node_group
                     and mod.node_group.get(BASIN_TAG)), None)
    if modifier:
        return modifier
    group = next((group for group in bpy.data.node_groups if group.get(BASIN_TAG)), None)
    if group is None:
        group = basin_group()
    modifier = obj.modifiers.new("WeatherKit Puddle Basin", "NODES")
    modifier.node_group = group
    for index, candidate in enumerate(obj.modifiers):
        if candidate.type == "SOLIDIFY":
            obj.modifiers.move(len(obj.modifiers) - 1, index)
            break
    return modifier


def basin_group():
    g = Graph("WeatherKit · Puddle Basin", "GeometryNodeTree")
    g.tree[BASIN_TAG] = 1
    g.socket("Geometry", "NodeSocketGeometry")
    g.socket("Geometry", "NodeSocketGeometry", output=True)
    g.socket("Across", default=.5, minimum=0, maximum=1)
    g.socket("Along", default=.5, minimum=0, maximum=1)
    g.socket("Radius", default=.65, minimum=.01, maximum=10)
    g.socket("Depth", default=.035, minimum=0, maximum=.30)
    g.socket("Subdivisions", "NodeSocketInt", default=0, minimum=0, maximum=5)
    i = g.node("NodeGroupInput").outputs
    o = g.node("NodeGroupOutput").inputs
    m = g.math
    mesh = g.node("GeometryNodeSubdivideMesh")
    g.put(mesh.inputs["Mesh"], i["Geometry"])
    g.put(mesh.inputs["Level"], i["Subdivisions"])
    bounds = g.node("GeometryNodeBoundBox")
    g.put(bounds.inputs["Geometry"], i["Geometry"])
    axes = g.vec("SUBTRACT", bounds.outputs["Max"], bounds.outputs["Min"])
    center = g.vec("ADD", bounds.outputs["Min"],
                   g.vec("MULTIPLY", axes, g.combine(i["Across"], i["Along"])))
    position = g.node("GeometryNodeInputPosition").outputs[0]
    planar = g.vec("MULTIPLY", g.vec("SUBTRACT", position, center), (1, 1, 0))
    unit = g.vec("SCALE", planar, m("DIVIDE", 1, i["Radius"]))
    edge = g.warp(unit, 3.1, .24, "Uneven lip")
    falloff = g.ramp(g.vec("DISTANCE", edge, (0, 0, 0)), .17, 1, 1, 0)
    normal = g.node("GeometryNodeInputNormal").outputs[0]
    top = g.ramp(g.separate(normal, "Z"), .19, .66)
    mask = m("MULTIPLY", falloff, top)
    move = g.node("GeometryNodeSetPosition")
    g.put(move.inputs["Geometry"], mesh.outputs["Mesh"])
    g.put(move.inputs["Offset"], g.combine(z=m("MULTIPLY", mask, m("MULTIPLY", -1, i["Depth"]))))
    attr = g.node("GeometryNodeStoreNamedAttribute")
    attr.data_type = "FLOAT"
    attr.domain = "POINT"
    g.put(attr.inputs["Geometry"], move.outputs[0])
    g.put(attr.inputs["Name"], "wk_puddle_basin")
    g.put(attr.inputs["Value"], mask)
    enabled = g.node("GeometryNodeSwitch")
    enabled.input_type = "GEOMETRY"
    g.put(enabled.inputs["Switch"], m("GREATER_THAN", i["Depth"], 0))
    g.put(enabled.inputs["False"], i["Geometry"])
    g.put(enabled.inputs["True"], attr.outputs[0])
    g.put(o["Geometry"], enabled.outputs[0])
    return g.finish()


def identifiers(modifier, names=PARAMETERS):
    return {item.name: item.identifier for item in modifier.node_group.interface.items_tree
            if item.item_type == "SOCKET" and item.in_out == "INPUT" and item.name in names}


def get_input(modifier, identifier):
    if hasattr(modifier, "properties"):
        owner, prop = input_property(modifier, identifier)
        return getattr(owner, prop)
    return modifier[identifier]


def upgrade(modifier):
    board = bool(modifier.node_group.get(BOARD_TAG))
    tag, version, names = (BOARD_TAG, BOARD_VERSION, BOARD_INPUTS) if board else (TAG, VERSION, PARAMETERS)
    if modifier.node_group.get(tag) == version:
        return
    saved = {name: get_input(modifier, key) for name, key in identifiers(modifier, names).items()}
    modifier.node_group = board_group() if board else geometry_group()
    for name, key in identifiers(modifier, names).items():
        if name in saved:
            set_input(modifier, key, saved[name])


def input_property(modifier, identifier):
    if hasattr(modifier, "properties"):
        return getattr(modifier.properties.inputs, identifier), "value"
    return modifier, f'["{identifier}"]'


def set_input(modifier, identifier, value):
    if hasattr(modifier, "properties"):
        item, prop = input_property(modifier, identifier)
        setattr(item, prop, value)
    else:
        modifier[identifier] = value
