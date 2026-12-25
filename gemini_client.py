#!/usr/bin/env python3
"""
Gemini API 공용 호출부(배포 과정 전용, 키: 환경변수 GEMINI_API_KEY).

- (2026-12-20) 공개 자료 호출은 Workers AI/Groq 를 먼저, Gemini 는 마지막 예비(AI_ORDER=gemini_first 로 복귀). 안정판 flash(GEMINI_MODEL, 기본 gemini-2.5-flash)를 먼저 쓰고, 최신 flash 는 예비로(2026-12-05: 최신 모델이 가장 혼잡해 503 잦음)
- JSON 응답 강제(responseMimeType), 파일(PDF 등)은 inline_data 로 첨부
- 무료 등급 분당 호출 제한을 넘지 않게 호출 사이 간격을 둔다(MIN_INTERVAL)
- 예비 순서(2026-12-05 사용자 승인 변경): Gemini 가 실패하면 public=True(공개 자료만 담긴 호출)일 때에 한해
  2순위 Cloudflare Workers AI(무료 일일 사용량, CF_AI_MAX_CALLS 기본 15 — 2026-12-13 상향)
  (GitHub Models 는 2026-07-30 서비스 종료 — 호출해도 'OK' 만 돌아와 순서에서 뺐다. 함수는 시험용으로만 남김)
  → 3순위 Groq(무료 등급, GROQ_API_KEY 있을 때만, GROQ_MAX_CALLS 기본 30 — 2026-12-13 상향) → NVIDIA 라이트닝(예비, 5회)
  (LG EXAONE 은 시간 초과 반복으로 2026-12-16 사용자 결정에 따라 무료 AI 사용에서 뺐다 — exaone_chat 은 항상 None)
  → 4순위 OpenAI(크레딧 있을 때, OPENAI_MAX_CALLS 기본 5).
  내부 자료 호출(public=False 기본)은 절대 넘기지 않는다. 키는 로그에 찍지 않는다.
"""
import base64
import json
import os
import re
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

API = "https://generativelanguage.googleapis.com/v1beta"
MIN_INTERVAL = 6.5  # 초. 무료 등급(분당 약 10회) 여유
_last = [0.0]
class _Used(list):
    """이번 실행에서 실제로 응답한 AI 기록(값 없음, 상태 파일용): [(이름, 성공여부, 메모)].
    2026-12-13: 추가될 때마다 사용량 기록(usage_log → D1, 주간 보고)에 횟수만 더한다."""
    def append(self, x):
        super().append(x)
        try:
            __import__("usage_log").add("AI:" + str(x[0]), bool(x[1]))
        except Exception:  # noqa: BLE001
            pass


USED = _Used()
_model = [None]
_fallbacks = []  # 과부하(503) 때 차례로 넘어갈 다른 flash 모델


def key():
    return os.environ.get("GEMINI_API_KEY")


def mask(s):
    return re.sub(r"key=[^&\s]+", "key=***", str(s))


