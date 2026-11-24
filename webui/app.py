"""Reader UI for the Bangla book page OCR.

One page image in, its printed page identity out, plus the transcription.
Run with:  python webui/app.py   (binds 127.0.0.1:8090)
"""

import base64
import io
import json
import os
import re
import sys
import threading
import time
import uuid
from pathlib import Path

import requests
from flask import Flask, jsonify, render_template, request
from PIL import Image, UnidentifiedImageError

ROOT = Path(__file__).resolve().parent.parent
OCR_DIR = ROOT / "ocr"
if str(OCR_DIR) not in sys.path:
    sys.path.insert(0, str(OCR_DIR))

from metrics import classify_hypothesis, words  # noqa: E402

MODEL = "qwen3.5-4b-hauhaucs"
WEBUI_PORT = int(os.environ.get("WEBUI_PORT", "8090"))
OCR_PORT = int(os.environ.get("OCR_PORT", "8085"))
OCR_URL = f"http://127.0.0.1:{OCR_PORT}/v1/chat/completions"
HEALTH_URL = f"http://127.0.0.1:{OCR_PORT}/health"
PROMPT = (
    "Transcribe all text visible in this image. "
    "Output only the transcribed text, nothing else."
)
TIMEOUT_S = 400
MAX_UPLOAD = 15 * 1024 * 1024
UPLOAD_MAX_AGE = 60 * 60
ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".webp"}
FORMAT_MIME = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}
MOCK = os.environ.get("MOCK_ENGINE", "0").strip() == "1"

WEBUI_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = WEBUI_DIR / "uploads"
FIXTURE_DIR = WEBUI_DIR / "fixtures"
PAGE_INDEX_FILE = WEBUI_DIR / "page_index.json"

try:
    PAGE_INDEX = json.loads(PAGE_INDEX_FILE.read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError):
    PAGE_INDEX = {}

SAMPLE_RE = re.compile(r"(?:BGS|BIO|CHEM|PHYS)_[0-9a-f]{8}", re.IGNORECASE)


def lookup_page(filename):
    """Resolve the benchmark sample id carried by an upload's filename."""
    match = SAMPLE_RE.search(filename or "")
    if not match:
        return {"indexed": False}
    sample_id = match.group(0)
    prefix, _, digest = sample_id.partition("_")
    key = f"{prefix.upper()}_{digest.lower()}"
    entry = PAGE_INDEX.get(key)
    if not entry or entry.get("page") is None:
        return {"indexed": False}
    return {
        "indexed": True,
        "subject": entry.get("subject"),
        "chapter": entry.get("chapter"),
        "page": entry.get("page"),
        "source": entry.get("source"),
    }


def plain_status(text, output_class, bangla_share):
    """One reader-facing verdict, with no research codes behind it."""
    if output_class == "empty" or not text.strip():
        return {
            "label": "Needs a look",
            "tone": "review",
            "note": (
                "No text could be read on this page. Try a sharper or straighter "
                "photo, or one taken in better light."
            ),
        }
    if output_class == "runaway":
        return {
            "label": "Needs a look",
            "tone": "review",
            "note": (
                "The reading started repeating itself, so the text below may be "
                "incomplete. Run the page again."
            ),
        }
    if bangla_share < 10.0:
        return {
            "label": "Needs a look",
            "tone": "review",
            "note": (
                "Very little Bangla was found on this page. Check that the photo "
                "shows a Bangla book page and that the text is sharp."
            ),
        }
    return {
        "label": "Text recognised",
        "tone": "ok",
        "note": "The page was read and the text is ready below.",
    }


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD + 1024 * 1024
app.json.ensure_ascii = False

_run_lock = threading.Lock()


class ModelCallError(Exception):
    def __init__(self, code, message, hint, status=502):
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint
        self.status = status


def cleanup_uploads():
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    now = time.time()
    for path in UPLOAD_DIR.iterdir():
        if not path.is_file():
            continue
        try:
            if now - path.stat().st_mtime > UPLOAD_MAX_AGE:
                path.unlink()
        except OSError:
            pass


