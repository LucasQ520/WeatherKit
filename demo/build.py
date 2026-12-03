"""Build the editable WeatherKit demonstration with Blender's background interpreter."""

import argparse
from math import cos, pi, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from weatherkit import geometry, materials
from weatherkit.graph import pigment


GRADES = ("Original", "Light", "Moderate", "Heavy", "Extreme")


def set_grades(scene):
    scene.frame_end = len(GRADES)
    scene["wk_grade_demo"] = True
    for index, name in enumerate(GRADES, 1):
        scene.timeline_markers.new(name, frame=index)


def use_collection(name):
    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    bpy.context.view_layer.active_layer_collection = (
        bpy.context.view_layer.layer_collection.children[name]
    )
    return collection


def surface(name, color, roughness=.7, metallic=0, coat=0, texture=None, grain=None):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = pigment(color)
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = .29
    if texture:
        image = tree.nodes.new("ShaderNodeTexImage")
        image.location = (-780, 320)
        image.image = bpy.data.images.load(str(texture), check_existing=True)
        tree.links.new(image.outputs["Color"], bsdf.inputs["Base Color"])
        if texture.stem == "label":
            tree.links.new(image.outputs["Alpha"], bsdf.inputs["Alpha"])
            mat.surface_render_method = "DITHERED"
    if grain:
        vector, frequency, distance, contrast = grain
        coord = tree.nodes.new("ShaderNodeTexCoord")
        mult = tree.nodes.new("ShaderNodeVectorMath")
        mult.operation = "MULTIPLY"
        mult.inputs[1].default_value = vector
        tree.links.new(coord.outputs["Generated"], mult.inputs[0])
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = frequency
        noise.inputs["Detail"].default_value = 2.4
        tree.links.new(mult.outputs[0], noise.inputs["Vector"])
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .26
        bump.inputs["Distance"].default_value = distance
        tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        if contrast and not texture:
            tone = tree.nodes.new("ShaderNodeMixRGB")
            tone.blend_type = "MULTIPLY"
            tone.inputs[0].default_value = contrast
            tone.inputs[1].default_value = mat.diffuse_color
            tree.links.new(noise.outputs["Fac"], tone.inputs[2])
            tree.links.new(tone.outputs[0], bsdf.inputs["Base Color"])
            tone.location = (-250, 240)
        coord.location, mult.location = (-1000, -80), (-790, -80)
        noise.location, bump.location = (-600, -80), (-250, -100)
    return mat


def age(material, preset, age_value, seed=0, env="interior", **effects):
    layer = materials.install(material, preset, env)
    layer.inputs["Age"].default_value = age_value
    layer.inputs["Seed"].default_value = seed
    for name, value in effects.items():
        layer.inputs[name.replace("_", " ")].default_value = value
    amount = layer.inputs["On"]
    for frame, level in enumerate((0.0, .25, .59, .87, 1.0), 1):
        for socket, value in ((amount, float(frame > 1)), (layer.inputs["Age"], level * (.72 + age_value * .27)),
                              (layer.inputs["Intensity"], 1.18 if frame == 5 else 1.0)):
            socket.default_value = value
            socket.keyframe_insert("default_value", frame=frame)
    return layer


def cube(name, location, dimensions, material, bevel=.004):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel:
        mod = obj.modifiers.new("Rounded edges", "BEVEL")
        mod.width, mod.segments = bevel, 3
        mod.harden_normals = True
    return obj


def face_uv(obj):
    mesh = obj.data
    uv = mesh.uv_layers.active or mesh.uv_layers.new()
    dims = tuple(obj.dimensions)
    for poly in mesh.polygons:
        face_axis = max(range(3), key=lambda axis: abs(poly.normal[axis]))
        a, b = ((1, 2), (0, 2), (0, 1))[face_axis]
        for index in poly.loop_indices:
            co = mesh.vertices[mesh.loops[index].vertex_index].co
            uv.data[index].uv = (co[a] / dims[a] + .5, co[b] / dims[b] + .5)


