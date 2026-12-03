from dataclasses import dataclass
from difflib import get_close_matches
import re

from .graph import pigment
from .environments import ENVIRONMENTS as ENVIRONMENTS
from .environments import environment_values


PAPER = (
    "Yellowing", "Edge Darkening", "Ink Fading", "Ink Bleeding", "Water Damage",
    "Foxing", "Fibers", "Fold Marks", "Wrinkles", "Torn Fibers", "Corner Curl Shading",
    "Adhesive Residue", "Peel Scuff", "Burn Marks",
    "Fingerprints", "Page Edge Wear", "Binding Wear", "Board Compression", "Board Fiber Damage",
)
SURFACE = {
    "fabric": ("Dye Fading", "Nap Wear", "Wicking", "Weave", "Pilling"),
    "leather": ("Polished Patina", "Dry Grain", "Flex Creases", "Water Marks", "Surface Cracking"),
    "rubber": ("Surface Bloom", "Contact Wear", "Stress Cracks"),
    "wood": ("Sun Bleaching", "Grain Relief", "Water Stains", "Edge Wear", "Chipped Paint", "Cracks",
             "Scratches", "Darkened Grain", "Touch Wear", "Varnish Failure", "Water Rings", "Small Dents",
             "Grease Marks", "Timber Patina", "Moisture Darkening", "Oil Darkening", "Grey Weathering",
             "Grain Separation", "Wood Rot", "Surface Erosion"),
    "mineral": ("Dirt", "Rain Streaks", "Moss", "Dampness", "Cracks", "Edge Wear",
                "Efflorescence", "Plaster Loss", "Algae", "Spalling", "Mortar Erosion", "Aggregate Exposure"),
    "metal": ("Rust", "Patina", "Chipped Paint", "Edge Wear", "Scratches", "Dampness",
              "Dark Oxidation", "Pitting"),
    "glazed": ("Mineral Deposits", "Scratches", "Dampness", "Edge Wear", "Glaze Damage", "Grout Grime"),
    "plastic": ("Sun Bleaching", "Scratches", "Edge Wear", "Dirt", "Yellowing", "Contact Polish"),
    "ground": ("Cracks", "Patch Repairs", "Chipped Edges", "Dirt Accumulation", "Tire Wear",
               "Foot Traffic", "Dampness", "Water Stains", "Oil Stains", "Moss", "Joint Growth", "Binder Loss"),
}

EXTRA_EFFECTS = {
    "sticky_note": {"Fingerprints": .28},
    "wall_notice": {"Fingerprints": .22},
    "poster": {"Fingerprints": .15},
    "newspaper": {"Fingerprints": .32},
    "book": {"Fingerprints": .27, "Page Edge Wear": .57, "Binding Wear": .52},
    "document": {"Fingerprints": .29},
    "photo": {"Fingerprints": .46},
    "label": {"Fingerprints": .16},
    "cardboard": {"Fingerprints": .13, "Board Compression": .60, "Board Fiber Damage": .54},
    "leather": {"Surface Cracking": .42},
    "painted_wood": {"Scratches": .48, "Darkened Grain": .39, "Touch Wear": .60, "Varnish Failure": .38,
                     "Timber Patina": .38, "Moisture Darkening": .54, "Grain Separation": .29, "Wood Rot": .16},
    "natural_wood": {"Scratches": .42, "Darkened Grain": .59, "Touch Wear": .32, "Varnish Failure": .14,
                     "Timber Patina": .53, "Moisture Darkening": .60, "Oil Darkening": .34, "Grain Separation": .49,
                     "Wood Rot": .21, "Surface Erosion": .30},
    "outdoor_wood": {"Scratches": .35, "Darkened Grain": .72, "Touch Wear": .18, "Varnish Failure": .40,
                     "Timber Patina": .88, "Moisture Darkening": .78, "Grey Weathering": .62,
                     "Grain Separation": .78, "Wood Rot": .48, "Surface Erosion": .45},
    "interior_wood": {"Scratches": .72, "Darkened Grain": .70, "Touch Wear": .82, "Varnish Failure": .83,
                      "Water Rings": .77, "Small Dents": .55, "Grease Marks": .45, "Timber Patina": .80,
                      "Moisture Darkening": .63, "Oil Darkening": .68, "Grain Separation": .39, "Wood Rot": .10,
                      "Surface Erosion": .25},
    "concrete": {"Efflorescence": .59, "Algae": .42, "Aggregate Exposure": .49},
    "brick": {"Efflorescence": .62, "Algae": .56, "Spalling": .74, "Mortar Erosion": .53},
    "asphalt": {"Binder Loss": .44},
    "ceramic": {"Glaze Damage": .43, "Grout Grime": .55},
    "plaster": {"Efflorescence": .48, "Plaster Loss": .89, "Algae": .44},
    "stone": {"Efflorescence": .36, "Algae": .59, "Aggregate Exposure": .27},
    "painted_metal": {"Dark Oxidation": .67, "Pitting": .70},
    "steel": {"Dark Oxidation": .79, "Pitting": .76},
    "copper": {"Dark Oxidation": .45, "Pitting": .29},
    "plastic": {"Yellowing": .61, "Contact Polish": .45},
}


