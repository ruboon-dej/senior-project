import json
import os
import shutil
import tempfile
import threading
import time
import uuid
from contextlib import contextmanager
from typing import Iterator, List, Optional
from urllib.parse import quote

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from pythainlp import word_tokenize
from models.schemas import (
    RecognizedSign,
    PersonalSignResponse,
    SignCandidate,
    SignEntry,
    TestClipResponse,
    ThaiToThSLRequest,
    ThaiToThSLResponse,
    ThSLToThaiResponse,
)
from thsl2thai import (
    TEST_CLIPS_DIR,
    VideoError,
    add_personal_example,
    delete_personal_examples,
    personal_counts,
    recognize_video,
    sign_info,
)
from thai2thsl import lookup, pose_sequence, find_unknown_words
from pronouns import normalize_pronouns, unsupported_pronouns
from thai2thsl import TOKENIZER_ENGINE
from gloss_backends import get_glosses
from name_handling import split_by_names, fingerspell, MAX_SPELL_LETTERS

router = APIRouter(prefix="/api/translate", tags=["translate"])

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "outputs")
os.makedirs(OUTPUT_DIR, exist_ok=True)

pose_sequence_lock = threading.Lock()


@router.post("/thai-to-thsl", response_model=ThaiToThSLResponse)
def thai_to_thsl(payload: ThaiToThSLRequest, request: Request) -> ThaiToThSLResponse:
    text = normalize_pronouns(payload.text, TOKENIZER_ENGINE)
    if not text.strip():
        raise HTTPException(
            status_code=404,
            detail="ไม่มีคำที่แปลได้หลังตัดสรรพนามที่ไม่มีข้อมูลท่ามือ",
        )

    tokens = word_tokenize(text, engine=TOKENIZER_ENGINE)
    segments = split_by_names(tokens, lambda word: bool(find_unknown_words(word)))

    glosses_decoded = []
    unknown_words = []
    spelled_names = []
    skipped_names = []

    for kind, value in segments:
        if kind == "name":
            letters = fingerspell(value)
            _, missing_letters = lookup(letters)
            if 0 < len(letters) <= MAX_SPELL_LETTERS and not missing_letters:
                glosses_decoded.extend(letters)
                spelled_names.append(value)
            else:
                skipped_names.append(value)
        elif value.strip():
            unknown_words.extend(find_unknown_words(value))
            glosses_decoded.extend(get_glosses(value))

    pose_list, not_found_list = lookup(list(glosses_decoded))

    if len(pose_list) == 0:
        if unknown_words:
            detail = "ระบบไม่รู้จักคำ: " + ", ".join(unknown_words) + " จึงแปลไม่ได้"
        elif skipped_names:
            detail = "สะกดชื่อด้วยนิ้วมือไม่ได้: " + ", ".join(skipped_names) + " จึงแปลไม่ได้"
        else:
            detail = "There is no glosses matched with the database"
        raise HTTPException(status_code=404, detail=detail)

    unique_name = f"{uuid.uuid4().hex}.mp4"
    unique_path = os.path.join(OUTPUT_DIR, unique_name)
    with pose_sequence_lock:
        pose_sequence(pose_list)
        shutil.move("quick_test.mp4", unique_path)

    video_url = str(request.base_url).rstrip("/") + f"/videos/{unique_name}"

    messages = []
    if spelled_names:
        messages.append("สะกดชื่อด้วยนิ้วมือ: " + ", ".join(spelled_names))
    if skipped_names:
        messages.append(
            "ข้ามชื่อ (ยาวเกินหรือไม่มีท่าอักษร): " + ", ".join(skipped_names)
        )
    if unknown_words:
        messages.append(
            "ระบบไม่รู้จักคำ: " + ", ".join(unknown_words) + " (ข้ามในการแปล)"
        )
    if not_found_list:
        messages.append("ไม่มีท่าสำหรับ: " + ", ".join(not_found_list))
    no_data = unsupported_pronouns(payload.text, TOKENIZER_ENGINE)
    if no_data:
        messages.append(
            "ไม่มีข้อมูลสรรพนาม: " + ", ".join(no_data) + " (ข้ามในการแปล)"
        )
    missing_message = " | ".join(messages) if messages else None

    return ThaiToThSLResponse(
        inputText=payload.text,
        glosses=list(glosses_decoded),
        videoUrl=video_url,
        notFound=not_found_list,
        missingMessage=missing_message,
    )


