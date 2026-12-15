# 참고 자원 카탈로그 (오픈소스 · API · 데이터셋 · 선행연구 · 평가 척도)

- `docs/planning/build-skeleton.md`의 별책이다. 기능 ID(F-01~F-30), 변수, 열린 질문(Q1~Q18)은 `docs/planning/build-skeleton.md`를 따른다.
- 조사일: 2026-12-12. 웹 페이지는 2026-09 ~ 12 사이에 저장된 사본으로 대조했다.
- 표기
  - [확인]: 이번 조사에서 원문 페이지(공식 문서, 저장소, PyPI, 출판사)를 직접 대조
  - [기존]: 팀 기존 문서(direction-feedback-rq.md, input-dsp-dialect-db.md)에서 확인된 것으로 표기된 항목. 이번에 다시 열지 않음
  - [2차]: 공식 페이지가 아닌 2차 출처로만 확인
  - [미확인]: 확인하지 못함. 쓰기 전에 팀이 직접 확인해야 함
  - [추정]: 확인된 사실에서 설계자가 끌어낸 해석
  - 위 표기는 외부 사실의 확인 상태다. "쓰는 기능", "추천", "비추천", "우리에게 쓸모" 열은 전부 [제안]이고 팀이 정한다
- 기능 표기: 괄호 안이 `docs/planning/build-skeleton.md` 4절의 기능 ID다. 정렬(F-08) · 쉼·빠르기 조작(F-12) · 말끝 억양 편집·이식(F-12·F-14) · 측정·유지 확인(F-09·F-15) · 프로필 초안(F-03) · 어미·어휘 변환(F-24a) · 방언 변환(F-24b) · 립싱크(F-30) · 구간 지정·비교 화면(F-13·F-16) · 청자 평가(F-23)
- 방언 처리 방식 (12-12 확정 결정 기준): 방식 A = 텍스트 방언 변환(LLM + 창작자 수정) · 방식 B = 동의받은 방언 화자 레퍼런스를 캐릭터 음색으로 변환 · 방식 C = 운율 후처리·이식(실험 조건). A와 B가 주력이다

## 먼저 알아야 할 것 7가지

| # | 발견 | 영향 |
|---|---|---|
| 1 | ElevenLabs 현재 주력은 `eleven_v4`(90개 이상 언어, 한국어 포함, 글자 한도 100,000)와 `eleven_v3`(한도 5,000)다 [확인]. **v4에는 Speed·Style 슬라이더가 없고 SSML도 안 된다** [확인]. | 말 빠르기 차원은 엔진 파라미터가 아니라 **팀 후처리(F-12)** 로 구현해야 한다. 엔진 속도 설정과의 대조는 `eleven_v3`·`eleven_multilingual_v2`에서만 할 수 있고, 설정 범위는 이번에 대조하지 않았다 [미확인]. |
| 2 | with-timestamps의 `model_id` 기본값은 `eleven_multilingual_v2`다. Voice Changer는 `model_id`를 비우면 **폐기 예정인 영어 전용 v1**이 선택된다 [확인]. | "model_id 항상 명시"를 하드 규칙으로 둔다. v4에서 with-timestamps가 되는지는 문서에 없다 [미확인]. 1주차에 직접 호출해 확인한다. |
| 3 | seed: "Determinism is not guaranteed" [확인]. | 자극은 다시 생성하지 말고 오디오 파일을 불변 보관한다(기존 결정 유지). |
| 4 | Kiwi 형태소 분석기는 **Apache-2.0으로 바뀌었다**(0.23.2 이하만 LGPL) [확인]. 방언 분석은 한계가 있다고 저장소가 명시한다 [확인]. | 표준어 종결어미 분석에는 쓸 수 있다. 방언 변환 결과 검증에는 못 쓴다. |
| 5 | g2pK(2020), audiotsm(2017), pydub(2021), psola(2021)는 **마지막 배포가 오래됐다** [확인]. | 핵심 경로에는 parselmouth, pyworld, librosa, Rubber Band처럼 최근 배포가 있는 것을 쓴다. |
| 6 | AI허브 음성 데이터는 데이터셋 페이지마다 "※ 내국인만 데이터 신청이 가능합니다."가 적혀 있다 [확인]. 공개 KoBART 경상 번역기는 AI허브 데이터로 학습했고 라이선스 표기가 없다 [확인]. | AI허브 원자료와 그 파생 모델은 내부 분석·비교용으로만 쓴다(기존 결정과 일치). |
| 7 | 44.1kHz 이상 PCM 출력은 요금제 제한이 있다 [확인]. 검토 지적으로는 Pro(월 $99) 이상이 필요하다 (이번에 다시 대조하지 않음). | 요금제 결정(Q12)에 직접 걸린다. 결제 전에 공식 문서로 다시 확인한다. |

---

## C1. 오픈소스 · 라이브러리

### 강제 정렬

