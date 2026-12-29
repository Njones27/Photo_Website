"""Turns scanned trees (CC0, Poly Haven) into what a rich place draws: tex/trees-real.webp and tex/tree.bin.
    python3 scantrees.py draw <folder with a glTF folder for each model> <work folder> <job>     jobs: elm, small, oak, fir, bush, leaves, wood   (Blender: pip install bpy scipy; run them side by side, or elm:3 for one view)
    python3 scantrees.py pack <work folder>
trees-real.webp has the four columns and the first three rows of trees.webp, see trees.py. Its last row is four sprays of leaves for the whole trees that stand close to a photo spot.
tree.bin is one such tree, 1 high and 1 wide: its wood as triangles, and where its sprays of leaves are."""
import math, os, sys
import numpy as np
JOBS = dict(elm=('jacaranda_tree', [0, 70, 150, 250]), small=('tree_small_02', [0, 240]), oak=('island_tree_01', [0]), fir=('fir_sapling_medium', [0, 130]), bush=('searsia_lucida', [0]), leaves=('tree_small_02', [0, 8, 20, 40]), wood=('jacaranda_tree', []))
CELLS = ['elm0', 'elm1', 'elm2', 'elm3', 'small0', 'small1', 'oak0', 'bush0', 'fir0', 'fir1', None, None, 'leaves0', 'leaves1', 'leaves2', 'leaves3']


def draw(models, work, job, px=640):
    import bpy, bmesh
    from mathutils import Vector
    job, _, only = job.partition(':'); name, views = JOBS[job]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{models}/{name}/{name}.gltf')
    S = bpy.context.scene; o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.polygons)); [setattr(x, 'hide_render', x != o) for x in bpy.data.objects if x.type == 'MESH']; me = o.data; M = np.array(o.matrix_world)
    co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; lo, hi = co.min(0), co.max(0); H = hi[2] - lo[2]; base = co[co[:, 2] < lo[2] + .02 * H][:, :2].mean(0)
    n = len(me.polygons); mat = np.empty(n, 'i4'); me.polygons.foreach_get('material_index', mat); mid = np.empty(n * 3, 'f4'); me.polygons.foreach_get('center', mid); mid = mid.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    leafy = [any(k in m.name for k in ('leav', 'twig', 'needle', 'searsia')) for m in me.materials]; leaf = np.isin(mat, [i for i, q in enumerate(leafy) if q]); print(name, H, [m.name for m in me.materials], flush=True)
    def keep(which): b = bmesh.new(); b.from_mesh(me); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[i] for i in np.flatnonzero(~which)], context='FACES'); b.to_mesh(me); b.free()
    if job == 'wood': return wood(o, keep, leaf, mid, lo, H, base, work)
    shots = []
    if job == 'leaves':                                                         # the densest handfuls of leaves, cut out of the crown
        from scipy.spatial import cKDTree
        rnd = np.random.default_rng(3); L = mid[leaf]; r = .055 * H; at = L[rnd.integers(0, len(L), 300)]; many = np.array([len(q) for q in cKDTree(L[::7]).query_ball_point(at, r)]); which = np.zeros(n, bool)
        for p in at[np.argsort(-many)[views]]: which |= leaf & (np.linalg.norm(mid - p, axis=1) < r * 1.2); shots.append((rnd.uniform(0, 360), p, r))
        keep(which)
    else:
        for a in views: t = math.radians(a); wide = np.abs((co[:, :2] - base) @ [math.cos(t), math.sin(t)]).max() * 1.03; shots.append((a, np.array([*base, lo[2] + H * .5]), max(wide, H * .51)))
    S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.use_denoising = False; S.render.film_transparent = True; S.cycles.transparent_max_bounces = 32; S.view_settings.view_transform = 'Raw'
    S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_mode = 'RGBA'; S.render.resolution_x = S.render.resolution_y = px; cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; C = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(C); S.camera = C
    link = {}
    for m in me.materials:
        B = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); link[m.name] = {k: (B.inputs[k].links[0].from_socket if B.inputs[k].links else None) for k in ('Base Color', 'Alpha', 'Normal')}
    for mode, samples in (('color', 24), ('normal', 16), ('open', 20)):
        for m, l in zip(me.materials, leafy):
            t, k = m.node_tree, link[m.name]; new = t.nodes.new; E = new('ShaderNodeEmission'); O = next(x for x in t.nodes if x.type == 'OUTPUT_MATERIAL')
            if mode == 'color' and k['Base Color']: t.links.new(k['Base Color'], E.inputs[0])
            if mode == 'normal':
                f = new('ShaderNodeVectorTransform'); f.vector_type, f.convert_from, f.convert_to = 'NORMAL', 'WORLD', 'CAMERA'; a = new('ShaderNodeVectorMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = (.5, .5, -.5); a.inputs[2].default_value = (.5, .5, .5)
                t.links.new(k['Normal'] or new('ShaderNodeNewGeometry').outputs['Normal'], f.inputs[0]); t.links.new(f.outputs[0], a.inputs[0]); t.links.new(a.outputs[0], E.inputs[0])
            if mode == 'open': q = new('ShaderNodeAmbientOcclusion'); q.samples = 6; q.inputs['Distance'].default_value = H * (.02 if job == 'leaves' else .16); c = new('ShaderNodeCombineColor'); c.inputs[1].default_value = l; t.links.new(q.outputs['AO'], c.inputs[0]); t.links.new(c.outputs[0], E.inputs[0])
            seen = k['Alpha']
            if not seen and l and k['Base Color']: g = new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .012; t.links.new(k['Base Color'], g.inputs[0]); seen = g.outputs[0]      # a leaf on black, with its cut-out left in a file of its own
            if seen: T = new('ShaderNodeBsdfTransparent'); X = new('ShaderNodeMixShader'); t.links.new(seen, X.inputs[0]); t.links.new(T.outputs[0], X.inputs[1]); t.links.new(E.outputs[0], X.inputs[2]); t.links.new(X.outputs[0], O.inputs[0])
            else: t.links.new(E.outputs[0], O.inputs[0])
        S.cycles.samples = samples
        for i, (a, c, half) in enumerate(shots):
            if only and i != int(only): continue
            t = math.radians(a); d = Vector((math.sin(t), -math.cos(t), 0)); far = H * 3; near = half * .5 if job == 'leaves' else H * 2.5; cam.clip_start, cam.clip_end, cam.ortho_scale = far - near, far + near, half * 2; C.location = Vector(c) + d * far; C.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
            f = f'{work}/{job}{i}-{mode}'; S.render.filepath = f + '.exr'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f + '.exr'); im.colorspace_settings.name = 'Non-Color'; v = np.empty(px * px * 4, 'f4'); im.pixels.foreach_get(v); v = v.reshape(px, px, 4)[::-1]; np.save(f + '.npy', v.astype('f2')); os.remove(f + '.exr')
            if mode == 'open': np.save(f'{work}/{job}{i}-frame.npy', [min(1, np.abs((co[:, :2] - base) @ [math.cos(t), math.sin(t)]).max() * 1.03 / half), H * .51 / half] if job != 'leaves' else [1, 1])


