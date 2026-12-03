# WeatherKit user guide

## Apply and adjust

Open **N → WeatherKit**, choose a material and environment, set **Age**, then select **Apply Weathering**. **Automatic** uses material names to suggest a profile. An approximate match is marked **Possible**. If a name gives no useful clue, the tool displays **Default · Concrete** before application. Choose the actual substrate when the fallback is unsuitable. The image buttons next to the dropdowns open a gallery with example renders, effects and recommended materials.

**Active Material** uses one slot. **Selected Objects** uses the active slot of each selected mesh. **All Selected Slots** includes every assigned slot on selected meshes. On those two batch scopes, the displayed age and environmental influence are applied to all affected slots. **Advanced → Object-Only Changes** makes material overrides on the affected objects. With this option off, edits apply to every user of the shared material. The sidebar identifies shared material before editing.

## Where to find controls

| Task | Sidebar location |
| --- | --- |
| Material, environment, scope, age, influence and comparison | **Quick** |
| Set a preset age | **Quick → Light / Medium / Heavy / Extreme** |
| Tune, disable or reset an individual effect | **Customize → Material Effects** |
| Tune individual physical damage and surface depth | **Customize → Physical Damage** |
| Edit the complete family effect list | **Advanced → Surface Details** |
| Restore original color or change aging and exposed colors | **Advanced → Effect Colors** |
| Adjust darkening, fading, bleaching, discoloration, and grime independently | **Customize → Color Response** or **Advanced → Effect Colors** |
| Set a wood aging direction while retaining age, environment and coordinates | **Customize or Advanced → Wood Condition** |
| Place stains, rings, runoff, adhesive, joints, contact and painted masks | **Advanced → Mask and Placement** |
| Set intensity, overall blend, damage, manual moisture and ink bleed width | **Advanced → Material Response** |
| Set weathered roughness and finish response | **Advanced → PBR Settings** |
| Adjust detail size, grain direction, or randomize placements | **Advanced → Coordinates and Scale** |
| Add or edit paper shape, carton dents, or a puddle basin | **Advanced → Geometry Effects** or the relevant section under **Customize** |
| Add, edit, reorder or preview an effect layer | **Advanced → Layer Stack** |
| Set viewport samples and optional texture detail | **Advanced → Performance Settings** |
| Start an ordinary Cycles texture bake | **Advanced → Texture Baking** |
| Copy, paste, save, load, distribute or reset weathering settings | **Customize or Advanced → Settings and Presets** |

**Before** and **After** switch shader weathering in the current scope. Shape modifiers have independent viewport and render switches. Use **Show Material Preview** when viewing the scene in Solid or Wireframe. Resetting restores material and environment defaults and clears added layers. JSON presets keep parameters, layer order and the previous strength for disabled effects. Source images, input links and geometry live in the Blender project. **Paste** and **Import** also work on an unweathered Principled material in Customize or Advanced. Copy stays available in the current Blender scene until the session closes. **Apply Settings to Selected** copies the active material's weathering settings to other selected meshes' active slots.

### Editable layers

Choose an effect next to **+** or use **Load Environment Layers** to append an editable combination from the chosen environment. These combinations supplement the installed material and environment. Set **Environmental Influence** to zero if you want to work with the added layers and the base material aging alone. Layers render from the top of the list downward. The bottom layer is applied last. Each layer has its own enable switch, intensity, opacity, color, scale, seed, placement, coverage, roughness and bump. Link an image or painted attribute to the layer's **Placement Mask** input in the Shader Editor. White allows the effect and black protects the surface. **Preview Mask** displays the selected layer as grayscale. **Preview Combined Mask** includes base weathering and the enabled layers. Choose **After** to return to the material.

**Texture Baking** uses Blender's Cycles bake with the selected meshes and their native UVs. Choose an image size and click **New Bake Image**, or select an existing unconnected Image Texture node as a target. Prepare one target per selected material, then pick a bake type and margin. The bake runs through Blender's native job UI. Export or pack the resulting image in Blender.

### Age and color response

Set **Fading** and **Bleaching** to zero before increasing **Age** when you want advanced deterioration without pigment loss or pale UV damage. **Fading** affects dye loss, ink fading and grey surface fibers. **Bleaching** affects the UV response of exposed wood and plastic. For wood and plastic, **UV Exposure** can add direct exposure independent of the environment. **Darkening** controls dark stains and patina. **Discoloration** controls yellowing and colored deposits, while **Dirt Influence** controls the amount of dust, soot and grime.