def _http(url, body=None, timeout=120):
    req = Request(url, data=json.dumps(body).encode() if body is not None else None,
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def model():
    if _model[0]:
        return _model[0]
    pin = os.environ.get("GEMINI_MODEL") or "gemini-2.5-flash"
    name = pin if pin.startswith("models/") else "models/" + pin
    try:
        ms = _http(f"{API}/models?key={key()}&pageSize=200").get("models", [])
        cands = [m["name"] for m in ms if "generateContent" in m.get("supportedGenerationMethods", [])
                 and "flash" in m["name"] and not re.search(r"lite|image|tts|live|exp|preview|thinking|audio", m["name"])]
        ver = lambda n: float((re.search(r"gemini-(\d+(?:\.\d+)?)", n) or [0, 0])[1] or 0)
        if cands:
            ranked = sorted(set(cands), key=ver, reverse=True)
            if name in ranked:  # 안정판 우선, 최신 flash 들은 예비(과부하·한도 때 차례로)
                _fallbacks[:] = [m for m in ranked if m != name][:3]
            else:
                name = ranked[0]
                _fallbacks[:] = ranked[1:4]
    except Exception:
        pass
    _model[0] = name
    return name


CF_AI = "https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{model}"
_cf_calls = [0]
_cf_gw_off = [False]


def pick_json(text):
    """AI 답에서 JSON 하나를 꺼낸다 — 객체·목록 모두, 앞뒤 설명·```json 울타리가 붙어도 된다. 여러 개면 가장 긴 것.
    (2026-12-25: 첫 { 부터 마지막 } 까지 자르던 방식은 목록 [{..},{..}] 답을 깨뜨려 멀쩡한 답을 버렸다)"""
    text = (text or "").strip()
    try:
        return json.loads(text)
    except ValueError as e:
        err = e
    dec, best, i, broken = json.JSONDecoder(), None, 0, 0
    while True:
        m = re.compile(r"[\[{]").search(text, i)
        if not m:
            break
        try:
            v, end = dec.raw_decode(text, m.start())
        except ValueError as e:
            broken = max(broken, e.pos - m.start())  # 여기까지 읽다가 끊긴 길이(중간에 잘린 답 판별)
            i = m.start() + 1
            continue
        if best is None or end - m.start() > best[0]:
            best = (end - m.start(), v)
        i = end
    if best is None or broken > best[0]:  # 잘린 답의 안쪽 조각을 온전한 답으로 받지 않는다
        raise err
    return best[1]


def cf_ai(prompt, temperature=0.3, as_text=False):
    """Cloudflare Workers AI(2순위, 무료 일일 사용량) -> JSON 또는 원문. 토큰·계정·상한이 없거나 실패하면 None."""
    tok, acc = os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    cap = int(os.environ.get("CF_AI_MAX_CALLS", "30") or 15)
    if not tok or not acc or _cf_calls[0] >= cap:
        return None
    _cf_calls[0] += 1
    model_name = os.environ.get("CF_AI_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast")
    body = {"temperature": temperature, "max_tokens": 1500,
            "messages": [{"role": "user", "content": prompt + ("" if as_text else "\n\n반드시 위에서 정한 형식의 JSON 하나만 출력. 설명 문장 금지.")}]}
    hdr = {"Content-Type": "application/json", "Authorization": f"Bearer {tok}"}
    gw = os.environ.get("CF_AIG_ID", "vs-insight")  # 2026-12-13 AI Gateway 경유(캐시·횟수 제한·기록). 게이트웨이가 없거나 권한이 없으면 직접 호출로 한 번 더
    if gw and not _cf_gw_off[0]:
        hdr["cf-aig-gateway-id"] = gw
    req = Request(CF_AI.format(acc=acc, model=model_name), data=json.dumps(body).encode(), headers=hdr)
    try:
        try:
            try:
                with urlopen(req, timeout=90) as r:
                    res = json.loads(r.read().decode("utf-8", "replace"))
            except HTTPError as e0:
                if "cf-aig-gateway-id" not in hdr or e0.code not in (400, 401, 403, 404):
                    raise
                _cf_gw_off[0] = True  # 이 실행에선 게이트웨이를 끄고 직접 호출
                hdr.pop("cf-aig-gateway-id", None)
                with urlopen(Request(CF_AI.format(acc=acc, model=model_name), data=json.dumps(body).encode(), headers=hdr), timeout=90) as r:
                    res = json.loads(r.read().decode("utf-8", "replace"))
        except HTTPError as e:
            try:
                er = (json.loads(e.read().decode("utf-8", "replace")).get("errors") or [{}])[0]
                why = f"{er.get('code', '')} {str(er.get('message', ''))[:60]}"
            except Exception:  # noqa: BLE001
                why = ""
            raise RuntimeError(f"{e.code} {why}".strip())
        out = (res.get("result") or {}).get("response")
        if isinstance(out, (dict, list)):
            text = json.dumps(out, ensure_ascii=False)
        else:
            text = str(out or "")
        if not text:
            raise RuntimeError("빈 응답")
        r2 = text if as_text else pick_json(text)
        print(f"[AI 2순위] Cloudflare Workers AI 사용 ({_cf_calls[0]}/{cap})")
        USED.append(("Cloudflare Workers AI", True, ""))
        return r2
    except Exception as e:  # noqa: BLE001
        print(f"[AI 2순위] Cloudflare Workers AI 실패: {str(e)[:120]}")
        USED.append(("Cloudflare Workers AI", False, str(e)[:40]))
        return None


OAI_API = "https://api.openai.com/v1/chat/completions"
_oai_calls = [0]


def _chat(url, tok, model_name, prompt, temperature, as_text, extra=None, timeout=90):
    body = {"model": model_name, "temperature": temperature,
            "messages": [{"role": "user", "content": prompt + ("" if as_text else "\n\n반드시 위에서 정한 형식의 JSON 하나만 출력.")}]}
    if not as_text:
        body["response_format"] = {"type": "json_object"}
    req = Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Accept": "application/json",
                                                               "User-Agent": "vs-insight-dashboard/1.0",  # 기본 Python-urllib 은 일부 API 앞단(Groq 등)에서 403
                                                               "Authorization": f"Bearer {tok}", **(extra or {})})
    try:
        with urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
    except HTTPError as e:  # 오류 종류만 남긴다(본문의 code/type, 키는 없음)
        try:
            er = json.loads(e.read().decode("utf-8", "replace")).get("error") or {}
            why = er.get("code") or er.get("type") or ""
        except Exception:  # noqa: BLE001
            why = ""
        raise RuntimeError(f"{e.code} {why}".strip())
    try:
        text = json.loads(raw)["choices"][0]["message"]["content"]
    except Exception:  # noqa: BLE001
        raise RuntimeError("응답 형식 이상: " + re.sub(r"\s+", " ", raw[:120]))
    if as_text:
        return text
    return pick_json(text)