def wood(o, keep, leaf, mid, lo, H, base, work, corners=3000, sprays=2600):
    import bpy
    from scipy.cluster.vq import kmeans2
    from scipy.spatial import cKDTree
    W = np.abs(mid[:, :2] - base).max() * 2; unit = lambda p: np.stack([(p[:, 0] - base[0]) / W, (p[:, 2] - lo[2]) / H, -(p[:, 1] - base[1]) / W], 1); L = unit(mid[leaf]).astype('f8'); rnd = np.random.default_rng(1)
    c, own = kmeans2(L[rnd.integers(0, len(L), 90000)], sprays, minit='points', seed=2, iter=12); d, _ = cKDTree(c).query(L[rnd.integers(0, len(L), 60000)]); many = np.bincount(own, minlength=sprays); c = c[many > 6]
    core = np.array([0, np.quantile(L[:, 1], .35), 0]); out = c - core; out /= np.linalg.norm(out, axis=1, keepdims=True); near, _ = cKDTree(c).query(c, k=5); size = near[:, 1:].mean(1); hull = np.linalg.norm((c - core) / [.5, 1 - core[1], .5], axis=1); order = rnd.permutation(len(c))      # any first part of the list is a thinner crown
    keep(~leaf); import bmesh; g = bmesh.new(); g.from_mesh(o.data); seen, drop = set(), []                                  # twigs hide inside the sprays
    for v0 in g.verts:
        if v0 in seen: continue
        seen.add(v0); todo, part = [v0], [v0]
        while todo:
            for e in todo.pop().link_edges:
                for w in e.verts:
                    if w not in seen: seen.add(w); todo.append(w); part.append(w)
        p = np.array([w.co[:] for w in part[::max(1, len(part) // 60)]]); (drop.extend(part) if np.linalg.norm(np.ptp(p, 0)) < .13 * H else None)
    bmesh.ops.delete(g, geom=drop, context='VERTS'); bmesh.ops.remove_doubles(g, verts=g.verts, dist=.0004 * H); g.to_mesh(o.data); g.free()
    q = o.modifiers.new('fewer', 'DECIMATE'); q.ratio = 1; dg = bpy.context.evaluated_depsgraph_get(); q.ratio = corners * 2 / len(o.data.polygons); m = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); m.calc_loop_triangles()
    v = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('co', v); M = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; N = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('normal', N); N = N.reshape(-1, 3) @ M[:3, :3].T; N = np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1); T = np.empty(len(m.loop_triangles) * 3, 'i4'); m.loop_triangles.foreach_get('vertices', T)
    v = unit(v); used = np.unique(T); new = np.zeros(len(v), 'i4'); new[used] = np.arange(len(used)); v, N, T = v[used], N[used], new[T]; print('wood', len(v), len(T) // 3, 'sprays', len(c), 'size', size.mean(), 'reach', np.abs(v).max(0), np.abs(c).max(0))
    c, out, size, hull = c[order], out[order], size[order], hull[order]; b = lambda a, t, s: np.round(np.clip(a, -1, 1) * s).astype(t)
    data = np.array([len(v), len(T), len(c)], '<u4').tobytes() + b(v / 1.5, '<i2', 32767).tobytes() + b(c / 1.5, '<i2', 32767).tobytes() + T.astype('<u2').tobytes() + b(N, 'i1', 127).tobytes() + b(out, 'i1', 127).tobytes() + b(size / .1, 'u1', 255).tobytes() + b(hull, 'u1', 255).tobytes()
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tex/tree.bin'), 'wb').write(data); print(len(data) // 1024, 'KB')


def pack(work, cell=256, quality=36):
    from PIL import Image
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tex/'); n = cell * 4; old = np.asarray(Image.open(here + 'trees.webp').convert('L').resize((n * 4, n), Image.LANCZOS), 'f4') / 255; old = np.stack(np.split(old, 4, 1), -1); out = np.zeros((n, n, 4), 'f4')
    for k, name in enumerate(CELLS):
        y, x = k // 4 * cell, k % 4 * cell
        if not name: out[y:y + cell, x:x + cell] = old[y:y + cell, x:x + cell]; continue
        c, N, o = (np.load(f'{work}/{name}-{m}.npy').astype('f4') for m in ('color', 'normal', 'open')); px = len(c); fx, fy = np.load(f'{work}/{name}-frame.npy'); a = np.clip(c[..., 3], 0, 1)
        lum = c[..., :3] @ [.3, .6, .1] / np.maximum(a, .05); leaf = np.clip(o[..., 1] / np.maximum(a, .05), 0, 1) > .5; ao = np.clip(o[..., 0] / np.maximum(a, .05), 0, 1)
        typical = lambda m: np.median(lum[m & (a > .9)]) if (m & (a > .9)).any() else 1
        s = np.where(leaf, .30 + .70 * np.clip((ao * 1.15) * np.clip(lum / typical(leaf), .4, 1.7) * .62, 0, 1), .25 * np.clip(ao * np.clip(lum / typical(~leaf), .3, 1.8) * .6, 0, .95))
        if name.startswith('leaves'): yy, xx = np.mgrid[-1:1:px * 1j, -1:1:px * 1j]; t = np.arctan2(yy, xx); rim = .84 + .09 * np.sin(t * 5 + k) + .06 * np.sin(t * 11 + 2 * k); a = a * (np.hypot(xx, yy) < rim)
        v = np.dstack([s, N[..., 0] / np.maximum(c[..., 3], .05), N[..., 1] / np.maximum(c[..., 3], .05)]) * a[..., None]; full = np.dstack([v, a]); w, h = int(px * fx / 2), int(px * fy / 2); full = full[px // 2 - h:px // 2 + h, px // 2 - w:px // 2 + w]
        small = np.dstack([np.asarray(Image.fromarray(full[..., q]).resize((cell, cell), Image.BOX if px > cell * 2 else Image.LANCZOS)) for q in range(4)]); small[:2] = small[-1:] * (0 if name.startswith('leaves') else 1); small[:, :2] = small[:, -2:] = 0
        v, a = small[..., :3], np.clip(small[..., 3:], 0, 1); levels = [(v, a)]; half = lambda x: (x[::2, ::2] + x[1::2, ::2] + x[::2, 1::2] + x[1::2, 1::2]) / 4
        while levels[-1][0].shape[0] > 4: levels.append(tuple(half(q) for q in levels[-1]))
        fill = levels[-1][0] / np.maximum(levels[-1][1], 1e-3)
        for q, g in levels[-2::-1]: fill = fill.repeat(2, 0).repeat(2, 1); fill = q + fill * (1 - np.minimum(g, 1))                                # no dark rim when it shrinks
        out[y:y + cell, x:x + cell] = np.dstack([fill, np.clip(a * 1.15, 0, 1)])
    f = here + ('trees-real.webp' if cell == 256 else 'trees-real-hd.webp'); Image.fromarray((np.clip(np.hstack([out[..., q] for q in range(4)]), 0, 1) * 255).astype('u1')).convert('RGB').save(f, quality=quality, method=6); print(f, os.path.getsize(f) // 1024, 'KB')


if __name__ == '__main__':
    if sys.argv[1] == 'draw': draw(*sys.argv[2:5])
    else: pack(sys.argv[2]); pack(sys.argv[2], 512, 27)
