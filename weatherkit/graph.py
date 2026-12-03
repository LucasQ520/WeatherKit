import bpy


class Graph:
    def __init__(self, name, kind="ShaderNodeTree"):
        self.tree = bpy.data.node_groups.new(name, kind)

    def socket(self, name, kind="NodeSocketFloat", output=False, default=None,
               minimum=None, maximum=None, description=""):
        socket = self.tree.interface.new_socket(
            name=name, in_out="OUTPUT" if output else "INPUT", socket_type=kind,
        )
        socket.description = description
        if default is not None:
            socket.default_value = default
        if minimum is not None:
            socket.min_value = minimum
        if maximum is not None:
            socket.max_value = maximum
        return socket

    def node(self, kind, label=""):
        node = self.tree.nodes.new(kind)
        node.label = label
        return node

    def put(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def math(self, operation, a, b=0.0, label=""):
        node = self.node("ShaderNodeMath", label)
        node.operation = operation
        self.put(node.inputs[0], a)
        self.put(node.inputs[1], b)
        return node.outputs[0]

    def vec(self, operation, a, b, label=""):
        node = self.node("ShaderNodeVectorMath", label)
        node.operation = operation
        self.put(node.inputs[0], a)
        self.put(node.inputs["Scale"] if operation == "SCALE" else node.inputs[1], b)
        return node.outputs["Value" if operation in {"DISTANCE", "DOT_PRODUCT"} else "Vector"]

    def separate(self, vector, axis):
        node = self.node("ShaderNodeSeparateXYZ")
        self.put(node.inputs[0], vector)
        return node.outputs[axis]

    def combine(self, x=0.0, y=0.0, z=0.0):
        node = self.node("ShaderNodeCombineXYZ")
        for socket, value in zip(node.inputs, (x, y, z)):
            self.put(socket, value)
        return node.outputs[0]

    def ramp(self, field, low, high, start=0.0, end=1.0, label=""):
        node = self.node("ShaderNodeMapRange", label)
        node.clamp = True
        node.interpolation_type = "SMOOTHSTEP"
        for name, value in zip(
            ("Value", "From Min", "From Max", "To Min", "To Max"),
            (field, low, high, start, end),
        ):
            self.put(node.inputs[name], value)
        return node.outputs[0]

    def noise(self, vector, scale, detail=2.0, label=""):
        node = self.node("ShaderNodeTexNoise", label)
        for name, value in (("Vector", vector), ("Scale", scale), ("Detail", detail)):
            self.put(node.inputs[name], value)
        return node.outputs["Fac"]

    def cells(self, vector, scale, feature="F1", label=""):
        node = self.node("ShaderNodeTexVoronoi", label)
        node.feature = feature
        self.put(node.inputs["Vector"], vector)
        self.put(node.inputs["Scale"], scale)
        return node.outputs["Distance"]

    def warp(self, vector, frequency, distance, label):
        node = self.node("ShaderNodeTexNoise", label)
        self.put(node.inputs["Vector"], vector)
        self.put(node.inputs["Scale"], frequency)
        node.inputs["Detail"].default_value = 2.0
        offset = self.vec("SUBTRACT", node.outputs["Color"], (.5, .5, .5))
        return self.vec("ADD", vector, self.vec("SCALE", offset, distance))

    def color(self, mode, factor, a, b, label=""):
        node = self.node("ShaderNodeMixRGB", label)
        node.blend_type = mode
        for socket, value in zip(node.inputs, (factor, a, b)):
            self.put(socket, value)
        return node.outputs[0]

    def mix(self, factor, a, b, label=""):
        node = self.node("ShaderNodeMix", label)
        node.data_type = "FLOAT"
        for index, value in zip((0, 2, 3), (factor, a, b)):
            self.put(node.inputs[index], value)
        return node.outputs[0]

    def finish(self):
        depths = {}
        sources = {}
        for link in self.tree.links:
            sources.setdefault(link.to_node.name, []).append(link.from_node)

        def depth(node):
            if node.name not in depths:
                depths[node.name] = max(
                    (depth(source) + 1 for source in sources.get(node.name, ())), default=0,
                )
            return depths[node.name]

        rows = {}
        for node in self.tree.nodes:
            column = depth(node)
            row = rows.get(column, 0)
            node.location = (column * 220, -row)
            node.width = 184
            rows[column] = row + (460 if node.bl_idname in {
                "ShaderNodeTexNoise", "NodeGroupInput", "ShaderNodeMapRange",
            } else 310)
        return self.tree


def pigment(hex_rgb):
    values = [int(hex_rgb[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
                 for v in values) + (1.0,)
