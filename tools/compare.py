"""2つの JWW（正解とエビスの結果）を重ね合わせて比べる。
使い方: python3 compare.py 正解.txt 結果.txt   （.txt は jwwdump の出力）

位置合わせ: 相似変換（拡大縮小・回転・平行移動）を ICP で求める。結果側の座標（mm）で評価する。
指標:
  取りこぼし率 … 正解の線のうち、結果の線から許容距離より遠い部分の割合
  余計な線の率 … 結果の線のうち、正解の線から許容距離より遠い部分の割合
  位置のずれ   … 対応がとれた部分の平均距離
  端の未接続   … 線の端が他の線に届いていないが、すぐ近くに線がある箇所の数（T字の届かない・角の切れ）
"""
import sys, math
import numpy as np
from scipy.spatial import cKDTree


def load(path, solid_only=False):
    segs, arcs = [], []
    for line in open(path):
        p = line.split()
        if p[0] == "S":
            x0, y0, x1, y1 = map(float, p[1:5])
            if solid_only and len(p) > 5 and p[5] != "1":
                continue  # 破線・一点鎖線は、すき間まで線として数えてしまうので除く
            if (x0, y0) != (x1, y1):
                segs.append((x0, y0, x1, y1))
        elif p[0] == "E":
            cx, cy, r, a0, sw = map(float, p[1:6])
            arcs.append((cx, cy, r, a0, sw))
    return np.array(segs).reshape(-1, 4), arcs


def sample(segs, arcs, step):
    pts = []
    for x0, y0, x1, y1 in segs:
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        t = np.linspace(0, 1, n + 1)
        pts.append(np.column_stack([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t]))
    for cx, cy, r, a0, sw in arcs:
        n = max(4, int(abs(sw) * r / step))
        t = a0 + sw * np.linspace(0, 1, n + 1)
        pts.append(np.column_stack([cx + r * np.cos(t), cy + r * np.sin(t)]))
    return np.vstack(pts) if pts else np.zeros((0, 2))


def similarity(src, dst):
    """src を dst に重ねる相似変換（Umeyama）。dst ≈ s R src + t"""
    ms, md = src.mean(0), dst.mean(0)
    a, b = src - ms, dst - md
    U, S, Vt = np.linalg.svd(b.T @ a / len(src))
    d = np.sign(np.linalg.det(U @ Vt))
    D = np.diag([1, d])
    R = U @ D @ Vt
    s = np.trace(np.diag(S) @ D) / (a ** 2).sum(1).mean()
    return s, R, md - s * R @ ms


def gaps(segs, near, touch):
    """端が他の線に触れていない（touch より遠い）が、near 以内に別の線がある端の数"""
    if not len(segs):
        return 0
    P = sample(segs, [], near / 4)
    tree = cKDTree(P)
    ends = np.vstack([segs[:, :2], segs[:, 2:]])
    # 端の重複（線どうしがつながっている点）は接続とみなす
    et = cKDTree(ends)
    cnt = np.array([len(x) for x in et.query_ball_point(ends, touch)])
    out = 0
    for i, e in enumerate(ends):
        if cnt[i] > 1:
            continue
        own = segs[i % len(segs)]
        if math.hypot(own[2] - own[0], own[3] - own[1]) < near * 2.5:
            continue  # 文字の画のような短い線は数えない
        idx = tree.query_ball_point(e, near)
        if not idx:
            continue
        q = P[idx]
        # 自分の線の上の点は除く
        x0, y0, x1, y1 = own
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy or 1
        t = np.clip(((q[:, 0] - x0) * dx + (q[:, 1] - y0) * dy) / L2, 0, 1)
        dist_own = np.hypot(q[:, 0] - (x0 + t * dx), q[:, 1] - (y0 + t * dy))
        q = q[dist_own > touch]
        if len(q) and np.hypot(*(q - e).T).min() > touch:
            out += 1
    return out


def main(ref_path, res_path):
    rs, ra = load(ref_path)
    ms, ma = load(res_path)
    # 結果側の大きさで、点の間隔を決める
    ext = sample(ms, ma, 1.0)
    span = np.ptp(ext, 0).max()
    step = span / 8000
    R_pts = sample(rs, ra, step * (np.ptp(sample(rs, ra, 1e9), 0).max() / span))
    M_pts = sample(ms, ma, step)
    # 初期位置：範囲を合わせる
    rmin, rmax = R_pts.min(0), R_pts.max(0)
    mmin, mmax = M_pts.min(0), M_pts.max(0)
    s0 = np.ptp(M_pts, 0).mean() / np.ptp(R_pts, 0).mean()
    X = (R_pts - (rmin + rmax) / 2) * s0 + (mmin + mmax) / 2
    tree = cKDTree(M_pts)
    rng = np.random.default_rng(0)
    thr = span / 40
    for it in range(40):
        sub = X[rng.choice(len(X), min(30000, len(X)), replace=False)]
        d, j = tree.query(sub)
        m = d < thr
        s, Rm, t = similarity(sub[m], M_pts[j[m]])
        X = (s * (Rm @ X.T)).T + t
        thr = max(span / 2000, thr * 0.8)
    rot = math.degrees(math.atan2(Rm[1, 0], Rm[0, 0]))
    tol_list = [span / 1680, span / 840]   # A1横840mm なら 0.5mm と 1mm
    dRM, _ = cKDTree(M_pts).query(X)
    ss, sa = load(res_path, solid_only=True)
    dMR, _ = cKDTree(X).query(sample(ss, sa, step))  # 余計な線は実線だけで数える
    unit = span / 840  # A1 の図寸 mm に換算
    print(f"位置合わせ: 最後の回転 {rot:.3f}°、範囲 {span:.1f}")
    for tol in tol_list:
        miss = (dRM > tol).mean() * 100
        extra = (dMR > tol).mean() * 100
        print(f"許容 {tol/unit:.1f}mm: 取りこぼし {miss:5.2f}% / 余計な線 {extra:5.2f}%")
    ok = dMR[dMR < tol_list[0]]
    print(f"位置のずれ（平均）: {ok.mean()/unit:.3f} mm")
    print(f"線分 {len(ms):,} 本（うち破線類 {len(ms)-len(ss):,}）/ 円・円弧 {len(ma):,}（正解: 線分 {len(rs):,} / 円・円弧 {len(ra):,}）")
    g = gaps(ms, span / 840 * 0.8, span / 840 * 0.03)
    rspan = np.ptp(sample(rs, ra, 1e9), 0).max()
    gr = gaps(rs, rspan / 840 * 0.8, rspan / 840 * 0.03)
    print(f"端の未接続（0.8mm以内に線があるのに届いていない端）: {g:,} か所（正解: {gr:,} か所）")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
