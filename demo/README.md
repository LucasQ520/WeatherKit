# Demonstration scenes

## Rebuild the demos

Generate the demo textures with Python and Pillow, then build the scenes with Blender. The artwork script takes a local source photograph and a directory containing the system font files named in the script. Substitute fonts with the same input filenames if rebuilding on another platform.

    python demo/artwork.py /path/to/print /path/to/Point_Reyes_Lighthouse_3.jpg --fonts /path/to/fonts
    blender -b --factory-startup --python-exit-code 1 --python demo/build.py -- /path/to/print /path/to/WeatherKit-Archive.blend
    blender -b --factory-startup --python-exit-code 1 --python demo/build.py -- /path/to/print /path/to/WeatherKit-Architecture.blend --architecture
    blender -b --factory-startup --python-exit-code 1 --python demo/environments.py -- apartment /path/to/print /path/to/WeatherKit-Apartment.blend
    blender -b --factory-startup --python-exit-code 1 --python demo/environments.py -- ground /path/to/print /path/to/WeatherKit-Ground.blend
    blender -b --factory-startup --python-exit-code 1 --python demo/environments.py -- wood /path/to/print /path/to/WeatherKit-Wood.blend
    blender -b --factory-startup --python-exit-code 1 --python demo/street.py -- /path/to/WeatherKit-Street.blend
    blender -b /path/to/WeatherKit-Archive.blend --python-exit-code 1 --python demo/render.py -- /path/to/renders --stages
    python demo/compare.py /path/to/renders /path/to/comparisons --stages --font /path/to/arial.ttf

For the scanned versions, download the maps listed in the demo credits into one subdirectory per Poly Haven asset ID. Keep the original map filenames. Pass this parent directory as `--stock` to the archive and street builders, and as the stock argument to the comparison and location builders.

    blender -b --factory-startup --python-exit-code 1 --python demo/exposure.py -- /path/to/print /path/to/stock /path/to/WeatherKit-Environments.blend
    blender -b --factory-startup --python-exit-code 1 --python demo/locations.py -- kitchen /path/to/stock /path/to/WeatherKit-Kitchen.blend --crate /path/to/wooden_crate_01_1k.blend
    blender -b --factory-startup --python-exit-code 1 --python demo/locations.py -- village /path/to/stock /path/to/WeatherKit-Jiangnan.blend
    blender -b /path/to/WeatherKit-Environments.blend --python-exit-code 1 --python demo/render_environments.py -- /path/to/renders/Environments
    blender -b /path/to/WeatherKit-Environments.blend --python-exit-code 1 --python demo/render_environments.py -- "/path/to/renders/Aging Range" --size 1152 --phases light moderate extreme
    blender -b /path/to/WeatherKit-Archive.blend --python-exit-code 1 --python demo/render_environments.py -- "/path/to/renders/Stock Close-ups" --suite archive --size 1664 --environments neutral rain interior kitchen coast desert
    python demo/compare.py /path/to/renders /path/to/comparisons --environment-studies --font /path/to/arial.ttf

The 0.4 close-up study compares the saved 0.3 scenes with upgraded copies under fixed cameras. Its added subjects are a scanned toolbox and an overcast HDRI. Run `blender -b --python demo/refinements.py -- --help` for the inputs.

The 0.5 studies use the saved 0.4 toolbox, tabletop and street plus the original comparison bay. The benchmark keeps Age at 0.70 and offers a separate environmental influence setting. Run `blender -b --python demo/material_study.py -- --help` for the inputs.

[Asset credits](CREDITS.md)
