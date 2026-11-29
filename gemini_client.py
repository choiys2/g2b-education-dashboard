#!/usr/bin/env python3
"""
Gemini API 공용 호출부(배포 과정 전용, 키: 환경변수 GEMINI_API_KEY).

- 최신 flash 계열 모델을 자동 선택(모델명이 바뀌어도 동작)
- JSON 응답 강제(responseMimeType), 파일(PDF 등)은 inline_data 로 첨부
- 무료 등급 분당 호출 제한을 넘지 않게 호출 사이 간격을 둔다(MIN_INTERVAL)
- 2순위(2026-11-29): Gemini 가 실패하면 public=True(공개 자료만 담긴 호출)일 때에 한해 GitHub Models(무료, 워크플로 토큰)로
  한 번 더 시도한다. 실행당 상한 GH_MODELS_MAX_CALLS(기본 8). 내부 자료 호출(public=False 기본)은 절대 넘기지 않는다.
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
    name = "models/gemini-2.5-flash"
    try:
        ms = _http(f"{API}/models?key={key()}&pageSize=200").get("models", [])
        cands = [m["name"] for m in ms if "generateContent" in m.get("supportedGenerationMethods", [])
                 and "flash" in m["name"] and not re.search(r"lite|image|tts|live|exp|preview|thinking|audio", m["name"])]
        ver = lambda n: float((re.search(r"gemini-(\d+(?:\.\d+)?)", n) or [0, 0])[1] or 0)
        if cands:
            ranked = sorted(set(cands), key=ver, reverse=True)
            name = ranked[0]
            _fallbacks[:] = ranked[1:4]
    except Exception:
        pass
    _model[0] = name
    return name


GHM_API = "https://models.github.ai/inference/chat/completions"
_ghm_calls = [0]


def gh_models(prompt, temperature=0.3, as_text=False):
    """GitHub Models(무료) 호출 -> JSON 또는 원문. 토큰·상한이 없으면 None."""
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_MODELS_TOKEN")
    cap = int(os.environ.get("GH_MODELS_MAX_CALLS", "8") or 8)
    if not tok or _ghm_calls[0] >= cap:
        return None
    _ghm_calls[0] += 1
    body = {"model": os.environ.get("GH_MODELS_MODEL", "openai/gpt-4.1-mini"), "temperature": temperature,
            "messages": [{"role": "user", "content": prompt + ("" if as_text else "\n\n반드시 JSON 객체 하나만 출력.")}]}
    if not as_text:
        body["response_format"] = {"type": "json_object"}
    req = Request(GHM_API, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Accept": "application/json",
                                                                    "Authorization": f"Bearer {tok}"})
    try:
        with urlopen(req, timeout=90) as r:
            text = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
        print(f"[AI 2순위] GitHub Models 사용 ({_ghm_calls[0]}/{cap})")
        return text if as_text else json.loads(text)
    except Exception as e:  # noqa: BLE001
        print(f"[AI 2순위] 실패: {getattr(e, 'code', type(e).__name__)}")
        return None


def generate_json(prompt, files=None, temperature=0.3, retries=3, as_text=False, public=False):
    """prompt(문자열) + files[(mime, bytes)] -> 파싱된 JSON(as_text=True 면 마크다운 등 원문). 실패 시 예외.
    public=True: 공개 자료만 담긴 호출 - Gemini 실패 시 GitHub Models 로 한 번 더(파일 첨부 호출은 제외)."""
    try:
        if not key():
            raise RuntimeError("GEMINI_API_KEY 없음")
        return _gemini(prompt, files, temperature, retries, as_text)
    except Exception as e:
        if public and not files:
            r = gh_models(prompt, temperature, as_text)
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
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            if attempt < retries:
                continue
            raise RuntimeError(f"응답 해석 실패: {e}")
