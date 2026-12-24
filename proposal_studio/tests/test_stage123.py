"""제안서 스튜디오 1~3단계 자체 시험 — python -m unittest proposal_studio.tests.test_stage123 -v
(렌더링 없이 순수 파이썬으로 도는 점검만. 전체 PDF 생성 시험은 e2e_flow.cjs·studio make 로 따로)"""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from proposal_studio import diagram_hint, image_prompt, incremental, qa

HERE = Path(__file__).resolve().parent.parent
DOC = json.loads((HERE / "example.json").read_text(encoding="utf-8"))
SPEC = {"toc": [], "must": [], "eval": [{"item": "과업이해도", "points": 10, "sections": ["1.1"]},
                                         {"item": "프로그램 개발", "points": 20, "sections": ["2.1"]}]}


def issues(doc, spec=SPEC, plan=None, cats=("논리", "도식")):
    q = qa.check(doc, spec, None, plan)
    return [i for i in q["issues"] if i["cat"] in cats]


class Logic(unittest.TestCase):
    def test_missing_win_theme_is_high(self):
        r = issues(DOC, plan={"win_themes": [{"title": "드론 안전관제 시스템"}]})
        self.assertTrue(any(i["sev"] == "H" and "승부 메시지" in i["msg"] for i in r))

    def test_present_win_theme_passes(self):
        r = issues(DOC, plan={"win_themes": [{"title": "데이터 기반 우선 배정"}]})
        self.assertFalse(any("승부 메시지" in i["msg"] and i["sev"] == "H" for i in r))

    def test_unanswered_eval_item_is_high(self):
        spec = copy.deepcopy(SPEC)
        spec["eval"].append({"item": "사업관리", "points": 15, "sections": ["9.9"]})
        r = issues(DOC, spec)
        self.assertTrue(any(i["sev"] == "H" and "사업관리" in i["msg"] for i in r))

    def test_claim_without_evidence_flagged(self):
        d = copy.deepcopy(DOC)
        d["chapters"][0]["sections"][0]["pages"] = [{"heading": "주장만", "blocks": [{"type": "lead", "text": "우리가 최고입니다"}, {"type": "bullets", "items": ["좋음", "훌륭함"]}]}]
        r = issues(d)
        self.assertTrue(any("근거" in i["msg"] for i in r))

    def test_no_plan_no_crash(self):
        self.assertIsInstance(issues(DOC, plan=None), list)

    def test_broken_plan_does_not_break_qa(self):
        q = qa.check(DOC, SPEC, None, {"win_themes": "문자열이어도 죽지 않아야 함"})
        self.assertIn("score", q)


class Diagram(unittest.TestCase):
    def page(self, items, heading="x"):
        return {"heading": heading, "blocks": [{"type": "bullets", "items": items}]}

    def test_cycle(self):
        k = diagram_hint.suggest(self.page(["PDCA 기반 환류 체계로 운영", "결과를 다음 차시 개선에 반영하는 선순환 구조"]))
        self.assertEqual(k[0], "cycle")

    def test_roadmap(self):
        k = diagram_hint.suggest(self.page(["3월 착수 및 강사 모집을 진행", "6월 1차 운영 후 9월 종료 및 성과 공유"]))
        self.assertEqual(k[0], "roadmap")

    def test_too_short_no_hint(self):
        self.assertIsNone(diagram_hint.suggest(self.page(["짧음", "짧음"])))

    def test_pages_with_evidence_skipped(self):
        d = copy.deepcopy(DOC)
        self.assertEqual([x for x in diagram_hint.suggest_doc(d, {"table", "kpis", "process", "gantt", "org", "images", "lesson", "cards"})
                          if x[2] == "cycle"], [])


