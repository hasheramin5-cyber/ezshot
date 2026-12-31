# SPDX-License-Identifier: Apache-2.0
"""EzShot core package.

This package never imports Blender Python modules (bpy, bmesh, mathutils, etc.).
Blender integration lives in renderers/blender_worker/ under GPL-3.0-or-later
and runs in a separate subprocess communicating via JSON files on disk.
"""

__version__ = "0.1.0"