def engine_state():
    if MOCK:
        return {
            "engine": "up",
            "url": OCR_URL,
            "model": MODEL,
            "latency_ms": 0.0,
            "mock": True,
        }
    started = time.perf_counter()
    up = False
    try:
        response = requests.get(HEALTH_URL, timeout=2)
        up = response.status_code == 200
    except requests.RequestException:
        pass
    return {
        "engine": "up" if up else "down",
        "url": OCR_URL,
        "model": MODEL,
        "latency_ms": round((time.perf_counter() - started) * 1000, 1),
        "mock": False,
    }


def error_payload(code, message, hint, status=400, engine=None):
    return (
        jsonify(
            {
                "ok": False,
                "error": {"code": code, "message": message, "hint": hint},
                "engine": engine if engine is not None else engine_state(),
                "page": None,
                "status": None,
                "text": "",
                "mock": MOCK,
            }
        ),
        status,
    )


def bangla_token_share(text):
    tokens = words(text)
    if not tokens:
        return 0.0
    bangla_tokens = [
        token for token in tokens if any("\u0980" <= ch <= "\u09ff" for ch in token)
    ]
    return len(bangla_tokens) / len(tokens) * 100.0


def call_model(image_bytes, mime):
    if MOCK:
        text = (FIXTURE_DIR / "mock_transcription.txt").read_text(encoding="utf-8").strip()
        return {
            "text": text,
            "status": 200,
            "response": {
                "mock": True,
                "choices": [
                    {"message": {"content": text}, "finish_reason": "mock"}
                ],
                "usage": {},
            },
            "completion_tokens": None,
            "finish_reason": "mock",
            "usage": {},
        }

    body = {
        "model": MODEL,
        "temperature": 0,
        "max_tokens": 2000,
        "stream": False,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": "data:%s;base64,%s"
                            % (mime, base64.b64encode(image_bytes).decode("ascii"))
                        },
                    },
                    {"type": "text", "text": PROMPT},
                ],
            }
        ],
        "chat_template_kwargs": {"enable_thinking": False},
    }

    try:
        response = requests.post(OCR_URL, json=body, timeout=TIMEOUT_S)
    except requests.Timeout:
        raise ModelCallError(
            "timeout",
            f"The engine did not answer within {TIMEOUT_S} seconds.",
            f"The engine may be stuck or the page too large. Restart llama-server on :{OCR_PORT} and try again.",
            504,
        )
    except requests.ConnectionError:
        raise ModelCallError(
            "engine_lost",
            "The engine stopped responding before returning a result (timeout or connection loss).",
            f"Start llama-server on 127.0.0.1:{OCR_PORT} again, then rerun the page.",
            502,
        )
    except requests.RequestException as exc:
        raise ModelCallError(
            "engine_lost",
            f"The request to the engine failed: {type(exc).__name__}.",
            f"Check that llama-server is running on 127.0.0.1:{OCR_PORT}, then rerun.",
            502,
        )

    try:
        body_text = response.content.decode("utf-8")
    except UnicodeDecodeError:
        raise ModelCallError(
            "bad_response",
            "The engine returned non-UTF-8 bytes instead of JSON.",
            "Restart llama-server. If this repeats, the server process or its output is corrupted.",
            502,
        )

    if response.status_code != 200:
        excerpt = body_text.strip().replace("\n", " ")[:300]
        raise ModelCallError(
            "upstream_error",
            f"The engine returned HTTP {response.status_code}.",
            f"Engine said: {excerpt or '(empty body)'}",
            502,
        )

    try:
        payload = json.loads(body_text)
        message = payload["choices"][0]["message"]
        text = (message.get("content") or "").strip()
        usage = payload.get("usage") or {}
        finish_reason = payload["choices"][0].get("finish_reason")
    except (json.JSONDecodeError, KeyError, IndexError, TypeError):
        raise ModelCallError(
            "bad_response",
            "The engine response was not a usable chat completion.",
            "Restart llama-server and confirm the model is loaded at /v1/chat/completions.",
            502,
        )

    return {
        "text": text,
        "status": response.status_code,
        "response": payload,
        "completion_tokens": usage.get("completion_tokens"),
        "finish_reason": finish_reason,
        "usage": usage,
    }


