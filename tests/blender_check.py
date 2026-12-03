"""Run with Blender in background mode and an isolated preferences directory."""

import importlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy


PACKAGED = "bl_ext.weatherkit_test.weatherkit"
if "--installed" in sys.argv:
    bpy.ops.preferences.addon_enable(module=PACKAGED)
    extension = importlib.import_module(PACKAGED)
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    extension = importlib.import_module("weatherkit")
    extension.register()
geometry = importlib.import_module(f"{extension.__name__}.geometry")
materials = importlib.import_module(f"{extension.__name__}.materials")
presets = importlib.import_module(f"{extension.__name__}.presets")
layers = importlib.import_module(f"{extension.__name__}.layers")


def print_material():
    mat = bpy.data.materials.new("Printed wall notice")
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = tree.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = .728
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.new("Authored RGBA", width=16, height=16, alpha=True)
    coords = tree.nodes.new("ShaderNodeTexCoord")
    normal = tree.nodes.new("ShaderNodeBump")
    coat_roughness = tree.nodes.new("ShaderNodeValue")
    coat_roughness.outputs[0].default_value = .29
    tree.links.new(coords.outputs["UV"], tex.inputs["Vector"])
    tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    tree.links.new(normal.outputs["Normal"], bsdf.inputs["Normal"])
    tree.links.new(normal.outputs["Normal"], bsdf.inputs["Coat Normal"])
    tree.links.new(coat_roughness.outputs[0], bsdf.inputs["Coat Roughness"])
    return mat, bsdf, tex, normal


def evaluated(obj):
    obj.update_tag()
    bpy.context.view_layer.update()
    return obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data


def UVs(mesh):
    return [tuple(loop.uv) for loop in mesh.uv_layers.active.data]


def test_environment(obj, shared, layer, settings):
    controls = {"Age": .61, "Environmental Influence": .57, "Color Influence": .28,
                "Material Damage": .39, "Wetness": .44, "Ink Fading": .24, "Blend": .79}
    original = obj.active_material
    for name, value in controls.items():
        layer.inputs[name].default_value = value
    layer.inputs["Preserve Base Color"].default_value = True
    layer.inputs["Manual Wetness"].default_value = True
    layer.inputs["Texture Detail"].default_value = 0
    settings.environment = "rain"
    settings.isolate = True
    assert bpy.ops.weatherkit.set_environment() == {"FINISHED"}
    assert shared.active_material == original and obj.active_material != original
    isolated = materials.weather_node(obj.active_material)
    assert isolated.inputs["Env Rain"].default_value == 1
    assert isolated.inputs["Env Wind Dust"].default_value == 0
    assert isolated["wk_environment"] == "rain"
    settings.environment = "desert"
    assert bpy.ops.weatherkit.set_environment() == {"FINISHED"}
    assert isolated.inputs["Env Wind Dust"].default_value == 1
    assert isolated.inputs["Env Rain"].default_value == 0
    assert isolated.inputs["Env Colonies"].default_value == 0
    assert isolated.inputs["Env Dry Stress"].default_value == 1
    assert isolated.inputs["Env Biofilm"].default_value == 0
    assert isolated.inputs["Preserve Base Color"].default_value
    assert isolated.inputs["Manual Wetness"].default_value
    assert isolated.inputs["Texture Detail"].default_value == 0
    assert all(abs(isolated.inputs[name].default_value - value) < 1e-5
               for name, value in controls.items())
    assert materials.source(isolated.inputs["Base Color"]).node.type == "TEX_IMAGE"
    assert materials.source(isolated.inputs["Normal"]).node.type == "BUMP"
    assert bpy.ops.weatherkit.remove() == {"FINISHED"}
    assert obj.active_material == original
    assert materials.weather_node(original) == layer and layer["wk_environment"] == "everyday"
    settings.environment = "everyday"
    settings.isolate = False