| 이름 | 용도 | 라이선스 | 한국어 | 상태(2026-12) | 쓰는 기능 | 대안 | URL |
|---|---|---|---|---|---|---|---|
| ElevenLabs with-timestamps | 합성음의 글자별 시작·끝 시각 | 상용 API | 지원 | 운영 중 [확인] | 정렬(F-08): 합성음, 쉼 조작(F-12) | MFA로 재정렬 | https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps |
| ElevenLabs Forced Alignment | 녹음 + 대본 정렬 | 상용 API | 29개 언어에 포함 [확인] | 운영 중. 파일 3 GB, 10시간, 675,000자 한도 [확인] | 정렬(F-08): 시범 녹음 | MFA, WhisperX | https://elevenlabs.io/docs/overview/capabilities/forced-alignment |
| MFA `korean_mfa` v3.3.0 | 음소 단위 정렬 (로컬) | 모델 CC-BY-4.0 [확인]. MFA 도구 자체 라이선스 [미확인] | 전용 모델. 학습 약 101시간(Zeroth 52.9h, GlobalPhone 20.9h, KSS 12.9h 등) [확인] | 2026-06 모델 [확인] | 정렬(F-08): 외부 전송 불가 음성, 음소 단위 검증, 측정·유지 확인(F-09·F-15) | WhisperX | https://huggingface.co/MontrealCorpusTools/korean_mfa |
| WhisperX | wav2vec2 기반 단어·글자 정렬 | BSD-2-Clause [확인] | `ko` 기본 정렬 모델 = `kresnik/wav2vec2-large-xlsr-korean` [확인] | 저장소 유지 중. 최신 릴리스 번호 [미확인] | 정렬(F-08) 예비 경로 | MFA | https://github.com/m-bain/whisperX |
| kresnik/wav2vec2-large-xlsr-korean | WhisperX 한국어 정렬 모델 | Apache-2.0 [확인] | Zeroth-Korean 학습, WER 4.74% [확인] | 갱신일 [미확인] | 위와 같음 | — | https://huggingface.co/kresnik/wav2vec2-large-xlsr-korean |

### 운율 분석 · 편집

| 이름 | 용도 | 라이선스 | 상태(2026-12) | 쓰는 기능 | 대안 | URL |
|---|---|---|---|---|---|---|
| Praat | F0·강도 추출, PSOLA 재합성 | GPL v3 이상 [확인] | 유지 중 | 말끝 억양 편집(F-12·F-14), 측정·유지 확인(F-09·F-15) | — | https://www.fon.hum.uva.nl/praat/manual/License.html |
| parselmouth (`praat-parselmouth`) | Praat을 파이썬에서 호출 | GPLv3+ [확인] | 0.4.7, 2025-11-27 [확인] | 말끝 억양 편집(F-12·F-14): F0 윤곽 편집, 측정·유지 확인(F-09·F-15): F0 기울기 측정 | pyworld | https://pypi.org/project/praat-parselmouth |
| pyworld (WORLD 보코더) | F0·스펙트럼·비주기 성분 분해 후 재합성 | MIT (래퍼 저장소) [확인]. WORLD 본체 [미확인] | 0.3.6, 2026-08-20 [확인] | 말끝 억양 편집(F-12·F-14): 말끝 음높이 편집, 시범 F0 이식 | Praat PSOLA | https://pypi.org/project/pyworld/ |
| librosa | 특징 추출, 시각화 | ISC [확인] | 1.0.1, 2026-11-12 [확인] | 측정·유지 확인(F-09·F-15), 캐릭터 대비 뷰 | parselmouth | https://pypi.org/project/librosa/ |
| psola | TD-PSOLA 음높이·길이 변환 (parselmouth 래퍼) | GPLv3 [확인] | 0.0.1, 2021-03 한 번 배포 [확인] | 말끝 억양 편집(F-12·F-14) 참고 구현 | parselmouth 직접 호출 | https://pypi.org/project/psola/ |
| Rubber Band Library | 고품질 시간 늘이기·음높이 변환 (R2/R3 엔진) | GPL v2 이상, 상용 라이선스 별도 [확인] | 저작권 표기 2007-2024 [확인] | 빠르기 조작(F-12)의 1순위 후보(R3 엔진) | Praat 길이 조작(parselmouth) | https://github.com/arthenica/rubberband |
| pyrubberband | Rubber Band 파이썬 래퍼 | ISC [확인] | 0.4.0, 2024-09-30 [확인] | 빠르기 조작(F-12) | ffmpeg `rubberband` 필터 | https://pypi.org/project/pyrubberband/ |
| audiotsm | OLA, WSOLA, 위상 보코더 | MIT [확인] | 0.1.2, **2017-09 이후 배포 없음** [확인] | 핵심 경로에 쓰지 않는다(배포가 멈춤). 참고 구현으로만 | Rubber Band R3, Praat 길이 조작 | https://pypi.org/project/audiotsm/ |
| pydub | 자르기, 붙이기, 무음 삽입 | MIT [확인] | 0.25.1, **2021-03 이후 배포 없음** [확인] | 쉼 조작(F-12) | ffmpeg 직접 호출 | https://pypi.org/project/pydub/ |
| FFmpeg | 변환, 믹싱, 내보내기 | LGPL v2.1 이상. `--enable-gpl`이면 GPL v2+. librubberband는 GPL 쪽 [확인] | 8.0 문서 존재 [확인] | 쉼 조작(F-12), 내보내기 | — | https://ffmpeg.org/doxygen/8.0/md_LICENSE.html |

- 라이선스 주의: Praat, parselmouth, psola, Rubber Band는 GPL이다. 연구 시제품에는 문제가 없지만, 코드를 공개하거나 배포할 때 GPL 조건을 따른다.

### 음향 특징 · 화자 유사도

| 이름 | 용도 | 라이선스 | 한국어 | 상태 | 쓰는 기능 | 대안 | URL |
|---|---|---|---|---|---|---|---|
| openSMILE (`opensmile` 파이썬) | eGeMAPSv02, ComParE_2016 특징 묶음 | 연구·교육용 무료, **상업 제품 사용 금지**(이중 라이선스) [확인] | 언어 무관 | 2.6.0, 2025-07-31 [확인] | 측정·유지 확인(F-09·F-15), RQ-B 프로필 간 음향 거리 | parselmouth + librosa로 직접 계산 | https://pypi.org/project/opensmile |
| SpeechBrain ECAPA (`spkrec-ecapa-voxceleb`) | 화자 임베딩, 코사인 유사도 | Apache-2.0 [확인] | VoxCeleb 학습(영어 위주). 한국어 성능 [미확인] | EER 0.80%, 16 kHz 입력 [확인] | 측정·유지 확인(F-09·F-15): 음색 이탈 확인 | Resemblyzer | https://huggingface.co/speechbrain/spkrec-ecapa-voxceleb |
| Resemblyzer | 256차원 화자 임베딩 | Apache-2.0 [확인] | "영어에서 가장 잘 동작" 명시 [확인] | 릴리스 없음, 커밋 50개 [확인] | 위의 보조 | ECAPA | https://github.com/resemble-ai/Resemblyzer |

