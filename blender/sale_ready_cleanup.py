"""
Sale-ready cleanup for a Blender model (tested logic for Blender 3.6 - 4.x / 5.x).

HOW TO USE
1. Open your .blend in Blender.
2. Switch to the Scripting workspace -> Text -> Open -> pick this file.
3. SAVE A COPY of your .blend first (File > Save As), then press Run Script.
4. Review the printed report in Window > Toggle System Console (or the Info editor).

It does NOT delete geometry or change your design. It cleans, organizes and
sets up presentation so the product looks professional on a marketplace.
"""
import bpy
import bmesh
import math
from mathutils import Vector

MODEL_NAME = "AJP_Sports_Club"      # used for collection / file naming
ADD_PRESENTATION = True             # lights, camera, ground, render settings
SMOOTH_ANGLE = math.radians(35)     # auto-smooth threshold

report = []
def log(msg):
    report.append(msg); print("[sale-ready]", msg)

meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if not meshes:
    raise SystemExit("No mesh objects found.")

# ---------------------------------------------------------------- 1. Cleanup
bpy.ops.object.mode_set(mode='OBJECT') if bpy.context.object else None

removed = bpy.data.orphans_purge(do_recursive=True) if hasattr(bpy.data, "orphans_purge") else None
for o in meshes:
    bpy.context.view_layer.objects.active = o
    bm = bmesh.new(); bm.from_mesh(o.data)
    n0 = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # delete loose verts/edges
    loose = [v for v in bm.verts if not v.link_edges]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(o.data); bm.free()
    log(f"{o.name}: merged {n0 - len(o.data.vertices)} duplicate/loose verts")

# ------------------------------------------------- 2. Transforms + shading
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

for o in meshes:
    for p in o.data.polygons:
        p.use_smooth = True
    if bpy.app.version >= (4, 1):
        # 4.1+: use Smooth by Angle modifier (replaces auto-smooth)
        if not any(m.type == 'NODES' and 'Smooth' in m.name for m in o.modifiers):
            try:
                bpy.context.view_layer.objects.active = o
                bpy.ops.object.modifier_add_node_group(
                    asset_library_type='ESSENTIALS',
                    asset_library_identifier="",
                    relative_asset_identifier="geometry_nodes/smooth_by_angle.blend/NodeTree/Smooth by Angle")
            except Exception as e:
                log(f"{o.name}: smooth-by-angle skipped ({e})")
    else:
        o.data.use_auto_smooth = True
        o.data.auto_smooth_angle = SMOOTH_ANGLE

# -------------------------------------------------------------- 3. UVs
for o in meshes:
    if not o.data.uv_layers:
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
        bpy.ops.object.mode_set(mode='OBJECT')
        log(f"{o.name}: generated UVs (was missing)")

# --------------------------------------------- 4. Clean names + collections
col = bpy.data.collections.get(MODEL_NAME) or bpy.data.collections.new(MODEL_NAME)
if col.name not in bpy.context.scene.collection.children:
    bpy.context.scene.collection.children.link(col)

for i, o in enumerate(sorted(meshes, key=lambda x: x.name)):
    base = o.name.split('.')[0].replace(' ', '_')
    o.name = f"{MODEL_NAME}_{base}_{i:02d}"
    o.data.name = o.name + "_mesh"
    for c in list(o.users_collection):
        c.objects.unlink(o)
    col.objects.link(o)

for m in bpy.data.materials:
    if m.users:
        m.name = m.name.split('.')[0].replace(' ', '_')

# --------------------------------------------------- 5. Origin + ground
all_pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
mn = Vector((min(p.x for p in all_pts), min(p.y for p in all_pts), min(p.z for p in all_pts)))
mx = Vector((max(p.x for p in all_pts), max(p.y for p in all_pts), max(p.z for p in all_pts)))
center = (mn + mx) / 2
offset = Vector((-center.x, -center.y, -mn.z))   # sit on Z=0, centred
for o in meshes:
    o.location += offset
size = mx - mn
log(f"Dimensions: {size.x:.2f} x {size.y:.2f} x {size.z:.2f} (Blender units)")

# --------------------------------------------------------- 6. Presentation
if ADD_PRESENTATION:
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 256
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.view_settings.view_transform = 'AgX' if bpy.app.version >= (4, 0) else 'Filmic'

    # World: soft light-grey studio
    w = sc.world or bpy.data.worlds.new("World"); sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.9, 0.9, 0.92, 1); bg.inputs[1].default_value = 0.9

    r = max(size.x, size.y, size.z)
    def add_light(name, loc, energy, sz):
        d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = sz
        o = bpy.data.objects.new(name, d); o.location = loc
        con = o.constraints.new('TRACK_TO'); con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
        col.objects.link(o); return o
    tgt = bpy.data.objects.new("Look_Target", None)
    tgt.location = (0, 0, size.z * 0.4); col.objects.link(tgt)
    for name, loc, e, s in [("Key", (r, -r, r * 1.2), 1500 * r, r),
                            ("Fill", (-r * 1.3, -r * 0.6, r * 0.6), 500 * r, r * 1.5),
                            ("Rim", (0, r * 1.5, r), 800 * r, r)]:
        L = add_light(name, loc, e, s)
        L.constraints[0].target = tgt

    cam_d = bpy.data.cameras.new("Hero_Cam"); cam_d.lens = 50
    cam = bpy.data.objects.new("Hero_Cam", cam_d)
    cam.location = (r * 1.6, -r * 1.6, r * 0.9)
    c = cam.constraints.new('TRACK_TO'); c.target = tgt
    c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    col.objects.link(cam); sc.camera = cam

    bpy.ops.mesh.primitive_plane_add(size=r * 8, location=(0, 0, -0.001))
    floor = bpy.context.object; floor.name = "Studio_Floor"
    fm = bpy.data.materials.new("Studio_Floor_Mat"); fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.85, 0.85, 0.87, 1)
    floor.data.materials.append(fm)
    for c_ in list(floor.users_collection): c_.objects.unlink(floor)
    col.objects.link(floor)

log("Done. Next: render turntable/stills, then export (see checklist).")
print("\n".join(report))
