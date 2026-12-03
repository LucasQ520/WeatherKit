# Surface detail texture

`surface-detail.png` is a 512 × 512 data texture. Each channel holds a different grayscale detail field. The package uses those fields inside procedural placement masks. All three source textures are available under [Poly Haven's CC0 license](https://polyhaven.com/license).

| Channel | Source | Processing |
| --- | --- | --- |
| Red | [Rusty Metal 02](https://polyhaven.com/a/rusty_metal_02), Rob Tuytel | Resampled the 1K displacement map, removed its low frequencies with a 7-pixel Gaussian filter, and stretched the remaining values. |
| Green | [Concrete Moss](https://polyhaven.com/a/concrete_moss), Rob Tuytel | Combined green chroma and local luminance contrast from the resampled 1K diffuse map to obtain granular foliage details. |
| Blue | [Wood Peeling Paint Weathered](https://polyhaven.com/a/wood_peeling_paint_weathered), Rob Tuytel and Dimitrios Savva | Resampled and normalized the source's 1K coating mask. |

The green channel supplies breakup for moss and the edges of procedural mold colonies. WeatherKit loads the atlas as Non-Color data and packs it into saved scenes that use it.

Source download SHA-256 hashes

- Rust displacement `1e3ea9b808de5c194d2858777936e5e54163468ad4c8510787a3daac12956ed9`
- Moss diffuse `7a3f88bcdf20c2b6b1851549594611c0c24677d4f42c669a21d4367b8f5aeacc`
- Flaking paint mask `7938f40b9504edb595fc35ffb757eda9a14d4dc65374a56677cf6f2d012d0c25`
