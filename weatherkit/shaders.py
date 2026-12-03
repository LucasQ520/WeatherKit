import bpy

from .environments import CONTROLS, DRIVES, FIELDS, PIGMENTS, field_tree
from .geometry import TEAR_ATTRIBUTE
from .graph import Graph, pigment
from .pavement import pavement_details
from .presets import PAPER, SURFACE


CHANNELS = {
    "Base Color": ("NodeSocketColor", (.8, .8, .8, 1)),
    "Roughness": ("NodeSocketFloat", .5),
    "Metallic": ("NodeSocketFloat", 0.0),
    "Normal": ("NodeSocketVector", (0, 0, 1)),
    "Coat Weight": ("NodeSocketFloat", 0.0),
    "Coat Roughness": ("NodeSocketFloat", .03),
    "Coat Normal": ("NodeSocketVector", (0, 0, 1)),
}
VERSION = 12
COLOR_CONTROLS = {
    "Darkening": "Strength of dark patina, absorbed moisture, and dark wear marks",
    "Fading": "Strength of pigment loss and silver-grey weathering",
    "Bleaching": "Strength of pale UV bleaching on light-exposed material",
    "Discoloration": "Strength of yellowing and localized environmental pigment deposits",
    "Dirt Influence": "Strength of dirt, dust, sand and soot deposits",
}
ADVANCED = (
    "Substrate", "Weather Tint", "Weather Roughness", "Coating Response", "Intensity",
    "Scale", "Seed", "Edge Mask", "Ink Mask", "Stain Center", "Scorch Center",
    "Fiber Direction", "Fold Position", "Mask", "Manual Edge Mask", "Manual Ink Mask",
    "Stain Spread", "Attachment Style", "Contact Strength", "Contact Center", "Contact Radius",
    "Joint Mask", "Moisture Mask", "Blend", *CONTROLS, "Manual Wetness", "Preserve Base Color", "Grain Angle",
    "Texture Detail", "Detail Scale", "Runoff Height", "Coating Defect Mask",
    "Ring Center", "Ring Radius", "Ring Aspect", "Manual Puddles", "Puddle Mask", "Brick Variation",
    *COLOR_CONTROLS, "UV Exposure", "Local Dampness", "Surface Oil", "Surface Depth",
)

DAMAGE_EFFECTS = {
    "Cracks", "Chipped Paint", "Plaster Loss", "Chipped Edges", "Rust", "Patina", "Torn Fibers",
    "Fold Marks", "Wrinkles", "Peel Scuff", "Board Compression", "Binding Wear", "Burn Marks",
    "Varnish Failure", "Stress Cracks", "Flex Creases", "Patch Repairs", "Small Dents", "Spalling",
    "Grain Separation", "Wood Rot", "Surface Erosion", "Surface Cracking", "Board Fiber Damage",
    "Mortar Erosion", "Aggregate Exposure", "Glaze Damage", "Binder Loss", "Pitting", "Scratches", "Edge Wear",
}
MOISTURE_EFFECTS = {
    "Water Damage", "Ink Bleeding", "Rain Streaks", "Water Stains", "Dampness", "Water Marks",
    "Moss", "Algae", "Wicking", "Joint Growth", "Water Rings",
}
DAMAGE_ONSET = {"paper": .15, "wood": .26, "ground": .23, "metal": .21, "mineral": .33,
                "leather": .25, "rubber": .24, "plastic": .28, "fabric": .16, "glazed": .28}
EFFECT_HINTS = {
    "Rust": "Adds brown oxide and roughens exposed ferrous metal",
    "Dark Oxidation": "Deepens dark pockets at worn seams and coating defects",
    "Pitting": "Increases the depth and shading of fine corrosion pits",
    "Chipped Paint": "Exposes more of the material below broken paint",
    "Darkened Grain": "Darkens exposed wood selectively along its grain",
    "Scratches": "Makes fine abrasion more visible in color and surface relief",
    "Water Stains": "Strengthens mineral or absorbent marks left after drying",
    "Dampness": "Darkens damp patches and changes their reflection",
    "Varnish Failure": "Reduces the coating in worn areas and roughens exposed wood",
    "Water Rings": "Strengthens ring-shaped marks in the finish",
    "Yellowing": "Increases warm discoloration while retaining the original texture",
    "Ink Fading": "Reduces contrast in the artwork in weathered areas",
    "Water Damage": "Strengthens absorbent stains and the drying edge",
    "Wrinkles": "Strengthens fine wrinkle shading, with geometry controlled separately",
    "Torn Fibers": "Increases rough paper fibers at worn edges",
    "Corner Curl Shading": "Darkens curled corners, with geometry controlled separately",
    "Cracks": "Reveals more recessed surface fractures",
    "Patch Repairs": "Increases the separation between old paving and repair patches",
    "Oil Stains": "Deepens localized oil marks and changes their roughness",
    "Efflorescence": "Increases pale mineral crystals around drying areas",
    "Moss": "Adds rough raised growth to sheltered damp areas",
    "Plaster Loss": "Exposes coarse material where the plaster or paint has failed",
    "Timber Patina": "Deepens older wood, especially near joints and in sheltered areas",
    "Moisture Darkening": "Deepens color where moisture enters exposed fibers",
    "Oil Darkening": "Deepens wood where oils collect and are absorbed",
    "Grey Weathering": "Desaturates outdoor fibers exposed to light and rain",
    "Grain Separation": "Deepens localized splits following the grain",
    "Wood Rot": "Breaks down fibers in older wood that stays damp",
}


def shader_group(family):
    for tree in bpy.data.node_groups:
        if tree.get("wk_family") == family and tree.get("wk_graph_version") == VERSION:
            return tree

    g = Graph(f"WeatherKit · {family.title()}")
    g.tree["wk_family"] = family
    g.tree["wk_graph_version"] = VERSION
    for name, (kind, default) in CHANNELS.items():
        g.socket(name, kind, output=True)
        g.socket(name, kind, default=default).hide_value = True
    g.socket("Authored Normal", "NodeSocketBool", default=False).hide_value = True
    g.socket("Mask", output=True)
    g.socket("Coordinates", "NodeSocketVector").hide_value = True
    g.socket("Substrate", "NodeSocketColor", default=pigment("eee7d5"))
    g.socket("Weather Tint", "NodeSocketColor", default=pigment("bc9a62"))
    g.socket("Weather Roughness", default=.76, minimum=0, maximum=1)
    g.socket("Coating Response", default=0.0, minimum=0, maximum=1)
    for name, default, lo, hi in (
        ("On", 1, 0, 1), ("Age", .32, 0, 1), ("Intensity", 1, 0, 2),
        ("Scale", 1, .05, 30), ("Seed", 0, 0, 1000), ("Mask", 1, 0, 1),
        ("Edge Mask", 0, 0, 1),
    ):
        g.socket(name, default=default, minimum=lo, maximum=hi)
    if family == "paper":
        g.socket("Ink Mask", default=0.0, minimum=0, maximum=1,
                 description="White represents ink when using a manual mask")
        g.socket("Bleed Sample", "NodeSocketColor", default=(1, 1, 1, 1)).hide_value = True
        g.socket("Has Bleed Sample", default=0.0, minimum=0, maximum=1).hide_value = True
        g.socket("Stain Center", "NodeSocketVector", default=(.76, .14, 0))
        g.socket("Scorch Center", "NodeSocketVector", default=(1.0, .05, 0))
        g.socket("Fiber Direction", default=2.2, minimum=1, maximum=12)
        g.socket("Board Stock", default=0.0, minimum=0, maximum=1).hide_value = True
        g.socket("Photo Stock", default=0.0, minimum=0, maximum=1).hide_value = True
        g.socket("Fold Position", default=.49, minimum=0, maximum=1)

    effects = PAPER if family == "paper" else SURFACE[family]
    for name in effects:
        g.socket(name, default=0.0, minimum=0, maximum=1,
                 description=EFFECT_HINTS.get(name, f"Increase the shader response for {name.lower()}"))
    g.socket("Blend", default=1.0, minimum=0, maximum=1,
             description="Blend weathering into the original material across all surface channels")
    g.socket("Manual Edge Mask", "NodeSocketBool", default=False)
    if family == "paper":
        g.socket("Manual Ink Mask", "NodeSocketBool", default=False)
        g.socket("Stain Spread", default=1.0, minimum=.25, maximum=2.5)
        g.socket("Attachment Style", default=0.0, minimum=0, maximum=2,
                 description="Tape strip, two fasteners, or pasted perimeter")
    if family in {"metal", "mineral", "wood", "plastic", "leather", "rubber", "ground", "glazed"}:
        g.socket("Contact Strength", default=0.0, minimum=0, maximum=1)
        g.socket("Contact Center", "NodeSocketVector", default=(.84, .08, .50), minimum=0, maximum=1)
        g.socket("Contact Radius", default=.17, minimum=.02, maximum=.5)
        g.socket("Joint Mask", default=0.0, minimum=0, maximum=1)
        g.socket("Moisture Mask", default=0.0, minimum=0, maximum=1)
    if family == "metal":
        g.socket("Painted Metal", default=0.0, minimum=0, maximum=1).hide_value = True
        g.socket("Coating Defect Mask", default=0.0, minimum=0, maximum=1,
                 description="White identifies exposed alloy or existing defects in the original coating")
    if family == "wood":
        g.socket("Outdoor Wood", default=0.0, minimum=0, maximum=1).hide_value = True
        g.socket("Ring Center", "NodeSocketVector", default=(.29, .75, 0), minimum=0, maximum=1)
        g.socket("Ring Radius", default=.037, minimum=.005, maximum=.25,
                 description="Cup radius relative to the width of the tabletop coordinates")
        g.socket("Ring Aspect", default=.65, minimum=.05, maximum=5,
                 description="Tabletop depth divided by width for normalized coordinates")
    if family == "mineral":
        g.socket("Fired Brick", default=0.0, minimum=0, maximum=1).hide_value = True
        g.socket("Brick Variation", default=.5, minimum=0, maximum=1,
                 description="Optional per-brick color variation map. Mid-gray leaves the brick color unchanged")
    if family == "ground":
        g.socket("Paving Joints", default=0.0, minimum=0, maximum=1).hide_value = True
        g.socket("Bitumen", default=0.0, minimum=0, maximum=1).hide_value = True
        g.socket("Manual Puddles", "NodeSocketBool", default=False)
        g.socket("Puddle Mask", default=0.0, minimum=0, maximum=1,
                 description="White marks standing water. Gray makes a damp shoulder around the pool")
    for name, description in zip(CONTROLS, (
        "Strength of the selected environment's exposure effects",
        "Strength of discoloration from environmental deposits",
        "Amount of physical deterioration such as paint loss, cracks and corrosion",
        "Strength of the surface water film and its reflections",
    )):
        g.socket(name, default=.74 if name == "Wetness" else 1.0, minimum=0,
                 maximum=2 if name == "Material Damage" else 1, description=description)
    g.socket("Manual Wetness", "NodeSocketBool", default=False,
             description="Set current surface wetness independently of age and climate")
    g.socket("Preserve Base Color", "NodeSocketBool", default=False)
    g.socket("Texture Detail", default=.72, minimum=0, maximum=1,
             description="Mix in CC0 fine surface details. Zero uses procedural details throughout")
    g.socket("Detail Scale", default=3.2, minimum=.15, maximum=48,
             description="Texture detail tiles across one local Blender unit")
    g.socket("Runoff Height", default=.95, minimum=.15, maximum=1,
             description="Height of an eave, sill or other runoff source in the weathering coordinates")
    for name in DRIVES:
        g.socket(f"Env {name}", default=0.0, minimum=0, maximum=1).hide_value = True
    for name in PIGMENTS:
        g.socket(f"Env {name} Pigment", "NodeSocketColor", default=(.3,.29,.27,1)).hide_value = True
    if family == "metal":
        g.socket("Copper Stock", default=0.0, minimum=0, maximum=1).hide_value = True
    if family == "wood":
        g.socket("Wood Finish", default=0.0, minimum=0, maximum=1).hide_value = True
        g.socket("Painted Wood", default=0.0, minimum=0, maximum=1).hide_value = True
        g.socket("Local Dampness", default=0, minimum=0, maximum=1,
                 description="Add absorbed moisture around pores, joints and vulnerable edges")
        g.socket("Surface Oil", default=0, minimum=0, maximum=1,
                 description="Add localized absorbed oil independently of kitchen or industrial exposure")
        g.socket("Grain Angle", default=0.0, minimum=-180, maximum=180,
                 description="Rotate the weathering grain around local Y")
    for name, description in COLOR_CONTROLS.items():
        g.socket(name, default=1.0, minimum=0, maximum=1, description=description)
    if family in {"wood", "plastic"}:
        g.socket("UV Exposure", default=0, minimum=0, maximum=1,
                 description="Add direct sunlight exposure independently of the environment preset")
    if family == "glazed":
        g.socket("Ceramic Stock", default=0, minimum=0, maximum=1).hide_value = True
    g.socket("Surface Depth", default=1, minimum=0, maximum=3,
             description="Scale physical depth independently of color. Zero retains the authored normals")
    if family == "wood":
        g.socket("Mesh Relief", "NodeSocketBool", default=False).hide_value = True
        g.socket("Wood Displacement", output=True)
    g.socket("Height", output=True)
    g.socket("Layer Enable", output=True)
    g.socket("Layer Color", output=True)
    for field in (*FIELDS, "Puddle", "Oil Film", "Runoff"):
        g.socket(f"Environment {field}", output=True)
    i = g.node("NodeGroupInput").outputs
    o = g.node("NodeGroupOutput").inputs
    m = g.math
    age = m("MINIMUM", m("MAXIMUM", i["Age"], 0), 1.0)
    enabled = m("MULTIPLY", m("MULTIPLY", i["On"], i["Mask"]), i["Blend"])
    dose = m("MULTIPLY", enabled, i["Intensity"])
    amount = m("MINIMUM", m("MULTIPLY", dose, g.ramp(age, .0, .98, .0, 1)), 1.0)
    late = g.ramp(age, DAMAGE_ONSET[family], 1.0, 0, 1, "Substrate loss develops later than dirt")
    damage = m("MULTIPLY", m("MULTIPLY", late, dose), i["Material Damage"])
    seed = g.vec("SCALE", (1.83, -2.37, .617), i["Seed"])
    coordinates = i["Coordinates"]
    if family == "fabric":
        coordinates = g.vec("MULTIPLY", coordinates, (1, 1, 0))
    texture = g.vec("ADD", g.vec("SCALE", coordinates, i["Scale"]), seed)
    contact = handling_zone(g, i)
    env, influence, position = environment_inputs(g, i, family, texture, age, dose, contact)
    arid = m("MULTIPLY", influence, m("MULTIPLY", i["Env Wind Dust"], i["Env Sun"]))

    def strength(name, mask=1.0):
        phase = damage if name in DAMAGE_EFFECTS else amount
        if name in MOISTURE_EFFECTS:
            phase = m("MULTIPLY", phase, m("SUBTRACT", 1, arid))
        if name in {"Ink Fading", "Dye Fading", "Grey Weathering"}:
            phase = m("MULTIPLY", phase, i["Fading"])
        if name == "Sun Bleaching":
            phase = m("MULTIPLY", phase, i["Bleaching"])
        if name in {"Dirt", "Dirt Accumulation"}:
            phase = m("MULTIPLY", phase, i["Dirt Influence"])
        return m("MULTIPLY", m("MULTIPLY", i[name], phase), mask, name)

    if family == "paper":
        channels = paper_channels(g, i, texture, enabled, strength, env)
        corrosion = 0.0
        shape = 0.0
    else:
        channels, corrosion, shape = surface_channels(g, i, family, texture, enabled, strength, env, contact, position)
    channels, height, film = environment_surface(g, i, family, channels, env, damage, enabled, corrosion)
    channels = dict(zip((*CHANNELS, "Mask"), channels))
    channels["Height"] = height
    if family == "wood":
        channels["Wood Displacement"] = m("MULTIPLY",shape,i["Surface Depth"])
    channels["Layer Enable"] = amount
    channels["Layer Color"] = m("MULTIPLY", i["Color Influence"], m("SUBTRACT", 1, i["Preserve Base Color"]))
    channels.update({f"Environment {field}": env[field] for field in FIELDS})
    channels["Environment Film"] = film
    channels["Environment Corrosion"] = corrosion
    for field in ("Puddle", "Oil Film", "Runoff"):
        channels[f"Environment {field}"] = env[field]
    for name, socket in o.items():
        if name:
            g.put(socket, channels[name])
    return g.finish()


