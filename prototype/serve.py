"""Local prototype server. The ElevenLabs credential stays in this process."""

import argparse
import base64
import getpass
import io
import json
import os
import re
from array import array
from dataclasses import dataclass, replace
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import wave


ROOT = Path(__file__).resolve().parent
RATE = 16_000
DEFAULT_VOICE = "JBFqnCBsd6RMkjVDRZzb"
MODEL = "eleven_multilingual_v2"
MAX_AUDIO = RATE * 2 * 90
PHRASE_BREAK = re.compile(r"[…,，;；]+|\.{2,}|[.!?。！？]+(?=\s)")
HAS_SPEECH = re.compile(r"\w", re.UNICODE)


class StudioError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Delivery:
    label: str
    speed: float
    stability: float
    style: float
    pause_ms: int

    def settings(self):
        return {
            "speed": round(self.speed, 2),
            "stability": self.stability,
            "style": self.style,
            "similarity_boost": 0.8,
            "use_speaker_boost": True,
        }


def line_style(signature):
    if "!" in signature or "！" in signature:
        return Delivery("힘 있게 끊어 읽기", 1.06, .47, .23, 260)
    if any(mark in signature for mark in ("…", "...", "?", "？")):
        return Delivery("여운을 두고 읽기", .94, .56, .12, 430)
    return Delivery("담담하게 읽기", 1.0, .65, .09, 320)


def scene_variants(signature, scene):
    baseline = line_style(signature)
    if re.search(r"숨기|들키|티 (?:안|내고 싶지|나지)|무심|덤덤|담담|참는|차분|조용", scene):
        direction = Delivery("감정을 눌러서", .96, .72, .07, 300)
    elif re.search(r"긴장|망설|불안|놀라|의심|당황|주저|무서|조심", scene):
        direction = Delivery("망설임을 담아서", .91, .51, .15, 440)
    elif re.search(r"화가|분노|화난|억울|짜증|단호|재촉|다급|급하", scene):
        direction = Delivery("짧고 단호하게", 1.09, .49, .24, 240)
    elif re.search(r"슬프|슬퍼|슬픔|울먹|울면서|작별|쓸쓸|미안", scene):
        direction = Delivery("목소리를 가라앉혀", .88, .59, .12, 460)
    elif re.search(r"기뻐|기쁘|기쁨|신나|신났|반갑|행복|들뜬|설레|환하게", scene):
        direction = Delivery("반가움을 드러내서", 1.05, .42, .26, 290)
    else:
        direction = replace(baseline, label="담백한 전달")
    speed = (2 * direction.speed + baseline.speed) / 3
    first = replace(direction, speed=min(1.14, speed + .06))
    second = replace(
        direction, label=direction.label + " · 한 박자 두고",
        speed=max(.78, speed - .06), stability=max(.34, direction.stability - .10),
        style=min(.40, direction.style + .06), pause_ms=direction.pause_ms + 180,
    )
    return first, second


def required(payload, key, label, limit):
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise StudioError(f"{label} 입력해 주세요.")
    value = value.strip()
    if len(value) > limit:
        raise StudioError(f"{label} {limit}자까지 입력해 주세요.")
    return value


def spoken_text(payload, key, label):
    value = required(payload, key, label, 180)
    if not HAS_SPEECH.search(value) or re.search(r"[<>\[\]]", value):
        raise StudioError(f"{label} 말할 문장만 입력해 주세요.")
    return value


def split_phrase(text):
    for match in PHRASE_BREAK.finditer(text):
        first, second = text[:match.end()].strip(), text[match.end():].strip()
        if HAS_SPEECH.search(first) and HAS_SPEECH.search(second):
            return first, second
    return None


def prepare_edge(pcm):
    # Trim the synthetic leading/trailing silence. Fade only at the gap-facing edges.
    samples = array("h")
    samples.frombytes(pcm)
    if os.sys.byteorder != "little":
        samples.byteswap()
    peak = max(map(abs, samples))
    cutoff = max(32, int(peak * .012))
    start = next((i for i, sample in enumerate(samples) if abs(sample) >= cutoff), None)
    if start is None:
        raise StudioError("음성에 발화가 들어 있지 않습니다. 다시 시도해 주세요.", 502)
    end = next(i for i in range(len(samples) - 1, start - 1, -1) if abs(samples[i]) >= cutoff)
    return samples[max(0, start - 160):end + 161]


def gap_edge(pcm, trailing):
    samples = prepare_edge(pcm)
    fade = min(120, len(samples))
    for offset in range(fade):
        index = len(samples) - 1 - offset if trailing else offset
        samples[index] = round(samples[index] * offset / fade)
    if os.sys.byteorder != "little":
        samples.byteswap()
    return samples.tobytes()


def wav_base64(pcm):
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(pcm)
    return base64.b64encode(output.getvalue()).decode("ascii")


