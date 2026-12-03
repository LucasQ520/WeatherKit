"""Fixed environment comparison bay and small location studies."""

import argparse
from math import pi
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import age, area, camera, cube, cylinder, face_uv, sheet, shared_position, surface, use_collection
from environments import setup
from stock import joint_input, mapped_stock, planar_uv
from weatherkit import materials
from weatherkit.graph import pigment


def wood_top(name, stock, x, y, z, length, depth, profile="interior_wood", environment="interior"):
    mat = surface(name, "937353", 0.49, coat=0.20)
    mapped_stock(mat, stock / "wood_table_001", "wood_table_001", "4k", 0.62, (0.32, 0.62))
    age(
        mat,
        profile,
        0.74,
        26,
        environment,
        Grain_Angle=90,
        Contact_Center=(0.55, 0.15, 1),
        Contact_Radius=0.24,
        Contact_Strength=0.58,
    )
    for idx, off in enumerate((0.08, 0.39, 0.14, 0.69)):
        board = cube(
            "Jointed worktop board",
            (x, y + depth * ((idx + 0.5) / 4 - 0.5), z),
            (length, depth / 4 - 0.0013, 0.052),
            mat,
            0.0031,
        )
        planar_uv(board, 1.41, along_x=True, offset=(off, 0.07 * idx))
    shared_position(
        "Countertop use datum", (x - length / 2, y - depth / 2, z - 0.027), (length, depth, 0.056), mat
    )
    return mat


def workbench(stock, x, y, environment):
    wood_top("Finished walnut-toned timber", stock, x, y, 0.847, 1.43, 0.68, environment=environment)
    frame = surface("Oiled timber frame", "735a43", 0.67)
    mapped_stock(frame, stock / "wood_table_001", "wood_table_001", "4k", 0.47, (0.48, 0.74))
    age(frame, "natural_wood", 0.69, 19, environment, Water_Stains=0.64)
    for a in (-0.61, 0.61):
        for b in (-0.26, 0.26):
            leg = cube("Workbench leg", (x + a, y + b, 0.418), (0.07, 0.08, 0.824), frame, 0.004)
            planar_uv(leg, 1.15, horizontal=False)
    for b in (-0.275, 0.275):
        rail = cube("Workbench rail", (x, y + b, 0.765), (1.35, 0.056, 0.128), frame, 0.006)
        planar_uv(rail, 1.41, along_x=True)


def ground_material(
    stock, asset, resolution, name, profile, environment, center, size, joint=False, **effects
):
    mat = surface(name, "7a7568", 0.68)
    maps = mapped_stock(mat, stock / asset, asset, resolution, 0.76, None, "ao" if joint else None)
    obj = cube(name, center, size, mat, 0.004)
    planar_uv(obj, 2)
    age(mat, profile, 0.73, 31, environment, **effects)
    if joint:
        joint_input(mat, maps["ao"])
    return mat


def door(x, y, environment, color="52736e", width=0.88):
    paint = surface(
        "Original petrol-blue door finish", color, 0.50, coat=0.17, grain=((4.6, 4.1, 0.33), 59, 0.0021, 0.12)
    )
    age(
        paint,
        "painted_wood",
        0.88,
        21,
        environment,
        Chipped_Paint=0.97,
        Contact_Strength=0.88,
        Contact_Center=(0.82, 0.0, 0.51),
        Contact_Radius=0.25,
        Substrate=pigment("957c5a"),
    )
    casing = surface(
        "Old enamel over wood", "c3baa4", 0.66, coat=0.11, grain=((6.1, 4.1, 0.34), 45, 0.0018, 0.12)
    )
    age(casing, "painted_wood", 0.75, 22, environment, Chipped_Paint=0.66, Contact_Strength=0.12)
    cube("Door leaf", (x, y, 1.082), (width, 0.081, 2.10), paint, 0.012)
    for dx in (-width / 2 - 0.047, width / 2 + 0.047):
        cube("Door jamb", (x + dx, y - 0.016, 1.095), (0.080, 0.143, 2.19), casing, 0.008)
    cube("Door header", (x, y - 0.017, 2.184), (width + 0.173, 0.142, 0.081), casing, 0.008)
    for h in (0.57, 1.60):
        cube("Raised wood panel", (x, y - 0.050, h), (width * 0.79, 0.030, 0.65), paint, 0.011)
    brass = surface("Cast brass fitting", "91774e", 0.43, 0.87)
    age(brass, "copper", 0.71, 22, environment)
    a = x + width * 0.34
    cube("Handle backplate", (a, y - 0.066, 1.085), (0.052, 0.018, 0.139), brass, 0.009)
    cylinder("Door knob", (a, y - 0.099, 1.114), 0.025, 0.062, brass, pi / 2)


