"""How each picture of the home page's clip goes on to the next: python3 moves.py <folder with 000.png ...> <pixels per unit>
Prints [a, b, x, y] for each pair, a move, a turn and a change of size (see film.js). home.mjs film runs it. Needs OpenCV and numpy."""
import glob, json, sys
import cv2, numpy as np
files, scale, out, before = sorted(glob.glob(sys.argv[1] + '/[0-9]*.png')), float(sys.argv[2]), [], None
for f in files:
    img = cv2.createCLAHE(3, (8, 8)).apply(cv2.imread(f, 0))
    if before is not None:
        # the same spots in both pictures, found there and back again
        p = cv2.goodFeaturesToTrack(before, 1500, .01, 9); how = dict(winSize=(41, 41), maxLevel=5)
        q, ok, _ = cv2.calcOpticalFlowPyrLK(before, img, p, None, **how); back, ok2, _ = cv2.calcOpticalFlowPyrLK(img, before, q, None, **how)
        good = (ok & ok2).ravel().astype(bool) & (np.abs(back - p).reshape(-1, 2).max(1) < 1); p, q = p.reshape(-1, 2)[good] / scale, q.reshape(-1, 2)[good] / scale
        m, _ = cv2.estimateAffinePartial2D(p, q, method=cv2.LMEDS) if len(p) > 20 else (None, None)
        if m is None: m = np.array([[1., 0, 0], [0, 1, 0]])
        left = np.linalg.norm(p @ m[:, :2].T + m[:, 2] - q, axis=1) if len(p) else [0]
        out.append([round(float(v), 6) for v in (m[0, 0], m[1, 0], m[0, 2], m[1, 2])])
        print(len(out) - 1, len(p), out[-1], 'moved', round(float(np.median(np.linalg.norm(p - q, axis=1))), 1) if len(p) else 0, 'left', round(float(np.median(left)), 1), round(float(np.percentile(left, 90)), 1), file=sys.stderr)
    before = img
print(json.dumps(out))
