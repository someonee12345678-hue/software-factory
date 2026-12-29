# Photo Factory isolated installation — 2026-12-29

Installed the previously verified candidate modules and test files into a separate Python 3.12 virtual environment in the ChatGPT Linux workspace, using the pre-existing Pillow 13.0.0 installation via system-site-packages. File bytes compared to the previously verified candidate checkout. Imported both modules from the new site-packages location with Python isolated mode, outside the source checkout. 19/19 tests passed again (11 raster, 8 pinned graph). No network, new package retrieval, user images, credentials, live services, or AI rendering.

This is a test installation of the local raster worker and offline workflow validator only. It is not a ComfyUI installation, not independently audited, and not a production release. Virtual environment shares existing host packages; it is not a security sandbox or reproducible dependency lock.

Environment inventory reports only the attached ChatGPT workspace. No authorized user-server connection was available. No production deployment or protected file modification; existing release incident #6 and regression failures remain open. Previous attempts to install sqlite-vec and comfy-mcp were unavailable through official PyPI.

UNDO: discard the isolated virtual environment; no live service or repository main changes.
