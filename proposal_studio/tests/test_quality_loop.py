"""스킬 → 스튜디오 연결이 끊기지 않았는지: 스킬 규칙과 품질 기준이 빌드에 실린다."""
import json
from pathlib import Path

from proposal_studio import build_artifact as B

HERE = Path(__file__).parent.parent


def test_skill_rules_reach_the_studio():
    r = B.skill_rules()
    for k in ("[한 쪽의 짜임]", "[글쓰기 일곱 가지]", "[쪽 머리의 설명글]", "[점검]", "물량 거꾸로 계산"):
        assert k in r
    app = (HERE / "artifact" / "app.html").read_text(encoding="utf-8")
    assert '/*@RULES*/""' in app and "/*@BAR*/{}" in app and "${RULES}" in app


def test_quality_bar_is_numbers_only():
    bar = json.loads((HERE / "quality_bar.json").read_text(encoding="utf-8"))
    assert set(bar) == {"fill", "chars", "chars_mid", "nums"} and all(isinstance(v, (int, float)) and v > 0 for v in bar.values())