def openai_chat(prompt, temperature=0.3, as_text=False):
    """OpenAI(2순위) 호출 -> JSON 또는 원문. 키·상한이 없거나 실패하면 None(한도 소진 429 등은 조용히 넘김)."""
    tok = os.environ.get("OPENAI_API_KEY")
    cap = int(os.environ.get("OPENAI_MAX_CALLS", "5") or 5)
    if not tok or _oai_calls[0] >= cap:
        return None
    _oai_calls[0] += 1
    try:
        r = _chat(OAI_API, tok, os.environ.get("OPENAI_MODEL", "gpt-4o-mini"), prompt, temperature, as_text)
        print(f"[AI 5순위] OpenAI 사용 ({_oai_calls[0]}/{cap})")
        USED.append(("OpenAI", True, ""))
        return r
    except Exception as e:  # noqa: BLE001
        print(f"[AI 5순위] OpenAI 실패: {str(e)[:120]}")
        USED.append(("OpenAI", False, str(e)[:40]))
        return None


NV_API = "https://integrate.api.nvidia.com/v1/chat/completions"
_nv_calls = [0]
_nvl_calls = [0]


def _nv(prompt, temperature, as_text, model, cap, counter, thinking, label, timeout, images=None):
    """NVIDIA 무료 체험(build.nvidia.com, 개발·시험용) 공통 호출. 공개 자료만. 실패하면 None.
    images: JPEG base64 목록(공개 홍보 화면 캡처만) — 있으면 이미지+글 한 메시지로 보낸다."""
    tok = os.environ.get("NVIDIA_API_KEY")
    if not tok or counter[0] >= cap:
        return None
    counter[0] += 1
    body = {"model": model, "temperature": temperature, "top_p": 0.95,
            "max_tokens": int(os.environ.get("NVIDIA_MAX_TOKENS", "8192") or 8192),
            "chat_template_kwargs": {"enable_thinking": thinking},
            "messages": [{"role": "user", "content": prompt + ("" if as_text else "\n\n반드시 위에서 정한 형식의 JSON 하나만 출력.")}]}
    if images:
        body["messages"][0]["content"] = [{"type": "text", "text": body["messages"][0]["content"]}] + [
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b}} for b in images]
    req = Request(NV_API, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Accept": "application/json",
                                                                    "User-Agent": "vs-insight-dashboard/1.0", "Authorization": f"Bearer {tok}"})
    try:
        with urlopen(req, timeout=timeout) as r:
            text = json.loads(r.read().decode("utf-8", "replace"))["choices"][0]["message"]["content"] or ""
        r2 = text if as_text else pick_json(text)
        print(f"[AI] {label} 사용 ({counter[0]}/{cap})")
        USED.append((label, True, ""))
        return r2
    except HTTPError as e:
        print(f"[AI] {label} 실패: {e.code}")
        USED.append((label, False, str(e.code)))
    except Exception as e:  # noqa: BLE001
        print(f"[AI] {label} 실패: {mask(str(e))[:120]}")
        USED.append((label, False, type(e).__name__))
    return None


