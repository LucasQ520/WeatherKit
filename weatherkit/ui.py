import json
import math
from pathlib import Path
import random

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from bpy_extras.io_utils import ExportHelper, ImportHelper

from . import geometry, layers, library, materials
from .presets import AGING, ENVIRONMENTS, PAPER, PROFILES, SURFACE, WOOD_CONDITIONS, settings as defaults, suggest, suggestion
from .shaders import ADVANCED, COLOR_CONTROLS, EFFECT_HINTS, VERSION, shader_group


PROFILES_UI = [("auto", "Automatic", "Suggest a preset from the material name")]
PROFILES_UI += [(key, profile.label, "") for key, profile in PROFILES.items()]
ENVIRONMENTS_UI = [(key, env.name, env.description) for key, env in ENVIRONMENTS.items()]
LAYER_UI = [(key, recipe[0], "") for key, recipe in layers.EFFECTS.items()]
WOOD_UI = [(key, label, "") for key, (label, _) in WOOD_CONDITIONS.items()]
NAMES = {
    "Chipped Paint": "Paint Loss", "Darkened Grain": "Aged Grain", "Varnish Failure": "Worn Finish",
    "Material Damage": "Surface Damage", "Weather Roughness": "Weathered Roughness",
    "Substrate": "Exposed Material", "Weather Tint": "Aging Color", "Scale": "Pattern Size",
    "Detail Scale": "Fine Detail Scale", "Coating Response": "Finish Response", "Dampness": "Damp Patches",
    "Corner Curl Shading": "Curl Shadows", "Torn Fibers": "Frayed Edges", "Plaster Loss": "Peeling Plaster",
    "Stain Spread": "Stain Reach", "Joint Mask": "Joints", "Coating Defect Mask": "Existing Paint Damage",
    "Moisture Mask": "Moisture Source", "Authored Normal": "Keep Original Bump",
}


class WeatherKitSettings(bpy.types.PropertyGroup):
    preset: EnumProperty(name="Material Preset", items=PROFILES_UI, default="auto")
    environment: EnumProperty(name="Environment", items=ENVIRONMENTS_UI, default="everyday")
    scope: EnumProperty(name="Scope", items=(
        ("ACTIVE", "Active Material", "Use the active object's active material slot"),
        ("SELECTED", "Selected Objects", "Use the active slot of every selected mesh"),
        ("ALL_SLOTS", "All Selected Slots", "Use every material slot on selected meshes"),
    ))
    isolate: BoolProperty(name="Affect Selected Objects Only", default=True,
                          description="Use object material overrides and retain original assignments")
    mode: EnumProperty(name="Workspace", items=(
        ("QUICK", "Quick", "Apply a preset and set the overall age", 2),
        ("CUSTOMIZE", "Customize", "Adjust the effects on the active material", 0),
        ("ADVANCED", "Advanced", "Edit surface channels, placement and layers", 1),
    ), default="QUICK")
    start_age: FloatProperty(name="Age", min=0, max=1, default=.67,
                             description="How far aging has progressed, from fresh to extreme")
    start_influence: FloatProperty(name="Environment Influence", min=0, max=1, default=1,
                                   description="Blend in exposure effects from the selected environment")
    layer_effect: EnumProperty(name="Effect", items=LAYER_UI)
    layer_index: IntProperty(default=0, min=0)
    copied_preset: StringProperty(options={"SKIP_SAVE"})
    gallery_environment: EnumProperty(items=library.environments, options={"SKIP_SAVE"})
    gallery_material: EnumProperty(items=library.materials, options={"SKIP_SAVE"})
    bake_resolution: EnumProperty(name="Image Size", items=[(str(size), f"{size} × {size}", "")
                                                            for size in (512, 1024, 2048, 4096)], default="1024")


def active_layer(context):
    obj = context.object
    material = obj.active_material if obj and not obj.library else None
    return materials.weather_node(material) if material and not material.library else None


def targets(context):
    settings = context.scene.weatherkit
    objects = [context.object] if settings.scope == "ACTIVE" else context.selected_objects
    for obj in objects:
        if obj and obj.type == "MESH" and not obj.library:
            indices = range(len(obj.material_slots)) if settings.scope == "ALL_SLOTS" else (
                (obj.active_material_index,) if obj.material_slots else ()
            )
            for index in indices:
                if obj.material_slots[index].material:
                    yield obj, index


def comparison_slots(context):
    for obj, index in targets(context):
        material = obj.material_slots[index].material
        layer = materials.weather_node(material)
        if layer and (not material.library or context.scene.weatherkit.isolate):
            yield obj, index, layer


class WEATHERKIT_OT_apply(bpy.types.Operator):
    bl_idname = "weatherkit.apply"
    bl_label = "Apply Weathering"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        settings = context.scene.weatherkit
        changed, seen, errors = 0, set(), []
        for obj, index in targets(context):
            original = obj.material_slots[index].material
            if not settings.isolate and original in seen:
                continue
            seen.add(original)
            if original.library and not settings.isolate:
                errors.append(f"{obj.name} has a linked material. Enable object-only changes.")
                continue
            existing = materials.weather_node(original)
            preset = settings.preset
            if preset == "auto":
                preset = existing[materials.PROFILE] if existing else suggest(original.name)
            age = existing.inputs["Age"].default_value if existing else settings.start_age
            influence = (existing.inputs["Environmental Influence"].default_value
                         if existing and "Environmental Influence" in existing.inputs else settings.start_influence)
            was_isolated = materials.isolated_slot(obj, index)
            try:
                if not existing:
                    materials.supported_target(original)
                material = materials.slot_material(obj, index, settings.isolate)
                layer = materials.install(material, preset, settings.environment, bool(obj.data.uv_layers))
                layer.inputs["Age"].default_value = age if settings.scope == "ACTIVE" else settings.start_age
                layer.inputs["Environmental Influence"].default_value = (
                    influence if settings.scope == "ACTIVE" else settings.start_influence)
                layer.inputs["On"].default_value = 1
                materials.set_preview(material, False)
            except (ValueError, RuntimeError) as exc:
                materials.rollback_slot(obj, index, original, was_isolated)
                errors.append(f"{obj.name} · {exc}")
                continue
            changed += 1
        if errors:
            self.report({"WARNING"}, errors[0] + (f" ({len(errors)} skipped)" if len(errors) > 1 else ""))
        if changed:
            return {"FINISHED"}
        if not errors:
            self.report({"WARNING"}, "Select a mesh with a material assigned")
        return {"CANCELLED"}


class WEATHERKIT_OT_remove(bpy.types.Operator):
    bl_idname = "weatherkit.remove"
    bl_label = "Remove Weathering"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        changed = False
        for obj, index in targets(context):
            material = obj.material_slots[index].material
            if materials.restore_slot(obj, index):
                if material.users == 0:
                    bpy.data.materials.remove(material)
                changed = True
            elif not material.library:
                changed = materials.remove(material) or changed
        return {"FINISHED"} if changed else {"CANCELLED"}


