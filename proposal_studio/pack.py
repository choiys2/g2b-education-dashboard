#!/usr/bin/env python3
"""쪽 채움(여백 제거): 절 안에서 블록을 이어 붙여 쪽을 꽉 채운다 — playbook §22.

  python -m proposal_studio.pack <proposal.json> <out.json> [--theme ed] [--min-fill 0.9]

왜: 쪽마다 주제 하나를 고정 높이 상자에 담으면 쪽 아래가 비고, '(이어서)' 쪽은 표 하나만 남는다.
사람이 쓴 제안서는 글이 쪽을 건너 흐른다(소제목이 쪽 중간에서 시작, 표는 행 단위로 다음 쪽 이어짐).

동작: ① 블록 높이를 실제로 잰다(measure.cjs) ② 절 단위로 위에서부터 채운다
  - 새 주제(원래 쪽)는 남은 자리가 충분하면 같은 쪽에 소제목('subhead' 블록)으로 이어서 시작
  - 표·불릿은 행/항목 단위로 쪽을 넘긴다(표 머리 반복, 제목에 '(계속)')
  - 머리 문장(tagbar·lead)은 다음 블록과, 요약 한 줄(summary·note)은 앞 블록과 붙여 둔다
③ 다시 그려 넘친 쪽이 있으면 그 절의 여유를 늘려 다시 채운다(최대 6회).
절 경계에서는 새 쪽을 시작한다(목차·조견표 쪽번호가 절 단위이므로).
"""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
KEEP_NEXT = {"tagbar", "lead", "headbar", "pill"}
KEEP_PREV = {"summary", "note", "cap"}
MIN_SECOND = 120  # px: 쪽 중간에서 새 주제를 시작하려면 첫 묶음 뒤에 이만큼은 더 들어가야 함


