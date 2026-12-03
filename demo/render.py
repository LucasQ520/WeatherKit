"""Render registered clean and weathered views of the saved demo."""

import argparse
from pathlib import Path
import sys

import bpy


def use_optix(scene):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
        prefs.refresh_devices()
    except (RuntimeError, TypeError):
        return
    gpu = [device for device in prefs.devices if device.type == "OPTIX"]
    if gpu:
        for device in prefs.devices:
            device.use = device == gpu[0]
        scene.cycles.device = "GPU"
        print(f"Cycles device: {gpu[0].name} (OptiX)", flush=True)


STAGES = ("original", "light", "moderate", "heavy", "extreme")


def diagnostic_pass(scene, channel):
    scene.view_settings.view_transform = "Standard" if channel == "Base Color" else "Raw"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    for material in bpy.data.materials:
        tree = material.node_tree
        if not tree:
            continue
        output = next((node for node in tree.nodes if node.type == "OUTPUT_MATERIAL"
                       and node.is_active_output), None)
        if not output:
            continue
        layer = next((node for node in tree.nodes if node.get("wk_role") == "layer"), None)
        original = output.inputs["Surface"].links
        bsdf = original[0].from_node if original else None
        alpha = bsdf.inputs.get("Alpha") if bsdf else None
        emission = tree.nodes.new("ShaderNodeEmission")
        emission.inputs["Color"].default_value = (0, 0, 0, 1)
        if layer and channel in layer.outputs:
            signal = layer.outputs[channel]
            if channel in {"Normal", "Coat Normal"}:
                transform = tree.nodes.new("ShaderNodeVectorTransform")
                transform.label = "World shading normal to camera space"
                transform.vector_type = "NORMAL"
                transform.convert_from = "WORLD"
                transform.convert_to = "CAMERA"
                tree.links.new(signal, transform.inputs["Vector"])
                scale = tree.nodes.new("ShaderNodeVectorMath")
                scale.operation = "MULTIPLY"
                # Cycles uses depth into the camera. Encode a facing normal as blue.
                scale.inputs[1].default_value = (.5, .5, -.5)
                tree.links.new(transform.outputs["Vector"], scale.inputs[0])
                biased = tree.nodes.new("ShaderNodeVectorMath")
                biased.operation = "ADD"
                biased.inputs[1].default_value = (.5,.5,.5)
                tree.links.new(scale.outputs[0], biased.inputs[0])
                components = tree.nodes.new("ShaderNodeSeparateXYZ")
                rgb = tree.nodes.new("ShaderNodeCombineColor")
                tree.links.new(biased.outputs[0], components.inputs[0])
                for axis, band in zip("XYZ", ("Red", "Green", "Blue")):
                    tree.links.new(components.outputs[axis], rgb.inputs[band])
                signal = rgb.outputs[0]
            elif channel == "Height":
                midpoint = tree.nodes.new("ShaderNodeMath")
                midpoint.operation = "MULTIPLY_ADD"
                midpoint.inputs[1].default_value = .43
                midpoint.inputs[2].default_value = .5
                midpoint.use_clamp = True
                tree.links.new(signal, midpoint.inputs[0])
                signal = midpoint.outputs[0]
            tree.links.new(signal, emission.inputs["Color"])
        if alpha and (alpha.is_linked or alpha.default_value < 1):
            mix = tree.nodes.new("ShaderNodeMixShader")
            transparent = tree.nodes.new("ShaderNodeBsdfTransparent")
            if alpha.is_linked:
                tree.links.new(alpha.links[0].from_socket, mix.inputs[0])
            else:
                mix.inputs[0].default_value = alpha.default_value
            tree.links.new(transparent.outputs[0], mix.inputs[1])
            tree.links.new(emission.outputs[0], mix.inputs[2])
            tree.links.new(mix.outputs[0], output.inputs["Surface"])
        else:
            tree.links.new(emission.outputs[0], output.inputs["Surface"])


def render(output, draft, engine, views, stages=False, size=None, selected=(), diagnostic=None):
    scene = bpy.context.scene
    if engine == "EEVEE":
        try:
            scene.render.engine = "BLENDER_EEVEE"
        except TypeError:
            scene.render.engine = "BLENDER_EEVEE_NEXT"
    else:
        scene.render.engine = engine
    if engine == "CYCLES":
        use_optix(scene)
        scene.cycles.samples = 12 if draft else 52
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = .025 if draft else .015
    scene.render.resolution_x = size or 2048
    scene.render.resolution_y = round(scene.render.resolution_x * 1320 / 2048)
    scene.render.resolution_percentage = 38 if draft else 100
    scene.render.image_settings.color_mode = "RGB"
    if diagnostic:
        diagnostic_pass(scene, {"mask": "Mask", "roughness": "Roughness"}[diagnostic])
    scenes = [obj for obj in scene.objects if obj.type == "CAMERA"]
    for cam in sorted(scenes, key=lambda obj: obj.name):
        stem = cam.name.split(" · ")[0]
        if views and stem not in views:
            continue
        scene.camera = cam
        frames = tuple(enumerate(STAGES, 1)) if stages else (
            (1, "before"), (4 if scene.get("wk_grade_demo") else 2, "after"),
        )
        for frame, phase in frames:
            if selected and phase not in selected:
                continue
            scene.frame_set(frame)
            scene.cycles.seed = 11
            suffix = f"-{diagnostic}" if diagnostic else ""
            scene.render.filepath = str(output / f"{stem}-{phase}{suffix}.png")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--engine", choices=("CYCLES", "EEVEE"), default="CYCLES")
    parser.add_argument("--views", nargs="+")
    parser.add_argument("--stages", action="store_true")
    parser.add_argument("--size", type=int)
    parser.add_argument("--phases", nargs="+", choices=(*STAGES, "before", "after"))
    parser.add_argument("--diagnostic", choices=("mask", "roughness"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.output.mkdir(parents=True, exist_ok=True)
    render(args.output, args.draft, args.engine, args.views, args.stages, args.size, args.phases, args.diagnostic)
