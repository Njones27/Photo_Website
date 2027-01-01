"""Pictures of scanned trees (CC0, Poly Haven) from the side, at an angle and from above, for places seen from a drone: tex/forest.webp and tex/forest-hd.webp.
    python3 forest.py draw <folder with a glTF folder for each model> <work folder> <job>     one job for each kind below   (Blender: pip install bpy)
    python3 forest.py pack <work folder>
Eight kinds of tree in columns, three heights of the eye in rows (4, 42 and 80 degrees above the horizon), and a last row with the sprays of leaves of trees-real.webp, for whole trees.
Each picture fills its cell: as wide as the crown, and height * cos + width * sin of the angle tall. Channels as in trees.webp, side by side: shade (under .28 wood, above it leaves), the way the surface faces, cover."""
import math, os, sys
import numpy as np

#      model, heading, share of the leaves left, which of the models in the file, degrees to a second copy that closes the crown, as in a dense wood
KINDS = dict(elm=('jacaranda_tree', 20, 1, 0, 95), small=('tree_small_02', 40, 1, 0, 0), oak=('island_tree_01', 0, 1, 0, 0), broad=('island_tree_01', 70, 1, 0, 130),
             thin=('tree_small_02', 160, .34, 0, 0), bare=('jacaranda_tree', 200, .05, 0, 0), pine=('pine_sapling_medium', 0, 1, 2, 0), fir=('fir_sapling_medium', 0, 1, 1, 0))
EYES = (4, 42, 80)


def draw(models, work, job, px=576):
    import bpy, bmesh
    from mathutils import Vector
    name, turn, share, which, twin = KINDS[job]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{models}/{name}/{name}.gltf'); S = bpy.context.scene
    all_ = sorted((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: o.name); o = all_[min(which, len(all_) - 1)]
    for x in all_: x.hide_render = x != o
    me = o.data; M = np.array(o.matrix_world); n = len(me.polygons); mat = np.empty(n, 'i4'); me.polygons.foreach_get('material_index', mat); mid = np.empty(n * 3, 'f4'); me.polygons.foreach_get('center', mid); mid = mid.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; lo, hi = co.min(0), co.max(0); H = hi[2] - lo[2]
    leafy = [any(k in m.name for k in ('leav', 'twig')) for m in me.materials]; leaf = np.isin(mat, [i for i, q in enumerate(leafy) if q]); print(job, 'height', H, 'faces', n, [m.name for m in me.materials], flush=True)
    if share < 1:                                                               # whole sprays fall, not single leaves
        c = np.floor(mid / (H * .035)).astype(int); h = np.modf(np.abs(np.sin(c @ [12.9898, 78.233, 37.719]) * 43758.5453))[0]; gone = leaf & (h > share)
        b = bmesh.new(); b.from_mesh(me); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[i] for i in np.flatnonzero(gone)], context='FACES'); b.to_mesh(me); b.free()
    if twin:
        q = math.radians(twin); foot = co[co[:, 2] < lo[2] + .02 * H][:, :2].mean(0); c_, s_ = math.cos(q), math.sin(q); two = o.copy(); bpy.context.collection.objects.link(two); from mathutils import Matrix; two.matrix_world = Matrix.Translation((foot[0], foot[1], 0)) @ Matrix.Rotation(q, 4, 'Z') @ Matrix.Translation((-foot[0], -foot[1], 0)) @ o.matrix_world
        co = np.concatenate([co, np.column_stack([(co[:, :2] - foot) @ np.array([[c_, s_], [-s_, c_]]) + foot, co[:, 2]])])
    base = (np.quantile(co[:, :2], .02, 0) + np.quantile(co[:, :2], .98, 0)) / 2; r = np.quantile(np.linalg.norm(co[:, :2] - base, axis=1), .985)      # the crown stands in the middle of the picture, whatever its trunk does
    S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.use_denoising = False; S.render.film_transparent = True; S.cycles.transparent_max_bounces = 24; S.view_settings.view_transform = 'Raw'
    S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_mode = 'RGBA'; cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; C = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(C); S.camera = C; link = {}
    for m in me.materials:
        B = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); link[m.name] = {k: (B.inputs[k].links[0].from_socket if B.inputs[k].links else None) for k in ('Base Color', 'Alpha', 'Normal')}
    for mode, samples in (('color', 14), ('normal', 10), ('open', 14)):
        for m, l in zip(me.materials, leafy):
            t, k = m.node_tree, link[m.name]; new = t.nodes.new; E = new('ShaderNodeEmission'); O = next(x for x in t.nodes if x.type == 'OUTPUT_MATERIAL')
            if mode == 'color' and k['Base Color']: t.links.new(k['Base Color'], E.inputs[0])
            if mode == 'normal':
                f = new('ShaderNodeVectorTransform'); f.vector_type, f.convert_from, f.convert_to = 'NORMAL', 'WORLD', 'CAMERA'; a = new('ShaderNodeVectorMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = (.5, .5, -.5); a.inputs[2].default_value = (.5, .5, .5)
                t.links.new(k['Normal'] or new('ShaderNodeNewGeometry').outputs['Normal'], f.inputs[0]); t.links.new(f.outputs[0], a.inputs[0]); t.links.new(a.outputs[0], E.inputs[0])
            if mode == 'open': q = new('ShaderNodeAmbientOcclusion'); q.samples = 5; q.inputs['Distance'].default_value = H * .16; c = new('ShaderNodeCombineColor'); c.inputs[1].default_value = l; t.links.new(q.outputs['AO'], c.inputs[0]); t.links.new(c.outputs[0], E.inputs[0])
            seen = k['Alpha']
            if not seen and l and k['Base Color']: g = new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .012; t.links.new(k['Base Color'], g.inputs[0]); seen = g.outputs[0]
            if seen: T = new('ShaderNodeBsdfTransparent'); X = new('ShaderNodeMixShader'); t.links.new(seen, X.inputs[0]); t.links.new(T.outputs[0], X.inputs[1]); t.links.new(E.outputs[0], X.inputs[2]); t.links.new(X.outputs[0], O.inputs[0])
            else: t.links.new(E.outputs[0], O.inputs[0])
        S.cycles.samples = samples
        for i, up in enumerate(EYES):
            t, e = math.radians(turn), math.radians(up); d = Vector((math.sin(t) * math.cos(e), -math.cos(t) * math.cos(e), math.sin(e))); wide, tall = 2 * r, H * math.cos(e) + 2 * r * math.sin(e); S.render.resolution_x, S.render.resolution_y = px, max(16, round(px * tall / wide)) if tall < wide * 2.4 else round(px * 2.4)
            S.render.pixel_aspect_x = 1; S.render.pixel_aspect_y = 1; cam.sensor_fit = 'HORIZONTAL'; cam.ortho_scale = wide if tall < wide * 2.4 else tall / 2.4; cam.clip_start, cam.clip_end = H * .1, H * 9; C.location = Vector((*base, lo[2] + H / 2)) + d * H * 4; C.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
            f = f'{work}/{job}{i}-{mode}'; S.render.filepath = f + '.exr'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f + '.exr'); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; v = np.empty(w * h * 4, 'f4'); im.pixels.foreach_get(v); np.save(f + '.npy', v.reshape(h, w, 4)[::-1].astype('f2')); os.remove(f + '.exr')
            np.save(f'{work}/{job}{i}-frame.npy', [wide / cam.ortho_scale, 2 * r / H])
    print(job, 'width over height', 2 * r / H, flush=True)


