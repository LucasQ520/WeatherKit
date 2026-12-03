"""Rasterize the original print designs used in the demonstration."""

import argparse
import math
from pathlib import Path
import random
import textwrap

from PIL import Image, ImageDraw, ImageFont, ImageOps


INK = "#253433"
CREAM = "#ede5cc"


def artwork(out, photo, fonts):
    out.mkdir(parents=True, exist_ok=True)
    names = {"sans": "arial.ttf", "bold": "arialbd.ttf", "serif": "georgiab.ttf",
             "body": "georgia.ttf", "mono": "cour.ttf", "script": "segoepr.ttf"}

    def canvas(width, height, color=CREAM):
        image = Image.new("RGB", (width, height), color)
        return image, ImageDraw.Draw(image)

    def text(draw, x, y, words, size, face="sans", color=INK, **kwargs):
        font = ImageFont.truetype(str(fonts / names[face]), size)
        if "\n" in words and kwargs.get("anchor") == "mt":
            kwargs["anchor"] = "ma"
        draw.multiline_text((x, y), words, font=font, fill=color,
                            spacing=max(5, size // 5), **kwargs)

    def save(image, name):
        image.save(out / f"{name}.png", optimize=True)

    for index, (paper, words) in enumerate((
        ("#f3d985", "June tides\nmark the line\nat east jetty"),
        ("#eac1aa", "Ask Mara\nfor the spare\nlantern."),
        ("#c5cbb3", "Back at\n4:30\n– E."),
    )):
        image, pen = canvas(500, 500, paper)
        text(pen, 59, 90, words, 49, "script", "#3f4440")
        save(image, f"note{index}")

    image, pen = canvas(980, 1380, "#e9dcc0")
    pen.rectangle((34, 34, 946, 1346), outline="#244842", width=5)
    pen.rectangle((51, 50, 929, 995), fill="#244842")
    pen.ellipse((622, 153, 821, 352), fill="#d5a357")
    pen.polygon(((51, 520), (225, 431), (372, 458), (660, 565), (929, 505), (929, 995),
                 (51, 995)), fill="#49716a")
    randomizer = random.Random(9)
    for row in range(12):
        baseline = 645 + 24 * row
        line = [(x, baseline + 12 * math.sin(x / 92 + row / 2) +
                 4 * math.sin(x / 29)) for x in range(53, 930, 7)]
        pen.line(line, fill=("#819587", "#7d9385", "#6c8b81")[row % 3],
                 width=randomizer.randrange(2, 6))
    pen.polygon(((51, 995), (52, 849), (219, 771), (409, 778), (469, 828), (609, 851),
                 (708, 995)), fill="#1c3c38")
    pen.polygon(((289, 790), (300, 543), (339, 543), (354, 790)), fill="#e8dbc0")
    pen.rectangle((294, 510, 344, 551), fill="#ebbe70", outline="#1c3c38", width=6)
    pen.polygon(((278, 511), (320, 474), (357, 511)), fill="#1c3c38")
    pen.line([(319, 514), (319, 550)], fill="#1c3c38", width=4)
    text(pen, 490, 1046, "NORTH HEAD", 102, "serif", "#244842", anchor="mt")
    text(pen, 490, 1191, "COASTAL FIELD STATION", 35, "mono", "#244842", anchor="mt")
    text(pen, 490, 1262, "WALK THE OLD SIGNAL ROAD", 27, "bold", "#244842", anchor="mt")
    save(image, "poster")

    image, pen = canvas(830, 1180, "#ac5840")
    pen.rectangle((33, 34, 796, 1146), outline="#e8cca4", width=4)
    pen.arc((99, 264, 742, 904), 175, 365, fill="#e8cca4", width=9)
    for idx in range(10):
        y = 772 + idx * 17
        pen.line((79 + idx * 22, y, 751 - idx * 22, y), fill="#e8cca4", width=5)
    text(pen, 76, 84, "HARBOUR\nSURVEY", 103, "bold", "#f3deb9")
    text(pen, 77, 1011, "WEST BASIN  /  1976", 39, "mono", "#f3deb9")
    save(image, "underposter")

    image, pen = canvas(700, 930, "#f0ecde")
    pen.line((61, 198, 636, 198), fill="#a24a38", width=9)
    text(pen, 58, 58, "HARBOUR OFFICE", 30, "mono")
    text(pen, 58, 101, "Public Notice", 63, "serif")
    text(pen, 59, 241, "South pier access", 35, "bold")
    text(pen, 59, 309, "The lower landing will close\nfor timber repairs from\n12 June until further notice.\n\nUse the marked footpath\nbehind the boat shed.", 31, "body")
    pen.line((62, 733, 636, 733), fill=INK, width=2)
    text(pen, 59, 760, "OFFICE COPY    /    N. HEAD", 28, "mono")
    text(pen, 60, 813, "Harbour Master", 38, "script", "#43524f")
    save(image, "notice")

    image, pen = canvas(1000, 1320, "#e6e1d3")
    pen.line((59, 60, 941, 60), fill=INK, width=3)
    text(pen, 500, 82, "The Harbour Ledger", 78, "serif", anchor="mt")
    pen.line((59, 182, 941, 182), fill=INK, width=4)
    text(pen, 61, 207, "VOL. 8    •    NORTH HEAD    •    SATURDAY, JUNE 12", 27, "mono")
    pen.line((59, 263, 941, 263), fill=INK, width=2)
    text(pen, 57, 300, "A new light on\nthe headland", 87, "serif")
    image.paste(ImageOps.fit(ImageOps.grayscale(photo), (556, 365)).convert("RGB"),
                (59, 545))
    text(pen, 59, 931, "The lookout above the western approach.", 23, "body")
    paragraph = ("The harbour watch reported a clear passage at first light. "
                 "Boats from the western slip were back on schedule by noon. "
                 "Crews will check the new lamp again on Monday before the evening tide. ")
    text(pen, 661, 540, textwrap.fill(paragraph * 2, 25), 19, "body")
    for x in (59, 367, 661):
        text(pen, x, 1008, textwrap.fill(paragraph, 26), 19, "body")
    save(image, "newspaper")

    image, pen = canvas(880, 1220, "#e9e2cd")
    text(pen, 67, 74, "FIELD OBSERVATIONS", 34, "mono")
    pen.line((66, 144, 814, 144), fill=INK, width=4)
    text(pen, 67, 187, "Western approach", 54, "serif")
    for index, words in enumerate(("07:10  Fog on the outer bar.", "08:42  Bell heard from the lane.",
                                   "12:20  Two skiffs at the lower jetty.",
                                   "16:03  Wind easing from WNW.")):
        y = 359 + index * 142
        pen.line((67, y + 80, 813, y + 80), fill="#a5a18d", width=2)
        text(pen, 69, y, words, 36, "script")
    text(pen, 66, 1100, "SHEET 04 / COASTAL FIELD STATION", 28, "mono")
    save(image, "document")

    image, pen = canvas(820, 1100, "#576b61")
    pen.rectangle((41, 43, 779, 1057), outline="#ccc29b", width=4)
    text(pen, 410, 238, "NORTH HEAD\nFIELD RECORD", 67, "serif", "#e4d5a9",
         anchor="mt", align="center")
    pen.line((185, 474, 635, 474), fill="#c9bb92", width=4)
    text(pen, 410, 635, "TIDE AND SIGNAL\n\n1972 – 1979", 41, "mono", "#e4d5a9",
         anchor="mt", align="center")
    save(image, "book")

    image, pen = canvas(960, 705, "#f3eee2")
    image.paste(ImageOps.fit(photo, (881, 586)), (40, 39))
    text(pen, 64, 648, "North Head reference print  /  04", 24, "script")
    save(image, "photo")

    image = Image.new("RGBA", (900, 448), (238, 223, 189, 0))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle((11, 11, 888, 436), 32, fill="#eedfbd", outline="#d5be98", width=4)
    text(pen, 56, 57, "COASTAL STATION", 56, "bold")
    pen.line((58, 151, 841, 151), fill="#725944", width=4)
    text(pen, 58, 184, "GLASS LAMP PARTS", 44, "mono")
    text(pen, 58, 283, "STORE  04      /      KEEP DRY", 34, "mono")
    save(image, "label")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("photograph", type=Path)
    parser.add_argument("--fonts", type=Path, default=Path("C:/Windows/Fonts"))
    args = parser.parse_args()
    with Image.open(args.photograph) as photo_file:
        artwork(args.output, photo_file.convert("RGB"), args.fonts)
