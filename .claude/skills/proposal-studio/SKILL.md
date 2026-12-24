---
name: proposal-studio
description: 제안요청서(RFP)와 자료를 받아 분석·기획·집필·디자인·점검까지 끝낸 제안서(본문 PDF·제안요약서·발표 슬라이드·점검 리포트)를 만드는 제안서 스튜디오. 사용자가 RFP·제안요청서·과업지시서를 올리거나 "제안서 만들어줘", "제안서 스튜디오" 라고 할 때 사용.
---

# 제안서 스튜디오 (장별 승인형)

> **표준안 ver2 우선(사용자 결정 2026-12-24)**: 양식·도식·글쓰기는 `visang-proposal-standard` 스킬을 먼저 따르고, 이 문서는 웹 도구·HWPX·점검·수주 후 실행 도구를 쓸 때 본다. 웹 도구에는 "표준안 ver2" 화면(도식 만들기·쪽 구성·글쓰기)이 있고 `{type:"fig",fig,text}` 블록으로 절에 들어간다.

엔진: `proposal_studio/` (spec.py 분석 · render.py 디자인 · qa.py 점검 · studio.py 일괄 실행). 집필은 **Claude(이 채팅)** 가 한다.
사용자 결정(2026-11-28): 집필 AI = Claude만 · 테마는 실행마다 고름(테마는 계속 추가) · 산출물 4종 · AI 이미지 사용(매번 사전 승인) · 제안사는 실행마다 선택 · 결과는 관리 탭 '📝 제안서 스튜디오'.

## 웹 도구(아티팩트)와 이어 쓰기
사용자 결정(2026-11-28): 혼합형. 웹 도구 = RFP 업로드·분석·1차 기획·골격·절별 AI 초안·테마·점검·HTML 내보내기, 채팅 = 긴 본문 정밀 집필·최종 PDF.
- 원본: `proposal_studio/artifact/app.html` → `python -m proposal_studio.build_artifact <출력.html>` 로 테마·패턴·문서 CSS·플레이북 요약을 주입해 같은 URL 로 재게시. 주소는 비공개 저장소 `config/links.json` 의 `proposal_studio` 키(공개 저장소에 적지 않음).
- 저장소(ArtifactData): `projects/<pid>`(제목·제안사·테마·장 구성) · `projects/<pid>/data/{rfp,spec,plan,qa}`({spec:…},{plan:…},{qa:…}) · `projects/<pid>/sections/<절id>`({id,title,pattern,pages,status}) · `library/<key>`(회사 자료).
- 채팅에서 이어받기: 위 문서를 읽어 `spec.json`·`plan.json`·`proposal.json`(project.chapters + sections 를 조립, crossref 는 spec.eval+plan.answers)으로 실행 폴더를 만들고 `studio make` → 결과 점수를 `data/qa` 에, 고친 절은 `sections/<id>` 에 다시 쓴다(if_version 필수).

## 집필 전에 반드시 읽기
`proposal_studio/knowledge/playbook.md` — 평가 구조(협상적격 85%, 누락=최하점, 모호표현=불가능, 가격 산식), 앞부분 구성(조견표·제안내용 요약), 개조식 문체(■ 가. → ○ → - ~함), Key Point·표 해설·※ 출처, 위험·품질·성과·강사 관리 장치, 컨소시엄·발표 규칙.
과거 제안서·경쟁사 분석 메모는 비공개 영역(실행 폴더 `study/`)에만 둔다. 담당자 연락처 등 개인정보는 옮기지 않는다.

## 0. 시작 — 한 번에 묻기 (AskUserQuestion, 최대 4문항)
1. 주관 제안사(라이브러리 `proposals/library/*.json` 목록 + "새 회사") — RFP가 공동수급 불허면 단독만 가능하다고 함께 알린다.
2. 테마(복수 선택 가능): `python -m proposal_studio.studio themes` 결과로 선택지 구성.
3. 산출물(기본 4종 모두), 4. 사용자만 아는 사실(예산·차별화 자산·확정 강사 등) 중 빠진 것.

실행 폴더: 비공개 저장소에 접근 가능하면 `_private/proposals/studio/<YYYY-MM-DD>_<짧은사업명>/`, 아니면 scratchpad 아래 같은 이름. **공개 저장소(이 저장소)에는 RFP·제안서 내용·회사 재무·강사 정보를 절대 커밋하지 않는다.**