MAX_UPLOAD_BYTES = 50 * 1024 * 1024
LOW_CONFIDENCE = 0.5
VIDEO_SUFFIXES = {".webm", ".mp4", ".mov"}


@contextmanager
def saved_upload(video: UploadFile) -> Iterator[str]:
    """Stream an uploaded video to a temp file (size-checked); delete it afterwards."""
    suffix = os.path.splitext(video.filename or "")[1].lower()
    if suffix not in VIDEO_SUFFIXES:
        suffix = ".webm"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp_path = tmp.name
        size = 0
        while chunk := video.file.read(1024 * 1024):
            size += len(chunk)
            if size > MAX_UPLOAD_BYTES:
                break
            tmp.write(chunk)
    try:
        if size > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="ไฟล์วิดีโอใหญ่เกิน 50 MB")
        if size == 0:
            raise HTTPException(status_code=400, detail="ไม่ได้รับไฟล์วิดีโอ")
        yield tmp_path
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def reference_url(request: Request, gloss: str) -> Optional[str]:
    video = sign_info()[gloss].video
    if not video:
        return None
    return str(request.base_url).rstrip("/") + "/reference/" + quote(video)


# Plain `def`: recognition is CPU-bound, so FastAPI runs it in a worker thread.
@router.post("/thsl-to-thai", response_model=ThSLToThaiResponse)
def thsl_to_thai(request: Request, video: UploadFile = File(...)) -> ThSLToThaiResponse:
    with saved_upload(video) as tmp_path:
        try:
            segments, frames = recognize_video(tmp_path)
        except VideoError as err:
            raise HTTPException(status_code=422, detail=str(err))

    if not segments:
        raise HTTPException(
            status_code=422,
            detail="ไม่พบท่ามือในวิดีโอ กรุณายกมือขึ้นทำท่าให้อยู่ในกล้อง",
        )

    signs = []
    warnings = []
    for seg in segments:
        best = seg.candidates[0]
        signs.append(RecognizedSign(
            startSec=round(seg.start_s, 2),
            endSec=round(seg.end_s, 2),
            gloss=best.gloss,
            text=best.text,
            score=round(best.score, 3),
            candidates=[
                SignCandidate(
                    gloss=c.gloss,
                    text=c.text,
                    score=round(c.score, 3),
                    meaning=sign_info()[c.gloss].meaning,
                    referenceUrl=reference_url(request, c.gloss),
                    personal=c.personal,
                )
                for c in seg.candidates
            ],
        ))
        if best.score < LOW_CONFIDENCE:
            warnings.append(
                f"ไม่แน่ใจท่าที่ {len(signs)} ({seg.start_s:.1f}-{seg.end_s:.1f} วินาที): "
                + " / ".join(c.text for c in seg.candidates[:3])
            )

    return ThSLToThaiResponse(
        # Recognized words in signing order; ThSL grammar is not reordered yet.
        text="".join(s.text for s in signs),
        confidence=round(sum(s.score for s in signs) / len(signs), 3),
        glosses=[s.gloss for s in signs],
        signs=signs,
        framesProcessed=frames,
        warnings=warnings,
    )


PDF_MAX_BYTES = 10 * 1024 * 1024
PDF_MAX_PAGES = 5
PDF_MAX_CHARS = 300