@dataclass(frozen=True)
class Profile:
    label: str
    family: str
    effects: dict
    substrate: tuple
    age_tint: tuple
    roughness: float = .72
    coat: float = 0.0


def paper(label, substrate, tint, weights, roughness=.76, coat=0.0):
    return Profile(label, "paper", dict(zip(PAPER, weights)),
                   pigment(substrate), pigment(tint), roughness, coat)


def surface(label, family, substrate, tint, weights, roughness, coat=0.0):
    return Profile(label, family, dict(zip(SURFACE[family], weights)),
                   pigment(substrate), pigment(tint), roughness, coat)


PROFILES = {
    "sticky_note": paper("Sticky Note", "f6da88", "d2aa55", (.36,.36,.22,.25,.24,.11,.38,.16,.32,.12,.24,.57,.13,0)),
    "wall_notice": paper("Wall Notice", "eee7d5", "bc9a62", (.67,.5,.38,.29,.48,.32,.35,.35,.37,.24,.38,.27,.38,0)),
    "poster": paper("Poster", "f0e9d8", "cfaf77", (.50,.47,.44,.23,.44,.14,.29,.18,.35,.45,.38,.53,.72,0), .59, .10),
    "newspaper": paper("Newspaper", "e7e2d4", "aa7c42", (.95,.67,.29,.34,.52,.53,.57,.65,.40,.43,.27,.03,.08,0), .84),
    "book": paper("Book Paper", "eae1cd", "c39b62", (.80,.70,.21,.17,.23,.58,.50,.25,.15,.16,.21,0,0,0), .78),
    "document": paper("Document", "f0ede2", "bf9b61", (.59,.45,.23,.25,.38,.44,.38,.52,.22,.17,.27,.05,.07,0)),
    "photo": paper("Aged Photograph", "f2ede3", "d1b994", (.39,.37,.52,.09,.28,.18,.06,.17,.14,.14,.18,.14,.41,0), .38,.32),
    "label": paper("Paper Label", "eee4cb", "d3ae64", (.50,.46,.35,.15,.30,.17,.33,.12,.24,.32,.38,.63,.54,0), .62,.08),
    "cardboard": paper("Kraft Cardboard", "b59161", "967044", (.44,.47,.29,.15,.70,.12,.79,.40,.22,.53,.08,.38,.35,0), .91),
    "fabric": surface("Woven Fabric", "fabric", "6b7670", "aba58d", (.66,.51,.53,.72,.48), .86),
    "canvas": surface("Canvas", "fabric", "b6a484", "c6bb9f", (.50,.37,.70,.95,.31), .89),
    "leather": surface("Vegetable-Tanned Leather", "leather", "7b4937", "b2835e", (.62,.55,.70,.44), .57,.11),
    "rubber": surface("Rubber", "rubber", "383633", "a4a19a", (.63,.63,.69), .73),
    "natural_wood": surface("Raw Wood", "wood", "a3896a", "b0a69a", (.58,.72,.54,.64,0,.44), .77),
    "painted_wood": surface("Painted Wood", "wood", "936842", "b1aa98", (.40,.70,.61,.70,.87,.39), .77,.03),
    "outdoor_wood": surface("Old Outdoor Wood", "wood", "846747", "8b8b80", (.93,.80,.83,.62,0,.75), .86),
    "interior_wood": surface("Worn Interior Wood", "wood", "926b46", "6f5640", (.27,.70,.49,.79,0,.32), .69,.04),
    "concrete": surface("Concrete", "mineral", "a39c8c", "535242", (.73,.77,.37,.65,.57,.45), .85),
    "plaster": surface("Plaster", "mineral", "a3886b", "615d48", (.65,.69,.31,.69,.64,.32), .86),
    "brick": surface("Brick", "mineral", "9c6450", "504c3b", (.73,.67,.61,.65,.32,.65), .88),
    "stone": surface("Stone", "mineral", "a19c89", "525343", (.62,.61,.64,.65,.42,.56), .82),
    "asphalt": surface("Asphalt", "ground", "766e61", "73716a", (.77,.56,.65,.48,.64,.24,.64,.64,.67,.31,0), .92),
    "concrete_pavement": surface("Concrete Pavement", "ground", "9c9385", "b0a597", (.73,.62,.70,.62,.33,.55,.63,.72,.46,.39,.38), .83),
    "brick_pavement": surface("Brick Pavement", "ground", "987665", "7a6b5d", (.42,.50,.73,.71,.10,.51,.62,.53,.31,.61,.77), .89),
    "stone_pavement": surface("Stone Pavement", "ground", "8c887b", "747369", (.43,.50,.73,.72,.13,.73,.80,.61,.40,.72,.74), .78),
    "packed_earth": surface("Packed Earth", "ground", "81664c", "65513d", (.42,.21,.28,.69,.42,.66,.65,.59,.15,.41,.28), .96),
    "interior_floor": surface("Worn Interior Floor", "ground", "928674", "a29179", (.30,.39,.47,.74,.10,.87,.49,.51,.62,.14,.22), .74),
    "painted_metal": surface("Painted Metal", "metal", "777977", "8c5235", (.57,0,.71,.52,.62,.28), .58,.13),
    "steel": surface("Iron and Steel", "metal", "8b8b86", "945338", (.76,0,0,.37,.50,.35), .65),
    "copper": surface("Copper and Brass", "metal", "aa795a", "577b67", (0,.78,0,.34,.38,.36), .64),
    "glass": surface("Glass", "glazed", "d4d5cf", "ccc4b3", (.52,.30,.20,.09), .27),
    "ceramic": surface("Glazed Ceramic", "glazed", "d9d1bd", "aea48d", (.37,.34,.24,.49), .35,.18),
    "plastic": surface("Rigid Plastic", "plastic", "7c7c72", "c3bbaa", (.62,.52,.46,.36), .61),
}