def pipes_and_cabinet(x, y, environment):
    cabinet = surface("Grey-green painted steel", "747d71", 0.48, coat=0.23)
    age(cabinet, "painted_metal", 0.90, 18, environment, Chipped_Paint=0.95, Rust=0.95, Contact_Strength=0.72)
    cube("Electrical cabinet enclosure", (x, y + 0.12, 1.67), (0.47, 0.29, 0.63), cabinet, 0.016)
    cube("Cabinet front with drip edge", (x, y - 0.025, 1.67), (0.455, 0.051, 0.603), cabinet, 0.011)
    copper = surface("Uncoated copper pipe", "ba8057", 0.34, 0.89, 0.04)
    steel = surface("Uncoated steel pipe", "8c8d83", 0.38, 0.83)
    age(copper, "copper", 0.88, 22, environment, Patina=0.90)
    age(steel, "steel", 0.89, 25, environment, Rust=0.93)
    for a, mat in ((x - 0.42, copper), (x + 0.43, steel)):
        cylinder("Exposed service riser", (a, y, 0.99), 0.025, 1.93, mat)
        for z in (0.48, 1.02, 1.83):
            cylinder("Pipe collar", (a, y, z), 0.035, 0.061, mat)
    cylinder("Cabinet quarter turn latch", (x + 0.151, y - 0.064, 1.685), 0.017, 0.020, steel, pi / 2)


def carton(x, y, z, environment):
    kraft = surface("Double wall kraft carton", "b08d5f", 0.86, grain=((4.7, 4.4, 0.28), 56, 0.0018, 0.21))
    age(
        kraft,
        "cardboard",
        0.86,
        40,
        environment,
        Water_Damage=0.82,
        Edge_Darkening=0.79,
        Stain_Center=(0.67, 0.08, 0),
        Board_Compression=0.48,
    )
    box = cube("Kraft paperboard shipping carton", (x, y, z + 0.133), (0.47, 0.32, 0.267), kraft, 0.010)
    face_uv(box)
    tape = surface("Sealing tape", "aa824e", 0.49)
    age(tape, "label", 0.76, 16, environment, Adhesive_Residue=0.81, Water_Damage=0.20, Ink_Fading=0)
    cube("Overlapping carton flap tape", (x - 0.02, y, z + 0.268), (0.059, 0.32, 0.0024), tape, 0.0005)
    sheet(
        "Front tape strip",
        (x - 0.02, y - 0.1605, z + 0.219),
        (0.059, 0.097),
        tape,
        wall=True,
        grid=(2, 2),
        thickness=0.0001,
    )


def tiles(x1, x2, y, zlo, zhi, environment):
    glaze = surface(
        "Glazed ivory utility tiles", "d4c7a4", 0.31, coat=0.28, grain=((1.2, 1.1, 1.1), 110, 0.0007, 0.13)
    )
    age(glaze, "ceramic", 0.83, 8, environment, Mineral_Deposits=0.57, Scratches=0.49)
    grout = surface("Matte sanded grout", "8c8778", 0.86)
    age(grout, "plaster", 0.84, 25, environment, Joint_Mask=0.79, Plaster_Loss=0.17, Efflorescence=0.45)
    cube(
        "Tile backing / recessed grout",
        ((x1 + x2) / 2, y + 0.021, (zlo + zhi) / 2),
        (x2 - x1, 0.074, zhi - zlo),
        grout,
        0.005,
    )
    nx = max(1, round((x2 - x1) / 0.175))
    nz = max(1, round((zhi - zlo) / 0.161))
    dx, dz = (x2 - x1) / nx, (zhi - zlo) / nz
    for row in range(nz):
        for col in range(nx):
            cube(
                "Individual glazed wall tile",
                (x1 + dx * (col + 0.5), y - 0.023, zlo + (row + 0.5) * dz),
                (dx - 0.004, 0.027, dz - 0.004),
                glaze,
                0.0039,
            )
    shared_position(
        "Glaze and seam exposure reference", (x1, y - 0.04, 0), (x2 - x1, 0.12, 2.42), glaze, grout
    )