class Image(unittest.TestCase):
    def test_build_passes_lint(self):
        p = image_prompt.build("학생들이 도서관에서 책을 읽는 장면", "vivasam", "cover")
        self.assertEqual(image_prompt.lint(p), [])
        self.assertIn("2:1", p)
        self.assertIn("#1E2F86", p)

    def test_lint_catches_risks(self):
        bad = image_prompt.lint("photorealistic photo of the president with company logo")
        self.assertGreaterEqual(len(bad), 3)

    def test_unknown_theme_falls_back(self):
        self.assertIn("palette", image_prompt.build("scene", "없는테마"))

    def test_file_check_low_res(self):
        try:
            from PIL import Image as I
        except ImportError:
            self.skipTest("Pillow 없음")
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "a.png"
            I.new("RGB", (400, 400)).save(f)
            self.assertGreaterEqual(len(image_prompt.check_file(f, "cover")), 2)


class Incremental(unittest.TestCase):
    def test_only_changed_sections_listed(self):
        with tempfile.TemporaryDirectory() as t:
            c = Path(t) / "s.json"
            d = copy.deepcopy(DOC)
            self.assertEqual(len(incremental.changed(d, c)[0]), 2)  # 처음엔 전부
            incremental.mark(d, c)
            self.assertEqual(incremental.changed(d, c)[0], [])
            d["chapters"][1]["sections"][0]["pages"][0]["heading"] = "바뀜"
            self.assertEqual(len(incremental.changed(d, c)[0]), 1)

    def test_review_list_is_compact(self):
        with tempfile.TemporaryDirectory() as t:
            q = {"issues": [{"sev": "H", "cat": "a", "msg": "x" * 300, "where": "1.1"}, {"sev": "L", "cat": "b", "msg": "y", "where": "1.1"}]}
            r = incremental.review_list(DOC, q, Path(t) / "s.json")
            self.assertEqual(len(r["issues"]), 1)           # 낮음 제외
            self.assertLess(len(r["issues"][0]), 150)       # 메시지 압축



class PageQuality(unittest.TestCase):
    def _doc(self, heading, blocks, n=1):
        return {"chapters": [{"title": "Ⅰ", "sections": [{"id": "1.1", "title": "t", "pages": [{"heading": heading, "blocks": blocks}] * n}]}]}

    def test_label_heading_without_claim(self):
        r = issues(self._doc("추진 전략", [{"type": "bullets", "items": ["가"]}]), cats=("쪽 품질",))
        self.assertTrue(any("꼬리표" in i["msg"] for i in r))

    def test_label_heading_with_claim_ok(self):
        r = issues(self._doc("추진 전략", [{"type": "lead", "text": "160회 운영"}]), cats=("쪽 품질",))
        self.assertFalse(any("꼬리표" in i["msg"] for i in r))

    def test_long_prose_and_thanks_page(self):
        long = "가나다라마바사 " * 220
        r = issues(self._doc("마무리", [{"type": "lead", "text": long + " 감사합니다"}]), cats=("쪽 품질",))
        msgs = " ".join(i["msg"] for i in r)
        self.assertIn("서술이", msgs)
        self.assertIn("감사합니다", msgs)

    def test_vague_adjectives(self):
        r = issues(self._doc("운영", [{"type": "bullets", "items": ["다양한 체계적인 효율적인 최적의 방식"]}]), cats=("쪽 품질",))
        self.assertTrue(any("수식어" in i["msg"] for i in r))


class Discovery(unittest.TestCase):
    def test_make_and_check(self):
        from proposal_studio import discovery
        md = discovery.make({"title": "독서 특강", "eval": [{"item": "프로그램", "points": 20}], "must": [{"text": "16개 시·도"}]})
        self.assertIn("scamper", md)
        self.assertIn("프로그램 (20점)", md)
        r = discovery.check(md)
        self.assertTrue(any(s == "H" for s, _ in r))  # 빈 시트는 높음
        filled = md.replace("| 1-1 |  |  |  |", "| 1-1 | 소방 훈련 | 반복 숙달 | 현장 차이 |")
        filled = filled.replace("|  |  |  |  |  |", "| 소방 훈련 | 프로그램 | 4년 실적 | 지역 강사망 | ○ |", 1)
        r2 = discovery.check(filled)
        self.assertFalse(any("후보가 하나도" in m or "선정(○)된 후보가 없음" in m for _, m in r2))



