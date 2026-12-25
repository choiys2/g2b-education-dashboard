"""그림 구조 먼저 잡기: 확정 전에는 제안서를 만들지 못한다."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from proposal_studio.std import fig_plan as F
from proposal_studio.std.iso_types import GROUP, T

ROWS = ["1-1 | 5 | 사업 추진 배경과 필요성", "3-1 | 15 | 강사 모집, 심사, 위촉 | 4", "4-4 | 3 | 개인정보 보관과 파기 | 5", "5-1 | 5 | 월별 추진 일정", "5-3 | 2 | 사업 종료 뒤 인수인계 | 4"]


class FigPlan(unittest.TestCase):
    def test_words_cover_every_group(self):
        self.assertEqual(set(F.W), set(GROUP))

    def test_relation_is_right(self):
        d = F.draft("가상 사업", ROWS)
        self.assertEqual([p["rel"] for p in d["pages"]], ["문제와 해결", "거르기와 모으기", "안전과 위험 대비", "긴 여정과 일정", "연결과 협력"])
        self.assertEqual(d["pages"][2]["fig"], "datalife")
        self.assertEqual(len({p["fig"] for p in d["pages"]}), 5)

    def test_projects_differ(self):
        self.assertGreater(len({tuple(p["fig"] for p in F.draft(f"사업 {i}", ROWS)["pages"]) for i in range(6)}), 3)

    def test_no_forced_picture(self):
        p = F.draft("가", ["6-1 | 0 | 회사 일반 현황"])["pages"][0]
        self.assertEqual((p["fig"], p["form"]), ("", ""))
        self.assertTrue(any("새로 그립니다" in x for x in F.check(dict(name="가", pages=[p], new=[]))[0]))

    def test_new_figure_is_required_and_used(self):
        d = F.draft("가상 사업", ROWS)
        self.assertTrue(any("새로 더할" in x for x in F.check(d)[0]))
        d["new"] = [{"id": "없는그림"}]
        self.assertTrue(any("아직 그리지" in x for x in F.check(d)[0]))
        d["new"] = [{"id": "datalife"}]
        self.assertEqual(F.check(d)[0], [])

    def test_gate(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaisesRegex(SystemExit, "먼저 잡으세요"):
                F.gate(t, "가상 사업")
            d = F.draft("가상 사업", ROWS); d["new"] = [{"id": "datalife"}]; f = Path(t) / "figs.json"
            f.write_text(json.dumps(d))
            with self.assertRaisesRegex(SystemExit, "확정"):
                F.gate(t, "가상 사업")
            d["ok"] = True; f.write_text(json.dumps(d))
            self.assertEqual(len(F.gate(t, "가상 사업")), 5)
            with self.assertRaisesRegex(SystemExit, "다른 사업"):
                F.gate(t, "다른 이름")

    def test_studio_table_is_accepted(self):
        d = F.draft("가", ["1.1 | 5 | 일정 | 굽은 도로와 표지(road3)", "1.2 | 5 | 예산 | 표"])
        self.assertEqual([(p["form"], p["fig"]) for p in d["pages"]], [("도식", "road3"), ("표", "")])

    def test_studio_matches(self):
        src = Path("proposal_studio/artifact/app.html").read_text(encoding="utf-8")
        fn = src[src.index("const isoWords"):src.index("function isoFind")] + src[src.index("function figGroups"):src.index("async function learnFigs")]
        lst = [{k: m[k] for k in ("id", "name", "g", "kw", "lo", "hi", "v")} for m in T.values()]
        iso = json.dumps({"groups": GROUP, "words": F.W, "light": sorted(F.LIGHT), "list": lst}, ensure_ascii=False)
        q = [r.split("|")[2].strip() for r in ROWS]
        js = f"const crypto=globalThis.crypto||require('crypto').webcrypto,STDISO={iso};{fn};(async()=>{{const o=[];for(const x of {json.dumps(q, ensure_ascii=False)})o.push(await figMatch(x,4,0,['road3'],'가상 사업'));console.log(JSON.stringify(o))}})()"
        out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out, [F.match(x, 4, 0, ["road3"], "가상 사업") for x in q])


if __name__ == "__main__":
    unittest.main()