class ElevenLabs:
    def __init__(self, api_key, voice_id):
        self.api_key = api_key
        self.voice_id = voice_id

    def speak(self, text, delivery, **context):
        if not self.api_key:
            raise StudioError("ElevenLabs API 키를 설정한 뒤 직접 제작을 시작해 주세요.", 503)
        data = {"text": text, "model_id": MODEL, "voice_settings": delivery.settings(), **context}
        request = Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}?output_format=pcm_16000",
            data=json.dumps(data).encode(),
            headers={"xi-api-key": self.api_key, "Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=25) as response:
                audio = response.read(MAX_AUDIO + 1)
                mime = response.headers.get_content_type()
        except HTTPError as error:
            if error.code in (401, 403):
                raise StudioError("ElevenLabs API 키·합성 권한·잔여 크레딧을 확인해 주세요.", 502) from None
            if error.code == 429:
                raise StudioError("ElevenLabs 요청 한도에 도달했습니다. 잠시 뒤 다시 시도해 주세요.", 503) from None
            if error.code == 404:
                raise StudioError("설정한 ElevenLabs 음색 ID를 확인해 주세요.", 502) from None
            raise StudioError(f"ElevenLabs 합성에 실패했습니다 (HTTP {error.code}).", 502) from None
        except (URLError, OSError):
            raise StudioError("ElevenLabs에 연결하지 못했습니다. 네트워크를 확인해 주세요.", 502) from None
        # PCM is raw little-endian 16-bit audio. Reject errors or compressed responses.
        if (len(audio) < RATE // 10 or len(audio) > MAX_AUDIO or len(audio) % 2
                or audio.startswith((b"RIFF", b"ID3")) or "mpeg" in mime
                or mime == "application/json"):
            raise StudioError("ElevenLabs의 PCM 음성 응답을 읽지 못했습니다.", 502)
        return audio


def profile_preview(payload, speaker):
    required(payload, "name", "캐릭터 이름을", 30)
    signature = spoken_text(payload, "signature", "대표 대사를")
    delivery = line_style(signature)
    return {
        "wav": wav_base64(speaker.speak(signature, delivery)),
        "label": delivery.label,
        "speed": delivery.settings()["speed"],
    }


def generate_take(payload, speaker):
    signature = spoken_text(payload, "signature", "대표 대사를")
    text = spoken_text(payload, "line", "이번 대사를")
    scene = required(payload, "scene", "장면 설명을", 500)
    variant = payload.get("variant")
    if type(variant) is not int or variant not in (0, 1):
        raise StudioError("후보 연출을 확인해 주세요.")
    delivery = scene_variants(signature, scene)[variant]
    phrases = split_phrase(text)
    result = {
        "id": f"0{variant + 1}",
        "title": f"0{variant + 1} · {delivery.label}",
        "speed": delivery.settings()["speed"],
    }
    if not phrases:
        return {**result, "wav": wav_base64(speaker.speak(text, delivery))}
    first, second = phrases
    left = gap_edge(speaker.speak(first, delivery, next_text=second), trailing=True)
    right = gap_edge(speaker.speak(second, delivery, previous_text=first), trailing=False)
    silence = bytes(delivery.pause_ms * RATE // 1000 * 2)
    start = len(left) // 2
    return {
        **result, "wav": wav_base64(left + silence + right),
        "pause": [start, start + len(silence) // 2],
        "phrases": [first, second],
    }


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, speaker, **kwargs):
        self.speaker = speaker
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def json_response(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def local_hosts(self):
        port = self.server.server_port
        return (f"127.0.0.1:{port}", f"localhost:{port}")

    def do_GET(self):
        if self.headers.get("Host") not in self.local_hosts():
            return self.json_response({"error": "로컬 작업실에서 접속해 주세요."}, 403)
        if self.path == "/api/status":
            return self.json_response({"connected": bool(self.speaker.api_key), "voice": self.speaker.voice_id})
        if self.path in ("/", "/index.html", "/audio.js", "/studio.js", "/studio.css") or re.fullmatch(
            r"/assets/(?:demo\.json|profile\.wav|take-0[12]\.wav)", self.path
        ):
            return super().do_GET()
        self.send_error(404)

    def do_POST(self):
        host = self.headers.get("Host")
        if (host not in self.local_hosts() or self.headers.get("Origin") != f"http://{host}"
                or self.headers.get_content_type() != "application/json"):
            return self.json_response({"error": "로컬 작업실에서 요청해 주세요."}, 403)
        action = {"/api/profile/preview": profile_preview, "/api/takes": generate_take}.get(self.path)
        if action is None:
            return self.json_response({"error": "요청 경로를 확인해 주세요."}, 404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size < 1 or size > 8192:
                raise ValueError
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError
            result = action(payload, self.speaker)
        except StudioError as error:
            return self.json_response({"error": str(error)}, error.status)
        except (ValueError, UnicodeError):
            return self.json_response({"error": "입력 형식을 확인해 주세요."}, 400)
        self.json_response(result)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--configure", action="store_true", help="터미널에서 키와 음색 ID 입력")
    args = parser.parse_args()
    key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    voice = os.getenv("ELEVENLABS_VOICE_ID", DEFAULT_VOICE).strip()
    if args.configure:
        key = key or getpass.getpass("ElevenLabs API 키: ").strip()
        voice = input(f"음색 ID (Enter = {voice}): ").strip() or voice
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,80}", voice):
        parser.error("유효한 ElevenLabs 음색 ID를 입력해 주세요.")
    speaker = ElevenLabs(key, voice)
    with ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, speaker=speaker)) as server:
        print(f"너목보 작업실 · http://127.0.0.1:{server.server_port}/", flush=True)
        if not key:
            print("예시 체험으로 실행 중입니다. 직접 제작은 --configure로 시작해 주세요.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
