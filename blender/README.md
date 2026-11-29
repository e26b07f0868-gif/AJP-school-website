# AJP Sports Club — Blender 3D Architectural Pipeline

This directory contains the authentic 3D architectural model generator for the **AJP Sports Club Master Plan (28,140 sq.ft.)** at A.J.P. Senior Secondary School.

## Model Highlights
- **Total Area**: 28,140 sq.ft.
- **Facilities Modeled**:
  - **Indoor Badminton Hall + Gym + Reception**: 5,200 sq.ft. (2 pro courts, glass lobby, blue structural steel roof).
  - **Twin-Lane Cricket Box**: 2,600 sq.ft. (2 clay practice pitches, safety netting enclosure, spectator pavilion & washroom block).
  - **Swimming Pool**: 1,350 sq.ft. (azure mosaic basin, water shader, poolside loungers and resort parasols).
  - **Volleyball Court**: 1,800 sq.ft. (regulation synthetic blue play area with terracotta apron and net).
  - **Running Track Loop**: 8,000 sq.ft. (4-lane terracotta synthetic track with curve geometry, ~190–200m perimeter).
  - **Parking Lot**: 3,000 sq.ft. (10 car bays with 3D parked vehicles).
  - **South Road & Main Entrance Gate**: Sandstone pillars, overhead beam with architectural signage, and pedestrian walkways.
  - **Perimeter Landscaping**: 3D procedural shade trees surrounding the track loop.

## How to Run with Blender

### Headless Generation (.blend + .glb)
```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --python blender/generate_ajp_sports_club.py
```
This generates:
1. `blender/ajp-sports-club.blend` — Full editable Blender project with PBR materials, cameras, and lighting.
2. `public/assets/ajp-sports-club.glb` — Optimized binary glTF for web embedding and Three.js / Model-Viewer.

### Open Interactively in Blender
```bash
open -a Blender blender/ajp-sports-club.blend
```

### Blender Viewport Shortcuts in the Web Viewer
- **Numpad 7**: Top-Down Master View
- **Numpad 1**: Front Elevation Gate View
- **Numpad 3**: Side Perspective
- **Numpad 0**: Aerial 3D Hero Perspective
- **Shading Modes**:
  - `PBR / EEVEE`: Photorealistic materials, reflections, soft shadows.
  - `Clay`: Architectural maquette with ambient occlusion.
  - `Wireframe`: CAD blueprint geometry mesh.
