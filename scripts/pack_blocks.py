#!/usr/bin/env python3
"""Re-encode detail terrain blocks (t2_*, t5_*, t30_* in fixed/) losslessly into a smaller form.

  python3 scripts/pack_blocks.py [fixed/t5_arl_*.json ...]   (no arguments: every block still in the old form)

Old form: elev_dm_b64 = base64(gzip(uint16 elevations in decimetres)).
New form: elev_d2_b64 = base64(gzip(low bytes, then high bytes, of the zig-zagged 2-D differences)), with e0 the
first cell's value. Neighbouring heights are close, so the differences are small numbers that compress about 2.5
times better. The page adds them back up (cumulative sums down and across) to the exact same decimetres.
"""
import base64, glob, gzip, json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def encode(a):
    a = a.astype(np.int32)
    d = np.zeros_like(a)
    d[0, 1:] = np.diff(a[0])
    d[1:, 0] = np.diff(a[:, 0])
    d[1:, 1:] = a[1:, 1:] - a[1:, :-1] - a[:-1, 1:] + a[:-1, :-1]
    if np.abs(d).max() >= 32768:
        return None
    z = ((d << 1) ^ (d >> 31)).astype(np.uint32)
    return gzip.compress((z & 255).astype("u1").tobytes() + (z >> 8).astype("u1").tobytes(), 9, mtime=0)


def decode(blob, shape, e0):
    raw = gzip.decompress(blob)
    n = shape[0] * shape[1]
    z = np.frombuffer(raw[:n], "u1").astype(np.int32) | (np.frombuffer(raw[n:], "u1").astype(np.int32) << 8)
    d = ((z >> 1) ^ -(z & 1)).reshape(shape)
    d[0, 0] = e0
    return d.cumsum(0).cumsum(1)


def main():
    paths = sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, "fixed", "t*_*_*_*.json")))
    before = after = done = kept = 0
    for p in paths:
        rows = json.load(open(p, encoding="utf-8"))
        r = rows[0]
        if "elev_dm_b64" not in r:
            continue
        shape = (r["height"] + 2 * r["margin"], r["width"] + 2 * r["margin"])
        a = np.frombuffer(gzip.decompress(base64.b64decode(r["elev_dm_b64"])), "<u2").reshape(shape)
        blob = encode(a)
        if blob is None or not np.array_equal(decode(blob, shape, int(a[0, 0])), a):
            kept += 1  # a jump too big for 16 bits (a hole in the model): leave this block as it was
            continue
        before += os.path.getsize(p)
        del r["elev_dm_b64"]
        r.update(enc="d2", e0=int(a[0, 0]), elev_d2_b64=base64.b64encode(blob).decode())
        json.dump(rows, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        after += os.path.getsize(p)
        done += 1
    print(f"{done} blocks re-encoded, {kept} left as they were: {before / 1e6:.0f} MB -> {after / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