def test_materials(obj, mat, bsdf, image, normal):
    protected = [(item, materials.source(item)) for item in bsdf.inputs
                 if item.name not in materials.CHANNELS]
    vector = materials.source(image.inputs["Vector"])
    original_uv = UVs(obj.data)
    file_image = image.image
    coat_roughness = materials.source(bsdf.inputs["Coat Roughness"])
    shared = obj.copy()
    bpy.context.collection.objects.link(shared)
    settings = bpy.context.scene.weatherkit
    # Object-linked overrides must work even when the two objects share one mesh.
    assert bpy.ops.weatherkit.apply() == {"FINISHED"}
    assert obj.active_material != mat == shared.active_material
    layer = materials.weather_node(obj.active_material)
    assert layer[materials.PROFILE] == "wall_notice"
    assert bpy.ops.weatherkit.apply() == {"FINISHED"}
    assert materials.weather_node(obj.active_material) == layer
    assert bpy.ops.weatherkit.preview_mask() == {"FINISHED"}
    assert bpy.ops.weatherkit.compare() == {"FINISHED"}
    assert layer.inputs["On"].default_value == 0
    assert bpy.ops.weatherkit.remove() == {"FINISHED"}
    assert obj.active_material == mat
    assert obj.material_slots[0].link == "DATA"
    settings.isolate = False
    assert bpy.ops.weatherkit.apply() == {"FINISHED"}
    layer = materials.weather_node(mat)
    assert layer and layer.inputs["Has Bleed Sample"].default_value == 1
    test_environment(obj, shared, layer, settings)
    assert bpy.ops.weatherkit.age(level="HEAVY") == {"FINISHED"}
    assert abs(layer.inputs["Age"].default_value - presets.AGING["HEAVY"][1]) < 1e-5
    assert bpy.ops.weatherkit.place(target="Stain Center", location="UPPER_LEFT") == {"FINISHED"}
    assert layer.inputs["Stain Center"].default_value[1] > .8
    samples = materials.source(layer.inputs["Bleed Sample"]).node
    with TemporaryDirectory(prefix="weatherkit-check-") as scratch:
        path = str(Path(scratch) / "settings.json")
        layer.inputs["Age"].default_value = .58
        samples.inputs["Width"].default_value = .006
        assert bpy.ops.weatherkit.export_preset(filepath=path) == {"FINISHED"}
        assert bpy.ops.weatherkit.reset() == {"FINISHED"}
        assert samples.inputs["Width"].default_value < .002
        assert bpy.ops.weatherkit.import_preset(filepath=path) == {"FINISHED"}
        assert abs(layer.inputs["Age"].default_value - .58) < 1e-5
        assert abs(samples.inputs["Width"].default_value - .006) < 1e-5
    assert all(n.image == file_image for n in samples.node_tree.nodes if n.type == "TEX_IMAGE")
    assert materials.source(samples.inputs["Coordinates"]) == vector
    assert materials.source(bsdf.inputs["Alpha"]) == image.outputs["Alpha"]
    assert bpy.ops.weatherkit.preview_mask() == {"FINISHED"}
    assert bpy.ops.weatherkit.remove() == {"FINISHED"}
    assert obj.active_material == mat == shared.active_material
    assert materials.source(bsdf.inputs["Base Color"]) == image.outputs["Color"]
    assert materials.source(bsdf.inputs["Normal"]) == normal.outputs[0]
    assert materials.source(bsdf.inputs["Coat Normal"]) == normal.outputs[0]
    assert materials.source(bsdf.inputs["Coat Roughness"]) == coat_roughness
    assert materials.source(bsdf.inputs["Roughness"]) is None
    assert abs(bsdf.inputs["Roughness"].default_value - .728) < 1e-5
    assert all(materials.source(socket) == value for socket, value in protected)
    assert materials.source(image.inputs["Vector"]) == vector
    assert UVs(obj.data) == original_uv

    for key in presets.PROFILES:
        layer = materials.install(mat, key, "rain")
        assert layer[materials.PROFILE] == key
        assert all(name in layer.inputs for name in presets.PROFILES[key].effects)
        if key == "asphalt":
            assert layer.inputs["Bitumen"].default_value == 1
            assert "Puddle Mask" in layer.inputs
        if key == "interior_wood":
            assert layer.inputs["Water Rings"].default_value > 0
        if key == "brick":
            assert layer.inputs["Fired Brick"].default_value == 1
            assert layer.inputs["Spalling"].default_value > 0
        assert shared.active_material == mat
    detail = next(image for image in bpy.data.images if image.get("wk_surface_detail"))
    assert detail.packed_file and detail.colorspace_settings.name == "Non-Color"
    assert materials.remove(mat)
    # An unsupported custom graph should remain untouched.
    tree = mat.node_tree
    output = next(node for node in tree.nodes if node.type == "OUTPUT_MATERIAL")
    emission = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(emission.outputs[0], output.inputs["Surface"])
    try:
        materials.install(mat, "document")
    except ValueError:
        assert materials.source(output.inputs["Surface"]) == emission.outputs[0]
    else:
        raise AssertionError("Unsupported graph was modified")


