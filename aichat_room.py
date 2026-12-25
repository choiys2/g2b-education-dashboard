#!/usr/bin/env python3
"""관리 탭 '🗣️ AI 단톡방(교육)' — 무료 AI 여러 개를 한 방에 모아 @이름으로 부르고, 역할 분담을 체험하는 칸.

- 노출: 관리 탭(ADMIN_PASSWORD 뒤)만. 사용자 결정 2026-12-20: 관리 칸 + 무료 AI만 + 팀원 교육용 체험(화면 공유 시연).
- 호출: functions/api/aichat.js (Cloudflare Workers AI 바인딩, 키 없음). 대화는 저장하지 않고 화면에만 둔다.
- 이 모듈은 빈 틀(HTML·CSS)만 만든다. 동작 코드는 dashboard_template.html 의 window.aiChatInit.
"""


def build(sec):
    body = (
        "<div class='ac' id='aiChat'>"
        "<p class='ac-warn' role='note'>⚠️ 회사 내부 자료·개인정보(전화번호·이메일·주민번호·카드번호)는 입력하지 마세요. "
        "AI 답은 항상 한 번 더 확인합니다. 대화는 저장되지 않고 이 화면에만 남습니다.</p>"
        "<div class='ac-top'><span class='ac-st' id='acSt' role='status'>AI 연결 확인 중…</span>"
        "<label class='ac-role'><input type='checkbox' id='acRole'> 역할 분담(초벌 → 검수 → 요약)</label>"
        "<label class='ac-role'><input type='checkbox' id='acBoard'> 🎭 이사회 모드(안건 협의)</label>"
        "<button type='button' class='ac-sm' id='acClear'>대화 지우기</button></div>"
        "<p class='ac-warn ac-bwarn' id='acBWarn' role='note' hidden>🎭 이사회 모드: 입력창에는 <b>안건</b>을 씁니다. 가상 인물 3명(경쟁사 전략팀장·경쟁사 상품PM·교육청 장학사)이 차례로 반론하고 사회자가 정리합니다. "
        "<b>매출·계약금액·회원수 같은 내부 수치는 넣지 마세요.</b> 금액은 '상·중·하'로 씁니다(억·만원 단위 숫자는 보내지지 않습니다). 실제 회사·개인의 발언이 아닌 가상 역할극이며, 내부 수치가 필요한 정식 협의는 가상 이사회 칸에서 합니다.</p>"
        "<div class='ac-log' id='acLog' aria-live='polite'><p class='ac-empty'>아래 입력창에 질문을 쓰고 @이름으로 AI를 부르세요. "
        "@전체로 부르면 모두 차례로 답하고, 뒤에 답하는 AI는 앞선 답을 보고 이어 갑니다.</p></div>"
        "<div class='ac-chips' id='acChips' aria-label='AI 부르기'></div>"
        "<form class='ac-form' id='acForm' autocomplete='off'>"
        "<textarea id='acIn' rows='2' maxlength='1200' placeholder='예: @전체 교원연수 만족도를 높이는 방법 3가지를 알려줘' aria-label='질문 입력'></textarea>"
        "<button type='submit' class='ac-send' id='acSend'>보내기</button></form>"
        "<details class='ac-ex'><summary>체험 순서 (팀원 교육용 5분)</summary><ol>"
        "<li><b>같은 질문, 다른 답</b>: @전체로 질문해 AI마다 답이 다른 것을 봅니다.</li>"
        "<li><b>역할 분담</b>: '역할 분담'을 켜고 @전체로 질문하면 초벌 → 검수 → 요약 순으로 이어집니다.</li>"
        "<li><b>검수 습관</b>: 답에서 사실이 아닌 부분을 찾아 다시 @이름으로 물어봅니다.</li>"
        "<li><b>이사회 모드</b>: '이사회 모드'를 켜고 안건(예: 신입 교사 대상 연수 패키지 신설)을 쓰면 3명이 반론하고 사회자가 정리합니다. '안건 메모 복사'로 월간 정식 이사회 전에 가져갑니다.</li>"
        "<li><b>금지 체험</b>: 전화번호를 넣어 보내면 왜 막히는지 확인합니다(실제 번호 대신 예시 숫자).</li></ol></details>"
        "</div>"
        "<style>.ac-warn{margin:0 0 10px;padding:8px 12px;border-radius:8px;background:#fff7ed;border:1px solid #fed7aa;font-size:13px;color:#9a3412}"
        ".ac-top{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-bottom:8px;font-size:13px}.ac-st{color:var(--muted);font-size:12.5px}"
        ".ac-sm{font:inherit;font-size:12px;padding:4px 10px;border:1px solid var(--border);border-radius:6px;background:transparent;color:inherit;cursor:pointer}"
        ".ac-log{display:grid;gap:8px;max-height:56vh;min-height:180px;overflow:auto;padding:10px;border:1px solid var(--border);border-radius:8px;background:var(--bg,#fff)}"
        ".ac-empty{margin:0;color:var(--muted);font-size:13px}.ac-m{max-width:88%;padding:8px 12px;border-radius:12px;font-size:13.5px;line-height:1.55;white-space:pre-wrap;word-break:break-word}"
        ".ac-m b{display:block;font-size:12px;margin-bottom:2px}.ac-m.me{justify-self:end;background:#2C4DD6;color:#fff}.ac-m.me b{color:#dbe4ff}"
        ".ac-m.ai{justify-self:start;background:#f1f5f9;color:#0f172a}.ac-m.err{justify-self:start;background:#fef2f2;color:#991b1b}"
        ".ac-m.wait{opacity:.6}.ac-chips{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}"
        ".ac-chips button{font:inherit;font-size:12.5px;padding:4px 10px;border:1px solid var(--border);border-radius:999px;background:transparent;color:inherit;cursor:pointer}"
        ".ac-form{display:flex;gap:8px;align-items:flex-end}.ac-form textarea{flex:1;font:inherit;padding:8px;border:1px solid var(--border);border-radius:6px;resize:vertical;background:var(--bg,#fff);color:inherit}"
        ".ac-send{font:inherit;font-weight:700;padding:9px 18px;border:0;border-radius:6px;background:#2C4DD6;color:#fff;cursor:pointer}.ac-send[disabled]{opacity:.5;cursor:not-allowed}"
        ".ac-bwarn[hidden]{display:none}.ac-m.sum{border:1px solid #2C4DD6;background:#eef2ff}.ac-copy{margin:6px 0}.ac-ex{margin-top:12px;font-size:13px}.ac-ex ol{margin:6px 0 0 18px;padding:0;display:grid;gap:4px}"
        ".ac button:focus-visible,.ac textarea:focus-visible,.ac input:focus-visible{outline:2px solid #2C4DD6;outline-offset:2px}</style>")
    return sec("🗣️ AI 단톡방 — 무료 AI 여러 개를 한 방에서 (교육용 체험)",
               "여러 AI를 한 방에 모아 @이름으로 부르고, 초벌·검수·요약으로 역할을 나누는 일을 체험합니다. "
               "무료 사용량 안에서만 동작하며 하루 호출 수에 상한이 있습니다. 회사 내부 자료는 넣지 않습니다.",
               body)
