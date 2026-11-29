"""
AJP Sports Club (28,140 sq.ft.) — Elite Architectural & Structural Blender 3D Generator
Author: A.J.P. Senior Secondary School Architectural & Civil Engineering Team
Compatibility: Blender 3.x, 4.x, 5.x (Python bpy)

Run headless to generate .blend and .glb:
  blender --background --python blender/generate_ajp_sports_club.py
"""

import sys
import math
import os

try:
    import bpy
    import bmesh
except ImportError:
    print("Error: Run inside Blender via: blender --background --python blender/generate_ajp_sports_club.py")
    sys.exit(1)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for collection in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for block in list(collection):
            collection.remove(block)


def make_mat(name, color=(0.8, 0.8, 0.8, 1.0), roughness=0.5, metallic=0.0, emission=None, alpha=1.0):
    mat = bpy.data.materials.new(name=name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = roughness
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metallic
        if alpha < 1.0:
            if "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = alpha
            if hasattr(mat, "blend_method"):
                mat.blend_method = 'BLEND'
        if emission:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = emission[0]
                bsdf.inputs["Emission Strength"].default_value = emission[1]
            elif "Emission" in bsdf.inputs:
                bsdf.inputs["Emission"].default_value = emission[0]
    return mat


def add_box(name, loc, scale, mat, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    if mat:
        obj.data.materials.append(mat)
    if bevel > 0:
        mod = obj.modifiers.new(name="Bevel", type='BEVEL')
        mod.width = bevel
        mod.segments = 2
    return obj


def add_cyl(name, loc, radius, depth, mat, vertices=16, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_rounded_track_strip(name, width_x, depth_y, radius, track_w, z_pos, z_thick, mat):
    """Creates a true stadium rounded-rectangle loop mesh using BMesh."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    segs = 64
    half_x = width_x / 2.0 - radius
    half_y = depth_y / 2.0 - radius

    outer_pts = []
    inner_pts = []
    r_out = radius + track_w / 2.0
    r_in = max(0.5, radius - track_w / 2.0)

    corners = [
        (half_x, half_y, 0.0),
        (-half_x, half_y, math.pi * 0.5),
        (-half_x, -half_y, math.pi),
        (half_x, -half_y, math.pi * 1.5),
    ]
    pts_per_corner = segs // 4
    for cx, cy, start_ang in corners:
        for i in range(pts_per_corner):
            ang = start_ang + (math.pi * 0.5) * (i / pts_per_corner)
            cos_a = math.cos(ang)
            sin_a = math.sin(ang)
            outer_pts.append((cx + r_out * cos_a, cy + r_out * sin_a))
            inner_pts.append((cx + r_in * cos_a, cy + r_in * sin_a))

    n = len(outer_pts)
    top_out = [bm.verts.new((p[0], p[1], z_pos + z_thick)) for p in outer_pts]
    top_in = [bm.verts.new((p[0], p[1], z_pos + z_thick)) for p in inner_pts]
    bot_out = [bm.verts.new((p[0], p[1], z_pos)) for p in outer_pts]
    bot_in = [bm.verts.new((p[0], p[1], z_pos)) for p in inner_pts]

    for i in range(n):
        nxt = (i + 1) % n
        bm.faces.new((top_in[i], top_out[i], top_out[nxt], top_in[nxt]))
        bm.faces.new((bot_out[i], bot_in[i], bot_in[nxt], bot_out[nxt]))
        bm.faces.new((bot_out[i], bot_out[nxt], top_out[nxt], top_out[i]))
        bm.faces.new((bot_in[nxt], bot_in[i], top_in[i], top_in[nxt]))

    bm.to_mesh(mesh)
    bm.free()
    if mat:
        obj.data.materials.append(mat)
    return obj


def build_elite_sports_club():
    clear_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.length_unit = 'METERS'

    # World & Sun
    world = bpy.data.worlds.new("AJP_Architectural_World")
    bg_node = world.node_tree.nodes.get("Background") if world.node_tree else None
    if bg_node:
        bg_node.inputs["Color"].default_value = (0.04, 0.08, 0.14, 1.0)
        bg_node.inputs["Strength"].default_value = 0.9
    scene.world = world

    sun_data = bpy.data.lights.new(name="GoldenHour_Sun", type='SUN')
    sun_data.energy = 4.8
    sun_data.color = (1.0, 0.95, 0.86)
    sun_data.angle = math.radians(1.8)
    sun_obj = bpy.data.objects.new(name="GoldenHour_Sun", object_data=sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.location = (55, -48, 82)
    sun_obj.rotation_euler = (math.radians(48), math.radians(16), math.radians(-35))

    # Material Library
    m_plinth = make_mat("Plinth_Slate", (0.08, 0.10, 0.14, 1.0), roughness=0.7, metallic=0.15)
    m_turf_dark = make_mat("Turf_OuterForest", (0.11, 0.30, 0.15, 1.0), roughness=0.88)
    m_turf_lawn = make_mat("Turf_ManicuredLawn", (0.16, 0.44, 0.21, 1.0), roughness=0.82)
    m_turf_stripe = make_mat("Turf_LawnStripe", (0.20, 0.50, 0.25, 1.0), roughness=0.82)
    m_track = make_mat("EPDM_RunningTrack", (0.78, 0.26, 0.16, 1.0), roughness=0.65)
    m_curb = make_mat("Concrete_Curb", (0.82, 0.80, 0.76, 1.0), roughness=0.72)
    m_walkway = make_mat("Travertine_Walkway", (0.85, 0.81, 0.73, 1.0), roughness=0.68)
    m_asphalt = make_mat("Asphalt_Road", (0.15, 0.17, 0.21, 1.0), roughness=0.85)
    m_white = make_mat("LineMarking_White", (0.96, 0.97, 0.98, 1.0), roughness=0.35)
    m_wall = make_mat("Architectural_Stucco", (0.88, 0.85, 0.79, 1.0), roughness=0.65)
    m_steel_roof = make_mat("StandingSeam_BlueSteel", (0.20, 0.34, 0.54, 1.0), roughness=0.38, metallic=0.42)
    m_dark_steel = make_mat("Structural_CharcoalSteel", (0.13, 0.16, 0.22, 1.0), roughness=0.35, metallic=0.65)
    m_badminton = make_mat("BWF_CourtEmerald", (0.06, 0.46, 0.32, 1.0), roughness=0.48)
    m_wood_floor = make_mat("Hardwood_Maple", (0.72, 0.53, 0.34, 1.0), roughness=0.45)
    m_glass = make_mat("CurtainWall_Glass", (0.62, 0.84, 0.96, 0.32), roughness=0.08, metallic=0.1, alpha=0.32)
    m_warm_glow = make_mat("Interior_WarmAmber", (1.0, 0.78, 0.38, 1.0), roughness=0.2, emission=((1.0, 0.72, 0.28, 1.0), 2.4))
    m_sandstone = make_mat("Travertine_Sandstone", (0.74, 0.56, 0.38, 1.0), roughness=0.62)
    m_pitch_clay = make_mat("Cricket_PitchClay", (0.78, 0.65, 0.45, 1.0), roughness=0.78)
    m_net = make_mat("Safety_NetMesh", (0.32, 0.82, 0.44, 0.38), roughness=0.5, alpha=0.38)
    m_pool_tile = make_mat("Pool_AzureMosaic", (0.04, 0.48, 0.78, 1.0), roughness=0.25)
    m_pool_water = make_mat("Pool_CausticWater", (0.12, 0.68, 0.92, 0.78), roughness=0.06, metallic=0.12, alpha=0.78)
    m_vb_blue = make_mat("FIVB_RoyalBlue", (0.11, 0.36, 0.72, 1.0), roughness=0.52)
    m_vb_terra = make_mat("FIVB_TerracottaApron", (0.84, 0.43, 0.22, 1.0), roughness=0.58)
    m_trunk = make_mat("Tree_Bark", (0.35, 0.23, 0.15, 1.0), roughness=0.92)
    m_leaf_1 = make_mat("Foliage_Lush", (0.16, 0.48, 0.20, 1.0), roughness=0.78)
    m_leaf_2 = make_mat("Foliage_Olive", (0.24, 0.56, 0.24, 1.0), roughness=0.78)
    m_parasol = make_mat("Resort_CanvasCream", (0.96, 0.93, 0.84, 1.0), roughness=0.55)
    m_gold = make_mat("Brass_Signage", (0.92, 0.72, 0.28, 1.0), roughness=0.25, metallic=0.85)

    # 1. Architectural Presentation Plinth & Terrain Base (144m x 96m)
    add_box("Maquette_Slate_Plinth", (0, 0, -0.8), (144, 96, 1.4), m_plinth, bevel=0.15)
    add_box("Site_Outer_Terrain", (0, 0, 0.0), (140, 92, 0.2), m_turf_dark)
    add_box("Site_Inner_Campus_Lawn", (0, 2.0, 0.12), (118, 66, 0.08), m_turf_lawn)

    # Southern Main Access Road + Dashed Markings + Curbs
    add_box("South_Access_Road", (0, -39.5, 0.14), (140, 11.0, 0.08), m_asphalt)
    add_box("Road_North_Curb", (0, -33.8, 0.20), (140, 0.45, 0.14), m_curb)
    for dx in range(-62, 64, 7):
        add_box(f"Road_Center_Dash_{dx}", (dx, -39.5, 0.19), (3.6, 0.24, 0.02), m_white)

    # 2. 200m 4-Lane Rounded-Rectangle Running Track Loop (8,000 sq.ft., 3.5m width)
    track_obj = add_rounded_track_strip("Running_Track_200m_Loop", 118.0, 66.0, 15.0, 6.2, 0.14, 0.08, m_track)
    track_obj.location.y = 2.0
    for lane_idx, r_offset in enumerate([-2.2, -0.75, 0.75, 2.2]):
        line_obj = add_rounded_track_strip(
            f"Track_Lane_Line_{lane_idx+1}",
            118.0 + r_offset * 2,
            66.0 + r_offset * 2,
            15.0 + r_offset,
            0.12,
            0.18,
            0.05,
            m_white
        )
        line_obj.location.y = 2.0

    # Internal Paved Walkways & Pedestrian Spine
    add_box("Walkway_Central_Spine", (-0.5, 0.5, 0.17), (3.4, 62.0, 0.06), m_walkway)
    add_box("Walkway_West_Spine", (-17.5, 3.5, 0.17), (2.8, 52.0, 0.06), m_walkway)
    add_box("Walkway_East_Cross", (28.0, 7.5, 0.17), (54.0, 2.6, 0.06), m_walkway)

    # 3. LEFT WING: Indoor Badminton Hall (2 Courts) + Gym + Washroom + Reception (5,200 sq.ft.)
    hx, hy = -33.5, 9.0
    # Hardwood & Emerald Court Floor
    add_box("Badminton_Hall_Subfloor", (hx, hy, 0.24), (26.5, 29.5, 0.16), m_wood_floor)
    # Perimeter Architectural Walls (North, East, West, South with glazed openings)
    add_box("Badminton_Wall_North", (hx, hy + 14.4, 3.2), (26.5, 0.6, 6.0), m_wall)
    add_box("Badminton_Wall_West", (hx - 13.0, hy, 3.2), (0.6, 29.5, 6.0), m_wall)
    add_box("Badminton_Wall_East", (hx + 13.0, hy, 3.2), (0.6, 29.5, 6.0), m_wall)
    add_box("Badminton_Wall_South_L", (hx - 8.5, hy - 14.4, 3.2), (9.5, 0.6, 6.0), m_wall)
    add_box("Badminton_Wall_South_R", (hx + 8.5, hy - 14.4, 3.2), (9.5, 0.6, 6.0), m_wall)

    # Blue Standing-Seam Steel Roof Perimeter & Structural Space-Frame Trusses
    add_box("Badminton_Roof_North", (hx, hy + 12.2, 6.3), (27.4, 5.2, 0.55), m_steel_roof)
    add_box("Badminton_Roof_South", (hx, hy - 12.2, 6.3), (27.4, 5.2, 0.55), m_steel_roof)
    add_box("Badminton_Roof_West", (hx - 11.4, hy, 6.3), (4.6, 19.8, 0.55), m_steel_roof)
    add_box("Badminton_Roof_East", (hx + 11.4, hy, 6.3), (4.6, 19.8, 0.55), m_steel_roof)
    for ty in range(-8, 10, 4):
        add_box(f"Badminton_Steel_Truss_{ty}", (hx, hy + ty, 6.1), (19.0, 0.28, 0.35), m_dark_steel)
    add_box("Badminton_Skylight_Glass", (hx, hy, 6.45), (18.6, 19.4, 0.08), m_glass)

    # 2 Regulation BWF Badminton Courts inside Hall
    for ci, cx_off in enumerate([-4.8, 4.8]):
        cx = hx + cx_off
        cy = hy + 1.5
        add_box(f"BWF_Badminton_Court_{ci+1}", (cx, cy, 0.34), (6.4, 13.8, 0.04), m_badminton)
        # Boundary lines
        add_box(f"BWF_Line_N_{ci+1}", (cx, cy + 6.7, 0.37), (6.1, 0.12, 0.02), m_white)
        add_box(f"BWF_Line_S_{ci+1}", (cx, cy - 6.7, 0.37), (6.1, 0.12, 0.02), m_white)
        add_box(f"BWF_Line_W_{ci+1}", (cx - 3.0, cy, 0.37), (0.12, 13.4, 0.02), m_white)
        add_box(f"BWF_Line_E_{ci+1}", (cx + 3.0, cy, 0.37), (0.12, 13.4, 0.02), m_white)
        # Net & Posts
        add_cyl(f"BWF_Post_L_{ci+1}", (cx - 3.05, cy, 1.1), 0.08, 1.55, m_dark_steel)
        add_cyl(f"BWF_Post_R_{ci+1}", (cx + 3.05, cy, 1.1), 0.08, 1.55, m_dark_steel)
        add_box(f"BWF_Net_{ci+1}", (cx, cy, 1.25), (6.1, 0.06, 0.76), m_white)

    # Reception & Lobby South Glazed Portico
    add_box("Reception_Canopy_Roof", (hx, hy - 16.2, 4.1), (14.5, 4.2, 0.45), m_dark_steel)
    add_box("Reception_Glass_Curtain", (hx, hy - 14.5, 2.0), (11.0, 0.4, 3.8), m_warm_glow)
    add_box("Reception_Sign_Fascia", (hx, hy - 18.2, 4.25), (8.2, 0.25, 0.65), m_gold)

    # 4. 10-Car Parking Zone (3,000 sq.ft.) & Vehicular Gate
    px, py = -33.5, -18.0
    add_box("Parking_Apron_3000sqft", (px, py, 0.16), (26.5, 11.5, 0.06), m_asphalt)
    for bi in range(11):
        bx = px - 12.0 + bi * 2.4
        add_box(f"Parking_Bay_Line_{bi}", (bx, py + 1.2, 0.20), (0.12, 5.2, 0.02), m_white)

    car_colors = [
        (0.92, 0.94, 0.96, 1.0), (0.18, 0.42, 0.84, 1.0), (0.12, 0.15, 0.20, 1.0),
        (0.82, 0.20, 0.18, 1.0), (0.58, 0.62, 0.68, 1.0), (0.14, 0.52, 0.36, 1.0),
        (0.95, 0.92, 0.86, 1.0), (0.22, 0.26, 0.34, 1.0), (0.88, 0.64, 0.16, 1.0),
        (0.28, 0.31, 0.36, 1.0)
    ]
    for ci in range(10):
        c_mat = make_mat(f"Vehicle_Paint_{ci+1}", car_colors[ci], roughness=0.22, metallic=0.65)
        cx = px - 10.8 + ci * 2.4
        cy = py + 1.2
        add_box(f"Car_Body_{ci+1}", (cx, cy, 0.58), (1.72, 3.8, 0.68), c_mat, bevel=0.08)
        add_box(f"Car_Cabin_{ci+1}", (cx, cy - 0.15, 1.05), (1.46, 1.95, 0.52), m_dark_steel, bevel=0.06)

    # Left Road Entry Guard Booth & Boom Barrier
    add_box("Road_Entry_Driveway", (-44.5, -31.5, 0.16), (6.8, 14.0, 0.05), m_asphalt)
    add_box("Security_Guard_Cabin", (-40.2, -28.5, 1.45), (2.4, 2.8, 2.6), m_steel_roof)

    # 5. CENTER WING: Cricket Box (2 Practice Lanes · 2,600 sq.ft.) + Washroom + Benches
    ckx, cky = -4.2, 8.5
    add_box("Cricket_Turf_Base", (ckx, cky, 0.20), (20.5, 27.5, 0.12), m_turf_stripe)
    for li, lx_off in enumerate([-5.0, 5.0]):
        lx = ckx + lx_off
        add_box(f"Cricket_Clay_Pitch_{li+1}", (lx, cky, 0.28), (3.1, 21.5, 0.05), m_pitch_clay)
        add_box(f"Cricket_Crease_N_{li+1}", (lx, cky + 8.8, 0.31), (2.6, 0.12, 0.02), m_white)
        add_box(f"Cricket_Crease_S_{li+1}", (lx, cky - 8.8, 0.31), (2.6, 0.12, 0.02), m_white)
        # 3D Stumps
        for sx in (-0.22, 0.0, 0.22):
            add_cyl(f"Stump_N_{li}_{sx}", (lx + sx, cky + 9.6, 0.68), 0.03, 0.72, m_wood_floor, vertices=8)
            add_cyl(f"Stump_S_{li}_{sx}", (lx + sx, cky - 9.6, 0.68), 0.03, 0.72, m_wood_floor, vertices=8)

    # Structural Steel Portal Ribs for Cricket Cage
    for ry in range(-13, 15, 3):
        add_cyl(f"Cricket_Col_W_{ry}", (ckx - 10.1, cky + ry, 3.2), 0.10, 6.2, m_dark_steel, vertices=10)
        add_cyl(f"Cricket_Col_C_{ry}", (ckx, cky + ry, 3.2), 0.10, 6.2, m_dark_steel, vertices=10)
        add_cyl(f"Cricket_Col_E_{ry}", (ckx + 10.1, cky + ry, 3.2), 0.10, 6.2, m_dark_steel, vertices=10)
        add_box(f"Cricket_Roof_Rib_{ry}", (ckx, cky + ry, 6.25), (20.4, 0.16, 0.16), m_dark_steel)

    add_box("Cricket_Safety_Net_Envelope", (ckx, cky, 3.3), (20.2, 27.2, 6.1), m_net)
    add_box("Cricket_Center_Divider_Net", (ckx, cky, 3.3), (0.08, 27.2, 6.1), m_net)

    # Washroom (M/F) & Benches Pavilions in Front of Cricket Box
    add_box("Cricket_Washroom_Pavilion", (ckx - 5.3, cky - 16.5, 1.55), (9.6, 4.4, 2.9), m_dark_steel)
    add_box("Cricket_Benches_Pavilion", (ckx + 5.3, cky - 16.5, 1.55), (9.6, 4.4, 2.9), m_dark_steel)

    # 6. RIGHT WING (TOP): Swimming Pool (Medium · 1,350 sq.ft.)
    plx, ply = 30.5, 18.5
    add_box("Pool_Travertine_Deck", (plx, ply, 0.22), (28.5, 14.8, 0.16), m_walkway)
    add_box("Pool_Mosaic_Basin", (plx, ply, 0.30), (21.6, 9.8, 0.08), m_pool_tile)
    add_box("Pool_Water_Surface", (plx, ply, 0.36), (21.2, 9.4, 0.06), m_pool_water)
    for lr in range(-3, 4, 2):
        add_cyl(f"Pool_Lane_Rope_{lr}", (plx, ply + lr * 1.15, 0.40), 0.06, 21.0, m_white, vertices=10, rot=(0, math.radians(90), 0))
    for sb in range(-3, 4, 2):
        add_box(f"Pool_Start_Block_{sb}", (plx - 10.9, ply + sb * 1.15, 0.55), (0.55, 0.55, 0.42), m_dark_steel)

    # Poolside Sun Loungers & Resort Parasols
    for ux in (plx - 12.5, plx + 12.5):
        for uy in (ply - 4.2, ply, ply + 4.2):
            add_cyl(f"Parasol_Pole_{ux}_{uy}", (ux, uy, 1.1), 0.06, 1.8, m_wood_floor, vertices=8)
            bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=1.35, depth=0.65, location=(ux, uy, 2.05))
            cone = bpy.context.active_object
            cone.name = f"Parasol_Canopy_{ux}_{uy}"
            cone.data.materials.append(m_parasol)
            add_box(f"Pool_Lounger_{ux}_{uy}", (ux, uy - 1.1, 0.42), (0.85, 1.9, 0.22), m_white)

    # 7. RIGHT WING (MIDDLE): Volleyball Court (Indoor Extension · 1,800 sq.ft.)
    vbx, vby = 30.5, -1.5
    add_box("Volleyball_Terracotta_Apron", (vbx, vby, 0.22), (28.5, 15.6, 0.14), m_vb_terra)
    add_box("Volleyball_RoyalBlue_Court", (vbx, vby, 0.30), (21.6, 11.2, 0.06), m_vb_blue)
    # Boundary & Attack Lines
    add_box("VB_Line_N", (vbx, vby + 5.5, 0.34), (21.6, 0.14, 0.02), m_white)
    add_box("VB_Line_S", (vbx, vby - 5.5, 0.34), (21.6, 0.14, 0.02), m_white)
    add_box("VB_Line_W", (vbx - 10.7, vby, 0.34), (0.14, 11.2, 0.02), m_white)
    add_box("VB_Line_E", (vbx + 10.7, vby, 0.34), (0.14, 11.2, 0.02), m_white)
    add_box("VB_Attack_W", (vbx - 3.6, vby, 0.34), (0.12, 11.2, 0.02), m_white)
    add_box("VB_Attack_E", (vbx + 3.6, vby, 0.34), (0.12, 11.2, 0.02), m_white)
    # Net & Posts
    add_cyl("VB_Post_N", (vbx, vby + 6.0, 1.45), 0.10, 2.55, m_dark_steel)
    add_cyl("VB_Post_S", (vbx, vby - 6.0, 1.45), 0.10, 2.55, m_dark_steel)
    add_box("VB_Regulation_Net", (vbx, vby, 1.85), (0.08, 11.6, 1.0), m_white)

    # 8. RIGHT WING (SOUTH-EAST): Landscaped Lawn & Future Expansion Reserve
    for si in range(6):
        add_box(f"Expansion_Lawn_Stripe_{si}", (30.5, -19.5 + si * 2.4, 0.17), (28.0, 1.2, 0.04), m_turf_stripe)

    # 9. MAIN PEDESTRIAN ENTRANCE PORTAL GATE (South Center)
    gx, gy = -0.5, -31.8
    add_box("MainGate_Pier_L", (gx - 4.4, gy, 2.3), (1.5, 1.5, 4.4), m_sandstone, bevel=0.06)
    add_box("MainGate_Pier_R", (gx + 4.4, gy, 2.3), (1.5, 1.5, 4.4), m_sandstone, bevel=0.06)
    add_box("MainGate_Cantilever_Fascia", (gx, gy, 4.7), (11.6, 2.0, 1.05), m_dark_steel, bevel=0.05)
    add_box("MainGate_Gold_Crest", (gx, gy - 1.05, 4.7), (6.8, 0.15, 0.55), m_gold)

    # 10. 4 High-Mast Stadium Floodlight Towers
    for ti, (tx, ty) in enumerate([(-57, 36), (57, 36), (-57, -30), (57, -30)]):
        add_cyl(f"Floodlight_Mast_{ti+1}", (tx, ty, 9.5), 0.42, 19.0, m_dark_steel, vertices=12)
        add_box(f"Floodlight_Head_{ti+1}", (tx, ty, 19.2), (3.8, 0.9, 1.2), m_dark_steel)
        add_box(f"Floodlight_LED_Array_{ti+1}", (tx, ty, 19.0), (3.4, 0.95, 0.9), m_warm_glow)

    # 11. Multi-Layered Perimeter & Avenue 3D Trees
    def plant_tree(tx, ty, scale=1.0, idx=0):
        add_cyl(f"Tree_Trunk_{idx}", (tx, ty, 1.0 * scale), 0.32 * scale, 2.0 * scale, m_trunk, vertices=8)
        mat_l = m_leaf_1 if (idx % 2 == 0) else m_leaf_2
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.75 * scale, location=(tx, ty, 2.8 * scale))
        c1 = bpy.context.active_object
        c1.name = f"Tree_Canopy_Main_{idx}"
        c1.data.materials.append(mat_l)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.25 * scale, location=(tx + 0.5 * scale, ty + 0.3 * scale, 3.6 * scale))
        c2 = bpy.context.active_object
        c2.name = f"Tree_Canopy_Top_{idx}"
        c2.data.materials.append(mat_l)

    t_id = 1
    for x in range(-54, 56, 8):
        plant_tree(x, 38.5, 1.05, t_id); t_id += 1
        if abs(x) > 8 and x > -40:
            plant_tree(x, -33.2, 0.95, t_id); t_id += 1
    for y in range(-28, 36, 8):
        plant_tree(-63.5, y, 1.08, t_id); t_id += 1
        plant_tree(63.5, y, 1.08, t_id); t_id += 1
    for y in range(-18, 22, 8):
        plant_tree(-17.5, y, 0.76, t_id); t_id += 1
        plant_tree(10.5, y, 0.76, t_id); t_id += 1

    # 12. Cameras
    cam_top_data = bpy.data.cameras.new("Camera_TopMasterPlan")
    cam_top_data.lens = 45
    cam_top = bpy.data.objects.new("Camera_TopMasterPlan", cam_top_data)
    scene.collection.objects.link(cam_top)
    cam_top.location = (0, 1.5, 118)
    cam_top.rotation_euler = (0, 0, 0)

    cam_hero_data = bpy.data.cameras.new("Camera_SplineHero")
    cam_hero_data.lens = 38
    cam_hero = bpy.data.objects.new("Camera_SplineHero", cam_hero_data)
    scene.collection.objects.link(cam_hero)
    cam_hero.location = (22, -78, 56)
    cam_hero.rotation_euler = (math.radians(55), 0, math.radians(-16))

    scene.camera = cam_top
    print("Elite AJP Sports Club 3D Scene built in Blender!")


def main():
    build_elite_sports_club()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    blend_path = os.path.join(script_dir, "ajp-sports-club.blend")
    public_blend_path = os.path.join(os.path.dirname(script_dir), "public", "assets", "ajp-sports-club.blend")
    glb_path = os.path.join(os.path.dirname(script_dir), "public", "assets", "ajp-sports-club.glb")

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.wm.save_as_mainfile(filepath=public_blend_path)
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        use_selection=False,
        export_materials='EXPORT',
        export_cameras=True,
        export_lights=True,
        export_yup=True
    )
    print("Saved .blend and exported .glb successfully!")


if __name__ == "__main__":
    main()
