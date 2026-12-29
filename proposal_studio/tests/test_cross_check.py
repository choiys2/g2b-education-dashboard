"""맞대 보기 점검(std/cross_check.py)의 규칙 시험. PDF 없이 글자만 쓴다."""
import unittest

from proposal_studio.std import cross_check as C


class CrossCheck(unittest.TestCase):
    def test_wrong_percent_only(self):
        r = C.percents([(1, "인원  약 150% 증가  (2024) 2,500명 → (2025) 3,200명"), (2, "예산 약 30% 감소 (2024) 1,085원 → (2025) 769원")])
        self.assertEqual([x[0] for x in r], [1])

    def test_count_differs_between_pages(self):
        r = C.numbers([(3, "3  명찰        280개   등록대"), (5, "3  명찰        200개   등록대")])
        self.assertEqual(r[0][:2], ("명찰", "개"))

    def test_same_count_is_quiet(self):
        self.assertEqual(C.numbers([(3, "명찰 280개"), (5, "명찰 280개")]), [])

    def test_repeat_on_other_page(self):
        s = "연수생 전원에게 같은 안내문을 두 번 보내고 담당자가 하루 안에 답한 뒤 기록을 남깁니다."
        r, share = C.repeats([(1, s), (9, s)])
        self.assertEqual(r[0][:2], (1, 9)); self.assertGreater(share, 0)

    def test_memo_and_alien(self):
        self.assertTrue(C.MEMO.search("목표 수치를 넣을지 고민 중")); self.assertTrue(C.MEMO.search("3 0000"))
        self.assertFalse(C.MEMO.search("확인 필요한 시간")); self.assertFalse(C.MEMO.search("예산 10000원"))
        self.assertTrue(C.ALIEN.search("품질검토 성능테스트"))

    def test_span(self):
        self.assertEqual(C.span("3,5-7"), {3, 5, 6, 7})


if __name__ == "__main__":
    unittest.main()


def test_calc_and_same_pages():
    bad = "강사료 200,000원×10명 2,000,000\n교재 7,000원×800부 12,000,000\n소계 14,000,000\n일반관리비 576,000,000원×6% 34,560,000\n합계 48,000,000"
    r = [f"{a} {b}" for _, a, b in C.calc([(1, bad)])]
    assert len(r) == 3 and "5,600,000" in r[0] and "기준 금액" in r[1] and "48,560,000" in r[2]
    ok = "식비 9,000원×20명 180,000\n버스 300,000원×2대=600,000원\n합계 780,000"
    assert C.calc([(1, ok)]) == []
    t = "".join(f"학교 {i}곳을 찾아가 수업을 함께 짜고 결과를 나눔 " for i in range(20))
    assert [x[:2] for x in C.same_pages([(1, t), (2, t + "끝"), (3, "다른 글 " * 80)])] == [(1, 2)]


def test_calc_leaves_right_sums_alone():
    """실제 제안서에서 옳은 계산을 틀렸다고 하던 것(분→시간, 이어진 식의 뒷부분, 백분율)"""
    from proposal_studio.std.cross_check import calc
    t = "10조×30분=5.0시간\n60 ÷ 2,000 × 100 = 3.0%\n주 2회 × 4주 + 주 1회 × 6주 = 14회\n멘토 840명×주 1회×4주=3,360건\n1,300,000,000원 × 2/100 = 26,000,000원"
    assert [x for x in calc([(1, t)]) if "기준 금액" not in x[2]] == []
    assert calc([(1, "버스 300,000원 × 4대 = 1,500,000원")])