## 1단계(승인 ①) — RFP 분석 · 목차 · 전략 · 쪽수 배분
0. 자료 위치: 사용자 Google Drive 제안서 폴더(사용자 제공, 2026-11-28). 하위에 사업별 폴더(최종 RFP·공고문·우리 제안서·경쟁사 제안서), 회사 증빙(신용·재무·실적증명), 인력 증빙.
   **인력 증빙(졸업·자격·4대보험 등 개인정보)은 열지 않는다** — 파일명 목록으로만 관리하고 증빙 편에 원본 첨부를 안내.
   RFP 가 '초안/(안)'이면 같은 폴더에서 '본공고·최종'을 먼저 찾는다. 둘 다 있으면 `python -m proposal_studio.spec diff <초안> <최종> <실행폴더>/rfp_diff.json` → 1차 패키지에 '초안 대비 변경' 쪽이 자동으로 들어간다.
1. `python -m proposal_studio.studio analyze <RFP> <실행폴더>` → `rfp.txt`, `spec_auto.json`.
2. `rfp.txt` **전문을 끝까지** 읽고 `spec.json` 확정(아래 형식). 자동 검출과 다르면 RFP 원문이 우선.
3. 기획안을 대화에 표로 제시:
   - 자격·규정 위험(공동수급·자사인력·실적·신용등급 점수 환산) — 제출 불가 사유는 맨 위 🔴.
   - RFP 안의 모순·미확정 수치(질의 대상).
   - 승부 메시지 3개(Win theme)와 배점별 공략 포인트(배점표 각 심사기준 → 어느 절·어떤 증거로 답하는지).
   - 쪽수 배분: 한도 × (배점 비중) 기준, 일반현황·증빙은 한도 밖인지 RFP 문구로 판단.
   - 전략 아이디어 5~10개(후보) → index.json `ideas` 에 기록.
4. 기획은 `plan.json`(형식은 gate1.py 머리말)에 쓰고 → `python -m proposal_studio.scaffold <실행폴더> --lib <회사.json> --theme <테마>`(배점 비례 쪽수 + 표준 절 패턴 골격) → `python -m proposal_studio.gate1 <실행폴더> --theme <테마>` 로 '1차승인패키지.pdf' 자동 생성.
5. **승인 받기 전 2단계로 넘어가지 않는다.**

## 2단계(승인 ②) — 장별 집필
- 골격의 `[작성]`(Claude 가 채움)·`[확인]`(사람이 줄 사실)을 장 단위로 없앤다. 점검 리포트의 **작성 진행률**이 100%, 높음 0건이 목표.
- 장(Ⅰ~Ⅳ…) 하나씩 `proposal.json` 에 쓰고 → `studio make` → 점검 결과와 핵심 쪽 미리보기를 보여주고 승인받는다.
- 집필 규칙(품질 보장 핵심):
  - 모든 페이지 = `heading` 1개 + 첫 블록 `lead`(이 쪽의 한 문장 주장) + 근거 블록(표·수치·도식) 1개 이상. 글만 있는 페이지 금지.
  - 배점표의 **심사기준 문장 하나하나**가 어느 페이지에서 답해지는지 `eval` 로 표시(점수판에서 추적).
  - RFP 문구를 그대로 받아쓰기 금지 — RFP 요구 → 우리 방법 → 수치 목표 → 증거 순서.
  - 계량화: 회수·인원·기간·비율·만족도 목표는 숫자로. 모호표현(~할 수 있다·가능하다·고려 중·노력하겠다) 금지.
  - **사실을 지어내지 않는다.** 회사 연혁·실적·재무·인력·강사·사진은 라이브러리/사용자 자료에서만. 없으면 `[확인] 항목명` 으로 남겨 점검에서 걸리게 한다.
  - 강사 실명·사진은 사용자 자료에 있을 때만. 외부 인물 사진을 웹에서 가져오지 않는다(초상권).
  - 통계 인용은 출처·기준연도를 `note` 에.
  - 문체는 개조식: `headbar`(■ 가. 소제목) → `bullets` 항목(○ 주장, sub 에 - 근거 ~함/~임). 절마다 표 아래 `summary`(명사형 사실 한 줄)와 `note`(※ 기준·출처·한계)를 둔다. 영문 라벨·이모지·슬로건형 제목 금지 — playbook §8 "사람이 쓴 제안서처럼" 을 반드시 따른다.
  - 조견표(`crossref`: 평가항목·배점·본 제안 요지·절)는 scaffold 가 만들고 렌더러가 쪽 번호를 계산한다 — 요지 문장은 plan.answers 를 다듬어 채운다.