def maximum(g, first, *fields):
    for field in fields:
        first = g.math("MAXIMUM", first, field)
    return first


def relief(g, incoming, height, strength, distance):
    node = g.node("ShaderNodeBump", "Weathered surface relief")
    for name, value in (("Normal", incoming), ("Height", height),
                        ("Strength", strength), ("Distance", distance)):
        g.put(node.inputs[name], value)
    return node.outputs[0]


def band(g, field, center, width, label=""):
    return g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", field, center)),
                  0, width, 1, 0, label)


def photo_color(g, color, mask, lift, label):
    luminance = g.node("ShaderNodeRGBToBW", "Keep source luminance detail")
    g.put(luminance.inputs[0], color)
    grey = g.math("ADD", g.math("MULTIPLY", luminance.outputs[0], 1 + lift), lift * .045)
    target = g.color("MIX", .77, color, grey)
    return g.color("MIX", mask, color, target, label)


def uv_exposure(g, i):
    return maximum(g, i["UV Exposure"], g.math("MULTIPLY", i["Environmental Influence"],
                   g.ramp(i["Env Sun"], .28, .89, 0, 1, "Sustained direct sunlight")))


def handling_zone(g, i):
    if "Contact Center" not in i:
        return 0.0
    position = g.vec("SUBTRACT", i["Coordinates"], i["Contact Center"])
    position = g.vec("MULTIPLY", position, (1, .34, 1.24))
    distance = g.vec("DISTANCE", position, (0, 0, 0))
    return g.math("MULTIPLY", i["Contact Strength"],
                  g.ramp(distance, .018, i["Contact Radius"], 1, 0, "Handling zone"))


def environment_inputs(g, i, family, texture, age, dose, contact):
    m = g.math
    coordinates = i["Coordinates"]
    geom = g.node("ShaderNodeNewGeometry", "Exposure and surface orientation").outputs
    flat = g.ramp(g.separate(geom["True Normal"], "Z"), .22, .91)
    local = g.node("ShaderNodeVectorTransform", "Metric surface position")
    local.vector_type = "POINT"
    local.convert_from = "WORLD"
    local.convert_to = "OBJECT"
    g.put(local.inputs["Vector"], geom["Position"])
    sheet = family in {"paper", "fabric"}
    height = g.separate(coordinates, "Y" if sheet or family == "ground" else "Z")
    across = g.separate(coordinates, "X")
    if not sheet:
        side = m("ABSOLUTE", g.separate(geom["True Normal"], "X"))
        across = g.mix(g.ramp(side, .27,.84), across, g.separate(coordinates, "Y"))
    field = g.node("ShaderNodeGroup", "Exposure from climate and use")
    field.node_tree = field_tree()
    influence = i["Environmental Influence"]
    exposure = g.ramp(age, .00, .94, 0, 1, "Environmental exposure over time")
    params = {
        "Coordinate": coordinates, "Texture": texture, "Position": local.outputs["Vector"],
        "Height": height, "Across": across, "Horizontal": flat, "Contact": contact,
        "Joints": i.get("Joint Mask", 0.0), "Runoff Height": i["Runoff Height"],
        "Seed": i["Seed"], "Texture Detail": i["Texture Detail"], "Detail Scale": i["Detail Scale"],
        "Moisture Source": i.get("Moisture Mask", 0.0),
        "Puddle Mask": i.get("Puddle Mask", 0.0), "Manual Puddles": i.get("Manual Puddles", False),
        "Ponding": float(family == "ground"),
        "Age": age, "Coverage": m("MINIMUM", m("MULTIPLY", m("MULTIPLY", dose, exposure), influence), 1.0),
    }
    for name, socket in params.items():
        g.put(field.inputs[name], socket)
    for name in DRIVES:
        g.put(field.inputs[name], i[f"Env {name}"])
    return field.outputs, influence, local.outputs["Vector"]


# Each family has a different relationship between surface film and absorbed material.
ENV_RESPONSE = {
    # absorption, film, dust, oil, salt, biology, light fade, granular relief
    "wood": (.91, .52, .57, .89, .58, .56, .74, .00065),
    "paper": (.93, .06, .57, .64, .36, .55, .81, .00021),
    "metal": (.17, .85, .78, .86, .83, .38, .41, .00076),
    "mineral": (.94, .47, .79, .54, 1.0, .97, .26, .00155),
    "ground": (.84, 1.21, .91, .94, .64, .79, .23, .00094),
    "glazed": (.11, .88, .63, .98, .95, .47, .12, .00042),
    "plastic": (.14, .74, .72, .65, .59, .32, .78, .00027),
    "fabric": (.88, .04, .47, .71, .41, .53, .88, .00032),
    "leather": (.72, .42, .68, .65, .50, .51, .59, .00033),
    "rubber": (.34, .63, .82, .55, .68, .28, .39, .00042),
}


