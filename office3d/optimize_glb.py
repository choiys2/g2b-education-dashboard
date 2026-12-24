#!/usr/bin/env python3
"""
오피스 3D 캐릭터(glb) 가볍게 하기 — 눈에 보이는 품질은 그대로.
  assets_src/*.glb (원본, CC0) → assets/*.glb (최적화본)
  1) 쓰지 않는 애니메이션 제거(앱은 sentar·andar·acenar·parado 만 쓴다)
  2) 텍스처 PNG → 무손실 WebP (픽셀이 원본과 완전히 같음을 검증)
  3) 스킨 가중치 float32 → 정규화 8비트(합 = 255 로 보정, 최대 오차 1/255)
  4) 쓰지 않는 버퍼 정리·재배치
외부 연결 없음. 필요: Pillow(WebP 지원). 없으면 assets/ 를 그대로 둔다.
사용: python3 office3d/optimize_glb.py
"""
import io
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).parent
SRC, DST = HERE / "assets_src", HERE / "assets"
KEEP = {"sentar", "andar", "acenar", "parado"}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
CSIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}


def read_glb(p):
    b = p.read_bytes()
    assert b[:4] == b"glTF", "glb 아님"
    jl, jt = struct.unpack("<II", b[12:20])
    assert jt == 0x4E4F534A
    j = json.loads(b[20:20 + jl])
    bl, bt = struct.unpack("<II", b[20 + jl:28 + jl])
    assert bt == 0x004E4942
    return j, b[28 + jl:28 + jl + bl]


def write_glb(p, j, binb):
    js = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    js += b" " * (-len(js) % 4)
    binb += b"\x00" * (-len(binb) % 4)
    total = 12 + 8 + len(js) + 8 + len(binb)
    p.write_bytes(b"glTF" + struct.pack("<II", 2, total) + struct.pack("<II", len(js), 0x4E4F534A) + js
                  + struct.pack("<II", len(binb), 0x004E4942) + binb)


def acc_bytes(j, bn, ai):
    a = j["accessors"][ai]
    v = j["bufferViews"][a["bufferView"]]
    n = a["count"] * NCOMP[a["type"]] * CSIZE[a["componentType"]]
    assert not v.get("byteStride") or v["byteStride"] == NCOMP[a["type"]] * CSIZE[a["componentType"]], "인터리브 버퍼는 지원 안 함"
    o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    return bn[o:o + n]


def quant_weights(raw, count):
    out = bytearray()
    worst = 0.0
    fl = struct.unpack("<%df" % (count * 4), raw)
    for i in range(count):
        w = fl[i * 4:i * 4 + 4]
        s = sum(w) or 1.0
        w = [x / s for x in w]
        q = [round(x * 255) for x in w]
        d = 255 - sum(q)
        k = max(range(4), key=lambda t: w[t])
        q[k] += d
        for t in range(4):
            worst = max(worst, abs(q[t] / 255 - w[t]))
        out += bytes(q)
    return bytes(out), worst


def optimize(src, dst):
    from PIL import Image
    import numpy as np
    j, bn = read_glb(src)
    j["animations"] = [a for a in j.get("animations", []) if a.get("name") in KEEP]
    used = []
    def use(i):
        if i not in used:
            used.append(i)
    for m in j["meshes"]:
        for p in m["primitives"]:
            for i in p["attributes"].values():
                use(i)
            if "indices" in p:
                use(p["indices"])
    for s in j.get("skins", []):
        if "inverseBindMatrices" in s:
            use(s["inverseBindMatrices"])
    for an in j["animations"]:
        for s in an["samplers"]:
            use(s["input"])
            use(s["output"])
    weights = {p["attributes"]["WEIGHTS_0"] for m in j["meshes"] for p in m["primitives"] if "WEIGHTS_0" in p["attributes"]}
    old_acc, old_bv = j["accessors"], j["bufferViews"]
    newbin, new_bv, new_acc, remap, worst = bytearray(), [], [], {}, 0.0
    for oi in used:
        a = dict(old_acc[oi])
        data = acc_bytes(j, bn, oi)
        if oi in weights and a["componentType"] == 5126:
            data, w = quant_weights(data, a["count"])
            worst = max(worst, w)
            a["componentType"], a["normalized"] = 5121, True
            a.pop("min", None)
            a.pop("max", None)
        newbin += b"\x00" * (-len(newbin) % 4)
        bv = {"buffer": 0, "byteOffset": len(newbin), "byteLength": len(data)}
        tgt = old_bv[old_acc[oi]["bufferView"]].get("target")
        if tgt:
            bv["target"] = tgt
        newbin += data
        a["bufferView"] = len(new_bv)
        a.pop("byteOffset", None)
        new_bv.append(bv)
        remap[oi] = len(new_acc)
        new_acc.append(a)
    # 텍스처: PNG → 무손실 WebP(픽셀 동일 검증)
    saved_tex = 0
    for im in j.get("images", []):
        v = old_bv[im["bufferView"]]
        png = bn[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]
        img = Image.open(io.BytesIO(png)).convert("RGBA" if Image.open(io.BytesIO(png)).mode in ("RGBA", "LA", "P") and "transparency" in Image.open(io.BytesIO(png)).info else "RGB")
        o = io.BytesIO()
        img.save(o, format="WEBP", lossless=True, quality=100, method=6)
        wb = o.getvalue()
        back = Image.open(io.BytesIO(wb)).convert(img.mode)
        assert np.array_equal(np.asarray(img), np.asarray(back)), "WebP 가 원본과 다름"
        if len(wb) < len(png):
            newbin += b"\x00" * (-len(newbin) % 4)
            new_bv.append({"buffer": 0, "byteOffset": len(newbin), "byteLength": len(wb)})
            newbin += wb
            im["mimeType"] = "image/webp"
            saved_tex += len(png) - len(wb)
        else:  # 더 작지 않으면 원본 유지
            newbin += b"\x00" * (-len(newbin) % 4)
            new_bv.append({"buffer": 0, "byteOffset": len(newbin), "byteLength": len(png)})
            newbin += png
        im["bufferView"] = len(new_bv) - 1
    for m in j["meshes"]:
        for p in m["primitives"]:
            p["attributes"] = {k: remap[i] for k, i in p["attributes"].items()}
            if "indices" in p:
                p["indices"] = remap[p["indices"]]
    for s in j.get("skins", []):
        if "inverseBindMatrices" in s:
            s["inverseBindMatrices"] = remap[s["inverseBindMatrices"]]
    for an in j["animations"]:
        for s in an["samplers"]:
            s["input"], s["output"] = remap[s["input"]], remap[s["output"]]
    j["accessors"], j["bufferViews"] = new_acc, new_bv
    j["buffers"] = [{"byteLength": len(newbin)}]
    write_glb(dst, j, bytes(newbin))
    return src.stat().st_size, dst.stat().st_size, worst, saved_tex


def main():
    try:
        import PIL.features
        assert PIL.features.check("webp")
    except Exception:
        print("Pillow(WebP) 없음 — assets/ 를 그대로 둡니다.")
        return 0
    DST.mkdir(exist_ok=True)
    tot0 = tot1 = 0
    for f in sorted(SRC.glob("*.glb")):
        a, b, w, t = optimize(f, DST / f.name)
        tot0 += a
        tot1 += b
        print(f"  {f.name[:44]:44s} {a // 1024:4d}KB → {b // 1024:4d}KB (가중치 최대 오차 {w:.4f})")
    print(f"합계 {tot0 / 1048576:.2f}MB → {tot1 / 1048576:.2f}MB ({100 - tot1 * 100 // tot0}% 감소)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