- 한 페이지가 넘치면(점검의 '페이지 넘침') 블록을 다음 페이지로 나누거나 문장을 줄인다 — 글자 크기를 줄이지 않는다.

## 3단계(승인 ③) — 디자인·이미지·최종 산출물
1. AI 이미지: 표지·장 간지용만. 우선순위 ① **Genspark(사용자 유료 구독 — 추가 비용 0)**: `proposal_studio/knowledge/image_prompts.md` 의 프롬프트를 사업·테마에 맞춰 채워 사용자에게 주고, 사용자가 받은 PNG 를 채팅에 올리면 실행폴더 `img/` → `meta.images.cover` 에 넣는다. ② Gemini 무료 등급 버튼 실행(`proposal_images.yml`, 실행당 5·월 30장, 결제 꺼진 키 전제). ③ Canva `generate-image`(무료 횟수 안, 요청 문장은 사용자 원문 그대로 넘어가므로 장면 문장을 사용자에게 받아서). 유료 과금이 생길 수 있는 경로는 실행 전에 승인.
2. `summary`(제안요약서, 보통 8~12쪽)와 `slides`(발표 시간 분당 0.8장 내외, 각 장 `notes` 에 발표 대본)를 **직접 작성**한다(자동 추출은 대체용).
3. `python -m proposal_studio.studio make <실행폴더> --themes <선택테마들>` → 테마별 본문·요약서·발표 PDF + 점검리포트.
4. 제출 기준: 점검 **90점 이상 & 높음 0건**. 미달이면 고치고 다시 make.
5. `proposals/studio/index.json` 의 `runs` 에 한 줄 추가/갱신(date,title,client,bidder,themes,formats,status,score,H,M,pages,page_limit,path,files) → 비공개 저장소 커밋. 관리 탭에 자동 반영.
6. 사용자에게: 파일 경로, 점수, 남은 [확인] 항목, 질의할 RFP 모순을 짧게 보고. 비공개 저장소에 못 올렸으면 그렇게 말한다.

## spec.json 형식
```json
{"rfp": {"title": "", "client": "", "due": "", "budget": ""},
 "page_limit": 100, "vague_banned": true,
 "toc":  [{"id": "3.1", "title": "특강 기획 전략", "must": ["현황 분석", "6개 영역"]}],
 "eval": [{"item": "프로그램 개발", "points": 20, "criteria": ["..."], "sections": ["3.1"]}],
 "must": [{"id": "M1", "text": "영역별 세부 주제 2개 이상", "keywords": ["세부 주제"], "sections": ["3.1"]}],
 "numbers": [{"label": "지원 학교 수", "value": 200, "unit": "개교", "pattern": "(?:총|전국|규모)\\s*[^\\d\\n]{0,8}?(\\d[\\d,]*)\\s*개교"}],
 "forbid":  [{"pattern": "공동수급|컨소시엄", "why": "공동수급 불허"}],
 "risks": ["..."]}
```
`toc.id` 와 `proposal.json` 절 `id` 를 같게 맞춘다(대응표가 이것으로 매칭).
`numbers.pattern` 은 **총량 표현**(총·전국·규모 N…)만 잡게 쓴다 — 'N개교 이상 묶음' 같은 다른 숫자를 잡으면 오탐. `chapters`(장 번호·제목), `joint_bid`(허용 여부·구성원 수·최소 지분), `alloc`(절별 쪽수 직접 지정)도 둘 수 있다.