def environment_surface(g, i, family, channels, env, damage, enabled, corrosion):
    m = g.math
    color, rough, metal, normal, coat, mask = channels
    absorb, film_affinity, dusty, oily, salty, organic, uv, distance = ENV_RESPONSE[family]
    if family == "paper":
        film_affinity = g.mix(i["Photo Stock"], film_affinity, .38)
        absorb = g.mix(i["Board Stock"], absorb, 1.0)
    tint = i["Color Influence"]
    organic_detail = env["Organic Detail"]
    grains = env["Oxide Detail"]

    def mul(a, b):
        return m("MULTIPLY", a, b)

    def stain(mode, field, value, label):
        return g.color(mode, mul(field, tint), color, value, label)

    absorbed = mul(mul(env["Water"], absorb), .86)
    wet_source = g.mix(i["Manual Wetness"], env["Film"], enabled, "Inherited or direct wetness")
    wet = mul(wet_source, i["Wetness"])
    film = g.ramp(mul(wet, film_affinity), .039,.55,0,1,"Continuous liquid film")
    pools = 0
    if family == "ground":
        pools = g.ramp(mul(i["Wetness"],env["Puddle"]),.19,.62,0,1,"Standing water core")
        pools = maximum(g,pools,mul(i["Manual Wetness"],g.ramp(wet,.53,.94)))
    dust = mul(mul(env["Dust"], dusty), i["Dirt Influence"])
    sand = mul(mul(env["Sand"],1.0 if family == "ground" else .53), i["Dirt Influence"])
    salt = mul(env["Salts"], salty)
    sun = 0
    if family in {"fabric", "leather"}:
        sun = mul(mul(env["Sun"], uv), mul(i["Fading"], g.ramp(i["Env Sun"], .38,.90,0,.35)))
    stress = mul(mul(env["Dry Failure"], i["Material Damage"]),.81 if family in {"wood","mineral","ground"} else .22)
    if family == "wood":
        sealed = i["Wood Finish"]
        dust = mul(dust, g.mix(sealed, .83, .41))
        salt = mul(salt, g.mix(sealed, .49, .17))
    if family == "paper":
        salt = mul(salt, .25)
    grease = mul(env["Oil"], oily)
    greasy_film = mul(env["Oil Film"], oily)
    soot = mul(mul(env["Soot"], i["Dirt Influence"]),.99 if family in {"glazed","metal","mineral","ground"} else .28)
    growth = mul(env["Growth"], organic)
    mold = mul(env["Mold"],1.36 if family == "mineral" else max(organic,.33))
    slime = mul(env["Slime"],organic)
    exposed = mul(env["Erosion"], damage)
    if family in {"wood","mineral"}:
        if family == "mineral":
            plaster_loss = mul(i["Plaster Loss"], g.ramp(mold,.21,.57,0,.71))
            exposed = maximum(g, exposed, mul(damage, plaster_loss))
            blistering = mul(env["Delamination"],
                             mul(i["Plaster Loss"],g.ramp(damage,.04,.62,.03,1)))
            undercoat = g.color("MIX",env["Oxide Detail"],pigment("8d8376"),pigment("b9ac99"))
            exposed = maximum(g,exposed,mul(blistering,.55))
        else:
            exposed = mul(exposed,g.mix(i["Wood Finish"],.47,.26))
        coat = g.mix(exposed, coat, 0)
        if family == "mineral":
            substrate = g.color("SOFT_LIGHT", .19, i["Substrate"], env["Flake Detail"])
            plaster = mul(exposed, i["Plaster Loss"])
            color = stain("MIX", plaster, substrate, "Exposed underlying material")
            color = stain("MIX", blistering, undercoat, "Exposed plaster between lifted paint edges")
    if family == "ground":
        exposed = mul(exposed,.18)
    if family in {"fabric", "leather"}:
        faded = photo_color(g, color, 1, .12, "Localized light exposure")
        faded = g.color("MIX", .06, faded, i["Env Fade Pigment"])
        color = stain("MIX", sun, faded, "Degraded exposed pigment")
    damp_color = pigment("575951" if family == "ground" else "67645b")
    darkening = i["Darkening"]
    absorb_color = mul(absorbed, .36 if family == "wood" else 1)
    color = stain("MULTIPLY",mul(absorb_color,darkening),damp_color,"Darkening in water-filled pores")
    color = stain("MULTIPLY",mul(mul(film,.33 if family == "ground" else .15),darkening),
                  pigment("878783"),"Surface wetness")
    if family == "mineral":
        color = stain("MULTIPLY",mul(mul(env["Runoff"],.52),darkening),
                      pigment("51534d"),"Dark tracks below drainage points")
    color = stain("MULTIPLY",stress,pigment("726659"),"Dry cracks and brittle finish")
    grease_color = g.color("MIX",i["Env Cooking Vapor"],pigment("241c17"),pigment("a76927"))
    oil_stain = mul(grease, .23 if family == "wood" else 1)
    color = stain("MULTIPLY", mul(oil_stain,darkening), grease_color, "Absorbed oil and oxidized cooking grease")
    discolor = i["Discoloration"]
    if family in {"glazed", "metal"}:
        baked = mul(i["Env Cooking Vapor"],g.ramp(grease,.083,.58,0,.92))
        cooked = g.color("MIX",grains,pigment("563820"),pigment("a47c41"))
        color = stain("MIX",mul(baked,discolor),cooked,"Built-up amber cooking residue")
    color = stain("MIX",mul(soot,discolor),pigment("302d28"),"Carbonaceous deposit")
    powder = g.color("MULTIPLY", .30, i["Env Dust Pigment"], grains)
    thin_dust = g.color("MIX", g.ramp(dust,.09,.76,.13,.64), color, powder)
    color = stain("MIX",mul(dust,discolor),thin_dust,"Dust retained at margins and in recesses")
    drift_color = g.color("MIX",grains,i["Env Dust Pigment"],pigment("c9b99c"))
    color = stain("MIX",mul(sand,discolor),drift_color,"Raised sand drifts and wind ripples")
    crystals = g.color("MIX", grains, pigment("b8b29e"), pigment("e4dfcd"))
    color = stain("MIX",mul(salt,discolor),crystals,"Salt crystals at the evaporation margin")
    tufts = env["Moss Tufts"]
    moss_tips = g.color("MIX", i["Env Biofilm"], i["Env Growth Pigment"], pigment("687b37"))
    living = g.color("MIX", tufts, pigment("263323"), moss_tips)
    color = stain("MIX", mul(growth,discolor), living, "Raised moss cushions and growing tips")
    living_film = g.color("MIX",organic_detail,pigment("2c371e"),pigment("536236"))
    color = stain("MIX",mul(slime,discolor),living_film,"Persistent organic film")
    colony = g.color("MIX", organic_detail, pigment("352f29"), i["Env Growth Pigment"])
    color = stain("MIX", mul(mold,discolor), colony, "Granular mold colonies")
    color = g.color("MIX", i["Preserve Base Color"], color, i["Base Color"], "Preserve original color")

    dry = maximum(g,dust,sand,salt,growth,mold,soot,exposed,stress,mul(sun,.51))
    rough = g.mix(dry, rough, g.ramp(grains,.19,.82,.66,.93), "Loose deposits and disrupted finish")
    polish = mul(env["Abrasion"], .63 if family in {"wood","ground","metal","glazed"} else .21)
    rough = g.mix(polish, rough, .33, "Worn contact roughness")
    liquid = maximum(g, film, mul(greasy_film, .72 if family in {"glazed","metal","ground"} else .26))
    rough = g.mix(mul(liquid,.43),rough,.37,"Underlying binder and wet pores")
    liquid = maximum(g,liquid,mul(slime,.55))
    coat = maximum(g,coat,mul(liquid,.68),mul(pools,.93))
    coat_rough = g.mix(greasy_film, i["Coat Roughness"], .19, "Oily reflections")
    if family == "ground":
        coat_rough = g.mix(film,coat_rough,.21,"Damp asphalt still scatters reflections")
        coat_rough = g.mix(pools,coat_rough,.038,"Smooth standing-water reflection")
    else:
        coat_rough = g.mix(film,coat_rough,.047,"Smooth water reflection")
    geom = g.node("ShaderNodeNewGeometry", "Surface beneath the water film").outputs["Normal"]
    if family == "ground":
        surface = g.vec("SCALE",geom,m("SUBTRACT",1,pools))
        geom = g.vec("ADD",surface,g.combine(z=pools))
        world = g.node("ShaderNodeNewGeometry", "Rain impact in world units").outputs["Position"]
        impact = g.cells(g.vec("MULTIPLY", world, (1,1,0)), 19, label="Scattered drops on standing water")
        rim = mul(g.ramp(impact,.032,.105),g.ramp(impact,.155,.43,1,0))
        waves = mul(rim,m("SINE",mul(impact,56)))
        geom = relief(g,geom,waves,mul(pools,i["Env Rain"]),.000065)
        liquid = maximum(g,liquid,pools)
    dry_normal = g.vec("SCALE", i["Coat Normal"], m("SUBTRACT", 1, liquid))
    wet_normal = g.vec("SCALE", geom, liquid)
    normalize = g.node("ShaderNodeVectorMath", "Normalize the coat normal")
    normalize.operation = "NORMALIZE"
    g.put(normalize.inputs[0],g.vec("ADD", dry_normal, wet_normal))

    moss_height = mul(growth, g.mix(i["Env Biofilm"], .98, 2.65))
    dry_deposit = m("ADD",mul(grains,maximum(g,mul(dust,.28),mul(sand,.76),salt)),
                    m("ADD", mul(tufts,moss_height),mul(organic_detail,mul(mold,.44))))
    height = m("SUBTRACT",dry_deposit,maximum(g,mul(exposed,.44),mul(stress,.33)))
    prior = normal.node.inputs.get("Height") if isinstance(normal, bpy.types.NodeSocket) else None
    reported = m("ADD", height, prior.links[0].from_socket) if prior and prior.is_linked else height
    bump = maximum(g,dust,sand,salt,growth,mold,exposed,stress)
    normal = relief(g,normal,height,bump,mul(distance,i["Surface Depth"]))
    mask = maximum(g, mask, dry, absorbed, liquid, grease, polish, corrosion)
    return (color, rough, metal, normal, coat, coat_rough, normalize.outputs["Vector"], mask), reported, film