### 한국어 텍스트 처리

| 이름 | 용도 | 라이선스 | 상태 | 쓰는 기능 | 대안 | URL |
|---|---|---|---|---|---|---|
| g2pK | 표기 → 실제 발음 변환 | Apache 2.0 [확인] | 0.9.4, **2020-08 이후 배포 없음**. python-mecab-ko 필요 [확인] | 정렬(F-08): 음절 수 계산, 발음 기준 정렬, 초당 음절 수 | g2pkk | https://pypi.org/project/g2pK |
| g2pkk | g2pK의 운영체제 호환판 | Apache 2.0 [확인] | 0.1.2, 2022-09 [확인] | 윈도우 개발 환경 | g2pK | https://pypi.org/project/g2pkk/ |
| Kiwi (`kiwipiepy`) | 형태소 분석, 종결어미(EF) 태그, 문장 분리 | **Apache-2.0** (0.23.2 이하는 LGPL) [확인] | 0.25.1, 2026-11-20 [확인] | 어미·어휘 변환(F-24a)의 종결어미 추출·치환 위치 찾기, 쉼 위치 후보 | MeCab-ko [미확인] | https://github.com/bab2min/Kiwi |

- Kiwi 저장소는 방언 분석에 한계가 있다고 적는다 [확인]. 방언으로 변환한 문장의 어미 분석 결과는 신뢰하지 않는다.

### 방언 변환

| 이름 | 용도 | 라이선스 | 상태 | 쓰는 기능 | 대안 | URL |
|---|---|---|---|---|---|---|
| eunjin/kobart_gyeongsang_translator | 표준어 → 경상 방언 (KoBART) | **표기 없음** [확인] | AI허브 경상 방언 데이터 학습, 월 다운로드 8회 [확인] | 방언 변환(F-24b)의 내부 비교 기준선으로만 | LLM 프롬프트 방식 | https://huggingface.co/eunjin/kobart_gyeongsang_translator |
| LLM 프롬프트 + 창작자 수정 (주력) | 표준어 → 방언 대본, 검증 반복 | 제공사 약관 | DIA-REFINE(2025, 사전공개)이 번역·검증·피드백 반복 구조의 선례 [확인] | 방언 변환(F-24b) | 위 KoBART | https://arxiv.org/abs/2511.06680v1 |
| HERIUN/wav2vec-bert-korean-dialect-recognition | 방언 6지역 분류기 | [기존] | 정확도 약 0.57 [기존] | 자동 지표로는 약함. 방언 화자 청취 평가가 필요 | — | https://huggingface.co/HERIUN/wav2vec-bert-korean-dialect-recognition |

### 립싱크 · 영상 (2D 짤툰 위주, 대상 스타일은 Q9에서 결정)

| 이름 | 방식 | 라이선스 | 2D 적합성 | 상태 | 쓰는 기능 | URL |
|---|---|---|---|---|---|---|
| **Rhubarb Lip Sync** (추천) | 음성 → 입모양 6종(A~F) + 확장 3종(G, H, X) 타임라인 | LICENSE.md 존재, 종류 [미확인] | 2D 전용. After Effects, Moho, OpenToonz, Spine, Vegas Pro 연동. tsv/xml/json/dat 출력 [확인] | v1.14.0 [확인] | 립싱크(F-30). 한국어는 `phonetic` 인식기 사용(영어 전용 `pocketSphinx`는 불가) [확인] | https://github.com/DanielSWolf/rhubarb-lip-sync |
| 자체 규칙 (정렬 결과 → 입모양) | 정렬(F-08)의 음절·자모 시각을 모음별 입모양에 대응 | 팀 코드 | 2D 전용 | 구현 필요 | 립싱크(F-30) 대안. 정렬을 이미 하므로 추가 인식이 필요 없다 [추정] | — |
| sync.so API | 영상 + 음성 → 입 영역 재생성 | 상용 | "사람 같은 얼굴"만 지원, 동물·비인간형 불가. 만화 캐릭터는 문서에 없음 [확인] | lipsync-2 약 $0.04~0.05/초, sync-3 약 $0.107~0.133/초 [확인] | 실사형 캐릭터일 때만 후보 | https://sync.so/docs/models/lipsync |
| Wav2Lip | 얼굴 영상 립싱크 | 상업 이용 금지 [2차] | 실사 얼굴용 | [미확인] | 비추천 | https://www.creativeainews.com/articles/open-source-lip-sync-licenses-commercial-use-2026/ |
| SadTalker / MuseTalk / LatentSync | 사진·영상 립싱크 | Apache 2.0(예외 있음) / MIT / Apache 2.0 [2차] | 실사 얼굴 위주. 2D 만화 지원 [미확인] | [미확인] | 비추천 | 위와 같음 |

### 웹 오디오 UI

| 이름 | 용도 | 라이선스 | 상태 | 쓰는 기능 | 대안 | URL |
|---|---|---|---|---|---|---|
| wavesurfer.js | 파형 표시, 구간 선택 | BSD-3-Clause [확인] | v8 계열. 플러그인: Regions, Timeline, Minimap, Envelope, Record, Spectrogram, Hover. 타입 정의 내장 [확인] | 구간 지정·비교 화면(F-13·F-16): 남길 것·바꿀 것 구간 지정(Regions), 시범 녹음(Record), 전후 비교 | Peaks.js [미확인] | https://github.com/katspaugh/wavesurfer.js |

