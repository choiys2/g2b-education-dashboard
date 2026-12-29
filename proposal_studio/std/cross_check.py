#!/usr/bin/env python3
"""완성한 제안서(PDF)를 처음부터 끝까지 맞대 보는 점검. 문체가 아니라 '앞뒤가 맞는가'를 본다.
실제 제안서 여러 권에서 되풀이해 나온 실수만 규칙으로 삼았다(글쓰기 근거: playbook §30). AI 호출 없음.

  python3 -m proposal_studio.std.cross_check <book.pdf> [--skip 80-94] [--budget 예산.txt] [--json out.json]

보는 것: ① 제출 전에 지워야 할 메모 ② 다른 용역에서 옮겨 온 말 ③ 같은 것의 수가 쪽마다 다름
        ④ 다시 계산하면 다른 증감률·곱셈·합계, 다른 곳에 없는 기준 금액, 글이 거의 같은 쪽 ⑤ 다른 쪽에 거의 같은 문장 ⑥ 지키기 어려운 말 ⑦ 돈이 드는 약속(예산 줄과 대조)
③⑦과 기준 금액은 후보만 알려 준다. 틀렸다는 뜻이 아니므로 사람이 두 쪽을 펴서 본다.
"""
import argparse
import json
import re
import subprocess
from collections import Counter, defaultdict

MEMO = re.compile(r"(?:예산|내용)[에\s]*반영하기|고민\s?중|작성\s?요청|추후\s?(?:작성|정립|기재|보완)|(?:확인|협의|수정)\s?필요(?!한|하|성|\s?시)\s*(?:$|[).,\]])|기준\s?추후|TBD|XXX+|(?<!\d)0000(?!\d)|\?\?|예시로\s?교체|\(\s*\d+쪽\s*(?:미만|이내)\s*\)|검토\s?중\s*$", re.I)
ALIEN = re.compile(r"성능\s?테스트|테일러링|단위\s?테스트|통합\s?테스트|인수\s?테스트|형상\s?관리|데이터\s?이관|요구사항\s?추적표|개발\s?방법론|방법론\s?및|Delivery Process|시스템\s?구축\s?완료|전산정보|최종\s?사용자|코드\s?리뷰|DBMS", re.I)
OVER = re.compile(r"원천\s?차단|무결점|완벽(?:한|하게|히)|100%\s?보장|절대(?:로)?\s|극대화|만전을\s?기|최선을\s?다|최고의|획기적|빈틈\s?없|24시간\s?(?:상시|대응)|즉시\s?해결|전원\s?(?:만족|이수)")
COST = re.compile(r"무상|무료|기념품|상품권?|경품|포상|시상|셔틀|버스|보험|키트|쿠폰|이용권|라이선스|숙박|식사|중식|다과|교통비|수당|강사료|인쇄|제작|촬영|대관|임차|임대|노트북|태블릿|교재|배송|문자\s?발송|번역|수어|자막|안전\s?요원|간호|응급|챗봇|플랫폼\s?구축|앱\s?개발|돌봄")
DO = re.compile(r"제공|지급|지원|배치|운영|발송|비치|가입|제작|배부|구축|마련|드립|증정|대여")
UNIT = r"(명|개교|개|부|회기|회차|회|종|곳|시간|차시|건|%|원|분|개월|주|일|대|팀|권|편|문항|점|차례)"
NUM = re.compile(r"([가-힣A-Za-z]{2,10})(?:은|는|이|가|을|를|:)?\s{0,40}(?:약|총|최소|최대|각|모두|매)?\s?(\d[\d,]*(?:\.\d+)?)\s?" + UNIT + r"(?![가-힣]*[~∼-]\d)")
STOP = {"이상", "이하", "이내", "미만", "최대", "최소", "평균", "합계", "기준", "대비", "매월", "매주", "하루", "오전", "오후", "정도", "가운데", "중에서", "전체", "나머지", "예시", "올해", "지난해",
        "매일", "모두", "그중", "가운데서", "다시", "먼저", "약속", "매회", "매년", "학년", "단계", "그리고", "또는", "까지", "부터", "에서", "마다", "뒤에", "안에", "전에", "동안", "사이"}


def read(pdf, skip=()):
    t = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout.split("\f")
    if t and not t[-1].strip():
        t = t[:-1]
    return [(i, "" if i in skip else x) for i, x in enumerate(t, 1)]


def units(pages):
    """쪽마다 문장·글머리 단위로 나눈다. 여러 쪽에 되풀이되는 머리글·바닥글은 뺀다."""
    lines = {i: [re.sub(r"\s+", " ", x).strip() for x in t.splitlines()] for i, t in pages}
    n = Counter(x for v in lines.values() for x in set(v) if x)
    run = {x for x, c in n.items() if c >= max(4, len(pages) * .04)}
    out = []
    for i, v in lines.items():
        s = " ".join(x for x in v if x and x not in run)
        for u in re.split(r"(?<=[다함음임됨]\.)\s+|\s(?=[○●•▪■□◦※☞▣➢❍]\s?)|\s(?=-\s[가-힣(])", s):
            u = re.sub(r"^[○●•▪■□◦※☞▣➢❍\-\s]+", "", u).strip()
            if len(u) >= 6:
                out.append((i, u))
    return out