The **Wood Condition** menu sets an editable combination of wood treatment controls. Damp timber can use **Moisture Darkening** with **Local Dampness** or a linked moisture mask. **Oil Darkening** responds to local grease, handling and **Surface Oil**. Set **Grain Angle** to the direction of the boards, then tune **Cracks**, **Grain Separation**, **Surface Erosion** and **Wood Rot**. **Worn Varnish** and **Touch Wear** change the finish over the source texture.

**Material Damage** scales the physical damage masks. **Surface Depth** changes their relief independently of color. Both default to 1 and can be increased for damaged close-ups. Fine damage uses bump by default. In Cycles, **Advanced → Geometry Effects → Enable Wood Displacement** also deforms the mesh for broad splits, dents, rot and edge loss. Use an evenly subdivided mesh and adjust **Surface Depth** for the scale of the piece. Remove Wood Displacement to return to bump alone. The toggle requires an unused Displacement input on the material output.

Materials saved with earlier WeatherKit versions keep their node group until you update the weathering controls, apply weathering or change the environment. Upgrading keeps original material links and transfers matching settings. Older Basic and Advanced selections reopen in Customize and Advanced respectively. Existing JSON files without a layer list also import. **Update Paper Shape** and **Update Board Shape** upgrade their respective modifiers independently.

## Environment and material response

Choose an **Environment** and click **Change Environment** on an already weathered material. It updates the weathered materials in the current assignment scope and keeps their **Age**, effect sliders and color settings. Use **No Environment** to check the material's own aging. Use **Original** on the demo timeline or **Before** in the sidebar to see the clean source.

| Control | Response |
| --- | --- |
| Age | Progression from early surface deposits to later coating loss and damage. The response depends on the material family. |
| Environmental Influence | How much the selected environment contributes, including its deposits, film, polish and weathering distribution. |
| Color Influence | Color contribution from the environmental layer. Roughness, coating changes and relief remain active. |
| Preserve Base Color | Pass the original Base Color through exactly. Printed image, texture and UV links stay intact. |
| Material Damage | Actual deterioration such as cracks, coating loss and corrosion. Set it low to study deposits and surface film on a maintained material. |
| Wetness | Strength of the current wet film. Enable **Manual Wetness** to set it directly, including on new materials and with **No Environment**. Historical stains and salt marks follow the aging and exposure controls. |

Rainy City emphasizes exposed runoff paths and damp pavement. Abandoned Interior builds dry ledge dust with occasional damp pockets. Abandoned Factory emphasizes oil spills and corroding exposed steel. Ancient Village separates lime and mineral deposits from moisture in masonry joints and traffic-polished stone. Old Commercial Kitchen favors cooking residue, soot and dirty joints. Coastal Town concentrates mineral residue near evaporation fronts. Desert Environment uses wind deposition and UV exposure with reduced biological growth and moisture. Humid Tropical favors damp biological growth. Horror Environment concentrates dark colonies and broken coatings where moisture collects.

In **Advanced → Mask and Placement**, set **Runoff Height** to the height of a sill, roof edge or seam in the normalized weathering coordinates. A linked **Moisture Source** can place a leak or low spot. On painted metal, link a grayscale **Existing Paint Damage** mask to indicate exposed alloy and coating damage. White identifies vulnerable areas.

**Manual Puddles** uses a **Puddle Mask** to place standing water on ground materials. White gives a smooth reflecting core, gray forms a damp margin, and black leaves other weathering effects in control. The optional **Puddle Basin** modifier exports `wk_puddle_basin`, which can feed either **Puddle Mask** or **Moisture Mask**.

For a tabletop, set **Water Rings**, **Small Dents**, and **Grease Marks** under **Surface Details**. Under **Mask and Placement**, set the ring center, radius, and aspect. When using normalized tabletop coordinates, enter the tabletop depth divided by its width for the aspect. The source grain and normal map remain linked. The **Brick Variation** socket accepts optional per-brick grayscale values. Map the texture with the same coordinates as the grout mask.

In **Advanced → Performance Settings**, **Texture Detail** blends projected CC0 rust, moss and coating details into the effect masks. Set it to zero for procedural detail. Under **Coordinates and Scale**, **Fine Detail Scale** sets the number of repeats per local Blender unit. **Pattern Size** and **Seed** control the procedural weathering. Grain maps and texture UVs on the original material use their own coordinates. [Texture provenance](../weatherkit/textures/CREDITS.md)