class WEATHERKIT_OT_reset(bpy.types.Operator):
    bl_idname = "weatherkit.reset"
    bl_label = "Reset Settings"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        layer = active_layer(context)
        if not layer:
            return {"CANCELLED"}
        for item in layer.node_tree.interface.items_tree:
            if item.name in ("Edge Mask", "Ink Mask", "Stain Center", "Scorch Center",
                             "Fiber Direction", "Fold Position", "Mask", "Manual Edge Mask",
                             "Manual Ink Mask", "Contact Center", "Contact Radius", "Joint Mask",
                             "Moisture Mask", "Manual Puddles", "Puddle Mask", "Ring Center",
                             "Ring Radius", "Ring Aspect", "Brick Variation"):
                layer.inputs[item.name].default_value = item.default_value
        materials.configure(layer, layer[materials.PROFILE], layer["wk_environment"])
        layer.inputs["On"].default_value = 1
        materials.set_preview(context.object.active_material, False)
        for name in tuple(layer.keys()):
            if name.startswith("wk_disabled_"):
                del layer[name]
        if layers.nodes(layer):
            layers.replace(layer, [])
        sampler = ink_sampler(layer)
        if sampler:
            sampler.inputs["Width"].default_value = (
                sampler.node_tree.interface.items_tree["Width"].default_value
            )
        return {"FINISHED"}


class WEATHERKIT_OT_compare(bpy.types.Operator):
    bl_idname = "weatherkit.compare"
    bl_label = "Before / After"
    bl_options = {"REGISTER", "UNDO"}

    state: EnumProperty(items=(("TOGGLE", "Toggle", ""), ("BEFORE", "Before", ""), ("AFTER", "After", "")))

    def execute(self, context):
        slots = list(comparison_slots(context))
        if not slots:
            return {"CANCELLED"}
        after = self.state == "AFTER" or (self.state == "TOGGLE" and not all(
            node.inputs["On"].default_value >= .5 for _, _, node in slots))
        isolate = context.scene.weatherkit.isolate
        changed = set()
        for obj, index, node in slots:
            original = obj.material_slots[index].material
            if original in changed:
                continue
            has_preview = any(n.get(materials.ROLE) == "preview" for n in node.id_data.nodes)
            if bool(node.inputs["On"].default_value >= .5) == after and not has_preview:
                continue
            material = materials.slot_material(obj, index, isolate)
            materials.weather_node(material).inputs["On"].default_value = float(after)
            materials.set_preview(material, False)
            if not isolate:
                changed.add(material)
        return {"FINISHED"}


class WEATHERKIT_OT_preview(bpy.types.Operator):
    bl_idname = "weatherkit.preview_mask"
    bl_label = "Toggle Mask Preview"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        layer = active_layer(context)
        if not layer:
            return {"CANCELLED"}
        material = context.object.active_material
        try:
            materials.upgrade(layer)
            emission = next((n for n in material.node_tree.nodes if n.get(materials.ROLE) == "emission"), None)
            enabled = not emission or materials.source(emission.inputs["Color"]) != layers.combined_mask(layer)
            materials.set_preview(material, enabled)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class WEATHERKIT_OT_geometry(bpy.types.Operator):
    bl_idname = "weatherkit.geometry"
    bl_label = "Paper Shape"
    bl_options = {"REGISTER", "UNDO"}

    action: EnumProperty(items=(("ADD", "Add", ""), ("REMOVE", "Remove", ""),
                                ("BOARD", "Add Board Shape", ""), ("REMOVE_BOARD", "Remove Board Shape", ""),
                                ("BASIN", "Add Puddle Basin", ""), ("REMOVE_BASIN", "Remove Puddle Basin", ""),
                                ("UPGRADE", "Update Paper Shape", ""), ("UPGRADE_BOARD", "Update Board Shape", ""),
                                ("WOOD_DEPTH", "Enable Wood Displacement", ""),
                                ("REMOVE_WOOD_DEPTH", "Remove Wood Displacement", "")))

    def execute(self, context):
        obj = context.object
        if not obj or obj.type != "MESH" or obj.library:
            return {"CANCELLED"}
        if self.action == "REMOVE":
            for modifier in geometry.modifiers(obj):
                obj.modifiers.remove(modifier)
            return {"FINISHED"}
        if self.action in {"REMOVE_BOARD", "REMOVE_BASIN"}:
            tag = geometry.BOARD_TAG if self.action == "REMOVE_BOARD" else geometry.BASIN_TAG
            for modifier in tuple(obj.modifiers):
                if modifier.type == "NODES" and modifier.node_group and modifier.node_group.get(tag):
                    obj.modifiers.remove(modifier)
            return {"FINISHED"}
        if self.action in {"WOOD_DEPTH", "REMOVE_WOOD_DEPTH"}:
            original = obj.active_material
            if not active_layer(context):
                return {"CANCELLED"}
            index = obj.active_material_index
            was_isolated = materials.isolated_slot(obj,index)
            material = materials.slot_material(obj,index,context.scene.weatherkit.isolate)
            try:
                materials.set_wood_displacement(material,self.action == "WOOD_DEPTH")
            except ValueError as exc:
                materials.rollback_slot(obj,index,original,was_isolated)
                self.report({"WARNING"}, str(exc))
                return {"CANCELLED"}
            return {"FINISHED"}
        try:
            if self.action in {"BOARD", "UPGRADE_BOARD"}:
                modifier = geometry.add_board_shape(obj)
                if self.action == "UPGRADE_BOARD":
                    geometry.upgrade(modifier)
            elif self.action == "BASIN":
                geometry.add_basin(obj)
            else:
                modifier = geometry.add_geometry(obj)
                if self.action == "UPGRADE":
                    geometry.upgrade(modifier)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class WEATHERKIT_OT_age(bpy.types.Operator):
    bl_idname = "weatherkit.age"
    bl_label = "Set Weathering Level"
    bl_options = {"REGISTER", "UNDO"}

    level: EnumProperty(items=[(key, label, "") for key, (label, _) in AGING.items()])

    def execute(self, context):
        layer = active_layer(context)
        settings = context.scene.weatherkit
        age = AGING[self.level][1]
        if not layer or settings.scope != "ACTIVE":
            settings.start_age = age
        else:
            layer.inputs["Age"].default_value = age
        return {"FINISHED"}


class WEATHERKIT_OT_upgrade(bpy.types.Operator):
    bl_idname = "weatherkit.upgrade"
    bl_label = "Update Weathering Shader"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        layer = active_layer(context)
        if not layer or context.object.active_material.library:
            return {"CANCELLED"}
        materials.upgrade(layer)
        return {"FINISHED"}