def test_geometry(obj):
    original = [tuple(v.co) for v in obj.data.vertices]
    uv = UVs(obj.data)
    mod = geometry.add_geometry(obj)
    assert geometry.add_geometry(obj) == mod
    keys = geometry.identifiers(mod)
    geometry.set_input(mod, keys["Subdivisions"], 0)
    for key in geometry.EFFECTS:
        geometry.set_input(mod, keys[key], 0.0)
    assert [tuple(v.co) for v in evaluated(obj).vertices] == original
    for key in geometry.EFFECTS:
        geometry.set_input(mod, keys[key], .82)
        shifted = evaluated(obj)
        if key == "Torn Edge":
            assert len(shifted.polygons) < len(obj.data.polygons)
            assert set(UVs(shifted)) <= set(uv)
        else:
            assert UVs(shifted) == uv
            assert any((test.co - base.co).length > .001
                       for test, base in zip(shifted.vertices, obj.data.vertices)), key
        geometry.set_input(mod, keys[key], 0.0)
    geometry.set_input(mod, keys["Subdivisions"], 2)
    for name in geometry.TEAR_SIDES:
        geometry.set_input(mod, keys[name], .76)
        assert len(evaluated(obj).polygons) < len(obj.data.polygons) * 16
        geometry.set_input(mod, keys[name], 0.0)
    geometry.set_input(mod, keys["Peel"], .8)
    assert len(evaluated(obj).vertices) > len(original)
    assert len(obj.data.vertices) == len(original)
    obj.modifiers.remove(mod)
    assert UVs(evaluated(obj)) == uv


def test_board_shape():
    bpy.ops.mesh.primitive_cube_add(size=.4)
    obj = bpy.context.object
    original = [tuple(v.co) for v in obj.data.vertices]
    mod = geometry.add_board_shape(obj)
    assert geometry.add_board_shape(obj) == mod
    keys = geometry.identifiers(mod, ("Denting", "Compression"))
    geometry.set_input(mod, keys["Compression"], 0.0)
    geometry.set_input(mod, keys["Denting"], 0.0)
    assert [tuple(v.co) for v in evaluated(obj).vertices] == original
    geometry.set_input(mod, keys["Compression"], .86)
    assert len(evaluated(obj).vertices) > len(original)
    assert [tuple(v.co) for v in obj.data.vertices] == original