class BoardLint(unittest.TestCase):
    def _doc(self, board):
        return {"chapters": [{"title": "Ⅰ", "sections": [{"id": "1.1", "title": "t", "pages": [{"heading": "h", "blocks": [board]}]}]}]}

    def _msgs(self, board):
        return " | ".join(i["msg"] for i in issues(self._doc(board), cats=("도식",)))

    def test_good_board_clean(self):
        b = {"type": "board", "title": "200개교를 어떻게 만나는가", "result": "결론 한 줄",
             "rows": [{"label": "현안", "cells": [{"h": "A", "t": "내용", "hi": True}, {"h": "B", "t": "내용"}]}]}
        self.assertEqual(self._msgs(b), "")

    def test_generic_title_no_result_too_many_hi(self):
        rows = [{"label": "행", "cells": [{"h": "A", "t": "x", "hi": True}] * 4}]
        m = self._msgs({"type": "board", "title": "체계도", "rows": rows})
        self.assertIn("꼬리표", m)
        self.assertIn("결론 띠", m)
        self.assertIn("강조 칸", m)

    def test_long_cell_and_too_many_rows(self):
        rows = [{"label": "행" * 15, "cells": [{"h": "A", "t": "가" * 100}]}] * 6
        m = self._msgs({"type": "board", "title": "제목입니다", "result": "r", "rows": rows})
        self.assertIn("90자", m)
        self.assertIn("5행", m)
        self.assertIn("14자", m)

    def test_board_in_columns_found(self):
        d = self._doc({"type": "columns", "cols": [[{"type": "board", "rows": [{"label": "a", "cells": [{"h": "A", "t": "x"}]}]}], []]})
        self.assertTrue(any("제목이 없거나" in i["msg"] for i in issues(d, cats=("도식",))))


if __name__ == "__main__":
    unittest.main()


class WinCheckTest(unittest.TestCase):
    """승부 메시지·근거 없는 주장 점검(playbook §18-4·§19)"""

    def _run(self, head, body=""):
        from proposal_studio import win_check
        doc = {"chapters": [{"sections": [{"id": "3.1", "pages": [{"heading": "연수 설계", "blocks": [
            {"type": "tagbar", "tag": "x", "text": head}, {"type": "p", "text": body}]}]}]}]}
        out = []
        win_check.run(doc, lambda sev, cat, msg, where="": out.append((sev, cat)))
        return out

    def test_company_centered_without_number_flagged(self):
        r = self._run("당사는 최고의 연수를 제공합니다")
        self.assertIn(("M", "승부 메시지"), r)

    def test_benefit_first_with_number_passes(self):
        self.assertEqual(self._run("교사 1,000명이 문항 1세트를 들고 학교로 돌아감", "2026년 실적 4건"), [])

    def test_boast_without_proof_flagged(self):
        self.assertIn(("M", "근거 없는 주장"), self._run("교사 1,000명이 돌아감", "풍부한 경험과 전문성을 갖추었습니다"))

    def test_questions_for_item(self):
        from proposal_studio import win_check
        self.assertTrue(win_check.questions_for("성과평가·사후관리"))
        self.assertNotIn("사고·유출이 나면 누가 어떻게 움직이나", win_check.questions_for("성과평가·사후관리"))

    def test_tables_without_explanation_flagged(self):
        from proposal_studio import win_check
        doc = {"chapters": [{"sections": [{"id": "3.1", "pages": [{"heading": "일정표", "blocks": [
            {"type": "tagbar", "tag": "x", "text": "12월 비대면 1,000명"}, {"type": "table"}, {"type": "roadmap"}]}]}]}]}
        out = []
        win_check.run(doc, lambda sev, cat, msg, where="": out.append(cat))
        self.assertIn("표 해설", out)

    def test_structure_checks(self):
        from proposal_studio import win_check
        doc = {"chapters": [{"sections": [{"id": "2.1", "pages": [{"heading": "x", "blocks": [{"type": "bullets", "items": ["이수율 95%"]}]}]}]}]}
        out = []
        win_check.structure(doc, lambda sev, cat, msg, where="": out.append(cat))
        for c in ("단계별 위험", "변화표", "강좌 상세", "이수 대책 근거", "추가 제안"):
            self.assertIn(c, out)
        ok = {"chapters": [{"sections": [{"id": "2.1", "pages": [
            {"heading": "추가 제안", "blocks": [
                {"type": "table", "head": ["단계", "성공 조건", "위험"], "rows": []},
                {"type": "table", "head": ["구분", "이전", "이번"], "rows": []},
                {"type": "table", "head": ["강좌", "핵심질문", "연수방법"], "rows": [["a", "q", "강의 30%"]]},
                {"type": "table", "head": ["사유", "대책"], "rows": []}]}]}]}]}
        out2 = []
        win_check.structure(ok, lambda sev, cat, msg, where="": out2.append(cat))
        self.assertEqual(out2, [])