def shared_position(name, origin, span, *mats):
    reference = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(reference)
    reference.location = origin
    reference.scale = span
    reference.empty_display_size = .10
    reference.hide_set(True)
    for mat in mats:
        tree = mat.node_tree
        coord = next(n for n in tree.nodes if n.get(materials.ROLE) == "coordinates")
        coord.object = reference
        tree.links.new(coord.outputs["Object"], materials.weather_node(mat).inputs["Coordinates"])


def stage_shape(mod, values):
    identifiers = geometry.identifiers(mod, values)
    for frame, factor in enumerate((0.0, .16, .41, .69, 1.0), 1):
        for name, value in values.items():
            identifier = identifiers[name]
            geometry.set_input(mod, identifier, float(value * factor))
            owner, prop = geometry.input_property(mod, identifier)
            owner.keyframe_insert(prop, frame=frame)


def cylinder(name, location, radius, depth, material, tilt=0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=radius, depth=depth,
                                       location=location, rotation=(tilt, 0, 0))
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    bevel = obj.modifiers.new("Rounded rim", "BEVEL")
    bevel.width, bevel.segments = min(depth / 5, radius / 7), 3
    return obj


def sheet(name, center, dimensions, mat, grid=(30, 36), wall=False, angle=0,
          thickness=.00035, form=None, **shape):
    w, h = dimensions
    nx, ny = grid
    verts, faces = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            x, y, z = (u - .5) * w, (v - .5) * h, 0
            verts.append(form(u, v, x, y) if form else (x, y, z))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="Print UV")
    for loop in mesh.loops:
        j, i = divmod(loop.vertex_index, nx + 1)
        uv.data[loop.index].uv = (i / nx, j / ny)
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = center
    obj.rotation_euler = (pi / 2 if wall else 0, 0, 0)
    obj.rotation_euler.rotate_axis("Z", radians(angle))
    obj.data.materials.append(mat)
    if shape:
        mod = geometry.add_geometry(obj)
        keys = geometry.identifiers(mod)
        geometry.set_input(mod, keys["Subdivisions"], 2 if any(k.startswith("Tear") or k == "Torn_Edge" for k in shape) else 1)
        geometry.set_input(mod, keys["Seed"], shape.get("Seed", 0))
        levels = {name: shape.get(name.replace(" ", "_"), 0)
                  for name in (*geometry.EFFECTS, *geometry.TEAR_SIDES, "Fray")}
        stage_shape(mod, levels)
    if thickness:
        solid = obj.modifiers.new("Sheet thickness", "SOLIDIFY")
        solid.thickness, solid.offset = thickness, -.65
    return obj


