#!/usr/bin/env python3
"""관리 탭 '👣 팀 방문' — 팀원이 오늘 다녀갔는지, 마지막으로 본 날. 사용자 지시 2026-12-27(관리 페이지만).

- 기록은 functions/api/visit.js 가 D1 에 암호화해 남긴다. 여기서는 읽을 열쇠를 관리 암호문 안에만 넣는다.
- 열쇠 = PBKDF2(ADMIN_PASSWORD). cf_pages_deploy.sh 가 같은 값을 서버 환경값 VISIT_KEY 로 넣는다(값은 로그에 남기지 않음).
"""
import base64
import hashlib
import os
import sys

SALT = b"vs-insight/visit/v1"


def key_b64(pw):
    return base64.b64encode(hashlib.pbkdf2_hmac("sha256", pw.encode(), SALT, 200_000, 32)).decode()


def build(sec):
    pw = os.environ.get("ADMIN_PASSWORD", "")
    if not pw:
        return "<p>데이터 준비 중</p>"
    body = (f"<div id='visitLog' data-vk='{key_b64(pw)}'><p id='vlSt' role='status' style='color:var(--muted);'>불러오는 중…</p><div id='vlBody'></div>"
            "<p style='color:var(--muted);font-size:12px;'>로그인한 계정 기준 · 최근 60일 · 날짜와 접속 시각만 기록(본 화면은 기록하지 않음) · 180일 뒤 삭제. 팀원에게 방문이 기록된다는 것을 알려 주세요.</p></div>")
    return sec("👣 팀 방문", "오늘 다녀간 팀원과 마지막으로 본 날", body)


if __name__ == "__main__":  # 배포 스크립트용: 열쇠만 표준출력으로(로그에 직접 찍지 말 것)
    sys.stdout.write(key_b64(os.environ["ADMIN_PASSWORD"]))
