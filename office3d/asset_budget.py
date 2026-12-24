#!/usr/bin/env python3
"""오피스 3D 에셋·번들 용량 점검(외부 연결·설치 없음, 표준 라이브러리만).

- office3d/assets/*.glb: 파일별 용량·삼각형·재질·내장 텍스처 수와 합계 점검
- static_data/office3d.bundle.js: 번들 용량 점검
- 에셋 폴더에 NOTICE.txt(출처·라이선스) 있는지 점검
상한은 환경변수로 조정: O3_GLB_MAX(바이트/파일) O3_GLB_TOTAL O3_TRI_MAX O3_BUNDLE_MAX O3_TEX_MAX
상한을 넘으면 종료 코드 1(푸시 점검 실패), 80% 넘으면 경고만.
사용: python3 office3d/asset_budget.py   (저장소 어디서든)
"""
import json, os, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
E = lambda k, d: int(os.environ.get(k, d))
GLB_MAX = E("O3_GLB_MAX", 400_000)        # 파일당(현재 최대 약 0.28MB)
GLB_TOTAL = E("O3_GLB_TOTAL", 2_000_000)   # 합계(현재 약 1.6MB)
TRI_MAX = E("O3_TRI_MAX", 5_000)           # 파일당 삼각형(현재 약 1.2천)
BUNDLE_MAX = E("O3_BUNDLE_MAX", 3_300_000)  # 번들(현재 약 2.9MB)
TEX_MAX = E("O3_TEX_MAX", 2)               # 파일당 내장 텍스처 수


def glb_info(p):
    b = p.read_bytes()
    if len(b) < 20 or b[:4] != b"glTF":
        return None
    ln, ty = struct.unpack("<II", b[12:20])
    if ty != 0x4E4F534A:
        return None
    j = json.loads(b[20:20 + ln].decode("utf-8"))
    acc = j.get("accessors", [])
    tris = 0
    for m in j.get("meshes", []):
        for pr in m.get("primitives", []):
            if pr.get("mode", 4) != 4:
                continue
            if "indices" in pr:
                tris += acc[pr["indices"]]["count"] // 3
            elif "POSITION" in pr.get("attributes", {}):
                tris += acc[pr["attributes"]["POSITION"]]["count"] // 3
    return {"size": len(b), "tris": tris, "mats": len(j.get("materials", [])),
            "imgs": len(j.get("images", [])), "anim": len(j.get("animations", []))}


def main():
    bad, warn = [], []
    ad = HERE / "assets"
    files = sorted(ad.glob("*.glb"))
    total = 0
    print(f"오피스 3D 에셋 점검: glb {len(files)}개")
    for f in files:
        try:
            i = glb_info(f)
        except Exception as e:  # noqa: BLE001
            bad.append(f"{f.name}: 읽기 실패({type(e).__name__})"); continue
        if not i:
            bad.append(f"{f.name}: glb 형식 아님"); continue
        total += i["size"]
        print(f"  {f.name[:44]:44} {i['size']/1e3:7.0f}KB 삼각형 {i['tris']:6} 재질 {i['mats']} 텍스처 {i['imgs']} 애니 {i['anim']}")
        if i["size"] > GLB_MAX: bad.append(f"{f.name}: 용량 {i['size']} > {GLB_MAX}")
        elif i["size"] > GLB_MAX * .8: warn.append(f"{f.name}: 용량 상한 80% 넘음")
        if i["tris"] > TRI_MAX: bad.append(f"{f.name}: 삼각형 {i['tris']} > {TRI_MAX}")
        elif i["tris"] > TRI_MAX * .8: warn.append(f"{f.name}: 삼각형 상한 80% 넘음")
        if i["imgs"] > TEX_MAX: bad.append(f"{f.name}: 내장 텍스처 {i['imgs']}장 > {TEX_MAX}")
    print(f"  합계 {total/1e6:.2f}MB (상한 {GLB_TOTAL/1e6:.2f}MB)")
    if total > GLB_TOTAL: bad.append(f"glb 합계 {total} > {GLB_TOTAL}")
    elif total > GLB_TOTAL * .8: warn.append("glb 합계 상한 80% 넘음")
    if files and not (ad / "NOTICE.txt").exists():
        bad.append("assets/NOTICE.txt 없음(출처·라이선스 기록 필요, CC0만)")
    bd = ROOT / "static_data" / "office3d.bundle.js"
    if bd.exists():
        n = bd.stat().st_size
        print(f"  번들 {n/1e6:.2f}MB (상한 {BUNDLE_MAX/1e6:.2f}MB)")
        if n > BUNDLE_MAX: bad.append(f"번들 {n} > {BUNDLE_MAX}")
        elif n > BUNDLE_MAX * .8: warn.append("번들 상한 80% 넘음")
    for w in warn: print("[경고]", w)
    for x in bad: print("[실패]", x)
    print("결과:", "통과" if not bad else f"실패 {len(bad)}건")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