def nvidia_chat(prompt, temperature=0.4, as_text=False):
    """울트라-550B(깊은 추론) — 2026-12-13 승인 '실험용': 사람이 누르는 비교 초안·연결 시험에서만. 상한 NVIDIA_MAX_CALLS(기본 3)."""
    return _nv(prompt, temperature, as_text, os.environ.get("NVIDIA_MODEL", "nvidia/nemotron-3-ultra-550b-a55b"),
               int(os.environ.get("NVIDIA_MAX_CALLS", "3") or 3), _nv_calls, os.environ.get("NVIDIA_THINKING", "1") == "1",
               "NVIDIA 울트라", int(os.environ.get("NVIDIA_TIMEOUT", "300") or 300))


def nvidia_lite(prompt, temperature=0.3, as_text=False):
    """라이트닝-30B(빠름) — 짧은 일의 4순위 예비(앞 AI 가 모두 실패할 때만). 상한 NV_LITE_MAX_CALLS(기본 5)."""
    return _nv(prompt, temperature, as_text, os.environ.get("NV_LITE_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b"),
               int(os.environ.get("NV_LITE_MAX_CALLS", "5") or 5), _nvl_calls, False, "NVIDIA 라이트닝", 60)


_nvv_calls = [0]


def nvidia_vl(prompt, images_b64, temperature=0.2, as_text=False):
    """슈퍼-VL-120B(이미지 읽기) — 2026-12-13 승인: 경쟁사 공개 이벤트 배너 주 1회 판독. 상한 NV_VL_MAX_CALLS(기본 5)."""
    return _nv(prompt, temperature, as_text, os.environ.get("NV_VL_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b"),
               int(os.environ.get("NV_VL_MAX_CALLS", "5") or 5), _nvv_calls, False, "NVIDIA 슈퍼VL", 180, images=images_b64)


_exa_calls = [0]
_exa_last = [0.0]
_exa_dead = [False]  # 2026-12-05: 시간 초과가 매일 반복 → 한 번 막히면 그 실행에선 더 기다리지 않는다


def exaone_chat(prompt, temperature=0.3, as_text=False):
    """LG EXAONE(3순위, 무료·느림) -> JSON 또는 원문. 키·주소·모델·상한이 없거나 실패하면 None.
    무료 한도: 초당 1회·분당 60회·하루 86,400회 → 호출 간격 1.2초, 429면 retry-after 만큼 한 번 기다렸다 재시도."""
    return None  # 2026-12-16 사용자 결정: 무료 AI 사용에서 EXAONE 제외(시간 초과 반복). 다시 쓰려면 이 줄만 지운다.
    tok = os.environ.get("EXAONE_API_KEY")
    base = (os.environ.get("EXAONE_BASE_URL") or "https://api.exaone.ai/v1").rstrip("/")  # 공식 문서: OpenAI 호환 /v1/chat/completions
    mdl = os.environ.get("EXAONE_MODEL") or "k-exaone_v2.5"
    cap = int(os.environ.get("EXAONE_MAX_CALLS", "20") or 20)
    if not (tok and base.startswith("https://") and mdl) or _exa_calls[0] >= cap or _exa_dead[0]:
        return None
    url = base if base.endswith("/chat/completions") else base + "/chat/completions"
    _exa_calls[0] += 1
    for attempt in (1, 2):
        wait = 1.2 - (time.time() - _exa_last[0])
        if wait > 0:
            time.sleep(wait)
        _exa_last[0] = time.time()
        try:
            text = _chat(url, tok, mdl, prompt + ("" if as_text else "\n\n반드시 위에서 정한 형식의 JSON 하나만 출력."), temperature, True,
                         timeout=int(os.environ.get("EXAONE_TIMEOUT", "30") or 30))  # 긴 글(제안서 절)은 워크플로에서 늘림
            print(f"[AI 4순위] EXAONE 사용 ({_exa_calls[0]}/{cap})")
            USED.append(("EXAONE", True, ""))
            if as_text:
                return text
            m = re.search(r"\{.*\}", text or "", re.S)
            return json.loads(m.group(0) if m else text)
        except Exception as e:  # noqa: BLE001
            if attempt == 1 and str(e).startswith("429"):
                time.sleep(2)
                continue
            if "timed out" in str(e).lower() or isinstance(e, TimeoutError):
                _exa_dead[0] = True
            print(f"[AI 4순위] EXAONE 실패: {mask(str(e))[:120]}")
            USED.append(("EXAONE", False, str(e)[:40]))
            return None