## proposal.json 형식
```json
{"meta": {"title": "줄바꿈은 \\n", "subtitle": "", "client": "", "bidder": "", "date": "", "short": "바닥글", "theme": "story", "images": {"cover": "img/cover.png"}},
 "chapters": [{"no": "Ⅲ", "title": "사업 수행 계획", "sections": [
   {"id": "3.1", "no": "01", "title": "특강 기획 전략", "pages": [
     {"heading": "쪽 제목", "icon": "✎", "eval": "프로그램 개발(20점)", "evidence": false, "blocks": [ ... ]}]}]}],
 "summary": [{"stitle": "", "chlabel": "", "heading": "", "blocks": []}],
 "slides":  [{"title": "", "chlabel": "", "heading": "", "blocks": [], "notes": "발표 대본"}]}
```
블록(`type`): `lead{text}` · `headbar{text}` · `pill{text}` · `bullets{title?,items:[str|{text,sub}]}` · `table{title?,head,rows,widths?,center?,note?,unit?}` · `kv{rows}` · `cards{cols,items:[{icon,tag,title,body}]}` · `kpis{items:[{value,unit,label,note}]}` · `process{steps:[{title,body}]}` · `gantt{cols,rows:[{label,on:[1..],alt?}],note?}` · `lesson{meta,sessions:[{title,goal,rows:[[단계,시간,활동,키워드]]}]}` · `images{cols,height,items:[{src?,caption,placeholder?}]}` · `callout{title?,text}` · `columns{ratio,cols:[[블록..],[블록..]]}` · `org{root,root_sub,teams:[{title,body}]}` · `matrix{head,rows}` · `spacer{h}`.
글자 안 `**굵게**`, `==형광펜==` 만 서식으로 바뀐다. `evidence: true` 쪽은 쪽수 한도 계산에서 빠진다(증빙·별지).
A4 한 쪽 적정 분량: 블록 4~6개, 표 행 12개 이하, 수업안 1차시(4~5행) 2개까지.

## 표준 절 패턴 (`proposal_studio/patterns.json`)
일반현황·조직·실적·목적·인력·기획·수요/매칭·운영·성과·일정·품질·보안·비상 + 기본형. RFP 목차 제목을 정규식으로 매칭해 쪽 골격을 깐다. 새 사업 유형(연구용역·플랫폼 구축 등)이 나오면 패턴을 추가한다 — 엔진 수정 없이 세트가 늘어난다.

**§21 벤치마크 패턴(2026-12-24, 패턴 자동 포함·qa 점검)**: 사업 이해 패턴에 '전년·선행 대비 변화표'·'단계별 성공 조건과 위험' 쪽, 프로그램 패턴에 '강좌(묶음)별 상세 — 핵심질문·연수방법 비율(%)·분반·자료', 성과 패턴에 '이수 대책: 사유 → 대책', 새 `extra` 패턴 '추가 제안'(평가표 밖 가산 가치). `qa`(win_check.structure)가 위 5종이 문서에 없으면 알린다. 근거 데이터가 없으면 가설로 표시하고 `[확인]`을 남긴다.

## 회사 라이브러리 (`proposals/library/<회사>.json`, 비공개)
`{"name","ceo","founded","address","biz","history":[[연월,내용]],"finance":{"2023":{...}},"credit":{"grade","valid_until","file"},"projects":[{"name","period","client","amount","result"}],"staff":[{"role","name","career_years","quals"}],"lecturers":[{"area","name","title","photo"}],"assets":{"logo":"","certs":[]}}`
Google Drive 폴더가 연결되면 과거 제안서에서 이 형식으로 추출해 채운다(연결 전엔 사용자 업로드·Canva 원본에서).

## 테마 추가
`proposal_studio/themes.json` 에 항목 하나(색 토큰 13개 + deco: hills|grid|waves|dots). 템플릿은 `templates/doc.html.j2` 하나뿐 — 새 블록이 필요하면 거기에 매크로를 추가하고 이 문서 블록 목록도 갱신.

## 2026-11-30 고도화 — 전략·한글·라이브러리 (채팅에서 쓰는 명령)
- **입찰 전략 묶음**: `python -m proposal_studio.bid_intel one "<사업명>" "<발주기관>" [예산원]` → 예상 경쟁사·낙찰률·기관 맥락·입찰 판단 점수. 웹 도구 프로젝트에는 `ArtifactData set projects/<pid>/data/intel {intel:…}` 로 넣는다. 레이더 전체는 `snapshot` (웹 도구 빌드 때 자동 주입, 관리 탭 '입찰 레이더'도 같은 계산).
- **한글 출력**(사용자가 "한글로 내보내 줘"):
  - 본문: `python -m proposal_studio.hwpx_export body <proposal.json> <RFP.hwpx> <out.hwpx> --theme <id>` — 발주처 RFP 한글 파일을 골격(쪽 설정·글꼴)으로, 글·표는 편집 가능, 도식은 고화질 그림.
  - 별지: `labels <RFP.hwpx>` 로 빈칸 확인 → `forms <RFP.hwpx> <제안사자료.json|값.json> <out.hwpx>`. 연락처·날인·인력 실명 칸은 비워 두고 사람이 채운다.
  - RFP 가 .hwp(구형)뿐이면 사용자에게 HWPX 로 저장해 달라고 요청.
