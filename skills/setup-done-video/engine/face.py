"""The camera-box face rig: find the face in one flat cartoon portrait, then draw it with any mouth shape.

studio.py imports this; nothing here runs on its own. Detection works on front-facing sticker-style
cartoons (the style setup-done-video generates): eye whites first, then the mouth line, brows and chin
by where they sit relative to the eyes.
"""
import numpy as np, cv2

SS = 4  # supersampling for drawn shapes


def imread(path):
    """cv2.imread that also reads paths with non-ASCII characters (Windows user folders)."""
    data = np.fromfile(str(path), np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None


def imwrite(path, img):
    ok, buf = cv2.imencode('.png', img)
    if not ok:
        raise IOError(f'cannot encode {path}')
    buf.tofile(str(path))

class FaceNotFound(Exception):
    pass


def find_face(img):
    """Landmarks, colours and masks for a front-facing flat cartoon portrait."""
    H, W = img.shape[:2]
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    L = lab[..., 0]
    zone = np.zeros((H, W), bool)
    zone[int(H * 0.22):int(H * 0.58), int(W * 0.22):int(W * 0.78)] = True

    # Eyes: the two biggest near-white blobs side by side. The iris splits each eye white, so bridge it first.
    white = zone & (img.min(-1) > 200) & ((img.max(-1).astype(int) - img.min(-1)) < 40)
    # Glasses draw thin white glints round each lens; bridging would join them to the eye white, so drop
    # thin white lines first. Eye whites are far thicker and survive.
    k = max(3, int(W * 0.007))
    solid = cv2.morphologyEx(white.astype(np.uint8), cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    bridged = cv2.morphologyEx(solid, cv2.MORPH_CLOSE, np.ones((3, int(W * 0.05)), np.uint8))
    n, lab_cc, st, ce = cv2.connectedComponentsWithStats(bridged)
    # Eye whites are wider than tall; a sticker border or a collar is not.
    blobs = [i for i in range(1, n) if st[i, cv2.CC_STAT_WIDTH] > 1.4 * st[i, cv2.CC_STAT_HEIGHT]]
    blobs = sorted(blobs, key=lambda i: -st[i, cv2.CC_STAT_AREA])[:6]
    pair = next(((a, b) for i, a in enumerate(blobs) for b in blobs[i + 1:]
                 if abs(ce[a][1] - ce[b][1]) < H * 0.03 and abs(ce[a][0] - ce[b][0]) > W * 0.08), None)
    if pair is None:
        raise FaceNotFound('no pair of eye whites')
    pair = sorted(pair, key=lambda i: ce[i][0])
    eyes = [(float(ce[i][0]), float(ce[i][1]), [int(st[i, k]) for k in range(4)]) for i in pair]
    d = eyes[1][0] - eyes[0][0]
    midx, eye_y = (eyes[0][0] + eyes[1][0]) / 2, (eyes[0][1] + eyes[1][1]) / 2

    # Skin: the cheeks under each eye.
    cheeks = np.concatenate([lab[int(ey + 0.5 * d):int(ey + 0.62 * d), int(ex - 0.06 * d):int(ex + 0.06 * d)].reshape(-1, 3) for ex, ey, _ in eyes])
    skin_lab = np.median(cheeks, 0)
    skin_bgr = np.median(np.concatenate([img[int(ey + 0.5 * d):int(ey + 0.62 * d), int(ex - 0.06 * d):int(ex + 0.06 * d)].reshape(-1, 3) for ex, ey, _ in eyes]), 0)
    off_skin = np.linalg.norm(lab - skin_lab, axis=-1) > 30
    dark = (L < 95).astype(np.uint8)

    # Mouth: the widest line clearly darker than the skin, inside a box below the nose. Searching only inside
    # the box keeps hair, a beard outline or the shirt (all joined to the sticker outline) out of it, and a
    # threshold relative to the skin finds a soft brown or pink mouth as well as a black one.
    bx0, bx1, by0, by1 = int(midx - 0.45 * d), int(midx + 0.45 * d), int(eye_y + 0.55 * d), int(eye_y + 1.3 * d)
    lip = np.zeros((H, W), np.uint8)
    lip[by0:by1, bx0:bx1] = (L[by0:by1, bx0:bx1] < min(110, skin_lab[0] * 0.62))
    n, cc, st, ce = cv2.connectedComponentsWithStats(lip)
    def in_band(i, y0, y1, max_dx):
        return y0 <= ce[i][1] <= y1 and abs(ce[i][0] - midx) < max_dx
    # A mouth is a line: wider than tall, not cut off by the box's sides, centred between the eyes.
    cands = [i for i in range(1, n) if in_band(i, by0, by1, 0.2 * d) and 0.3 * d < st[i, cv2.CC_STAT_WIDTH] < 0.88 * d
             and st[i, cv2.CC_STAT_WIDTH] > 2.5 * st[i, cv2.CC_STAT_HEIGHT]
             and st[i, cv2.CC_STAT_LEFT] > bx0 and st[i, cv2.CC_STAT_LEFT] + st[i, cv2.CC_STAT_WIDTH] < bx1]
    if not cands:
        raise FaceNotFound('no mouth line')
    m = max(cands, key=lambda i: st[i, cv2.CC_STAT_WIDTH])
    mx, my, mw, mh = (int(st[m, k]) for k in range(4))
    ys, xs = np.nonzero(cc == m)
    mid = np.abs(xs - (mx + mw / 2)) < mw * 0.15
    cy = float(np.median(ys[mid]))
    ends = np.abs(xs - (mx + mw / 2)) > mw * 0.42
    smile = cy - float(np.median(ys[ends]))  # how far the corners sit above the middle
    thick = np.median([np.count_nonzero(cc[:, x] == m) for x in range(int(mx + mw * 0.4), int(mx + mw * 0.6))])
    line_bgr = np.median(img[cc == m].reshape(-1, 3), 0)
    erase = [(mx, my, mx + mw, my + mh)]
    # A short lower-lip hint just under the mouth, if the art has one.
    for i in range(1, n):
        if i != m and in_band(i, cy + 2, cy + 0.3 * d, 0.15 * d) and st[i, cv2.CC_STAT_WIDTH] < mw:
            erase.append((int(st[i, 0]), int(st[i, 1]), int(st[i, 0] + st[i, 2]), int(st[i, 1] + st[i, 3])))
    hint_drop = max((e[3] for e in erase[1:]), default=cy + 0.14 * d) - cy

    # Chin: the first outline under the mouth (and its hint), straight down the middle.
    start = int(max(e[3] for e in erase) + 4)
    col = np.nonzero(dark[start:, int(mx + mw / 2)])[0]
    chin_y = float(start + col[0]) if len(col) else cy + 0.6 * d

    # Brows: the biggest off-skin shape above each eye.
    brows = []
    for ex, ey, (bx, by, bw, bh) in eyes:
        y0, y1, x0, x1 = int(by - 0.42 * d), int(by - 2), int(ex - 0.32 * d), int(ex + 0.32 * d)
        nb, ccb, stb, ceb = cv2.connectedComponentsWithStats(off_skin[y0:y1, x0:x1].astype(np.uint8))
        if nb < 2:
            brows.append((ex, by - 0.25 * d))
            continue
        b = max(range(1, nb), key=lambda i: stb[i, cv2.CC_STAT_AREA])
        brows.append((x0 + float(ceb[b][0]), y0 + float(ceb[b][1])))

    # Eye masks (white, iris, lash line), each eye's lash band, and its iris as a movable layer.
    eye_parts = []
    for ex, ey, (bx, by, bw, bh) in eyes:
        x0, x1, y0, y1 = int(bx - 0.06 * d), int(bx + bw + 0.06 * d), int(by - 0.1 * d), int(by + bh + 0.05 * d)
        region = off_skin[y0:y1, x0:x1] | white[y0:y1, x0:x1]
        nr, ccr = cv2.connectedComponents(region.astype(np.uint8))
        wy, wx = np.argwhere(white[y0:y1, x0:x1])[np.argmin(np.abs(np.argwhere(white[y0:y1, x0:x1])[:, 1] - (ex - x0)))]
        mask = np.zeros((H, W), np.uint8)
        mask[y0:y1, x0:x1] = cv2.morphologyEx((ccr == ccr[wy, wx]).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        lash = np.zeros((H, W), bool)
        # The lash band: from the top of each column, the first run of dark pixels (past any light anti-aliased edge).
        runs = {}
        for x in range(x0, x1):
            seen, run = False, []
            for y in np.nonzero(mask[:, x])[0]:
                if L[y, x] < 110:
                    run.append(y); seen = True
                elif seen:
                    break
            runs[x] = run
        # A dark pupil touching the lash would extend the run, so cap each column at the usual thickness.
        cap = int(np.ceil(np.median([len(r) for r in runs.values() if r]) * 1.3)) if any(runs.values()) else 0
        for x, run in runs.items():
            lash[run[:cap], x] = True
        lash = cv2.dilate(lash.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & (mask > 0)
        inner = (mask > 0) & ~lash
        iris = inner & ~white
        iris = cv2.morphologyEx(iris.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)) > 0
        cnts, _ = cv2.findContours(iris.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        filled = np.zeros((H, W), np.uint8)
        if cnts:
            cv2.drawContours(filled, [max(cnts, key=cv2.contourArea)], -1, 1, -1)
        eye_white = np.median(img[white & (mask > 0)].reshape(-1, 3), 0) if (white & (mask > 0)).any() else np.array([250, 250, 250])
        eye_parts.append({'mask': mask, 'lash': lash, 'inner': inner, 'iris': filled > 0, 'white': eye_white})

    return {
        'size': (W, H), 'd': d, 'eyes': eyes, 'brows': brows, 'eye_parts': eye_parts,
        'mouth': (mx + mw / 2, cy, mw / 2), 'smile': smile, 'hint_drop': hint_drop, 'erase': erase,
        'chin_y': chin_y, 'pivot': (mx + mw / 2, chin_y + 0.55 * (chin_y - eye_y)),
        'skin': skin_bgr.astype(np.float32), 'line': line_bgr.astype(np.float32), 'lw': float(thick),
    }


# --- Mouth shapes to dial targets: Rhubarb's A-H and X, and six more (studio.py's SHAPE table names the sounds).
DIALS = ['open', 'wide', 'round', 'teethU', 'teethL', 'tongue', 'tongueUp', 'press']
SHAPES = {
    'X': (0.00, 0.00, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),   # rest
    'A': (0.00, -0.08, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0),  # M B P
    'B': (0.20, 0.35, 0.0, 0.95, 0.95, 0.0, 0.0, 0.0),  # S Z EE: teeth together
    'C': (0.42, 0.15, 0.0, 0.6, 0.15, 0.25, 0.0, 0.0),  # EH
    'D': (0.85, 0.05, 0.0, 0.5, 0.1, 0.5, 0.0, 0.0),    # AH
    'E': (0.78, -0.58, 1.0, 0.25, 0.0, 0.2, 0.0, 0.0),   # AW OH: a round O
    'F': (0.50, -0.85, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0),   # OO W UH: a small pucker
    'G': (0.18, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0),     # F V: upper teeth on the lip
    'H': (0.40, 0.05, 0.0, 0.45, 0.0, 0.0, 1.0, 0.0),   # L: tongue up
    'I': (0.32, 0.30, 0.00, 0.55, 0.30, 0.10, 0.00, 0.00),  # IH Y: teeth just parted
    'J': (0.24, -0.35, 0.45, 0.95, 0.95, 0.00, 0.00, 0.00),  # SH CH: lips flared forward, teeth together
    'K': (0.38, 0.10, 0.00, 0.45, 0.20, 0.60, 0.00, 0.00),  # K G NG: jaw dropped, tongue low
    'N': (0.32, 0.20, 0.00, 0.45, 0.15, 0.00, 1.00, 0.00),  # T D N: tongue up behind the teeth
    'Q': (0.32, 0.15, 0.00, 0.45, 0.00, 1.00, 0.00, 0.00),  # TH: tongue tip between the teeth
    'R': (0.30, -0.30, 0.55, 0.50, 0.20, 0.20, 0.00, 0.00),  # R ER: lips half round
    'U': (0.50, -0.85, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0),   # the rounding at the end of OH and OW (as F)
}
INSIDE = np.array([48, 34, 92], np.float32)
TEETH = np.array([248, 250, 252], np.float32)
TONGUE = np.array([128, 118, 226], np.float32)


def bez(p0, p1, p2, p3, n=48):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


class Rig:
    def __init__(self, img):
        self.f = f = find_face(img)
        W, H = f['size']
        self.W, self.H, self.d = W, H, f['d']
        mask = np.zeros((H, W), np.uint8)
        dark = (img.max(-1) < 150).astype(np.uint8)
        for x0, y0, x1, y1 in f['erase']:
            mask[y0 - 2:y1 + 2, x0 - 2:x1 + 2] = dark[y0 - 2:y1 + 2, x0 - 2:x1 + 2]
        self.clean = cv2.inpaint(img, cv2.dilate(mask, np.ones((7, 7), np.uint8)), 7, cv2.INPAINT_TELEA)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.xx, self.yy = xx, yy
        d = self.d
        self.brow_w = sum(np.exp(-((xx - bx) / (0.32 * d)) ** 2 - ((yy - by) / (0.15 * d)) ** 2) for bx, by in f['brows'])
        cx, cy, half = f['mouth']
        t_ = np.clip((yy - cy) / (f['chin_y'] - cy), 0, 1)
        self.jaw_w = np.exp(-((xx - cx) / (0.55 * d)) ** 2) * np.where(yy <= f['chin_y'], t_ ** 1.5, np.exp(-((yy - f['chin_y']) / (0.13 * d)) ** 2))
        self.gap_max = 0.36 * d

    def mouth(self, dl):
        """The mouth from dial values, drawn supersampled; returns (patch, alpha, x0, y0)."""
        f, d = self.f, self.d
        cx, cy, half0 = f['mouth']
        LINE, LW = f['line'], f['lw']
        open_, wide, rnd, tU, tL, tongue, tongueUp, press = (dl[k] for k in DIALS)
        # Pressed lips (M B P) squeeze in: a narrower, flatter, heavier line with the lower lip bunched up under it.
        half = half0 * (1 + 0.22 * wide - 0.42 * rnd - 0.12 * press)
        gap = open_ * self.gap_max
        up = (0.36 + 0.14 * rnd) * gap  # the upper lip lifts too, more for round shapes
        down = gap - up
        k = 0.62 + 0.45 * rnd
        corner = -f['smile'] * (1 - rnd) * (1 - 0.5 * open_) * (1 - 0.7 * press) + 0.12 * gap * (1 - rnd)
        px0, py0 = int(cx - 0.75 * d), int(cy - 0.42 * d)
        pw, ph = int(1.5 * d), int(1.1 * d)
        S = lambda pts: np.round((pts - [px0, py0]) * SS * 16).astype(np.int32)
        canvas = np.zeros((ph * SS, pw * SS, 3), np.float32)
        alpha = np.zeros((ph * SS, pw * SS), np.float32)

        def put(m, colour, clip=None):
            m = m.astype(np.float32) / 255
            if clip is not None:
                m *= clip
            canvas[:] = canvas * (1 - m[..., None]) + colour * m[..., None]
            alpha[:] = np.maximum(alpha, m)
            return m

        def fill(poly, colour, clip=None):
            m = np.zeros(alpha.shape, np.uint8)
            cv2.fillPoly(m, [S(poly)], 255, cv2.LINE_AA, shift=4)
            return put(m, colour, clip)

        def stroke(pts, width, closed=False):
            m = np.zeros(alpha.shape, np.uint8)
            cv2.polylines(m, [S(pts)], closed, 255, max(1, round(width * SS)), cv2.LINE_AA, shift=4)
            put(m, LINE)

        Lp, Rp = np.array([cx - half, cy + corner]), np.array([cx + half, cy + corner])
        ko = half * 0.22 * rnd  # control points past the corners round them off
        upper = bez(Lp, np.array([cx - half * k - ko, cy - up * 1.33]), np.array([cx + half * k + ko, cy - up * 1.33]), Rp)
        lower = bez(Lp, np.array([cx - half * k - ko, cy + down * 1.33]), np.array([cx + half * k + ko, cy + down * 1.33]), Rp)
        if gap < 2.5:
            # Closed: the art's resting line, with its smile; pressed lips are flatter and heavier.
            mid = np.array([cx, cy])
            sag = f['smile'] * 0.35 * (1 - 0.7 * press)
            stroke(bez(Lp, (Lp + mid) / 2 + [0, sag], (Rp + mid) / 2 + [0, sag], Rp), LW * (1 + 0.6 * press))
        else:
            hole = np.concatenate([upper, lower[::-1]])
            inside = fill(hole, INSIDE)
            if tongue > 0.01:
                fill(cv2.ellipse2Poly((int(cx), int(cy + down - gap * 0.08)), (int(half * 0.6), max(1, int(gap * 0.38 * tongue))), 0, 180, 360, 10).astype(np.float32), TONGUE, inside)
            if tongueUp > 0.01:
                fill(cv2.ellipse2Poly((int(cx), int(cy - up + gap * 0.42)), (int(half * 0.32), max(1, int(gap * 0.32 * tongueUp))), 0, 0, 360, 10).astype(np.float32), TONGUE, inside)
            if tU > 0.01:
                th = tU * min(gap * 0.55, 0.09 * d)
                fill(np.concatenate([upper, (upper + [0, th])[::-1]]), TEETH, inside)
            if tL > 0.01:
                th = tL * min(gap * 0.5, 0.07 * d)
                fill(np.concatenate([lower, (lower - [0, th])[::-1]]), TEETH, inside)
            stroke(hole, LW, closed=True)
        # The lower-lip hint under the mouth, as the art had it; it tucks in when the lips pucker and bunches up
        # under pressed lips.
        hw = 0.15 * d * (1 - 0.35 * rnd) * (1 - 0.25 * press)
        hy = cy + down + f['hint_drop'] - 2 - 0.4 * f['hint_drop'] * press
        dip = 4 + 5 * press
        stroke(bez(np.array([cx - hw, hy]), np.array([cx - hw * 0.4, hy + dip]), np.array([cx + hw * 0.4, hy + dip]), np.array([cx + hw, hy])), LW * 0.85)
        small = cv2.resize(canvas, (pw, ph), interpolation=cv2.INTER_AREA)
        a = cv2.resize(alpha, (pw, ph), interpolation=cv2.INTER_AREA)
        return small, a, px0, py0

    def gaze(self, img, gx, gy):
        """Slide each iris inside its eye white."""
        if abs(gx) < 0.2 and abs(gy) < 0.2:
            return img
        for e in self.f['eye_parts']:
            src = img.copy()
            img[e['inner']] = e['white']
            M = np.float32([[1, 0, gx], [0, 1, gy]])
            moved = cv2.warpAffine(src, M, (self.W, self.H), flags=cv2.INTER_LINEAR)
            iris = cv2.warpAffine(e['iris'].astype(np.float32), M, (self.W, self.H), flags=cv2.INTER_LINEAR) * e['inner']
            img[:] = img * (1 - iris[..., None]) + moved * iris[..., None]
        return img

    def lids(self, img, k):
        """Close both eyes to fraction k: skin above the lid curve, and a lash line along it."""
        if k <= 0.02:
            return img
        f = self.f
        for e in f['eye_parts']:
            m = e['mask']
            ys, xs = np.nonzero(m)
            cols = np.arange(xs.min(), xs.max() + 1)
            top = np.array([np.nonzero(m[:, x])[0].min() for x in cols], float)
            bot = np.array([np.nonzero(m[:, x])[0].max() for x in cols], float)
            lid = np.polyval(np.polyfit(cols, top + k * (bot - top), 3), cols)
            cover = (np.arange(self.H)[:, None] <= lid[None, :]) & (m[:, cols[0]:cols[-1] + 1] > 0)
            img[:, cols[0]:cols[-1] + 1][cover] = f['skin']
            lash = np.zeros((self.H, self.W), np.uint8)
            pts = np.stack([cols, np.minimum(lid, bot - 1)], 1)
            cv2.polylines(lash, [np.round(pts * 16).astype(np.int32)], False, 255, max(2, round(f['lw'] * (1.2 - 0.3 * k))), cv2.LINE_AA, shift=4)
            a = lash.astype(np.float32)[..., None] / 255
            img[:] = img * (1 - a) + f['line'] * a
        return img

    def frame(self, dl, blink=0, brow=0, tilt=0, nod=0, sway=0, gx=0, gy=0):
        img = self.gaze(self.clean.astype(np.float32), gx, gy)
        jaw = dl['open'] * self.gap_max * 0.3
        dy = -brow * self.brow_w + jaw * self.jaw_w
        img = cv2.remap(img, self.xx, self.yy - dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        patch, a, px, py = self.mouth(dl)
        roi = img[py:py + patch.shape[0], px:px + patch.shape[1]]
        roi[:] = roi * (1 - a[..., None]) + patch * a[..., None]
        img = self.lids(img, blink)
        M = cv2.getRotationMatrix2D(self.f['pivot'], tilt, 1.0)
        M[:, 2] += [sway, nod]
        img = cv2.warpAffine(img, M, (self.W, self.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return np.clip(np.nan_to_num(img), 0, 255).astype(np.uint8)


def found_overlay(img, f):
    o = img.copy()
    for e in f['eye_parts']:
        o[e['lash']] = (0, 0, 255)
        o[e['iris']] = o[e['iris']] // 2 + np.array([0, 128, 0], np.uint8)
    for bx, by in f['brows']:
        cv2.circle(o, (int(bx), int(by)), 6, (255, 0, 255), -1)
    cx, cy, half = f['mouth']
    cv2.line(o, (int(cx - half), int(cy)), (int(cx + half), int(cy)), (255, 128, 0), 2)
    cv2.line(o, (int(cx) - 40, int(f['chin_y'])), (int(cx) + 40, int(f['chin_y'])), (0, 200, 255), 2)
    cv2.circle(o, tuple(int(v) for v in f['pivot']), 8, (0, 200, 255), -1)
    return o


def check_images(img, rig):
    """What detection found, and each mouth shape held on the face: for a person to judge before use."""
    d = rig.d
    cx, cy, _ = rig.f['mouth']
    y0, y1, x0, x1 = int(cy - 0.6 * d), int(cy + 0.9 * d), int(cx - 0.75 * d), int(cx + 0.75 * d)
    tiles = []
    names = ['rest', 'M B P', 'S Z EE', 'EH AH', 'AA AE', 'AW OH', 'OO W', 'F V', 'L', 'IH Y', 'SH CH', 'K G NG', 'T D N', 'TH', 'R ER']
    for letter, name in zip('XABCDEFGHIJKNQR', names):
        t = rig.frame(dict(zip(DIALS, SHAPES[letter])))[y0:y1, x0:x1].copy()
        cv2.putText(t, name, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (40, 40, 40), 2, cv2.LINE_AA)
        tiles.append(t)
    return found_overlay(img, rig.f), np.vstack([np.hstack(tiles[i:i + 5]) for i in range(0, 15, 5)])


def export(rig, out):
    """Write the layers the template's Puppet draws (into `out`) and return their manifest.

    clean.png (mouth erased), eyes-blank.png, iris-N.png, inner-N.png, and brow-map/jaw-map.png
    displacement maps (green 128 is still, 255 moves fully); all the size of the portrait.
    """
    f, d, W, H = rig.f, rig.d, rig.W, rig.H
    out.mkdir(parents=True, exist_ok=True)
    imwrite((out / 'clean.png'), rig.clean)

    def rgba(bgr, alpha):
        return np.dstack([bgr, (np.clip(alpha, 0, 1) * 255 + 0.5).astype(np.uint8)])

    blank = np.zeros((H, W, 3), np.uint8)
    blank_a = np.zeros((H, W), np.float32)
    eyes = []
    for i, e in enumerate(f['eye_parts']):
        inner = e['inner'].astype(np.float32)
        blank[e['inner']] = e['white']
        blank_a = np.maximum(blank_a, inner)
        imwrite((out / f'inner-{i}.png'), rgba(np.full((H, W, 3), 255, np.uint8), inner))
        imwrite((out / f'iris-{i}.png'), rgba(rig.clean, cv2.GaussianBlur(e['iris'].astype(np.float32), (0, 0), 0.7)))
        # The lid curves the Puppet interpolates between: the eye's top and bottom edges as cubics in x.
        m = e['mask']
        cols = np.arange(np.nonzero(m)[1].min(), np.nonzero(m)[1].max() + 1)
        top = [np.nonzero(m[:, x])[0].min() for x in cols]
        bot = [np.nonzero(m[:, x])[0].max() for x in cols]
        eyes.append({'x0': int(cols[0]), 'x1': int(cols[-1]),
                     'top': np.polyfit(cols, top, 3).tolist(), 'bot': np.polyfit(cols, bot, 3).tolist()})
    imwrite((out / 'eyes-blank.png'), rgba(blank, blank_a))

    def disp(weight):
        g = (128 + 127 * np.clip(weight, 0, 1) + 0.5).astype(np.uint8)
        return np.dstack([np.zeros_like(g), g, np.full_like(g, 128)])  # BGR: R stays 128 (no sideways move)
    imwrite((out / 'brow-map.png'), disp(rig.brow_w))
    imwrite((out / 'jaw-map.png'), disp(rig.jaw_w))

    hexc = lambda bgr: '#%02x%02x%02x' % tuple(int(round(v)) for v in bgr[::-1])
    eye_y = (f['eyes'][0][1] + f['eyes'][1][1]) / 2
    midx = (f['eyes'][0][0] + f['eyes'][1][0]) / 2
    size = round(4.2 * d)
    cx, cy, half = f['mouth']
    return {
        'canvas': {'w': W, 'h': H},
        'frame': {'x': round(midx - size / 2), 'y': round(eye_y - 2.2 * d), 'size': size},
        'pivot': {'x': round(f['pivot'][0], 1), 'y': round(f['pivot'][1], 1)},
        'd': round(d, 2),
        'mouth': {'x': round(cx, 1), 'y': round(cy, 1), 'half': round(half, 1), 'smile': f['smile'],
                  'hintDrop': round(f['hint_drop'], 1), 'gapMax': round(rig.gap_max, 1)},
        'lineWidth': f['lw'], 'line': hexc(f['line']), 'skin': hexc(f['skin']),
        'eyes': eyes,
    }
