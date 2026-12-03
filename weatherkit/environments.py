from dataclasses import dataclass
from pathlib import Path

import bpy

from .graph import Graph, pigment


PROCESS_VERSION = 8
DETAIL_IMAGE = Path(__file__).with_name("textures") / "surface-detail.png"


DRIVES = (
    "Rain",
    "Rising Damp",
    "Humidity",
    "Settled Dust",
    "Wind Dust",
    "Cooking Vapor",
    "Industrial Oil",
    "Soot",
    "Salts",
    "Colonies",
    "Sun",
    "Abrasion",
    "Coating Failure",
    "Corrosion",
    "Dark Mold",
    "Timber Weathering",
    "Dry Stress",
    "Biofilm",
)
PIGMENTS = ("Dust", "Deposit", "Growth", "Oxide", "Fade")
CONTROLS = ("Environmental Influence", "Color Influence", "Material Damage", "Wetness")
FIELDS = (
    "Water",
    "Film",
    "Dust",
    "Oil",
    "Soot",
    "Salts",
    "Growth",
    "Sun",
    "Abrasion",
    "Erosion",
    "Corrosion",
    "Mold",
    "Sand",
    "Dry Failure",
    "Timber Patina",
    "Slime",
    "Neglect",
    "Delamination",
)


@dataclass(frozen=True)
class Environment:
    name: str
    description: str
    drives: dict
    pigments: tuple


def environment(name, description, colors, **drives):
    return Environment(
        name,
        description,
        {k.replace("_", " ").title(): v for k, v in drives.items()},
        tuple(pigment(color) for color in colors.split()),
    )