- **과거 제안서 라이브러리**: `python -m proposal_studio.library_index <manifest.json> <비공개 출력 폴더>` → kb.json(문단)·people.json(인력). 웹 도구 DB `kb/kbNN`(items 묶음, 문서당 190KB 이하)·`people/all` 에 올린다. 공개 저장소에 절대 커밋하지 않는다. 증빙 파일(졸업·자격·보험·납세·등기)은 manifest 에 넣지 않는다.
- **웹 도구 8단계**: 공고·RFP → RFP 분석 → 입찰 전략(판단표·경쟁사·가격·정량·위원 3인 채점·노력 배분·약점 겨냥 문장) → 1차 기획 → 골격·집필(과거 문단 추천·수치 고정) → 디자인(넘친 쪽 자동 나누기) → 점검 → 제출·발표·결과(서류 점검표·역산 일정·발표 세트·리허설·결과 기록).
- **사람 승인 4곳**: 입찰 여부, 1차 기획, 투찰가, 최종 제출.

## 2026-11-30 추가 — 비상 2024 표준 테마·수주 후 실행
- 테마 `visang24`(비상 2024 표준): 하늘색 표지 카드, 육각 장 배지, 남색 사선 절 띠, 장별 쪽 번호(Ⅰ-3), 바닥글 발주처/비상 로고, 평가부문 조견표. 기본값은 아니며 실행마다 고른다(사용자 결정). 도식 `arch`(지붕형 사업 이해)·`pair`(발주기관↔제안사 협업 약속) 추가. 상세는 playbook §11.
- **수주 후 실행 단계**(스튜디오에만, 사용자 결정):
  - 운영 준비물 6종: "운영 준비물 만들어 줘" → `python -m proposal_studio.ops_kit <info.json> <out> --theme <id>` (실제 규격 PDF·미리보기 PNG·PPTX 편집본; 현수막·X배너 PPTX 는 1/2 축소). 사용자가 출력 방식을 Canva 로 고르면 Canva 무료 횟수 안에서 품목별 디자인 생성(요청 문장은 사용자 원문).
  - 컨소 예산 배분표: 총사업비 → 부가세·간접비 역산 직접비 → 비목 × 지분율(또는 담당 기관). 웹 도구에서 CSV(엑셀) 내려받기. 정산·집행내역은 만들지 않는다(발주처 양식 유지, 사용자 결정). 인건비 등 내부 금액은 외부 AI 로 보내지 않는다.
  - 기관별 필수서류(기관 × 서류 상태), 비상 입찰 증빙 유효기간(발급일 → 마감 기준 만료 확인), 오프라인(집합) 연수 실행 체크(관리 탭 업무 플로우 5단계를 연수 시작일 기준 D-60~D+14 로).

## 토큰 절약형 집필 (2026-11-30)
- 골격이 깔리면 절 본문 1차 초벌은 **무료 AI(Gemini → Workers AI → LG EXAONE)** 가 쓴다: `python -m proposal_studio.exaone_draft <request.json> <out.json>` (GitHub 버튼: 제안서 절 초벌 `proposal_seed.yml`, 결과는 비공개 저장소 proposals/seed/).
- 요청에는 RFP 공개 정보(목차·필수 요구·평가 기준·쪽 제목)만 넣는다. 자사 실적·인력·단가·기획은 외부 AI 로 보내지 않는다.
- Claude 는 **검수만**: 평가 기준 대응·사실 오류·[자사 자료] 채우기·근거 블록을 보고 고칠 쪽만 다시 쓴다(스튜디오 'Claude 검수' = 같은 원칙).