ALIASES = {
    "paper": "document", "newsprint": "newspaper", "notice": "wall_notice",
    "photo": "photo", "photograph": "photo", "cardboard": "cardboard", "kraft": "cardboard",
    "cotton": "fabric", "denim": "fabric", "linen": "fabric", "cloth": "fabric",
    "leather": "leather", "rubber": "rubber", "iron": "steel", "brass": "copper",
    "wood": "natural_wood", "tile": "ceramic", "metal": "painted_metal",
    "raw wood": "natural_wood", "road": "asphalt", "paving": "stone_pavement",
    "floor": "interior_floor", "packed dirt": "packed_earth", "pavers": "stone_pavement",
}


def suggestion(name):
    words = re.sub(r"[^a-z]+", " ", name.lower()).strip()
    options = {key.replace("_", " "): key for key in PROFILES}
    options.update(ALIASES)
    padded = f" {words} "
    for alias in sorted(options, key=len, reverse=True):
        if f" {alias} " in padded:
            return options[alias], "matched"
    match = get_close_matches(words, options, n=1, cutoff=.80)
    return (options[match[0]], "approximate") if match else ("concrete", "fallback")


def suggest(name):
    return suggestion(name)[0]


def settings(key, environment):
    preset = PROFILES[key]
    effects = PAPER if preset.family == "paper" else SURFACE[preset.family]
    weights = preset.effects | EXTRA_EFFECTS.get(key, {})
    values = {name: weights.get(name, 0.0) for name in effects}
    values.update({
        "Age": (.68 if preset.family in {"wood", "mineral", "ground"}
                else .62 if key == "cardboard" else .46),
        "Intensity": 1.0, "Blend": 1.0, "Scale": 1.0, "Seed": 0.0,
        "Environmental Influence": 1.0, "Color Influence": 1.0, "Material Damage": 1.0, "Surface Depth": 1.0,
        "Darkening": 1.0, "Fading": 1.0, "Bleaching": 1.0, "Discoloration": 1.0,
        "Dirt Influence": 1.0, "UV Exposure": 0.0,
        "Wetness": .74, "Manual Wetness": False, "Preserve Base Color": False,
        "Texture Detail": .72, "Detail Scale": 3.2, "Runoff Height": .95,
        "Substrate": preset.substrate, "Weather Tint": preset.age_tint,
        "Weather Roughness": preset.roughness, "Coating Response": preset.coat,
    })
    if preset.family == "paper":
        values["Fiber Direction"] = 4.0 if key == "cardboard" else 2.2
        values["Board Stock"] = 1.0 if key == "cardboard" else 0.0
        values["Photo Stock"] = 1.0 if key == "photo" else 0.0
        values["Attachment Style"] = 1.0 if key in {"wall_notice", "photo"} else 0.0
        values["Stain Spread"] = 1.17 if key in {"cardboard", "newspaper"} else .87 if key == "photo" else 1.0
    if preset.family == "metal":
        values["Painted Metal"] = 1.0 if key == "painted_metal" else 0.0
        values["Copper Stock"] = 1.0 if key == "copper" else 0.0
    if preset.family == "wood":
        values["Outdoor Wood"] = float(key == "outdoor_wood")
        values["Wood Finish"] = float(key == "interior_wood")
        values["Painted Wood"] = float(key == "painted_wood")
        values["Local Dampness"] = 0.0
        values["Surface Oil"] = 0.0
    if preset.family == "mineral":
        values["Fired Brick"] = float(key == "brick")
    if preset.family == "glazed":
        values["Ceramic Stock"] = float(key == "ceramic")
    if preset.family in {"metal", "mineral", "wood", "plastic", "leather", "rubber", "ground"}:
        values["Contact Strength"] = .68 if key in {"painted_wood", "interior_wood", "painted_metal", "plastic", "leather"} else 0.0
    if preset.family == "ground":
        values["Paving Joints"] = float(key in {"brick_pavement", "stone_pavement", "concrete_pavement", "interior_floor"})
        values["Bitumen"] = float(key == "asphalt")
    values.update(environment_values(environment))
    return values