@router.post("/extract-pdf")
async def extract_pdf(file: UploadFile = File(...)):
    data = await file.read()
    if len(data) > PDF_MAX_BYTES:
        raise HTTPException(status_code=413, detail="The PDF is larger than 10 MB.")
    try:
        from pypdf import PdfReader
    except ImportError:
        raise HTTPException(
            status_code=503, detail="PDF reading is not installed on the server."
        )
    try:
        import io

        reader = PdfReader(io.BytesIO(data))
        parts = []
        for page in reader.pages[:PDF_MAX_PAGES]:
            parts.append(page.extract_text() or "")
            if sum(len(part) for part in parts) > PDF_MAX_CHARS * 4:
                break
    except Exception:
        raise HTTPException(status_code=400, detail="Could not read this PDF.")
    text = " ".join(" ".join(parts).split())
    if not text:
        raise HTTPException(
            status_code=422,
            detail="No text found in this PDF. Scanned PDFs are not supported.",
        )
    truncated = len(text) > PDF_MAX_CHARS
    if truncated:
        cut = text[:PDF_MAX_CHARS]
        space = cut.rfind(" ")
        text = cut[:space] if space > PDF_MAX_CHARS // 2 else cut
    return {"text": text, "truncated": truncated}


@router.get("/signs", response_model=List[SignEntry])
def list_signs(request: Request) -> List[SignEntry]:
    """Every recognizable dictionary sign, with how many personal examples it has."""
    counts = personal_counts()
    return [
        SignEntry(
            gloss=gloss,
            text=info.thai,
            english=info.english,
            meaning=info.meaning,
            referenceUrl=reference_url(request, gloss),
            personalCount=counts.get(gloss, 0),
        )
        for gloss, info in sorted(sign_info().items(), key=lambda kv: (kv[1].thai, kv[0]))
    ]


@router.post("/thsl-to-thai/personal-signs", response_model=PersonalSignResponse)
def teach_sign(video: UploadFile = File(...), gloss: str = Form(...)) -> PersonalSignResponse:
    """Teach mode: store a recording of one sign as the user's own example."""
    if gloss not in sign_info():
        raise HTTPException(status_code=404, detail=f"ไม่พบท่า {gloss} ในพจนานุกรม")
    with saved_upload(video) as tmp_path:
        try:
            count = add_personal_example(tmp_path, gloss)
        except VideoError as err:
            raise HTTPException(status_code=422, detail=str(err))
    return PersonalSignResponse(gloss=gloss, count=count)


@router.delete("/thsl-to-thai/personal-signs/{gloss}", response_model=PersonalSignResponse)
def forget_sign(gloss: str) -> PersonalSignResponse:
    """Delete all personal examples of one sign."""
    if gloss not in sign_info():
        raise HTTPException(status_code=404, detail=f"ไม่พบท่า {gloss} ในพจนานุกรม")
    delete_personal_examples(gloss)
    return PersonalSignResponse(gloss=gloss, count=0)


@router.post("/thsl-to-thai/test-clips", response_model=TestClipResponse)
def save_test_clip(video: UploadFile = File(...), label: str = Form(...)) -> TestClipResponse:
    """Keep a camera recording + the words the user actually signed, for
    measuring recognition accuracy (see eval_thsl_clips.py)."""
    words = label.split()
    if not words or len(label) > 300:
        raise HTTPException(status_code=400, detail="กรุณาพิมพ์คำที่ทำท่า (ไม่เกิน 300 ตัวอักษร)")
    with saved_upload(video) as tmp_path:
        clip_id = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]
        os.makedirs(TEST_CLIPS_DIR, exist_ok=True)
        video_name = clip_id + os.path.splitext(tmp_path)[1]
        shutil.move(tmp_path, os.path.join(TEST_CLIPS_DIR, video_name))
    with open(os.path.join(TEST_CLIPS_DIR, clip_id + ".json"), "w", encoding="utf8") as fh:
        json.dump({"video": video_name, "label": label.strip(), "words": words}, fh, ensure_ascii=False)
    return TestClipResponse(id=clip_id, words=words)