def _measure(doc, tid):
    from . import render
    html, _ = render.render_html(doc, "body", tid, measure=True)
    with tempfile.TemporaryDirectory() as td:
        hp = Path(td) / "m.html"
        hp.write_text(html, encoding="utf-8")
        r = subprocess.run(["node", str(HERE / "measure.cjs"), str(hp)], capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise SystemExit("측정 실패: " + (r.stderr or r.stdout)[-600:])
    return [m for m in json.loads(r.stdout.strip().splitlines()[-1]) if m["sid"] != "xref"]


def _groups(blocks, meas):
    """블록 → 묶음(함께 다닐 블록들). 각 항목 (block, 측정값)."""
    items = list(zip(blocks, meas["blks"]))
    groups, i = [], 0
    while i < len(items):
        g = [items[i]]
        while g[-1][0].get("type") in KEEP_NEXT and i + len(g) < len(items):
            g.append(items[i + len(g)])
        j = i + len(g)
        while j < len(items) and items[j][0].get("type") in KEEP_PREV:
            g.append(items[j])
            j += 1
        groups.append(g)
        i = j
    return groups


def _split_table(blk, m, room, gap):
    """표를 room(px) 안에 들어가는 만큼 앞/뒤로 나눈다. 못 나누면 None."""
    rows, rh = blk.get("rows") or [], m.get("rows") or []
    hd = 1 if blk.get("head") else 0
    if len(rows) < 4 or len(rh) != len(rows) + hd:
        return None
    over = m["h"] - sum(rh)
    head_h = rh[0] if hd else 0
    body = rh[hd:]
    used, k = over + head_h, 0
    while k < len(rows) and used + body[k] <= room:
        used += body[k]
        k += 1
    if k < 2 or len(rows) - k < 2:
        return None
    a, b = copy.deepcopy(blk), copy.deepcopy(blk)
    a["rows"], b["rows"] = rows[:k], rows[k:]
    a.pop("note", None)
    if b.get("title"):
        b["title"] = b["title"] + " (계속)"
    ma = {"h": over + head_h + sum(body[:k]), "rows": rh[:hd + k]}
    mb = {"h": over + head_h + sum(body[k:]), "rows": rh[:hd] + rh[hd + k:]}
    return (a, ma), (b, mb)


def _split_bullets(blk, m, room, gap):
    its, lh = blk.get("items") or [], m.get("lis") or []
    if len(its) < 4 or len(lh) != len(its):
        return None
    over = m["h"] - sum(lh)
    used, k = over, 0
    while k < len(its) and used + lh[k] <= room:
        used += lh[k]
        k += 1
    if k < 2 or len(its) - k < 2:
        return None
    a, b = copy.deepcopy(blk), copy.deepcopy(blk)
    a["items"], b["items"] = its[:k], its[k:]
    if b.get("title"):
        b["title"] = b["title"] + " (계속)"
    return (a, {"h": over + sum(lh[:k]), "lis": lh[:k]}), (b, {"h": over + sum(lh[k:]), "lis": lh[k:]})


MERGE_SECTION_ROOM = 0.38  # 앞 절 마지막 쪽이 이만큼 이상 비어 있으면 다음 절을 같은 쪽에서 시작


def pack_chapter(secs, cap, gap, margins):
    """secs: [(sec dict, [(page, meas)])] → (절별 새 쪽 목록, 절별 '앞 절 쪽 중간에서 시작' 표시)."""
    result = [[] for _ in secs]
    flags = [False] * len(secs)
    st = {"cur": None, "hs": [], "owner": 0, "cap": cap}

    def used():
        return sum(st["hs"]) + gap * max(0, len(st["hs"]) - 1)

    def room():
        return st["cap"] - used() - (gap if st["hs"] else 0)

    def open_page(pg, meas, cont=False):
        cur = {"heading": (pg.get("heading") or "") + (" (이어서)" if cont and pg.get("heading") else ""), "eval": pg.get("eval"), "icon": pg.get("icon"), "blocks": []}
        st["cur"], st["hs"] = cur, ([meas["ph"]] if pg.get("heading") else [])
        result[st["owner"]].append(cur)

    def put(blk, h):
        st["cur"]["blocks"].append(blk)
        st["hs"].append(h)

    for oi, (sec, topics) in enumerate(secs):
        st["owner"] = oi
        st["cap"] = cap - margins.get(sec.get("id"), 6)
        for ti, (pg, meas) in enumerate(topics):
            groups = _groups(pg.get("blocks", []), meas)
            g1 = (sum(m["h"] for _, m in groups[0]) + gap * (len(groups[0]) - 1)) if groups else 0
            g2 = min(m["h"] for _, m in groups[1]) if len(groups) > 1 else 0
            need = meas["ph"] + gap + g1 + ((gap + min(g2, MIN_SECOND)) if g2 else 0)
            if st["cur"] is None:
                open_page(pg, meas)
            elif ti == 0:  # 절의 첫 주제: 앞 절 쪽이 많이 비어 있을 때만 이어서 시작
                if pg.get("heading") and used() <= st["cap"] * (1 - MERGE_SECTION_ROOM) and room() >= need:
                    flags[oi] = True
                    put({"type": "subhead", "text": f"{sec.get('id')} {sec.get('title')} · {pg['heading']}", "eval": pg.get("eval"), "icon": pg.get("icon")}, meas["ph"])
                else:
                    open_page(pg, meas)
            else:
                if pg.get("heading") and room() >= need:
                    put({"type": "subhead", "text": pg["heading"], "eval": pg.get("eval"), "icon": pg.get("icon")}, meas["ph"])
                else:
                    open_page(pg, meas)
            for g in groups:
                queue = list(g)
                while queue:
                    blk, m = queue[0]
                    gh = sum(x[1]["h"] for x in queue) + gap * (len(queue) - 1)
                    if gh <= room():
                        for b2, m2 in queue:
                            put(b2, m2["h"])
                        break
                    # 머리 문장(tagbar 등)이 앞에 붙은 표·불릿도 나눈다: 머리는 이 쪽에 남기고 본체만 쪼갠다
                    li = 0
                    while li < len(queue) - 1 and queue[li][0].get("type") in KEEP_NEXT:
                        li += 1
                    lead_h = sum(x[1]["h"] for x in queue[:li]) + gap * li
                    tb, tm = queue[li]
                    sp = None
                    if tb.get("type") == "table":
                        sp = _split_table(tb, tm, room() - lead_h, gap)
                    elif tb.get("type") == "bullets":
                        sp = _split_bullets(tb, tm, room() - lead_h, gap)
                    if sp:
                        (a_, ma), (b_, mb) = sp
                        for x in queue[:li]:
                            put(x[0], x[1]["h"])
                        put(a_, ma["h"])
                        queue = [(b_, mb)] + queue[li + 1:]
                        open_page(pg, meas, cont=True)
                        continue
                    if st["cur"]["blocks"]:
                        open_page(pg, meas, cont=True)
                        continue
                    for b2, m2 in queue:  # 빈 쪽인데도 안 들어감: 그대로 둔다(넘침은 점검기가 알림)
                        put(b2, m2["h"])
                    break
    for pages in result:
        for p in pages:
            if not p.get("eval"):
                p.pop("eval", None)
            if not p.get("icon"):
                p.pop("icon", None)
    return result, flags


def pack(doc, tid, margins=None):
    meas = _measure(doc, tid)
    margins = margins or {}
    out = copy.deepcopy(doc)
    k = 0
    for ci, ch in enumerate(doc["chapters"]):
        secs = []
        for si, s in enumerate(ch["sections"]):
            n = len(s["pages"])
            secs.append((dict(s, id=s.get("id") or f"{ci + 1}.{si + 1}"), list(zip(s["pages"], meas[k:k + n]))))
            k += n
        cap, gap = secs[0][1][0][1]["cap"], secs[0][1][0][1]["gap"]
        res, flags = pack_chapter(secs, cap, gap, margins)
        for si, s in enumerate(out["chapters"][ci]["sections"]):
            s["pages"] = res[si]
            if flags[si]:
                s["start_on_prev"] = True
    return out


STRETCH_MAX = 0.40   # 남는 자리가 이 비율 이하인 쪽만 늘려서 채움(그 이상은 절 끝 쪽으로 둠)
RP_MAX = 9           # 표 칸 위·아래 여백을 한쪽 최대 이만큼(px) 늘림
GAP_MAX = 30         # 블록 사이 간격을 최대 이만큼(px) 늘림


def stretch(doc, tid):
    """쪽 아래 빈자리를 표 행 높이와 블록 간격에 나눠 채운다(쪽 구조는 그대로)."""
    meas = _measure(doc, tid)
    k = 0
    for c in doc["chapters"]:
        for s in c["sections"]:
            for p in s["pages"]:
                m = meas[k]
                k += 1
                left = m["cap"] - m["usedPx"] - 6
                if left <= 8 or left > m["cap"] * STRETCH_MAX:
                    continue
                rows = max(1, m["rowsN"])
                rp = min(RP_MAX, left / rows / 2 * 0.65)
                left -= rp * 2 * m["rowsN"]
                gaps = max(1, len(p["blocks"]))
                gp = max(0, min(GAP_MAX, left / gaps))
                p["fill"] = {"rp": round(rp, 1), "gap": round(gp, 1)}
    return doc


def run(doc, tid="ed", tries=6):
    """측정 → 채움 → 그려 보기 → 넘친 절은 여유를 늘려 다시."""
    from . import render
    margins = {}
    for t in range(tries):
        packed = pack(doc, tid, margins)
        html, pages = render.render_html(packed, "body", tid)
        with tempfile.TemporaryDirectory() as td:
            hp = Path(td) / "p.html"
            hp.write_text(html, encoding="utf-8")
            info = render.to_pdf(hp, Path(td) / "p.pdf")
        ov = info.get("overflow") or []
        if not ov:
            packed = stretch(packed, tid)
            html, pages = render.render_html(packed, "body", tid)
            with tempfile.TemporaryDirectory() as td:
                hp = Path(td) / "p.html"
                hp.write_text(html, encoding="utf-8")
                info = render.to_pdf(hp, Path(td) / "p.pdf")
            if info.get("overflow"):  # 늘리기로 넘치면 늘리기를 버리고 채움만 남긴다
                for c in packed["chapters"]:
                    for s in c["sections"]:
                        for p in s["pages"]:
                            p.pop("fill", None)
            return packed, info
        for e in ov:
            sid = e.get("sid")
            margins[sid] = margins.get(sid, 6) + e["px"] + 10
    return packed, info


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    opt = {k: v for k, v in zip(a[2::2], a[3::2])}
    d = json.loads(Path(a[0]).read_text(encoding="utf-8"))
    packed, info = run(d, opt.get("--theme") or d["meta"].get("theme") or "ed")
    Path(a[1]).write_text(json.dumps(packed, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"pages": info.get("pages"), "overflow": info.get("overflow"), "empty": info.get("empty")}, ensure_ascii=False))