### 청자 평가 플랫폼

| 이름 | 지원 형식 | 라이선스 · 비용 | 상태 | 쓰는 기능 | URL |
|---|---|---|---|---|---|
| webMUSHRA | MUSHRA(BS.1534), AB(BS.1116), 리커트 설문, 순위 매기기 [확인] | 자체 LICENSE.txt, (C) AudioLabs 2020. 세부 조건 [미확인] | PHP 백엔드, 크롬 지원 [확인] | 청자 평가(F-23)의 대안. 후처리 음질 비교(G3)에 맞다. 본 실험의 자연스러움은 5점 척도가 기본이다(build-skeleton 1-4) | https://github.com/audiolabs/webMUSHRA |
| jsPsych | 자유 구성(소리 자극 플러그인 있음) | MIT [확인]. 무료 | 유지 중. 최신 버전 [미확인] | 청자 평가(F-23): 변별(같은 캐릭터인가), 식별, BWS, 성격 척도. 자체 화면의 대안으로 **추천** | https://github.com/jspsych/jsPsych |
| PsychoPy + Pavlovia | 실험 제작 + 온라인 호스팅 | PsychoPy 무료. Pavlovia 참여자 1명당 £0.26, 대학 기관 라이선스 연 £2,000부터 [확인] | 유지 중 | 청자 평가(F-23) 대안 | https://psychopy.org/pricing.html |
| Gorilla | 무코드 실험 제작·호스팅 | 학술 토큰 £1.09/참여자, 최소 25개 [확인] | 운영 중 | 청자 평가(F-23) 대안(코딩 인력이 없을 때) | https://support.gorilla.sc/support/pricing-faq |

### LLM (프로필 초안 · 태그 변환 · 방언 변환)

| 쓰는 기능 | 입력 → 출력 | 하드 규칙으로 둘 것 |
|---|---|---|
| 프로필 초안(F-03) | 자유 서술 → 말투 프로필 JSON 초안 | 출력은 스키마 검증 통과 후에만 저장. 창작자가 확정해야 프로필 버전 생성 |
| 어미·어휘 변환(F-24a) | 대사 + 프로필 → 바꿔 쓴 대사 | 원문과 변환문을 모두 버전으로 저장. Kiwi로 종결어미가 실제로 바뀌었는지 확인 |
| 방언 변환(F-24b) | 표준어 → 방언 대사 | 창작자 수정 단계 필수. AI허브 원문을 외부 LLM에 보내지 않음 |
| 엔진 태그 변환 | 프로필 값 → `[whispering]` 같은 오디오 태그 | 허용 태그 목록을 코드에 고정. 목록 밖 태그는 거부 |

- 제공사별 모델 ID와 요금은 이번에 대조하지 않았다 [미확인]. 구현 시점에 공식 문서에서 읽고, 요청마다 모델 ID와 프롬프트 버전을 DB에 저장한다.

---

## C2. 외부 API

### ElevenLabs 모델 [확인] (https://elevenlabs.io/docs/overview/models.mdx)

| model_id | 언어 | 한국어 | 글자 한도 | 메모 |
|---|---|---|---|---|
| `eleven_v4` | 90개 이상 | 지원 | 100,000 | 최신. Stability·Similarity만 조절, **Speed·Style 없음, SSML 불가**. 오디오 태그(`[whispering]`, `[shouting]`, `[laughing]`)는 "are not perfect yet". "under active, continuous development"라서 동작이 바뀔 수 있음 |
| `eleven_v4_turbo` | 90개 이상 | 지원 | 문서에 없음 | 저지연 |
| `eleven_v3` | 70개 이상 | 지원 | 5,000 | |
| `eleven_multilingual_v2` | 29 | 지원 | 10,000 | with-timestamps의 기본 모델. `language_code` 미지원 |
| `eleven_flash_v2_5` | 32 | 지원 | 40,000 | 저가·저지연 |
| `eleven_voice_changer_v2` | 목록 없음 | [미확인] | 구간당 5분 | 아래 표 |
| 폐기 예정 | — | — | — | `eleven_turbo_v2_5`, `eleven_turbo_v2`, `eleven_multilingual_sts_v2`, `eleven_english_sts_v2` |

### ElevenLabs 기능별 [확인]

| 기능 | 핵심 사양 | 쓰는 기능 | 주의 |
|---|---|---|---|
| TTS with-timestamps | `POST /v1/text-to-speech/:voice_id/with-timestamps`. 응답: `audio_base64`, `alignment`, `normalized_alignment`(각각 `characters`, `character_start_times_seconds`, `character_end_times_seconds`). `seed` 0~4294967295, `previous_text`/`next_text` | 정렬(F-08), 생성 요청 저장 | v4 지원 여부 [미확인]. seed 결정성 보장 없음 |
| Voice Changer v2 | `accent_strength` 0~1, `melody_strength` 0~1(억양을 시범 화자 쪽/목표 음색 쪽 어디서 가져올지. 검토 지적: 0 = 시범 억양, 1 = 목표 음색 억양 → G1에서 실측 확인), `cadence_strength` 0~1(목표 음색의 속도·쉼 쪽으로 이동, 길이가 바뀜), `target_accent`(American, British, Indian 등 고정 목록), `remove_background_noise` | 시범 녹음 → 캐릭터 음색 변환(RQ1), 방언 화자 레퍼런스(방식 B) | `model_id` 미지정 시 폐기 예정 영어 v1 선택. 한국어 방언에서의 동작은 검증된 바 없음 [기존]. "similar accents" 사이에서 가장 잘 동작한다고 명시 |
| Forced Alignment | 한국어 포함 29개 언어. 입력은 평문 문자열만. 화자 분리 미지원 | 정렬(F-08): 시범 녹음 | 출력 단위(단어·글자)는 개요 페이지에 없음 [미확인] |

