"""Kitchen and Jiangnan-inspired environments built with the same WeatherKit layers."""

import argparse
from math import pi
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import age, area, camera, cube, cylinder, shared_position, surface, use_collection
from environments import setup
from exposure import carton, ground_material, tiles, workbench
from stock import mapped_stock, planar_uv
from weatherkit import materials
from weatherkit.graph import pigment


def calibrate_stock(material, reflectance):
    tree = material.node_tree
    layer = materials.weather_node(material)
    color = (layer or tree.nodes["Principled BSDF"]).inputs["Base Color"]
    source = materials.source(color)
    gain = tree.nodes.new("ShaderNodeMixRGB")
    gain.label = "Stock reflectance calibration"
    gain.location = (source.node.location.x + 215, source.node.location.y)
    gain.blend_type = "MULTIPLY"
    gain.inputs[0].default_value = 1.0
    gain.inputs[2].default_value = (*reflectance, 1.0)
    tree.links.new(source, gain.inputs[1])
    tree.links.new(gain.outputs[0], color)


def flue_hood(steel, x, y, bottom):
    rings = (
        (x, y, bottom, 0.65, 0.34),
        (x, y + 0.13, bottom + 0.32, 0.33, 0.23),
        (x, y + 0.13, bottom + 0.37, 0.33, 0.23),
    )
    verts = [
        (cx + dx * w, cy + dy * d, z)
        for cx, cy, z, w, d in rings
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    faces = [(3, 2, 1, 0), (8, 9, 10, 11)]
    for ring in range(2):
        for side in range(4):
            a = ring * 4 + side
            b = ring * 4 + (side + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    mesh = bpy.data.meshes.new("Pressed steel extraction canopy")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    hood = bpy.data.objects.new("Pressed steel extraction canopy", mesh)
    bpy.context.collection.objects.link(hood)
    hood.data.materials.append(steel)
    bevel = hood.modifiers.new("Folded panel corners", "BEVEL")
    bevel.width, bevel.segments = 0.005, 3


def crate_asset(path, center, environment):
    with bpy.data.libraries.load(str(path), link=False) as (source, target):
        target.collections = ["wooden_crate_01"]
    coll = target.collections[0]
    bpy.context.collection.children.link(coll)
    crate = bpy.data.objects.new("Wooden Crate 01 · placement", None)
    bpy.context.collection.objects.link(crate)
    for obj in coll.objects:
        if obj.parent is None:
            obj.parent = crate
    crate.location = center
    crate.rotation_euler.z = -0.13
    art_materials = {mat for obj in coll.objects if obj.type == "MESH" for mat in obj.data.materials}
    for mat in art_materials:
        if not mat or not mat.node_tree:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image and not node.image.packed_file:
                local = path.parent / "textures" / Path(node.image.filepath).name
                if local.is_file():
                    node.image.filepath = str(local)
        try:
            materials.supported_target(mat)
        except ValueError:
            continue
        shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        stock = (
            "steel" if shader.inputs["Metallic"].is_linked and "latch" in mat.name.lower() else "natural_wood"
        )
        age(mat, stock, 0.81, 23, environment)


def kitchen(stock, crate):
    scene = setup("Old commercial kitchen")
    env = "kitchen"
    use_collection("Kitchen shell and glazed wall")
    plaster = surface(
        "Yellow-grey painted kitchen wall", "d5c8a7", 0.83, grain=((2.3, 1, 2), 70, 0.0031, 0.15)
    )
    age(plaster, "plaster", 0.82, 43, env, Efflorescence=0.18, Algae=0.07, Moss=0.07)
    cube("Rear limewashed wall", (0, 1.32, 1.53), (4.84, 0.22, 3.08), plaster, 0.010)
    cube("Side wall away from window", (-2.41, -0.29, 1.51), (0.22, 3.20, 3.06), plaster, 0.010)
    tiles(-2.33, 2.30, 1.178, 0.30, 1.76, env)
    ground_material(
        stock,
        "square_floor",
        "4k",
        "Oil-worn quarry tiles",
        "interior_floor",
        env,
        (0, -0.62, -0.043),
        (6.3, 4.8, 0.085),
        joint=True,
        Oil_Stains=0.83,
        Foot_Traffic=0.89,
        Patch_Repairs=0.12,
        Paving_Joints=0,
    )

    use_collection("Range, extraction and utensils")
    steel = surface(
        "Brushed kitchen stainless",
        "a8a9a2",
        0.31,
        0.84,
        coat=0.07,
        grain=((4.7, 4.7, 0.45), 88, 0.0006, 0.14),
    )
    age(steel, "steel", 0.76, 9, env, Rust=0.26, Dampness=0.53, Scratches=1)
    iron = surface("Blackened burner iron", "45413b", 0.65, 0.48)
    age(iron, "steel", 0.83, 11, env, Rust=0.69, Scratches=0.67)
    rubber = surface("Dark range controls", "32322b", 0.51)
    age(rubber, "rubber", 0.68, 16, env)
    handle = surface("Worn oven enamel", "626e65", 0.49, coat=0.17)
    age(handle, "painted_metal", 0.75, 6, env, Rust=0.62, Chipped_Paint=0.71)
    x, y = 0.82, 0.59
    cube("Commercial range enclosure", (x, y, 0.447), (1.075, 0.722, 0.765), steel, 0.013)
    cube("Gas range rolled work surface", (x, y, 0.867), (1.12, 0.756, 0.068), steel, 0.019)
    cube("Oven insulated door", (x, y - 0.374, 0.384), (1.00, 0.069, 0.482), handle, 0.015)
    cube("Oven horizontal pull", (x, y - 0.420, 0.564), (0.785, 0.074, 0.033), steel, 0.012)
    cube("Front range control panel", (x, y - 0.370, 0.743), (1.04, 0.045, 0.136), steel, 0.010)
    for dx in (-0.32, -0.11, 0.11, 0.32):
        cylinder("Knurled gas valve knob", (x + dx, y - 0.413, 0.741), 0.023, 0.034, rubber, pi / 2)
    for dx in (-0.247, 0.247):
        for dy in (-0.175, 0.178):
            cylinder("Burner ring base", (x + dx, y + dy, 0.913), 0.103, 0.034, iron)
            cylinder("Burner cap", (x + dx, y + dy, 0.937), 0.046, 0.019, steel)
            for angle in (0, pi / 2):
                grate = cube("Cast trivet", (x + dx, y + dy, 0.949), (0.206, 0.012, 0.024), iron, 0.003)
                grate.rotation_euler.z = angle
    for dx in (-0.443, 0.443):
        for dy in (-0.278, 0.27):
            cylinder("Adjustable range leg", (x + dx, y + dy, 0.055), 0.034, 0.11, steel)
    flue_hood(steel, x, 0.764, 1.829)
    cube("Extractor grease filter", (x, 0.758, 1.817), (1.165, 0.46, 0.026), iron, 0.009)
    for grid in range(19):
        cube(
            "Extractor filter vane",
            (x - 0.55 + grid * 0.061, 0.759, 1.798),
            (0.019, 0.409, 0.017),
            steel,
            0.0027,
        )
    cylinder("Vertical extract duct", (x, 0.908, 2.501), 0.153, 0.744, steel)
    cylinder("Duct slip joint", (x, 0.908, 2.674), 0.173, 0.064, steel)
    cube("Stainless backsplash under hood", (x, 1.128, 1.339), (1.184, 0.029, 0.846), steel, 0.006)

    use_collection("Storage and food preparation")
    workbench(stock, -1.11, 0.59, env)
    carton(-1.47, 0.68, 0.874, env)
    chopping = surface("Beech preparation board", "b59362", 0.71)
    mapped_stock(chopping, stock / "oak_veneer_03", "oak_veneer_03", "2k", 0.56, (0.55, 0.83))
    age(chopping, "natural_wood", 0.88, 46, env, Scratches=0.96, Water_Stains=0.73, Grain_Angle=90)
    board = cube("Kitchen chopping board", (-0.82, 0.464, 0.886), (0.415, 0.322, 0.028), chopping, 0.012)
    planar_uv(board, 0.75, along_x=True)
    cube("Steel rear shelf", (-1.10, 1.001, 1.499), (1.46, 0.342, 0.033), steel, 0.008)
    for hx in (-1.68, -0.48):
        cube("Wall shelf bracket", (hx, 1.151, 1.406), (0.045, 0.061, 0.19), steel, 0.0039)
    crock = surface("Glazed cream utensil crock", "c8c09f", 0.28, coat=0.24)
    age(crock, "ceramic", 0.72, 23, env)
    from build import cup

    cup("Glazed dish on shelf", (-0.97, 1.015, 1.517), crock)
    if crate:
        crate_asset(crate, (-1.20, 0.57, 0.016), env)

    use_collection("Fixed kitchen daylight")
    scene.camera = camera("25 · Commercial kitchen", (2.07, -4.41, 2.19), (0.06, 0.56, 1.10), 42)
    camera("26 · Cooktop and greasy joints", (2.14, -2.26, 1.70), (1.02, 0.61, 1.29), 54)
    area("High side window", (2.31, -1.37, 2.73), (-0.37, 0.68, 0.85), 385, (0.95, 0.97, 1), 2.33, 1.80)
    area("Doorway bounce", (-1.9, -2.86, 1.94), (0.75, 0.89, 1.18), 111, (1, 0.92, 0.81), 1.77, 2)
    scene.frame_set(4)


def roof_slope(x, y, width, span, z, height, clay):
    verts = [
        (x - width / 2, y, z),
        (x + width / 2, y, z),
        (x + width / 2, y + span, z + height),
        (x - width / 2, y + span, z + height),
    ]
    mesh = bpy.data.meshes.new("Overhanging main roof slope")
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.update()
    obj = bpy.data.objects.new("Grey roof tile bed", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(clay)
    solid = obj.modifiers.new("Bedded roof thickness", "SOLIDIFY")
    solid.thickness = 0.095
    for col in range(round(width / 0.138)):
        a = x - width / 2 + 0.065 + col * 0.138
        for row in range(7):
            h = row / 7
            tile = cube(
                "Interleaved grey roof tile",
                (a, y + span * h, z + height * h + 0.010),
                (0.132, span / 6.65, 0.028),
                clay,
                0.011,
            )
            tile.rotation_euler.x = 0.425
        cylinder("Rounded eave tile end", (a, y - 0.012, z + 0.011), 0.034, 0.079, clay, pi / 2)
    return obj


def village(stock):
    scene = setup("Jiangnan-inspired stone lane")
    env = "village"
    use_collection("Whitewashed lane walls and stone footings")
    lime = surface("White regional limewash", "ded8c7", 0.87, grain=((2.4, 1.5, 2.3), 81, 0.0027, 0.14))
    age(
        lime,
        "plaster",
        0.89,
        37,
        env,
        Plaster_Loss=0.79,
        Algae=0.58,
        Efflorescence=0.60,
        Substrate=pigment("a59c88"),
    )
    stone = surface("Grey jointed masonry", "878578", 0.82, grain=((1.7, 1.8, 2.1), 63, 0.0041, 0.19))
    age(stone, "stone", 0.89, 33, env, Moss=0.79, Dampness=0.76, Algae=0.68)
    mortar = surface("Old recessed lime mortar", "817d6b", 0.87)
    age(mortar, "plaster", 0.81, 36, env, Joint_Mask=0.95, Plaster_Loss=0.19, Efflorescence=0.78)
    cube("Continuous limewashed courtyard rear wall", (0, 0.85, 1.60), (5.5, 0.38, 3.24), lime, 0.014)
    cube("Side passage enclosure", (-2.65, -0.16, 1.47), (0.287, 2.67, 2.97), lime, 0.012)
    cube("Side passage foundation", (-2.60, -0.16, 0.239), (0.346, 2.67, 0.482), stone, 0.014)
    cube("Pointed underpinning", (0.18, 0.584, 0.196), (5.07, 0.17, 0.394), mortar, 0.007)
    for row in range(2):
        for idx in range(13):
            x = -2.17 + idx * 0.377 + (row % 2) * 0.12
            cube(
                "Jointed grey foundation block",
                (x, 0.465, 0.10 + row * 0.19),
                (0.357, 0.18, 0.170),
                stone,
                0.013,
            )
    shared_position(
        "Regional capillary rise datum", (-2.67, -1.55, 0), (5.44, 2.54, 3.6), lime, stone, mortar
    )

    use_collection("Timber screen and dark tiled eaves")
    timber = surface("Dark historic timber finish", "615344", 0.64, coat=0.09)
    mapped_stock(timber, stock / "wood_planks_grey", "wood_planks_grey", "2k", 0.62, (0.45, 0.79))
    calibrate_stock(timber, (.62, .59, .53))
    age(
        timber, "outdoor_wood", 0.89, 9, env, Darkened_Grain=0.84, Water_Stains=0.73,
        Touch_Wear=0.46, Sun_Bleaching=0.24, Color_Influence=0.78, Substrate=pigment("594d3f"),
    )
    dark = surface("Shadowed courtyard lattice backing", "4e4c3f", 0.81)
    for x, w in ((-1.23, 0.94), (1.36, 1.25)):
        cube("Deep timber aperture reveal", (x, 0.609, 1.44), (w, 0.14, 1.57), dark, 0.010)
        for d in (-1, 1):
            jamb = cube(
                "Rebated timber jamb",
                (x + d * (w / 2 - 0.040), 0.505, 1.44),
                (0.074, 0.146, 1.64),
                timber,
                0.009,
            )
            planar_uv(jamb, 1.25, horizontal=False)
        for z in (0.634, 1.40, 2.22):
            rail = cube("Timber screen rail", (x, 0.498, z), (w, 0.140, 0.094), timber, 0.007)
            planar_uv(rail, 1.25, along_x=True)
        for i in range(8):
            stile = cube(
                "Courtyard lattice upright",
                (x - w / 2 + 0.106 + i * (w - 0.212) / 7, 0.521, 1.824),
                (0.028, 0.056, 0.80),
                timber,
                0.002,
            )
            planar_uv(stile, 1.25, horizontal=False)
        for z in (1.54, 1.79, 2.03):
            bar = cube(
                "Courtyard lattice crosspiece", (x, 0.514, z), (w - 0.141, 0.051, 0.032), timber, 0.002
            )
            planar_uv(bar, 1.25, along_x=True)
        panel = cube("Lower timber infill", (x, 0.533, 1.014), (w - 0.171, 0.057, 0.688), timber, 0.008)
        planar_uv(panel, 1.25, horizontal=False)
    clay = surface("Dark fired roof tile", "514f45", 0.77, grain=((1.2, 2, 1.4), 62, 0.0026, 0.21))
    age(clay, "ceramic", 0.84, 37, env, Mineral_Deposits=0.67, Dampness=0.64)
    roof_slope(0.0, 0.158, 5.74, 1.23, 2.70, 0.58, clay)
    cube("Weathered ridge coping", (0, 1.43, 3.327), (5.71, 0.207, 0.105), clay, 0.029)
    for x in (-2.35, -1.52, -0.67, 0.18, 1.03, 1.88, 2.51):
        beam = cube("Timber rafter seat", (x, 0.397, 2.62), (0.117, 0.518, 0.105), timber, 0.006)
        planar_uv(beam, 1.25, along_x=True)

    use_collection("Wet stone passage and drainage")
    paving = ground_material(
        stock,
        "stone_tile_wall",
        "2k",
        "Irregular grey courtyard paving",
        "stone_pavement",
        env,
        (0, -1.14, -0.047),
        (6.03, 4.6, 0.094),
        Foot_Traffic=0.89,
        Moss=0.79,
        Dampness=0.91,
        Patch_Repairs=0.06,
        Tire_Wear=0.0,
        Oil_Stains=0.0,
        Wetness=0.89,
    )
    calibrate_stock(paving, (.61, .63, .65))
    cube("Grey stone approach step", (-1.23, 0.161, 0.077), (1.22, 0.46, 0.153), stone, 0.020)
    cube("Grey stone terrace toe", (1.36, 0.183, 0.082), (1.43, 0.44, 0.164), stone, 0.021)
    for idx in range(8):
        cube(
            "Covered side channel stone",
            (-2.19, -2.32 + idx * 0.33, 0.036),
            (0.29, 0.309, 0.071),
            stone,
            0.011,
        )

    use_collection("Fixed overcast daylight")
    scene.camera = camera("27 · Jiangnan-inspired passage", (2.44, -4.28, 2.22), (-0.18, 0.16, 1.39), 42)
    camera("28 · Timber frame and wet slabs", (-1.94, -2.09, 1.34), (-1.08, 0.47, 0.73), 52)
    area("Sky above lane", (-1.22, -1.83, 5.44), (0.22, 1.02, 0.58), 610, (0.88, 0.94, 1), 3.21, 2.72)
    area(
        "Courtyard reflected daylight",
        (2.69, -1.73, 2.37),
        (-1.24, 0.44, 1.47),
        180,
        (1, 0.94, 0.86),
        2.85,
        1.52,
    )
    scene.frame_set(4)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=("kitchen", "village"))
    parser.add_argument("stock", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--crate", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.kind == "kitchen":
        kitchen(args.stock, args.crate)
    else:
        village(args.stock)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output), compress=True)
