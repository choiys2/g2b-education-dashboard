#!/usr/bin/env python3
"""사람 문체로 고치는 규칙 변환(2026-12-24, playbook §23). 규칙 기반, AI 호출 0.

  from proposal_studio import humanize
  doc = humanize.apply(doc, keep_banner=set_of_sids, keep_summary=set_of_sids, titles={옛 소제목: 새 소제목})

- 쪽 머리 슬로건 배너(tagbar)는 장 첫 쪽·keep_banner 절 첫 쪽에만, 끝 요약 줄(summary)은 장 끝 쪽·keep_summary 에만 남긴다.
- 불릿 소제목이 '~한 이유·읽는 법·이렇게' 형이면 titles 매핑으로 내용 이름으로 바꾸고, 매핑이 없으면 목록으로 돌려준다.
- 불릿 항목의 굵은 주장(**…**)을 풀어 '○ 항목 / - 세부' 개조식으로 만든다.
- 문장 끝 '~한다·된다·있다·없다·이다' 를 개조식 '~함·됨·있음·없음·임' 으로 바꾼다(안전한 어미만).
"""
import re

META = re.compile(r"이유|읽는 법|이렇게|왜 |까닭|근거$|원칙$")
SAFE_N = set("한된쓴본준둔진낸인린긴춘댄난온간선")  # 'ㄴ다' → 'ㅁ' 으로 바꿔도 안전한 음절(만든다 등 ㄹ불규칙은 제외)
_END = re.compile(r"([가-힣])다(?=[.\s,)」』]|$)")


def _jong_n_to_m(ch):
    code = ord(ch) - 0xAC00
    if code < 0 or code > 11171 or code % 28 != 4:  # 받침 ㄴ 만
        return None
    return chr(0xAC00 + code - 4 + 16)  # ㅁ = 16


def gaejosik(t):
    """문장 끝 서술형 → 개조식(명사형)."""
    if not isinstance(t, str):
        return t

    def rep(m):
        w = m.group(1)
        start = m.start(1)
        s = m.string
        if w in ("있", "없", "않", "같", "많", "적"):  # 있다·없다·않다…
            return w + "음"
        if w == "이":
            return "임"
        if w == "든" and start > 0 and s[start - 1] == "만":
            return "듦"
        if w in SAFE_N:
            r = _jong_n_to_m(w)
            return r if r else m.group(0)
        if w == "는" and start > 0 and s[start - 1] in "있없않 ":
            return m.group(0)
        if w == "는" and start > 0:  # 읽는다·묻는다·받는다
            return "음"
        return m.group(0)

    t = _END.sub(rep, t)
    # 합니다체 → 개조식(문체 혼용 방지): 했습니다→함, ㅂ니다→ㅁ, 습니다→음, 입니다→임
    for a, b in (("거쳤습니다", "거침"), ("잡았습니다", "잡음"), ("따랐습니다", "따름"), ("했습니다", "함"), ("였습니다", "이었음")):
        t = t.replace(a, b)

    def bnida(m):
        ch = m.group(1)
        code = ord(ch) - 0xAC00
        if 0 <= code <= 11171 and code % 28 == 17:  # 받침 ㅂ → ㅁ
            return chr(0xAC00 + code - 1)
        return m.group(0)

    t = re.sub(r"습니다(?=[.\s,)」』]|$)", "음", t)
    t = re.sub(r"([가-힣])니다(?=[.\s,)」』]|$)", bnida, t)
    return t


def _walk_str(x, fn):
    if isinstance(x, str):
        return fn(x)
    if isinstance(x, list):
        return [_walk_str(v, fn) for v in x]
    if isinstance(x, dict):
        return {k: (v if k in ("type", "src", "icon", "cols", "widths", "center", "ratio", "height", "on", "alt", "html", "icon_svg", "heading", "eval") else _walk_str(v, fn)) for k, v in x.items()}
    return x


def apply(doc, keep_banner=(), keep_summary=(), titles=None, convert=True):
    titles = titles or {}
    unmapped = []
    out = doc
    for ci, ch in enumerate(out["chapters"]):
        nsec = len(ch["sections"])
        for si, sec in enumerate(ch["sections"]):
            sid = sec.get("id") or f"{ci + 1}.{si + 1}"
            for pi, pg in enumerate(sec.get("pages", [])):
                last_of_ch = si == nsec - 1 and pi == len(sec["pages"]) - 1
                first_of_ch = si == 0 and pi == 0
                bl = pg["blocks"]
                if not (first_of_ch or (pi == 0 and sid in keep_banner)):
                    bl = [b for b in bl if b.get("type") != "tagbar"]
                if not (last_of_ch or (pi == len(sec["pages"]) - 1 and sid in keep_summary)):
                    bl = [b for b in bl if b.get("type") != "summary"]
                nb = []
                for b in bl:
                    if b.get("type") == "bullets":
                        t = b.get("title")
                        if t and META.search(t):
                            if t in titles:
                                b["title"] = titles[t]
                            else:
                                unmapped.append((sid, t))
                        for it in b.get("items", []):
                            if isinstance(it, dict) and isinstance(it.get("text"), str):
                                it["text"] = it["text"].replace("**", "")
                    nb.append(b)
                pg["blocks"] = nb
                if convert:
                    pg["blocks"] = [_walk_str(b, gaejosik) for b in pg["blocks"]]
    return out, unmapped
