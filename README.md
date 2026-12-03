# WeatherKit

WeatherKit adds editable weathering to existing Blender materials. It runs offline and uses Blender shader nodes and Geometry Nodes.

![WeatherKit on a painted steel toolbox](docs/images/toolbox.jpg)

## Install

The **0.8.2 Public Beta** requires Blender 4.5 or later. Get **weatherkit-0.8.2.zip** from [GitHub Releases](https://github.com/LucasQ520/WeatherKit/releases). In Blender, choose **Edit → Preferences → Get Extensions → Install from Disk** and select the ZIP.

## Quick start

1. Select a mesh with a Principled BSDF material and open **N → WeatherKit** in the 3D Viewport.
2. Choose a material and environment, set **Age**, and select **Apply Weathering**.
3. Use **Before** and **After** to compare. Open **Customize** for individual effects or **Advanced** for the layer stack, placement masks, and geometry tools.

![WeatherKit sidebar in Blender showing the Quick controls](docs/images/sidebar.png)

## Examples

Before → After in each pair. Select an image to view it full size.

| Wooden tabletop | Painted metal |
| --- | --- |
| [![Wooden tabletop, before and after](docs/images/worktop.png)](docs/images/worktop.png) | [![Painted metal, before and after](docs/images/metal.png)](docs/images/metal.png) |

| Printed paper | Brick and plaster |
| --- | --- |
| [![Printed paper, before and after](docs/images/paper.png)](docs/images/paper.png) | [![Brick and plaster, before and after](docs/images/masonry.png)](docs/images/masonry.png) |

### Environment presets

Age 0.7. Same scene, camera and lighting.

| General Exposure | Abandoned Interior |
| --- | --- |
| [![General Exposure](docs/images/environments/everyday.webp)](docs/images/environments/everyday.webp) | [![Abandoned Interior](docs/images/environments/interior.webp)](docs/images/environments/interior.webp) |

| Rainy City | Abandoned Factory |
| --- | --- |
| [![Rainy City](docs/images/environments/rain.webp)](docs/images/environments/rain.webp) | [![Abandoned Factory](docs/images/environments/factory.webp)](docs/images/environments/factory.webp) |

| Ancient Village | Old Commercial Kitchen |
| --- | --- |
| [![Ancient Village](docs/images/environments/village.webp)](docs/images/environments/village.webp) | [![Old Commercial Kitchen](docs/images/environments/kitchen.webp)](docs/images/environments/kitchen.webp) |

| Coastal Town | Desert Environment |
| --- | --- |
| [![Coastal Town](docs/images/environments/coast.webp)](docs/images/environments/coast.webp) | [![Desert Environment](docs/images/environments/desert.webp)](docs/images/environments/desert.webp) |

| Horror Environment | Humid Tropical |
| --- | --- |
| [![Horror Environment](docs/images/environments/horror.webp)](docs/images/environments/horror.webp) | [![Humid Tropical](docs/images/environments/tropical.webp)](docs/images/environments/tropical.webp) |

| Light Everyday Wear | No Environment |
| --- | --- |
| [![Light Everyday Wear](docs/images/environments/gentle.webp)](docs/images/environments/gentle.webp) | [![No Environment](docs/images/environments/neutral.webp)](docs/images/environments/neutral.webp) |

### Blender workflow

Before and After, followed by the Quick, Customize and Advanced controls.

![WeatherKit controls and a Cycles example](docs/images/workflow.gif)

## What it does

- Weathering profiles cover wood, metal, masonry, pavement, paper, cardboard, fabric, leather, rubber, ceramic, glass, and plastic.
- Environment presets control weathering patterns such as runoff, settled dust, grime, salt, and biological growth. Adjust damage, surface depth, fading, color, and wetness separately.
- Edit, reorder, and preview added layers. Save and share settings as JSON, or apply them across selected objects and material slots.
- Optional modifiers deform paper and cardboard or create shallow puddle basins. Finished wood can use Cycles displacement on a subdivided mesh.
- Remove weathering to restore the material inputs or the previous slot assignment. The extension works with one active Material Output fed directly by a Principled BSDF.

## Beta limitations

Tested on Windows in Blender 4.5.9 LTS and 5.3.0. Material Preview can use substantial memory and show slow or incomplete shading when several weathered materials are visible. Use Solid while editing a heavy scene, and use a Cycles still to inspect the finish. Automatic installation supports one Principled BSDF connected directly to the active Material Output. macOS and Linux remain unverified.

[Image sources](docs/IMAGE_SOURCES.md) · [User guide and limits](docs/USER_GUIDE.md) · [Demos and build instructions](demo/README.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

GPL-3.0-or-later. [License](LICENSE) · [Demo credits](demo/CREDITS.md) · [Bundled texture credits](weatherkit/textures/CREDITS.md) · [Thumbnail credits](weatherkit/thumbnails/CREDITS.md)