def paper_channels(g, i, texture, amount, effect, env):
    m = g.math
    uv = i["Coordinates"]
    flat = g.vec("MULTIPLY", uv, (1, 1, 0))
    x, y = (g.separate(flat, axis) for axis in ("X", "Y"))
    border = m("MINIMUM", m("MINIMUM", x, y),
               m("MINIMUM", m("SUBTRACT", 1, x), m("SUBTRACT", 1, y)))
    clouds = g.noise(texture, 3.7, 3, "Uneven exposure")
    tooth = g.noise(texture, 96, 2, "Fractured fibers")
    islands = g.ramp(g.noise(texture, 11, 2), .30, .72, .20, 1)
    sun = g.ramp(y, .35, .96, .21, 1, "Light reaches the upper sheet")
    fade = m("MULTIPLY", g.ramp(clouds, .27, .68, .28, 1),
             m("MULTIPLY", sun, g.ramp(islands, .22, .92, .51, 1)))
    edge = g.mix(i["Manual Edge Mask"], g.ramp(
        m("ADD", border, m("MULTIPLY", tooth, .012)), .006, .115, 1, 0, "Oxidized margins",
    ), i["Edge Mask"])

    water_center = g.vec("MULTIPLY", i["Stain Center"], (1, 1, 0))
    drift = g.vec("SUBTRACT", flat, water_center)
    drift = g.vec("MULTIPLY", drift, (.92, 1.45, 1))
    water_field = g.vec("DISTANCE", drift, (0, 0, 0))
    water_field = m("DIVIDE", m("ADD", water_field,
                                m("MULTIPLY", m("SUBTRACT", g.noise(texture, 17, 3), .50), .149)),
                    i["Stain Spread"])
    water_pool = g.ramp(water_field, .088, .30, .86, 0, "Soaked fibers")
    tide = band(g, water_field, .226, .019, "Concentrated dried tide line")
    second_tide = m("MULTIPLY", band(g, water_field, .177, .012), islands)
    wet = effect("Water Damage", maximum(g, water_pool, m("MULTIPLY", env["Water"], .48)))
    deposit = effect("Water Damage", maximum(g, tide, m("MULTIPLY", second_tide, .45)))
    fox_warp = g.warp(texture, 52, .018, "Asymmetric foxing spots")
    fox_spores = maximum(g, g.ramp(g.cells(fox_warp, 37), .045, .23, 1, 0),
                         m("MULTIPLY", g.ramp(g.cells(fox_warp, 83), .035, .23, 1, 0), .55))
    fox_colonies = g.ramp(g.noise(texture, 7, 3), .47, .72, .02, 1)
    foxing = effect("Foxing", m("MULTIPLY", fox_spores, maximum(
        g, fox_colonies, m("MULTIPLY", edge, .44), m("MULTIPLY", wet, .62),
    )))

    y_grain = g.combine(1, i["Fiber Direction"], 1)
    grain = g.noise(g.vec("MULTIPLY", texture, y_grain), 128, 2, "Fiber direction")
    fibers = effect("Fibers")
    fold_axis = m("ADD", y, m("MULTIPLY", g.noise(texture, 3, 1), .017))
    fold_dist = m("SUBTRACT", fold_axis, i["Fold Position"])
    fold_continuity = m("MULTIPLY", g.ramp(x, .01, .20, .42, 1), islands)
    fold = effect("Fold Marks", m("MULTIPLY", band(g, fold_dist, .002, .019, "Outer bend"),
                                    fold_continuity))
    fold_trough = effect("Fold Marks", m("MULTIPLY", band(g, fold_dist, -.007, .012, "Compressed crease"),
                                           fold_continuity))
    fold_white = effect("Fold Marks", m("MULTIPLY", band(g, fold_dist, .005, .006), islands))
    wrinkled = g.noise(g.vec("MULTIPLY", texture, (2.5, .72, 1)), 13, 2, "Buckled paper")
    wrinkles = effect("Wrinkles", maximum(g, m("MULTIPLY", wet, .6), edge, .22))
    tears = g.node("ShaderNodeAttribute", "Exposed fibers at the trimmed edge")
    tears.attribute_name = TEAR_ATTRIBUTE
    sheet_edge = g.ramp(border, .001, .017, .63, 0)
    board_edge = m("MULTIPLY",g.ramp(border,.003,.085,1,0),g.ramp(clouds,.33,.70,.04,1))
    rough_edge = maximum(g, tears.outputs["Fac"], g.mix(i["Board Stock"],sheet_edge,board_edge))
    pulp = g.noise(g.vec("MULTIPLY", texture, (1.2, 6.6, 1)), 148, 2)
    tearing = effect("Torn Fibers", m("MULTIPLY", rough_edge, g.ramp(pulp, .35, .71, .25, 1)))
    corner = m("MULTIPLY", maximum(g, m("SUBTRACT", 1, x), x),
               maximum(g, m("SUBTRACT", 1, y), y))
    curl = effect("Corner Curl Shading", g.ramp(corner, .76, .98))
    gum_band = band(g, y, .925, .049, "Pressure-sensitive tape")
    tack_distance = m("MINIMUM", g.vec("DISTANCE", flat, (.13, .925, 0)),
                      g.vec("DISTANCE", flat, (.87, .925, 0)))
    pins = g.ramp(tack_distance, .006, .048, 1, 0, "Mounting point stains")
    adhesive = g.mix(m("GREATER_THAN", i["Attachment Style"], .5), gum_band, pins)
    adhesive = g.mix(m("GREATER_THAN", i["Attachment Style"], 1.5), adhesive,
                     band(g, border, .016, .026))
    gum = effect("Adhesive Residue", m("MULTIPLY", adhesive,
                                     g.ramp(g.noise(texture, 28, 2), .30, .71, .32, 1)))
    scuff = effect("Peel Scuff", m("MULTIPLY", maximum(g, edge, gum), g.ramp(clouds, .37, .76)))
    fingerprint_uv = g.vec("MULTIPLY", g.vec("SUBTRACT", flat, (.85, .235, 0)), (1.28, .82, 1))
    print_radius = g.vec("DISTANCE", fingerprint_uv, (0, 0, 0))
    print_ridges = m("SINE", m("MULTIPLY", print_radius, 875))
    pressure = m("MULTIPLY", band(g, print_radius, .028, .030), g.ramp(tooth, .38, .71))
    fingerprints = effect("Fingerprints", m("MULTIPLY", pressure, g.ramp(print_ridges, .02, .84)))
    scorch_center = g.vec("MULTIPLY", i["Scorch Center"], (1, 1, 0))
    heat = m("ADD", g.vec("DISTANCE", flat, scorch_center),
             m("MULTIPLY", g.noise(texture, 24, 3), .093), "Heat source")
    scorch = effect("Burn Marks", g.ramp(heat, .063, .28, 1, 0))
    char = effect("Burn Marks", g.ramp(heat, .045, .145, 1, 0))

    source = i["Base Color"]
    luma = g.node("ShaderNodeRGBToBW", "Estimate printed coverage")
    g.put(luma.inputs[0], source)
    paper_luma = g.node("ShaderNodeRGBToBW")
    g.put(paper_luma.inputs[0], i["Substrate"])
    relative_luma = m("DIVIDE", luma.outputs[0], m("MAXIMUM", paper_luma.outputs[0], .02))
    ink = g.mix(i["Manual Ink Mask"], g.ramp(relative_luma, .20, .88, .94, 0), i["Ink Mask"])
    exposure = maximum(g, fade, m("MULTIPLY", fold_white, .8), m("MULTIPLY", wet, .50))
    ink_fade = effect("Ink Fading", m("MULTIPLY", m("MULTIPLY", ink, exposure), .31))
    photo_fade = m("MULTIPLY", i["Photo Stock"], effect("Ink Fading", fade))
    dye = g.color("MULTIPLY", photo_fade, source, pigment("ebd9cb"), "Differential dye loss")
    dye = g.color("MIX", m("MULTIPLY", photo_fade, .52), dye, luma.outputs[0])
    color = g.color("MIX", m("MULTIPLY", ink_fade, m("SUBTRACT", 1, i["Photo Stock"])),
                    dye, i["Substrate"], "Faded ink")
    pigment_spread = g.color("DARKEN", 1.0, source, i["Bleed Sample"])
    # Packed or baked artwork can still get local soft staining when it cannot be resampled.
    soft_ink = g.color("MULTIPLY", m("MULTIPLY", ink, tooth), source, pigment("8a7981"))
    pigment_spread = g.color("MIX", i["Has Bleed Sample"], soft_ink, pigment_spread)
    bleed = effect("Ink Bleeding", maximum(g, water_pool, tide))
    color = g.color("MIX", bleed, color, pigment_spread, "Migrated pigment")
    oxidation_zone = maximum(g, m("MULTIPLY", edge, .92), m("MULTIPLY", fade, .58),
                             m("MULTIPLY", wet, .80), m("MULTIPLY", gum, .64))
    oxidation = effect("Yellowing", m("MULTIPLY",i["Discoloration"],
                       m("MULTIPLY", oxidation_zone, m("SUBTRACT", 1, m("MULTIPLY", ink, .60)))))
    glaze = g.color("MIX", .67, (1, 1, 1, 1), i["Weather Tint"])
    color = g.color("MULTIPLY", oxidation, color, glaze, "Cellulose oxidation")
    dark = effect("Edge Darkening", m("MULTIPLY", edge, fade))
    for mask, shade, label in (
        (dark, "ae9375", "Oxidized margin"),
        (wet, "cfaf86", "Absorbed moisture"),
        (deposit, "a77445", "Dried deposit"),
        (foxing, "a37350", "Foxing"),
        (gum, "c3884d", "Adhesive stain"),
        (fingerprints, "a98258", "Handling oils"),
        (fold_trough, "c6ab8a", "Compressed paper fold"),
        (curl, "d7c3a8", "Corner compression"),
        (scorch, "88412b", "Scorched cellulose"),
        (char, "331e18", "Char"),
    ):
        color = g.color("MULTIPLY", m("MULTIPLY", mask, i["Darkening"]), color, pigment(shade), label)
    page_edges = effect("Page Edge Wear", m("MULTIPLY", edge, g.ramp(y, .07, .96, .62, 1)))
    binding = effect("Binding Wear", m("MULTIPLY", g.ramp(corner, .53, .94), islands))
    color = g.color("MULTIPLY", page_edges, color, pigment("ae8152"), "Yellowed fore edge")
    bare_pulp = maximum(g,m("MULTIPLY",maximum(g, scuff, fold_white, binding),g.mix(ink,.48,.13)),
                       m("MULTIPLY",tearing,g.mix(i["Board Stock"],g.mix(ink,.48,.13),.82)))
    color = g.color("MIX", bare_pulp, color, i["Substrate"], "Exposed paper fibers")
    color = g.color("SOFT_LIGHT", m("MULTIPLY", fibers, .32), color, grain, "Paper tooth")
    board_x = m("ADD", g.separate(texture, "X"), m("MULTIPLY", clouds, .018))
    flutes = m("SINE", m("MULTIPLY", board_x, 236), label="Corrugated flute relief")
    board_height = m("ADD", y, m("MULTIPLY", m("SUBTRACT", clouds, .5), .16))
    shipping_dirt = m("MULTIPLY", m("MULTIPLY", i["Board Stock"], i["Dirt Influence"]),
                      effect("Edge Darkening", m("MULTIPLY", g.ramp(board_height, .02, .23, 1, 0), islands)))
    board_water = m("MULTIPLY", i["Board Stock"], effect("Water Damage",
                     m("MULTIPLY", band(g, board_height, .15, .043), g.ramp(clouds, .30, .69))))
    compression = effect("Board Compression", m("MULTIPLY", maximum(g, edge, tide),
                                                  g.ramp(clouds, .34, .65, .24, 1)))
    board = m("MULTIPLY", i["Board Stock"], maximum(g, compression, m("MULTIPLY", wet, .32)))
    color = g.color("MULTIPLY", maximum(g, shipping_dirt, board_water), color,
                    pigment("74543a"), "Damp shipping edge")
    color = g.color("SOFT_LIGHT", board, color, g.ramp(flutes, -1, 1, .25, .74))
    board_shreds = effect("Board Fiber Damage",m("MULTIPLY",i["Board Stock"],m("MULTIPLY",
                          maximum(g,edge,board_water,m("MULTIPLY",board,.83)),g.ramp(pulp,.30,.72,.11,1))))
    color = g.color("SOFT_LIGHT",board_shreds,color,g.ramp(pulp,.29,.76,.18,.87),"Exposed kraft fibers")
    height = m("ADD", m("MULTIPLY", grain, m("MULTIPLY", fibers, .16)), m("SUBTRACT", fold, fold_trough))
    height = m("ADD", height, m("MULTIPLY", wrinkled, m("MULTIPLY", wrinkles, .58)))
    height = m("ADD", height, m("MULTIPLY", pulp, maximum(g, tearing, scuff, char, binding)))
    height = m("ADD", height, m("MULTIPLY", flutes, m("MULTIPLY", board, .53)))
    height = m("SUBTRACT",height,m("MULTIPLY",board_shreds,g.ramp(tooth,.23,.70,.16,.82)))
    rough = maximum(g, deposit, scuff, foxing, tearing, oxidation, char, binding, compression, shipping_dirt,board_shreds,
                    m("MULTIPLY", fibers, .28))
    roughness = g.mix(rough, i["Roughness"], i["Weather Roughness"])
    roughness = g.mix(maximum(g, m("MULTIPLY", gum, .71), m("MULTIPLY", wet, i["Wetness"]),
                             m("MULTIPLY", fingerprints, .42)), roughness, .39, "Damp fibers and residue")
    emulsion = m("MULTIPLY", i["Photo Stock"], maximum(g, wet, scuff))
    coat = g.mix(maximum(g, wet, scuff, char), i["Coat Weight"], i["Coating Response"])
    coat = g.mix(emulsion, coat, 0.0, "Damaged photo emulsion")
    distance = m("MULTIPLY", i["Surface Depth"], g.mix(i["Board Stock"],.0011,.0042))
    normal = relief(g, i["Normal"], height, amount, distance)
    return color, roughness, i["Metallic"], normal, coat, maximum(
        g, rough, wet, gum, dark, bleed, ink_fade, photo_fade, fold, wrinkles, curl, scorch,
        fingerprints, page_edges,
    )


