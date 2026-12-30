"""A quick picture of a drawn Mesh with Blender's own renderer, to judge shapes before they go into a place: look(mesh, "out.png", eye, at)."""
import math
import bpy, numpy as np
COLORS = {}


def look(meshes, path, eye, at, wide=40, size=(1100, 700), sun=(-.5, -.6, .7), ground=True, samples=24, power=3.2, sky=(.55, .68, .9), glow={}):
    from uk_paints import PAINTS
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = samples; s.cycles.use_denoising = False; s.render.resolution_x, s.render.resolution_y = size; s.view_settings.view_transform = "AgX"
    for m in meshes if isinstance(meshes, list) else [meshes]:
        V = np.array(m.v, float); T = np.array(m.i).reshape(-1, 3); me = bpy.data.meshes.new("m"); me.from_pydata(V[:, :3].tolist(), [], T.tolist()); used = sorted({int(k) for k in V[:, 6]})
        for k in used:
            mat = bpy.data.materials.new(str(k)); mat.use_nodes = True; b = mat.node_tree.nodes["Principled BSDF"]; c, rough, metal, emit = PAINTS.get(k, ((.5, .5, .5), .8, 0, 0)); b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
            if emit: b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit
            me.materials.append(mat)
        me.polygons.foreach_set("material_index", [used.index(int(V[t[0], 6])) for t in T]); me.polygons.foreach_set("use_smooth", [True] * len(T)); me.normals_split_custom_set([tuple(V[k, 3:6]) for t in T for k in t]); o = bpy.data.objects.new("m", me); s.collection.objects.link(o)
    if ground: bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -.01)); mat = bpy.data.materials.new("g"); mat.use_nodes = True; mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.16, .17, .06, 1) if ground is True else (*ground, 1); bpy.context.object.data.materials.append(mat)
    w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*sky, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9; s.world = w
    from mathutils import Vector
    l = bpy.data.lights.new("sun", "SUN"); l.energy = power; l.angle = .01; o = bpy.data.objects.new("sun", l); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector(sun).to_track_quat("Z", "Y"); s.collection.objects.link(o)
    c = bpy.data.cameras.new("c"); c.angle = math.radians(wide); o = bpy.data.objects.new("c", c); o.location = eye; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (Vector(eye) - Vector(at)).to_track_quat("Z", "Y"); s.collection.objects.link(o); s.camera = o; s.render.filepath = path; bpy.ops.render.render(write_still=True)
