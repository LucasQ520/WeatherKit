"""Editable apartment bay and ground-material studies."""

import argparse
from math import pi, sin
from pathlib import Path
from random import Random
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import (age, area, camera, cube, cylinder, face_uv, set_grades, shared_position,
                   sheet, stage_shape, surface, use_collection)
from weatherkit import geometry
from weatherkit.graph import pigment


def setup(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = name
    scene.render.engine = "CYCLES"
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 2048, 1320
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Neutral sky")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes["Background"].inputs
    sky["Color"].default_value = (.64, .73, .84, 1)
    sky["Strength"].default_value = .28
    set_grades(scene)
    return scene


def apartment(art):
    scene = setup("Vacated caretaker apartment")
    use_collection("Masonry and painted plaster")
    plaster = surface("Apartment lime plaster", "d3c9b0", .82,
                      grain=((2.4, 1, 2.3), 58, .0032, .13))
    age(plaster, "plaster", .93, 64, "tropical", Plaster_Loss=1, Dampness=.84, Cracks=.47,
        Efflorescence=.69, Substrate=pigment("997a61"))
    lower = surface("Sage-painted plaster dado", "898e78", .67,
                    grain=((2.0, 1, 2), 59, .0028, .12))
    age(lower, "plaster", .93, 64, "tropical", Plaster_Loss=.94, Dirt=.82, Algae=.65,
        Substrate=pigment("a89478"))
    concrete = surface("Cast concrete sill and threshold", "a9a69b", .82,
                       grain=((2.0, 2.1, 1), 49, .003, .18))
    age(concrete, "concrete", .81, 4, "rain", Dirt=.70, Efflorescence=.61)
    use_collection("Window and room shell")
    # The back wall leaves full-depth openings for the timber door and daylight.
    for x1, x2, lo, hi, label in (
        (-2.6, -2.07, 0, 3.2, "Left pier"), (-2.07, -1.11, 2.10, 3.2, "Door head"),
        (-1.11, .73, 0, 3.2, "Center pier"), (.73, 2.13, 0, .95, "Window apron"),
        (.73, 2.13, 2.46, 3.2, "Window head"), (2.13, 2.55, 0, 3.2, "Right pier"),
    ):
        for bottom, top, mat in ((lo, min(1.18, hi), lower), (max(lo, 1.18), hi, plaster)):
            if top > bottom:
                cube(label, ((x1+x2)/2, 1.86, (bottom+top)/2), (x2-x1, .28, top-bottom), mat, .007)
    for x in (-2.64, 2.66):
        cube("Side wall / dado", (x, -.75, .59), (.21, 5.50, 1.18), lower, .008)
        cube("Side wall / upper plaster", (x, -.75, 2.19), (.21, 5.50, 2.02), plaster, .008)
    shared_position("Apartment moisture datum", (-2.65, -3.5, -.12), (5.3, 5.5, 3.35), plaster, lower)
    ceiling = surface("Ceiling limewash", "cfcabd", .91)
    cube("Ceiling", (0, -.54, 3.25), (5.38, 5.4, .12), ceiling, .012)
    cube("Window sill", (1.43, 1.63, .929), (1.66, .43, .081), concrete, .015)
    cube("Door threshold", (-1.59, 1.65, .039), (1.05, .39, .078), concrete, .013)

    use_collection("Timber joinery and radiators")
    door = surface("Old petrol-green door enamel", "536d63", .48, coat=.17,
                   grain=((4, 2, .25), 31, .0022, .085))
    age(door, "painted_wood", .98, 18, "interior", Chipped_Paint=1, Contact_Strength=.95,
        Touch_Wear=.88, Water_Stains=.70, Substrate=pigment("a17952"))
    frame = surface("Uneven cream-painted trim", "c2b58e", .61, coat=.14,
                    grain=((4.4, 2.7, .31), 28, .0023, .12))
    age(frame, "painted_wood", .89, 47, "rain", Chipped_Paint=.92, Contact_Strength=.18)
    cube("Closed timber door leaf", (-1.59, 1.77, 1.07), (.892, .067, 2.03), door, .012)
    for x in (-2.095, -1.085):
        cube("Service door casing", (x, 1.70, 1.07), (.085, .095, 2.16), frame, .007)
    cube("Door casing head", (-1.59, 1.70, 2.147), (1.095, .095, .081), frame, .007)
    for z, h in ((.58, .70), (1.55, .73)):
        cube("Door recessed panel rail", (-1.59, 1.726, z), (.682, .022, h), door, .012)
    brass = surface("Old unlacquered brass", "a48249", .39, .88, .07)
    age(brass, "copper", .80, 10, "interior", Patina=.74, Scratches=.66)
    cube("Door handle backplate", (-1.242, 1.719, 1.073), (.052, .015, .142), brass, .010)
    cylinder("Door knob", (-1.244, 1.682, 1.105), .025, .066, brass, pi/2)
    for x in (.76, 1.43, 2.10):
        cube("Window box sash / stile", (x, 1.82, 1.71), (.061, .114, 1.50), frame, .006)
    for z in (.976, 1.65, 2.42):
        cube("Window box sash / rail", (1.43, 1.82, z), (1.39, .113, .055), frame, .006)
    glass = surface("Old utility glazing", "edf1e5", .063)
    glass.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = .98
    age(glass, "glass", .59, 81, "rain", Mineral_Deposits=.24, Dampness=.10)
    for x in (1.096, 1.764):
        for z, depth in ((1.312, .63), (2.04, .73)):
            cube("Individual window pane", (x, 1.875, z), (.61, .005, depth), glass, .0011)
    radiator = surface("Iron radiator over ivory enamel", "c4bca6", .54, coat=.1)
    age(radiator, "painted_metal", .86, 9, "rain", Chipped_Paint=.85, Rust=.83, Patina=0)
    steel = surface("Dark supply fittings", "6a655c", .46, .83)
    age(steel, "steel", .78, 31, "rain", Rust=.93)
    for idx in range(10):
        x = 1.03 + .089 * idx
        for y in (1.47, 1.54):
            cylinder("Rounded cast radiator tube", (x, y, .476), .042, .49, radiator)
        for z in (.242, .711):
            cube("Cast radiator section cap", (x, 1.50, z), (.078, .154, .076), radiator, .021)
    cylinder("Radiator supply", (.90, 1.54, .194), .021, .388, steel)
    cylinder("Radiator connector", (.940, 1.54, .351), .028, .09, brass)
    cylinder("Radiator return", (1.94, 1.54, .17), .019, .34, steel)

    use_collection("Stone and worn floor")
    floor = surface("Old terracotta and cement floor", "8e7b61", .76,
                    grain=((1.2, 1.3, .45), 79, .0023, .25))
    age(floor, "interior_floor", .98, 18, "interior", Foot_Traffic=.94, Oil_Stains=.31,
        Patch_Repairs=.30, Paving_Joints=0, Chipped_Edges=.79)
    grout = surface("Dark compacted floor joints", "706856", .93)
    age(grout, "interior_floor", .94, 29, "interior", Dirt_Accumulation=.87, Joint_Mask=.88, Oil_Stains=0)
    cube("Bedded floor substrate", (0, -.82, -.048), (5.27, 5.55, .08), grout, .006)
    rng = Random(28)
    for row in range(12):
        for col in range(12):
            x, y = -2.425 + col * .442, -3.27 + row * .462
            floor_tile = cube("Laid cement tile", (x, y, -.007 + rng.uniform(-.002, .002)),
                              (.435, .455, .026), floor, .004)
            floor_tile.rotation_euler.z = rng.uniform(-.0035, .0035)
    shared_position("Floor traffic datum", (-2.64, -3.5, -.09), (5.3, 5.5, .12), floor, grout)
    court = surface("Courtyard stone", "868276", .83,
                    grain=((2, 1, 2.7), 31, .0040, .24))
    age(court, "stone", .89, 78, "rain", Moss=.63, Efflorescence=.58)
    blank = surface("Coursed stone mortar", "706c5e", .91)
    age(blank, "stone", .81, 78, "rain", Moss=.64, Dirt=.92)
    cube("Courtyard retaining wall", (1.37, 4.15, 1.38), (4.5, .24, 2.8), blank, .012)
    for row in range(8):
        for col in range(9):
            x = -1.07 + .53 * (col + .5 * (row % 2))
            cube("Exterior limestone course", (x, 3.995, .165 + .329 * row),
                 (.518, .14, .316), court, .019)

    use_collection("Paper, storage and contact wear")
    wood = surface("Interior drawer shellac", "845f43", .45, coat=.30,
                   grain=((3.9, 5.0, .24), 37, .0021, .21))
    age(wood, "interior_wood", .94, 34, "interior", Varnish_Failure=.99, Scratches=.86,
        Contact_Center=(.5, .02, .67), Contact_Strength=.99)
    cabinet_x, cabinet_y = -.22, 1.24
    cube("Drawer cabinet low carcass", (cabinet_x, cabinet_y, .47), (1.14, .58, .73), wood, .011)
    cube("Cabinet shellac work surface", (cabinet_x, cabinet_y, .858), (1.21, .63, .053), wood, .014)
    for index, z in enumerate((.276, .477, .682)):
        cube("Drawer front with shadow gap", (cabinet_x, cabinet_y-.302, z), (1.085, .035, .188), wood, .008)
        for x in (-.48, .04):
            cylinder("Drawer pull", (x, cabinet_y - .341, z), .018, .039, brass, pi/2)
    for x in (-.696, .25):
        for y in (1.01, 1.47):
            cube("Cabinet wooden foot", (x, y, .077), (.091, .091, .146), wood, .007)
    carton = surface("Moving carton kraft board", "af8c5a", .87,
                     grain=((3.8, 3.1, .25), 37, .0018, .14))
    age(carton, "cardboard", .91, 33, "interior", Edge_Darkening=.95, Water_Damage=.97,
        Board_Compression=.93, Stain_Center=(.74, .07, 0), Stain_Spread=1.2)
    box = cube("Dented storage carton", (-.35, 1.17, 1.009), (.48, .41, .245), carton, .008)
    face_uv(box)
    mod = geometry.add_board_shape(box)
    box.modifiers.move(1, 0)
    stage_shape(mod, {"Compression": .62, "Denting": .81})
    tape = surface("Aged kraft tape", "947342", .41)
    age(tape, "label", .85, 23, "interior", Adhesive_Residue=.91, Edge_Darkening=.67)
    cube("Carton sealing tape", (-.43, 1.17, 1.133), (.058, .411, .002), tape, .0004)
    notice = surface("Repair docket", "ebe0c8", .73, texture=art / "notice.png")
    age(notice, "wall_notice", .90, 3, "rain", Water_Damage=.83, Fingerprints=.49,
        Foxing=.79, Attachment_Style=1, Stain_Center=(.18, .15, 0))
    sheet("Pinned repair notice", (-.69, 1.711, 1.78), (.244, .337), notice, wall=True,
          angle=-7, Curl=.61, Tear_Bottom=.52, Tear_Right=.27, Fray=.68, Seed=3)
    for x in (-.78, -.60):
        cylinder("Repair docket tack", (x, 1.704, 1.936), .0065, .004, steel, pi/2)
    textile = surface("Faded curtain linen", "958a70", .85)
    age(textile, "fabric", .84, 8, "interior", Dye_Fading=.88, Wicking=.83)
    cylinder("Curtain rail", (1.432, 1.635, 2.60), .014, 1.7, steel, pi/2)
    rail = bpy.context.object
    rail.rotation_euler = (0, pi/2, 0)
    for x in (.77, 2.10):
        sheet("Empty apartment curtain", (x, 1.653, 1.829), (.29, 1.48), textile, wall=True,
              grid=(55, 60), form=lambda u,v,x,y: (x * (1.2 - .29*v), y, .031*sin(u*7*pi)*(.72+.28*v)),
              thickness=.0011)

    use_collection("Locked daylight and inspection cameras")
    scene.camera = camera("09 · Caretaker apartment", (-1.69, -2.92, 1.83), (-.03, 1.46, 1.27), 34)
    camera("14 · Damp wall and radiator", (2.14, -.66, 1.42), (1.35, 1.54, .76), 47)
    camera("15 · Door finish and handle", (-2.13, -.84, 1.37), (-1.50, 1.72, 1.01), 52)
    area("Daylight through the sash", (1.95, 2.84, 2.68), (.40, -.58, .55),
         520, (.84, .90, 1), 1.65, 2.1)
    area("Open hall bounce", (-1.18, -2.94, 2.42), (.31, 1.49, 1.22),
         250, (1, .91, .80), 2.65, 1.9)
    scene.frame_set(4)


def ground_study():
    scene = setup("Ground profiles · pavement and floor")
    use_collection("Ground profile specimens")
    backing = surface("Neutral floor under specimens", "605c54", .91)
    cube("Continuous neutral floor", (0, 4.25, -.155), (9.4, 14.8, .12), backing, .009)
    rnd = Random(64)
    for row, pair in enumerate((
        (("asphalt", "454140"), ("concrete_pavement", "a69f8d")),
        (("brick_pavement", "a17b68"), ("stone_pavement", "8e8a78")),
        (("packed_earth", "887053"), ("interior_floor", "a29883")),
    )):
        y = row * 4.2
        use_collection(f"Ground pair {row + 1}")
        for col, (key, hue) in enumerate(pair):
            x = -.955 if col == 0 else .955
            mat = surface(key.replace("_", " ").title(), hue, .84,
                          grain=((3, 3, .22), 78, .004, .18))
            if key in {"asphalt", "concrete_pavement", "packed_earth"}:
                stock_aggregate(mat, key)
            if key in {"brick_pavement", "stone_pavement", "interior_floor"}:
                age(mat, key, .98, 28 + row * 7 + col, "rain", Paving_Joints=0)
                grout = surface(f"{key} bedding", "706655", .94)
                age(grout, key, .97, 28 + row * 7 + col, "rain", Paving_Joints=0, Joint_Mask=.81)
                cube("Milling bed", (x, y, -.039), (1.73, 1.58, .08), grout, .009)
                nx, ny = (7, 10) if key == "brick_pavement" else (5, 7)
                w, h = 1.715 / nx, 1.565 / ny
                for j in range(ny):
                    for i in range(-1, nx):
                        off = .5 * (j % 2) if key != "interior_floor" else 0
                        a, b = max(0, (i + off) * w), min(1.715, (i + off + 1) * w - .007)
                        if b-a < .05:
                            continue
                        stone = cube("Laid paving unit", (x-.8575+(a+b)/2, y-.7825+(j+.5)*h,
                                     .023+rnd.uniform(-.004,.004)), (b-a, h-.007, .048), mat, .005)
                        stone.rotation_euler.z = rnd.uniform(-.010, .010)
                shared_position(f"{key} traffic and moisture datum", (x-.865, y-.789, -.08),
                                (1.73,1.58,.18), mat, grout)
            else:
                age(mat, key, .98, 28 + row*7 + col, "rain")
                cube("Ground specimen", (x,y,-.012), (1.73,1.58,.10), mat, .011)
            border = surface(f"{key} margin curb", "9c9382", .85)
            age(border, "stone", .68, 12, "rain", Moss=.62, Dampness=.72)
            cube("Low stone curb", (x,y+.782,.033), (1.74,.066,.084), border, .009)
        camera(f"{10+row:02} · Ground profiles", (0, y-2.51, 2.88), (0, y, .018), 36)
        area(f"Fixed inspection light {row+1}", (-2.5,y-1.7,3.15), (.1,y,0), 200, (1,.95,.87), 2.1, 1.65)
    scene.camera = bpy.data.objects["10 · Ground profiles"]
    scene.frame_set(4)


def stock_aggregate(mat, key):
    tree = mat.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    generated = next(n.outputs["Generated"] for n in tree.nodes if n.type == "TEX_COORD")
    grains = tree.nodes.new("ShaderNodeTexVoronoi")
    grains.location = (-585, -430)
    grains.inputs["Scale"].default_value = 112 if key == "asphalt" else 158
    tree.links.new(generated, grains.inputs["Vector"])
    spots = tree.nodes.new("ShaderNodeValToRGB")
    spots.location = (-340, -390)
    spots.color_ramp.elements[0].position = .08
    spots.color_ramp.elements[0].color = (.65, .65, .65, 1)
    spots.color_ramp.elements[1].position = .31
    spots.color_ramp.elements[1].color = (0, 0, 0, 1)
    tree.links.new(grains.outputs["Distance"], spots.inputs[0])
    aggregate = tree.nodes.new("ShaderNodeMixRGB")
    aggregate.label = "Visible stock aggregate"
    aggregate.location = (-132, 270)
    tree.links.new(spots.outputs["Color"], aggregate.inputs[0])
    color = bsdf.inputs["Base Color"]
    tree.links.new(color.links[0].from_socket, aggregate.inputs[1])
    aggregate.inputs[2].default_value = pigment({
        "asphalt": "77726a", "concrete_pavement": "81796c", "packed_earth": "78654d",
    }[key])
    tree.links.new(aggregate.outputs[0], color)


def wood_study():
    scene = setup("Wood profiles · painted, raw, exterior and interior")
    use_collection("Four wood finishes")
    neutral = surface("Workshop backdrop", "77766a", .88)
    fastener = surface("Old fastener", "5d5d58", .41, .76)
    cube("Studio support", (0, 0, -.053), (7, 4, .1), neutral, .009)
    cube("Studio backing", (0, .36, 1.40), (7, .16, 3.0), neutral, .008)
    rnd = Random(15)
    stock = (
        ("painted_wood", "55766e", .56, .12),
        ("natural_wood", "af8a5e", .74, .0),
        ("outdoor_wood", "9b7b55", .77, .05),
        ("interior_wood", "8b6246", .45, .30),
    )
    for index, (key, hue, rough, coat) in enumerate(stock):
        x = -.915 + index * .61
        wood = surface(key.replace("_", " ").title(), hue, rough, coat=coat,
                       grain=((4.5, 2.8, .31), 41, .0025, .24))
        ages = {"Chipped_Paint": 1, "Contact_Strength": .94} if index == 0 else {}
        if key == "outdoor_wood":
            ages.update(Water_Stains=.91, Cracks=.76, Darkened_Grain=.79)
        age(wood, key, .98, index+36, "rain" if index < 3 else "interior", **ages)
        for plank in range(3):
            offset = (plank-1) * .165
            part = cube("Wood finish specimen", (x+offset, 0, .63+rnd.uniform(-.005,.005)),
                        (.160, .056, 1.21-rnd.uniform(0,.025)), wood, .007)
            part.rotation_euler.y = rnd.uniform(-.003,.003)
        if index in {0, 3}:
            cube("Handle escutcheon", (x+.154,-.036,.652), (.043,.016,.104), fastener, .008)
            cylinder("Contact finish test handle", (x+.153,-.065,.656), .020, .059, fastener, pi/2)
        shared_position(f"{key} placement datum", (x-.247,-.032,.02), (.495,.066,1.22), wood)
    use_collection("Locked camera and lighting")
    scene.camera = camera("17 · Four wood finishes", (.26,-3.42,1.34), (0,.03,.60), 44)
    area("Grazing key", (-1.9,-1.7,1.89), (0,.04,.64), 185, (1,.95,.88), 1.3, 1.9)
    area("Reflection fill", (2.20,-1.3,2.38), (0,.04,.63), 71, (.87,.93,1), 1.26, 1.45)
    scene.frame_set(4)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=("apartment", "ground", "wood"))
    parser.add_argument("art", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.kind == "apartment":
        apartment(args.art)
    elif args.kind == "ground":
        ground_study()
    else:
        wood_study()
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output), compress=True)