def grams(s, k=5):
    s = re.sub(r"[^가-힣A-Za-z0-9]", "", s)
    return {s[i:i + k] for i in range(len(s) - k + 1)}


def repeats(us, least=34, sim=.72):
    U = [(i, u, grams(u)) for i, u in us if len(re.sub(r"\s", "", u)) >= least and len(re.findall("[가-힣]", u)) > len(u) * .45]
    idx, out, seen = defaultdict(list), [], set()
    for a, (i, u, g) in enumerate(U):
        c = Counter(b for x in g for b in idx[x])
        for b, k in c.most_common(3):
            j, v, h = U[b]
            if j != i and k / max(1, min(len(g), len(h))) >= sim and min(len(g), len(h)) / max(len(g), len(h)) > .5:
                if a not in seen:
                    out.append((j, i, u[:90])); seen.add(a)
                break
        for x in g:
            idx[x].append(a)
    return out, sum(len(U[a][1]) for a in seen) / max(1, sum(len(u) for _, u, _ in U))


def numbers(pages):
    d = defaultdict(lambda: defaultdict(set))
    for i, t in pages:
        for l in t.splitlines():
            for m in NUM.finditer(l):
                w = re.sub(r"(은|는|이|가|을|를|의|에|와|과|도|로)$", "", m[1]) if len(m[1]) > 2 else m[1]
                if w in STOP or len(w) < 2:
                    continue
                d[(w, m[3])][m[2].replace(",", "")].add(i)
    out = []
    for (w, u), v in d.items():
        ps = set().union(*v.values())
        if 2 <= len(v) <= 3 and len(ps) >= 2:
            out.append((w, u, {k: sorted(p)[:8] for k, p in sorted(v.items(), key=lambda z: -len(z[1]))}))
    return sorted(out, key=lambda z: -sum(len(p) for p in z[2].values()))


PCT = re.compile(r"(\d[\d,.]*)\s?%\s?(증가|감소)\D{0,12}?(?:\(\d{4}\)|\d{4}년)?\s?(\d[\d,.]*)\s?[가-힣%]*\s?(?:→|->|에서)\s?(?:\(\d{4}\)|\d{4}년)?\s?(\d[\d,.]*)")


def percents(pages):
    """'몇 % 증가 (앞) → (뒤)' 를 다시 계산해 3%포인트 넘게 다르면 알린다."""
    out = []
    for i, t in pages:
        for l in t.splitlines():
            for m in PCT.finditer(re.sub(r"\s+", " ", l)):
                try:
                    p, a, b = (float(m[k].strip(".,").replace(",", "")) for k in (1, 3, 4))
                except ValueError:
                    continue
                if a and abs(abs(b - a) / a * 100 - p) > 3:
                    out.append((i, f"{p:g}% {m[2]}", f"{a:,g} → {b:,g} 은 {(b - a) / a:+.0%}"))
    return out


N = r"(\d[\d,]*(?:\.\d+)?)\s?(%|[가-힣]{0,5})"
CHAIN = re.compile(rf"(?<![\d~∼.,-]){N}((?:\s?[×xX*✕]\s?{N})+)(?:\s?[=＝]\s?(?:약\s?)?{N})?")
WON = {"%": .01, "천원": 1e3, "만원": 1e4, "백만원": 1e6, "억원": 1e8}


def num(x):
    return float(x.replace(",", ""))


