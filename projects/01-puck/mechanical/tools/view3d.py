"""Draw puck.glb from any side, no 3D program needed. Used by build_docs.py. Needs numpy and Pillow.

Model frame, mm: tip down (-y), front towards +z, wall at z = -11. CAD (x, y, z) is model (y, 6.5 - x, z - 6).
"""
import json
import struct

import numpy as np
from PIL import Image, ImageFilter

SS = 2                                                  # draw at twice the size, then shrink


def load(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j, blob = json.loads(b[20:20 + n]), b[28 + n:]

    def acc(i, vec):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        w = np.dtype(t).itemsize * vec
        st = v.get("byteStride", w)
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        raw = np.frombuffer(blob, np.uint8, st * (a["count"] - 1) + w, o)
        raw = np.lib.stride_tricks.as_strided(raw, (a["count"], w), (st, 1))
        return np.frombuffer(raw.copy().tobytes(), t).reshape(-1, vec)

    parts = {}
    for nd in j["nodes"]:
        if "mesh" not in nd:
            continue
        for p in j["meshes"][nd["mesh"]]["primitives"]:
            v = acc(p["attributes"]["POSITION"], 3) * np.array(nd.get("scale", [1, 1, 1])) + np.array(nd.get("translation", [0, 0, 0]))
            f = acc(p["indices"], 1).reshape(-1, 3).astype(int)
            c = j["materials"][p["material"]]["pbrMetallicRoughness"]["baseColorFactor"][:3]
            parts.setdefault(nd["name"], []).append((v, f, np.array(c) ** (1 / 2.2)))
    return parts


def volume(prims):
    return sum(abs(np.einsum("ij,ij->", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]]))) / 6 for v, f, _ in prims)


def turn(yaw, pitch, roll=0):
    """Camera: yaw 0 looks at the front, 180 at the back. Positive pitch looks from above, roll turns the picture."""
    y, p, r = np.radians([yaw, pitch, roll])
    Y = np.array([[np.cos(y), 0, -np.sin(y)], [0, 1, 0], [np.sin(y), 0, np.cos(y)]])
    P = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]])
    R = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]])
    return R @ P @ Y


class View:
    def __init__(self, items, cam, px=14, margin=2.0):
        """items: (name, prims, offset in mm, spin about z in degrees or 0, tint or None)"""
        self.M, self.px, geo = cam, px, []
        for name, prims, off, spin, tint in items:
            a = np.radians(spin)
            Z = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
            pivot = np.array([0, 6.5, 0])
            for v, f, c in prims:
                w = ((v - pivot) @ Z.T + pivot + np.array(off)) @ cam.T
                geo.append((w, f, np.array(tint) if tint is not None else c))
        allv = np.vstack([g[0] for g in geo])
        self.lo, self.hi = allv.min(0)[:2] - margin, allv.max(0)[:2] + margin
        s = px * SS
        W, H = (np.ceil((self.hi - self.lo) * s)).astype(int)
        z, idn = np.full((H, W), -1e9), np.full((H, W), -1)
        col, nrm = np.ones((H, W, 3)), np.zeros((H, W, 3))
        light = np.array([-.35, .55, .76])
        for k, (w, f, c) in enumerate(geo):
            P = np.column_stack([(w[:, 0] - self.lo[0]) * s, (self.hi[1] - w[:, 1]) * s, w[:, 2]])
            for t in f:
                a, b, d = P[t]
                den = (b[1] - d[1]) * (a[0] - d[0]) + (d[0] - b[0]) * (a[1] - d[1])
                if abs(den) < 1e-9:
                    continue
                x0, x1 = max(int(min(a[0], b[0], d[0])), 0), min(int(max(a[0], b[0], d[0])) + 2, W)
                y0, y1 = max(int(min(a[1], b[1], d[1])), 0), min(int(max(a[1], b[1], d[1])) + 2, H)
                X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
                u = ((b[1] - d[1]) * (X - d[0]) + (d[0] - b[0]) * (Y - d[1])) / den
                v = ((d[1] - a[1]) * (X - d[0]) + (a[0] - d[0]) * (Y - d[1])) / den
                q = 1 - u - v
                zz = u * a[2] + v * b[2] + q * d[2]
                hit = (u >= -1e-6) & (v >= -1e-6) & (q >= -1e-6) & (zz > z[y0:y1, x0:x1])
                if not hit.any():
                    continue
                n = np.cross(w[t[1]] - w[t[0]], w[t[2]] - w[t[0]])
                n = n / (np.linalg.norm(n) or 1)
                n = n if n[2] > 0 else -n
                z[y0:y1, x0:x1][hit] = zz[hit]
                idn[y0:y1, x0:x1][hit] = k
                nrm[y0:y1, x0:x1][hit] = n
                col[y0:y1, x0:x1][hit] = np.clip(c * (.62 + .42 * max(0, n @ light)), 0, 1)
        ink = np.zeros((H, W))
        for ax in (0, 1):
            dz = np.abs(np.diff(z, axis=ax)) > .45
            dn = (np.roll(nrm, -1, ax) * nrm).sum(2)
            dn = (dn[:-1] if ax == 0 else dn[:, :-1]) < .75
            di = np.diff(idn, axis=ax) != 0
            e = dz | (dn & (np.minimum(idn[1:] if ax == 0 else idn[:, 1:], idn[:-1] if ax == 0 else idn[:, :-1]) >= 0)) | (di & dz)
            (ink[:-1] if ax == 0 else ink[:, :-1])[e] = 1
        col = col * (1 - .72 * ink[..., None])
        im = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8))
        self.image = im.resize((W // SS, H // SS), Image.LANCZOS)
        self.size = (self.hi - self.lo)                 # mm across the picture

    def at(self, p):
        """Model point (mm) to a fraction of the picture: 0,0 bottom left."""
        q = (self.M @ np.array(p, float))[:2]
        return tuple((q - self.lo) / (self.hi - self.lo))
