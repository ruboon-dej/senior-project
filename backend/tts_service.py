import hashlib
import os
import threading

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

TTS_MODEL = os.getenv("TTS_MODEL", "makham_paradee")
MAX_CHARS = 300
CACHE_DIR = os.path.join(os.path.dirname(__file__), "outputs", "tts")
os.makedirs(CACHE_DIR, exist_ok=True)

app = FastAPI(title="Thai TTS service")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

lock = threading.Lock()
engine = None


class TTSRequest(BaseModel):
    text: str


def get_engine():
    global engine
    if engine is None:
        from pythaitts import TTS

        engine = TTS(pretrained=TTS_MODEL)
    return engine


@app.get("/health")
def health():
    return {"status": "ok", "model": TTS_MODEL}


@app.post("/tts")
def tts(payload: TTSRequest):
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Empty text")
    if len(text) > MAX_CHARS:
        raise HTTPException(status_code=400, detail=f"Text longer than {MAX_CHARS} characters")
    key = hashlib.sha1(f"{TTS_MODEL}:{text}".encode("utf-8")).hexdigest()
    path = os.path.join(CACHE_DIR, f"{key}.wav")
    if not os.path.exists(path):
        try:
            with lock:
                tmp = path + ".tmp.wav"
                get_engine().tts(text, filename=tmp)
                os.replace(tmp, path)
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Speech synthesis unavailable: {exc}")
    return FileResponse(path, media_type="audio/wav")
