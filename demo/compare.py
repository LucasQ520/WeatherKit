"""Set the paired renders beside one another without altering their grading."""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


TITLES = {
    "01": "Archive bench", "02": "Notes, posters and photograph", "03": "Workbench",
    "04": "Newsprint, book and document", "05": "Cardboard, leather, rubber and plastic",
    "06": "Workshop architecture", "07": "Painted joinery and brick",
    "08": "Painted metal, plaster and tile", "09": "Vacated caretaker apartment",
    "10": "Asphalt and concrete pavement", "11": "Brick and stone pavement",
    "12": "Packed earth and interior flooring", "13": "Curved street route",
    "14": "Damp wall and radiator",
    "15": "Door finish and handle", "16": "Torn paper at grazing angle",
    "17": "Painted, raw, outdoor and interior wood", "18": "Stone and concrete close-up",
    "19": "Gutter, asphalt repairs and stone passage",
}
STAGES = ("Original", "Light", "Moderate", "Heavy", "Extreme")
ENVIRONMENTS = {
    "rain": "Rainy City", "interior": "Abandoned Interior", "factory": "Abandoned Factory",
    "village": "Ancient Village", "kitchen": "Old Commercial Kitchen", "coast": "Coastal Town",
    "desert": "Desert Environment", "tropical": "Humid Tropical", "horror": "Horror Environment",
    "everyday": "General Exposure", "gentle": "Light Everyday Wear", "neutral": "No Environment",
}


def compare(source, output, font_path, stages=False):
    output.mkdir(parents=True, exist_ok=True)
    heading = ImageFont.truetype(str(font_path), 43)
    label = ImageFont.truetype(str(font_path), 28)
    phases = STAGES if stages else ("Before", "After")
    for stem, name in TITLES.items():
        paths = [source / f"{stem}-{phase.lower()}.png" for phase in phases]
        if not any(path.is_file() for path in paths):
            continue
        w = 740 if stages else 1400
        margin, gap, header = 28, 14, 128
        with Image.open(paths[0]) as start:
            image_size = start.size
        h = round(image_size[1] * w / image_size[0])
        board = Image.new("RGB", (w * len(phases) + margin * 2 + gap * (len(phases) - 1),
                                  h + header + margin), "#eeeae2")
        draw = ImageDraw.Draw(board)
        draw.text((margin, 21), name, font=heading, fill="#242820")
        for index, (path, phase) in enumerate(zip(paths, phases)):
            offset = margin + index * (w + gap)
            draw.text((offset, 86), phase, font=label, fill="#4b4f44")
            with Image.open(path) as image:
                if image.size != image_size:
                    raise ValueError(f"Image sizes differ for {name}")
                board.paste(image.resize((w, h), Image.Resampling.LANCZOS), (offset, header))
        board.save(output / f"{stem}-{name.lower().replace(',', '').replace(' ', '-')}.jpg",
                   quality=95, subsampling=0, optimize=True)


def sheet(cells, path, title, subtitle, columns, width, font):
    margin, gap, label_space, header = 30, 20, 43, 132
    with Image.open(cells[0][1]) as first:
        aspect = first.height / first.width
    height = round(width * aspect)
    rows = (len(cells) + columns - 1) // columns
    board = Image.new("RGB", (margin * 2 + columns * width + (columns - 1) * gap,
                              header + rows * (height + label_space + gap)), "#f0ede6")
    draw = ImageDraw.Draw(board)
    draw.text((margin, 19), title, font=ImageFont.truetype(str(font), 44), fill="#20241f")
    draw.text((margin, 72), subtitle, font=ImageFont.truetype(str(font), 25), fill="#4b514a")
    caption = ImageFont.truetype(str(font), 30)
    for index, (label, source) in enumerate(cells):
        row, col = divmod(index, columns)
        x = margin + col * (width + gap)
        y = header + row * (height + label_space + gap)
        with Image.open(source) as image:
            board.paste(image.resize((width, height), Image.Resampling.LANCZOS), (x, y))
        draw.text((x, y + height + 8), label, font=caption, fill="#20241f")
    board.save(path, quality=95, subsampling=0, optimize=True)


def environment_studies(source, output, font):
    output.mkdir(parents=True, exist_ok=True)
    fixed = "Fixed camera, materials and lighting"
    cells = [(label, source / "Environments" / f"20-{key}-benchmark.png")
             for key, label in ENVIRONMENTS.items()]
    sheet(cells, output / "Environment Presets.jpg", "Environment Presets",
          f"Age 0.70  ·  {fixed}", 4, 940, font)
    phases = {"light": "Light 0.20", "moderate": "Moderate 0.46", "extreme": "Extreme 1.00"}
    keys = list(ENVIRONMENTS)
    for start in range(0, len(keys), 3):
        cells = [(f"{ENVIRONMENTS[key]}  ·  {label}",
                  source / "Aging Range" / f"20-{key}-{phase}.png")
                 for key in keys[start:start + 3] for phase, label in phases.items()]
        sheet(cells, output / f"Environment Aging {start // 3 + 1}.jpg",
              "Environment Aging", fixed, 3, 980, font)
    stock = source / "Stock Close-ups"
    for view, name in (("21", "Archive Tabletop"), ("22", "Stone Tile Floor")):
        cells = [(label, stock / f"{view}-archive-{label.lower()}.png") for label in STAGES]
        sheet(cells, output / f"{name} Aging.jpg", name, f"Abandoned Interior  ·  {fixed}", 5, 760, font)
        keys = ("neutral", "rain", "interior", "kitchen", "coast", "desert")
        cells = [(ENVIRONMENTS[key], stock / f"{view}-{key}-benchmark.png") for key in keys]
        sheet(cells, output / f"{name} Environments.jpg", name, f"Age 0.70  ·  {fixed}", 3, 990, font)
    locations = (("Kitchen", "25", "Commercial kitchen"), ("Jiangnan", "27", "Jiangnan passage"),
                 ("Street", "13", "Curved street"))
    cells = [(f"{label}  ·  {phase}", source / "Location Studies" / key / f"{view}-{phase.lower()}.png")
             for key, view, label in locations for phase in ("Original", "Heavy")]
    if all(path.is_file() for _, path in cells):
        sheet(cells, output / "Location Studies.jpg", "Location Studies", fixed, 2, 1440, font)


def refinements(source, output, font):
    output.mkdir(parents=True, exist_ok=True)
    studies = ("Rain and Pavement", "Factory Corrosion", "Kitchen Grease", "Damp Masonry", "Archive Wood")
    cells = [(f"{name}  ·  WeatherKit {version}", source / f"{name} - {version}.png")
             for name in studies for version in ("0.3", "0.4")]
    sheet(cells, output / "Weathering Close-ups.jpg", "Weathering Close-ups",
          "Fixed camera, source materials, age and lighting in each pair", 2, 1320, font)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("renders", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/arial.ttf"))
    parser.add_argument("--stages", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--environment-studies", action="store_true")
    mode.add_argument("--refinements", action="store_true")
    args = parser.parse_args()
    if args.environment_studies:
        environment_studies(args.renders, args.output, args.font)
    elif args.refinements:
        refinements(args.renders, args.output, args.font)
    else:
        compare(args.renders, args.output, args.font, args.stages)