### ElevenLabs 가격 [확인] (https://elevenlabs.io/pricing/api)

| 항목 | 가격 |
|---|---|
| v4, v3, Multilingual v2 | $0.08 / 1,000자 |
| v4 Turbo, v3 Conversational, Flash | $0.04 / 1,000자 |
| Voice Changer | $0.12 / 분 |
| Speech to Text (Scribe v3, v2) | $0.20 / 시간 |
| Forced Alignment | "Same rate as the Speech to Text API" |
| 요금제 (월) | Starter $6, Creator $22(v4 275,000자 포함), Pro $99, Scale $299, Business $990. 무료·종량제도 있음 |
| 출력 형식 | 44.1kHz 이상 PCM은 요금제 제한 [확인]. 검토 지적으로는 Pro 이상 (재확인 필요) |

- 어림: 자극 1,000개 × 평균 40자 × 3회 반복 = 120,000자 → v4 기준 약 $9.6. 글자 수로는 Creator 요금제 한 달 포함량 안에 들어간다 [추정]. 다만 48kHz PCM으로 받으려면 상위 요금제가 필요할 수 있다(Q12).

### 한국 TTS 대안

| 서비스 | 사양 [확인] | 방언 | 가격 | 우리에게 쓸모 |
|---|---|---|---|---|
| CLOVA Voice Premium | `speed` -5~10, `pitch` -5~5, `emotion` 0~3(중립·슬픔·기쁨·분노), `emotion-strength` 0~2, `alpha`(음색) -5~5, **`end-pitch` -5~5(끝음, 일부 화자)**, 한국어 2,000자 한도, 한국어 전용 화자 81명 | 방언 화자 없음 | [미확인] (상품 페이지에 요금 표 없음) | `end-pitch`는 말끝 억양 손잡이의 상용 선례. 비교 기준선 후보 |
| Typecast API | `POST /v1/text-to-speech`, 모델 `ssfm-v31`/`v30`/`v21`, 1~2,000자, `audio_pitch` -12~+12 반음, `audio_tempo` 0.5~2.0, `emotion_preset`(normal, happy, sad, angry, whisper, toneup, tonedown), `emotion_intensity` 0~2, seed 없음 | 경상·충청 사투리 캐릭터 있음 [기존] | Free 월 15,000 크레딧(상업 이용 불가), Lite $15/200,000, Plus $280/4,000,000. 1자 = 1크레딧 | 방언 캐릭터 비교 기준선 후보 |

- 출처: https://api.ncloud-docs.com/docs/ai-naver-clovavoice-ttspremium , https://typecast.ai/docs/api-reference/text-to-speech/text-to-speech.md , https://typecast.ai/developers/api/

---

## C3. 데이터셋

### AI허브 공통 이용 조건 (원문) [확인]

| 조항 | 원문 |
|---|---|
| 신청 자격 (각 데이터셋 페이지) | "※ 내국인만 데이터 신청이 가능합니다." |
| 용도 | "본 AI데이터는 인공지능 학습모델의 학습용으로만 사용할 수 있습니다." |
| 제3자 제공 | "제공 받은 AI데이터 등을 수행기관 등과 한국지능정보사회진흥원의 승인을 받지 않은 다른 법인, 단체 또는 개인에게 열람하게 하거나 제공, 양도, 대여, 판매하여서는 안됩니다." |
| 출처 표시 | "본 AI데이터 등을 이용할 때에는 반드시 한국지능정보사회진흥원의 사업결과임을 밝혀야 하며" (2차적 저작물에도 적용) |
| 국외 | "국외에 소재하는 법인, 단체 또는 개인이 AI데이터 등을 이용하기 위해서는 수행기관 등 및 한국지능정보사회진흥원과 별도로 합의가 필요합니다." |
| 회수 | "이미 제공한 경우 이용의 중지와 AI 데이터 등의 환수, 폐기 등을 요구할 수 있습니다." |
| 접근 | 다운로드 승인 후 API·셸 다운로드. 분할 압축 파일을 리눅스에서 병합 |

- 출처: https://aihub.or.kr/intrcn/guid/usagepolicy.do
- 해석 [추정]: 원음성을 논문 부록·데모로 재배포하지 않는다. 원음성을 해외 서버(ElevenLabs)에 올리기 전에 NIA에 문의한다.

### 목록

