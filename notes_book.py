#!/usr/bin/env python3
"""관리 탭 '📝 기록장' — 결정 기록 · 기획서 진행 · 영업 접촉 메모를 화면에서 바로 저장.

- 저장소: Cloudflare D1(functions/api/notes.js). 본문은 브라우저에서 관리 비밀번호로 암호화한 뒤 보내므로
  서버·DB 에는 암호문만 남는다. 동작 코드는 dashboard_template.html 의 window.notesInit.
- 이 모듈은 빈 틀(HTML)만 만든다. 데이터는 열 때 불러온다.
"""


def _ideas():
    try:
        import owner_messages as om
        return [r.get("idea", "") for r in om.needs().get("items") or [] if isinstance(r, dict) and r.get("idea")][:40]
    except Exception:  # noqa: BLE001
        return []


def build(sec):
    import html as _h
    ideas = "".join(f"<option value='{_h.escape(x[:80], quote=True)}'>" for x in _ideas())
    body = (
        f"<datalist id='nbIdeas'>{ideas}</datalist>"
        "<div class='nb' id='notesBook'>"
        "<div class='nb-top'><div class='view-toggle' role='group' aria-label='기록 종류'>"
        "<button type='button' data-k='decision' aria-pressed='true'>결정 기록</button>"
        "<button type='button' data-k='plan' aria-pressed='false'>기획서 진행</button>"
        "<button type='button' data-k='sales' aria-pressed='false'>영업 접촉 메모</button></div>"
        "<span class='nb-st' id='nbSt' role='status'>저장소 확인 중…</span></div>"
        "<form class='nb-form' id='nbForm' autocomplete='off'></form>"
        "<div class='nb-tools'><input type='search' id='nbQ' placeholder='찾기 (제목·기관·내용)' aria-label='기록 찾기'>"
        "<label><input type='checkbox' id='nbDue'> 다음 날짜 지난 것만</label></div>"
        "<div id='nbList' class='nb-list'></div></div>"
        "<style>.nb-top{display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;margin-bottom:12px}"
        ".nb-st{font-size:12.5px;color:var(--muted)}.nb-form{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:8px 12px;"
        "padding:12px;border:1px solid var(--border);border-radius:var(--r-4,8px);margin-bottom:12px}"
        ".nb-form label{display:grid;gap:4px;font-size:12.5px;font-weight:600}.nb-form .w{grid-column:1/-1}"
        ".nb-form input,.nb-form select,.nb-form textarea{font:inherit;font-weight:400;padding:8px;border:1px solid var(--border);border-radius:6px;background:var(--bg,#fff);color:inherit}"
        ".nb-form textarea{min-height:72px;resize:vertical}.nb-act{grid-column:1/-1;display:flex;gap:8px}"
        ".nb-tools{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-bottom:8px;font-size:13px}.nb-tools input[type=search]{flex:1;min-width:200px;padding:8px;border:1px solid var(--border);border-radius:6px;font:inherit}"
        ".nb-list{display:grid;gap:8px}.nb-it{border:1px solid var(--border);border-radius:8px;padding:10px 12px}"
        ".nb-it h5{margin:0 0 4px;font-size:14px}.nb-it p{margin:4px 0;font-size:13px;white-space:pre-wrap}"
        ".nb-meta{font-size:12px;color:var(--muted)}.nb-due{color:#b91c1c;font-weight:700}.nb-it .nb-b{display:flex;gap:6px;margin-top:6px}"
        ".nb button.sm{font:inherit;font-size:12px;padding:4px 10px;border:1px solid var(--border);border-radius:6px;background:transparent;color:inherit;cursor:pointer}"
        ".nb button.sm:focus-visible,.nb-form :focus-visible{outline:2px solid #2C4DD6;outline-offset:2px}"
        ".nb button[disabled]{cursor:not-allowed;text-decoration:line-through}</style>")
    return sec("📝 기록장 — 결정·기획서 진행·영업 접촉",
               "화면에서 바로 적고 고칩니다. 내용은 이 브라우저에서 관리 비밀번호로 암호화된 뒤 저장되어, 저장소에도 암호문만 남습니다. "
               "PC·휴대폰 어디서 열어도 같은 기록이 보입니다. 관리 비밀번호가 바뀌면 이전 기록은 열리지 않으니, 바꾸기 전에 '내보내기'로 받아 두세요.",
               body)