AGING = {
    "LIGHT": ("Light", .20),
    "MODERATE": ("Moderate", .46),
    "HEAVY": ("Heavy", .74),
    "EXTREME": ("Extreme", 1.0),
}


WOOD_CONDITIONS = {
    "DARK": ("Dark Aged Timber", {"Timber Patina": 1, "Darkened Grain": .86, "Grain Separation": .71,
                                  "Cracks": .78, "Fading": 0, "Bleaching": 0}),
    "ANTIQUE": ("Antique Patina", {"Timber Patina": .94, "Oil Darkening": .59, "Touch Wear": .82,
                                  "Varnish Failure": .49, "Fading": 0, "Bleaching": 0}),
    "MOISTURE": ("Moisture-Darkened Wood", {"Moisture Darkening": 1, "Local Dampness": .75,
                                            "Water Stains": .91, "Varnish Failure": .74,
                                            "Fading": 0, "Bleaching": 0}),
    "GREY": ("Weathered Grey Timber", {"UV Exposure": .85, "Grey Weathering": 1, "Fading": 1, "Bleaching": 0,
                                       "Timber Patina": .24, "Darkened Grain": .21, "Grain Separation": .72}),
    "SUN": ("Sun-Bleached Wood", {"UV Exposure": 1, "Sun Bleaching": 1, "Fading": 1, "Bleaching": 1,
                                 "Timber Patina": .11, "Darkened Grain": .10}),
    "VARNISH": ("Worn Varnish", {"Varnish Failure": .97, "Scratches": .84, "Touch Wear": .82,
                                 "Timber Patina": .58, "Fading": 0, "Bleaching": 0}),
    "OIL": ("Oil-Darkened Wood", {"Oil Darkening": 1, "Surface Oil": .78, "Grease Marks": .74, "Touch Wear": .75,
                                 "Timber Patina": .65, "Fading": 0, "Bleaching": 0}),
    "ROT": ("Rotten Wood", {"Wood Rot": 1, "Moisture Darkening": .93, "Local Dampness": .89, "Grain Separation": 1,
                            "Cracks": .94, "Fading": 0, "Bleaching": 0}),
}