## 단계별로 함께 쓰는 스킬 (2026-12-13)
| 단계 | 스킬 | 쓰는 법 |
|---|---|---|
| 공고 판단·과업 이해 | content-research-writer | 정책·통계·기사 같은 **공개 근거**만 찾아 출처와 함께 붙인다(내부 자료 금지). 지어낸 수치 금지 |
| 1차 기획 | **창의 발굴 시트**(`python -m proposal_studio.discovery make <spec.json> <시트.md>` → Claude 가 5가지 방법으로 채움 → `discovery check`) · doc-coauthoring(사용자 스킬) · egm-brainstorm | 맥락 모으기 → 구조 다듬기. 승부 메시지 후보를 여러 개 낸 뒤 고른다 |
| 집필 | humanize-korean(사용자 스킬) · 플레이북 8·12절 | AI 티 문체를 걷어내되 고유명사·수치는 그대로 |
| 최종 교정 | korean-grammar-checker · korean-style-guide · korean-humanizer | 제출 직전 맞춤법·띄어쓰기·문장부호·문체 점검. 고유명사·수치·RFP 인용은 그대로 |
| 도식 | diagram-design · doc-figure | 제안서 도식(흐름·체계·일정) 초안, 결론 띠 1줄. doc-figure 는 '의도 한 문장 → 관계 유형 판정(form-catalog) → 후보 2~3개' 기준만 쓴다(그림은 스튜디오가 그림, OpenAI 이미지 경로 금지) |
| 쪽·요약 슬라이드·차트 품질 | nopurple-slides · nopurple-charts | 한 쪽 한 메시지·제목이 결론 문장·숫자 먼저·막대 0 기준. 제안서 쪽과 발표 요약본의 'AI 티'(빈 형용사·이모지 목록·감사 쪽)를 걷어낸다 |
| 창의·차별화 발굴 | analogical-thinking · scamper · backcasting · six-thinking-hats · premortem | 승부 메시지·차별 기능·로드맵(목표에서 거꾸로)·평가위원 관점·위험 대응을 후보로 넓힌 뒤 하나로 수렴. 수동 호출, 후보는 사람이 확정 |
| 검토 | egm-review(맥락 없는 검토) · 스튜디오 '처음 읽는 위원 3명' | 위원이 처음 10분에 걸릴 곳을 잡는다 |
| 디자인 | hallmark · ui-ux-pro-max · web-design-guidelines | 비바샘 토큰 우선, 공공 문서 단정형. 점검·참고로만 |
| 한글 서식 제출 | hwpx-editing · hwp5-reading · hwpx 계열(사용자 스킬) · hwpx_export.py | 휴먼명조·쪽수 한도가 있는 서식형 공고는 HWPX 로 마무리. 만든 HWPX 가 한글에서 안 열리거나 쪽이 틀어지면 hwpx-editing 가이드의 '흔한 실패 TOP'(재압축·linesegarray·id 중복·itemCnt)부터 대조. 발주처가 준 .hwp 서식은 hwp5-reading 으로 읽기만(편집은 HWPX 로 변환 후) |
| 새 기능이 필요할 때 | find-skills | 검색·추천만 자유, 설치는 승인 후 문서만 |

## 입찰 제안 기법(2026-12-13, 외부 표서 작성 기법을 우리 말로 정리)
- 0점 조항 먼저: RFP에서 '미기재 시 0점·실격'이 되는 항목(필수 서식·자격·쪽수·글꼴)을 목차보다 먼저 표로 뽑아 점검한다.
- 모르는 값은 지어내지 않고 '[확인] 항목명'으로 남긴다(스튜디오 '사람이 채울 값'에서 한 번에 채움).
- 개조식 남발 줄이기: 한 쪽에 개조식만 이어지면 표·도식·한 문단 서술로 바꿔 근거를 붙인다.
- 장면별 지침을 먼저 고르고 쓴다: 운영 용역·연구 용역·시스템 구축은 골격이 다르다(짧은 서식형 공고는 HWPX 서식으로).