def run_ocr():
    engine = engine_state()
    if engine["engine"] != "up":
        return error_payload(
            "engine_offline",
            "The OCR engine is offline.",
            f"Start llama-server for qwen3.5-4b-hauhaucs on 127.0.0.1:{OCR_PORT}, then refresh this page.",
            503,
            engine,
        )

    upload = request.files.get("image")
    if upload is None or not upload.filename:
        return error_payload(
            "upload_rejected",
            "No image was included in the request.",
            "Choose a PNG, JPEG or WebP page image and try again.",
            engine=engine,
        )

    extension = Path(upload.filename).suffix.lower()
    if extension not in ALLOWED_EXT:
        return error_payload(
            "upload_rejected",
            f"Unsupported file type: {extension or 'unknown'}.",
            "Use PNG, JPEG or WebP. GIF and PDF are not accepted.",
            engine=engine,
        )

    image_bytes = upload.read(MAX_UPLOAD + 1)
    if not image_bytes:
        return error_payload(
            "upload_rejected",
            "The uploaded image was empty.",
            "Choose a valid PNG, JPEG or WebP file and try again.",
            engine=engine,
        )
    if len(image_bytes) > MAX_UPLOAD:
        return error_payload(
            "upload_rejected",
            "The image is larger than 15 MB.",
            "Resize or re-encode the page to 15 MB or less, then try again.",
            413,
            engine,
        )

    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            width, height = image.size
            image_format = image.format
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        return error_payload(
            "upload_rejected",
            "The file could not be read as an image.",
            "Re-export the page as PNG, JPEG or WebP and try again.",
            engine=engine,
        )

    mime = FORMAT_MIME.get(image_format)
    if mime is None:
        return error_payload(
            "upload_rejected",
            f"Unsupported image format: {image_format or 'unknown'}.",
            "Use PNG, JPEG or WebP. GIF and PDF are not accepted.",
            engine=engine,
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    saved_path = UPLOAD_DIR / f"{uuid.uuid4().hex}{extension}"
    saved_path.write_bytes(image_bytes)
    page = lookup_page(upload.filename)

    try:
        try:
            result = call_model(image_bytes, mime)
        except ModelCallError as exc:
            return error_payload(
                exc.code, exc.message, exc.hint, exc.status
            )

        text = result["text"]
        output_class = classify_hypothesis(text)
        status = plain_status(text, output_class, bangla_token_share(text))

        return jsonify(
            {
                "ok": True,
                "error": None,
                "engine": engine,
                "page": page,
                "status": status,
                "text": text,
                "mock": MOCK,
            }
        )
    finally:
        try:
            saved_path.unlink()
        except OSError:
            pass


@app.before_request
def before_request():
    cleanup_uploads()


@app.get("/")
def index():
    return render_template(
        "index.html",
        model=MODEL,
        port=OCR_PORT,
        mock=MOCK,
    )


@app.get("/api/health")
def health():
    return jsonify(engine_state())


@app.post("/api/ocr")
def ocr():
    if not _run_lock.acquire(blocking=False):
        return error_payload(
            "busy",
            "A run is already in flight.",
            "Wait for it to finish or press Cancel, then try again.",
            409,
        )
    try:
        return run_ocr()
    finally:
        _run_lock.release()


@app.errorhandler(413)
def too_large(_error):
    return error_payload(
        "upload_rejected",
        "The upload is larger than 15 MB.",
        "Resize or re-encode the page to 15 MB or less, then try again.",
        413,
    )


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=WEBUI_PORT,
        debug=False,
        threaded=True,
        use_reloader=False,
    )
