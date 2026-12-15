# aiaiiai · 너목보

연기 경험이 적은 창작자가 한국어 캐릭터 대사를 만들고, 마음에 든 테이크의 쉼을 조절해 WAV로 저장하는 웹 프로토타입입니다.

## 내 캐릭터와 장면으로 제작

Python 3가 설치된 환경에서 저장소 루트를 연 뒤 다음 명령을 실행합니다.

```bash
python3 prototype/serve.py --configure
```

터미널에 본인의 ElevenLabs API 키를 입력합니다. 음색 ID는 Enter를 눌러 기본값을 쓰거나 계정에서 사용할 수 있는 ID를 입력하세요. 키는 서버 프로세스에만 두며 화면이나 저장소에 기록하지 않습니다. 환경 변수 `ELEVENLABS_API_KEY`와 선택 항목인 `ELEVENLABS_VOICE_ID`를 미리 설정했다면 `--configure` 없이 실행할 수 있습니다. 브라우저에서 [작업실](http://127.0.0.1:8766/)을 엽니다.

1. **캐릭터 만들기**에서 이름과 대표 대사를 입력합니다. 말투 초안의 대표 대사를 들어본 뒤 캐릭터를 저장합니다.
2. **이번 장면 연출**에 실제 대사와 장면 설명을 각각 입력합니다. 같은 ElevenLabs 음색으로 두 가지 속도와 억양 변동을 적용한 후보를 만듭니다.
3. 마음에 든 후보를 바로 승인하거나, 쉼을 조절하고 **A 원본**과 **B 수정본**을 듣습니다. **승인 → WAV 저장**으로 마칩니다.

구절 사이의 쉼을 편집하려면 대사에 ‘…’나 쉼표를 넣으세요. 첫 구절 경계에서 두 구절을 합성하고 편집할 무음을 붙입니다. 구절을 나누지 않은 대사는 전체를 합성한 뒤 바로 승인할 수 있습니다. 편집한 WAV의 쉼 전후 샘플은 원본과 같습니다.

초안은 대표 대사의 문장 부호로 말투를 정합니다. 후보의 속도·변동·쉼은 대표 대사와 장면 설명의 한국어 표현을 간단한 규칙으로 해석해 정합니다. 대표 대사와 실제 대사만 ElevenLabs로 전송합니다. 캐릭터 이름과 장면 설명은 외부로 보내지 않습니다. 합성은 ElevenLabs 계정의 크레딧을 사용합니다. 저장한 캐릭터 한 명과 미리듣기는 해당 브라우저에 남고, 후보와 승인 상태는 현재 페이지에서 유지됩니다.

## API 키 없이 예시 체험

`python3 prototype/serve.py`로 실행하고 상단 **예시 체험**을 고릅니다. 미리 합성한 두 후보로 쉼 편집과 WAV 저장을 할 수 있습니다. 직접 제작과 예시 체험 모두 16 kHz, 16비트 PCM 모노 WAV를 내보냅니다.

예시 음성은 Meta AI의 [MMS 한국어 TTS 모델](https://huggingface.co/facebook/mms-tts-kor)로 합성했습니다. 구절별로 합성한 뒤 경계를 페이드 처리하고 무음을 삽입했습니다. 예시 음성은 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 비상업 연구 시연용입니다.

[연구계획서](https://github.com/THISISMYCOSMOS/aiaiiai/blob/feat/docs/planning/research-plan-2026-12-13.pdf) · [ElevenLabs 합성 API](https://elevenlabs.io/docs/api-reference/text-to-speech/convert)
