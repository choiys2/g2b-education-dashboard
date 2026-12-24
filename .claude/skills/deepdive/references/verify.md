# 확인하는 눈

일한 에이전트가 놓친 것은 그 에이전트의 점검으로는 보이지 않는다. 그래서 「깊게」와 「가장 깊게」는 그 일의 과정을 모르는 다른 눈이 본다.

## 누가 보나

| 크기 | 누가 | 어떻게 부르나 |
|---|---|---|
| 작게 | 스스로 | 답을 내기 전에 보고의 말을 한 것과 한 줄씩 맞댄다 |
| 깊게 | 이 대화를 모르는 새 에이전트 | 하위 에이전트 기능이 있으면 그것으로 띄운다. 없으면 같은 도구를 새로 띄운다 |
| 가장 깊게 | 다른 도구 | Claude Code 에서 일했으면 Codex 가, Codex 에서 일했으면 Claude Code 가 본다 |

프로젝트의 규칙이 하위 에이전트나 다른 도구를 쓰기 전에 묻게 하면, 먼저 묻는다. 도구가 없어서 정해진 눈을 쓸 수 없으면 한 단계 낮은 눈으로 하고, 보고에 그렇게 적는다. 보기: 「다른 도구를 부를 수 없어서 새 에이전트가 확인했습니다.」

## 띄우는 법

지시문을 파일로 쓴 뒤 넘긴다. 읽기만 하게 띄운다.

```
# Codex 를 띄울 때 (지시문은 표준 입력으로 넘긴다)
codex exec --sandbox read-only --skip-git-repo-check < <지시문 파일>

# Claude Code 를 띄울 때
claude -p --permission-mode plan < <지시문 파일>
```

모델과 추론 등급은 프로젝트의 규칙이 정해 두었으면 그대로 따른다. 기본 모델이 거절되면 쓸 수 있는 모델을 적는다. Codex 는 `-m <모델>`, Claude Code 는 `--model <모델>` 이다. 플래그는 도구의 판에 따라 다를 수 있다. 안 되면 `--help` 로 확인한다.

## 넘기는 것과 넘기지 않는 것

- 넘긴다: 요청 원문(글자 그대로. 이 일에 걸려 있는 앞의 말씀도 그대로) · 결과물(파일의 경로, 파일이 없으면 답의 글 전체) · 연 자료의 목록(주소 · 경로). 장부가 있으면 장부의 경로.
- 넘기지 않는다: 일한 과정의 설명, 왜 이렇게 했는지의 변명, 내가 낸 결론의 요약. 확인하는 눈이 내 틀에 묶이면 내가 놓친 것을 똑같이 놓친다.

## 지시문

`{…}` 만 채워서 그대로 쓴다. 다른 말을 보태지 않는다.

```
You are checking someone else's finished work. You did not see how it was made. Do not trust its report; trust only what you open yourself.

The request, word for word (with any earlier words of the requester that still apply):
<<<
{요청 원문}
>>>

The result: {결과물의 경로, 또는 답의 글 전체}
What the worker says it opened: {연 자료의 목록, 또는 장부의 경로}

Do these five things, in order.

1. Requirements. Compare the request with the result. List anything that was asked for and is missing.

2. Decisive claims. Pick three to five claims that would change the conclusion, or the requester's choice, if they were wrong. Include claims that name no source. For each one, open the page, file, code or screen yourself; if the list does not have the original, look for it. Check that the source says this, in this context, under these conditions, in this version. Answer 맞음 / 다름 / 확인 못 함 and give the exact place you looked. If what the worker opened is a ledger, take the claims from its section "볼 것" and compare them with the evidence on each line; quotes on lines with an "원문" were already found in that saved original by a tool, so check instead whether they were read correctly.

3. Conditions. If the result adopts a named concept, method, standard or tool, or judges by one, take each condition it states and apply it to the result itself, not to what the report claims.

4. Words against work. List each place where the wording is stronger than what was opened supports (for example "확인했다", "전부", "~ 기반", "참고했다"), each disagreement between sources that was left unresolved, and each part written as if it came from a source when it did not.

5. Play the requester. Read the request again as the person who wrote it, then look at the result closely. Name up to three things that person would push back on first, the most serious first, and say what a deeper version would have done instead. Do not pad: fewer than three is fine.

Rules: this is read-only, so change nothing. Do not soften what you find. If everything holds, say so plainly, and say exactly what you checked and what you could not check. Answer in the language of the request, findings first, in under 300 words.
```

도구(`ledger.py count`)는 따온 문장이 받아 둔 원문에 있는지만 본다. 바르게 읽었는지는 확인하는 눈이 본다.

## 돌아온 것을 다루는 법

1. `다름` 이 나온 주장은 내가 다시 열어 본다. 내가 틀렸으면 결과물을 고친다.
2. 「말이 센 곳」은 말을 낮추거나, 그 말을 받칠 일을 마저 한다.
3. 「요청한 사람이 짚을 것」은 고칠 수 있으면 고친다. 못 고치면 보고의 「못 본 것」에 그대로 올린다.
4. 확인하는 눈이 틀렸다고 보면, 까닭을 실물로 보이고 보고에 적는다. 조용히 넘기지 않는다.
5. 보고에 누가 봤고, 무엇을 다시 열었고, 무엇을 찾았는지 한 줄로 적는다. 장부가 있으면 장부의 `## 확인` 에도 적는다.
