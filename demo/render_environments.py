"""Render controlled, view-matched environment and stock comparisons."""

import argparse
from pathlib import Path
import sys

import bpy

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
sys.path.insert(0, str(root / "demo"))
from render import diagnostic_pass, use_optix
from weatherkit import materials
from weatherkit.environments import ENVIRONMENTS


EXPOSURE_ORDER = (
    "rain",
    "interior",
    "factory",
    "village",
    "kitchen",
    "coast",
    "desert",
    "tropical",
    "horror",
    "everyday",
    "gentle",
    "neutral",
)
AGES = {"light": 0.20, "moderate": 0.46, "benchmark": 0.70, "heavy": 0.74, "extreme": 1.0}


def render(output, suite, selected, phases, size, draft, diagnostics, views=None, skip_stages=False):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    use_optix(scene)
    scene.cycles.samples = 13 if draft else 45
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.035 if draft else 0.017
    scene.cycles.seed = 11
    scene.render.resolution_x = size
    scene.render.resolution_y = round(size * 0.645)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGB"
    scenes = {obj.name.split(" · ")[0]: obj for obj in scene.objects if obj.type == "CAMERA"}
    layers = [node for mat in bpy.data.materials if (node := materials.weather_node(mat))]
    if not layers:
        raise RuntimeError("The comparison file has no WeatherKit materials")

    def save(name):
        scene.render.filepath = str(output / f"{name}.png")
        bpy.ops.render.render(write_still=True)

    def state(key, age):
        for node in layers:
            materials.set_environment(node, key)
            node.inputs["Age"].default_value = age
            node.inputs["On"].default_value = float(age > 0)
            node.inputs["Intensity"].default_value = 1.0

    if suite == "archive":
        if not skip_stages:
            for index in views or ("21", "22"):
                scene.camera = scenes[index]
                for frame, phase in enumerate(("original", "light", "moderate", "heavy", "extreme"), 1):
                    scene.frame_set(frame)
                    save(f"{index}-archive-{phase}")
        # Lock animated paper shapes to the same frame for every environment.
        scene.frame_set(5)
        for node in layers:
            node.id_data.animation_data_clear()

    views = views or {"exposure": ("20",), "archive": ("21", "22"), "diagnostic": ("23", "24")}[suite]
    if diagnostics:
        diagnostic_pass(scene, diagnostics)
    for index in views:
        scene.camera = scenes[index]
        for key in selected:
            for phase in phases:
                state(key, 0 if phase == "original" else AGES[phase])
                suffix = f"-{diagnostics.replace(' ', '-').lower()}" if diagnostics else ""
                save(f"{index}-{key}-{phase}{suffix}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--suite", choices=("exposure", "archive", "diagnostic"), default="exposure")
    parser.add_argument("--environments", nargs="+", choices=tuple(ENVIRONMENTS), default=EXPOSURE_ORDER)
    parser.add_argument("--phases", nargs="+", choices=("original", *AGES), default=["benchmark"])
    parser.add_argument("--size", type=int, default=1920)
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--diagnostic")
    parser.add_argument("--views", nargs="+")
    parser.add_argument(
        "--skip-stages", action="store_true", help="Render archive environment comparisons only"
    )
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.output.mkdir(parents=True, exist_ok=True)
    render(
        args.output,
        args.suite,
        args.environments,
        args.phases,
        args.size,
        args.draft,
        args.diagnostic,
        args.views,
        args.skip_stages,
    )