def surface_channels(g, i, family, texture, amount, strength, env, contact, position):
    m = g.math
    source = i["Base Color"]
    color, roughness, metal, coat = source, i["Roughness"], i["Metallic"], i["Coat Weight"]
    coordinate = i["Coordinates"]
    height = g.separate(coordinate, "Z")
    exposure = g.ramp(height, .28, .98, .20, 1, "Exposed upper surface")
    bottom = g.ramp(height, .06, .72, 1, 0, "Wicking near contact")
    pores = g.noise(texture, 7, 3, "Surface condition")
    local = g.ramp(pores, .31, .72, .18, 1, "Uneven use")
    geom = g.node("ShaderNodeNewGeometry")
    # Bevelled corners expose a bevel normal with less alignment to cardinal faces.
    normals = g.node("ShaderNodeVectorTransform")
    normals.vector_type = "NORMAL"
    normals.convert_from = "WORLD"
    normals.convert_to = "OBJECT"
    g.put(normals.inputs["Vector"], geom.outputs["True Normal"])
    local_normal = normals.outputs["Vector"]
    alignment = maximum(g, *(m("ABSOLUTE", g.separate(local_normal, axis))
                             for axis in ("X", "Y", "Z")))
    default_edge = g.ramp(alignment, .76, .99, .84, .03, "Bevel exposure")
    edge = g.mix(i["Manual Edge Mask"], default_edge, i["Edge Mask"])
    streaks = env["Runoff Path"]
    joint, water = i.get("Joint Mask", 0.0), i.get("Moisture Mask", 0.0)
    corrosion = 0.0
    shape = 0.0

    if family == "fabric":
        fabric_y = g.separate(coordinate, "Y")
        light = g.ramp(fabric_y, .09, .93, .30, 1, "Exposed fold")
        wick_zone = g.ramp(fabric_y, .06, .64, 1, 0, "Fabric contact edge")
        fade = strength("Dye Fading", m("MULTIPLY", light, m("MULTIPLY", local, .38)))
        nap = strength("Nap Wear", maximum(g, edge, m("MULTIPLY", local, .55)))
        wick = strength("Wicking", m("MULTIPLY", wick_zone, g.ramp(pores, .37, .66, .14, .59)))
        warp = g.noise(g.vec("MULTIPLY", texture, (4, .15, 4)), 110, 1, "Warp yarns")
        weft = g.noise(g.vec("MULTIPLY", texture, (.15, 4, .15)), 116, 1, "Weft yarns")
        weave = m("MULTIPLY", warp, weft)
        pills = g.ramp(g.cells(texture, 105), .07, .24, 1, 0, "Fiber pills")
        pilling = strength("Pilling", m("MULTIPLY", pills, local))
        color = photo_color(g, source, fade, .24, "Degraded textile dye")
        color = g.color("SOFT_LIGHT", strength("Weave", .40), color, weave)
        color = g.color("MULTIPLY", wick, color, pigment("9a846b"))
        color = g.color("MULTIPLY", m("MULTIPLY", pilling, .27), color, pigment("b6a58b"))
        relief_field = m("ADD", m("MULTIPLY", weave, strength("Weave", .6)), pilling)
        mask = maximum(g, fade, nap, wick, pilling, strength("Weave", .25))
        roughness = g.mix(maximum(g, pilling, fade), roughness, i["Weather Roughness"])
        roughness = g.mix(nap, roughness, .53, "Flattened nap")
        distance = .0007
    elif family == "leather":
        contact = strength("Polished Patina", maximum(g, contact, m("MULTIPLY", edge, .76)))
        hide = g.warp(texture, 54, .018, "Irregular hide grain")
        grain = g.ramp(g.cells(hide, 108, "DISTANCE_TO_EDGE", "Hide grain"), .012, .13)
        dry = strength("Dry Grain", m("MULTIPLY", m("SUBTRACT", 1, contact),
                                      g.ramp(pores, .36, .72, .23, 1)))
        stretch = g.vec("MULTIPLY", hide, (1.1, 4.9, 1.7))
        folds = g.ramp(g.cells(stretch, 12, "DISTANCE_TO_EDGE"), .008, .078, 1, 0)
        flex = strength("Flex Creases", m("MULTIPLY", folds,
                                          maximum(g, m("MULTIPLY", contact, .62),
                                                  m("MULTIPLY", edge, .56), g.ramp(pores, .52, .78))))
        water = strength("Water Marks", m("MULTIPLY", maximum(g, water, bottom),
                                          g.ramp(pores, .34, .69)))
        color = g.color("MULTIPLY", m("MULTIPLY", dry, .24), source, pigment("bca58b"), "Dry hide texture")
        contact_oils = m("MULTIPLY", i["Darkening"], maximum(g, contact, water))
        color = g.color("MULTIPLY", contact_oils, color, pigment("875b40"), "Aged leather patina")
        cracks = strength("Surface Cracking",m("MULTIPLY",
                          g.ramp(g.cells(g.warp(texture,17,.038,"Cracked leather finish"), 24, "DISTANCE_TO_EDGE"),.006,.068,1,0),
                          maximum(g,flex,g.ramp(pores,.40,.73,.07,1))))
        color = g.color("MULTIPLY", maximum(g,flex,cracks), color, pigment("6d4736"))
        roughness = g.mix(maximum(g, dry, flex,cracks), roughness, i["Weather Roughness"])
        roughness = g.mix(contact, roughness, .22, "Polished contact")
        coat = g.mix(contact, coat, i["Coating Response"])
        relief_field = m("SUBTRACT", m("MULTIPLY", grain, m("MULTIPLY", dry, .21)),
                         maximum(g,m("MULTIPLY",flex,.84),cracks))
        mask = maximum(g, contact, dry, flex, water,cracks)
        distance = .0036
    elif family == "rubber":
        contact = strength("Contact Wear", maximum(g, contact, m("MULTIPLY", exposure, local)))
        bloom = strength("Surface Bloom", m("MULTIPLY", g.ramp(pores, .36, .71, .28, 1),
                                            m("SUBTRACT", 1, contact)))
        stretched = g.vec("MULTIPLY", g.warp(texture, 37, .038, "Oxidized rubber"), (2.4, .85, 1.15))
        cracks = g.ramp(g.cells(stretched, 33, "DISTANCE_TO_EDGE"), .004, .037, 1, 0)
        crack = strength("Stress Cracks", m("MULTIPLY", cracks, g.ramp(pores, .45, .75)))
        color = g.color("MIX", m("MULTIPLY",m("MULTIPLY", bloom, .33),i["Discoloration"]),
                        source, i["Weather Tint"], "Migrated wax")
        color = g.color("MULTIPLY", maximum(g, crack, m("MULTIPLY", contact, .75)),
                        color, pigment("77746a"))
        roughness = g.mix(bloom, roughness, i["Weather Roughness"])
        roughness = g.mix(contact, roughness, .42, "Polished tread")
        relief_field = m("MULTIPLY", crack, -1)
        mask = maximum(g, bloom, contact, crack)
        distance = .0011
    elif family == "metal":
        mx, my = (g.separate(coordinate, axis) for axis in "XY")
        top = g.ramp(m("ABSOLUTE", g.separate(local_normal, "Z")), .35,.90)
        side = g.ramp(m("ABSOLUTE", g.separate(local_normal, "X")), .35,.90)
        horiz = g.mix(side,mx,my,"Across the current sheet face")
        face_margin = m("MINIMUM",m("MINIMUM",horiz,m("SUBTRACT",1,horiz)),
                        m("MINIMUM",height,m("SUBTRACT",1,height)))
        top_margin = m("MINIMUM",m("MINIMUM",mx,m("SUBTRACT",1,mx)),
                       m("MINIMUM",my,m("SUBTRACT",1,my)))
        seam_distance = g.mix(top,face_margin,top_margin)
        seam_gaps = g.ramp(g.noise(position, 23, 2, "Breaks in corrosion along seams"),.29,.69,.13,1)
        seam = m("MULTIPLY",i["Painted Metal"],
                 m("MULTIPLY",seam_gaps,g.ramp(seam_distance,.007,.082,1,0)))
        wet_domain = maximum(g, water, joint, m("MULTIPLY", env["Water"], .69),
                             m("MULTIPLY", bottom, .64), m("MULTIPLY", seam, .86),
                             m("MULTIPLY", streaks, .84))
        distress = maximum(g, edge, joint, contact, m("MULTIPLY", wet_domain, .83))
        chip_field = g.mix(i["Texture Detail"], g.noise(g.warp(texture, 23, .046, "Fracture front"), 19, 3),
                           g.ramp(env["Flake Detail"], .21,.79,.69,.32))
        chip_gate = m("SUBTRACT", .72, m("MULTIPLY", distress, .30))
        flakes = g.ramp(chip_field, chip_gate, m("ADD", chip_gate, .11), 0, 1)
        chips = strength("Chipped Paint", m("MULTIPLY", flakes, distress))
        wear = strength("Edge Wear", m("MULTIPLY", maximum(g, edge, contact), local))
        scratches = scratch_field(g, texture, distress, strength)
        exposed = maximum(g, chips, wear, scratches)
        existing_defects = m("MULTIPLY", i["Coating Defect Mask"], i["Painted Metal"])
        bare = g.mix(i["Painted Metal"], 1.0, maximum(g, exposed, existing_defects, m("MULTIPLY", flakes, wear),
                                                    m("MULTIPLY", seam, flakes)))
        rust_domain = m("MULTIPLY", maximum(g, wet_domain, scratches, m("MULTIPLY", edge, .44)), bare)
        crust = env["Oxide Detail"]
        islands = g.ramp(crust, .15, .79, .18, 1)
        rust = strength("Rust", m("MULTIPLY", rust_domain, islands))
        patina = strength("Patina", m("MULTIPLY", maximum(g, wet_domain, m("MULTIPLY", local, .58)), islands))
        reactive = maximum(g, scratches, chips, m("MULTIPLY",existing_defects,flakes),
                           m("MULTIPLY", flakes, maximum(g,seam,joint,edge)),
                           m("MULTIPLY", contact, .49))
        openings = g.ramp(reactive,.035,.59,0,1)
        propagation = g.ramp(maximum(g, m("MULTIPLY", joint,.88), m("MULTIPLY", seam,.61), reactive),
                             .074,.75,0,.81)
        ferrous = m("MULTIPLY", env["Corrosion"], g.mix(i["Painted Metal"],.84,maximum(g,openings,propagation)))
        industrial = g.mix(i["Env Industrial Oil"],2.28,3.85)
        ferrous = strength("Rust",m("MINIMUM",m("MULTIPLY",ferrous,industrial),1.48))
        ferrous = m("MULTIPLY", ferrous, m("SUBTRACT",1,i["Copper Stock"]))
        ferric_front = m("MULTIPLY", ferrous, g.ramp(crust,.26,.72,.19,1))
        # Moisture lingers at chipped folded lips. Oxide at the lip survives in places between the pits.
        lip = g.ramp(seam_distance,.005,.072,1,0,"Folded lip")
        edge_breaks = g.ramp(chip_field,.25,.67,.17,1,"Intermittent exposed paint edge")
        edge_oxide = m("MULTIPLY",i["Painted Metal"], m("MULTIPLY",lip,
                        m("MULTIPLY",edge_breaks, maximum(g,seam_gaps,existing_defects))))
        edge_oxide = strength("Rust",m("MULTIPLY", edge_oxide,
                              g.mix(i["Env Industrial Oil"], 1.44, 5.05)))
        edge_oxide = m("MINIMUM", 1, edge_oxide)
        rust = maximum(g, rust, ferric_front, edge_oxide)
        verdigris = strength("Patina",m("MULTIPLY",env["Corrosion"],g.ramp(crust,.20,.81,.3,1.2)))
        patina = maximum(g,patina,verdigris)
        corrosion = maximum(g, rust, patina)
        pit_cells = g.cells(g.warp(position, 46, .012,"Irregular pitted metal"), 72)
        pits = maximum(g, g.ramp(crust,.12,.34,1,0),g.ramp(pit_cells,.032,.24,1,0))
        pits = strength("Pitting",m("MULTIPLY",pits,
                        maximum(g,corrosion,existing_defects,m("MULTIPLY",wet_domain,.85))))
        primer = m("MULTIPLY", chips, g.ramp(chip_field, .47, .62, 1, 0))
        color = g.color("MIX", primer, source, pigment("8e7161"), "Old primer at chip margins")
        color = g.color("MIX", exposed, color, i["Substrate"], "Exposed alloy")
        oxide_core = g.ramp(crust,.18,.76,.33,.94,"Adherent dark oxide and weathered brown rust")
        oxide = g.color("MIX",oxide_core,pigment("3b2b24"),pigment("885b3f"))
        lip_color = g.color("MIX",crust,pigment("6f4731"),pigment("a56e47"))
        oxide = g.color("MIX",g.ramp(edge_oxide,.03,.44,.0,.91),oxide,lip_color,"Warm rust along chipped lips")
        oxide_edge = g.ramp(m("MULTIPLY",maximum(g,ferric_front,edge_oxide),crust),.24,.83,.0,.58)
        fresh_oxide = g.color("MIX",i["Color Influence"],pigment("aa7d51"),i["Env Oxide Pigment"])
        oxide = g.color("MIX",oxide_edge,oxide,fresh_oxide,"Paler fresh rust in small exposed flakes")
        color = g.color("MIX", rust, color, oxide)
        color = g.color("MIX", patina, color, i["Weather Tint"], "Copper patina")
        pockets = maximum(g, pits, m("MULTIPLY",env["Corrosion"],m("MULTIPLY",joint,flakes)))
        black_pockets = m("MULTIPLY", i["Dark Oxidation"],
                          m("MULTIPLY",pockets,g.ramp(chip_field,.23,.59,.96,.08)))
        color = g.color("MULTIPLY",m("MULTIPLY",pits,.59),color,pigment("564139"),"Exposed pit walls")
        color = g.color("MIX",m("MULTIPLY",black_pockets,i["Darkening"]),color,
                        pigment("241d19"),"Dark oxidation inside pits")
        damp = strength("Dampness", wet_domain)
        color = g.color("MULTIPLY", m("MULTIPLY", damp, i["Darkening"]), color, pigment("aaa093"))
        metal = g.mix(exposed, metal, .92)
        metal = g.mix(corrosion, metal, 0.0, "Oxide is dielectric")
        roughness = g.mix(exposed, roughness, .39)
        oxide_roughness = g.ramp(crust,.12,.84,.69,.91)
        roughness = g.mix(corrosion, roughness, oxide_roughness, "Pitted oxide loses bare-metal gloss")
        roughness = g.mix(m("MULTIPLY", damp, i["Wetness"]), roughness, .29)
        coat = g.mix(maximum(g, exposed, corrosion), coat, 0.0)
        relief_field = m("SUBTRACT", m("MULTIPLY", crust, corrosion),
                         maximum(g, m("MULTIPLY", exposed, .46), pits))
        mask = maximum(g, exposed, corrosion, damp)
        distance = .0048
    elif family == "mineral":
        values = mineral_channels(g, i, texture, height, streaks, pores, edge, joint,
                                  maximum(g, water, m("MULTIPLY", env["Water"], .62)), geom, strength, env, position)
        color, roughness, coat, relief_field, mask = values
        distance = .0063
    elif family == "wood":
        values = wood_channels(g, i, texture, pores, edge, joint, maximum(g, water, env["Water"]), contact, streaks, bottom,
                               exposure, strength, env, geom.outputs["True Normal"], local_normal, position)
        color, roughness, coat, relief_field, mask, shape = values
        distance = .0105
    elif family == "ground":
        values = ground_channels(g, i, texture, coordinate, pores, edge, joint,
                                 maximum(g, water, m("MULTIPLY", env["Water"], .67)), contact, strength, env, position)
        color, roughness, relief_field, mask = values
        coat = g.mix(mask, coat, 0.0)
        distance = .0051
    else:
        scratches = scratch_field(g, texture, pores, strength)
        worn = strength("Edge Wear", m("MULTIPLY", edge, local))
        if family == "glazed":
            deposits = strength("Mineral Deposits", m("MULTIPLY", streaks, local))
            damp = strength("Dampness", m("MULTIPLY", bottom, streaks))
            gleam = maximum(g,edge,m("MULTIPLY",joint,.75),m("MULTIPLY",contact,.60))
            chips = g.ramp(g.cells(g.warp(texture,21,.03,"Broken glaze lips"),13),.09,.40,1,0,
                           "Scattered glaze chips")
            chipped_lip = m("MULTIPLY",maximum(g,edge,joint),chips)
            glaze = strength("Glaze Damage",m("MULTIPLY",i["Ceramic Stock"],maximum(g,
                m("MULTIPLY",gleam,g.ramp(g.noise(texture,24,2),.36,.68,.09,1)),
                fractures(g,texture,12,g.ramp(pores,.41,.74,.04,.58)))))
            rim_wear = strength("Edge Wear",m("MULTIPLY",i["Ceramic Stock"],chipped_lip))
            worn = maximum(g,worn,rim_wear)
            grout = strength("Grout Grime",m("MULTIPLY",i["Ceramic Stock"],m("MULTIPLY",
                maximum(g,joint,m("MULTIPLY",edge,.52)),maximum(g,local,env["Oil"]))))
            color = g.color("MIX", m("MULTIPLY", deposits, i["Discoloration"]), source, i["Weather Tint"])
            color = g.color("MULTIPLY", m("MULTIPLY", damp, i["Darkening"]), color, pigment("b8a895"))
            color = g.color("MIX",glaze,color,i["Substrate"],"Exposed biscuit in chipped glaze")
            color = g.color("MULTIPLY",grout,color,pigment("685336"),"Grease and dirt caught in grout")
            roughness = g.mix(maximum(g, deposits, scratches,glaze,grout), roughness, i["Weather Roughness"])
            roughness = g.mix(m("MULTIPLY", damp, i["Wetness"]), roughness, .08)
            mask = maximum(g, deposits, scratches, damp, worn,glaze,grout)
            worn = maximum(g,worn,glaze)
        else:
            bleach = strength("Sun Bleaching", m("MULTIPLY", uv_exposure(g, i), m("MULTIPLY", exposure, local)))
            yellow = strength("Yellowing", m("MULTIPLY", exposure, g.ramp(pores, .30, .75, .25, 1)))
            polish = strength("Contact Polish", maximum(g, contact, m("MULTIPLY", edge, .59)))
            dirt = strength("Dirt", m("MULTIPLY", maximum(g, joint, water, bottom), local))
            color = photo_color(g, source, bleach, .42, "UV-exposed polymer")
            color = g.color("MULTIPLY", m("MULTIPLY", yellow, i["Discoloration"]), color,
                            pigment("ead5aa"), "Polymer yellowing")
            color = g.color("MULTIPLY", m("MULTIPLY", scratches, .21), color, pigment("b3ada2"))
            color = g.color("MULTIPLY", dirt, color, pigment("908271"))
            roughness = g.mix(maximum(g, bleach, dirt, scratches), roughness, i["Weather Roughness"])
            roughness = g.mix(polish, roughness, .26, "Polished touch points")
            mask = maximum(g, bleach, yellow, polish, dirt, scratches, worn)
        color = g.color("MIX", worn, color, i["Substrate"])
        coat = g.mix(worn, coat, 0.0)
        relief_field = m("MULTIPLY", maximum(g,scratches,worn), -1)
        distance = .0035 if family == "glazed" else .0015
    if family in {"wood", "ground", "metal", "mineral"}:
        distance = g.mix(i["Authored Normal"], distance, m("MULTIPLY",distance,.83))
    normal = relief(g, i["Normal"], relief_field, amount, m("MULTIPLY",distance,i["Surface Depth"]))
    return (color, roughness, metal, normal, coat, mask), corrosion, shape


