# Contributing to WeatherKit

For a bug report, include the WeatherKit version, Blender version, operating system, renderer, and steps to reproduce. A small shareable Blender file helps with material and geometry issues. Remove private assets and local paths before attaching it.

Keep changes focused. Preserve authored material inputs and make any new shape effect reversible. Visual changes should include comparable Blender renders with matching camera, lighting, and exposure.

Use Blender 4.5 or later to build the extension and run the functional checks from the repository root.

    blender --command extension build --source-dir weatherkit --output-dir /path/to/builds
    blender --command extension validate /path/to/builds/weatherkit-0.8.2.zip
    blender -b --factory-startup --python-exit-code 1 --python tests/blender_check.py

Credit external assets and document their licenses. Update the user guide and changelog when behavior changes.