def comparison(art, stock):
    scene = setup("WeatherKit environmental comparison")
    scene.timeline_markers.clear()
    scene.frame_end = 1
    use_collection("Fixed workshop threshold")
    plaster = surface("Cream limewashed wall", "dbd3bc", 0.81, grain=((2.3, 1.2, 2), 69, 0.0024, 0.13))
    age(plaster, "plaster", 0.80, 32, "everyday", Plaster_Loss=0.63, Cracks=0.48)
    cube("Plastered workshop backdrop", (0, 0.67, 1.69), (8.3, 0.26, 3.38), plaster, 0.008)
    brick = surface("Red fired brick and mortar", "966c59", 0.82)
    bm = mapped_stock(brick, stock / "red_brick", "red_brick", "4k", 0.70, None, "ao")
    brick_obj = cube("Brickwork sample bay", (-1.78, 0.475, 1.60), (1.58, 0.15, 2.21), brick, 0.006)
    planar_uv(brick_obj, 2, horizontal=False)
    age(brick, "brick", 0.80, 21, "everyday", Dirt=0.61, Moss=0.40)
    joint_input(brick, bm["ao"])
    lime = surface("Dressed limestone plinth", "a19e89", 0.78, grain=((2, 2, 1), 75, 0.0025, 0.23))
    age(lime, "stone", 0.83, 44, "everyday")
    cube("Limestone brick bay coping", (-1.78, 0.402, 0.412), (1.65, 0.16, 0.20), lime, 0.011)
    shared_position(
        "Continuous wall exposure datum", (-2.84, 0.24, 0), (5.68, 0.56, 3.0), brick, plaster, lime
    )
    door(-0.396, 0.46, "everyday")
    tiles(0.92, 2.47, 0.46, 0.49, 1.121, "everyday")
    pipes_and_cabinet(1.81, 0.384, "everyday")
    poster = surface("North Head original printed stock", "eee5cd", 0.66, texture=art / "poster.png")
    age(poster, "poster", 0.75, 32, "everyday", Ink_Fading=0.42, Stain_Center=(0.34, 0.13, 0))
    sheet("Pinned comparison poster", (0.59, 0.527, 1.71), (0.452, 0.637), poster, wall=True, angle=2)

    use_collection("Wood, paperboard and paving")
    workbench(stock, -1.64, -0.437, "everyday")
    carton(-1.92, -0.389, 0.873, "everyday")
    ground_material(
        stock,
        "square_floor",
        "4k",
        "Dark stone pavers",
        "stone_pavement",
        "everyday",
        (-1.46, -1.39, -0.047),
        (2.95, 4.23, 0.092),
        joint=True,
        Paving_Joints=0,
        Foot_Traffic=0.91,
        Patch_Repairs=0.15,
    )
    ground_material(
        stock,
        "clean_asphalt",
        "2k",
        "Asphalt patch and aggregate",
        "asphalt",
        "everyday",
        (1.435, -1.39, -0.048),
        (2.86, 4.23, 0.092),
        Patch_Repairs=0.49,
        Cracks=0.70,
    )
    cube("Stone edge between paving types", (0.006, -1.39, 0.016), (0.064, 4.23, 0.054), lime, 0.009)
    use_collection("Locked neutral light and cameras")
    scene.camera = camera("20 · Environment comparison", (1.52, -6.46, 2.63), (0, -0.13, 1.26), 45)
    camera("23 · Coatings, fittings and glazed joints", (2.25, -3.18, 1.68), (1.32, 0.33, 1.27), 52)
    camera("24 · Brick face and mortar", (-2.21, -2.11, 1.64), (-1.75, 0.37, 1.45), 66)
    area("Large neutral window", (-2.51, -2.55, 3.78), (0, 0.05, 1.06), 465, (1, 0.974, 0.94), 2.56, 2.13)
    area("Neutral right fill", (3.25, -2.86, 2.52), (0.41, 0.05, 1.10), 165, (0.91, 0.95, 1), 2.44, 1.8)
    area("Soft front-facing reflection", (1.39, -0.22, 2.78), (1.40, -1.69, 0.04), 105, (1, 1, 1), 1.55, 1.34)
    for mat in bpy.data.materials:
        if mat.node_tree and (layer := materials.weather_node(mat)):
            mat.node_tree.animation_data_clear()
            layer.inputs["On"].default_value = 1
            layer.inputs["Age"].default_value = 0.70
            layer.inputs["Intensity"].default_value = 1
    scene.frame_set(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("art", type=Path)
    parser.add_argument("stock", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    comparison(args.art, args.stock)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output), compress=True)