class PackTest(unittest.TestCase):
    def _topic(self, heading, specs):
        blocks, ms = [], []
        for t, h, extra in specs:
            b = {"type": t}
            m = {"h": h}
            if t == "table":
                n = extra
                b.update(head=["a", "b"], rows=[[str(i), "x"] for i in range(n)], title="표")
                m["rows"] = [30] + [40] * n
                m["h"] = 20 + 30 + 40 * n
            blocks.append(b)
            ms.append(m)
        return {"heading": heading, "blocks": blocks}, {"ph": 30, "cap": 1000, "gap": 10, "blks": ms}

    def test_merge_split_and_section_flow(self):
        from proposal_studio import pack
        t1 = self._topic("가", [("tagbar", 40, 0), ("table", 0, 30), ("summary", 30, 0)])   # 큰 표: 다음 쪽으로 이어져야 함
        t2 = self._topic("나", [("tagbar", 40, 0), ("bullets", 200, 0)])
        res, flags = pack.pack_chapter([({"id": "1.1", "title": "A"}, [t1, t2]), ({"id": "1.2", "title": "B"}, [self._topic("다", [("tagbar", 40, 0), ("bullets", 150, 0)])])], 1000, 10, {})
        pages = [p for r in res for p in r]
        self.assertTrue(any("이어서" in p["heading"] for p in pages))          # 표가 쪽을 넘어 이어짐
        self.assertTrue(any(b["type"] == "subhead" for p in pages for b in p["blocks"]))  # 새 주제가 쪽 중간에서 시작
        split_tables = [b for p in pages for b in p["blocks"] if b["type"] == "table"]
        self.assertEqual(sum(len(b["rows"]) for b in split_tables), 30)         # 행 손실 없음
        self.assertTrue(any("(계속)" in (b.get("title") or "") for b in split_tables))


class HumanGapTest(unittest.TestCase):
    def test_flags_ai_like_text(self):
        from proposal_studio import human_gap
        pg = {"heading": "x", "blocks": [{"type": "tagbar", "text": "세 가지가 이유다"}, {"type": "bullets", "title": "이렇게 한 이유", "items": ["가"]}, {"type": "summary", "text": "요약"}]}
        doc = {"chapters": [{"sections": [{"pages": [pg] * 3}]}]}
        out = []
        human_gap.run(doc, lambda sev, cat, msg, where="": out.append(msg))
        self.assertTrue(any("배너" in m for m in out) and any("메타 소제목" in m for m in out))