GROQ_API = "https://api.groq.com/openai/v1/chat/completions"
_groq_calls = [0]


def groq_chat(prompt, temperature=0.3, as_text=False):
    """Groq(3순위, 무료 등급) -> JSON 또는 원문. 키(GROQ_API_KEY)·상한이 없거나 실패하면 None. 공개 자료 호출에서만 불린다."""
    tok = os.environ.get("GROQ_API_KEY")
    cap = int(os.environ.get("GROQ_MAX_CALLS", "60") or 30)
    if not tok or _groq_calls[0] >= cap:
        return None
    _groq_calls[0] += 1
    try:
        r = _chat(GROQ_API, tok, os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b"), prompt, temperature, as_text, timeout=60)
        print(f"[AI 3순위] Groq 사용 ({_groq_calls[0]}/{cap})")
        USED.append(("Groq", True, ""))
        return r
    except Exception as e:  # noqa: BLE001
        print(f"[AI 3순위] Groq 실패: {mask(str(e))[:120]}")
        USED.append(("Groq", False, str(e)[:40]))
        return None


GHM_API = "https://models.github.ai/inference/chat/completions"
GHM_OLD = "https://models.inference.ai.azure.com/chat/completions"
_ghm_calls = [0]


def gh_models(prompt, temperature=0.3, as_text=False):
    """GitHub Models(무료) 호출 -> JSON 또는 원문. 토큰·상한이 없으면 None."""
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_MODELS_TOKEN")
    cap = int(os.environ.get("GH_MODELS_MAX_CALLS", "8") or 8)
    if not tok or _ghm_calls[0] >= cap:
        return None
    _ghm_calls[0] += 1
    try:
        try:
            r = _chat(GHM_API, tok, os.environ.get("GH_MODELS_MODEL", "openai/gpt-4.1-mini"), prompt, temperature, as_text,
                      {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
        except Exception as e1:  # noqa: BLE001  - 예전 주소(같은 토큰)로 한 번 더
            try:
                r = _chat(GHM_OLD, tok, "gpt-4o-mini", prompt, temperature, as_text)
            except Exception:  # noqa: BLE001  - 예전 주소가 없어졌으면 새 주소 오류를 남긴다
                raise RuntimeError(f"{str(e1)[:80]}") from None
        print(f"[시험] GitHub Models 사용 ({_ghm_calls[0]}/{cap})")
        USED.append(("GitHub Models", True, ""))
        return r
    except Exception as e:  # noqa: BLE001
        print(f"[시험] GitHub Models 실패: {str(e)[:120]}")
        USED.append(("GitHub Models", False, str(e)[:40]))
        return None


def last_provider():
    """가장 최근에 성공한 AI 이름(결과에 '어느 AI가 썼는지' 기록용, 2026-12-20). 없으면 ""."""
    for name, ok, _ in reversed(USED):
        if ok:
            return name
    return ""


def generate_json(prompt, files=None, temperature=0.3, retries=3, as_text=False, public=False, long=None):
    """prompt(문자열) + files[(mime, bytes)] -> 파싱된 JSON(as_text=True 면 마크다운 등 원문). 실패 시 예외.
    public=True: 공개 자료만 담긴 호출 - Gemini 실패 시 예비 AI 로 한 번씩 더(파일 첨부 호출은 제외).
    2026-12-16 배치(사용자 결정, EXAONE 제외): 짧은 일 = Workers AI → Groq → NVIDIA 라이트닝 → OpenAI,
    긴 한국어 글(as_text 또는 long=True) = Groq → Workers AI → NVIDIA 라이트닝 → OpenAI."""
    long = as_text if long is None else long
    # 2026-12-20 사용자 지시: Gemini 무료 사용량이 AI 스튜디오 사용으로 소진될 수 있어, 공개 자료 호출은 다른 무료 AI 를 먼저 쓰고
    # Gemini 는 마지막 예비로 둔다(AI_ORDER=gemini_first 로 되돌릴 수 있음). 내부 자료·파일 첨부 호출은 예전처럼 Gemini 만.
    chain = (groq_chat, cf_ai, nvidia_lite, openai_chat) if long else (cf_ai, groq_chat, nvidia_lite, openai_chat)  # 2026-12-16 EXAONE 제외(사용자 결정)
    others_first = public and not files and os.environ.get("AI_ORDER", "others_first") != "gemini_first"
    if others_first:
        for fb in chain:
            try:
                r = fb(prompt, temperature, as_text)
            except Exception as e:  # noqa: BLE001
                USED.append((getattr(fb, "__name__", "AI"), False, mask(str(e))[:40]))
                r = None
            if r is not None:
                return r
    try:
        if not key():
            raise RuntimeError("GEMINI_API_KEY 없음")
        r = _gemini(prompt, files, temperature, retries, as_text)
        USED.append(("Gemini", True, ""))
        return r
    except Exception as e:
        USED.append(("Gemini", False, mask(str(e))[:40]))
        if public and not files and not others_first:
            for fb in chain:
                r = fb(prompt, temperature, as_text)
                if r is not None:
                    return r
        raise e


def _gemini(prompt, files=None, temperature=0.3, retries=3, as_text=False):
    parts = [{"text": prompt}]
    for mime, data in files or []:
        parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(data).decode()}})
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": temperature, "responseMimeType": "text/plain" if as_text else "application/json"}}
    for attempt in range(retries + 1):
        wait = MIN_INTERVAL - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            res = _http(f"{API}/{model()}:generateContent?key={key()}", body)
            text = "".join(p.get("text", "") for p in res["candidates"][0]["content"]["parts"] if not p.get("thought"))
            return text if as_text else json.loads(text)
        except HTTPError as e:
            if e.code == 429 and attempt < retries:
                msg = e.read()[:400].decode("utf-8", "replace")
                if "quota" in msg.lower() and _fallbacks:  # 일일 무료 한도 소진 - 한도가 따로인 다른 모델로
                    _model[0] = _fallbacks.pop(0)
                    continue
                time.sleep(30)  # 분당 한도 - 잠시 쉬고 재시도
                continue
            if e.code in (500, 503) and attempt < retries:  # 일시 과부하 - 바로 다른 모델로 넘기고, 없으면 잠시 뒤 재시도
                if _fallbacks:
                    _model[0] = _fallbacks.pop(0)
                    time.sleep(3)
                else:
                    time.sleep(10 * (attempt + 1))
                continue
            raise RuntimeError(mask(f"HTTP {e.code}: {e.read()[:200]!r}"))
        except (TimeoutError, OSError) as e:  # 2026-11-29: 응답 시간 초과가 잦음 - 다른 flash 모델로 넘기고 재시도
            if isinstance(e, HTTPError):
                raise
            if attempt < retries:
                if _fallbacks:
                    _model[0] = _fallbacks.pop(0)
                continue
            raise RuntimeError(f"응답 시간 초과: {type(e).__name__}")
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            if attempt < retries:
                continue
            raise RuntimeError(f"응답 해석 실패: {e}")
