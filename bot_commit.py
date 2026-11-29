#!/usr/bin/env python3
"""
자동 수집·배포가 비공개 저장소에 올리는 커밋을 GitHub 서명 커밋(Verified)으로 만든다.

  cd <저장소>; git add ...; python bot_commit.py "커밋 메시지"

- 스테이지된 변경을 GitHub GraphQL createCommitOnBranch 로 올린다 → GitHub 가 서명해 'Verified' 로 표시된다.
- 토큰은 그 저장소 origin 주소(x-access-token:...@github.com)에서 읽고, 어디에도 찍지 않는다.
- 실패하면(권한·크기·충돌) 종료 코드 1 → 호출한 쪽이 예전 방식(git commit + push)으로 이어 간다.
- 성공하면 로컬을 원격 최신으로 맞춘다(뒤 단계가 같은 저장소에 또 커밋해도 어긋나지 않게).
"""
import base64
import json
import re
import subprocess
import sys
from urllib.request import Request, urlopen

MAX_BYTES = 30 * 1024 * 1024  # 요청 하나에 실을 최대 크기(넘으면 예전 방식)


def git(*a, raw=False):
    r = subprocess.run(["git", *a], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError("git " + a[0] + " 실패")
    return r.stdout if raw else r.stdout.decode("utf-8", "replace").strip()


def main(msg):
    url = git("remote", "get-url", "origin")
    m = re.match(r"https://(?:[^:@/]+:)?([^@/]+)@github\.com/([^/]+/[^/.]+?)(?:\.git)?$", url)
    if not m:
        print("서명 커밋 건너뜀: 토큰 주소 형식 아님"); return 1
    tok, repo = m.group(1), m.group(2)
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    st = git("diff", "--cached", "--name-status", "--no-renames", "-z", raw=True).decode("utf-8").split("\0")
    adds, dels, size = [], [], 0
    for code, path in zip(st[0::2], st[1::2]):
        if not path:
            continue
        if code.startswith("D"):
            dels.append({"path": path})
        else:
            data = git("show", f":{path}", raw=True)
            size += len(data)
            adds.append({"path": path, "contents": base64.b64encode(data).decode()})
    if not adds and not dels:
        print("변경 없음"); return 0
    if size > MAX_BYTES:
        print(f"서명 커밋 건너뜀: 변경 크기 {size // 1048576}MB"); return 1
    git("fetch", "-q", "origin", branch)
    head = git("rev-parse", "FETCH_HEAD")
    head_line, _, body = msg.partition("\n")
    q = ("mutation($i:CreateCommitOnBranchInput!){createCommitOnBranch(input:$i){commit{oid}}}")
    inp = {"branch": {"repositoryNameWithOwner": repo, "branchName": branch}, "expectedHeadOid": head,
           "message": {"headline": head_line[:200], "body": body.strip()},
           "fileChanges": {"additions": adds, "deletions": dels}}
    req = Request("https://api.github.com/graphql", data=json.dumps({"query": q, "variables": {"i": inp}}).encode(),
                  headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json", "User-Agent": "vs-insight-bot"})
    try:
        with urlopen(req, timeout=120) as r:
            res = json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        print("서명 커밋 실패:", type(e).__name__, getattr(e, "code", "")); return 1
    oid = (((res.get("data") or {}).get("createCommitOnBranch") or {}).get("commit") or {}).get("oid")
    if not oid:
        why = "; ".join(str(x.get("type") or x.get("message", ""))[:60] for x in res.get("errors") or [])
        print("서명 커밋 실패:", why or "응답 없음"); return 1
    git("fetch", "-q", "origin", branch)
    git("reset", "-q", "--hard", "FETCH_HEAD")
    print(f"서명 커밋 완료(Verified): {oid[:7]} · 파일 {len(adds)}개 추가/수정 · {len(dels)}개 삭제")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "bot update"))
    except Exception as e:  # noqa: BLE001
        print("서명 커밋 실패:", type(e).__name__); sys.exit(1)
