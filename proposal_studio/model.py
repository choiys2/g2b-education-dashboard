#!/usr/bin/env python3
"""사업 모델 — 숫자를 한 곳에서 계산한다(2026-12-24, playbook §25). 규칙 기반, AI 호출 0.

모델 파일(JSON):
  {"items": [
     {"key":"n_people","label":"연수 대상","value":1000,"unit":"명"},
     {"key":"per_round","label":"회차당 인원","expr":"n_people / n_rounds","unit":"명","note":"균등 배정 가정"} ],
   "watch": [{"key":"n_people","regex":"(\\\\d{1,3}(?:,\\\\d{3})+)\\\\s*명"}]}

- 본문에 {{key}} 를 쓰면 apply() 가 값으로 바꾼다(정수는 천 단위 쉼표, 소수는 소수점 1자리).
- table() 은 '항목·산식·값·비고' 표 블록을 만든다(산식 쪽 = 정교성 증거).
- check() 는 본문에 직접 쓴 숫자가 모델 값과 다르면 알린다(watch 의 regex, 첫 번째 묶음이 숫자).
"""
import ast
import json
import math
import re
from pathlib import Path

_FUNCS = {"ceil": math.ceil, "floor": math.floor, "round": round, "min": min, "max": max}
SKIP = ("type", "src", "icon", "cols", "widths", "center", "ratio", "height", "on", "alt", "html", "images", "dividers", "icon_svg")


def _eval(node, env):
    if isinstance(node, ast.Expression):
        return _eval(node.body, env)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.Name):
        if node.id not in env:
            raise KeyError(node.id)
        return env[node.id]
    if isinstance(node, ast.BinOp):
        a, b = _eval(node.left, env), _eval(node.right, env)
        ops = {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b, ast.Div: lambda: a / b, ast.FloorDiv: lambda: a // b, ast.Pow: lambda: a ** b}
        for t, f in ops.items():
            if isinstance(node.op, t):
                return f()
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_eval(node.operand, env)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
        return _FUNCS[node.func.id](*[_eval(a, env) for a in node.args])
    raise ValueError("허용되지 않는 식")


def load(src):
    m = json.loads(Path(src).read_text(encoding="utf-8")) if not isinstance(src, dict) else dict(src)
    env = {}
    for it in m["items"]:
        if "expr" in it:
            it["value"] = _eval(ast.parse(it["expr"], mode="eval"), env)
        env[it["key"]] = it["value"]
    m["env"] = env
    m["text"] = {it["key"]: item_fmt(it) for it in m["items"]}
    return m


def item_fmt(it):
    """비율(0~1, fmt:pct)은 퍼센트로, 나머지는 fmt() 로."""
    v = it["value"]
    if it.get("fmt") == "pct":
        return f"{v * 100:g}%"
    return fmt(v)


def fmt(v):
    if isinstance(v, float) and abs(v - round(v)) > 1e-9 and abs(v) < 100:
        return f"{v:,.1f}"
    return f"{int(round(v)):,}"


_PH = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")


def _sub(x, env, miss):
    if isinstance(x, str):
        def r(m):
            k = m.group(1)
            if k not in env:
                miss.add(k)
                return m.group(0)
            return env[k]
        return _PH.sub(r, x)
    if isinstance(x, list):
        return [_sub(v, env, miss) for v in x]
    if isinstance(x, dict):
        return {k: (v if k in SKIP else _sub(v, env, miss)) for k, v in x.items()}
    return x


def apply(doc, model):
    miss = set()
    out = _sub(doc, model["text"], miss)
    return out, sorted(miss)


def table(model, keys=None, title="운영 규모 산식"):
    rows = []
    for it in model["items"]:
        if keys and it["key"] not in keys:
            continue
        expr = it.get("expr")
        rows.append([it["label"], expr_text(it, model) if expr else "공고·보도 기준", item_fmt(it) + (it.get("unit") or ""), it.get("note", "")])
    return {"type": "table", "title": title, "head": ["항목", "산식", "값", "비고"], "widths": ["22%", "34%", "14%", "30%"], "center": [2], "rows": rows}


def expr_text(it, model):
    labels = {i["key"]: i["label"] for i in model["items"]}
    names = {"ceil": "올림", "floor": "내림", "round": "반올림", "min": "최소", "max": "최대"}
    t = re.sub(r"[A-Za-z_][A-Za-z0-9_]*", lambda m: labels.get(m.group(0)) or names.get(m.group(0), m.group(0)), it["expr"])
    return t.replace("*", "×").replace("/", "÷")


def check(doc, model, add):
    """본문 직접 숫자 ↔ 모델 값 대조(watch)."""
    def texts(x):
        if isinstance(x, str):
            yield x
        elif isinstance(x, dict):
            for k, v in x.items():
                if k not in SKIP:
                    yield from texts(v)
        elif isinstance(x, list):
            for v in x:
                yield from texts(v)
    T = "\n".join(texts(doc.get("chapters", [])))
    for w in model.get("watch", []):
        val = model["env"][w["key"]]
        for m in re.finditer(w["regex"], T):
            got = float(m.group(1).replace(",", ""))
            ctx = T[max(0, m.start() - 40):m.end() + 40]
            if any(g in ctx for g in w.get("ignore", [])):
                continue
            if abs(got - val) > 1e-9:
                add("H", "숫자 불일치", f"{w['key']}: 본문 {m.group(1)} ≠ 모델 {fmt(val)} — '{T[max(0, m.start() - 12):m.end() + 6].strip()}'", "")
