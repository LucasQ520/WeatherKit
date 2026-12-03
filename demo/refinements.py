"""Review old and new shaders with locked cameras on the same source materials."""

import argparse
import importlib
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import area, camera
from render import use_optix
from weatherkit import geometry, materials
from weatherkit.environments import environment_values


STUDIES = {
    "Rain and Pavement": ("Street", "19"),
    "Kitchen Grease": ("Kitchen", "26"),
    "Factory Corrosion": ("Environments", "29"),
    "Damp Masonry": ("Jiangnan", "28"),
    "Archive Wood": ("Archive", "21"),
}
FOCUS = {
    "Street": "Curved asphalt lane with route-aligned UVs",
    "Kitchen": "Pressed steel extraction canopy",
    "Environments": "metal_toolbox",
    "Jiangnan": "Continuous limewashed courtyard rear wall",
    "Archive": "Jointed worktop board 2",
}


def opening_view(source):
    obj = bpy.context.scene.objects.get(FOCUS[source])
    if obj:
        for selected in bpy.context.selected_objects:
            selected.select_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
    layout = bpy.data.screens.get("Layout")
    if layout:
        for region in layout.areas:
            if region.type == "VIEW_3D":
                space = region.spaces.active
                space.region_3d.view_perspective = "CAMERA"
                space.show_region_ui = True
                space.shading.color_type = "MATERIAL"


def add_toolbox(asset, old_materials):
    with bpy.data.libraries.load(str(asset), link=False) as (source, target):
        target.collections = ["metal_toolbox"]
    collection = target.collections[0]
    bpy.context.scene.collection.children.link(collection)
    holder = bpy.data.objects.new("Toolbox on the workshop bench", None)
    bpy.context.scene.collection.objects.link(holder)
    for obj in collection.objects:
        if obj.parent is None:
            obj.parent = holder
    holder.location = (-1.28, -0.44, 0.878)
    holder.rotation_euler.z = -0.31
    shell = collection.objects["metal_toolbox"].active_material.copy()
    shell.name = "Toolbox coated steel"
    for name in ("metal_toolbox", "metal_toolbox_lid", "metal_toolbox_tray"):
        collection.objects[name].active_material = shell
    for image in bpy.data.images:
        if image.source == "FILE" and image.name.startswith("metal_toolbox") and not image.packed_file:
            image.filepath = str(asset.parent / "textures" / Path(image.filepath).name)
    layer = old_materials.install(shell, "painted_metal", "factory")
    overrides = {
        "Age": 0.80,
        "Chipped Paint": 0.94,
        "Rust": 1.0,
        "Seed": 13,
        "Wetness": 0.48,
        "Contact Strength": 0.42,
        "Contact Radius": 0.20,
    }
    for key, value in overrides.items():
        layer.inputs[key].default_value = value


def review(previous, output, study, draft, asset, sky, old_materials, size):
    source, view = STUDIES[study]
    bpy.ops.wm.open_mainfile(filepath=str(previous / f"WeatherKit-{source}.blend"), load_ui=False)
    scene = bpy.context.scene
    scene.frame_set(4 if source != "Environments" else 1)
    if study == "Rain and Pavement":
        world = scene.world.node_tree
        backdrop = world.nodes.new("ShaderNodeTexEnvironment")
        backdrop.image = bpy.data.images.load(str(sky))
        background = world.nodes["Background"]
        background.inputs["Strength"].default_value = 0.45
        world.links.new(backdrop.outputs["Color"], background.inputs["Color"])
        road = scene.objects["Curved asphalt lane with route-aligned UVs"]
        basin = geometry.add_basin(road)
        controls = geometry.identifiers(basin, geometry.BASIN_INPUTS)
        for name, value in {"Across": 0.44, "Along": 0.447, "Radius": 0.89, "Depth": 0.031}.items():
            geometry.set_input(basin, controls[name], value)
        mat = road.active_material
        attribute = mat.node_tree.nodes.new("ShaderNodeAttribute")
        attribute.attribute_name = "wk_puddle_basin"
        attribute.label = "Wetness from the road depression"
        layer = materials.weather_node(mat)
        mat.node_tree.links.new(attribute.outputs["Fac"], layer.inputs["Moisture Mask"])
    if study == "Factory Corrosion":
        add_toolbox(asset, old_materials)
        camera("29 · Coated toolbox and its fittings", (-0.78, -1.65, 1.46), (-1.37, -0.29, 1.01), 54)
        camera("30 · Wall base and deposit fronts", (2.09, -1.82, 0.92), (1.28, 0.51, 0.58), 44)
        area(
            "Workshop reflection across the coated shell",
            (-0.35, -0.45, 2.34),
            (-1.28, -0.4, 1.03),
            91,
            (1.0, 0.92, 0.81),
            0.74,
            1.63,
        )
        for mat in bpy.data.materials:
            if layer := materials.weather_node(mat):
                for key, value in environment_values("factory").items():
                    layer.inputs[key].default_value = value
                layer["wk_environment"] = "factory"

    scene.camera = next(obj for obj in scene.objects if obj.type == "CAMERA" and obj.name.startswith(view))
    scene.render.engine = "CYCLES"
    use_optix(scene)
    scene.cycles.samples = 15 if draft else 68
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.04 if draft else 0.014
    scene.cycles.seed = 19
    scene.render.resolution_x = size
    scene.render.resolution_y = round(size * 0.645)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(output / f"{study} - 0.3.png")
    bpy.ops.render.render(write_still=True)

    for mat in bpy.data.materials:
        if layer := materials.weather_node(mat):
            materials.upgrade(layer)
    scene.frame_set(scene.frame_current)
    scene.render.filepath = str(output / f"{study} - 0.4.png")
    if not draft:
        opening_view(source)
        bpy.ops.file.pack_all()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(output / f"WeatherKit-{source}.blend"), compress=True)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("previous", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--toolbox", type=Path, required=True)
    parser.add_argument("--sky", type=Path, required=True)
    parser.add_argument("--prior-package", type=Path, required=True)
    parser.add_argument("--studies", nargs="+", choices=tuple(STUDIES), default=tuple(STUDIES))
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--size", type=int, default=2400)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    sys.path.insert(0, str(args.prior_package.parent))
    old_materials = importlib.import_module(f"{args.prior_package.name}.materials")

    args.output.mkdir(parents=True, exist_ok=True)
    for name in args.studies:
        review(args.previous, args.output, name, args.draft, args.toolbox, args.sky, old_materials, args.size)
