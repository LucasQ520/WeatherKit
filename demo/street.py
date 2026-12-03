"""A short, UV-aligned street route with road, gutter and dressed stone passage."""

import argparse
from math import atan2, hypot
from pathlib import Path
from random import Random
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import age, area, camera, cube, cylinder, shared_position, surface, use_collection
from environments import setup, stock_aggregate
from stock import mapped_stock, planar_uv
from weatherkit.graph import pigment


START = -6.20
END = 8.20


def center(station):
    t = min(1, max(0, (station + .25) / 7.7))
    return 1.90 * t*t*(3-2*t)


def route(station, offset=0):
    tangent = (center(station+.025)-center(station-.025)) / .050
    length = hypot(tangent, 1)
    return center(station)+offset/length, station-offset*tangent/length


def place(name, station, offset, z, dimensions, material, bevel=.005):
    x, y = route(station, offset)
    a, b = route(station-.035), route(station+.035)
    obj = cube(name, (x, y, z), dimensions, material, bevel)
    obj.rotation_euler.z = -atan2(b[0]-a[0], b[1]-a[1])
    return obj


def ribbon(name, left, right, material, z, crown=0):
    stations, offsets = 120, 14
    step = (END-START)/stations
    verts, faces = [], []
    distance = [0.0]
    for row in range(stations+1):
        station = START+step*row
        if row:
            distance.append(distance[-1]+hypot(step, center(station)-center(station-step)))
        for col in range(offsets+1):
            across = col/offsets
            x, y = route(station, left+(right-left)*across)
            verts.append((x,y,z+crown*(1-abs(across*2-1)**1.75)))
    for row in range(stations):
        for col in range(offsets):
            a = row*(offsets+1)+col
            faces.append((a,a+1,a+offsets+2,a+offsets+1))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="Across and along the street")
    for loop in mesh.loops:
        row, col = divmod(loop.vertex_index, offsets+1)
        uv.data[loop.index].uv = (col/offsets, distance[row]/distance[-1])
    for poly in mesh.polygons:
        poly.use_smooth = bool(crown)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    tree = material.node_tree
    coord = next(n for n in tree.nodes if n.get("wk_role")=="coordinates")
    layer = next(n for n in tree.nodes if n.get("wk_role")=="layer")
    tree.links.new(coord.outputs["UV"], layer.inputs["Coordinates"])
    return obj