## 논리·도식·이미지·증분 점검 (2026-12-20, 규칙 기반·AI 0)
- `logic_check.py`(qa.check 가 자동 호출, 실행폴더에 `plan.json` 이 있으면 승부 메시지까지): 승부 메시지가 장마다 반복되는지(0회=높음) · 평가항목에 답하는 쪽(`eval`) 없음(높음) · 주장만 있고 근거(수치 2개·표·도식) 없는 쪽 · 배점 상위 3개 절의 도식 유무 · 도식 아래 결론 한 줄 유무.
- `diagram_hint.py`: 글머리만 있는 쪽의 내용 구조로 도식 유형 추천(cycle·versus·roadmap·steps·hub·pyramid·donut·numcards). 낮음 항목으로만 나오며 확정은 사람이 한다.
- `image_prompt.py`: `build(장면, 테마, kind)` 로 테마 색·공통 스타일·'no text'·비율을 자동으로 넣은 프롬프트, `lint()` 로 글자·실존 인물·로고·사진 위장 점검, `check_file()` 로 해상도·비율 점검.
- `incremental.py`: `python -m proposal_studio.incremental <실행폴더> [--mark]` — 마지막 검수 이후 바뀐 절의 높음·중간 항목만 압축 출력(Claude 검수에는 이 목록만 넘긴다). 검수를 마치면 `--mark` 로 기준 저장.
- 시험: `python -m unittest proposal_studio.tests.test_stage123 -v`(16건). 전체 생성은 `studio make`.
- 주의: 점검이 늘수록 경고를 무시하게 되므로 새 점검은 근거가 분명한 것만 '높음', 나머지는 낮음·중간.

## 고도화 연결(2026-12-20) — 설치한 스킬을 엔진에 붙인 곳
- **창의 발굴 시트**(`discovery.py`): 1차 기획 승인 전에 만든다. 방법 5가지(analogical-thinking·scamper·backcasting·six-thinking-hats·premortem)마다 후보 3개 이상 → 평가항목·근거·모방 난이도로 수렴 → 사람이 승부 메시지 최대 3개 확정 → plan.win_themes 로 옮긴다(logic_check 가 장마다 반복되는지 점검). 시트는 실행 폴더(비공개)에만 둔다.
- **쪽 품질 점검**(`page_quality.py`, qa 카테고리 '쪽 품질'): nopurple 규칙의 한국어판 — 꼬리표만 있는 쪽 제목, 서술 1,100자 초과, '감사합니다' 마지막 쪽, 수치 없는 막연한 수식어. 점검에 걸린 쪽은 제목을 결론 문장으로, 서술은 표·도식으로 바꾼다.
- **한글 제출 전**: HWPX 가 한글에서 안 열리면 hwpx-editing 가이드 '흔한 실패 TOP' 부터 대조. 도식은 doc-figure 의 의도 한 문장·관계 유형 판정을 먼저.
- **board 도식**(조립 도식, diagrams.js `board`): 이름표 열 + 행마다 두 층 칸(머리띠·본문), 스윔레인(`cols`+`empty`), 큰 숫자(`n`·`u`), 결론 띠(`result`). 데이터 작성법·웹 학습 노하우는 플레이북 §16. 점검: 강조 3칸 초과·결론 띠 없음·칸 90자 초과·행 5개 초과(page_quality.boards). 샘플 데이터 구조는 `proposal_studio/example_board.json`.

## 내용 정교성 도구 (2026-12-24, playbook §25)
- `evidence.py`(근거 카드 `[E#]`)·`model.py`(사업 모델 `{{key}}`)·`coverage.py`(요구 대응표·준비도) — spec 에 `evidence_cards`·`model`·`reqs` 를 두면 qa 가 근거·숫자·요구 응답을 함께 점검한다. 사실은 원문을 읽어 카드로 만들고, 읽지 못한 것은 '확인 필요'로 표시한다.

## 비상 표준 양식 (2026-12-24 사용자 확정 — 기본값, playbook §26)
사용자가 다른 양식을 고르지 않으면 `std` 로 만든다: `python3 -m proposal_studio.std.make <비공개 실행폴더> [--pptx]`. 예제 `proposal_studio/std/example/` 를 복사해 시작한다.
| 단계 | 스킬 | 쓰임 |
|---|---|---|
| 기획 | proposal-studio(본 문서), premortem | 배점 공략, 떨어질 이유 먼저 찾기 |
| 쪽 설계 | doc-figure, business-figures-ja | 쪽마다 주장 1개, 관계 유형 판정 |
| 도식 | nopurple-slides, nopurple-charts, diagram-design + `std/figs.py` | 관계에 맞는 부품, 강조 1곳 |
| 집필 | humanize-korean, copy-editing | 근거 → 판단 → 약속 |
| 교정 | korean-humanizer → korean-grammar-checker → korean-style-guide | 문체 → 맞춤법 → 용어 통일 |
| 마감 | `std.make` 손볼 쪽 0, 전체 쪽 눈 확인 | 넘침·빈 쪽·겹침 |
