# Changelog

## 0.8.2 Public Beta

- Added a public beta installation guide and documented Material Preview limits.
- Simplified sidebar labels and status text. Added a shorter installation guide, contribution instructions, and issue templates.

## 0.8.1

- Broke up long cracks on the sides of finished boards and reduced edge relief and gloss where the finish wears. Broad face damage keeps its full depth.

## 0.8.0

- Added grain-aligned splits, lifted fibers, eroded grain, deeper impacts and clearer worn finish on timber. Optional Cycles displacement adds depth to broad wood damage on subdivided meshes.
- Extended the physical damage and relief ranges while retaining original normal-map connections and independent fading and bleaching controls.
- Added eroded mortar, exposed concrete aggregate, asphalt binder wear, glaze and grout damage, cardboard fiber damage and leather cracking. Strengthened metal pits and carton compression.

## 0.7.0

- Separated pigment fading and UV bleaching from the timing of material deterioration. Added separate darkening, discoloration, and dirt controls.
- Revised wood aging to keep authored grain in worn clear finishes. Added timber patina, absorbed moisture and oil, grey weathering, grain separation, and damp rot. Added eight wood condition starting points.
- Reviewed all material families for pale age overlays. Local salt, wax bloom, paper damage, and exposed substrate retain their own effects.
- Added controlled walnut comparisons from original to extreme wear with fading and bleaching disabled.

## 0.6.1

- Before and After follow the application scope. Solid and Wireframe views offer a shortcut to Material Preview.
- Presets can be imported or pasted onto an unweathered Principled material and remember the last strength of muted effects.
- Combined mask preview includes the editable layer stack. Added per-layer placement inputs and seed controls, and corrected opacity and wet coat blending.
- Added an empty Cycles bake image command. The sidebar checks that the selected materials have unconnected image targets before baking.
- Broke up continuous mineral and algae bands at wall bases, reserved salt rings for ground surfaces, sharpened plaster failure boundaries, and added subtle rain impacts to the puddle coat normal.

## 0.6.0

- Added Quick, Customize and Advanced sidebars, a rendered preset library, and clearer feedback for selection, assignment and shared materials.
- Added individual effect switches and resets, settings transfer across selected objects, and a seed randomizer.
- Added editable shader layers with ordering, coverage, artwork color preservation, individual mask preview and JSON round-tripping.
- Restored warm brown corrosion at chipped metal lips while keeping dark oxidation and pitting independently adjustable. Added raised moss structure and refined cooking residue and damp plaster damage.

## 0.5.0

- Reworked asphalt fractures, exposed aggregate, repair seams, and the transition from dry binder to standing water.
- Added tabletop water rings, dents, and grease marks while keeping color and relief from the source grain.
- Broke up corrosion along seams and layered dark and fresh oxide. Added brick spalling and optional per-brick variation.
- Gave environmental deposits separate pathways for windblown sand, wet biofilm, salt fronts, aged timber, and brittle finishes.
- Added matched close-ups and a fixed Age 0.70 benchmark runner with adjustable environmental influence.

## 0.4.0

- Reworked runoff, oil, dust, salt and organic growth placement around identifiable sources and surface features.
- Localized metal oxidation to exposed alloy and damaged coatings. Added an input for existing coating defects.
- Added offline CC0 masks for fine rust, moss and coating detail, with a procedural setting.
- Added separate liquid-coat roughness and normal responses. Updated the normal diagnostic to camera-space RGB.
- Refined wood scratches and varnish wear, and used object units for ground aggregate on curved UV-mapped surfaces.

## 0.3.0

- Rebuilt the environment presets around runoff, capillary rise, surface films, airborne deposition, oxidation, and biological growth.
- Added independent environmental influence, color influence, material damage and wetness controls. Environment changes preserve artist adjustments.
- Added grain alignment and grain-following detail for wood. The archive uses individual jointed boards and scanned wood and stone maps.
- Added the optional Puddle Basin modifier for shallow ground depressions with an output moisture mask.
- Added a fixed environment comparison scene, close-up test cameras, diagnostic outputs and packed kitchen, Jiangnan passage and street studies.

## 0.2.0

- Reworked painted, raw, outdoor and interior wood with grain beneath the finish, local touch wear, moisture stains, varnish loss and scratches.
- Expanded masonry, corrosion, paperboard, preserved printing and everyday-material responses.
- Added six ground profiles for repairs, wheel paths, foot traffic, stains, localized moisture and growth in joints.
- Added four-sided paper tearing, sparse fiber geometry and an optional Board Shape modifier.
- Added Basic and Advanced sidebar modes, four aging shortcuts, Blend, placement controls and opt-in updates for saved shaders and modifiers.
- Kept the original demo layouts and added editable apartment, ground, wood and street studies with five fixed-lighting stages.

## 0.1.0

- Added non-destructive Principled BSDF integration with local overrides, shared edits, before/after and mask preview.
- Added nine paper profiles, fourteen adjustable paper surface effects and the optional Paper Shape modifier.
- Added fabric, canvas, leather, rubber and everyday prop profiles alongside the first architectural material presets.
- Added environment presets, JSON preset transfer, editable demos and Blender background validation.