WeatherKit carries separate substrate and coat shading paths. The material receives its normal map through Blender's Normal Map node, and WeatherKit layers its bump on that result. A continuous water or oil film can have its own coat roughness and smoother coat normal. The demo's diagnostic normal preview encodes the final camera-space unit vector as RGB using `RGB = 0.5 × N + 0.5` with the Raw view transform. A flat camera-facing normal is approximately `(0.5, 0.5, 1.0)`.

## Printed and image materials

- Keep the artwork linked to Base Color and its alpha linked as usual. WeatherKit inserts a single group ahead of the Principled BSDF. It preserves the original artwork link on its input and leaves Alpha, Transmission, Emission, and the image's vector mapping untouched. The source images and base UV layer stay editable.
- Paper placement assumes a sheet with an active 0–1 UV island. For UV atlases, plug a separate normalized UV map into the WeatherKit group's **Coordinates** socket. Source artwork keeps using its original UVs. For objects without a UV layer, paper uses generated coordinates as a starting point. Complex boards or page blocks may need a normalized UV per face or a supplied **Edge Mask**.
- **Ink Mask → Automatic** estimates dark print from relative luminance. Switch to **Manual** before supplying a grayscale ink mask. White represents ink. Set **Substrate** to the unprinted stock. Photo presets apply a separate dye response.
- For a flat Image Texture directly connected to Base Color, an auxiliary node samples the same image and vector around each texel. **Bleed Width** sets the sampling radius. More complex color chains receive a localized pigment stain approximation. The effect favors the water source and tide line in either case.
- **Water source** and **Scorch source** have placement shortcuts, plus **Across** and **Up** sliders for fine positioning. Choose **Tape**, **Fasteners**, or **Paste** to place adhesive and handling damage. **Fold Position** places a transverse fold. For a protected area, drive **Mask** with a painted attribute or grayscale texture. **Edge Mask → Manual** accepts a custom edge field.

## Paper Shape

Use a thin mesh with its surface in local XY and its front facing local +Z. Object rotation can put it on a vertical wall. Apply non-uniform object scale before tuning the shape. WeatherKit places the modifier before an existing Solidify modifier so the generated thickness follows the paper.

In Advanced, **Edge** chooses the free edge in local coordinates. Use 0 for bottom, 1 for top, 2 for left and 3 for right. **Curl** concentrates lift at the free corner, **Wrinkles** deform the unsupported region, and **Peel** lifts the free lip. Use **Torn Edge** on the selected free edge or the **Tear Bottom**, **Top**, **Left**, and **Right** inputs together. **Fray** adds sparse fiber geometry where the margin has torn. The input mesh retains all faces and loop UVs. Subdivision interpolates UVs on new loops.

A plain quad needs several subdivisions for a clean tear. Start at five for a quad with heavy damage, or use a pre-gridded sheet with fewer modifier subdivisions. Raise subdivisions only when needed. The modifier assumes a single local XY sheet and uses its bounding box to shape the edge. A poster split across separate islands, a rolled mesh, or a full book block needs its own sheet mesh for predictable results.

Disable or select **Remove Shape** to recover the original silhouette. **Remove Weathering** restores the material links or prior slot assignment independently. If other tools reorder material slots, verify the active slot before removing an isolated override.

## Wood, masonry and ground

- Pick **Painted Wood** for paint-to-grain transitions, **Raw Wood** for exposed grain and darkening, **Old Outdoor Wood** for wet and sun-exposed wood, or **Worn Interior Wood** for touched, scratched and varnished wood. In Advanced, move the contact zone to the handle or latch. **Grain Angle** rotates the weathering grain about local Y from its default +Z direction. Match the angle to grain in the source textures. The control leaves their UVs and existing normal map in place.
- Apply **Kraft Cardboard** to a box with normalized UVs per face. Place water near the base to get darkened cut edges and an evaporation line. Add **Board Shape** for compression at one upper corner and a dent toward the lower front side. Use the box's local axes to orient the impact. Put the modifier before a small bevel on a simple carton.
- For several bricks in the same wall, give all masonry shaders the same scaled coordinate reference. Z then represents the wall's height, so the drying front crosses courses. Use **Joint Mask** and **Moisture Mask** in Advanced to target raked joints, window leaks or a known splash zone. Shader plaster loss changes the exposed undercoat and surface relief.
- For a road or path, orient the ground's WeatherKit coordinates with +Y along travel and X across the surface. On a bend, use a route UV map whose X runs across the lane and whose Y follows distance along the route. The street demo uses this mapping so the tire tracks follow the bend. Patch repairs and oil are localized within the normalized footprint. For modeled paving, drive **Joint Mask** with the actual joints. Growth and puddle-prone damp zones are shader effects that can be layered with separate grass meshes or water surfaces.
- Add **Puddle Basin** on a ground mesh to make a shallow depression. Set **Across** and **Along** in Advanced to position it on the object's local XY plane. **Radius** and **Depth** use local units. Apply scale and use enough mesh density to describe the basin. The optional **Subdivisions** setting interpolates existing UVs. Use the exported `wk_puddle_basin` attribute as a **Moisture Mask** or place a separate water surface inside the depression. The modifier can be disabled or removed independently.
- Open **Mask and Placement → Preview Combined Mask** to inspect the material and environmental coverage. For close-up work, check the material under grazing light and keep that lighting fixed between grades.