class WEATHERKIT_OT_environment(bpy.types.Operator):
    bl_idname = "weatherkit.set_environment"
    bl_label = "Change Environment"
    bl_description = "Apply the environment to weathered materials in the current scope, keeping their aging and effect settings"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        settings = context.scene.weatherkit
        seen = set()
        for obj, index in targets(context):
            original = obj.material_slots[index].material
            layer = materials.weather_node(original)
            if not layer or (not settings.isolate and original.library):
                continue
            if (layer["wk_environment"] == settings.environment
                    and layer.node_tree.get("wk_graph_version", 1) == VERSION):
                continue
            material = materials.slot_material(obj, index, settings.isolate)
            if material not in seen:
                materials.set_environment(materials.weather_node(material), settings.environment)
                seen.add(material)
        if seen:
            return {"FINISHED"}
        self.report({"INFO"}, "The selected weathered materials already use this environment")
        return {"CANCELLED"}


class WEATHERKIT_OT_place(bpy.types.Operator):
    bl_idname = "weatherkit.place"
    bl_label = "Set Placement"
    bl_options = {"REGISTER", "UNDO"}

    target: StringProperty()
    location: EnumProperty(items=(
        ("LOWER_LEFT", "Lower Left", ""), ("LOWER_RIGHT", "Lower Right", ""),
        ("UPPER_LEFT", "Upper Left", ""), ("UPPER_RIGHT", "Upper Right", ""),
        ("MIDDLE", "Center", ""), ("STRIP", "Tape Strip", ""),
        ("FASTENERS", "Two Fasteners", ""), ("PASTED", "Pasted Edge", ""),
    ))

    def execute(self, context):
        layer = active_layer(context)
        if not layer or self.target not in {"Stain Center", "Scorch Center", "Attachment Style"}:
            return {"CANCELLED"}
        position = {
            "LOWER_LEFT": (.12, .14, 0), "LOWER_RIGHT": (.88, .14, 0),
            "UPPER_LEFT": (.12, .87, 0), "UPPER_RIGHT": (.88, .87, 0), "MIDDLE": (.5, .5, 0),
            "STRIP": 0, "FASTENERS": 1, "PASTED": 2,
        }
        layer.inputs[self.target].default_value = position[self.location]
        return {"FINISHED"}


def preset_sockets(tree):
    family = tree["wk_family"]
    effects = PAPER if family == "paper" else SURFACE[family]
    return {item.name: item for item in tree.interface.items_tree
            if item.item_type == "SOCKET" and item.in_out == "INPUT"
            and item.name in {"Age", *ADVANCED, *effects}}


def ink_sampler(layer):
    return next((node for node in layer.id_data.nodes
                 if node.get(materials.ROLE) == "ink neighbors"), None)


def preset_data(layer):
    values = {}
    for name in preset_sockets(layer.node_tree):
        value = layer.inputs[name].default_value
        values[name] = value if isinstance(value, (bool, int, float)) else list(value)
    data = {"schema": 1, "profile": layer[materials.PROFILE], "environment": layer["wk_environment"],
            "values": values, "layers": layers.snapshot(layer)}
    disabled = {name: layer[f"wk_disabled_{name}"] for name in values if f"wk_disabled_{name}" in layer}
    if disabled:
        data["disabled"] = disabled
    sampler = ink_sampler(layer)
    if sampler:
        data["bleed_width"] = sampler.inputs["Width"].default_value
    return data