ENVIRONMENTS = {
    "everyday": environment(
        "General Exposure",
        "Light dust and contact wear with occasional dampness",
        "9b9182 756c5e 697256 835238 bcb0a0",
        settled_dust=0.22,
        abrasion=0.23,
        sun=0.21,
        rising_damp=0.13,
        coating_failure=0.10,
    ),
    "interior": environment(
        "Abandoned Interior",
        "Dry dust on ledges, yellowed absorbent stock and damp pockets",
        "b0a28b 716451 645641 77503a cbba94",
        settled_dust=1,
        humidity=0.18,
        rising_damp=0.27,
        colonies=0.23,
        sun=0.27,
        abrasion=0.14,
        coating_failure=0.83,
        dry_stress=0.80,
        corrosion=0.24,
    ),
    "rain": environment(
        "Rainy City",
        "Directional runoff, creek-like tide marks and reflective wet ground",
        "8a908f 49555a 536557 785543 acb5b5",
        rain=1,
        rising_damp=0.78,
        humidity=0.44,
        settled_dust=0.13,
        salts=0.10,
        colonies=0.16,
        abrasion=0.47,
        coating_failure=0.44,
        corrosion=0.66,
    ),
    "factory": environment(
        "Abandoned Factory",
        "Dark industrial deposits, oil drips, bare metal and layered rust",
        "656159 302825 4f5440 986544 9a968b",
        settled_dust=0.72,
        industrial_oil=1,
        soot=1,
        rising_damp=0.19,
        humidity=0.26,
        abrasion=0.95,
        coating_failure=0.93,
        corrosion=1,
        timber_weathering=0.35,
    ),
    "village": environment(
        "Ancient Village",
        "Jiangnan-inspired lime, dark sheltered timber, moist joints and worn stone",
        "a49b89 55493c 68794a 79624b 83897f",
        rain=0.42,
        rising_damp=0.84,
        humidity=0.48,
        settled_dust=0.19,
        salts=0.63,
        colonies=0.82,
        sun=0.12,
        abrasion=0.94,
        coating_failure=0.77,
        corrosion=0.36,
        timber_weathering=1,
    ),
    "kitchen": environment(
        "Old Commercial Kitchen",
        "Absorbed oil, warm cooking residue, dirty grout and scrubbed contact",
        "9c8262 8b602e 5e5b41 905f39 c2aa74",
        cooking_vapor=1,
        soot=0.71,
        settled_dust=0.18,
        humidity=0.42,
        rising_damp=0.28,
        industrial_oil=0.24,
        abrasion=0.71,
        coating_failure=0.38,
        corrosion=0.31,
    ),
    "coast": environment(
        "Coastal Town",
        "Pale salt crust, bleached wood and chloride-driven oxidation",
        "a59d91 7b807e 666f59 84583b bcb8ad",
        rain=0.41,
        rising_damp=0.32,
        humidity=0.48,
        wind_dust=0.18,
        salts=1,
        sun=0.59,
        abrasion=0.39,
        coating_failure=0.64,
        corrosion=0.89,
    ),
    "desert": environment(
        "Desert Environment",
        "Leeward sand, UV bleaching, powdery abrasion and dry cracks",
        "b99d7b a78962 73725a 86634e bfae92",
        wind_dust=1,
        settled_dust=0.51,
        sun=1,
        abrasion=0.72,
        coating_failure=0.59,
        corrosion=0.06,
        dry_stress=1,
    ),
    "horror": environment(
        "Horror Environment",
        "Irregular dark colonies, decolorized stock and failing coatings",
        "77736e 454047 2c3033 734c3b 93908f",
        rising_damp=0.65,
        rain=0.20,
        humidity=0.77,
        settled_dust=0.47,
        soot=0.37,
        colonies=0.19,
        dark_mold=1,
        sun=0.18,
        salts=0.24,
        abrasion=0.51,
        coating_failure=1,
        corrosion=0.77,
        timber_weathering=0.56,
    ),
    "tropical": environment(
        "Humid Tropical",
        "Persistent wetness, green biofilms and dense growth on sheltered edges",
        "7f826b 485b3d 47652b 735335 88947f",
        rain=0.54,
        rising_damp=0.92,
        humidity=1,
        settled_dust=0.13,
        salts=0.09,
        colonies=1,
        abrasion=0.23,
        coating_failure=0.88,
        corrosion=0.63,
        timber_weathering=0.64,
        biofilm=1,
    ),
    "gentle": environment(
        "Light Everyday Wear",
        "Sparse handling marks and fine settled dust",
        "ad9c85 80736a 697256 835238 bcb0a0",
        settled_dust=0.12,
        abrasion=0.18,
        sun=0.12,
        coating_failure=0.04,
    ),
    "neutral": environment("No Environment", "Material aging alone", "a49b8d 746c61 697256 835238 bcb0a0"),
}


def environment_values(key):
    preset = ENVIRONMENTS[key]
    return {
        **{f"Env {name}": preset.drives.get(name, 0.0) for name in DRIVES},
        **{f"Env {name} Pigment": value for name, value in zip(PIGMENTS, preset.pigments)},
    }


def runoff(g, across, height, start, seed, source):
    m = g.math
    lane = m("MULTIPLY", across, 11.0)
    lane = m("ADD", lane, m("MULTIPLY", seed, 0.047))
    index = m("FLOOR", lane)
    random = g.node("ShaderNodeTexWhiteNoise", "Per-outlet width, length and position")
    random.noise_dimensions = "1D"
    g.put(random.inputs["W"], index)
    jitter, length, width = (g.separate(random.outputs["Color"], axis) for axis in "XYZ")
    head = m("SUBTRACT", start, m("MULTIPLY", jitter, 0.19))
    head = g.mix(source, head, m("ADD", height, 0.018), "Artist-placed leak source")
    fall = m("SUBTRACT", head, height)
    longest = g.ramp(length, 0.12, 0.94, 0.13, 0.81)
    t = m("DIVIDE", fall, longest)
    fade = m("MULTIPLY", g.ramp(t, -0.035, 0.075), g.ramp(t, 0.44, 1.05, 1, 0))
    wander = m("SINE", m("MULTIPLY", m("ADD", fall, jitter), 11.5))
    drift = m("MULTIPLY", wander, m("MINIMUM", m("MULTIPLY", fall, 0.31), 0.17))
    axis = m("ADD", g.ramp(jitter, 0, 1, 0.22, 0.75), drift)
    channel = m("SUBTRACT", m("FRACT", lane), axis)
    body_width = m("MULTIPLY", g.ramp(width, 0, 1, 0.031, 0.121), g.ramp(t, 0, 0.95, 1.22, 0.49))
    main = g.ramp(m("ABSOLUTE", channel), m("MULTIPLY", body_width, 0.23), body_width, 1, 0)
    fork_offset = m("MULTIPLY", g.ramp(length, 0.1, 0.9, -0.22, 0.21), g.ramp(t, 0.18, 0.82))
    fork_dist = m("ABSOLUTE", m("SUBTRACT", channel, fork_offset))
    fork = m(
        "MULTIPLY",
        g.ramp(fork_dist, 0.006, m("MULTIPLY", body_width, 0.64), 1, 0),
        g.ramp(t, 0.19, 0.47, 0, 0.56),
    )
    return m("MULTIPLY", m("MAXIMUM", main, fork), m("MULTIPLY", fade, g.ramp(width, 0.19, 0.40, 0.03, 1)))