class HumanizeTest(unittest.TestCase):
    def test_gaejosik_and_banner(self):
        from proposal_studio import humanize
        self.assertEqual(humanize.gaejosik("개별 안내한다."), "개별 안내함.")
        self.assertEqual(humanize.gaejosik("권한이 있습니다."), "권한이 있음.")
        self.assertEqual(humanize.gaejosik("점검표를 씁니다."), "점검표를 씀.")
        doc = {"chapters": [{"sections": [{"id": "1.1", "pages": [
            {"heading": "a", "blocks": [{"type": "tagbar", "tag": "x", "text": "t"}, {"type": "bullets", "title": "표를 읽는 법", "items": [{"text": "**a**"}]}]},
            {"heading": "b", "blocks": [{"type": "tagbar", "tag": "x", "text": "t"}, {"type": "summary", "text": "s"}]}]}]}]}
        out, un = humanize.apply(doc)
        self.assertEqual(un, [("1.1", "표를 읽는 법")])
        self.assertEqual([b["type"] for b in out["chapters"][0]["sections"][0]["pages"][1]["blocks"]], ["summary"])


class ModelEvidenceCoverageTest(unittest.TestCase):
    def test_model_apply_and_check(self):
        from proposal_studio import model
        m = model.load({"items": [
            {"key": "n", "label": "대상", "value": 1000, "unit": "명"},
            {"key": "r", "label": "회차", "value": 10},
            {"key": "per", "label": "회차당", "expr": "n / r"},
            {"key": "g", "label": "모둠", "expr": "ceil(per / 3.5)"},
            {"key": "rate", "label": "목표", "value": 0.95, "fmt": "pct"}],
            "watch": [{"key": "n", "regex": "(\\d{1,3}(?:,\\d{3})+)\\s*명"}]})
        doc = {"chapters": [{"sections": [{"id": "1", "pages": [{"heading": "a", "blocks": [
            {"type": "bullets", "items": [{"text": "회차당 {{per}}명, 모둠 {{g}}개, 목표 {{rate}}, 대상 1,001명"}]}]}]}]}]}
        out, miss = model.apply(doc, m)
        self.assertEqual(miss, [])
        txt = out["chapters"][0]["sections"][0]["pages"][0]["blocks"][0]["items"][0]["text"]
        self.assertIn("회차당 100명, 모둠 29개, 목표 95%", txt)
        got = []
        model.check(out, m, lambda *a: got.append(a))
        self.assertEqual(len(got), 1)
        self.assertIn("올림", model.table(m, ["g"])["rows"][0][1])

    def test_evidence_check(self):
        from proposal_studio import evidence
        cards = [{"id": "E1", "fact": "f", "source": "s", "grade": "공식"}, {"id": "E2", "fact": "g", "source": "s", "grade": "확인 필요"}]
        doc = {"chapters": [{"sections": [{"id": "1", "pages": [{"heading": "a", "blocks": [{"type": "note", "items": ["근거 [E2] [E3]"]}]}]}]}]}
        got = []
        evidence.check(doc, cards, lambda *a: got.append(a))
        msgs = " | ".join(a[2] for a in got)
        self.assertIn("E3", msgs)
        self.assertIn("확인 필요", msgs)
        self.assertIn("E1", msgs)

    def test_coverage_rows(self):
        from proposal_studio import coverage
        doc = {"chapters": [{"sections": [{"id": "2.1", "pages": [{"heading": "개요", "blocks": [{"type": "bullets", "items": ["36차시 구성"]}]}]}]}]}
        spec = {"reqs": [{"id": "R1", "text": "36차시", "src": "공고", "keywords": ["36차시"]}, {"id": "R2", "text": "한국사", "src": "공고", "keywords": ["한국사"]}]}
        rows = coverage.reqs_rows(doc, spec)
        self.assertEqual([r["status"] for r in rows], ["충족", "미응답"])
        got = []
        coverage.run(doc, spec, lambda *a: got.append(a))
        self.assertEqual(len(got), 1)