def test_basin():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=23, y_subdivisions=21, size=4.0)
    obj = bpy.context.object
    original = [tuple(v.co) for v in obj.data.vertices]
    uv = UVs(obj.data)
    assert bpy.ops.weatherkit.geometry(action="BASIN") == {"FINISHED"}
    mod = geometry.add_basin(obj)
    depth = geometry.identifiers(mod, geometry.BASIN_INPUTS)["Depth"]
    shaped = evaluated(obj)
    assert len(shaped.vertices) == len(original)
    mask = shaped.attributes["wk_puddle_basin"]
    assert max(point.value for point in mask.data) > .9
    assert min(v.co.z for v in shaped.vertices) < -.025
    assert min(v.co.z for v in shaped.vertices if abs(v.co.x) > 1.0) == 0.0
    assert UVs(shaped) == uv
    geometry.set_input(mod, depth, 0.0)
    assert [tuple(v.co) for v in evaluated(obj).vertices] == original
    assert bpy.ops.weatherkit.geometry(action="REMOVE_BASIN") == {"FINISHED"}
    assert not obj.modifiers and UVs(obj.data) == uv


def test_workflow():
    bpy.ops.mesh.primitive_cube_add()
    obj = bpy.context.object
    original = bpy.data.materials.new("Workshop painted metal")
    original.use_nodes = True
    obj.data.materials.append(original)
    other = obj.copy()
    bpy.context.collection.objects.link(other)
    other.select_set(True)
    settings = bpy.context.scene.weatherkit
    assert settings.mode == "QUICK"
    settings.environment = "factory"
    settings.scope = "SELECTED"
    settings.isolate = True
    assert bpy.ops.weatherkit.age(level="HEAVY") == {"FINISHED"}
    assert bpy.ops.weatherkit.apply() == {"FINISHED"}
    assert obj.active_material != original != other.active_material
    core = materials.weather_node(obj.active_material)
    assert core[materials.PROFILE] == "painted_metal"
    assert abs(core.inputs["Age"].default_value - .74) < 1e-6
    assert not materials.weather_node(original)
    settings.scope = "ACTIVE"
    settings.mode = "CUSTOMIZE"
    strength = core.inputs["Rust"].default_value
    assert bpy.ops.weatherkit.effect(effect="Rust", action="TOGGLE") == {"FINISHED"}
    assert core.inputs["Rust"].default_value == 0
    assert bpy.ops.weatherkit.effect(effect="Rust", action="TOGGLE") == {"FINISHED"}
    assert core.inputs["Rust"].default_value == strength
    settings.mode = "ADVANCED"
    assert abs(core.inputs["Age"].default_value - .74) < 1e-6
    settings.layer_effect = "RUST"
    assert bpy.ops.weatherkit.effect_layer(action="ADD") == {"FINISHED"}
    settings.layer_effect = "OIL"
    assert bpy.ops.weatherkit.effect_layer(action="ADD") == {"FINISHED"}
    rust, oil = layers.nodes(core)
    assert materials.source(oil.inputs["Base Color"]) == rust.outputs["Base Color"]
    principal, _ = materials.supported_target(obj.active_material)
    assert materials.source(principal.inputs["Base Color"]) == oil.outputs["Base Color"]
    assert bpy.ops.weatherkit.effect_layer(action="UP") == {"FINISHED"}
    assert layers.nodes(core) == [oil, rust]
    assert materials.source(principal.inputs["Base Color"]) == rust.outputs["Base Color"]
    assert bpy.ops.weatherkit.effect_layer(action="MASK") == {"FINISHED"}
    emission = next(n for n in core.id_data.nodes if n.get(materials.ROLE) == "emission")
    assert materials.source(emission.inputs["Color"]) == oil.outputs["Mask"]
    assert bpy.ops.weatherkit.preview_mask() == {"FINISHED"}
    assert materials.source(emission.inputs["Color"]) == rust.outputs["Combined Mask"]
    assert materials.source(rust.inputs["Previous Mask"]) == oil.outputs["Combined Mask"]
    settings.scope = "SELECTED"
    assert bpy.ops.weatherkit.compare(state="BEFORE") == {"FINISHED"}
    assert core.inputs["On"].default_value == 0
    assert materials.weather_node(other.active_material).inputs["On"].default_value == 0
    assert not any(n.get(materials.ROLE) == "emission" for n in core.id_data.nodes)
    assert bpy.ops.weatherkit.compare(state="AFTER") == {"FINISHED"}
    assert core.inputs["On"].default_value == 1
    assert materials.weather_node(other.active_material).inputs["On"].default_value == 1
    settings.scope = "ACTIVE"
    oil.inputs["Deposit Roughness"].default_value = .32
    assert bpy.ops.weatherkit.effect(effect="Rust", action="TOGGLE") == {"FINISHED"}
    assert core.inputs["Rust"].default_value == 0
    assert bpy.ops.weatherkit.transfer(action="COPY") == {"FINISHED"}
    assert bpy.ops.weatherkit.transfer(action="SELECTED") == {"FINISHED"}
    peer = materials.weather_node(other.active_material)
    assert layers.snapshot(peer) == layers.snapshot(core)
    assert peer.id_data != core.id_data
    with TemporaryDirectory(prefix="weatherkit-layer-check-") as scratch:
        path = str(Path(scratch) / "preset.json")
        assert bpy.ops.weatherkit.export_preset(filepath=path) == {"FINISHED"}
        assert bpy.ops.weatherkit.effect_layer(action="REMOVE") == {"FINISHED"}
        assert layers.nodes(core) == [rust]
        assert bpy.ops.weatherkit.import_preset(filepath=path) == {"FINISHED"}
        assert layers.snapshot(peer) == layers.snapshot(core)
        assert bpy.ops.weatherkit.effect(effect="Rust", action="TOGGLE") == {"FINISHED"}
        assert core.inputs["Rust"].default_value == strength
        fresh = obj.copy()
        bpy.context.collection.objects.link(fresh)
        assert materials.restore_slot(fresh, fresh.active_material_index)
        bpy.context.view_layer.objects.active = fresh
        assert bpy.ops.weatherkit.import_preset(filepath=path) == {"FINISHED"}
        imported = materials.weather_node(fresh.active_material)
        assert imported and layers.snapshot(imported) == layers.snapshot(peer)
        assert bpy.ops.weatherkit.remove() == {"FINISHED"}
        assert fresh.active_material == original
        bpy.context.view_layer.objects.active = obj
    node = layers.nodes(core)[0]
    control = core.id_data.nodes.new("ShaderNodeValue")
    control.outputs[0].default_value = .35
    core.id_data.links.new(control.outputs[0], node.inputs["Placement Mask"])
    assert bpy.ops.weatherkit.transfer(action="PASTE") == {"FINISHED"}
    assert materials.source(layers.nodes(core)[0].inputs["Placement Mask"]) == control.outputs[0]
    settings.preset = "plaster"
    assert bpy.ops.weatherkit.apply() == {"FINISHED"}
    core = materials.weather_node(obj.active_material)
    assert materials.source(layers.nodes(core)[0].inputs["Placement Mask"]) == control.outputs[0]
    bpy.context.scene.render.engine = "CYCLES"
    bpy.context.scene.cycles.bake_type = "ROUGHNESS"
    settings.bake_resolution = "512"
    assert bpy.ops.weatherkit.bake_target() == {"FINISHED"}
    target = core.id_data.nodes.active
    assert tuple(target.image.size) == (512, 512)
    assert target.image.colorspace_settings.name == "Non-Color" and not target.outputs[0].is_linked
    assert bpy.ops.weatherkit.reset() == {"FINISHED"}
    assert not layers.nodes(core)
    duplicate = obj.copy()
    bpy.context.collection.objects.link(duplicate)
    old_override = duplicate.active_material
    assert old_override == obj.active_material
    assert materials.shared_slot(obj, obj.active_material_index)
    assert bpy.ops.weatherkit.apply() == {"FINISHED"}
    assert duplicate.active_material == old_override != obj.active_material
    assert materials.restore_slot(duplicate, duplicate.active_material_index)
    settings.scope = "SELECTED"
    assert bpy.ops.weatherkit.remove() == {"FINISHED"}
    assert obj.active_material == other.active_material == original


