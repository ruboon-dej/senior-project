import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from routers import translate

app = FastAPI(title="ThaiSL Translator API", version="0.1.0")

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "outputs")
os.makedirs(OUTPUT_DIR, exist_ok=True)
app.mount("/videos", StaticFiles(directory=OUTPUT_DIR), name="videos")

# e-TSL dictionary videos, played next to recognized signs (optional folder).
WORDS_DIR = os.path.join(os.path.dirname(__file__), "words")
if os.path.isdir(WORDS_DIR):
    app.mount("/reference", StaticFiles(directory=WORDS_DIR), name="reference")

# During local dev the frontend runs on a different port, so CORS must be
# enabled. Tighten allow_origins to your real domain(s) before deploying.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(translate.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