| 이름 | 내용 · 규모 | 이용 조건 | 접근 | 쓰는 용도 |
|---|---|---|---|---|
| AI허브 한국어 방언 발화(경상도), 2020 | 3,000시간 이상, 화자 2,000명 이상, 방언-표준어 대응쌍 전사 [확인] | 위 공통. 저작권자 "개인 발화자" | https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=119 | 방언 변환(F-24b)의 평가용 대응쌍, 경상 억양 내부 분석. 외부 LLM에 보내는 few-shot 예시로는 쓰지 않는다(H8) |
| AI허브 중·노년층 방언(강원·경상), 2022 | 강원 801h, 경상 1,203h [기존] | 위 공통 | https://aihub.or.kr/aihubdata/data/view.do?dataSetSn=71517 | 노년 캐릭터 방언 내부 분석 |
| AI허브 중·노년층 방언(충청·전라·제주), 2022 | 801h / 1,015h / 207h [기존] | 위 공통 | https://aihub.or.kr/aihubdata/data/view.do?dataSetSn=71558 | 위와 같음 |
| AI허브 **감성 및 발화 스타일별 음성합성 데이터**, 2021 | 전문 성우 50명, 1,067시간. 감정 7종, 발화 스타일(구연체·낭독체·뉴스체·대화체·중계체), 캐릭터(아동·일반·노년 × 밝은·중립·어두운) [확인] | 위 공통 | https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=466 | **말투 차원 기준값 추정**(성우의 스타일별 속도·쉼·말끝 분포), 슬라이더 눈금 근거 |
| AI허브 다화자 음성합성 데이터, 2021 | 일반인 3,495명, 10,152시간. 감정 7종·감성 93종 라벨 [확인] | 위 공통 | https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=542 | 화자 간 운율 분포(정규화 기준) |
| AI허브 감정 분류를 위한 대화 음성 데이터셋 | 43,991건(차수별 14,606 + 10,011 + 19,374), 감정 7종, 5인 라벨링, 48 kHz [확인]. 시간·화자 수 표기 없음 | 위 공통 | https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=263 | 감정 지각 라벨 참고(장면 감정 IN-08의 범주 설계용. 채택된 RQ와 직접 연결되지 않음) |
| AI허브 감성 대화 말뭉치, 2020 | 음성 약 10,000문장, 텍스트 27만 문장, 세부 감정 60종 [확인] | 위 공통 | https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=86 | 실험 대사 후보 문장 |
| AI허브 감정이 태깅된 자유대화(성인), 2022 | 화자 4,075명. 규모는 페이지 안에서 3,000시간과 6,000시간이 엇갈림 [확인] | 위 공통 | https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=71631 | 자연 발화 운율 분포 |
| KSS (Korean Single Speaker Speech) | 여성 성우 1명, 12.86시간, 12,854발화 [확인] | **CC BY-NC-SA 4.0** | https://www.kaggle.com/datasets/bryanpark/korean-single-speaker-speech-dataset | 정렬·특징 추출 파이프라인 시험, 논문 예시 음성(비영리 조건 준수) |
| Zeroth-Korean (OpenSLR 40) | 학습 51.6시간(22,263발화, 105명), 시험 1.2시간(457발화, 10명) [확인] | **CC BY 4.0** | https://openslr.org/40/ | 재배포 가능한 공개 시험 자료, 화자 정규화 |
| Seoul Corpus (OpenSLR 113) | 자발 발화, 음성 표기 Praat TextGrid 포함. FLAC 약 2.5 GB. 시간·화자 수는 페이지에 없음 [확인] | **CC BY-NC 2.0** | https://www.openslr.org/113/ | 자발 발화의 쉼·속도 기준값, 정렬기 정확도 점검 |
| 국립국어원 모두의 말뭉치 | 일상 대화 음성 말뭉치(2020~2025, PCM), 구어 말뭉치 Ver 1.2(방송·강연·드라마 전사), 서울말 낭독체 발화 말뭉치 Ver 2.0(서울 화자 120명), **지역어 말뭉치 2021(10개 지역)** [확인] | 회원가입 → 신청서(목적, 기간, 국적 등) → 담당자 승인. 기관은 공문 선발송. 약관 본문 [미확인] | https://kli.korean.go.kr/main/requestMain.do?lang=en | 서울말 낭독 기준값, 방언 어휘·어미 참고 |
| CoreaSpeech | 700시간, 21,449명 (기존 한국어 자료 2,058시간에서 선별) [확인] | "publicly release". 라이선스 [미확인] | https://proceedings.neurips.cc/paper_files/paper/2025/hash/5b221bc040a287a255a0f311598aec61-Abstract-Datasets_and_Benchmarks_Track.html | 관련연구 인용, 한국어 TTS 평가 기준 참고 |
| K-ToBI 운율 라벨이 붙은 공개 코퍼스 | 이번 조사에서 찾지 못함 [미확인] | — | — | 팀이 자극 일부에 직접 말끝 경계성조를 라벨링 |

---

## C4. 선행연구 핵심 22편

