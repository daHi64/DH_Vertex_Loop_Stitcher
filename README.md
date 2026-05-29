# DH_Vertex/Loop Stitcher

A Blender add-on for snapping vertices and edge loops across multiple objects with active-loop highlighting and automatic loop direction correction.

---

## Features

* Vertex and edge-loop snapping across multiple objects
* Automatic loop order detection
* Automatic reverse-direction correction
* GPU-based active loop highlight
* Three snapping modes:
  * First
  * Active
  * Midpoint
* Open loop and closed loop support
* Multi-object Edit Mode workflow
---
## Compatibility
Blender 3.x / 4.x / 5.x compatible

---

# Installation

1. Download DH_Vertex/Loop Stitcher.py
2. Open Blender
3. Go to:Edit → Preferences → Add-ons`
4. Click Install
5. Select DH_Vertex/Loop Stitcher.py
6. Enable the add-on



## Usage

### Basic Workflow
1. Select multiple mesh objects
2. Enter Edit Mode
3. Select vertices or edge loops
4. Make the destination object active
5. Open:N Panel → DH Tools → Vertex/Loop Snap
6. Choose a snapping mode


---

## Snap Modes

### First

Move the active selection to the non-active selection.
Non-active becomes the reference
* Active follows
* Active

---

Move the non-active selection to the active selection.
Active becomes the reference
Other objects follow


### Midpoint
Move both selections to the average midpoint.
Useful for:

Symmetrical adjustments
Gap correction
Alignment cleanup


## Active Highlight
Enable:
Highlight Active Loop
to display the active edge loop in cyan using GPU rendering.
This makes it easier to identify the current reference loop during multi-object editing.

## Automatic Features
### Automatic Loop Direction Correction
The add-on automatically compares loop start distances and reverses loop direction when necessary.
This allows snapping even when loops are selected in opposite directions.

### Vertex Count Difference Warning
If the vertex count difference becomes too large, the add-on displays a warning:
Vertex count difference is too large

## Location
3D Viewport
 └ Sidebar (N)
    └ DH Tools
       └ Vertex/Loop Snap

## Recommended Use Cases

Hard surface modeling
Vehicle modeling
Mechanical modeling
Retopology workflows
Seam alignment
Multi-part mesh stitching
CAD-style modeling workflows


## Limitations
Edit Mode only
Mesh objects only
Non-selected vertices are ignored
Complex branching loops are not fully supported

## License
This project is licensed under the MIT License.
See LICENSE.

## Author
Dahi64

## Changelog
See CHANGELOG.md




