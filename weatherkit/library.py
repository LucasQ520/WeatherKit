from pathlib import Path

import bpy.utils.previews

from .presets import ENVIRONMENTS, PROFILES, settings


THUMBNAILS = Path(__file__).with_name("thumbnails")
FAMILIES = {
    "paper": ("Ages fibers and edges while retaining printed artwork.", "Printed and uncoated paper"),
    "wood": ("Follows grain and the condition of the surface finish.", "Furniture, doors and exposed timber"),
    "metal": ("Tracks scratches, seams and worn coatings.", "Hardware, tools and machinery"),
    "mineral": ("Concentrates weathering in joints, pores and damp areas.", "Walls and masonry"),
    "ground": ("Follows surface use, drainage and edge wear.", "Streets, paths and floors"),
    "glazed": ("Keeps underlying gloss visible between deposits.", "Glass and glazed tiles"),
    "fabric": ("Changes exposed fibers and worn contact areas.", "Woven cloth and canvas"),
    "leather": ("Adds dry grain, flex creases and handling polish.", "Vegetable-tanned leather"),
    "rubber": ("Adds surface bloom and wear where the rubber flexes.", "Gaskets, mats and tires"),
    "plastic": ("Adds surface scratches, aging and contact polish.", "Hard plastic and coated housings"),
}
CLIMATES = {
    "everyday": ("Dust, handling polish, dampness", "Wood, metal, fabric"),
    "gentle": ("Light dust and occasional contact wear", "Wood, paper, plastic"),
    "neutral": ("The material preset’s own aging effects", "Any material"),
    "rain": ("Runoff, water films, standing water", "Asphalt, timber, plaster"),
    "interior": ("Settled dust, brittle finishes, localized mold", "Paper, plaster, finished wood"),
    "factory": ("Brown rust, dark oxide, oil and soot", "Painted steel, iron, concrete"),
    "village": ("Damp timber, lime minerals and moss", "Timber, plaster, stone paving"),
    "kitchen": ("Greasy films, cooking residue, dirty grout", "Steel, ceramics, wood"),
    "coast": ("Salt crystals, salt corrosion, bleaching", "Steel, wood, masonry"),
    "desert": ("Sand deposits, dry cracks, sun fade", "Masonry, earth, painted wood"),
    "tropical": ("Raised moss, wet biofilm, dampness", "Masonry, timber, pavers"),
    "horror": ("Mold fronts, flaking finish, dark oxidation", "Plaster, steel, wood"),
}

_previews = None
_items = {}


def items(category):
    if category not in _items:
        records = ENVIRONMENTS if category == "environment" else PROFILES
        results = []
        for index, (key, record) in enumerate(records.items()):
            description, _, _ = details(category, key)
            name = record.name if category == "environment" else record.label
            location = THUMBNAILS / category / f"{key}.jpg"
            icon = _previews.load(str(location), str(location), "IMAGE").icon_id if location.is_file() else 0
            results.append((key, name, description, icon, index))
        _items[category] = results
    return _items[category]


def environments(_self, _context):
    return items("environment")


def materials(_self, _context):
    return items("material")


def details(category, key):
    if category == "environment":
        return (ENVIRONMENTS[key].description, *CLIMATES[key])
    profile = PROFILES[key]
    default = settings(key, "neutral")
    from .presets import PAPER, SURFACE
    names = PAPER if profile.family == "paper" else SURFACE[profile.family]
    sorted_effects = sorted(names, key=lambda name: default[name], reverse=True)
    description, recommended = FAMILIES[profile.family]
    return description, ", ".join(sorted_effects[:3]), recommended


def register():
    global _previews
    _previews = bpy.utils.previews.new()


def unregister():
    global _previews
    _items.clear()
    bpy.utils.previews.remove(_previews)
    _previews = None