| # | 분야 | 서지 | 한 줄 요약 | 인용 위치 | 재확인 |
|---|---|---|---|---|---|
| 1 | 음성 연출 도구 | Brade, Anderson, Kumar, Jin, Truong. SpeakEasy: Enhancing Text-to-Speech Interactions for Expressive Content Creation. CHI 2025. DOI 10.1145/3706598.3714263 | 고수준 맥락과 피드백으로 TTS를 연출하는 WoZ 시스템 | 관련연구, 비교 | 저자·제목·DOI [확인], 학회명 [기존] |
| 2 | 음성 연출 도구 | Rubin, Berthouzoz, Mysore, Agrawala. Capture-Time Feedback for Recording Scripted Narration (Narration Coach). UIST 2015 | 낭독 테이크를 대본에 정렬하고 피드백 후 재합성 | 설계 근거(시범 입력, 정렬) | [확인] |
| 3 | 음성 연출 도구 | Fiannaca, Paradiso, Campbell, Morris. Voicesetting: Voice Authoring UIs for Improved Expressivity in Augmentative Communication. CHI 2018 | 빠른 표현 부여와 정밀 편집의 2단 UI | 설계 근거(바로 쓰기 / 더 다듬기) | [확인] |
| 4 | 캐릭터 음성 지각 | Berry & Brown. Acting in Action: Prosodic Analysis of Character Portrayal During Acting. J. Exp. Psychol.: General 148(8), 1407–1425, 2019. DOI 10.1037/xge0000624 | 배우의 캐릭터 연기를 운율 특징으로 분석 | 설계 근거(RQ-A 차원 후보), 동기 | [확인] |
| 5 | 캐릭터 음성 지각 | McAleer, Todorov, Belin. How do you say 'hello'? Personality impressions from brief novel voices. PLoS ONE 9(3), e90779, 2014 | 짧은 한마디로 호감·지배성 인상이 형성됨 | 측정 근거(성격 지각 척도) | [확인] |
| 6 | 캐릭터 음성 지각 | Aylett, Vinciarelli, Wester. Speech synthesis for the generation of artificial personality. IEEE Trans. Affective Computing 11(2), 361–372, 2020 | 합성음의 성격 지각에서 텍스트 내용이 가장 큰 요인 | 설계 근거(대본 층·음성 층 분리, 대사 통제) | 권·호·쪽 [확인]. 저자는 검토에서 보완(인용 전에 원문으로 재확인) |
| 7 | 캐릭터 음성 지각 | Teshigawara (2003), 일본 애니메이션 영웅·악역 음성의 음성학적 전형 | 캐릭터 유형별 음성 전형 | 관련연구 | [기존] |
| 8 | 제어형 TTS | Xie, Rong, Zhang, Wang, Liu. Towards Controllable Speech Synthesis in the Era of Large Language Models: A Systematic Survey. arXiv 2412.06602 (EMNLP 2025 본회의 채택 표기) | 제어형 TTS 정리. 속성 얽힘과 지시 이탈이 미해결 과제 | 관련연구, 공백 근거 | [확인] |
| 9 | 제어형 TTS | Zhou, Sisman, Rana, Schuller, Li. Emotion Intensity and its Control for Emotional Voice Conversion. IEEE TAC. DOI 10.1109/TAFFC.2022.3175578 | 감정 강도를 연속값으로 제어 | 관련연구("얼마나" 축) | 저자·DOI [확인], 권·호 [미확인] |
| 10 | 운율 이식 | Skerry-Ryan, Battenberg, Xiao, Wang 외 (총 9인). Towards End-to-End Prosody Transfer for Expressive Speech Synthesis with Tacotron. ICML 2018, PMLR 80:4693–4702 | 레퍼런스 음성의 운율을 합성음에 이식 | 설계 근거(시범 이식) | [확인] |
| 11 | 구간 편집 | Peng, Huang, Li, Mohamed, Harwath. VoiceCraft: Zero-Shot Speech Editing and Text-to-Speech in the Wild. ACL 2024, 12442–12462 | 음성의 일부 구간만 다시 생성 | 관련연구(남길 것·바꿀 것) | [확인] |
| 12 | 한국어 방언 TTS | Jung & Kim. Pitchtron: Towards audiobook generation from ordinary people's voices. arXiv 2005.10456, 2020 | 음높이 윤곽을 입력으로 준 운율 이식. 방언 이식 사례 [기존] | 설계 근거(방식 C), 비교 | 저자·제목 [확인], 게재 학회 [미확인] |
| 13 | 방언 번역 | Park, Yu, Kim. Steering LLMs toward Korean Local Speech: Iterative Refinement Framework for Faithful Dialect Translation (DIA-REFINE). arXiv 2511.06680, 2025 | LLM의 번역·검증·피드백 반복과 방언 충실도 지표 | 설계 근거(방언 변환 F-24b) | [확인], 사전공개 |
| 14 | 한국어 쉼 | Jeon, Kim, Lee. Leveraging the Interplay Between Syntactic and Acoustic Cues for Optimizing Korean TTS Pause Formation. LREC-COLING 2024, 10416–10421 | 구문 정보와 음향 단서로 한국어 쉼 위치를 개선 | 설계 근거(쉼 위치, F-12) | [확인] |
| 15 | 한국어 자원 | Kwon, So, Lee. CoreaSpeech. NeurIPS 2025 Datasets and Benchmarks | 700시간 한국어 코퍼스와 TTS 평가 기준 | 관련연구(한국어 과소대표) | [확인] |
| 16 | 한국어 운율 | Jeon & Nolan. Prosodic Marking of Narrow Focus in Seoul Korean. Laboratory Phonology 8, 2017. DOI 10.5334/labphon.48 | 서울말 초점은 구 경계·길이·F0 폭으로 실현 | 설계 근거("강세" 재정의) | [확인] |
| 17 | 한국어 운율 | Jun. K-ToBI 표기 규약 v3.1; Jun (1998) Phonology 15(2) | 강세구·억양구와 경계성조 체계 | 설계 근거(말끝 억양 라벨) | [기존] |
| 18 | 한국어 방언 | Lee & Jongman. Acoustic evidence for diachronic sound change in Korean prosody: A comparative study of the Seoul and South Kyungsang dialects. J. Phonetics 50, 15–33, 2015 | 서울말과 경남 방언의 음높이 체계 비교 | 설계 근거(방언 처리 방식) | [확인] |
| 19 | 한국어 속도 | 이나라·신지영 외 (2017), 말소리와 음성과학 9(1) | 발화 속도에 세대·성별 효과는 있고 지역 효과는 없음 | 측정 근거(조음 속도·발화 속도 구분) | [기존] |
| 20 | 정렬 | McAuliffe, Socolof, Mihuc, Wagner, Sonderegger. Montreal Forced Aligner: Trainable Text-Speech Alignment Using Kaldi. Interspeech 2017, 498–502 | 학습 가능한 강제 정렬기 | 측정 근거(정렬 F-08) | [확인] |
| 21 | 인간-AI 설계원칙 | Amershi, Weld, Vorvoreanu 외. Guidelines for Human-AI Interaction. CHI 2019 | 인간-AI 상호작용 지침 18개 | 비교(RQ-F 설계원칙의 틀) | [확인] |
| 22 | 소유감 | Draxler, Werner, Lehmann, Hoppe, Schmidt, Buschek, Welsch. The AI Ghostwriter Effect. ACM TOCHI 31(2), 1–40, 2024. DOI 10.1145/3637875 | AI가 쓴 글에 소유감은 낮지만 저자로 표기함. 개입이 클수록 소유감 상승 | 관련연구·측정 근거(저작권 부록, 소유감 문항) | [확인] |