def street(stock=None):
    scene = setup("Service lane · street and stone passage")
    rng = Random(93)
    use_collection("Road surface and gutters")
    bed = surface("Compacted route subgrade", "605c54", .93)
    cube("Continuous street bed", (0, 1, -.086), (15, 17, .14), bed, .020)
    asphalt = surface("Road aggregate in bitumen", "4e4b46", .88,
                      grain=None if stock else ((1.1, 5.0, .12), 154, .0019, .24))
    if stock:
        mapped_stock(asphalt,stock/"clean_asphalt","clean_asphalt","2k",.79)
        tree=asphalt.node_tree
        uv=next(n for n in tree.nodes if n.type=="TEX_COORD")
        texture_links=[link.to_socket for link in uv.outputs["UV"].links]
        tile=tree.nodes.new("ShaderNodeVectorMath")
        tile.label="Metric asphalt aggregate"
        tile.operation="MULTIPLY"
        tile.inputs[1].default_value=(1.61,(END-START)/2,1)
        tree.links.new(uv.outputs["UV"],tile.inputs[0])
        for destination in texture_links:
            tree.links.new(tile.outputs[0],destination)
    else:
        stock_aggregate(asphalt, "asphalt")
        coords = next(n for n in asphalt.node_tree.nodes if n.type == "TEX_COORD")
        chips = next(n for n in asphalt.node_tree.nodes if n.type == "TEX_VORONOI")
        asphalt.node_tree.links.new(coords.outputs["Object"], chips.inputs["Vector"])
        chips.inputs["Scale"].default_value = 136
    age(asphalt, "asphalt", .98, 17, "rain", Cracks=.89, Patch_Repairs=.72, Tire_Wear=.77,
        Water_Stains=.65, Oil_Stains=.78, Moss=.35, Weather_Tint=pigment("625d53"))
    ribbon("Curved asphalt lane with route-aligned UVs", -1.61, 1.61, asphalt, .011, .031)
    line = bpy.data.curves.new("Route centerline", "CURVE")
    line.dimensions = "3D"
    spline = line.splines.new("POLY")
    spline.points.add(36)
    for index, point in enumerate(spline.points):
        x, y = route(START+(END-START)*index/36)
        point.co = (x,y,.063,1)
    centerline = bpy.data.objects.new("Editable route reference centerline", line)
    bpy.context.collection.objects.link(centerline)
    centerline.hide_render = True
    curb = surface("Old concrete street curb", "9d9687", .83,
                   grain=((3.5, 3.5, .31), 75, .0028, .20))
    age(curb, "concrete", .90, 34, "rain", Efflorescence=.79, Algae=.64, Edge_Wear=.71)
    gutter = surface("Stone gutter bedding", "777366", .85, grain=((3,3,1),61,.0031,.24))
    age(gutter, "stone_pavement", .92, 16, "rain", Joint_Mask=.98, Dampness=.87, Moss=.69,
        Paving_Joints=0, Patch_Repairs=0, Tire_Wear=0, Foot_Traffic=.30)
    channel = gutter.copy()
    channel.name = "Stone gutter opposite lane"
    ribbon("West gutter channel", -1.795, -1.61, gutter, .011)
    ribbon("East gutter channel", 1.61, 1.795, channel, .011)
    for index in range(25):
        s = -5.92 + .57*index
        for offset in (-1.865, 1.865):
            drop = offset > 0 and .55 < s < 2.46
            place("Cut concrete curb block", s, offset, .038 if drop else .065,
                  (.140, .559, .066 if drop else .124), curb, .012)

    use_collection("Raised footways and stone side passage")
    stone = surface("Worn grey stone setts", "8b8676", .78,
                    grain=None if stock else ((2.1,2.5,.42),62,.0035,.22))
    if stock:
        mapped_stock(stone,stock/"stone_tile_wall","stone_tile_wall","2k",.55,(.44,.81))
    age(stone, "stone_pavement", .92, 37, "rain", Dampness=.87, Moss=.69, Dirt_Accumulation=.79,
        Joint_Growth=.72, Paving_Joints=0, Patch_Repairs=.14)
    joints = surface("Dark stone pointing", "655f50", .90)
    age(joints, "stone_pavement", .90, 37, "rain", Joint_Mask=.94,
        Joint_Growth=.81, Paving_Joints=0, Patch_Repairs=0)
    for side in (-1,1):
        for row in range(35):
            s=-6.+row*.402
            for col in range(3):
                offset=side*(2.036+col*.29)
                if side==1 and .54<s<2.50:
                    continue
                sett=place("Footway limestone block",s,offset,.1+rng.uniform(-.0025,.0025),
                           (.282,.392,.064),stone,.011)
                sett.rotation_euler.z += rng.uniform(-.014,.014)
                if stock:
                    planar_uv(sett,2.65,offset=(col*.093,row*.117))
            if side < 0 or not .54<s<2.50:
                place("Pointed footway bed",s,side*2.324,.059,(.881,.402,.059),joints,.004)
    for row in range(5):
        threshold=place("Stone threshold at lowered curb", .67+row*.351, 1.97, .048,
                        (.360,.341,.069),stone,.012)
        if stock:
            planar_uv(threshold,2.65,offset=(.1,row*.15))
        for col in range(9):
            x=2.24+col*.33
            y=.67+row*.351
            z=.048+.010*col
            passage=cube("Stone passage / hand-laid setts",(x,y,z),(.318,.341,.069),stone,.012)
            if stock:
                planar_uv(passage,2.65,offset=(col*.079,row*.12))
    cube("Stone passage / pointing bed",(3.54,1.38,.038),(3.02,1.8,.088),joints,.011)
    shared_position("Street masonry wetting datum",(-2.98,START,-.17),(8.6,END-START,.54),
                    stone,joints,curb)

    use_collection("Old street fronts")
    plaster = surface("Old off-white street lime plaster", "ded4b9", .87,
                      grain=((2.4,2.1,2),76,.0033,.13))
    age(plaster,"plaster",.96,55,"rain",Dampness=.90,Algae=.7,Plaster_Loss=.92,
        Efflorescence=.69, Substrate=pigment("a48767"))
    masonry = surface("Lower masonry skirt", "857d67", .84, grain=((2.0,2.4,2),52,.0034,.19))
    age(masonry,"stone",.92,40,"rain",Dampness=.81,Dirt=.80,Moss=.75)
    brick=surface("Glazed old street brick", "956852", .89,
                  grain=((2,1.7,1.4),60,.0019,.21))
    age(brick,"brick",.84,84,"rain",Efflorescence=.68,Moss=.54,Algae=.58)
    wood=surface("Blue-grey alley door paint", "596b67", .52, coat=.18,
                 grain=((4.6,3.7,.32),62,.0028,.14))
    age(wood,"painted_wood",.95,13,"rain",Chipped_Paint=.97,Contact_Strength=.83)
    metal=surface("Gutter grating and wall fittings", "625e53", .51, .81)
    age(metal,"steel",.90,16,"rain",Rust=.91,Dampness=.67)
    for side in (-1,1):
        for idx in range(10):
            s=-4.9+idx*1.23
            if side > 0 and .52<s<2.47:
                continue
            place("Low masonry skirt",s,side*2.94,.335,(.33,1.226,.670),masonry,.008)
            place("Plastered street facade",s,side*3.025,1.77,(.42,1.232,2.21),plaster,.008)
            place("Plaster drip cap",s,side*2.995,2.89,(.46,1.24,.082),masonry,.011)
    for row in range(10):
        for col in range(6):
            place("Exposed brick in passage return",2.47+col*.175,3.23,.725+row*.088,
                  (.19,.168,.080),brick,.0047)
    for side,s in ((-1,-1.69),(1,3.14),(-1,4.38)):
        place("Boarded timber shop entrance",s,2.742*side,1.058,(.102,.91,1.955),wood,.009)
        for d in (-.51,.51):
            place("Door jamb stone",s+d,2.734*side,1.11,(.116,.105,2.2),masonry,.009)
        place("Door lintel stone",s,2.73*side,2.145,(.156,1.125,.115),masonry,.01)
    for station,side in ((-1.04,-1),(2.67,1)):
        place("Street drain recessed surround",station,1.718*side,.016,(.199,.274,.038),metal,.005)
        for i in range(6):
            place("Drain grate rib",station+(i-2.5)*.037,1.717*side,.04,(.17,.009,.012),metal,.002)
    x,y=route(2.66,2.76)
    cylinder("Facade downpipe", (x,y,1.515), .033,2.72,metal)
    for z in (.39,1.48,2.59):
        cylinder("Downpipe collar",(x,y,z), .045,.07,metal)
    shared_position("Street wall absorption height",(-3.25,START,-.05),(9.1,END-START,3.3),
                    plaster,masonry,brick)

    use_collection("Cross-street junction and opposite frontage")
    crossing = surface("Cross-street asphalt", "53514b", .89,
                       grain=((3.8,1.6,.32),100,.0021,.16))
    age(crossing,"asphalt",.84,47,"rain",Cracks=.72,Tire_Wear=.42,Patch_Repairs=.0)
    cube("T-junction carriageway",(1.9,9.68,-.013),(13.0,3.15,.077),crossing,.016)
    cube("Opposite curb stone",(1.9,11.21,.057),(13.0,.21,.122),curb,.012)
    cube("Opposite frontage footway",(1.9,11.54,.071),(13.0,.49,.124),stone,.014)
    front = surface("Covered opposite limewash", "c7bdab", .85,
                    grain=((3.0,1.0,1.5),50,.0038,.18))
    age(front,"plaster",.92,48,"rain",Plaster_Loss=.73,Dampness=.67,Algae=.42)
    cube("Opposite building lower ashlar",(1.9,11.99,.356),(13,.37,.713),masonry,.013)
    cube("Opposite building limewashed floor",(1.9,12.035,2.11),(13,.48,2.80),front,.012)
    cube("Opposite building cornice",(1.9,11.96,3.53),(13,.64,.083),masonry,.010)
    cube("Opposite building parapet",(1.9,12.08,3.68),(13,.49,.223),front,.013)
    roof = surface("Weathered roof coping", "67564a", .87)
    age(roof,"brick",.81,1,"rain",Moss=.37)
    cube("Terracotta parapet cap",(1.9,12.053,3.81),(13.1,.62,.087),roof,.018)
    internal = surface("Dark window recess", "4c514b", .74)
    for x in (-2.79,-.23,2.30,4.82,7.26):
        cube("Setback upper shutter panel",(x,11.769,2.59),(.83,.047,.98),internal,.006)
        for u in (-.42,.42):
            cube("Shutter casing stile",(x+u,11.725,2.59),(.088,.092,1.059),wood,.008)
        for z in (2.08,3.10):
            cube("Shutter casing rail",(x,11.725,z),(.914,.09,.078),wood,.006)
        cube("Limestone sill",(x,11.686,2.043),(1.03,.211,.065),masonry,.008)
        for z in (2.35,2.54,2.72,2.91):
            cube("Shutter slat",(x,11.734,z),(.739,.034,.027),wood,.003)
    cube("Recess of opposite double door",(2.51,11.774,1.03),(1.55,.049,2.02),internal,.008)
    for x in (2.14,2.89):
        cube("Opposite timber double door leaf",(x,11.74,1.032),(.707,.069,1.95),wood,.012)
    cube("Opposite double door lintel",(2.51,11.685,2.097),(1.69,.17,.101),masonry,.007)

    use_collection("Fixed overcast street cameras")
    scene.camera=camera("13 · Curved street route",(-.77,-5.69,1.91),(.54,2.40,.77),31)
    camera("19 · Gutter, asphalt repairs and stone passage",(.30,-1.79,1.66),(1.83,1.99,.35),33)
    area("Overcast sky between walls",(0, .71,6.2),(0,1.7,0),
         920,(.86,.92,1),5.5,6.5)
    area("Bright open end of lane",(-.72,-5.5,3.56),(.36,1.6,.82),
         205,(1,.95,.86),3.6,2.6)
    scene.frame_set(4)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    parser.add_argument("--stock",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    street(args.stock)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version=0
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output),compress=True)