def scratch_field(g, texture, pores, strength):
    m = g.math
    x, z = g.separate(texture, "X"), g.separate(texture, "Z")
    diagonal = g.combine(m("ADD", x, m("MULTIPLY", z, .23)), g.separate(texture, "Y"), z)
    direction = g.vec("MULTIPLY", diagonal, (13, .83, 2.2))
    hairlines = g.ramp(g.cells(direction, 19, "DISTANCE_TO_EDGE"), .003, .045, 1, 0)
    gouges = g.cells(g.vec("MULTIPLY",diagonal,(7.5,.36,1.8)),7,"DISTANCE_TO_EDGE", "Longer scuffs")
    width = g.ramp(g.noise(texture, 22, 2),.25,.69,.026,.10)
    cuts = g.ramp(gouges,.004,width,1,0)
    short = m("MULTIPLY",hairlines,g.ramp(g.noise(texture,27,2),.40,.70,.02,1))
    long = m("MULTIPLY",cuts,g.ramp(g.noise(texture,8,2),.40,.70,.025,1))
    return strength("Scratches",m("MULTIPLY",maximum(g,short,long),g.ramp(pores,.04,.73,.28,1)))


def fractures(g, texture, scale, zone):
    m = g.math
    warped = g.warp(g.warp(texture, 6.5, .158, "Fracture drift"), 33, .038, "Fracture kinks")
    main_distance = g.cells(warped, scale, "DISTANCE_TO_EDGE")
    width = g.ramp(g.noise(texture, 19, 2), .29, .72, .013, .078, "Variable fracture width")
    main = g.ramp(main_distance, .003, width, 1, 0)
    branches = g.ramp(g.cells(warped, scale * 2.25, "DISTANCE_TO_EDGE"), .001, .027, 1, 0)
    branches = m("MULTIPLY", branches, g.ramp(main_distance, .02, .25, .8, 0))
    return m("MULTIPLY", maximum(g, main, branches), zone)


def mineral_channels(g, i, texture, height, streaks, pores, edge, joint, water, geom, strength, env, position):
    m = g.math
    upward = g.ramp(g.separate(geom.outputs["Normal"], "Z"), .08, .9, 0, 1)
    ao = g.node("ShaderNodeAmbientOcclusion", "Shelter at real joints")
    ao.samples = 6
    ao.inputs["Distance"].default_value = .11
    cavity = maximum(g, joint, m("SUBTRACT", 1, ao.outputs["AO"]))
    micro = g.noise(texture, 96, 3, "Mineral aggregate")
    variation = g.ramp(g.noise(texture, 13, 3), .33, .74, .24, 1)
    seep = g.ramp(g.noise(g.warp(texture, 6.8, .075, "Uneven water supply"), 4.1, 2), .31,.66,.07,1)
    capillary_height = m("ADD", height, m("MULTIPLY", m("SUBTRACT", seep, .43), .32))
    basic_damp = g.ramp(capillary_height,.10,.46,1,0,"Rising damp")
    baseline = m("SUBTRACT",1,m("MULTIPLY",env["Neglect"],.89))
    base_wet = m("MULTIPLY",basic_damp,baseline)
    leak_source = maximum(g, water, m("MULTIPLY", cavity, .76),
                          g.ramp(g.noise(texture, 3.4, 2), .49, .72, .10, .87))
    leak = m("MULTIPLY", m("MULTIPLY", streaks, leak_source), g.ramp(height, .06, .93, .48, 1))
    rain = strength("Rain Streaks", maximum(g, leak, m("MULTIPLY", water, streaks)))
    moisture = maximum(g, water, m("MULTIPLY", base_wet, variation), m("MULTIPLY", cavity, .66),
                       m("MULTIPLY", leak, .65))
    brick = i["Fired Brick"]
    recessed = g.ramp(cavity,.06,.61,.02,1)
    damp_field = g.mix(brick,moisture,maximum(g,water,m("MULTIPLY",recessed,base_wet),m("MULTIPLY",leak,.72)))
    damp = strength("Dampness",damp_field)
    dirt_domain = g.mix(brick,maximum(g,cavity,base_wet,m("MULTIPLY",upward,.68)),
                        maximum(g,recessed,m("MULTIPLY",base_wet,.45)))
    dirt = strength("Dirt", m("MULTIPLY", dirt_domain, variation))
    colonize = m("MULTIPLY", moisture, maximum(g, m("MULTIPLY", cavity, .8), base_wet,
                                               m("MULTIPLY", upward, .34)))
    moss = strength("Moss", m("MULTIPLY", colonize,
                              g.ramp(g.noise(texture, 39, 3), .40, .68, .08, 1)))
    algae = strength("Algae", m("MULTIPLY", moisture, maximum(g, leak, m("MULTIPLY", base_wet, .48))))
    salt_band = band(g, capillary_height, .43, .087, "Interrupted evaporation line")
    blooms = maximum(g,m("MULTIPLY",salt_band,seep),m("MULTIPLY",cavity,.42))
    salt = strength("Efflorescence", m("MULTIPLY", blooms,
                                       g.ramp(micro, .26, .73, .15, 1)))
    crack = strength("Cracks", fractures(g, texture, 5.7, g.ramp(pores, .32,.70,.22,1)))
    wear = strength("Edge Wear", m("MULTIPLY", maximum(g,edge,m("MULTIPLY",recessed,.64)),variation))
    cracked_finish = g.warp(texture, 21, .079, "Brittle fragments at the blister front")
    failure = g.noise(cracked_finish, 9.5, 3)
    facets = g.ramp(g.cells(cracked_finish, 14, "DISTANCE_TO_EDGE"), .013,.12,.07,1)
    weak_bond = m("ADD", failure, m("MULTIPLY",facets,.16))
    stressed = maximum(g, moisture, m("MULTIPLY",cavity,.83))
    threshold = m("SUBTRACT", .77, m("MULTIPLY",stressed,.24))
    loss = strength("Plaster Loss", m("MULTIPLY", stressed,
                                      g.ramp(weak_bond,threshold,m("ADD",threshold,.042))))
    broken_texture = g.warp(texture,31,.019,"Ragged fractured face")
    chip_distance = g.cells(broken_texture,12)
    knocked = g.ramp(chip_distance,.13,.47,1,0,"Sparse craters and chipped faces")
    soon_exposed = maximum(g,m("MULTIPLY",recessed,.93),edge,m("MULTIPLY",env["Erosion"],.86),
                           m("MULTIPLY",g.ramp(pores,.40,.69,.10,1),.81))
    clay_loss = g.ramp(chip_distance,.17,.52,1,0,"Brick faces flake near joints")
    knocked = g.mix(brick,m("MULTIPLY",knocked,soon_exposed),
                    m("MULTIPLY",clay_loss,maximum(g,recessed,edge,.28)))
    spalling = strength("Spalling",knocked)
    mortar = strength("Mortar Erosion",m("MULTIPLY",brick,m("MULTIPLY",recessed,g.ramp(pores,.23,.67,.23,1))))
    fractured = maximum(g,spalling,wear,crack,m("MULTIPLY",g.ramp(pores,.36,.65,.04,1),.94))
    scoured = strength("Aggregate Exposure",m("MULTIPLY",m("SUBTRACT",1,brick),fractured))
    stone_sites = g.warp(position, 31, .019, "Irregular exposed stone")
    chips = g.ramp(g.cells(stone_sites, 39),.062,.43,1,0,"Coarse concrete aggregate")
    pores_in_paste = g.ramp(g.cells(stone_sites,109),.041,.24,1,0,"Pits in worn cement paste")
    variation = m("ADD", m("MULTIPLY",i["Brick Variation"],.72),m("MULTIPLY",variation,.28))
    base = g.color("SOFT_LIGHT",strength("Dirt",m("MULTIPLY",brick,m("SUBTRACT",1,recessed))),
                   i["Base Color"],variation,"Keep brick face variation separate from mortar")
    exposed = g.color("SOFT_LIGHT", .64, i["Substrate"], micro, "Exposed sandy undercoat")
    color = g.color("MULTIPLY", dirt, base, i["Weather Tint"], "Mortar and settled grit")
    joint_stain = strength("Dirt",m("MULTIPLY",recessed,
                           g.ramp(pores,.31,.68,.22,.97)))
    color = g.color("MULTIPLY",m("MULTIPLY",joint_stain,brick),color,pigment("766f60"))
    color = g.color("MIX", maximum(g, loss, m("MULTIPLY", wear, .55)), color, exposed)
    dark = m("MULTIPLY", maximum(g, damp, rain, crack), i["Darkening"])
    color = g.color("MULTIPLY", dark, color, pigment("786b55"))
    broken_clay = g.color("MIX",micro,pigment("583c2e"),pigment("ad7052"))
    broken_mineral = g.color("MULTIPLY",.58,base,g.color("MIX",micro,pigment("807769"),pigment("d6cec1")))
    fractured_face = g.color("MIX",brick,broken_mineral,broken_clay)
    color = g.color("MIX",spalling,color,fractured_face,"Fractured substrate")
    mortar_sand = g.color("MIX",micro,pigment("4f473c"),pigment("96826c"))
    color = g.color("MIX",mortar,color,mortar_sand,"Exposed sand in eroded mortar joints")
    stone_color = g.color("MIX",micro,pigment("49433c"),pigment("c0b4a1"))
    color = g.color("MIX",m("MULTIPLY",scoured,chips),color,stone_color,"Aggregate breaking through worn cement")
    color = g.color("MULTIPLY",m("MULTIPLY",scoured,pores_in_paste),color,pigment("605547"))
    color = g.color("MULTIPLY", algae, color, pigment("687046"), "Wet algae film")
    moss_color = g.color("MIX", micro, pigment("3f4428"), pigment("777957"))
    color = g.color("MIX", moss, color, moss_color)
    crystal_color = m("MULTIPLY", i["Discoloration"], m("MULTIPLY", salt,
                      m("SUBTRACT", 1, m("MULTIPLY", damp, .72))))
    color = g.color("MIX", crystal_color,
                    color, pigment("d1c9b4"), "Dry mineral salts")
    rough = g.mix(maximum(g,dirt,moss,wear,loss,salt,spalling,mortar,scoured,crack),
                  i["Roughness"], i["Weather Roughness"])
    rough = g.mix(mul_wet(g, i, maximum(g, damp, algae)), rough, .46)
    coat = g.mix(maximum(g, loss, wear), i["Coat Weight"], 0)
    deposits = m("MULTIPLY", micro, maximum(g, moss, salt, m("MULTIPLY", loss, .54)))
    raised = m("ADD",deposits,m("MULTIPLY",scoured,m("MULTIPLY",chips,.46)))
    recess = maximum(g,crack,m("MULTIPLY",loss,.72),m("MULTIPLY",spalling,.87),mortar,
                      m("MULTIPLY",scoured,pores_in_paste))
    relief = m("SUBTRACT", raised,recess)
    return color, rough, coat, relief, maximum(g,dirt,damp,rain,moss,algae,salt,crack,loss,wear,spalling,mortar,scoured)