## Material Preview performance

On the Blender 5.3 Windows test system, Material Preview took longer to show a mixed set of weathered materials than the same set with the WeatherKit layers removed. A dense demonstration can also hit memory limits during preview.

Work in **Solid** while selecting and setting values in a heavy file. Use **Local View** (Numpad /) for a small group of assets or render a Cycles still, especially when testing wood displacement. Blender 5.3 exposes a viewport texture cap under **Edit → Preferences → Viewport → Textures → Limit Size**. A cap of **1024** can reduce texture pressure. A test of the archive at this limit still showed an incomplete worktop, so use Cycles for its final appearance. [Blender viewport preferences](https://docs.blender.org/manual/en/5.3/editors/preferences/viewport.html)

## Limits

- The supported material entry point is one Principled BSDF feeding one active Material Output. Surface mixers, a Principled inside a group, and multiple renderer-specific active outputs require manual integration.
- The procedural edge cue on solid props favors bevels on mostly axis-aligned objects. Add a bevel or link a painted edge mask for complex organic shapes. Rain uses generated coordinates, with local +Z treated as up.
- Shader fold marks and wrinkle relief are surface cues. Geometry shape remains artist-controlled. The models represent visual wear. Water transport, heat transfer and material mechanics are outside the tool's scope.
- The active material has up to twelve added layers. Layers use the active material's existing pattern coordinates and the object's bounds for orientation and edge placement. UV painting and game-engine export use tools outside WeatherKit.

## Reference material

Paper damage and photographic response were informed by the [Library of Congress paper deterioration notes](https://www.loc.gov/preservation/care/deterioratebrochure.html), the [Canadian Conservation Institute paper guide](https://www.canada.ca/en/conservation-institute/services/preventive-conservation/guidelines-collections/paper-objects.html), and its [photographic materials guide](https://www.canada.ca/en/conservation-institute/services/preventive-conservation/guidelines-collections/photographic-materials.html).

The Canadian Conservation Institute's guides informed surface bloom, fading and leather creases. [Plastics and rubbers](https://www.canada.ca/en/conservation-institute/services/preventive-conservation/guidelines-collections/plastics-rubbers.html) · [Leather](https://www.canada.ca/en/conservation-institute/services/preventive-conservation/guidelines-collections/leather-skin-fur.html)

Surface pathways for coating failure, rising damp and paving distress were informed by the National Park Service's treatment briefs and the Federal Highway Administration's illustrated distress guide. [Historic wood paint](https://www.nps.gov/orgs/1739/upload/preservation-brief-10-paint-problems-exterior-woodwork.pdf) · [Masonry moisture](https://www.nps.gov/orgs/1739/upload/preservation-brief-01-cleaning-masonry.pdf) · [Historic concrete](https://www.nps.gov/orgs/1739/upload/preservation-brief-15-concrete.pdf) · [Pavement distress](https://www.fhwa.dot.gov/publications/research/infrastructure/pavements/ltpp/13092/001.cfm)

The environment profiles use environmental sources, surface orientation and material response to approximate water transport, pollutant deposition, wood deterioration and paved-surface wear. [Canadian Conservation Institute on water](https://www.canada.ca/en/conservation-institute/services/agents-deterioration/water.html) · [Relative humidity](https://www.canada.ca/en/conservation-institute/services/agents-deterioration/humidity.html) · [Pollutants](https://www.canada.ca/en/conservation-institute/services/agents-deterioration/pollutants.html) · [USDA Wood Handbook](https://research.fs.usda.gov/treesearch/62269) · [FHWA pavement friction](https://highways.fhwa.dot.gov/sites/fhwa.dot.gov/files/2023-06/FHWA%20Pavement%20Friction%20for%20Road%20Safety%20Primer.pdf#page=10)