---

## C5. 평가 도구 · 척도

| 도구 | 무엇을 재나 | 서지 | 쓰는 RQ | 확인 |
|---|---|---|---|---|
| MOS (5점 절대 범주 평정) | 자연스러움 | ITU-T P.800 [미확인]. 온라인 실시는 ITU-T P.808 "Subjective evaluation of speech quality with a crowdsourcing approach", 2021-06 승인 | RQ-A(자연스러움이 무너지는 강도). build-skeleton 1-4의 기본 척도 | P.808 [확인] |
| MUSHRA | 여러 조건을 기준음과 함께 0~100으로 동시 평정 | ITU-R BS.1534-3 (2015-10) | 대안. 후처리 음질 저하 측정(G3)에 맞다. RQ-A 자연스러움은 5점 척도가 기본이고, 강도 단계를 한 화면에서 비교하고 싶을 때만 쓴다 | [확인] |
| 쌍 비교 (AB, 같음/다름) | 두 음성 중 선호, 또는 같은 캐릭터인지 | webMUSHRA의 AB(BS.1116) 페이지로 구현 가능 | RQ-B(변별 정확도), RQ2(전후 비교) | 구현 수단 [확인] |
| BWS (최고-최악 척도) | 4개 중 가장 그런 것·가장 아닌 것을 고름 | Kiritchenko & Mohammad. Best-Worst Scaling More Reliable than Rating Scales. ACL 2017 (Short), 465–470 | RQ-A(강도 지각 순위), RQ-D(캐릭터 적합성) | [확인] |
| 성격 지각: 호감·지배성 | 음성에서 받는 인상 2축 | McAleer, Todorov, Belin (2014) | RQ-A, RQ-B | [확인] |
| 성격 지각: TIPI (10문항 Big Five) | 캐릭터 성격 5요인 | Gosling, Rentfrow, Swann (2003). J. Research in Personality 37, 504–528. 한국어판 제공(Shang E. Ha) | RQ-A(차원별 성격 인상 변화) | [확인] |
| CSI (Creativity Support Index) | 창작 지원 6요인 | Cherry & Latulipe. Quantifying the Creativity Support of Digital Tools through the Creativity Support Index. ACM TOCHI 21(4), 1–25, 2014. DOI 10.1145/2617588 | RQ-D, RQ-F(개입 수준별 창작 지원) | [확인] |
| NASA-TLX | 주관적 작업 부하 6항목 | Hart & Staveland (1988). Development of NASA-TLX. In Hancock & Meshkati (Eds.), Human Mental Workload, 139–183. North-Holland | RQ1, RQ-D(조건별 부담) | [확인] |
| SUS | 사용성 10문항 | Brooke (1996). SUS: A quick and dirty usability scale. In Usability Evaluation in Industry | 시제품 전체 사용성 | 제목·연도 [확인], 쪽수(189–194) [미확인] |
| 심리적 소유감 | "이 목소리는 내 것이다" | Van Dyne & Pierce (2004). J. Organizational Behavior 25(4), 439–459. AI 창작 맥락은 Draxler 외 (2024) | RQ-D(개입 수준과 소유감), 저작권 부록 | [확인] |
| 소유감 보조 선례 | 프롬프트가 길수록 소유감 상승 | Joshi & Vogel. Writing with AI Lowers Psychological Ownership, but Longer Prompts Can Help. CUI '25 | 부록 논의 | [확인] |
| 조작 검증 지표 (팀 계산) | 초당 음절 수, 쉼 길이·횟수, 말끝 F0 기울기(반음), 화자 유사도 | parselmouth, g2pK, SpeechBrain ECAPA로 계산 | RQ-A, RQ2(유지 확인) | 도구 [확인] |

- 한국어 번역판 주의: CSI, NASA-TLX, SUS, 소유감 척도의 검증된 한국어판은 이번에 찾지 않았다 [미확인]. 쓰기 전에 KCI에서 번역·타당화 논문을 찾거나, 번역-역번역 절차를 방법 절에 적는다.

---

## 착수 전에 팀이 직접 확인할 것

| 항목 | 방법 |
|---|---|
| `eleven_v4`에서 with-timestamps가 동작하는지, 한국어 글자 단위 시각이 음절과 맞는지 | 1주차에 10문장 호출 후 MFA 결과와 비교 |
| Voice Changer v2의 `melody_strength`·`cadence_strength`가 한국어 시범 녹음에서 억양·쉼을 얼마나 보존하는지 | 동의받은 팀원 녹음으로 0, 0.5, 1 세 값 비교 |
| Rhubarb `phonetic` 인식기의 한국어 입모양 품질, LICENSE.md 종류 | 5개 대사로 시험, 저장소의 LICENSE.md 열람 |
| webMUSHRA LICENSE.txt 조건, MFA 도구 라이선스 | 저장소에서 열람 |
| 모두의 말뭉치 약관 본문, AI허브 음성의 해외 서버 전송 가능 여부 | 약관 열람, NIA 문의 |
| CLOVA Voice 요금, LLM 제공사 모델·요금 | 공식 요금 페이지 |
| 44.1kHz 이상 PCM 출력에 필요한 요금제 | ElevenLabs 공식 문서·요금 페이지 (Q12 결정 전) |
| `eleven_v3`·`eleven_multilingual_v2`의 속도 설정 범위 | G1에서 직접 호출 |
| 12~20음절 대사에서의 안정성, 오디오 태그가 든 문장의 문자 정렬(태그 문자가 타임스탬프에 끼는지) | G1에서 10문장 호출 |
| 선행연구 #6의 저자 표기 | IEEE Xplore 원문 |