def calc(pages):
    """곱셈식의 답, '소계/합계' 줄, 비율의 기준 금액을 다시 계산한다. (쪽, 식, 까닭)"""
    out, full = [], "\n".join(t for _, t in pages)
    for i, t in pages:
        items, block, subs = [], 0, 0
        for l in t.splitlines():
            l = re.sub(r"(\d+(?:\.\d+)?)\s?/\s?100(?!\d)", r"\1%", re.sub(r"\s+", " ", l).strip()); tail = re.search(r"(?<![\d,])(\d{1,3}(?:,\d{3})+)\s?원?$", l); amt = num(tail[1]) if tail else None
            for m in CHAIN.finditer(l):
                if re.search(r"[÷/+＋×xX*✕][^\d=]{0,4}$", l[max(0, m.start() - 8):m.start()]):
                    continue  # 이어진 식의 뒷부분만 떼어 재지 않는다
                parts = re.findall(N, m[3]); v = num(m[1]) * WON.get(m[2], 1)
                if (m[7] or "").startswith("시간") and any(u.startswith("분") for u in [m[2]] + [u for _, u in parts]):
                    v /= 60
                for a, u in parts:
                    v *= num(a) * WON.get(u, 1)
                said = num(m[6]) * WON.get(m[7], 1) if m[6] else (amt if amt and amt >= 10000 and v >= 10000 and m.end() <= tail.start() and len(CHAIN.findall(l)) == 1 else None)
                if said is not None and not any(abs(v - said * k) <= max(1, v * .01) for k in (1, 1e3)):
                    out.append((i, m[0].strip(), f"다시 곱하면 {v:,.0f}, 적힌 값 {said:,.0f}"))
                if any(u == "%" for _, u in parts) and num(m[1]) >= 1e6 and full.count(m[1]) <= 1:
                    out.append((i, m[1], "비율의 기준 금액이 다른 쪽에 없음(다른 사업 금액인지 확인)"))
            if amt is None:
                continue
            head = re.sub(r"\s", "", l)
            if re.match(r"소계", head):
                if block and abs(amt - block) >= 2:
                    out.append((i, "소계", f"더하면 {block:,.0f}, 적힌 값 {amt:,.0f}"))
                subs += amt; block = 0
            elif re.match(r"(합계|총계|총액|총합계)", head):
                if len(items) > 1 and not any(abs(x - amt) < 2 for x in (sum(items), subs, subs + block)):
                    out.append((i, "합계", f"더하면 {min((sum(items), subs, subs + block), key=lambda x: abs(x - amt)):,.0f}, 적힌 값 {amt:,.0f}"))
                items, block, subs = [], 0, 0
            else:
                items.append(amt); block += amt
    return out


def same_pages(pages, least=200, sim=.85):
    """제목만 바꾸고 글이 거의 같은 쪽의 짝."""
    P = [(i, grams(t)) for i, t in pages if len(re.sub(r"[^가-힣A-Za-z0-9]", "", t)) >= least]
    out = []
    for b, (i, g) in enumerate(P):
        for j, x in P[:b]:
            lo, hi = sorted((len(g), len(x)))
            if lo / hi >= .6 and len(g & x) / lo >= sim:
                out.append((j, i, f"{len(g & x) / lo:.0%}")); break
    return out


def hits(us, rx, need=None):
    return [(i, m[0], u[:110]) for i, u in us for m in [rx.search(u)] if m and (not need or need.search(u))]


def check(pdf, skip=(), budget=""):
    P = read(pdf, skip); U = units(P); rep, share = repeats(U)
    cost = hits(U, COST, DO)
    if budget:
        cost = [c for c in cost if c[1].replace(" ", "") not in budget.replace(" ", "")]
    chars = sum(len(re.sub(r"\s", "", t)) for _, t in P)
    return {"쪽": len(P), "글자": chars, "메모": hits(U, MEMO), "옮겨온말": hits(U, ALIEN), "비율틀림": percents(P), "계산틀림": calc(P), "같은쪽": same_pages(P), "수가다름": numbers(P),
            "되풀이": rep, "되풀이비율": round(share, 3), "지키기어려운말": hits(U, OVER), "돈드는약속": cost}


def span(s):
    r = set()
    for a in filter(None, (s or "").split(",")):
        x = a.split("-"); r |= set(range(int(x[0]), int(x[-1]) + 1))
    return r


def main():
    a = argparse.ArgumentParser(); a.add_argument("pdf"); a.add_argument("--skip", default=""); a.add_argument("--budget"); a.add_argument("--json"); a.add_argument("-n", type=int, default=15)
    o = a.parse_args(); r = check(o.pdf, span(o.skip), open(o.budget, encoding="utf-8").read() if o.budget else "")
    print(f"{r['쪽']}쪽 · {r['글자']:,}자 · 다른 쪽과 겹치는 글 {r['되풀이비율']:.1%}")
    for k in ("메모", "옮겨온말", "비율틀림", "계산틀림", "지키기어려운말", "돈드는약속"):
        print(f"\n[{k}] {len(r[k])}건"); [print(f"  {i}쪽 '{w}' {u}") for i, w, u in r[k][:o.n]]
    print(f"\n[수가 다름 후보] {len(r['수가다름'])}건"); [print("  ", w, " / ".join(f"{k}{u}({','.join(map(str, p))}쪽)" for k, p in v.items())) for w, u, v in r["수가다름"][:o.n]]
    print(f"\n[글이 거의 같은 쪽] {len(r['같은쪽'])}짝"); [print(f"  {i}쪽 = {j}쪽 ({u})") for i, j, u in r["같은쪽"][:o.n]]
    print(f"\n[되풀이] {len(r['되풀이'])}건"); [print(f"  {i}쪽 = {j}쪽 {u}") for i, j, u in r["되풀이"][:o.n]]
    if o.json:
        json.dump(r, open(o.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
