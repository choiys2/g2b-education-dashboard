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