def pack(work, cell=144, name='forest.webp', quality=40):
    from PIL import Image
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tex/'); W, Hh = cell * 8, cell * 4; out = np.zeros((Hh, W, 4), 'f4'); wides = []
    for k, job in enumerate(KINDS):
        lums = {}
        for i in range(3):
            c, N, o = (np.load(f'{work}/{job}{i}-{m}.npy').astype('f4') for m in ('color', 'normal', 'open')); a = np.clip(c[..., 3], 0, 1); part = np.load(f'{work}/{job}{i}-frame.npy'); wides.append(round(float(part[1]), 2)) if i == 0 else None
            lum = c[..., :3] @ [.3, .6, .1] / np.maximum(a, .05); leaf = np.clip(o[..., 1] / np.maximum(a, .05), 0, 1) > .5; ao = np.clip(o[..., 0] / np.maximum(a, .05), 0, 1); typical = lambda m: np.median(lum[m & (a > .9)]) if (m & (a > .9)).any() else 1
            s = np.where(leaf, .30 + .70 * np.clip((ao * 1.15) * np.clip(lum / typical(leaf), .4, 1.7) * .62, 0, 1), .25 * np.clip(np.sqrt(ao) * np.clip(lum / typical(~leaf), .4, 1.8) * .75, 0, .98))
            full = np.dstack([np.dstack([s, N[..., 0] / np.maximum(c[..., 3], .05), N[..., 1] / np.maximum(c[..., 3], .05)]) * a[..., None], a]); w = int(full.shape[1] * part[0] / 2); m = full.shape[1] // 2; full = full[:, m - w:m + w]
            small = np.dstack([np.asarray(Image.fromarray(full[..., q]).resize((cell - 4, cell - 4), Image.BOX)) for q in range(4)]); small = np.pad(small, ((2, 2), (2, 2), (0, 0))); small[-2:] = small[-3:-2] if i == 0 else 0
            v, al = small[..., :3], np.clip(small[..., 3:], 0, 1); levels = [(v, al)]; half = lambda x: (x[::2, ::2] + x[1::2, ::2] + x[::2, 1::2] + x[1::2, 1::2]) / 4
            while levels[-1][0].shape[0] % 2 == 0: levels.append(tuple(half(q) for q in levels[-1]))
            fill = levels[-1][0] / np.maximum(levels[-1][1], 1e-3)
            for q, g in levels[-2::-1]: fill = fill.repeat(2, 0).repeat(2, 1); fill = q + fill * (1 - np.minimum(g, 1))
            out[i * cell:(i + 1) * cell, k * cell:(k + 1) * cell] = np.dstack([fill, np.clip(al * 1.25, 0, 1)])
    old = np.asarray(Image.open(here + ('trees-real-hd.webp' if cell > 200 else 'trees-real.webp')).convert('L'), 'f4') / 255; n = old.shape[0]; row = np.stack([old[n * 3 // 4:, q * n:(q + 1) * n] for q in range(4)], -1); row = np.dstack([np.asarray(Image.fromarray(row[..., q]).resize((cell * 4, cell), Image.LANCZOS)) for q in range(4)]); out[cell * 3:, :cell * 4] = row
    f = here + name; Image.fromarray((np.clip(np.hstack([out[..., q] for q in range(4)]), 0, 1) * 255).round().astype('u1')).convert('RGB').save(f, quality=quality, method=6); print(f, out.shape, os.path.getsize(f) // 1024, 'KB', 'width over height', wides)


if __name__ == '__main__':
    if sys.argv[1] == 'draw': draw(*sys.argv[2:5])
    else: pack(sys.argv[2]); pack(sys.argv[2], 288, 'forest-hd.webp', 34)
