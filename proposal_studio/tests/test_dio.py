"""draw.io 도식(std/dio.py)과 설명글·개조식 도우미 시험. 편집기를 띄우지 않고 글자만 본다."""
import json
import re
import subprocess
import unittest

from proposal_studio.std import dio as D, dio_samples as X, figs, kit


class Dio(unittest.TestCase):
    def test_every_style_has_sample_and_placeholder(self):
        self.assertEqual({s[0] for s in X.S}, set(D.__all__))
        for k, _, _, f in X.S:
            self.assertRegex(f(), r"^<!--DIO:[0-9a-f]{14}-->$", k)

    def test_text_is_escaped(self):
        k = re.search(r"DIO:(\w+)", D.venn(("<script>", ["a&b"]), ("나", ["c"]), ("같음", ["d"])))[1]
        self.assertNotIn("<script>", D.REG[k][0])

    def test_plan_is_stable_and_varies(self):
        self.assertEqual(D.plan("가 사업"), D.plan("가 사업"))
        self.assertGreater(len({json.dumps(D.plan(f"사업 {i}"), ensure_ascii=False) for i in range(20)}), 15)
        self.assertTrue(all(sorted(v) == sorted(D.REL[r]) for r, v in D.plan("나 사업")[1].items()))
        self.assertTrue(all(v[0] in D.__all__ for v in D.plan("다 사업")[1].values()))

    def test_plan_matches_studio(self):
        src = open("proposal_studio/artifact/app.html", encoding="utf-8").read()
        fn = src[src.index("async function dioPlan"):src.index("const dioName")]
        js = f"const crypto=globalThis.crypto||require('crypto').webcrypto,STDDIO={{rel:{json.dumps(D.REL, ensure_ascii=False)},list:{json.dumps([{'id': k} for k in D.__all__])}}};{fn};dioPlan('가상 연수 사업').then(r=>console.log(JSON.stringify([r.key,Object.fromEntries(r.rel)])))"
        out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out, list(D.plan("가상 연수 사업")))

    def test_meaning_colors_survive_theme(self):
        from proposal_studio.std import theme as T
        svg = D.clean('<svg><rect x="0" y="0" width="716" height="50" fill="none"/><path fill="#5aa83a"/><path fill="#d9534f"/></svg>', "k", 50)
        self.assertIn("rgb(90,168,58)", T.recolor(svg, "lt_sky"))

    def test_gj(self):
        self.assertEqual(kit.gj("결과를 보고합니다."), "결과를 보고함.")
        self.assertEqual(kit.gj("표를 만듭니다. 이유를 묻습니다."), "표를 만듦. 이유를 물음.")
        self.assertEqual(kit.gj('"확인했습니다"라고 답합니다'), '"확인했습니다"라고 답함')

    def test_repeat_counter(self):
        n = figs.USED.get("chev", 0)
        kit.chev([("가", ["1"]), ("나", ["2"])])
        self.assertEqual(figs.USED["chev"], n + 1)


if __name__ == "__main__":
    unittest.main()