def detail_channels(g, position, scale, seed):
    image = bpy.data.images.load(str(DETAIL_IMAGE), check_existing=True)
    image.colorspace_settings.name = "Non-Color"
    if not image.packed_file:
        image.pack()
    image["wk_surface_detail"] = True
    texture = g.node("ShaderNodeTexImage", "CC0 rust, moss and flaking detail")
    texture.image = image
    texture.projection = "BOX"
    texture.projection_blend = 0.22
    vector = g.vec("SCALE", position, scale)
    offset = g.vec("SCALE", (0.317, 0.419, 0.687), seed)
    g.put(texture.inputs["Vector"], g.vec("ADD", vector, offset))
    split = g.node("ShaderNodeSeparateColor")
    g.put(split.inputs[0], texture.outputs["Color"])
    return split.outputs["Red"], split.outputs["Green"], split.outputs["Blue"]


def field_tree():
    for tree in bpy.data.node_groups:
        if tree.get("wk_exposure_fields") == PROCESS_VERSION:
            return tree
    g = Graph("WeatherKit · Environmental Processes")
    g.tree["wk_exposure_fields"] = PROCESS_VERSION
    for name in ("Coordinate", "Texture", "Position"):
        g.socket(name, "NodeSocketVector")
    for name in (
        "Height",
        "Across",
        "Horizontal",
        "Joints",
        "Contact",
        "Moisture Source",
        "Puddle Mask",
        "Manual Puddles",
        "Ponding",
        "Runoff Height",
        "Age",
        "Coverage",
        "Seed",
        "Texture Detail",
        "Detail Scale",
        *DRIVES,
    ):
        g.socket(name)
    for name in (
        *FIELDS,
        "Runoff Path",
        "Runoff",
        "Oil Film",
        "Puddle",
        "Basin Footprint",
        "Drying Edge",
        "Organic Detail",
        "Moss Tufts",
        "Oxide Detail",
        "Flake Detail",
    ):
        g.socket(name, output=True)
    i = g.node("NodeGroupInput").outputs
    o = g.node("NodeGroupOutput").inputs
    m = g.math
    tex, coord = i["Texture"], i["Coordinate"]
    height, flat = i["Height"], i["Horizontal"]
    x, y = (g.separate(coord, axis) for axis in "XY")
    joints, contact, moisture = i["Joints"], i["Contact"], i["Moisture Source"]

    def mul(a, b):
        return m("MULTIPLY", a, b)

    def mx(a, *values):
        for b in values:
            a = m("MAXIMUM", a, b)
        return a

    def inv(v):
        return m("SUBTRACT", 1, v)

    def coverage(name, field):
        return m("MINIMUM", mul(i["Coverage"], mul(i[name], field)), 1)

    oxidized_scan, moss_scan, flake_scan = detail_channels(g, i["Position"], i["Detail Scale"], i["Seed"])
    detail = i["Texture Detail"]
    grains = g.ramp(g.cells(tex, 151), 0.05, 0.40, 1, 0.07, "Individual mineral grains")
    pinholes = g.ramp(g.cells(tex, 98), 0.09, 0.36, 0, 1)
    crust = g.mix(detail, pinholes, oxidized_scan, "Procedural or scanned oxide texture")
    foliage = g.mix(detail, grains, moss_scan, "Procedural grains or scanned foliage")
    flake_break = g.mix(detail, 0.5, flake_scan, "Fine breaks in the coating boundary")

    x_edge, y_edge = m("MINIMUM", x, inv(x)), m("MINIMUM", y, inv(y))
    across_edge = m("MINIMUM", i["Across"], inv(i["Across"]))
    vertical_edge = m("MINIMUM", height, inv(height))
    wall_distance = m("MINIMUM", across_edge, vertical_edge)
    margin = g.ramp(g.mix(flat, wall_distance, m("MINIMUM", x_edge, y_edge)), 0.008, 0.155, 1, 0)
    wall_base = g.ramp(height, 0.074, 0.36, 1, 0)
    low = g.mix(flat, wall_base, margin)
    shelter = mx(joints, mul(low, 0.91), mul(moisture, 0.83))
    pore_breaks = g.noise(tex, 27, 2, "Variation in pore absorption")

    paths = runoff(g, i["Across"], height, i["Runoff Height"], i["Seed"], moisture)
    wet_paths = mul(paths, g.ramp(pore_breaks, 0.26, 0.74, 0.61, 1))
    puddle_coord = g.vec("MULTIPLY", g.warp(coord, 7.5, 0.062, "Irregular pool outline"), (1, 1, 0))
    pool_d = m(
        "MINIMUM",
        g.vec("DISTANCE", puddle_coord, (0.87, 0.52, 0)),
        g.vec("DISTANCE", puddle_coord, (0.23, 0.31, 0)),
    )
    manual = i["Manual Puddles"]
    puddle = mul(i["Ponding"], g.mix(manual, g.ramp(pool_d, 0.071, 0.109, 1, 0),
                                    g.ramp(i["Puddle Mask"], 0.36, 0.70)))
    wet_margin = mul(i["Ponding"], g.mix(manual, g.ramp(pool_d, 0.081, 0.23, 0.82, 0),
                                        g.ramp(i["Puddle Mask"], 0.08, 0.67)))
    # Wet margins extend beyond continuous standing water. Traffic and raised areas dry first.
    drain_side = g.ramp(m("ABSOLUTE", m("SUBTRACT", x, 0.86)), 0.021, 0.175, 0.71, 0)
    lower_road = mx(mul(drain_side, g.ramp(y, 0.12, 0.45, 0.30, 1)), mul(margin, 0.52))
    puddle_support = mx(puddle, wet_margin, lower_road, mul(moisture, 0.79))
    surface_water = g.mix(flat, wet_paths, puddle_support)
    running = coverage("Rain", surface_water)
    seepage = g.warp(g.combine(i["Across"], height, y), 9.3, .13, "Irregular seepage across sheltered courses")
    pockets = g.cells(g.vec("MULTIPLY", seepage, (1.54, .64, 1)), 4.6)
    local_source = g.ramp(pockets, .13, .64, 1, .035, "Interrupted ground moisture supply")
    lift = mul(m("SUBTRACT", g.noise(seepage, 4.3, 2, "Porous paths through masonry"), .49), .34)
    tide = m("SUBTRACT", m("SUBTRACT", height, lift), mul(local_source, .12))
    climb = g.ramp(tide, 0.09, 0.47, 1, 0)
    absorption = g.mix(flat, mul(climb, g.ramp(pore_breaks, 0.23, 0.68, 0.55, 1)), mul(shelter, 0.66))
    rising = coverage("Rising Damp", absorption)
    humid = coverage("Humidity", mx(mul(shelter, 0.74), mul(wet_paths, 0.65), mul(absorption, 0.54)))
    water = mx(running, rising, humid)
    pools = coverage("Rain", mul(flat, puddle))
    film = mx(pools, mul(running, g.mix(flat, 0.57, 0.68)), mul(humid, 0.18), mul(rising, 0.19))

    washed = inv(m("MINIMUM", mx(mul(running, 0.95), mul(contact, 0.93)), 1))
    dust_catch = mx(joints, mul(flat, mx(0.34, mul(margin, 0.92))), mul(wall_base, 0.17))
    settled = coverage("Settled Dust", mul(dust_catch, g.ramp(grains, 0.18, 0.61, 0.47, 1)))
    lee = g.ramp(m("ADD", mul(x, 0.64), mul(y, 0.36)), 0.39, 0.91, 0.05, 1)
    heap = g.ramp(
        g.cells(g.warp(coord, 9, 0.090, "Small drifts against lower obstructions"), 5), 0.065, 0.42, 1, 0
    )
    sand_lip = g.ramp(m("MINIMUM", x_edge, y_edge), 0.016, 0.19, 1, 0)
    ripple_angle = m("ADD", mul(x, 1.30), mul(y, 0.46))
    ripple_offset = mul(g.noise(coord, 13, 2, "Wind ripple interruptions"), 0.26)
    ripples = g.ramp(m("SINE", mul(m("ADD", ripple_angle, ripple_offset), 94)), -0.37, 0.84, 0.51, 1)
    drift_xy = g.vec("MULTIPLY", g.vec("SUBTRACT", puddle_coord, (0.88, 0.42, 0)), (1.7, 0.85, 0))
    drift_surface = g.ramp(g.vec("DISTANCE", drift_xy, (0, 0, 0)), 0.075, 0.33, 1, 0)
    drift_surface = mul(drift_surface, mx(heap, 0.66))
    lee_drift = mx(
        mul(sand_lip, mx(mul(lee, 0.95), heap)), mul(joints, 0.84), mul(heap, mul(lee, 0.72)), drift_surface
    )
    sand = coverage(
        "Wind Dust", m("MINIMUM", mul(lee_drift, mul(ripples, g.mix(flat, mul(wall_base, 0.49), 1.85))), 1)
    )
    dust = mul(settled, washed)

    heat = g.ramp(m("ABSOLUTE", m("SUBTRACT", i["Across"], 0.61)), 0.082, 0.51, 1, 0)
    heat = mul(heat, g.ramp(height, 0.10, 0.64, 0.19, 1))
    droplet_pos = g.warp(tex, 30, 0.028, "Irregular cooking droplets")
    droplet = g.ramp(g.cells(droplet_pos, 43), 0.034, 0.17, 1, 0)
    aerosol = g.ramp(g.cells(droplet_pos, 17), 0.14, 0.48, 1, 0.035)
    drips = g.cells(g.vec("MULTIPLY", droplet_pos, (1.9, 1.9, .41)), 43)
    drips = mul(g.ramp(drips, .023, .109, 1, 0), mul(heat, g.ramp(pore_breaks, .28, .64)))
    wipe_position = g.vec("MULTIPLY", g.vec("SUBTRACT", puddle_coord, (0.63, 0.48, 0)), (0.81, 1.83, 1))
    wipe_distance = g.vec("DISTANCE", wipe_position, (0, 0, 0))
    wipe_ridges = g.ramp(m("SINE", mul(wipe_distance, 101)), 0.47, 0.93, 0.12, 1)
    wiped = mul(wipe_ridges, mul(aerosol, g.ramp(wipe_distance, 0.14, 0.53, 0.89, 0)))
    grease_trap = mx(
        mul(heat, mx(aerosol, 0.43)),
        mul(joints, 0.87),
        mul(flat, mul(heat, 0.63)),
        mul(margin, mul(heat, 0.88)),
    )
    grease = coverage(
        "Cooking Vapor",
        mx(mul(grease_trap, mx(droplet, 0.56)), mul(heat, mul(droplet, 0.95)),
           mul(wiped, 0.91), mul(drips, .82)),
    )
    metal_run = mul(paths, g.ramp(height, 0.07, 0.49, 1, 0.25))
    service_xy = g.vec("MULTIPLY", g.vec("SUBTRACT", puddle_coord, (0.52, 0.38, 0)), (1.13, 0.81, 0))
    service_d = g.vec("DISTANCE", service_xy, (0, 0, 0))
    leak = g.ramp(service_d, 0.108, 0.31, 0.99, 0)
    service = coverage(
        "Industrial Oil",
        mx(
            mul(flat, mul(leak, mx(aerosol, 0.43))),
            mul(joints, 0.59),
            mul(metal_run, 0.84),
            mul(wall_base, mul(aerosol, 0.49)),
        ),
    )
    oil = mx(grease, service)
    oil_film = mx(
        coverage("Cooking Vapor", mx(mul(wiped, 0.79), mul(droplet, heat), mul(drips, .69))),
        coverage("Industrial Oil", mx(mul(flat, leak), mul(metal_run, 0.47))),
        mul(oil, 0.41),
    )
    cooking_plume = mul(mul(i["Cooking Vapor"], heat), g.ramp(height, 0.39, 1, 0.16, 1))
    machine_bay = g.ramp(i["Across"], 0.36, 0.78, 0.14, 1, "Below the industrial service bay")
    service_height = g.ramp(tide, 0.11, 0.55, 0.95, 0)
    lean_soot = mul(machine_bay, g.mix(flat, service_height, mx(leak, mul(margin, 0.42))))
    industrial_soil = mul(
        i["Industrial Oil"], mx(mul(lean_soot, 1.58), mul(joints, 0.92), mul(metal_run, 0.84))
    )
    soot = coverage(
        "Soot",
        m("MINIMUM", mul(mx(cooking_plume, industrial_soil), g.ramp(pore_breaks, 0.29, 0.69, 0.42, 1)), 1),
    )

    tide_dist = m("ABSOLUTE", m("SUBTRACT", tide, 0.38))
    dry_front = mul(local_source, mx(mul(pore_breaks, .87), mul(joints, .61)))
    efflorescence = mul(g.ramp(tide_dist, .014, .066, 1, 0), dry_front)
    low_salts = mul(g.ramp(m("ABSOLUTE", m("SUBTRACT", tide, .17)), .006,.041,.62,0), dry_front)
    pool_ring = g.ramp(m("ABSOLUTE", m("SUBTRACT", pool_d, 0.127)), 0.006, 0.034, 1, 0)
    wall_crust = mx(
        mul(mx(efflorescence, low_salts), g.ramp(pore_breaks, 0.29, 0.55, 0.26, 1)),
        mul(paths, 0.29),
        mul(joints, mul(climb, 0.68)),
    )
    flat_residue = mx(mul(pool_ring, i["Ponding"]), mul(joints, .43),
                      mul(margin, mul(g.ramp(pore_breaks, .37,.69,.08,1), .33)))
    crystals = coverage("Salts", mul(g.mix(flat, wall_crust, flat_residue), mx(grains, .34)))
    salt = mul(m("MINIMUM", mul(crystals, 1.91), 1), inv(mul(film, 0.49)))

    habitat = mx(mul(rising, 0.93), mul(humid, 0.73), mul(running, 0.78), mul(moisture, 0.87))
    moss_sites = g.warp(tex, 8.2, 0.088, "Uneven sheltered colonies")
    moss_centres = g.ramp(g.cells(moss_sites, 10), 0.12, g.mix(i["Age"], 0.29, 0.68), 1, 0)
    enduring_humidity = mx(
        mul(i["Humidity"], mul(shelter, 0.89)),
        mul(i["Rising Damp"], absorption),
        mul(i["Rain"], puddle_support),
    )
    live = mul(
        mx(mul(moss_centres, 0.85), mul(joints, 0.87)),
        mul(g.ramp(enduring_humidity, 0.10, 0.63, 0.03, 1), mx(shelter, mul(enduring_humidity, 0.86))),
    )
    moss_fibers = g.ramp(foliage, 0.24, 0.66, 0.23, 1)
    shoots = g.cells(g.warp(i["Position"], 78, .011, "Irregular moss shoots"), 112)
    tufts = mul(g.ramp(shoots, .11, .53, 1, .16), g.ramp(foliage, .22, .71, .34, 1))
    fringe_habitat = mul(g.ramp(tide, .115, .35, 1, 0), g.ramp(enduring_humidity, .45, .79))
    colony_spacing = g.ramp(g.cells(g.vec("MULTIPLY", seepage, (1.87, .76, 1)), 6.5), .13,.62,1,.085)
    colonized = mx(mul(colony_spacing,.94),mul(joints,.75))
    tropical_breakup = g.mix(i["Biofilm"], 1, mx(g.ramp(colonized,.24,.66,.13,1),mul(wet_paths,.48)))
    green_fringe = mul(fringe_habitat, moss_fibers)
    growth = coverage("Colonies", m("MINIMUM", mul(mul(mx(live, green_fringe), tropical_breakup),
                      mul(moss_fibers, g.mix(i["Biofilm"], 2.15, 3.10))), 1))
    slime = coverage(
        "Biofilm",
        mul(
            g.ramp(enduring_humidity, 0.17, 0.68, 0.03, 1),
            mx(mul(climb, mx(mul(local_source, .9), mul(joints, .6))),
               mul(joints, .87), mul(wet_paths, .57), mul(flat, puddle)),
        ),
    )
    mold_warp = g.warp(g.vec("MULTIPLY", tex, (1.33, 1.33, .77)), 8.2, .17, "Uneven moisture fronts")
    mold_warp = g.warp(mold_warp, 33, .057, "Broken colony margins")
    cell = g.cells(mold_warp, 12)
    mold_body = g.ramp(cell, 0.10, g.mix(i["Age"], 0.30, 0.73), 1, 0)
    pinch = g.ramp(g.cells(g.warp(tex, 47, 0.018, "Satellite colonies"), 37), 0.067, 0.33, 1, 0)
    clamp_tide = g.ramp(tide, 0.13, 0.60, 1, 0)
    sustained_damp = mx(
        mul(i["Rising Damp"], clamp_tide),
        mul(i["Humidity"], mul(shelter, 0.74)),
        moisture,
        mul(i["Rain"], mul(wet_paths, 0.72)),
    )
    # Colonies can spread across a damp wall base but lose continuity as the wall dries above it.
    spore_bed = mul(
        g.ramp(sustained_damp, 0.18, 0.54, 0.03, 1), mx(clamp_tide, mul(moisture, 0.89), mul(joints, 0.63))
    )
    fringes = g.ramp(foliage, 0.24, 0.70, 0.19, 1)
    freckles = mul(pinch, g.ramp(grains, .16, .56, .12, 1))
    wicking = mul(clamp_tide, mul(wet_paths, g.ramp(foliage, .27, .63, .12, 1)))
    clusters = mx(mul(mold_body, mx(fringes, 0.28)), mul(freckles, 0.56), mul(wicking, .87))
    mold = coverage("Dark Mold", m("MINIMUM", mul(mul(spore_bed, clusters), 1.77), 1))

    sun = coverage(
        "Sun", mul(g.mix(flat, g.ramp(height, 0.31, 0.93, 0.16, 0.8), 0.73), inv(mul(shelter, 0.49)))
    )
    traffic = g.ramp(x_edge, 0.13, 0.48, 0.02, 0.93)
    abrasion = coverage(
        "Abrasion", mx(mul(flat, mul(traffic, inv(mul(joints, 0.84)))), contact, mul(margin, 0.13))
    )
    damage_warp = g.warp(tex, 17, 0.056, "Changing flake perimeter")
    lip = g.cells(damage_warp, 13, "DISTANCE_TO_EDGE")
    flakes = g.ramp(m("ADD", lip, mul(flake_break, 0.16)), 0.073, g.mix(i["Age"], 0.12, 0.27), 1, 0)
    erosion = coverage(
        "Coating Failure", mul(flakes, mx(mul(habitat, 0.73), mul(joints, 0.54), contact, mul(margin, 0.39)))
    )
    brittle_patches = g.ramp(
        g.cells(g.warp(tex, 7.6, 0.052, "Delamination at edges of damp plaster"), 4.5), 0.139, 0.373, 1, 0
    )
    damp_panel = g.combine(i["Across"], height, 0)
    irregular = g.warp(
        g.warp(damp_panel, 7.5, 0.17, "Dry flaking around an old leak"),
        34,
        0.036,
        "Broken paint on the delamination front",
    )
    peeled = g.vec("DISTANCE", irregular, (0.56, 0.25, 0))
    upper = g.vec("DISTANCE", irregular, (0.89, 0.57, 0))
    dried_patch = mx(g.ramp(peeled, 0.145, 0.206, 1, 0), g.ramp(upper, 0.054, 0.10, 0.81, 0))
    old_finish = mul(mx(mul(brittle_patches, 0.22), dried_patch), inv(flat))
    old_finish = mul(old_finish, g.ramp(i["Humidity"], 0.09, 0.19))
    dry_flakes = mul(i["Dry Stress"], mul(i["Settled Dust"], mul(old_finish, 1.7)))
    lifted_rim = g.ramp(cell, .20, .45, 0, 1)
    lifted_rim = mul(lifted_rim, g.ramp(cell, .43, .72, 1, 0))
    damp_flakes = mul(i["Dark Mold"], mul(spore_bed, mul(lifted_rim, mx(.32, flake_break))))
    delamination = coverage("Coating Failure", mx(dry_flakes, mul(damp_flakes, 2.25)))
    erosion = mx(erosion, mul(mold, g.ramp(flake_break, 0.22, 0.67, 0.13, 1)), delamination)
    dry_cells = g.cells(g.warp(tex, 9, 0.093, "Splits in brittle finish"), 17, "DISTANCE_TO_EDGE")
    dry_failure = coverage(
        "Dry Stress",
        mul(
            g.ramp(dry_cells, 0.004, 0.043, 1, 0),
            mul(
                mx(mul(i["Sun"], g.ramp(height, 0.22, 0.98)), mul(joints, 0.78), mul(margin, 0.59)),
                g.ramp(pore_breaks, 0.41, 0.76, 0.08, 1),
            ),
        ),
    )
    old_grain = g.vec("MULTIPLY", tex, (4.3, 4.3, 0.23))
    timber = coverage(
        "Timber Weathering",
        mul(
            g.ramp(g.noise(old_grain, 14, 2), 0.29, 0.67, 0.17, 1),
            mx(
                mul(wall_base, 1.11),
                mul(wet_paths, 0.82),
                mul(joints, 0.86),
                mul(shelter, 0.57),
                mul(g.ramp(height, 0.48, 0.95, 0.38, 0.89), mul(i["Timber Weathering"], 0.78)),
            ),
        ),
    )
    active = mx(*(i[name] for name in DRIVES))
    neglect = mul(i["Coverage"], g.ramp(active, 0.24, 0.89, 0, 1))
    agents = coverage(
        "Corrosion",
        mx(water, mul(crystals, 0.71), mul(service, 0.55), mul(joints, 0.67), mul(i["Industrial Oil"], 0.68)),
    )
    for name, signal in zip(
        FIELDS,
        (
            water,
            film,
            dust,
            oil,
            soot,
            salt,
            growth,
            sun,
            abrasion,
            erosion,
            agents,
            mold,
            sand,
            dry_failure,
            timber,
            slime,
            neglect,
            delamination,
        ),
    ):
        g.put(o[name], signal)
    for name, signal in (
        ("Runoff Path", paths),
        ("Runoff", coverage("Rain", mul(wet_paths, inv(flat)))),
        ("Oil Film", oil_film),
        ("Puddle", pools),
        ("Basin Footprint", puddle),
        ("Drying Edge", pool_ring),
        ("Organic Detail", foliage),
        ("Moss Tufts", tufts),
        ("Oxide Detail", crust),
        ("Flake Detail", flake_break),
    ):
        g.put(o[name], signal)
    return g.finish()
