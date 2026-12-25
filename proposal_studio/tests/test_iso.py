"""입체 도식 200종 시험. 편집기를 띄우지 않고 글자 자리와 자료 규칙을 본다."""
import json
import re
import subprocess
import unittest
from html import unescape
from pathlib import Path

from proposal_studio.std import dio as D
from proposal_studio.std.figs import _tw
from proposal_studio.std.iso_types import GROUP, T, find, iso, plan

LONG = [("신청과 접수", "온라인 창구 하나로 받고 당일 안에 확인", "18%"), ("자격 확인", "제출 서류와 참여 조건을 차례로 검토", "24%"), ("반 편성", "지역과 경력을 고려해 강사를 배정", "30%"),
        ("수업 운영", "질문에 하루 안에 답하고 기록을 남김", "16%"), ("중간 점검", "설문 결과를 다음 차시에 바로 반영", "8%"), ("마무리", "결과를 정리해 학교에 돌려줌", "4%")]


def boxes(xml):
    """글자가 실제로 놓이는 네모들 (글, 왼쪽, 위, 오른쪽, 아래)"""
    o = []
    for v, st, x, y, w, h in re.findall(r'<mxCell id="n\d+" value="([^"]*)" style="([^"]*)"[^>]*><mxGeometry x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)"', xml):
        v = unescape(v)
        if not v.strip():
            continue
        x, y, w, h = map(float, (x, y, w, h)); fs = float(re.search(r"fontSize=([\d.]+)", st)[1]); L = v.split("\n"); tw = max(_tw(q, fs) for q in L); th = fs * 1.3 * len(L); cy = y + h / 2
        a = re.search(r"align=(\w+)", st); a = a[1] if a else "center"
        x0 = x if a == "left" else x + w - tw if a == "right" else x + (w - tw) / 2
        o.append((v, x0, cy - th / 2, x0 + tw, cy + th / 2))
    return o


def problems(k, items):
    xml, h = D.REG[re.search(r"DIO:(\w+)", iso(k, items))[1]]; b = boxes(xml); o = []
    for i, (v, x0, y0, x1, y1) in enumerate(b):
        if x0 < -1 or x1 > 717 or y0 < -2 or y1 > h + 3:
            o.append(f"{k}/{len(items)} 밖으로 나감: {v!r}")
        for v2, a0, b0, a1, b1 in b[:i]:
            ox, oy = min(x1, a1) - max(x0, a0), min(y1, b1) - max(y0, b0)
            if ox > 2.5 and oy > 3.5:
                o.append(f"{k}/{len(items)} 겹침: {v!r} · {v2!r}")
    return o


class Iso(unittest.TestCase):
    def test_two_hundred(self):
        """200종에서 시작해 제안서마다 더한다. 줄어들거나 이름이 겹치면 안 된다"""
        self.assertGreaterEqual(len(T), 205)
        self.assertTrue(all(sum(m["g"] == g for m in T.values()) >= 10 for g in GROUP))
        self.assertEqual(len({m["name"] for m in T.values()}), len(T))

    def test_text_never_overlaps(self):
        bad = []
        for k, m in T.items():
            for n in range(m["lo"], m["hi"] + 1):
                bad += problems(k, LONG[:n])
        self.assertEqual(bad, [])

    def test_rules_are_told(self):
        with self.assertRaisesRegex(ValueError, "항목"):
            iso("traffic", LONG)
        with self.assertRaisesRegex(ValueError, "숫자"):
            iso("pie3", [("가", ""), ("나", "")])

    def test_text_is_escaped(self):
        k = re.search(r"DIO:(\w+)", iso("stones", ["<script>", "a&b", "c"]))[1]
        self.assertNotIn("<script>", D.REG[k][0])

    def test_find_and_plan(self):
        self.assertIn("funnel3", find("모집 인원을 단계별로 걸러 선발"))
        self.assertIn("traffic", find("초록 노랑 빨강 판정 기준"))
        self.assertTrue(all(T[k]["lo"] <= 5 <= T[k]["hi"] for k in find("협력 구성", items=5)))
        self.assertEqual(plan("가 사업"), plan("가 사업"))
        self.assertGreater(len({str(plan(f"사업 {i}")) for i in range(20)}), 18)

    def test_value_heights_are_true(self):
        """값을 그리는 기둥은 0에서 시작하고 높이가 값에 비례한다"""
        from unittest import mock
        from proposal_studio.std import iso as I
        for k, fn, pick in (("cubebars", "box", lambda a: a[5] if a[3] == 46 else None), ("tubes", "cyl", lambda a: a[4] if a[3] == 30 else None), ("beakers", "lathe", lambda a: a[0][-1][1]), ("risingpie", "prism", lambda a: a[4])):
            got, real = [], getattr(I.Sc, fn)
            def spy(s, *a, **kw):
                v = pick(a)
                if v: got.append(v)
                return real(s, *a, **kw)
            with mock.patch.object(I.Sc, fn, spy):
                iso(k, [("가", "", "80%"), ("나", "", "40%"), ("다", "", "20%")])
            top = sorted(got)[-3:]
            self.assertAlmostEqual(top[2] / top[0], 4, places=2, msg=k); self.assertAlmostEqual(top[2] / top[1], 2, places=2, msg=k)

    def test_studio_matches(self):
        src = open("proposal_studio/artifact/app.html", encoding="utf-8").read(); fn = src[src.index("const isoWords"):src.index("function stdIsoView")]
        lst = [{k: m[k] for k in ("id", "name", "g", "kw", "lo", "hi")} for m in T.values()]; q = ["모집 인원을 단계별로 걸러 선발", "여러 기관이 힘을 모아 잇는다", "예산 배분"]
        js = f"const crypto=globalThis.crypto||require('crypto').webcrypto,STDISO={json.dumps({'groups': GROUP, 'list': lst}, ensure_ascii=False)};{fn};(async()=>console.log(JSON.stringify([{json.dumps(q, ensure_ascii=False)}.map(x=>isoFind(x,8,5)),await isoPlan('가상 연수 사업',4)])))()"
        out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out, [[find(x, 8, 5) for x in q], plan("가상 연수 사업", 4)])

    def test_every_sample_picture_exists(self):
        self.assertEqual({p.stem for p in Path("proposal_studio/assets/std/iso").glob("*.webp")}, set(T))


if __name__ == "__main__":
    unittest.main()