def wood_channels(g, i, texture, pores, edge, joint, water, contact, streaks, bottom, exposure,
                  strength, env, normal, local_normal, position):
    m = g.math

    def mul(a, b):
        return m("MULTIPLY", a, b)

    rotate = g.node("ShaderNodeVectorRotate", "Orient weathered fibers")
    rotate.rotation_type = "AXIS_ANGLE"
    rotate.inputs["Axis"].default_value = (0,1,0)
    g.put(rotate.inputs["Vector"],texture)
    g.put(rotate.inputs["Angle"],m("RADIANS",i["Grain Angle"]))
    wood_space = rotate.outputs[0]
    bent = g.warp(wood_space, 4.1, .084, "Slow grain deviation around knots")
    grain_coords = g.vec("MULTIPLY", bent, (8.3, 8.3, .40))
    latewood = g.noise(grain_coords, 13, 3, "Irregular latewood bands")
    pores_fine = g.noise(g.vec("MULTIPLY", bent, (4.8, 4.8, .3)), 67, 2, "Open wood pores")
    grain = g.ramp(m("ADD", m("MULTIPLY", latewood, .72), m("MULTIPLY", pores_fine, .28)),
                   .33, .69, .10, .88)
    knot_space = g.vec("MULTIPLY", bent, (4.8, 4.1, 1.45))
    knot_distance = g.cells(knot_space, 2.3)
    knot_lines = m("SINE", m("MULTIPLY", knot_distance, 112))
    knot = m("MULTIPLY", g.ramp(knot_distance,.11,.37,1,0), g.ramp(knot_lines,-.52,.81))
    grain = maximum(g, grain, m("MULTIPLY", knot, .46))
    residual = m("SUBTRACT",1,m("MULTIPLY",env["Neglect"],.71))
    saturation = g.ramp(g.noise(bent, 5.8, 2, "Pockets of absorbed water"), .39,.70,.035,1)
    local_damp = m("MULTIPLY",i["Local Dampness"],m("MULTIPLY",saturation,maximum(g,bottom,joint,.76)))
    wet_domain = maximum(g, water, local_damp,
                         m("MULTIPLY",m("MULTIPLY",bottom,residual),maximum(g,.37,streaks)))
    x, y = (g.separate(i["Coordinates"], axis) for axis in "XY")
    end = g.mix(g.ramp(m("ABSOLUTE",m("SINE",m("RADIANS",i["Grain Angle"]))), .30,.8), y, x)
    end_check = g.ramp(m("MINIMUM",end,m("SUBTRACT",1,end)), .035,.30,1,.04)
    rim = m("MINIMUM",m("MINIMUM",x,m("SUBTRACT",1,x)),m("MINIMUM",y,m("SUBTRACT",1,y)))
    top = g.ramp(g.separate(normal,"Z"), .36,.91)
    side = mul(i["Wood Finish"], g.ramp(m("ABSOLUTE", g.separate(local_normal, "Z")), .16, .88, 1, 0))
    edge = maximum(g,edge,mul(top,g.ramp(rim,.008,.12,1,0)))
    damage_zone = maximum(g, contact, edge, joint, m("MULTIPLY", bottom, .86),
                          m("MULTIPLY", wet_domain, .82), m("MULTIPLY", exposure, .19))
    flakes = g.noise(g.warp(texture, 22, .043, "Paint flake boundaries"), 16, 3, "Detached paint islands")
    flakes = g.mix(m("MULTIPLY",i["Texture Detail"],.35), flakes, m("SUBTRACT",1,env["Flake Detail"]))
    threshold = m("SUBTRACT", .72, m("MULTIPLY", damage_zone, .34))
    lift = g.ramp(flakes, threshold, m("ADD", threshold, .081))
    chipped = strength("Chipped Paint", m("MULTIPLY", lift, g.ramp(damage_zone, .04, .78, .27, 1)))
    primer = strength("Chipped Paint", m("MULTIPLY", band(g, flakes, threshold, .080), damage_zone))
    touch = strength("Touch Wear", maximum(g, contact, m("MULTIPLY", edge, .66)))
    worn = strength("Edge Wear", mul(edge,g.ramp(g.noise(bent, 27, 2),.36,.70,.08,1)))
    along_grain = g.vec("MULTIPLY", bent, (3.3, 3.3, .39))
    scores = g.ramp(g.cells(along_grain, 27), .017, .105, 1, 0, "Fine directional score marks")
    scoring_zone = maximum(g,contact,mul(edge,.72),mul(joint,.43),mul(g.ramp(pores,.43,.69,.04,1),.66))
    directional = strength("Scratches",m("MULTIPLY",scores,scoring_zone))
    scratches = maximum(g, directional, scratch_field(g,wood_space,scoring_zone,strength))
    exposed = maximum(g, chipped, m("MULTIPLY", worn, .52), m("MULTIPLY", scratches, .44))
    uv = uv_exposure(g, i)
    bleach = strength("Sun Bleaching", m("MULTIPLY", uv,
                      m("MULTIPLY", exposure, g.ramp(pores, .29,.70,.42,1))))
    spot = g.cells(g.warp(wood_space, 11.4, .036, "Water edges follow open grain"), 5)
    drying = band(g, spot, .36, .058, "Localized drying edge")
    stains = strength("Water Stains",mul(wet_domain,maximum(g, drying,mul(g.ramp(pores,.31,.76,.26,1),.78))))
    dark = strength("Darkened Grain", m("MULTIPLY", maximum(g, wet_domain, joint, m("MULTIPLY", grain, .72)),
                                        g.ramp(grain, .24, .76, .24, 1)))
    finish_loss = maximum(g, contact,mul(edge,.86),mul(wet_domain,.86),mul(drying,.56),mul(saturation,.51))
    varnish = strength("Varnish Failure", mul(finish_loss,g.ramp(flakes,.37,.64,.17,1)))
    reach = mul(top,i["Wood Finish"])
    ring_xy = g.vec("MULTIPLY",g.vec("SUBTRACT",i["Coordinates"],i["Ring Center"]),
                   g.combine(1,i["Ring Aspect"],0))
    first = g.vec("DISTANCE",ring_xy,(0,0,0))
    second = g.vec("DISTANCE",g.vec("ADD",ring_xy,(.047,-.019,0)),(0,0,0))
    interruption = g.ramp(pores,.30,.69,.17,1,"Interrupted cup rim")
    rims = maximum(g,band(g,first,i["Ring Radius"],.0028),
                   m("MULTIPLY",band(g,second,m("MULTIPLY",i["Ring Radius"],1.07),.0022),.38))
    rings = strength("Water Rings",m("MULTIPLY",reach,m("MULTIPLY",rims,interruption)))
    impact_zone = maximum(g,mul(edge,.94),contact,mul(top,g.ramp(pores,.36,.68,.09,.53)))
    small = g.ramp(g.cells(position, 17),.047,.23,1,0,"Small impact dents")
    larger = g.ramp(g.cells(g.vec("MULTIPLY",position,(1,1.37,1)), 6.4),.019,.16,1,0,"Occasional deeper impressions")
    dents = strength("Small Dents",mul(impact_zone,maximum(g,mul(small,.56),larger)))
    grease_zone = maximum(g,m("MULTIPLY",contact,.68),m("MULTIPLY",env["Oil"],1.65))
    grease = strength("Grease Marks",m("MULTIPLY",reach,m("MULTIPLY",grease_zone,g.ramp(pores,.46,.65,.03,1))))
    check_space = g.vec("MULTIPLY", g.warp(wood_space, 9.3, .014, "Wandering fibers"), (5.3,5.3,.39))
    fissures = g.cells(check_space, 7.2, "DISTANCE_TO_EDGE", "Fine longitudinal checks")
    breaks = g.ramp(g.noise(wood_space, 11, 2, "Interrupted checks"), .29,.67,.07,1)
    internal_stress = mul(g.ramp(i["Age"],.52,1,0,.87),g.ramp(pores,.33,.67,.14,1))
    stressed = maximum(g, damage_zone,internal_stress,mul(end_check,.88))
    fine_check = mul(g.ramp(fissures,.007,.075,1,0),breaks)
    split_space = g.vec("MULTIPLY", g.warp(wood_space, 5.8, .017, "Bent split lips"), (4.1,4.1,.31))
    split_distance = g.cells(split_space,4.2,label="Long tapered split cavities")
    width = g.ramp(strength("Cracks"),.19,1,.13,.37)
    long_split = g.ramp(split_distance,.075,width,1,0)
    long_split = mul(mul(long_split,stressed),g.ramp(breaks,.24,.73,.09,1))
    # Checks break into short pockets on the narrow edges of finished boards.
    side_breaks = g.ramp(g.noise(position, 16, 2), .36, .69, .10, .86, "Interrupted side checks")
    fissure = strength("Cracks", mul(fine_check, mul(stressed, g.mix(side, 1, mul(side_breaks, .52)))))
    split = strength("Cracks", mul(long_split, g.mix(side, 1, side_breaks)))
    lifted_grain = mul(g.ramp(fissures,.016,.054),g.ramp(fissures,.062,.19,1,0))
    separation = strength("Grain Separation",mul(mul(lifted_grain,breaks),stressed))
    rot_habitat = maximum(g, env["Water"], mul(wet_domain, .72), mul(env["Mold"], .82))
    decay = g.ramp(g.cells(g.vec("MULTIPLY", bent, (1.46,1.46,.69)),4.7),.14,.55,1,0)
    cavities = g.ramp(g.cells(check_space, 13), .04,.33,1,.14)
    rot_zone = mul(g.ramp(rot_habitat,.09,.51,0,1),decay)
    rot = strength("Wood Rot",mul(rot_zone,maximum(g,cavities,grain,.52)))
    erosion = strength("Surface Erosion",mul(g.ramp(pores,.38,.69,.04,1),maximum(g,edge,mul(stressed,.87))))
    grain_relief = strength("Grain Relief",mul(mul(grain,g.mix(side,1,.43)),maximum(g,exposed,separation,.29)))

    shade = maximum(g,mul(env["Timber Patina"],1.77),mul(joint,.73),
                    mul(g.ramp(pores,.25,.73,.39,1),g.mix(i["Wood Finish"],.68,.91)))
    intact_paint = g.mix(i["Painted Wood"],1,maximum(g,chipped,.17))
    exposed_age = mul(mul(shade,intact_paint),g.ramp(grain,.15,.80,.72,1))
    patina = strength("Timber Patina", m("MINIMUM",1,mul(exposed_age,1.29)))
    wet_fibers = strength("Moisture Darkening",mul(wet_domain,g.ramp(grain,.16,.76,.41,1)))
    oil_sites = g.ramp(g.noise(bent, 7.4, 2, "Oil migrates along porous grain"),.37,.69,.05,1)
    absorbed_oil = maximum(g,mul(i["Surface Oil"],oil_sites),mul(env["Oil"],1.53),mul(grease,.91),mul(contact,.23))
    oil = strength("Oil Darkening",mul(absorbed_oil,g.ramp(grain,.19,.76,.46,1)))
    dry_face = m("SUBTRACT",1,mul(wet_domain,.83))
    exposed_stock = g.mix(i["Outdoor Wood"], .88, 1)
    silvered = strength("Grey Weathering",mul(mul(uv,dry_face),mul(exposed_stock,g.ramp(grain,.25,.76,.34,1))))
    color = photo_color(g,i["Base Color"],silvered,.14,"Grey weathered surface fibers")
    color = photo_color(g,color,bleach,.71,"UV-bleached fibers and finish")

    # Only a paint chip replaces the underlying color. Wear on clear coats retains the source grain.
    substrate = g.color("MIX", grain, i["Substrate"], pigment("6c5039"), "Exposed earlywood and latewood")
    primed = g.color("MIX", .67, substrate, pigment("ad9277"))
    color = g.color("MIX",mul(primer,.41),color,primed,"Primer at broken paint edges")
    color = g.color("MIX",chipped,color,substrate,"Raw wood exposed through paint")
    color = g.color("SOFT_LIGHT",mul(grain_relief,.32),color,latewood)
    fibers = maximum(g,mul(separation,.68),mul(erosion,.77),mul(worn,.64))
    color = g.color("SOFT_LIGHT",mul(fibers,.74),color,g.ramp(pores_fine,.24,.78,.17,.86),"Eroded fiber walls")
    color = g.color("MULTIPLY",mul(varnish,.53),color,pigment("c3ab90"),"Broken varnish islands")
    color = g.color("MIX",mul(scratches,.61),color,g.color("SCREEN",.28,color,pigment("8d6945")),"Scraped fibers")
    darkening = i["Darkening"]
    old_finish = g.color("MIX", latewood,pigment("653e28"),pigment("a5764f"))
    color = g.color("MULTIPLY",mul(maximum(g,patina,mul(dark,.66)),darkening),color,old_finish,"Warm timber patina")
    color = g.color("MULTIPLY",mul(maximum(g,stains,wet_fibers,mul(rings,.86)),darkening),
                    color,pigment("654a35"),"Moisture absorbed by the wood")
    color = g.color("MULTIPLY",mul(maximum(g,oil,mul(touch,.47)),darkening),color,pigment("66442d"),"Oxidized oils")
    recess_pigment = g.color("MIX", side, pigment("2e2118"), pigment("735343"))
    color = g.color("MULTIPLY",maximum(g,split,fissure,mul(rot,.94),mul(dents,.33)),
                    color,recess_pigment,"Shadowed checks, pits and impacts")

    loss = maximum(g, exposed,varnish,rot,separation,erosion,mul(split,.85))
    rough = g.mix(loss, i["Roughness"], g.mix(pores_fine,i["Weather Roughness"],.94))
    rough = g.mix(mul(bleach,.21),rough,.83,"Chalked fibers in direct sunlight")
    rough = g.mix(maximum(g,mul(touch,.92),mul_wet(g,i,mul(stains,.76))), rough, .26)
    rough = g.mix(mul(rings,.52),rough,.68,"Clouded finish at cup edges")
    rough = g.mix(mul(oil,.64),rough,.29,"Smoother oil-darkened contact areas")
    finish_wear = maximum(g,loss,mul(rings,.53),mul(patina,.65))
    coat = g.mix(finish_wear, i["Coat Weight"], 0, "Edge and finish loss")
    coat = maximum(g, coat, mul(touch,mul(i["Wood Finish"],.19)))
    shape = m("MULTIPLY", maximum(g,mul(split,.91),mul(rot,.68),mul(dents,.36),mul(worn,.42)), -.026)
    raised = m("ADD",mul(grain_relief,.62),mul(fibers,g.ramp(pores_fine,.29,.75,.09,.67)))
    relief = m("SUBTRACT", raised, maximum(g,mul(split,g.mix(i["Mesh Relief"],.67,.22)),fissure,
               mul(chipped,.64),scratches,mul(dents,g.mix(i["Mesh Relief"],1,.58)),mul(rot,g.mix(i["Mesh Relief"],.76,.43))))
    side_finish = mul(side, maximum(g, worn, varnish, mul(grain_relief, .64), split))
    rough = g.mix(side_finish, rough, .67, "Worn satin finish on the board edge")
    coat = mul(coat, m("SUBTRACT", 1, mul(side_finish, .72)))
    relief = mul(relief, g.mix(side, 1, .10, "Shallower relief on the board edge"))
    shape = mul(shape, g.mix(side, 1, .065))
    return color, rough, coat, relief, maximum(g, exposed, dark, bleach, silvered, stains, varnish, split,
                                              grain_relief,rings,grease,dents,patina,wet_fibers,oil,rot,separation,erosion), shape