class WEATHERKIT_OT_export(bpy.types.Operator, ExportHelper):
    bl_idname = "weatherkit.export_preset"
    bl_label = "Export Preset"
    filename_ext = ".json"

    def execute(self, context):
        layer = active_layer(context)
        if not layer:
            return {"CANCELLED"}
        try:
            Path(self.filepath).write_text(json.dumps(preset_data(layer), indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


def validate_value(item, value):
    if item.socket_type == "NodeSocketBool":
        if type(value) not in (bool, int) or value not in (0, 1):
            raise ValueError(f"Invalid switch for {item.name}")
        return bool(value)
    if item.socket_type == "NodeSocketFloat":
        if type(value) not in (float, int) or not math.isfinite(value):
            raise ValueError(f"Invalid number for {item.name}")
        return min(item.max_value, max(item.min_value, value))
    length = 4 if item.socket_type == "NodeSocketColor" else 3
    if not isinstance(value, list) or len(value) != length or not all(
        type(v) in (float, int) and math.isfinite(v) and abs(v) <= 1000 for v in value
    ):
        raise ValueError(f"Invalid vector for {item.name}")
    return value


def validated_layers(data):
    if data is None:
        return None
    if not isinstance(data, list) or len(data) > layers.MAX_LAYERS:
        raise ValueError("Invalid layer list")
    configs = []
    for entry in data:
        kind = entry["effect"]
        if kind not in layers.EFFECTS:
            raise ValueError("Unknown weathering layer")
        interface = layers.group(kind).interface.items_tree
        sockets = {item.name: item for item in interface if item.item_type == "SOCKET" and item.in_out == "INPUT"}
        values = {name: validate_value(sockets[name], value) for name, value in entry.get("values", {}).items()
                  if name in layers.CONTROLS}
        configs.append({"effect": kind, "values": values})
    return configs


def read_settings(data):
    key, environment = data["profile"], data["environment"]
    if data["schema"] != 1 or environment not in ENVIRONMENTS:
        raise ValueError("Unsupported WeatherKit preset")
    sockets = preset_sockets(shader_group(PROFILES[key].family))
    loaded = data["values"]
    if key == "asphalt":
        redirects = {"Edge Wear": "Chipped Edges", "Dirt": "Dirt Accumulation", "Rain Streaks": "Water Stains"}
        loaded = {redirects.get(name, name): value for name, value in loaded.items()}
    values = {name: validate_value(sockets[name], val) for name, val in loaded.items() if name in sockets}
    for name in ("Edge Mask", "Ink Mask"):
        manual = f"Manual {name}"
        if manual in sockets and manual not in values and name in values:
            values[manual] = loaded[name] >= 0
    profile = PROFILES[key]
    effect_names = PAPER if profile.family == "paper" else SURFACE[profile.family]
    disabled = {name: validate_value(sockets[name], value) for name, value in data.get("disabled", {}).items()
                if name in effect_names and name in sockets}
    bleed_width = None
    if "bleed_width" in data:
        width = data["bleed_width"]
        if type(width) not in (float, int) or not math.isfinite(width):
            raise ValueError("Invalid bleed width")
        bleed_width = min(.025, max(0, width))
    return key, environment, values, disabled, bleed_width, validated_layers(data.get("layers"))


def load_settings(layer, preset, material):
    key, environment, values, disabled, bleed_width, configs = preset
    materials.upgrade(layer)
    materials.configure(layer, key, environment)
    for name, value in values.items():
        layer.inputs[name].default_value = value
    for name in tuple(layer.keys()):
        if name.startswith("wk_disabled_"):
            del layer[name]
    for name, value in disabled.items():
        layer[f"wk_disabled_{name}"] = value
    sampler = ink_sampler(layer)
    if sampler and bleed_width is not None:
        sampler.inputs["Width"].default_value = bleed_width
    layer.inputs["On"].default_value = 1
    materials.set_preview(material, False)
    if configs is not None:
        layers.replace(layer, configs)


def apply_settings(context, preset, candidates):
    isolate = context.scene.weatherkit.isolate
    key, environment = preset[:2]
    changed, errors, seen = 0, [], set()
    for obj, index in candidates:
        original = obj.material_slots[index].material
        if not isolate and original in seen:
            continue
        seen.add(original)
        if original.library and not isolate:
            errors.append(f"{obj.name} has a linked material")
            continue
        local = materials.isolated_slot(obj, index)
        try:
            material = materials.slot_material(obj, index, isolate)
            layer = materials.install(material, key, environment, bool(obj.data.uv_layers))
            load_settings(layer, preset, material)
        except (ValueError, RuntimeError) as exc:
            materials.rollback_slot(obj, index, original, local)
            errors.append(f"{obj.name} · {exc}")
            continue
        changed += 1
    return changed, errors


class WEATHERKIT_OT_import(bpy.types.Operator, ImportHelper):
    bl_idname = "weatherkit.import_preset"
    bl_label = "Import Preset"
    bl_options = {"REGISTER", "UNDO"}
    filename_ext = ".json"

    def execute(self, context):
        try:
            path = Path(self.filepath)
            if path.stat().st_size > 64 * 1024:
                raise ValueError("WeatherKit preset is too large")
            preset = read_settings(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
            self.report({"ERROR"}, f"Preset could not be imported. {exc}")
            return {"CANCELLED"}
        changed, errors = apply_settings(context, preset, targets(context))
        if errors or not changed:
            self.report({"WARNING"}, errors[0] if errors else "Select a mesh with a material assigned")
        if changed:
            self.report({"INFO"}, f"Imported weathering on {changed} material slots")
        return {"FINISHED"} if changed else {"CANCELLED"}


class WEATHERKIT_OT_effect(bpy.types.Operator):
    bl_idname = "weatherkit.effect"
    bl_label = "Edit Weathering Effect"
    bl_options = {"REGISTER", "UNDO"}

    effect: StringProperty()
    action: EnumProperty(items=(
        ("TOGGLE", "Enable or Disable", ""), ("RESET", "Reset This Effect", ""),
    ))

    @classmethod
    def description(cls, context, properties):
        name = NAMES.get(properties.effect, properties.effect)
        return f"Restore the preset strength for {name}" if properties.action == "RESET" else (
            EFFECT_HINTS.get(properties.effect, f"Adjusts {name.lower()}")
            + ". Click to turn off or restore the previous strength")

    def execute(self, context):
        core = active_layer(context)
        if not core or self.effect not in core.inputs:
            return {"CANCELLED"}
        socket = core.inputs[self.effect]
        key = f"wk_disabled_{self.effect}"
        base = defaults(core[materials.PROFILE], core["wk_environment"]).get(self.effect)
        if base is None:
            return {"CANCELLED"}
        if self.action == "RESET":
            socket.default_value = base
            if key in core:
                del core[key]
        elif socket.default_value > 0:
            core[key] = socket.default_value
            socket.default_value = 0
        else:
            socket.default_value = core.get(key, base or .50)
        return {"FINISHED"}


class WEATHERKIT_OT_transfer(bpy.types.Operator):
    bl_idname = "weatherkit.transfer"
    bl_label = "Transfer Weathering Settings"
    bl_options = {"REGISTER", "UNDO"}

    action: EnumProperty(items=(
        ("COPY", "Copy Settings", ""), ("PASTE", "Paste Settings", ""),
        ("SELECTED", "Apply Settings to Selected", ""), ("SEED", "Randomize Seed", ""),
    ))

    def execute(self, context):
        settings = context.scene.weatherkit
        core = active_layer(context)
        if self.action == "COPY" and core:
            settings.copied_preset = json.dumps(preset_data(core))
            self.report({"INFO"}, "Copied weathering settings")
            return {"FINISHED"}
        if self.action == "SEED" and core:
            core.inputs["Seed"].default_value = random.uniform(0, 100)
            return {"FINISHED"}
        if self.action == "SELECTED" and core:
            data = preset_data(core)
            candidates = [(obj, obj.active_material_index) for obj in context.selected_objects
                          if obj.type == "MESH" and not obj.library and obj != context.object and obj.active_material]
        elif self.action == "PASTE" and settings.copied_preset:
            data = json.loads(settings.copied_preset)
            candidates = list(targets(context))
        else:
            return {"CANCELLED"}
        changed, errors = apply_settings(context, read_settings(data), candidates)
        if errors:
            self.report({"WARNING"}, errors[0] + (f" ({len(errors)} skipped)" if len(errors) > 1 else ""))
        if changed:
            self.report({"INFO"}, f"Applied settings to {changed} material slots")
        return {"FINISHED"} if changed else {"CANCELLED"}


class WEATHERKIT_OT_layer(bpy.types.Operator):
    bl_idname = "weatherkit.effect_layer"
    bl_label = "Edit Weathering Layers"
    bl_options = {"REGISTER", "UNDO"}

    action: EnumProperty(items=[(action, name, "") for action, name in (
        ("ADD", "Add Effect"), ("REMOVE", "Remove Layer"), ("UP", "Move Layer Up"),
        ("DOWN", "Move Layer Down"), ("SELECT", "Select Layer"), ("MASK", "Preview Layer Mask"),
        ("ENVIRONMENT", "Load Environment Layers"), ("PLACE", "Set Distribution"),
    )])
    index: IntProperty(min=0)

    @classmethod
    def description(cls, context, properties):
        if properties.action == "ENVIRONMENT":
            return "Append editable effects inspired by the selected environment. The current material remains active"
        return cls.bl_rna.properties["action"].enum_items[properties.action].name

    def execute(self, context):
        core = active_layer(context)
        if not core or context.object.active_material.library:
            return {"CANCELLED"}
        material = context.object.active_material
        settings = context.scene.weatherkit
        materials.upgrade(core)
        stack = layers.nodes(core)
        active = min(settings.layer_index, len(stack) - 1)
        if self.action == "SELECT":
            settings.layer_index = self.index
            if stack:
                self.update_mask(material, stack[min(self.index, len(stack) - 1)])
            return {"FINISHED"}
        if self.action in {"ADD", "ENVIRONMENT"}:
            kinds = (settings.layer_effect,) if self.action == "ADD" else layers.RECIPES[settings.environment]
            if not kinds:
                self.report({"INFO"}, "This environment has no added effects")
                return {"CANCELLED"}
            try:
                layers.replace(core, [{"effect": kind} for kind in kinds], append=True)
            except ValueError as exc:
                self.report({"WARNING"}, str(exc))
                return {"CANCELLED"}
            settings.layer_index = len(stack)
            return {"FINISHED"}
        if active < 0:
            return {"CANCELLED"}
        node = stack[active]
        if self.action == "PLACE":
            node.inputs["Distribution"].default_value = min(self.index, len(layers.PLACEMENTS) - 1)
        elif self.action == "MASK":
            enabled = not self.mask_is_active(material, node)
            materials.set_preview(material, enabled, node.outputs["Mask"])
        else:
            changed = stack.copy()
            if self.action == "REMOVE":
                changed.pop(active)
                if self.mask_is_active(material, node):
                    materials.set_preview(material, False)
                settings.layer_index = max(0, min(active, len(changed) - 1))
            else:
                destination = active + (-1 if self.action == "UP" else 1)
                if not 0 <= destination < len(changed):
                    return {"CANCELLED"}
                changed[active], changed[destination] = changed[destination], node
                settings.layer_index = destination
            layers.rebuild(core, changed, stack)
        return {"FINISHED"}

    @staticmethod
    def mask_is_active(material, node):
        emission = next((n for n in material.node_tree.nodes if n.get(materials.ROLE) == "emission"), None)
        return emission and materials.source(emission.inputs["Color"]) == node.outputs["Mask"]

    @classmethod
    def update_mask(cls, material, node):
        emission = next((n for n in material.node_tree.nodes if n.get(materials.ROLE) == "emission"), None)
        source = materials.source(emission.inputs["Color"]) if emission else None
        if source and source.node.get(materials.ROLE) == "effect":
            materials.set_preview(material, True, node.outputs["Mask"])


class WEATHERKIT_OT_library(bpy.types.Operator):
    bl_idname = "weatherkit.preset_library"
    bl_label = "Preset Library"
    bl_description = "Browse rendered previews and choose a preset for the next application"

    category: EnumProperty(items=(("MATERIAL", "Materials", ""), ("ENVIRONMENT", "Environments", "")))

    def invoke(self, context, event):
        settings = context.scene.weatherkit
        if self.category == "ENVIRONMENT":
            settings.gallery_environment = settings.environment
        elif settings.preset != "auto":
            settings.gallery_material = settings.preset
        else:
            active = context.object.active_material if context.object else None
            if active:
                settings.gallery_material = suggest(active.name)
        return context.window_manager.invoke_props_dialog(self, width=420, confirm_text="Select Preset")

    def draw(self, context):
        settings = context.scene.weatherkit
        category = self.category.lower()
        prop = f"gallery_{category}"
        key = getattr(settings, prop)
        layout = self.layout
        layout.template_icon_view(settings, prop, show_labels=True, scale=8, scale_popup=4)
        if key:
            description, highlights, recommended = library.details(category, key)
            layout.prop(settings, prop, text="Preset")
            layout.label(text=description)
            layout.label(text=highlights)
            layout.label(text=f"Use with {recommended.lower()}")

    def execute(self, context):
        settings = context.scene.weatherkit
        if self.category == "ENVIRONMENT":
            settings.environment = settings.gallery_environment
        else:
            settings.preset = settings.gallery_material
        return {"FINISHED"}


class WEATHERKIT_MT_distribution(bpy.types.Menu):
    bl_label = "Layer Placement"

    def draw(self, context):
        for index, value in enumerate(layers.PLACEMENTS):
            action = self.layout.operator("weatherkit.effect_layer", text=value)
            action.action, action.index = "PLACE", index


class WEATHERKIT_OT_material_preview(bpy.types.Operator):
    bl_idname = "weatherkit.material_preview"
    bl_label = "Show Material Preview"
    bl_description = "Switch this viewport to Material Preview to see the shader"

    @classmethod
    def poll(cls, context):
        return context.area and context.area.type == "VIEW_3D"

    def execute(self, context):
        context.space_data.shading.type = "MATERIAL"
        return {"FINISHED"}


class WEATHERKIT_OT_wood_condition(bpy.types.Operator):
    bl_idname = "weatherkit.wood_condition"
    bl_label = "Wood Condition"
    bl_description = "Set wood aging controls while keeping age, placement, and environment"
    bl_options = {"REGISTER", "UNDO"}

    condition: EnumProperty(items=WOOD_UI)

    def execute(self, context):
        layer = active_layer(context)
        if not layer or layer.node_tree["wk_family"] != "wood":
            return {"CANCELLED"}
        settings = context.scene.weatherkit
        obj = context.object
        mat = materials.slot_material(obj, obj.active_material_index, settings.isolate)
        layer = materials.upgrade(materials.weather_node(mat))
        values = defaults(layer[materials.PROFILE], layer["wk_environment"])
        values.update(WOOD_CONDITIONS[self.condition][1])
        changed = {name for _, recipe in WOOD_CONDITIONS.values() for name in recipe}
        for name in changed:
            socket = layer.inputs[name]
            if not socket.is_linked:
                socket.default_value = values[name]
        return {"FINISHED"}


class WEATHERKIT_OT_bake_target(bpy.types.Operator):
    bl_idname = "weatherkit.bake_target"
    bl_label = "New Bake Image"
    bl_description = "Prepare an empty bake target without writing into any of the material's existing textures"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        obj = context.object
        layer = active_layer(context)
        if not layer or not obj.data.uv_layers.active or context.scene.render.engine != "CYCLES":
            return {"CANCELLED"}
        settings = context.scene.weatherkit
        material = materials.slot_material(obj, obj.active_material_index, settings.isolate)
        layer = materials.weather_node(material)
        tree = material.node_tree
        size = int(settings.bake_resolution)
        kind = context.scene.cycles.bake_type
        image = bpy.data.images.new(f"{material.name} {kind.title()} Bake", size, size, alpha=False)
        if kind in {"ROUGHNESS", "NORMAL", "AO", "METALLIC"}:
            image.colorspace_settings.name = "Non-Color"
        node = tree.nodes.new("ShaderNodeTexImage")
        node.label = "WeatherKit Bake Target"
        node.image = image
        node.location = (layer.location.x, layer.location.y + 280)
        for item in tree.nodes:
            item.select = item == node
        tree.nodes.active = node
        return {"FINISHED"}


class WEATHERKIT_PT_sidebar(bpy.types.Panel):
    bl_label = "WeatherKit"
    bl_idname = "WEATHERKIT_PT_sidebar"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "WeatherKit"

    def draw(self, context):
        layout = self.layout
        settings = context.scene.weatherkit
        obj = context.object
        if not obj or not context.selected_objects:
            layout.label(text="Select a mesh")
            return
        if obj.type != "MESH" or obj.library:
            layout.label(text="Select an editable mesh")
            return
        material = obj.active_material
        layer = materials.weather_node(material)
        quick = settings.mode == "QUICK"
        advanced = settings.mode == "ADVANCED"
        batch = settings.scope != "ACTIVE"
        layout.prop(settings, "mode", expand=True)
        layout.prop(settings, "scope")
        if advanced:
            layout.prop(settings, "isolate", text="Object-Only Changes")
        if batch:
            count = sum(1 for _ in targets(context))
            layout.label(text=f"{count} material slots in scope")
        row = layout.row(align=True)
        row.prop(settings, "preset", text="Material")
        row.operator("weatherkit.preset_library", text="", icon="IMAGE_DATA").category = "MATERIAL"
        environment = layout.column(align=True)
        environment.label(text="Environment")
        row = environment.row(align=True)
        row.prop(settings, "environment", text="")
        row.operator("weatherkit.preset_library", text="", icon="IMAGE_DATA").category = "ENVIRONMENT"

        ready = True
        if not material:
            layout.label(text="Assign a material in Material Properties")
            ready = False
        elif not layer:
            try:
                materials.supported_target(material)
            except ValueError:
                layout.label(text="Connect a Principled BSDF")
                layout.label(text="directly to Material Output")
                ready = False
            if ready and settings.preset == "auto":
                key, confidence = suggestion(material.name)
                prefix = {"matched": "Suggested", "approximate": "Possible", "fallback": "Default"}[confidence]
                layout.label(text=f"{prefix} · {PROFILES[key].label}")
        else:
            layout.label(text=f"Applied · {PROFILES[layer[materials.PROFILE]].label}")
            if settings.environment != layer["wk_environment"]:
                layout.label(text=f"Applied environment · {ENVIRONMENTS[layer['wk_environment']].name}")
            if material.library:
                layout.label(text="Apply to make a local copy")
        shared = material and materials.shared_slot(obj, obj.active_material_index)
        if not settings.isolate and (batch or shared):
            layout.label(text="Edits affect shared materials", icon="INFO")
        elif settings.isolate and layer and shared:
            layout.label(text="Apply to make a local copy", icon="INFO")

        direct = layer and not batch and not material.library
        age = layer.inputs["Age"].default_value if direct else settings.start_age
        if direct:
            draw_inputs(layout, layer, ("Age", "Environmental Influence"))
        else:
            layout.prop(settings, "start_age", slider=True)
            layout.prop(settings, "start_influence", slider=True)
        row = layout.row(align=True)
        for key, (label, value) in AGING.items():
            row.operator("weatherkit.age", text="Medium" if key == "MODERATE" else label,
                         depress=abs(age - value) < .015).level = key
        row = layout.row(align=True)
        row.enabled = ready or batch
        row.operator("weatherkit.apply", text="Apply Weathering")
        states = {node.inputs["On"].default_value >= .5 for _, _, node in comparison_slots(context)}
        if states:
            row = layout.row(align=True)
            row.operator("weatherkit.compare", text="Before", depress=states == {False}).state = "BEFORE"
            row.operator("weatherkit.compare", text="After", depress=states == {True}).state = "AFTER"
        remove = layout.row(align=True)
        remove.enabled = bool(states) or any(materials.isolated_slot(item, index) for item, index in targets(context))
        remove.operator("weatherkit.remove", text="Remove Weathering")
        if states and context.space_data.shading.type in {"WIREFRAME", "SOLID"}:
            layout.operator("weatherkit.material_preview", icon="MATERIAL")
        if quick:
            return
        if not layer or material.library:
            if ready or batch:
                self.draw_workflow(layout, settings, False)
            return

        if layer.node_tree.get("wk_graph_version", 1) < VERSION:
            layout.operator("weatherkit.upgrade", text="Update Weathering Controls")
        if not advanced:
            draw_inputs(layout, layer, ("Wetness",))
            physical = section(layout, "physical", "Physical Damage")
            if physical:
                draw_inputs(physical, layer, ("Material Damage", "Surface Depth"))
            if layer.inputs.get("Manual Puddles"):
                draw_inputs(layout, layer, ("Manual Puddles",))
                if layer.inputs["Manual Puddles"].default_value:
                    draw_inputs(layout, layer, ("Puddle Mask",))
            colors = section(layout, "appearance", "Color Response")
            if colors:
                draw_inputs(colors, layer, (*COLOR_CONTROLS, "Local Dampness", "Surface Oil"))
        if layer.node_tree["wk_family"] == "wood":
            layout.operator_menu_enum("weatherkit.wood_condition", "condition", text="Wood Condition")
        self.draw_effects(layout, layer, advanced)
        if advanced:
            self.draw_advanced(layout, layer, context)
        else:
            self.draw_shapes(layout, obj, layer, False)
        self.draw_workflow(layout, settings, True)

    @staticmethod
    def draw_effects(layout, layer, advanced):
        family = layer.node_tree["wk_family"]
        names = PAPER if family == "paper" else SURFACE[family]
        panel = section(layout, "surface_details" if advanced else "material_effects",
                        "Surface Details" if advanced else "Material Effects", not advanced)
        if not panel:
            return
        if not advanced:
            preferred = {
                "paper": ("Yellowing", "Ink Fading", "Water Damage", "Wrinkles", "Torn Fibers",
                          "Corner Curl Shading", "Board Compression", "Board Fiber Damage", "Binding Wear"),
                "wood": ("Timber Patina", "Moisture Darkening", "Cracks", "Chipped Paint", "Scratches",
                         "Varnish Failure", "Grain Separation", "Wood Rot", "Surface Erosion"),
                "mineral": ("Dirt", "Dampness", "Cracks", "Plaster Loss", "Spalling", "Mortar Erosion", "Aggregate Exposure"),
                "ground": ("Cracks", "Dampness", "Patch Repairs", "Oil Stains", "Chipped Edges", "Binder Loss"),
                "metal": ("Rust", "Dark Oxidation", "Patina", "Scratches", "Chipped Paint", "Pitting"),
            }
            names = preferred.get(family, names)
            default = defaults(layer[materials.PROFILE], layer["wk_environment"])
            names = [name for name in names if name in layer.inputs and (default.get(name, 0) > 0
                     or layer.inputs[name].default_value > 0 or f"wk_disabled_{name}" in layer)]
        for name in names:
            socket = layer.inputs.get(name)
            if not socket:
                continue
            row = panel.row(align=True)
            row.enabled = not socket.is_linked
            action = row.operator("weatherkit.effect", text="",
                                  icon="CHECKBOX_HLT" if socket.default_value > 0 else "CHECKBOX_DEHLT")
            action.effect, action.action = name, "TOGGLE"
            row.prop(socket, "default_value", text=NAMES.get(name, name), slider=True)
            action = row.operator("weatherkit.effect", text="", icon="LOOP_BACK")
            action.effect, action.action = name, "RESET"

    @staticmethod
    def draw_advanced(layout, layer, context):
        colors = section(layout, "colors", "Effect Colors")
        if colors:
            draw_inputs(colors, layer, (*COLOR_CONTROLS, "UV Exposure", "Local Dampness", "Surface Oil", "Substrate", "Weather Tint",
                                        "Color Influence", "Preserve Base Color"))
        placement = section(layout, "placement", "Mask and Placement")
        if placement:
            placement.operator("weatherkit.preview_mask", text="Preview Combined Mask")
            for name in ("Edge Mask", "Ink Mask"):
                manual = layer.inputs.get(f"Manual {name}")
                if manual:
                    automatic = not manual.default_value
                    row = placement.row(align=True)
                    row.label(text=name)
                    row.prop(manual, "default_value", text="Automatic" if automatic else "Manual", toggle=True)
                    if not automatic:
                        draw_inputs(placement, layer, (name,))
            if "Stain Center" in layer.inputs:
                for name, label in (("Stain Center", "Water source"), ("Scorch Center", "Scorch source")):
                    placement.label(text=label)
                    row = placement.row(align=True)
                    for title, key in (("Lower Left", "LOWER_LEFT"), ("Lower Right", "LOWER_RIGHT"),
                                       ("Center", "MIDDLE")):
                        action = row.operator("weatherkit.place", text=title)
                        action.target, action.location = name, key
                    draw_position(placement, layer.inputs[name], ("Across", "Up"))
                if "Attachment Style" in layer.inputs:
                    row = placement.row(align=True)
                    style = layer.inputs["Attachment Style"].default_value
                    for idx, (title, key) in enumerate((("Tape", "STRIP"), ("Fasteners", "FASTENERS"),
                                                        ("Paste", "PASTED"))):
                        action = row.operator("weatherkit.place", text=title, depress=round(style) == idx)
                        action.target, action.location = "Attachment Style", key
                draw_inputs(placement, layer, ("Stain Spread", "Fold Position"))
            draw_inputs(placement, layer, ("Runoff Height", "Contact Strength", "Contact Radius",
                                           "Joint Mask", "Moisture Mask", "Coating Defect Mask", "Mask"))
            manual_puddles = layer.inputs.get("Manual Puddles")
            if manual_puddles:
                draw_inputs(placement, layer, ("Manual Puddles",))
                if manual_puddles.default_value:
                    draw_inputs(placement, layer, ("Puddle Mask",))
            if "Water Rings" in layer.inputs and layer.inputs["Wood Finish"].default_value:
                placement.label(text="Water Ring Placement")
                draw_position(placement, layer.inputs["Ring Center"], ("Across", "Depth"))
                draw_inputs(placement, layer, ("Ring Radius", "Ring Aspect"))
            if "Brick Variation" in layer.inputs and layer.inputs["Fired Brick"].default_value:
                draw_inputs(placement, layer, ("Brick Variation",))
            if "Contact Center" in layer.inputs:
                draw_position(placement, layer.inputs["Contact Center"], ("Across", "Depth", "Height"))
        response = section(layout, "response", "Material Response")
        if response:
            draw_inputs(response, layer, ("Intensity", "Blend", "Material Damage", "Surface Depth", "Wetness", "Manual Wetness"))
            if layer["wk_environment"] != context.scene.weatherkit.environment:
                response.operator("weatherkit.set_environment")
            sampler = ink_sampler(layer)
            if sampler:
                sampler = sampler.inputs["Width"]
                response.prop(sampler, "default_value", text="Bleed Width")
        pbr = section(layout, "pbr", "PBR Settings")
        if pbr:
            draw_inputs(pbr, layer, ("Weather Roughness", "Coating Response"))
        scale = section(layout, "coordinates", "Coordinates and Scale")
        if scale:
            draw_inputs(scale, layer, ("Scale", "Seed", "Fiber Direction", "Grain Angle", "Detail Scale"))
            scale.operator("weatherkit.transfer", text="Randomize Seed").action = "SEED"
        shapes = section(layout, "geometry", "Geometry Effects")
        if shapes:
            family = layer.node_tree["wk_family"]
            has_shapes = family in {"paper", "ground"} or geometry.modifiers(context.object)
            if has_shapes:
                WEATHERKIT_PT_sidebar.draw_shapes(shapes, context.object, layer, True)
            if family == "wood":
                active = materials.wood_displacement(context.object.active_material)
                if active:
                    shapes.operator("weatherkit.geometry", text="Remove Wood Displacement").action = "REMOVE_WOOD_DEPTH"
                elif context.scene.render.engine == "CYCLES":
                    shapes.label(text="Use a subdivided mesh for displacement")
                    shapes.operator("weatherkit.geometry", text="Enable Wood Displacement").action = "WOOD_DEPTH"
                else:
                    shapes.label(text="Wood displacement requires Cycles")
            elif not has_shapes:
                shapes.label(text="No shape effects for this material")
        stack = section(layout, "layer_stack", "Layer Stack", bool(layers.nodes(layer)))
        if stack:
            WEATHERKIT_PT_sidebar.draw_stack(stack, layer, context.scene.weatherkit, context.object.active_material)
        bake = section(layout, "baking", "Texture Baking")
        if bake:
            if context.scene.render.engine != "CYCLES":
                bake.label(text="Switch to Cycles to bake textures")
            else:
                bake.prop(context.scene.cycles, "bake_type", text="Bake Type")
                bake.prop(context.scene.render.bake, "margin", text="UV Margin")
                uv = context.object.data.uv_layers.active
                bake.prop(context.scene.weatherkit, "bake_resolution")
                target = bake.row()
                target.enabled = bool(uv)
                target.operator("weatherkit.bake_target")
                meshes = [obj for obj in context.selected_objects if obj.type == "MESH"]
                selected_materials = {slot.material for obj in meshes for slot in obj.material_slots}
                image_nodes = [mat.node_tree.nodes.active if mat and mat.node_tree else None
                               for mat in selected_materials]
                ready = (image_nodes and all(obj.data.uv_layers.active for obj in meshes)
                         and all(node and node.type == "TEX_IMAGE" and node.image
                                 and not any(output.is_linked for output in node.outputs) for node in image_nodes))
                if not ready:
                    bake.label(text="Each selected material needs a bake image")
                column = bake.column()
                column.enabled = bool(ready)
                column.operator_context = "INVOKE_DEFAULT"
                action = column.operator("object.bake", text="Bake Texture")
                action.type = context.scene.cycles.bake_type
                action.target = "IMAGE_TEXTURES"
        performance = section(layout, "performance", "Performance Settings")
        if performance:
            if context.scene.render.engine == "CYCLES":
                performance.prop(context.scene.cycles, "preview_samples", text="Viewport Samples")
            draw_inputs(performance, layer, ("Texture Detail",))

    @staticmethod
    def draw_workflow(layout, settings, has_layer):
        tools = section(layout, "tools", "Settings and Presets", not has_layer)
        if tools:
            row = tools.row(align=True)
            if has_layer:
                row.operator("weatherkit.transfer", text="Copy").action = "COPY"
            paste = row.row(align=True)
            paste.enabled = bool(settings.copied_preset)
            paste.operator("weatherkit.transfer", text="Paste").action = "PASTE"
            if has_layer:
                tools.operator("weatherkit.transfer", text="Apply Settings to Selected").action = "SELECTED"
            row = tools.row(align=True)
            row.operator("weatherkit.import_preset", text="Import")
            if has_layer:
                row.operator("weatherkit.export_preset", text="Export")
                tools.operator("weatherkit.reset", text="Reset Settings")

    @staticmethod
    def draw_stack(panel, core, settings, material):
        stack = layers.nodes(core)
        row = panel.row(align=True)
        row.prop(settings, "layer_effect", text="")
        add = row.row(align=True)
        add.enabled = len(stack) < layers.MAX_LAYERS
        add.operator("weatherkit.effect_layer", text="", icon="ADD").action = "ADD"
        panel.operator("weatherkit.effect_layer", text="Load Environment Layers").action = "ENVIRONMENT"
        if not stack:
            return
        active = min(settings.layer_index, len(stack) - 1)
        node = stack[active]
        for index, entry in enumerate(stack):
            row = panel.row(align=True)
            row.prop(entry.inputs["Enabled"], "default_value", text="")
            action = row.operator("weatherkit.effect_layer", text=entry.label, depress=index == active)
            action.action, action.index = "SELECT", index
        row = panel.row(align=True)
        for action, icon, enabled in (("UP", "TRIA_UP", active > 0), ("DOWN", "TRIA_DOWN", active < len(stack) - 1),
                                      ("REMOVE", "REMOVE", True)):
            button = row.row(align=True)
            button.enabled = enabled
            button.operator("weatherkit.effect_layer", text="", icon=icon).action = action
        preview = WEATHERKIT_OT_layer.mask_is_active(material, node)
        row.operator("weatherkit.effect_layer", text="Show Material" if preview else "Preview Mask").action = "MASK"
        draw_inputs(panel, node, ("Intensity", "Opacity", "Color", "Scale", "Coverage", "Deposit Roughness", "Bump", "Seed"))
        if node.inputs.get("Placement Mask") and node.inputs["Placement Mask"].is_linked:
            draw_inputs(panel, node, ("Placement Mask",))
        placement = round(node.inputs["Distribution"].default_value)
        panel.menu("WEATHERKIT_MT_distribution", text=f"Placement · {layers.PLACEMENTS[placement]}")

    @staticmethod
    def draw_shapes(layout, obj, layer, advanced):
        paper = geometry.modifiers(obj)
        board = [m for m in obj.modifiers if m.type == "NODES" and m.node_group
                 and m.node_group.get(geometry.BOARD_TAG)]
        basins = [m for m in obj.modifiers if m.type == "NODES" and m.node_group
                  and m.node_group.get(geometry.BASIN_TAG)]
        paper_family = layer and layer.node_tree["wk_family"] == "paper"
        carton = layer and layer[materials.PROFILE] == "cardboard"
        ground = layer and layer.node_tree["wk_family"] == "ground"
        for name, mods, available, add, remove, names in (
            ("Paper Shape", paper, paper_family and not carton, "ADD", "REMOVE", geometry.PARAMETERS),
            ("Board Shape", board, carton, "BOARD", "REMOVE_BOARD", geometry.BOARD_INPUTS),
            ("Puddle Basin", basins, ground, "BASIN", "REMOVE_BASIN", geometry.BASIN_INPUTS),
        ):
            if not (mods or available or (advanced and name == "Paper Shape")):
                continue
            panel = section(layout, add, name, True)
            if not panel:
                continue
            if not mods:
                panel.operator("weatherkit.geometry", text=f"Add {name}").action = add
                continue
            mod = mods[0]
            row = panel.row(align=True)
            row.prop(mod, "show_viewport", text="", icon="RESTRICT_VIEW_OFF")
            row.prop(mod, "show_render", text="", icon="RESTRICT_RENDER_OFF")
            row.operator("weatherkit.geometry", text="Remove").action = remove
            if add == "ADD" and mod.node_group.get(geometry.TAG) != geometry.VERSION:
                panel.operator("weatherkit.geometry", text="Update Paper Shape").action = "UPGRADE"
            if add == "BOARD" and mod.node_group.get(geometry.BOARD_TAG) != geometry.BOARD_VERSION:
                panel.operator("weatherkit.geometry",text="Update Board Shape").action = "UPGRADE_BOARD"
            for socket, identifier in geometry.identifiers(mod, names).items():
                if not advanced and socket not in {"Curl", "Wrinkles", "Peel", "Torn Edge",
                                                   "Compression", "Denting", "Radius", "Depth"}:
                    continue
                owner, prop = geometry.input_property(mod, identifier)
                panel.prop(owner, prop, text=socket)


def section(layout, identifier, title, opened=False):
    header, body = layout.panel(f"weatherkit_{identifier}", default_closed=not opened)
    header.label(text=title)
    return body


def draw_inputs(layout, layer, names):
    for name in names:
        socket = layer.inputs.get(name)
        if socket:
            if socket.is_linked:
                layout.label(text=f"{NAMES.get(name, name)} (linked)")
            else:
                layout.prop(socket, "default_value", text=NAMES.get(name, name))


def draw_position(layout, socket, labels):
    if socket.is_linked:
        return
    row = layout.row(align=True)
    for index, text in enumerate(labels):
        row.prop(socket, "default_value", index=index, text=text)


CLASSES = (
    WeatherKitSettings, WEATHERKIT_OT_apply, WEATHERKIT_OT_remove, WEATHERKIT_OT_reset,
    WEATHERKIT_OT_compare, WEATHERKIT_OT_preview, WEATHERKIT_OT_geometry,
    WEATHERKIT_OT_age, WEATHERKIT_OT_upgrade, WEATHERKIT_OT_place,
    WEATHERKIT_OT_environment,
    WEATHERKIT_OT_export, WEATHERKIT_OT_import, WEATHERKIT_OT_effect, WEATHERKIT_OT_transfer,
    WEATHERKIT_OT_layer, WEATHERKIT_OT_library, WEATHERKIT_MT_distribution, WEATHERKIT_OT_material_preview,
    WEATHERKIT_OT_bake_target, WEATHERKIT_OT_wood_condition,
    WEATHERKIT_PT_sidebar,
)


def register():
    library.register()
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.weatherkit = PointerProperty(type=WeatherKitSettings)


def unregister():
    del bpy.types.Scene.weatherkit
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    library.unregister()