def test_wood_conditions():
    bpy.ops.mesh.primitive_cube_add()
    obj = bpy.context.object
    mat = bpy.data.materials.new("Wood condition check")
    mat.use_nodes = True
    obj.data.materials.append(mat)
    tree = mat.node_tree
    shader = tree.nodes.get("Principled BSDF")
    texture = tree.nodes.new("ShaderNodeTexImage")
    bump = tree.nodes.new("ShaderNodeBump")
    tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    material = materials.install(mat, "interior_wood", "kitchen")
    settings = bpy.context.scene.weatherkit
    settings.scope, settings.isolate = "ACTIVE", False
    material.inputs["Age"].default_value = 1.0
    material.inputs["Grain Angle"].default_value = 87
    assert bpy.ops.weatherkit.wood_condition(condition="DARK") == {"FINISHED"}
    assert material.inputs["Fading"].default_value == material.inputs["Bleaching"].default_value == 0
    assert material.inputs["Age"].default_value == 1.0
    assert material.inputs["Grain Angle"].default_value == 87
    assert material["wk_environment"] == "kitchen"
    assert material.inputs["Cracks"].default_value > .7
    assert materials.source(material.inputs["Base Color"]) == texture.outputs["Color"]
    assert materials.source(material.inputs["Normal"]) == bump.outputs["Normal"]
    with TemporaryDirectory(prefix="weatherkit-color-response-") as scratch:
        path = str(Path(scratch) / "dark-aged.json")
        assert bpy.ops.weatherkit.export_preset(filepath=path) == {"FINISHED"}
        assert bpy.ops.weatherkit.wood_condition(condition="SUN") == {"FINISHED"}
        assert material.inputs["UV Exposure"].default_value == material.inputs["Bleaching"].default_value == 1
        assert bpy.ops.weatherkit.import_preset(filepath=path) == {"FINISHED"}
        assert material.inputs["Age"].default_value == 1.0
        assert not material.inputs["Fading"].default_value and not material.inputs["Bleaching"].default_value
    displacement = tree.nodes.get("Material Output").inputs["Displacement"]
    authored = tree.nodes.new("ShaderNodeDisplacement")
    tree.links.new(authored.outputs[0], displacement)
    try:
        materials.set_wood_displacement(mat, True)
    except ValueError:
        assert materials.source(displacement) == authored.outputs[0]
    else:
        raise AssertionError("Authored displacement was replaced")
    tree.nodes.remove(authored)
    previous_method = mat.displacement_method
    materials.set_wood_displacement(mat, True)
    node = materials.wood_displacement(mat)
    assert materials.source(displacement) == node.outputs[0]
    assert materials.source(node.inputs["Height"]) == material.outputs["Wood Displacement"]
    assert mat.displacement_method == "BOTH"
    assert materials.remove(mat)
    assert not displacement.is_linked and mat.displacement_method == previous_method
    assert materials.source(shader.inputs["Base Color"]) == texture.outputs["Color"]
    assert materials.source(shader.inputs["Normal"]) == bump.outputs["Normal"]


bpy.ops.mesh.primitive_grid_add(x_subdivisions=12, y_subdivisions=12, size=.5)
obj = bpy.context.object
mat, bsdf, image, normal = print_material()
obj.data.materials.append(mat)
test_materials(obj, mat, bsdf, image, normal)
test_geometry(obj)
test_board_shape()
test_basin()
test_workflow()
test_wood_conditions()
print(f"WeatherKit passed material, shader, print preservation and geometry checks on {bpy.app.version_string}")
