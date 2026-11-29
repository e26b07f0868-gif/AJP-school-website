"""
AJP Sports Club (28,140 sq.ft.) - Procedural Blender 3D Scene & GLTF/GLB Exporter
Author: A.J.P. Senior Secondary School Architectural Planning Team
Compatibility: Blender 3.x, 4.x, 5.x (Python bpy)

Usage:
  # Run in background to generate .blend and .glb:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python blender/generate_ajp_sports_club.py

  # Or open directly with Blender UI:
  /Applications/Blender.app/Contents/MacOS/Blender blender/ajp-sports-club.blend
"""

import sys
import math
import os

try:
    import bpy
    import bmesh
except ImportError:
    print("Error: This script must be executed within Blender via: blender --background --python <script>")
    sys.exit(1)

def clear_scene():
    """Wipe default cube, lights, cameras, and orphan data."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for block in bpy.data.meshes:
        bpy.data.meshes.remove(block)
    for block in bpy.data.materials:
        bpy.data.materials.remove(block)
    for block in bpy.data.cameras:
        bpy.data.cameras.remove(block)
    for block in bpy.data.lights:
        bpy.data.lights.remove(block)

def create_pbr_material(name, color=(0.8, 0.8, 0.8, 1.0), roughness=0.5, metallic=0.0, specular=0.5, emission=None, alpha=1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = roughness
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metallic
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = specular
        elif "Specular" in bsdf.inputs:
            bsdf.inputs["Specular"].default_value = specular
        if alpha < 1.0:
            if "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = alpha
            mat.blend_method = 'BLEND'
        if emission:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = emission[0]
                bsdf.inputs["Emission Strength"].default_value = emission[1]
            elif "Emission" in bsdf.inputs:
                bsdf.inputs["Emission"].default_value = emission[0]
    return mat

def build_sports_club_scene():
    clear_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.length_unit = 'METERS'

    # World background & ambient lighting
    world = bpy.data.worlds.new("AJP_World")
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs["Color"].default_value = (0.78, 0.88, 1.0, 1.0) # Sky blue
        bg_node.inputs["Strength"].default_value = 0.85
    scene.world = world

    # Sun Light (Warm afternoon sun casting crisp architectural shadows)
    sun_data = bpy.data.lights.new(name="GoldenSun", type='SUN')
    sun_data.energy = 4.5
    sun_data.color = (1.0, 0.96, 0.88)
    sun_data.angle = math.radians(2.5) # Soft shadow edge
    sun_obj = bpy.data.objects.new(name="SunLight", object_data=sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.location = (45, -40, 65)
    sun_obj.rotation_euler = (math.radians(52), math.radians(18), math.radians(-38))

    # Materials
    mat_turf = create_pbr_material("Turf_Grass", color=(0.14, 0.42, 0.18, 1.0), roughness=0.88)
    mat_track = create_pbr_material("RunningTrack_Terracotta", color=(0.78, 0.28, 0.17, 1.0), roughness=0.72)
    mat_white_line = create_pbr_material("CourtMarking_White", color=(0.95, 0.95, 0.95, 1.0), roughness=0.4)
    mat_asphalt = create_pbr_material("Asphalt_Road", color=(0.18, 0.20, 0.24, 1.0), roughness=0.85)
    mat_badminton_court = create_pbr_material("Badminton_GreenTurf", color=(0.06, 0.48, 0.32, 1.0), roughness=0.55)
    mat_blue_roof = create_pbr_material("SteelRoof_Blue", color=(0.22, 0.35, 0.55, 1.0), roughness=0.42, metallic=0.3)
    mat_concrete = create_pbr_material("Concrete_Paved", color=(0.82, 0.80, 0.74, 1.0), roughness=0.75)
    mat_sandstone = create_pbr_material("Sandstone_Pillars", color=(0.72, 0.55, 0.38, 1.0), roughness=0.68)
    mat_glass = create_pbr_material("ArchitecturalGlass", color=(0.65, 0.82, 0.95, 0.35), roughness=0.1, alpha=0.35)
    mat_pool_water = create_pbr_material("PoolWater_Azure", color=(0.06, 0.58, 0.88, 0.82), roughness=0.08, metallic=0.1, alpha=0.82)
    mat_cricket_pitch = create_pbr_material("CricketPitch_Clay", color=(0.76, 0.64, 0.44, 1.0), roughness=0.82)
    mat_volleyball_blue = create_pbr_material("Volleyball_RoyalBlue", color=(0.12, 0.36, 0.72, 1.0), roughness=0.6)
    mat_volleyball_apron = create_pbr_material("Volleyball_Terracotta", color=(0.82, 0.42, 0.22, 1.0), roughness=0.65)
    mat_netting = create_pbr_material("CricketNet_Mesh", color=(0.35, 0.85, 0.45, 0.45), roughness=0.5, alpha=0.45)
    mat_tree_trunk = create_pbr_material("Bark_Brown", color=(0.36, 0.25, 0.18, 1.0), roughness=0.9)
    mat_foliage = create_pbr_material("Foliage_Emerald", color=(0.18, 0.52, 0.22, 1.0), roughness=0.8)

    # 1. Base Ground (140m x 93.3m)
    bpy.ops.mesh.primitive_plane_add(size=1.0, enter_editmode=False, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "AJP_BaseGround"
    ground.scale = (140, 93.3, 1)
    ground.data.materials.append(mat_turf)

    # Southern Public Road
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -42, 0.05))
    road = bpy.context.active_object
    road.name = "South_Public_Road"
    road.scale = (140, 10, 0.1)
    road.data.materials.append(mat_asphalt)

    # 2. Running Track (Perimeter Loop: 8,000 sq.ft., ~190-200m)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 3, 0.08))
    track = bpy.context.active_object
    track.name = "Running_Track_Loop"
    track.scale = (122, 70, 0.12)
    track.data.materials.append(mat_track)

    # Track Inner Lawn
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 3, 0.12))
    inner_lawn = bpy.context.active_object
    inner_lawn.name = "Track_Inner_Lawn"
    inner_lawn.scale = (108, 56, 0.14)
    inner_lawn.data.materials.append(mat_turf)

    # Paved Central Avenues
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 3, 0.15))
    spine = bpy.context.active_object
    spine.name = "Central_Pedestrian_Spine"
    spine.scale = (3.2, 54, 0.12)
    spine.data.materials.append(mat_concrete)

    # 3. Indoor Badminton Hall + Gym + Reception (5,200 sq.ft.)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-33, 4, 3.2))
    hall = bpy.context.active_object
    hall.name = "Badminton_Hall_Main_Building"
    hall.scale = (27, 30, 6.4)
    hall.data.materials.append(mat_concrete)

    # Blue Roof Perimeter Trusses
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-33, 4, 6.6))
    roof = bpy.context.active_object
    roof.name = "Badminton_Hall_Blue_Roof"
    roof.scale = (28, 31, 0.8)
    roof.data.materials.append(mat_blue_roof)

    # Interior Courts Inset (Green Pro Badminton Floors)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(-33, 4, 6.7))
    court_plane = bpy.context.active_object
    court_plane.name = "Badminton_2Courts_Surface"
    court_plane.scale = (20, 22, 1)
    court_plane.data.materials.append(mat_badminton_court)

    # Reception Canopy & Glass Lobby (South Entry)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-33, -12, 2.2))
    reception = bpy.context.active_object
    reception.name = "Reception_Glass_Lobby"
    reception.scale = (14, 4, 4.4)
    reception.data.materials.append(mat_glass)

    # 4. 10-Car Parking Lot (3,000 sq.ft.)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-33, -20, 0.12))
    parking = bpy.context.active_object
    parking.name = "Parking_Lot_10Cars"
    parking.scale = (28, 12, 0.14)
    parking.data.materials.append(mat_asphalt)

    # 10 Parked Low-Poly 3D Cars
    car_palette = [
        (0.9, 0.9, 0.92, 1.0),
        (0.18, 0.45, 0.85, 1.0),
        (0.12, 0.14, 0.18, 1.0),
        (0.75, 0.22, 0.18, 1.0),
        (0.55, 0.58, 0.62, 1.0),
        (0.15, 0.55, 0.35, 1.0),
        (0.88, 0.88, 0.85, 1.0),
        (0.22, 0.25, 0.32, 1.0),
        (0.85, 0.65, 0.18, 1.0),
        (0.32, 0.34, 0.38, 1.0),
    ]
    for i in range(10):
        car_mat = create_pbr_material(f"Car_Color_{i}", color=car_palette[i], roughness=0.32, metallic=0.45)
        cx = -44.5 + i * 2.55
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, -20, 0.6))
        car = bpy.context.active_object
        car.name = f"Car_{i+1}"
        car.scale = (1.8, 3.6, 0.9)
        car.data.materials.append(car_mat)

    # 5. Twin-Lane Cricket Box (2,600 sq.ft.) + Washroom + Benches
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-3.5, 4, 0.16))
    cricket_turf = bpy.context.active_object
    cricket_turf.name = "Cricket_Box_Turf"
    cricket_turf.scale = (20, 27, 0.2)
    cricket_turf.data.materials.append(mat_turf)

    # 2 Clay Pitches
    for pi, px in enumerate([-7.0, 0.0]):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, 4, 0.2))
        pitch = bpy.context.active_object
        pitch.name = f"Cricket_Pitch_Lane_{pi+1}"
        pitch.scale = (3.2, 22, 0.1)
        pitch.data.materials.append(mat_cricket_pitch)

    # 3D Steel Truss Cricket Net Enclosure
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-3.5, 4, 3.3))
    cricket_net = bpy.context.active_object
    cricket_net.name = "Cricket_Netting_Cage"
    cricket_net.scale = (20, 27, 6.2)
    cricket_net.data.materials.append(mat_netting)

    # Washroom & Spectator Benches Pavilions
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-8.5, -11.5, 1.6))
    washroom = bpy.context.active_object
    washroom.name = "Cricket_Washroom_Block"
    washroom.scale = (9.5, 4.2, 3.2)
    washroom.data.materials.append(mat_concrete)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.5, -11.5, 1.6))
    benches = bpy.context.active_object
    benches.name = "Cricket_Spectator_Benches"
    benches.scale = (9.5, 4.2, 3.2)
    benches.data.materials.append(mat_concrete)

    # 6. Swimming Pool (1,350 sq.ft.)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(31, 14, 0.2))
    pool_deck = bpy.context.active_object
    pool_deck.name = "Swimming_Pool_Deck"
    pool_deck.scale = (28, 14.5, 0.25)
    pool_deck.data.materials.append(mat_concrete)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(31, 14, 0.25))
    water = bpy.context.active_object
    water.name = "Swimming_Pool_Water"
    water.scale = (22, 10, 0.1)
    water.data.materials.append(mat_pool_water)

    # Poolside Umbrellas
    for ux in [19, 43]:
        for uz in [9.5, 14.0, 18.5]:
            bpy.ops.mesh.primitive_cone_add(radius1=1.2, depth=0.6, location=(ux, uz, 2.0))
            umb = bpy.context.active_object
            umb.name = f"Pool_Parasol_{ux}_{uz}"
            umb.data.materials.append(create_pbr_material("Parasol_Canvas", color=(0.95, 0.92, 0.82, 1.0), roughness=0.6))

    # 7. Volleyball Court (1,800 sq.ft.)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(31, -4, 0.2))
    vb_apron = bpy.context.active_object
    vb_apron.name = "Volleyball_Court_Apron"
    vb_apron.scale = (28, 15.5, 0.22)
    vb_apron.data.materials.append(mat_volleyball_apron)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(31, -4, 0.25))
    vb_court = bpy.context.active_object
    vb_court.name = "Volleyball_Blue_Play_Area"
    vb_court.scale = (22, 11, 0.1)
    vb_court.data.materials.append(mat_volleyball_blue)

    # Volleyball Net
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(31, -4, 1.4))
    vb_net = bpy.context.active_object
    vb_net.name = "Volleyball_Regulation_Net"
    vb_net.scale = (0.1, 11, 2.4)
    vb_net.data.materials.append(mat_white_line)

    # 8. Main Entrance Gate (South Center)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-4.5, -28, 2.2))
    gate_l = bpy.context.active_object
    gate_l.name = "Gate_Pillar_Left"
    gate_l.scale = (1.5, 1.5, 4.4)
    gate_l.data.materials.append(mat_sandstone)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(4.5, -28, 2.2))
    gate_r = bpy.context.active_object
    gate_r.name = "Gate_Pillar_Right"
    gate_r.scale = (1.5, 1.5, 4.4)
    gate_r.data.materials.append(mat_sandstone)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -28, 4.6))
    gate_beam = bpy.context.active_object
    gate_beam.name = "Gate_Signage_Beam"
    gate_beam.scale = (11, 1.8, 1.1)
    gate_beam.data.materials.append(create_pbr_material("Gate_Header_Steel", color=(0.14, 0.18, 0.24, 1.0), roughness=0.35))

    # 9. Perimeter Trees
    for x in range(-54, 55, 9):
        add_tree(x, 34, mat_tree_trunk, mat_foliage)
        if abs(x) > 8 and x > -46:
            add_tree(x, -28, mat_tree_trunk, mat_foliage)
    for z in range(-24, 30, 9):
        add_tree(-58, z, mat_tree_trunk, mat_foliage)
        add_tree(58, z, mat_tree_trunk, mat_foliage)

    # 10. Cameras: Top Master View (Numpad 7) and Aerial Perspective
    cam_top_data = bpy.data.cameras.new("Camera_TopMasterView")
    cam_top_data.type = 'PERSP'
    cam_top_data.lens = 45
    cam_top = bpy.data.objects.new("Camera_TopMasterView", cam_top_data)
    scene.collection.objects.link(cam_top)
    cam_top.location = (0, 0, 115)
    cam_top.rotation_euler = (0, 0, 0)

    cam_aerial_data = bpy.data.cameras.new("Camera_AerialPerspective")
    cam_aerial_data.type = 'PERSP'
    cam_aerial_data.lens = 38
    cam_aerial = bpy.data.objects.new("Camera_AerialPerspective", cam_aerial_data)
    scene.collection.objects.link(cam_aerial)
    cam_aerial.location = (25, -75, 58)
    cam_aerial.rotation_euler = (math.radians(56), 0, math.radians(-18))

    scene.camera = cam_top
    print("AJP Sports Club 3D Model created successfully in Blender!")

def add_tree(x, y, mat_trunk, mat_crown):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.35, depth=2.0, location=(x, y, 1.0))
    trunk = bpy.context.active_object
    trunk.name = f"Tree_Trunk_{x}_{y}"
    trunk.data.materials.append(mat_trunk)

    bpy.ops.mesh.primitive_ico_sphere_add(radius=1.8, subdivisions=2, location=(x, y, 3.2))
    crown = bpy.context.active_object
    crown.name = f"Tree_Foliage_{x}_{y}"
    crown.data.materials.append(mat_crown)

def main():
    build_sports_club_scene()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    blend_path = os.path.join(script_dir, "ajp-sports-club.blend")
    glb_path = os.path.join(os.path.dirname(script_dir), "public", "assets", "ajp-sports-club.glb")

    print(f"Saving Blender file to: {blend_path}")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    print(f"Exporting GLTF/GLB to: {glb_path}")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        use_selection=False,
        export_materials='EXPORT',
        export_cameras=True,
        export_lights=True,
        export_yup=True
    )
    print("Done! Export completed successfully.")

if __name__ == "__main__":
    main()
