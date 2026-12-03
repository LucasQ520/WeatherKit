"""Render fixed-geometry material and environment studies from the saved demos."""

import argparse
from pathlib import Path
import sys

import bpy

repo = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(repo), str(repo / "demo")]
from build import area
from refinements import opening_view
from render import use_optix
from weatherkit import geometry, materials


CLIMATES = ("rain", "factory", "village", "kitchen", "coast", "desert", "tropical", "interior", "horror")
STUDIES = {"road": "Street", "wood": "Archive", "metal": "Environments"}


def setup_render(scene, size, draft):
    scene.render.engine = "CYCLES"
    use_optix(scene)
    scene.cycles.samples = 17 if draft else 62
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.031 if draft else 0.015
    scene.cycles.seed = 19
    scene.render.resolution_x = size
    scene.render.resolution_y = round(size * 0.645)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"


def capture(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def save(scene, output, name):
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    scene.render.filepath = "//" + Path(scene.render.filepath).name
    bpy.ops.wm.save_as_mainfile(filepath=str(output / name), compress=True)


def refine_brick_variation(material, layer, variation_path):
    tree = material.node_tree
    recess = materials.source(layer.inputs["Joint Mask"])
    if not recess:
        return
    recess.node.inputs["From Min"].default_value = 0.66
    recess.node.inputs["From Max"].default_value = 0.98
    recess.node.inputs["To Min"].default_value = 0.96
    if variation_path:
        variation = tree.nodes.new("ShaderNodeTexImage")
        variation.image = bpy.data.images.load(str(variation_path), check_existing=True)
        variation.image.colorspace_settings.name = "Non-Color"
        variation.label = "Brick faces isolated from the source mortar"
        variation.location = (-720, -870)
        ao = materials.source(recess.node.inputs["Value"])
        coords = materials.source(ao.node.inputs["Vector"])
        tree.links.new(coords, variation.inputs["Vector"])
        tree.links.new(variation.outputs["Color"], layer.inputs["Brick Variation"])


def refine(scene, source, variation):
    for mat in bpy.data.materials:
        if layer := materials.weather_node(mat):
            materials.upgrade(layer)
            if mat.name == "Red fired brick and mortar":
                refine_brick_variation(mat, layer, variation)
    if source == "Street":
        road = scene.objects["Curved asphalt lane with route-aligned UVs"]
        layer = materials.weather_node(road.active_material)
        if source_mask := materials.source(layer.inputs["Moisture Mask"]):
            layer.id_data.links.new(source_mask, layer.inputs["Puddle Mask"])
            layer.inputs["Manual Puddles"].default_value = True
    if source == "Archive":
        worktop = materials.weather_node(bpy.data.materials["Old walnut worktop"])
        worktop.inputs["Ring Center"].default_value = (0.415, 0.86, 0)
        worktop.inputs["Ring Aspect"].default_value = 1.29 / 3.06
        worktop.inputs["Ring Radius"].default_value = 0.022
        worktop.inputs["Water Rings"].default_value = 0.94


def closeup(previous, output, study, draft, size, variation):
    source = STUDIES[study]
    bpy.ops.wm.open_mainfile(filepath=str(previous / f"WeatherKit-{source}.blend"), load_ui=False)
    scene = bpy.context.scene
    setup_render(scene, size, draft)
    if study == "road":
        road = scene.objects["Curved asphalt lane with route-aligned UVs"]
        basin = geometry.add_basin(road)
        sockets = geometry.identifiers(basin, geometry.BASIN_INPUTS)
        # The same depression is present in both versions of the street close-up.
        for name, value in {"Across": 0.612, "Along": 0.483, "Radius": 0.72, "Depth": 0.023}.items():
            geometry.set_input(basin, sockets[name], value)
        for index, offset in enumerate((-0.26, 0, 0.26), 1):
            area(
                f"Low reflected window light {index}",
                (2.26 + offset, 2.16, 1.16),
                (1.47, 0.56, 0.02),
                3.3,
                (0.93, 0.94, 0.92),
                0.22,
                0.71,
            )
    if study == "wood":
        # The same low softbox appears in both frames and reveals finish gloss.
        area(
            "Low softbox grazing the tabletop",
            (-2.15, -0.38, 1.21),
            (-0.71, -0.19, 0.82),
            34,
            (1.0, 0.94, 0.86),
            0.45,
            0.87,
        )
    if not draft:
        capture(scene, output / f"{study}-0.4.png")
    refine(scene, source, variation)
    scene.frame_set(scene.frame_current)
    capture(scene, output / f"{study}-0.5.png")
    if not draft:
        opening_view(source)
        save(scene, output, f"WeatherKit-{source}.blend")


def benchmark(previous, output, draft, size, environments, influence, variation):
    bpy.ops.wm.open_mainfile(filepath=str(previous / "WeatherKit-Environments.blend"), load_ui=False)
    scene = bpy.context.scene
    scene.camera = next(obj for obj in scene.objects if obj.type == "CAMERA" and obj.name.startswith("20"))
    setup_render(scene, size, draft)
    refine(scene, "", variation)
    layers = [layer for mat in bpy.data.materials if (layer := materials.weather_node(mat))]
    for layer in layers:
        layer.id_data.animation_data_clear()
        layer.inputs["Age"].default_value = 0.7
        layer.inputs["On"].default_value = 1.0
        layer.inputs["Intensity"].default_value = 1.0
        layer.inputs["Environmental Influence"].default_value = influence
    for key in environments:
        for layer in layers:
            materials.set_environment(layer, key)
        capture(scene, output / f"{key}-{influence:.2f}.png")
    if not draft and influence == 1.0:
        for layer in layers:
            materials.set_environment(layer, "rain")
        save(scene, output, "WeatherKit-Benchmark.blend")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("previous", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--size", type=int, default=1920)
    parser.add_argument("--studies", nargs="+", choices=tuple(STUDIES), default=tuple(STUDIES))
    parser.add_argument("--environments", nargs="+", default=CLIMATES)
    parser.add_argument("--influence", type=float, default=1.0)
    parser.add_argument("--brick-variation", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.output.mkdir(parents=True, exist_ok=True)
    if args.benchmark:
        benchmark(
            args.previous,
            args.output,
            args.draft,
            args.size,
            args.environments,
            args.influence,
            args.brick_variation,
        )
    else:
        for name in args.studies:
            closeup(args.previous, args.output, name, args.draft, args.size, args.brick_variation)