def orient(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def camera(name, location, target, lens):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    orient(obj, target)
    return obj


def area(name, location, target, power, color, size, size_y):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.energy, data.color = power, color
    data.size, data.size_y = size, size_y
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    orient(obj, target)


def studio(art, stocks=None):
    scene = bpy.context.scene
    scene.name = "North Head · Archive Bench"
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1800, 1152
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -.12
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes["Background"]
    sky.inputs["Color"].default_value = (.63, .71, .83, 1)
    sky.inputs["Strength"].default_value = .20
    set_grades(scene)

    use_collection("Bench and wall")
    lime = surface("Lime plaster", "b8b6a9", .84, grain=((3, 1, 2.3), 62, .004, .12))
    bench = surface("Old walnut worktop" if stocks else "Oiled ash worktop", "9a8061", .57,
                    grain=None if stocks else ((.32, 10, 3), 17, .004, .24))
    base = surface("Bench edge · stained ash", "6a5643", .58,
                   grain=((.30, 4, 7), 22, .004, .18))
    cube("Plastered wall", (0, .63, 1.56), (7.60, .19, 3.15), lime, .009)
    if stocks:
        from demo.stock import joint_input, mapped_stock, planar_uv

        mapped_stock(bench, stocks / "wood_table_001", "wood_table_001", "4k",
                     normal_strength=.62, roughness_range=(.30,.64))
        bench.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = .23
        bench.node_tree.nodes["Principled BSDF"].inputs["Coat Roughness"].default_value = .28
        age(bench, "interior_wood", .57, 11, Grain_Angle=90, Varnish_Failure=.47,
            Contact_Strength=.59, Contact_Center=(.57,.16,1), Contact_Radius=.24,
            Scratches=.49, Water_Stains=.27, Darkened_Grain=.48)
        for idx, offset in enumerate((.11,.44,.03,.71,.28)):
            plank = cube(f"Jointed worktop board {idx+1}", (0, -.644+idx*.257, .789),
                         (3.06, .2557, .078), bench, .0028)
            planar_uv(plank, 1.41, along_x=True, offset=(offset,.08*idx))
        shared_position("Worktop use and grain datum", (-1.53,-.774,.743), (3.06,1.289,.087), bench)
    else:
        cube("Ash tabletop", (0, -.13, .789), (3.06, 1.29, .078), bench, .012)
    cube("Front apron", (0, -.72, .699), (3.04, .063, .105), base, .008)
    for x in (-1.39, 1.39):
        cube("Bench leg", (x, -.67, .346), (.075, .085, .70), base, .006)
    floor = surface("Sealed square stone floor" if stocks else "Sealed concrete floor", "73746a", .86,
                    grain=None if stocks else ((2, 4, 1), 64, .003, .12))
    floor_obj = cube("Workshop floor", (0, -2.50, -.035), (9, 8, .07), floor, .002)
    if stocks:
        maps = mapped_stock(floor, stocks / "square_floor", "square_floor", "4k", .76, (.33,.75), "ao")
        planar_uv(floor_obj, 2)
        age(floor, "interior_floor", .72, 18, Paving_Joints=0, Cracks=.17, Patch_Repairs=0,
            Foot_Traffic=.76, Oil_Stains=.14, Dampness=.35, Joint_Growth=.06)
        joint_input(floor, maps["ao"])
        shared_position("Room perimeter and foot traffic datum", (-1.83,-1.92,-.06), (3.66,2.46,.08), floor)
    pin = surface("Blackened tack", "595b52", .44, .64)
    brass = surface("Brass tack", "a67f44", .42, .68)

    use_collection("Notice wall")
    wall_y = .531

    def print_material(name, image, key, value, seed, roughness=.7, coat=0, **effects):
        mat = surface(name, "ede5d5", roughness, coat=coat, texture=art / f"{image}.png")
        age(mat, key, value, seed, **effects)
        return mat

    under = print_material("Older harbour poster", "underposter", "poster", .70, 8,
                           Peel_Scuff=.58, Yellowing=.59)
    sheet("Older poster / uncovered border", (.10, wall_y - .002, 1.53), (.53, .75), under,
          wall=True, angle=-8, Peel=.23, Curl=.08, Wrinkles=.14, Seed=4)
    poster = print_material("North Head poster", "poster", "poster", .79, 42, .66, .04,
                             Water_Damage=.68, Edge_Darkening=.57, Ink_Fading=.32,
                             Fold_Marks=.29, Stain_Center=(.55, .06, 0))
    sheet("North Head poster / layered top sheet", (-.13, wall_y - .004, 1.57), (.60, .84),
          poster, wall=True, angle=2, Peel=.51, Curl=.37, Wrinkles=.24,
          Torn_Edge=.81, Tear_Left=.29, Tear_Top=.17, Tear_Right=.12, Fray=.72, Seed=7)
    notice = print_material("Harbour office notice", "notice", "wall_notice", .75, 14,
                            Water_Damage=.64, Foxing=.63, Ink_Bleeding=.44,
                            Stain_Center=(.17, .13, 0), Fold_Position=.58)
    sheet("Public notice", (.69, wall_y - .003, 1.70), (.37, .49), notice,
          wall=True, angle=-6, Curl=.30, Wrinkles=.17, Seed=4)
    cylinder("Notice tack", (.674, wall_y - .0062, 1.916), .008, .005, pin, pi / 2)
    photo = print_material("Glossy colour print", "photo", "photo", .73, 2, .31, .21,
                           Ink_Fading=.26, Peel_Scuff=.61, Water_Damage=.40,
                           Substrate=pigment("e2d0b0"))
    # Keep photo hues recognizable while allowing emulsion loss around the perimeter.
    sheet("Lighthouse reference photograph", (.66, wall_y - .004, 1.245), (.37, .272), photo,
          wall=True, angle=5, Curl=.16, Seed=12, thickness=.0009)
    for x in (.50, .815):
        cylinder("Photo mounting tack", (x, wall_y - .009, 1.37 if x > .6 else 1.345),
                 .006, .004, brass, pi / 2)
    for index, (x, z, angle) in enumerate(((-.87, 1.83, 7), (-1.09, 1.59, -9), (-.77, 1.50, 4))):
        note = print_material(f"Sticky note {index + 1}", f"note{index}", "sticky_note", .57, 6 + index,
                              Adhesive_Residue=.65, Edge_Darkening=.48)
        sheet(f"Sticky note / {index + 1}", (x, wall_y - .003, z), (.18, .18), note,
              wall=True, angle=angle, Curl=.55 - index * .12, Wrinkles=.09, Seed=index)

    use_collection("Paper and board on bench")
    top = .828
    news = print_material("Harbour Ledger newsprint", "newspaper", "newspaper", .90, 32,
                          Fold_Marks=.85, Fold_Position=.53, Foxing=.68, Water_Damage=.55,
                          Stain_Center=(.16, .25, 0))
    news_back = surface("Blank newsprint underpages", "ded8c6", .87)
    age(news_back, "newspaper", .78, 18, Fold_Marks=.64)
    for index in range(3):
        sheet(f"Newspaper inner leaf {index + 1}", (-.73 + index * .012, -.42, top + .007 + .003 * index),
              (.53, .66), news_back, angle=8 + index, Curl=.08, Torn_Edge=.17 * index, Seed=index)
    sheet("Newspaper front page", (-.72, -.43, top + .018), (.53, .67), news, angle=12,
          Curl=.22, Wrinkles=.28, Torn_Edge=.45, Seed=19)

    cardstock = surface("Book block · rag paper", "e2d6b6", .86,
                        grain=((.35, .25, 16), 38, .0013, .24))
    age(cardstock, "book", .84, 5, Water_Damage=.20, Fold_Marks=0, Edge_Darkening=.80, Page_Edge_Wear=.9)
    cover = surface("Bookbinding cloth", "536257", .81,
                    grain=((3.2, 4.8, .8), 66, .0018, .12))
    age(cover, "canvas", .57, 17)
    book_center = (-.14, -.07)
    for z, h, dims, mat, name in (
        (top + .005, .010, (.31, .42), cover, "Field record · backboard"),
        (top + .038, .059, (.289, .397), cardstock, "Field record · page block"),
        (top + .073, .010, (.31, .42), cover, "Field record · front board"),
    ):
        book = cube(name, (*book_center, z), (*dims, h), mat)
        book.rotation_euler.z = radians(-14)
        face_uv(book)
    binding = cube("Field record · rounded canvas spine", (-.286, -.034, top + .040),
                   (.021, .414, .073), cover, .009)
    binding.rotation_euler.z = radians(-14)
    cover_print = print_material("Field record cover imprint", "book", "book", .52, 26,
                                 Fold_Marks=0, Foxing=.35)
    sheet("Field record cover artwork", (*book_center, top + .0782), (.305, .414),
          cover_print, angle=-14, thickness=.0002)
    document = print_material("Handwritten field record", "document", "document", .88, 19,
                              Burn_Marks=1, Scorch_Center=(.96, .04, 0), Water_Damage=.53,
                              Stain_Center=(.26, .48, 0), Fold_Marks=.68)
    sheet("Scorched field sheet", (-.13, -.49, top + .014), (.33, .46), document,
          angle=-17, Curl=.17, Wrinkles=.24, Torn_Edge=.36, Seed=5)

    kraft = surface("Corrugated board", "b08b5a", .85, grain=((5.2, 4.2, .27), 46, .0017, .11))
    age(kraft, "cardboard", .78, 21, Water_Damage=.78, Stain_Center=(.76, .095, 0),
        Edge_Darkening=.70, Fold_Marks=.12)
    flap = surface("Kraft flap stock", "b38f60", .84, grain=((5.8, .28, 1.1), 50, .0013, .13))
    age(flap, "cardboard", .66, 41, Fold_Marks=.26, Water_Damage=.41)
    tape = surface("Brown paper packing tape", "96734c", .53)
    age(tape, "label", .64, 1, Adhesive_Residue=.76, Water_Damage=.15, Ink_Fading=0)
    for index, (x, y, w, d, h) in enumerate((
        (.91, .075, .53, .40, .35), (.48, -.05, .36, .29, .23),
    )):
        carton = cube("Shipping carton / body", (x, y, top + h / 2), (w, d, h), kraft, .006)
        face_uv(carton)
        shape = geometry.add_board_shape(carton)
        carton.modifiers.move(1, 0)
        stage_shape(shape, {"Compression": .15 if index == 0 else .11, "Denting": .81})
        for side in (-1, 1):
            cube("Carton flap", (x + side * w * .249, y, top + h + .0012),
                 (w * .488, d * .99, .004), flap, .002)
        cube("Sealing tape on carton top", (x, y, top + h + .0035), (.047, d, .0017), tape, .001)
        sheet("Sealing tape over seam", (x, y - d / 2 - .0008, top + h - .045), (.047, .088),
              tape, wall=True, grid=(2, 2), thickness=.0001)
        if index == 0:
            label = print_material("Carton label with transparent cutout", "label", "label", .75, 30,
                                   Peel_Scuff=.74, Adhesive_Residue=.69)
            sheet("Glass parts shipping label", (x - .01, y - d / 2 - .002, top + .17),
                  (.32, .159), label, wall=True, angle=2.1, Peel=.15, Seed=11)

    use_collection("Fabric, leather, rubber and props")
    linen = surface("Dyed woven linen", "546e72", .81, grain=((3.0, 3.9, .6), 110, .0038, .15))
    age(linen, "fabric", .81, 6, Dye_Fading=.87, Nap_Wear=.60, Weave=.91, Pilling=.70)

    def cloth_form(u, v, x, y):
        folds = (.017 * sin(u * 5.3 * pi + .56 * sin(v * 3.8)) +
                 .012 * sin(v * 4.2 * pi + u * 4.3))
        return x + .018 * sin(v * pi), y, max(.0015, .015 + folds * (.28 + .72 * sin(v * pi)))

    sheet("Folded linen drying cloth", (-1.05, .08, top), (.49, .51), linen, grid=(48, 52),
          angle=-13, thickness=.003, form=cloth_form)
    canvas = surface("Undyed canvas strap", "b6a48a", .81,
                     grain=((2.7, 7.8, .4), 86, .0030, .19))
    age(canvas, "canvas", .82, 14, Wicking=.91)
    sheet("Folded cotton canvas sample", (-.62, .18, top + .012), (.22, .34), canvas, angle=13,
          form=lambda u, v, x, y: (x, y, (.012 + .009 * sin(u * 4 * pi)) * sin(v * pi)),
          thickness=.004)

    hide = surface("Grained leather cover", "75432f", .47, coat=.09,
                   grain=((1.1, 1, .7), 125, .0017, .18))
    age(hide, "leather", .82, 9, Polished_Patina=.93, Dry_Grain=.65, Flex_Creases=.88)
    tx, ty = .80, -.53
    for z, h, w, d, mat, name in (
        (top + .006, .012, .38, .25, hide, "Leather pocket ledger / back"),
        (top + .026, .036, .353, .23, cardstock, "Leather pocket ledger / page block"),
        (top + .050, .015, .38, .25, hide, "Leather pocket ledger / cover"),
        (top + .059, .008, .058, .27, hide, "Leather keeper strap"),
    ):
        part = cube(name, (tx, ty, z), (w, d, h), mat, .006)
        part.rotation_euler.z = radians(9)
    for index in range(23):
        theta = radians(9)
        x, y = -.16 + index * .014, -.107
        stitch = cube("Cover stitching", (tx + x * cos(theta) - y * sin(theta),
                      ty + x * sin(theta) + y * cos(theta), top + .058),
                      (.007, .0017, .0018), canvas, .0007)
        stitch.rotation_euler.z = theta + .21
    cylinder("Ledger strap stud", (tx + .013, ty - .079, top + .064), .011, .005, brass)

    rubber = surface("Moulded rubber", "353431", .63, grain=((1, 1, 1), 94, .0015, .12))
    age(rubber, "rubber", .86, 12, Contact_Wear=.72, Stress_Cracks=.87, Surface_Bloom=.84)
    for index, size in enumerate((.070, .094)):
        bpy.ops.mesh.primitive_torus_add(location=(.42 - index * .23, -.62 + index * .05, top + .027),
                                        major_radius=size, minor_radius=.027,
                                        major_segments=96, minor_segments=32)
        gasket = bpy.context.object
        gasket.name = "Sealing gasket / rubber"
        gasket.data.materials.append(rubber)
        for poly in gasket.data.polygons:
            poly.use_smooth = True

    plastic = surface("Olive moulded plastic", "86815c", .55, coat=.07)
    age(plastic, "plastic", .78, 32, Edge_Wear=.61)
    cube("Plastic slide case", (1.18, -.45, top + .033), (.24, .16, .066), plastic, .013)
    cube("Slide case lid", (1.18, -.45, top + .069), (.246, .166, .019), plastic, .008)
    ceramic = surface("Glazed stoneware", "c1b89a", .25, coat=.23)
    age(ceramic, "ceramic", .74, 36, Mineral_Deposits=.69)
    cup("Stoneware pin dish", (-1.26, -.29, top), ceramic)

    use_collection("Locked comparison cameras and lighting")
    overview = camera("01 · Overview", (1.24, -4.46, 2.41), (0, -.03, 1.37), 52)
    camera("02 · Notice wall", (.14, -3.42, 1.78), (-.10, .51, 1.57), 62)
    camera("03 · Workbench", (.24, -3.06, 2.84), (0, -.23, .94), 55)
    camera("04 · Newspaper and paper details", (-.69, -1.88, 2.07), (-.45, -.38, .85), 53)
    camera("05 · Prop materials", (1.14, -2.22, 1.99), (.69, -.22, .97), 49)
    area("Window key", (-2.2, -1.75, 3.43), (0, .05, 1.11), 410, (1.0, .94, .86), 2.10, 1.65)
    area("Neutral bounce", (2.75, -2.21, 2.22), (.1, .1, 1.27), 129, (.81, .89, 1), 2.8, 1.6)
    area("Upper bounce", (.67, .00, 3.04), (.04, .16, .86), 80, (.98, .94, .88), 1.8, .9)
    scene.camera = overview
    camera("16 · Printed paper at grazing angle", (-.08, -1.84, 1.58), (-.08, .51, 1.41), 81)
    if stocks:
        camera("21 · Jointed worktop", (-1.03,-2.02,1.55), (-.49,-.24,.85), 55)
        camera("22 · Archive stone floor", (1.48,-2.51,.82), (.78,-.36,.023), 50)
    scene.frame_set(4)
    bpy.ops.object.select_all(action="DESELECT")


def architecture():
    scene = bpy.context.scene
    scene.name = "Harbour workshop · Architecture study"
    scene.render.engine = "CYCLES"
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .23
    set_grades(scene)

    use_collection("Walls, window and door")
    chalk = surface("Chalk plaster", "ddd8ca", .81, grain=((2, .5, 2), 63, .0047, .09))
    age(chalk, "plaster", .89, 31, "rain", Moss=.48, Cracks=.63, Plaster_Loss=.92)
    concrete = surface("Cast concrete", "a8a49a", .78, grain=((2, 1, 2), 51, .0042, .15))
    age(concrete, "concrete", .72, 9, "rain", Dirt=.63)
    mortar = surface("Lime mortar", "a39a85", .92, grain=((3, 2, 3), 39, .0032, .12))
    age(mortar, "stone", .66, 13, "rain", Moss=.61, Cracks=.33, Dirt=.90)
    cube("Solid rear wall", (0, .36, 2.01), (8.8, .27, 4.08), chalk)
    cube("Concrete plinth", (0, .19, .245), (8.75, .22, .49), concrete, .015)
    cube("Exposed brick recess / mortar bed", (-1.68, .205, 1.32),
         (1.22, .12, 1.68), mortar, .008)
    bricks = [surface(f"Fired brick tone {n + 1}", rgb, .82,
                      grain=((2.2, 1, 2.2), 43, .0015, .17))
              for n, rgb in enumerate(("95574a", "ae6b53", "9f634f", "8c4f43"))]
    for n, mat in enumerate(bricks):
        age(mat, "brick", .79, 11, "rain", Moss=.54, Dampness=.74)
    shared_position("Wall moisture and runoff datum", (-2.85, .04, 0), (5.7, .85, 3.15),
                    chalk, mortar, *bricks)
    for row in range(18):
        for col in range(-1, 7):
            u = -2.28 + .176 * (col + .5 * (row % 2))
            left, right = max(u, -2.28), min(u + .168, -1.08)
            if right - left >= .04:
                cube("Brick veneer / stretcher", ((left + right) / 2, .111, .53 + .089 * row),
                     (right - left, .095, .080), bricks[(row * 5 + col * 3) % 4], .0038)
    cube("Lintel over brickwork", (-1.68, .105, 2.164), (1.30, .15, .12), concrete, .007)

    wood = surface("Painted fir joinery", "5f7773", .57, coat=.12,
                   grain=((7.2, 3, .32), 36, .0034, .11))
    age(wood, "painted_wood", .95, 9, "rain", Chipped_Paint=1, Edge_Wear=.78, Contact_Strength=.88)
    cube("Timber service door", (-.27, .122, 1.035), (.87, .102, 2.07), wood, .012)
    for x in (-.742, .202):
        cube("Door casing / upright", (x, .066, 1.078), (.07, .16, 2.18), wood, .007)
    cube("Door casing / header", (-.27, .066, 2.166), (1.02, .16, .077), wood, .008)
    for z, h in ((.57, .67), (1.52, .65)):
        face = surface(f"Door panel paint {z}", "536a64", .62,
                       grain=((6.1, 1.7, .33), 42, .0031, .11))
        age(face, "painted_wood", .83, z * 11, "rain", Chipped_Paint=.84, Contact_Strength=.22)
        cube("Raised timber inset panel", (-.27, .058, z), (.66, .037, h), face, .014)

    iron = surface("Hinge and supply pipe steel", "858988", .39, .86)
    age(iron, "steel", .93, 14, "rain", Rust=.95, Scratches=.63)
    cylinder("Door latch", (.045, .020, 1.047), .028, .040, iron, pi / 2)
    cabinet = surface("Enamel over steel", "5e7168", .42, coat=.21)
    age(cabinet, "painted_metal", .86, 29, "factory", Chipped_Paint=.80, Rust=.75)
    cube("Electrical cabinet body", (2.06, .067, 1.64), (.43, .32, .67), cabinet, .018)
    cube("Electrical cabinet door", (2.06, -.116, 1.64), (.404, .065, .641), cabinet, .009)
    cylinder("Cabinet latch", (2.18, -.159, 1.61), .017, .027, iron, pi / 2)

    glass = surface("Old plate glass", "e7ede4", .11)
    glass.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = .89
    age(glass, "glass", .68, 31, "coast", Mineral_Deposits=.48)
    recess = surface("Recess back", "424b48", .68)
    cube("Window dark reveal", (.91, .204, 1.85), (1.08, .14, .89), recess)
    cube("Window glazing", (.91, .065, 1.85), (1.04, .012, .84), glass, .003)
    for x in (.35, .91, 1.47):
        cube("Window painted mullion", (x, .031, 1.85), (.056, .105, .95), wood, .006)
    for z in (1.396, 1.846, 2.305):
        cube("Window painted rail", (.91, .026, z), (1.18, .113, .055), wood, .006)
    cube("Concrete sill", (.91, -.012, 1.365), (1.27, .22, .058), concrete, .007)

    use_collection("Workshop fittings and surfaces")
    copper = surface("Copper plumbing", "b6815b", .39, .90)
    age(copper, "copper", .89, 48, "coast", Patina=.87)
    for x, mat in ((1.67, copper), (2.40, iron)):
        cylinder("Supply pipe riser", (x, .002, 1.31), .026, 2.22, mat)
        for z in (.435, 1.12, 2.37):
            cylinder("Pipe union", (x, .002, z), .038, .074, mat)
    tile = surface("Off-white glazed ceramic", "e1d8bb", .25, coat=.20)
    age(tile, "ceramic", .69, 63, "kitchen", Mineral_Deposits=.64, Scratches=.50)
    cube("Ceramic backsplash mortar bed", (.87, .196, 1.06), (1.26, .12, .60), mortar)
    for row in range(4):
        for column in range(8):
            cube("Glazed utility tile", (.322 + column * .157, .131, .835 + row * .149),
                 (.150, .035, .142), tile, .0045)
    stainless = surface("Brushed stainless work surface", "aeb1a8", .32, .82,
                        grain=((.25, 8.2, 1), 75, .0008, .13))
    age(stainless, "steel", .61, 32, "kitchen", Rust=0, Scratches=.94, Dampness=.41)
    cube("Stainless worktop", (.90, -.34, .79), (1.29, .78, .043), stainless, .010)
    for x in (.31, 1.49):
        for y in (-.65, -.06):
            cube("Stainless worktop leg", (x, y, .38), (.04, .04, .76), stainless, .004)
    asphalt = surface("Fine aggregate asphalt", "57554d", .91,
                      grain=((3.6, 5.7, 1), 45, .0042, .22))
    age(asphalt, "asphalt", .86, 81, "rain", Cracks=.83, Moss=.38)
    cube("Asphalt paving", (0, -3.1, -.056), (12, 8, .11), asphalt, .007)
    stone = surface("Weathered limestone sample", "ada38c", .84,
                    grain=((1.2, 1.2, 1.2), 49, .0041, .24))
    age(stone, "stone", .90, 36, "rain", Dirt=.86, Moss=.76, Efflorescence=.74)
    cube("Limestone pavement sample", (1.69, -.44, .112), (.19, .19, .226), stone, .014)
    for index, (name, mat) in enumerate((("concrete", concrete), ("steel", iron), ("copper", copper))):
        cube(f"Bevel block / {name}", (1.93 + index * .235, -.43, .114), (.185, .18, .23), mat, .015)

    use_collection("Locked architecture camera and lighting")
    scene.camera = camera("06 · Workshop architecture", (.86, -6.88, 2.73), (.05, .06, 1.32), 45)
    camera("07 · Painted joinery and brick", (-1.08, -3.62, 1.61), (-.84, .10, 1.00), 59)
    camera("08 · Metal cabinet, plaster and stone", (2.78, -3.12, 1.79), (1.77, .07, 1.42), 61)
    camera("18 · Stone and concrete close-up", (2.66, -1.97, .80), (2.04, -.37, .20), 65)
    area("Open sky left", (-2.86, -3.64, 4.08), (0, 0, 1.4), 910, (1, .94, .84), 3, 2)
    area("Cool façade bounce", (3.62, -2.60, 2.19), (.25, 0, 1.0), 210, (.82, .88, 1), 3, 2.2)
    scene.frame_set(4)
    bpy.ops.object.select_all(action="DESELECT")


def cup(name, loc, material):
    rings = ((.020, .002), (.070, .003), (.090, .013), (.103, .034),
             (.104, .046), (.099, .047), (.094, .039), (.082, .018), (.025, .013))
    segments = 96
    vertices = [(radius * cos(j * 2 * pi / segments), radius * sin(j * 2 * pi / segments), z)
                for radius, z in rings for j in range(segments)]
    faces = [(i * segments + j, i * segments + (j + 1) % segments,
              (i + 1) * segments + (j + 1) % segments, (i + 1) * segments + j)
             for i in range(len(rings) - 1) for j in range(segments)]
    faces.extend((tuple(reversed(range(segments))),
                  tuple(range((len(rings) - 1) * segments, len(vertices)))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.data.materials.append(material)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("artwork", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--architecture", action="store_true")
    parser.add_argument("--stock", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if bpy.context.scene.world is None:
        bpy.context.scene.world = bpy.data.worlds.new("Archive daylight")
    if args.architecture:
        architecture()
    else:
        studio(args.artwork, args.stock)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output), compress=True)
