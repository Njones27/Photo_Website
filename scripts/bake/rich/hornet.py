"""An F/A-18E Super Hornet in the blue and gold of the Navy's flight demonstration team, from its published size (18.3 m long, 13.6 m across) and the photos in the stories.
python3 hornet.py <folder>  writes blues.webp there; import hornet() for the mesh, gear up or down."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aircraft import CANOPY, INTAKE, SKIN, Paint, Plane, curve
LONG, TIRE, STRUT = 18.31, 33, 25      # BLACK and SILVER of meshes.py
BODY = [(.0, 0, -.12, .01, .01, .01, 2), (.45, 0, -.11, .14, .13, .14, 2), (1.4, 0, -.07, .32, .30, .32, 2), (2.6, 0, .0, .47, .45, .47, 2), (3.6, 0, .05, .55, .55, .58, 2.1), (5, 0, .08, .61, .72, .70, 2.2), (6.3, 0, .10, .66, .92, .78, 2.2), (7.6, 0, .10, .70, .88, .84, 2.2),
        (9.5, 0, .10, .74, .74, .88, 2.4), (11.5, 0, .08, .80, .60, .92, 2.6), (13.5, 0, .06, .74, .50, .82, 2.6), (15.2, 0, .04, .55, .44, .62, 2.6), (16.6, 0, .02, .26, .28, .36, 2.4), (17.1, 0, 0, .08, .10, .14, 2)]
NACELLE = [(9.35, 1.24, -.30, .46, .50, .56, 9), (10.2, 1.20, -.30, .52, .54, .60, 7), (11.6, 1.08, -.27, .60, .58, .62, 5), (13.2, .92, -.21, .64, .58, .62, 3.6), (15.0, .70, -.13, .60, .54, .56, 2.6), (16.4, .56, -.08, .54, .52, .53, 2.1), (17.35, .53, -.07, .50, .50, .50, 2)]
EDGE = [(4.35, .50), (5.0, .66), (5.8, .92), (6.6, 1.24), (7.4, 1.56), (8.2, 1.80), (9.1, 1.98), (10.0, 2.14), (12, 2.2), (14.4, 2.2)]      # the outer line of the long strakes ahead of the wing
wing_z = lambda x: .34 - (x - 2.1) * .055


def hornet(fine=True, gear=False):
    p = Plane(LONG, fine); p.hull(BODY, n=32 if fine else 16, steps=40 if fine else 14)
    n = 20 if fine else 9; C = []                                                        # the canopy
    for t in np.linspace(0, 1, n):
        s = 3.05 + 3.65 * t; b = curve([r[0] for r in BODY], [r[1:] for r in BODY], np.array([s]))[0]; top = b[1] + b[3]; h = .40 * math.sin(math.pi * t ** .74) ** .85 if 0 < t < 1 else 0; w = min(.50, b[2] * .92) * math.sin(math.pi * t ** .72) ** .5 if 0 < t < 1 else .01
        base = b[1] + b[3] * .62; C.append([(w * -math.cos(a), s, base + (top - base + h) * math.sin(a) ** .8) for a in np.linspace(0, math.pi, 15 if fine else 7)])
    p.grid(C, CANOPY, (0, 0, 1)); p.right()
    # the strake, which is also the shoulder the wing sits on
    S = np.linspace(4.35, 14.4, 26 if fine else 9); E = curve([e[0] for e in EDGE], [e[1:] for e in EDGE], S)[:, 0]; z0 = lambda s: .30 + .10 * min(1, (s - 4.35) / 3); Q = [(0, .16), (.35, .125), (.7, .07), (.93, .03), (1, .0)]
    inner = lambda s: min(.45, .3 + (s - 4.35) * .1); p.grid([[(inner(s) + (e - inner(s)) * u, s, z0(s) + h + (.10 * (1 - u) if s > 8 else 0)) for u, h in Q] for s, e in zip(S, E)], SKIN, (0, 0, 1)); p.grid([[(inner(s) + (e - inner(s)) * u, s, z0(s) - h) for u, h in Q] for s, e in zip(S, E)], SKIN, (0, 0, -1))
    p.poly([(1.0, 14.4, .42), (2.2, 14.4, .40), (1.0, 14.4, .2)], SKIN, (0, -1, 0))
    # square intakes, raked so that the top edge and the inner edge lead
    rake = lambda x, z: .42 * (.25 - z) / .9 + .30 * (x - .78); F = p.hull(NACELLE, n=36 if fine else 16, steps=26 if fine else 8, rake=rake); lip = [(1.24 + (x - 1.24) * .93, s + .02, -.33 + (z + .33) * .93) for x, s, z in F[0]]; back = [(1.16 + (x - 1.24) * .72, s + 1.0, -.30 + (z + .33) * .72) for x, s, z in F[0]]
    p.grid([F[0], lip], SKIN, (0, 1, 0), True); a = len(p.m.v); i0 = len(p.m.i); p.grid([lip, back], INTAKE, ("from", 1.2, -.3), True); p.m.i[i0:] = np.array(p.m.i[i0:]).reshape(-1, 3)[:, ::-1].ravel().tolist(); p.poly(back[:-1], INTAKE, (0, 1, 0))
    p.poly([(.74, 8.95, .22), (.76, 8.95, -.72), (.80, 10.2, -.74), (.80, 10.2, .24)], SKIN, (1, 0, 0)); p.poly([(.74, 8.95, .22), (.72, 8.95, -.72), (.70, 10.2, -.74), (.70, 10.2, .24)], SKIN, (-1, 0, 0))      # the plate between body and intake
    # wings, with the tooth in the front edge, the rail at the tip and the hinges of the flaps under them
    p.blade([(1.7, wing_z(1.7), 9.75, 14.35), (4.55, wing_z(4.55), 11.45, 14.40)], .042, steps=5, end=False); p.blade([(4.55, wing_z(4.55), 11.28, 14.40), (6.55, wing_z(6.55), 12.45, 14.42)], (.044, .040), steps=4); z = wing_z(6.65)
    p.tube(6.66, z, [(11.62, .012), (11.8, .045), (12.1, .066), (14.5, .066), (14.72, .04)], SKIN, 10 if fine else 6)
    for x, s0, s1 in ((3.05, 12.7, 14.9), (4.65, 13.0, 14.95)): p.hull([(s0, x, wing_z(x) - .07, .02, .02, .03, 2), (s0 + .6, x, wing_z(x) - .10, .055, .05, .12, 2.4), (s1 - .5, x, wing_z(x) - .09, .05, .05, .12, 2.4), (s1, x, wing_z(x) - .06, .01, .02, .02, 2)], n=8 if fine else 6, steps=8 if fine else 3)
    # twin fins that lean out, and the tailplanes
    p.blade([(1.18, .34, 12.75, 16.05), (1.38, .85, 13.2, 16.2), (2.14, 3.02, 15.25, 17.0)], (.05, .045, .035), steps=4); p.blade([(1.0, .02, 15.15, 17.35), (1.35, .0, 15.35, 17.5), (3.72, -.12, 17.25, 18.6)], (.05, .045, .035), steps=4)
    p.nozzle(.53, -.07, 17.3, 18.22, .50, .40, 12)
    p.poly([(.10, 3.45, -.50), (.10, 3.75, -.50), (.13, 3.62, -.80), (.13, 3.5, -.80)], SKIN, (1, 0, 0)); p.poly([(.10, 3.45, -.50), (.10, 3.75, -.50), (.11, 3.62, -.80), (.11, 3.5, -.80)], SKIN, (-1, 0, 0))
    if gear:                                                                             # main wheels on trailing arms, their doors, and the flaps are left up as on the ramp
        p.bar((.95, 11.6, -.6), (1.30, 11.7, -1.35), .09, STRUT); p.bar((1.30, 11.7, -1.35), (1.42, 12.35, -1.50), .075, STRUT); p.bar((1.02, 12.1, -.7), (1.36, 12.15, -1.42), .05, STRUT); p.wheel(1.60, 12.4, -1.47, .38, .29, TIRE, STRUT)
        for x, w in ((1.62, 1), (1.60, -1)): p.poly([(x, 10.9, -.62), (x + .22, 11.0, -1.25), (x + .22, 12.3, -1.25), (x, 12.6, -.62)], SKIN, (w, 0, 0))
    p.both()
    p.poly([(-.02, 7.0, 1.02), (-.02, 7.35, 1.02), (-.02, 7.33, 1.30), (-.02, 7.18, 1.30)], SKIN, (-1, 0, 0)); p.poly([(.0, 7.0, 1.02), (.0, 7.35, 1.02), (.0, 7.33, 1.30), (.0, 7.18, 1.30)], SKIN, (1, 0, 0)); p.poly([(.0, 8.7, -.72), (.0, 9.0, -.72), (.0, 8.95, -1.0), (.0, 8.78, -1.0)], SKIN, (1, 0, 0)); p.poly([(-.02, 8.7, -.72), (-.02, 9.0, -.72), (-.02, 8.95, -1.0), (-.02, 8.78, -1.0)], SKIN, (-1, 0, 0))
    if gear:
        p.bar((0, 3.9, -.45), (0, 4.0, -1.52), .075, STRUT); p.bar((0, 5.1, -.62), (0, 4.05, -1.05), .05, STRUT)
        for x in (-.18, .18): p.wheel(x, 4.02, -1.57, .28, .17, TIRE, STRUT)
        for x in (-.34, .34): p.poly([(x, 3.6, -.45), (x, 5.2, -.6), (x * 1.3, 5.1, -1.02), (x * 1.3, 3.7, -.95)], SKIN, (1, 0, 0)); p.poly([(x - .01, 3.6, -.45), (x - .01, 5.2, -.6), (x * 1.3 - .01, 5.1, -1.02), (x * 1.3 - .01, 3.7, -.95)], SKIN, (-1, 0, 0))
    return p.m


def livery(path, fonts, wide=1024):
    """Glossy dark blue, with gold tips, stripes and letters. Two digits' height at the foot of the picture holds the numbers 1 to 6."""
    from PIL import Image, ImageDraw, ImageFont
    B, G, W = (6, 26, 92), (255, 186, 0), (240, 240, 236); a = Paint(18.8, 6.9, 3.2, 5.0, B, wide, digits=1.3, nose=LONG / 2); osw = ImageFont.truetype(f"{fonts}/Oswald.ttf", 200); osw.set_variation_by_axes([600]); script = f"{fonts}/Yesteryear.ttf"
    # seams and panels first, a shade off the paint
    dim, lit = (4, 20, 74), (12, 38, 116)
    for v in ("top", "low"):
        for w in (1, -1):
            a.line(v, [(11.45, 4.55 * w), (14.4, 4.55 * w)], .025, dim); a.line(v, [(12.9, 2.2 * w), (13.1, 4.5 * w), (13.45, 6.1 * w)], .025, dim); a.line(v, [(10.3, 2.2 * w), (11.75, 4.5 * w), (12.8, 6.3 * w)], .02, dim); a.line(v, [(12.1, 2.2 * w), (12.6, 4.5 * w)], .012, lit)
            a.mirrored(v, [(12.45 - .40, 6.05), (11.5, 6.62), (11.5, 6.9), (14.9, 6.9), (14.5, 6.05)], G); a.mirrored(v, [(16.95, 3.36), (18.8, 3.36), (18.8, 3.8), (17.0, 3.8)], G)
        for s in (1.95, 3.0, 7.7, 9.3, 11.2, 13.0, 14.9): a.line(v, [(s, -.75), (s, .75)], .014, dim)
    for w in (1, -1):                                                                    # gold runs along the cockpit, closes behind it around an arrow of blue, and ends in a point
        a.area("top", [(2.2, .30 * w), (3.2, .46 * w), (5.2, .56 * w), (7.0, .56 * w), (8.4, .50 * w), (16.0, 0), (8.0, 0), (6.6, .38 * w), (5.4, .48 * w), (3.2, .41 * w)], G)
    a.area("low", [(2.0, 0), (3.1, .26), (3.1, .09), (13.4, .06), (13.4, -.06), (3.1, -.09), (3.1, -.26)], G); a.area("low", [(2.45, 0), (2.98, .13), (2.98, -.13)], B)
    a.text("low", "U.S.NAVY", 12.55, 4.0, 1.22, osw, G, 99, wide=3.4); a.text("low", "U.S.NAVY", 12.55, -4.0, 1.22, osw, G, 81, wide=3.4)
    for v in ("left", "right"):
        a.area(v, [(15.0, 2.74), (17.3, 2.74), (17.3, 3.2), (15.0, 3.2)], G); a.line(v, [(2.2, .33), (3.3, .56), (5.2, .66), (6.8, .80), (8.0, .86)], .055, G); a.line(v, [(2.0, -.40), (3.2, -.50), (5, -.60), (9.2, -.76)], .06, G)
        a.text(v, "Blue Angels", 6.95, -.06, .34, script, G, wide=1.75); a.text(v, "U.S.NAVY", 11.75, -.28, .62, osw, G, wide=2.55); a.text(v, "165663", 15.75, -.02, .13, osw, G, wide=.62)
        k = Image.new("RGBA", (220, 270)); d = ImageDraw.Draw(k); d.polygon([(10, 30), (60, 10), (110, 30), (160, 10), (210, 30), (200, 160), (110, 240), (20, 160)], fill=(*G, 255)); d.polygon([(30, 45), (190, 45), (182, 150), (110, 215), (38, 150)], fill=(*B, 255)); d.polygon([(112, 45), (190, 45), (182, 130), (112, 130)], fill=(*W, 255)); d.ellipse((50, 120, 100, 170), fill=(*G, 255)); d.line([(140, 60), (160, 115)], fill=(*B, 255), width=12); a.stamp(v, k, 3.95, .02, .60)
        for s in (2.0, 5.4, 8.6, 9.8, 13.4, 14.8, 16.3): a.line(v, [(s, -.9), (s, .7)], .014, dim)
        a.line(v, [(14.9, .9), (15.95, 3.0)], .02, dim); a.line(v, [(9.4, .32), (17.2, .30)], .016, dim)
        a.area(v, [(3.05, .55), (3.6, .8), (4.6, 1.25), (5.6, 1.25), (6.7, .92), (6.7, .70), (3.6, .60)], (26, 32, 40)); q = lambda s, z, r, c: a.d.ellipse([*[t - r * a.k for t in a.px(v, s, z)], *[t + r * a.k for t in a.px(v, s, z)]], fill=c)      # under the glass: the pilot, the seat and the panel
        a.area(v, [(4.0, .62), (4.15, .92), (4.4, .92), (4.4, .62)], (10, 11, 13)); a.area(v, [(5.05, .62), (5.12, 1.13), (5.35, 1.16), (5.42, .62)], (14, 15, 17)); a.area(v, [(4.7, .62), (4.75, .86), (5.1, .86), (5.1, .62)], (20, 42, 110)); q(4.88, .98, .135, G); a.line(v, [(3.72, .60), (4.1, 1.14)], .05, B)
    a.area("top", [(3.05, -.40), (3.05, .40), (4.2, .50), (6.0, .46), (6.7, .1), (6.7, -.1), (6.0, -.46), (4.2, -.50)], (24, 30, 38)); a.d.ellipse([*a.px("top", 4.74, .14), *a.px("top", 5.02, -.14)], fill=G)
    y0 = 4 * a.half + 2 * a.tall
    for k in range(6):                                                                   # the digits for the fins, each in a box of 1.3 by 1.3 metres
        f = osw; t = str(k + 1); b = f.getbbox(t); q = Image.new("L", (b[2] - b[0], b[3] - b[1])); ImageDraw.Draw(q).text((-b[0], -b[1]), t, font=f, fill=255); h = round(1.12 * a.k); q = q.resize((round((.40 if k == 0 else .82) * a.k), h), Image.LANCZOS); a.im.paste(Image.new("RGB", q.size, G), (round((k * 1.3 + .65) * a.k - q.width / 2), round((y0 + .09) * a.k)), q)
    return a.save(path) | dict(at=[[14.65, 1.85], 1.3], count=6)


if __name__ == "__main__": print(livery(os.path.join(sys.argv[1], "blues.webp"), sys.argv[2]))