def ground_channels(g, i, texture, coordinate, pores, edge, joint, water, contact, strength, env, position):
    m = g.math

    def mul(a, b):
        return m("MULTIPLY", a, b)

    asphalt = i["Bitumen"]
    x, y = (g.separate(coordinate, axis) for axis in "XY")
    across = m("MINIMUM", x, m("SUBTRACT", 1, x))
    bounds = m("MINIMUM", across, m("MINIMUM", y, m("SUBTRACT", 1, y)))
    curb = g.ramp(across, .022, .144, 1, 0, "Damp gutter and accumulated debris")
    perimeter = g.ramp(bounds, .011, .16, 1, 0)
    warped = g.warp(texture, 18, .031, "Irregular paver wear")
    joints_auto = g.ramp(g.cells(g.vec("MULTIPLY", warped, (1.8, .86, .1)), 12, "DISTANCE_TO_EDGE"),
                         .003, .031, 1, 0)
    joints = maximum(g, joint, mul(i["Paving Joints"],joints_auto))
    crack_map, road_patch, road_seam, aggregate, stones, ravel = pavement_details(
        g,position,coordinate,i["Age"],i["Seed"],
    )
    paver_crack = fractures(g, warped, 7.0, g.ramp(pores, .43,.73, .012,.77))
    crack = strength("Cracks", g.mix(asphalt,mul(paver_crack,.84),crack_map))
    paver_patch_xy = g.vec("MULTIPLY",g.vec("SUBTRACT",coordinate,(.66,.62,0)),(1.14,.83,0))
    paver_patch = m("ADD",g.vec("DISTANCE",paver_patch_xy,(0,0,0)),mul(pores,.048))
    replacements = g.ramp(strength("Patch Repairs"),0,.93,0,1,"Replacement sets appear at heavier wear")
    paver_fill = mul(replacements,g.ramp(paver_patch,.110,.152,1,0))
    repair = g.mix(asphalt,paver_fill,strength("Patch Repairs",road_patch))
    paver_seam = maximum(g,strength("Patch Repairs",mul(joints,.40)),
                         mul(replacements,band(g,paver_patch,.149,.011)))
    seam = g.mix(asphalt,paver_seam,strength("Patch Repairs",road_seam))
    damp_zone = maximum(g, water, mul(curb,maximum(g, .12,mul(pores,.47))), mul(joints,.34))
    damp = strength("Dampness",damp_zone)
    rim = strength("Water Stains",mul(env["Drying Edge"],maximum(g,curb,water,.28)))
    wear_path = band(g, across, .232, .093, "Wheel paths follow the lane")
    rolling = strength("Tire Wear",mul(wear_path,g.ramp(pores,.30,.70,.26,1)))
    foot = strength("Foot Traffic",mul(maximum(g,band(g,x,.51,.22),contact),m("SUBTRACT",1,mul(joints,.76))))
    catch = maximum(g,mul(curb,.93),mul(joints,.94),mul(perimeter,.58))
    dirt = strength("Dirt Accumulation",mul(catch,g.ramp(pores,.34,.73,.20,1)))
    fretting = strength("Chipped Edges",mul(maximum(g,mul(edge,.70),joints,mul(curb,.59)),
                                          g.ramp(aggregate,.18,.75,.11,1)))
    loose_stone = mul(g.ramp(aggregate,.25,.79,0,1),strength("Chipped Edges",mul(ravel,.47)))
    binder = strength("Binder Loss",mul(asphalt,maximum(g,ravel,mul(g.ramp(pores,.39,.72,.15,1),.68))))
    exposed_grit = mul(asphalt,maximum(g,mul(rolling,ravel),mul(fretting,ravel),mul(crack,.52),loose_stone,binder))
    oil_cell = g.vec("MULTIPLY",g.vec("SUBTRACT",coordinate,(.43,.345,0)),(1,3.3,0))
    oil_d = m("ADD",g.vec("DISTANCE",oil_cell,(0,0,0)),mul(pores,.028))
    oil = strength("Oil Stains",g.ramp(oil_d,.026,.121,.83,0))
    habitat = mul(maximum(g,joints,mul(curb,.81)),maximum(g,water,mul(env["Growth"],1.67)))
    foliage = g.ramp(env["Organic Detail"],.27,.66,.04,1)
    moss = strength("Moss",mul(habitat,foliage))
    growth = strength("Joint Growth",mul(joints,mul(maximum(g,mul(habitat,.91),water),foliage)))

    renewed_paving = g.color("MULTIPLY",mul(repair,.38),i["Base Color"],i["Weather Tint"])
    renewed_asphalt = g.color("MULTIPLY",repair,i["Base Color"],pigment("6b6b66"))
    color = g.color("MIX",asphalt,renewed_paving,renewed_asphalt,"Replacement paving or resurfaced bitumen")
    color = g.color("MIX",mul(exposed_grit,aggregate),color,stones,"Worn binder exposes stones")
    color = g.color("MULTIPLY",mul(fretting,m("SUBTRACT",1,asphalt)),color,pigment("b0a499"))
    dry_seam = maximum(g,mul(seam,.65),mul(crack,.82))
    color = g.color("MULTIPLY",maximum(g,dry_seam,crack),color,pigment("28292a"),"Recessed fissures and repair seams")
    color = g.color("MIX",mul(dirt,.63),color,pigment("53493b"),"Grit trapped along the curb and joints")
    color = g.color("MULTIPLY",mul(maximum(g,mul(damp,.76),oil),i["Darkening"]),
                    color,pigment("565650"),"Water and oil in the binder")
    color = g.color("MULTIPLY",mul(rim,.49),color,pigment("746857"),"Evaporation marks")
    living = g.color("MIX",env["Organic Detail"],pigment("303c24"),pigment("68764b"))
    color = g.color("MIX",maximum(g,growth,moss),color,living)
    wear = maximum(g,dirt,moss,growth,fretting,exposed_grit)
    rough = g.mix(wear,i["Roughness"],i["Weather Roughness"])
    rough = g.mix(mul(repair,.62),rough,.86)
    rough = g.mix(maximum(g,mul(rolling,.57),mul(foot,.49)),rough,g.mix(asphalt,.40,.63))
    rough = g.mix(maximum(g,mul(mul_wet(g,i,damp),.49),mul(oil,.72)),rough,.40,"Moist binder retains texture")
    broken = maximum(g,crack,mul(seam,.54),mul(growth,.58),mul(binder,m("SUBTRACT",1,aggregate)))
    relief = m("SUBTRACT",mul(aggregate,maximum(g,moss,mul(exposed_grit,.74),mul(repair,.38))),broken)
    return color,rough,relief,maximum(g,wear,repair,dry_seam,rolling,foot,damp,rim,oil,growth)


def mul_wet(g, i, damp):
    return g.math("MULTIPLY", damp, i["Wetness"])
