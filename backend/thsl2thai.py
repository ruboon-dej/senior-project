"""ThSL -> Thai: recognize signs in a camera/uploaded video.

Approach (one-shot template matching, no training data needed):

The e-TSL dictionary gives exactly one reference recording per sign
(`e-tsl-pose/*.pose`, extracted with MediaPipe Holistic). The input video is
run through the *same* extractor (`pose_format.utils.holistic.load_holistic`),
so query and templates share one landmark format.

1. Per frame, build a body-normalized feature vector: elbows + wrists relative
   to the shoulder centre, plus each hand's shape relative to its own wrist,
   all scaled by shoulder width (camera distance / resolution invariant).
   Missed hand detections are interpolated, and a lowered (resting) hand is
   mapped to a fixed value, because on close webcam framing it is out of view.
2. "Active" frames are those where a wrist is raised above the resting height.
   Templates are trimmed to their active span; the query is split into one
   segment per sign wherever both hands drop back to rest.
3. Each segment is resampled to a fixed length and compared with every
   template by DTW. The query is also matched mirrored (left/right swapped) so
   left-handed signers are handled; the smaller distance wins.
4. The best gloss of each segment is mapped to Thai text.

Limitations: the user must lower their hands briefly between signs; Thai
output is the recognized words joined in signing order (no ThSL->Thai grammar
reordering yet); scores are relative similarities, not calibrated
probabilities.
"""

import hashlib
import json
import os
import re
import threading
from dataclasses import dataclass
from typing import Iterator, List, Optional, Tuple

import numpy as np

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
POSE_DIR = os.path.join(BACKEND_DIR, "e-tsl-pose")
CACHE_PATH = os.path.join(BACKEND_DIR, "models", "thsl_templates.npz")
FEATURE_VERSION = "v2"  # bump when feature extraction changes -> cache rebuilt

# MediaPipe Holistic layout as stored by pose_format:
# POSE(33) FACE(468) LEFT_HAND(21) RIGHT_HAND(21) [POSE_WORLD(33)]
L_SHOULDER, R_SHOULDER, L_ELBOW, R_ELBOW, L_WRIST, R_WRIST = 11, 12, 13, 14, 15, 16
LEFT_HAND = slice(33 + 468, 33 + 468 + 21)
RIGHT_HAND = slice(33 + 468 + 21, 33 + 468 + 42)

# A wrist higher than this (in shoulder widths below the shoulder line) is
# "signing". Dictionary signers rest at ~0.8-0.9.
ACTIVE_WRIST_Y = 0.7
REST_WRIST_Y = 0.75   # wrist lower than this = resting hand (see _frame_features)
REST_ELBOW_Y = 0.6    # elbows are clipped at this height
SEQ_LEN = 24          # frames each sign is resampled to before DTW
DTW_BAND = 6          # Sakoe-Chiba band radius (frames)
HAND_WEIGHT = 0.5     # weight of hand-shape features vs arm features
MIN_SIGN_S = 0.25     # shorter active runs are noise
MIN_GAP_S = 0.25      # shorter rests do not split two signs
TOP_K = 5

WORDS_DIR = os.path.join(BACKEND_DIR, "words")  # e-TSL source videos + metadata
TEST_CLIPS_DIR = os.path.join(BACKEND_DIR, "test_clips")  # user recordings + labels
PERSONAL_DIR = os.path.join(BACKEND_DIR, "personal_signs")  # taught examples (landmarks only)


@dataclass
class SignInfo:
    thai: str                      # display/output Thai word
    meaning: Optional[str] = None  # English meaning from e-TSL (tells senses apart)
    video: Optional[str] = None    # source video path relative to WORDS_DIR
    english: Optional[str] = None  # English headword from e-TSL, e.g. "think"


def _strip_variant(name: str) -> str:
    """'แม่(2)' -> 'แม่', 'x _sign1' -> 'x'."""
    name = re.sub(r"\s*_sign\d+$", "", name)
    return re.sub(r"\(\d+\)$", "", name).strip()


def _variant_key(name: str) -> str:
    """Pose stems are written both 'x _sign1' and 'x_sign1'."""
    return re.sub(r"\s+(?=_sign\d+$)", "", name.strip())


_sign_info: Optional[dict] = None
_sign_info_lock = threading.Lock()


def sign_info() -> dict:
    """Pose stem -> SignInfo, from words/*/metadata.json when available.

    Each words/<folder> holds one e-TSL entry: its Thai word (which is the pose
    stem, e.g. 'ตา(1)') and videos sign0, sign1, ... that map to the pose stems
    'X', 'X_sign1', ... (verified: identical frame counts for all 2,055 pairs).
    A few poses are named after the English folder instead (e.g. 'computer').
    """
    global _sign_info
    with _sign_info_lock:
        if _sign_info is not None:
            return _sign_info
        stems = {_variant_key(f[:-5]): f[:-5] for f in os.listdir(POSE_DIR) if f.endswith(".pose")}
        info = {}
        if os.path.isdir(WORDS_DIR):
            for folder in sorted(os.listdir(WORDS_DIR)):
                meta_path = os.path.join(WORDS_DIR, folder, "metadata.json")
                if not os.path.isfile(meta_path):
                    continue
                with open(meta_path, encoding="utf8") as fh:
                    meta = json.load(fh)
                thai = (meta.get("wrd_word_th") or "").strip()
                meaning = (meta.get("wrd_meaning_en") or meta.get("wrd_word_en") or "").strip() or None
                english = (meta.get("wrd_word_en") or "").strip() or None
                videos = sorted(
                    f for f in os.listdir(os.path.join(WORDS_DIR, folder))
                    if re.match(r"sign\d+_video_\d+\.mp4$", f)
                )
                for video in videos:
                    k = int(re.match(r"sign(\d+)_", video).group(1))
                    for name in (thai, folder):
                        stem = stems.get(_variant_key(name if k == 0 else f"{name}_sign{k}"))
                        if stem and stem not in info:
                            # 'คอมพิวเตอร์ / สมองกล' -> output the first synonym
                            word = _strip_variant(thai.split("/")[0]) or folder
                            info[stem] = SignInfo(word, meaning, f"{folder}/{video}", english)
                            break
        for stem in stems.values():
            if stem not in info:
                info[stem] = SignInfo(_strip_variant(stem).replace("_", " "))
        _sign_info = info
        return info


def gloss_to_thai(gloss: str) -> str:
    info = sign_info().get(gloss)
    return info.thai if info else _strip_variant(gloss)


# ---------------------------------------------------------------------------
# Features
# ---------------------------------------------------------------------------

def _frame_features(data: np.ndarray, conf: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """data: (T, P, >=2), conf: (T, P) for one person.

    Returns (features (T', D), wrist heights (T', 2), kept frame indices).
    Frames without both shoulders are dropped.
    """
    xy = np.nan_to_num(np.asarray(data, dtype=np.float32)[:, :, :2])
    conf = np.nan_to_num(np.asarray(conf, dtype=np.float32))

    l_sh, r_sh = xy[:, L_SHOULDER], xy[:, R_SHOULDER]
    width = np.linalg.norm(l_sh - r_sh, axis=1)
    keep = (conf[:, L_SHOULDER] > 0) & (conf[:, R_SHOULDER] > 0) & (width > 1e-6)
    idx = np.flatnonzero(keep)
    xy, conf, width = xy[idx], conf[idx], width[idx]
    if len(idx) == 0:
        return np.zeros((0, 0), np.float32), np.zeros((0, 2), np.float32), idx

    centre = (xy[:, L_SHOULDER] + xy[:, R_SHOULDER]) / 2
    scale = width[:, None, None]

    arms = (xy[:, [L_ELBOW, R_ELBOW, L_WRIST, R_WRIST]] - centre[:, None]) / scale
    wrist_y = arms[:, 2:4, 1].copy()  # (T', 2): left, right wrist height below shoulders

    # A lowered hand carries no sign information, and on a close webcam view it
    # is usually out of frame, where MediaPipe only guesses its position. Map
    # every resting hand (and its elbow) to one fixed "resting" value so the
    # guess does not count as a difference. The dictionary signer's resting
    # hands are visible at the waist; without this, close framing dropped
    # top-1 accuracy from ~97% to ~71% on the same videos.
    resting = wrist_y > REST_WRIST_Y
    arms[:, 0:2, 1] = np.minimum(arms[:, 0:2, 1], REST_ELBOW_Y)
    arms[:, 2:4, 1] = np.minimum(arms[:, 2:4, 1], REST_WRIST_Y)
    for k, side in ((0, 1.0), (1, -1.0)):  # person's left is +x in image coordinates
        arms[resting[:, k], k, 0] = side * 0.6
        arms[resting[:, k], 2 + k, 0] = side * 0.3

    hands = []
    for k, hand in enumerate((LEFT_HAND, RIGHT_HAND)):
        pts = xy[:, hand]
        shape = (pts - pts[:, :1]) / scale  # relative to the hand's own wrist
        # Hand detection flickers on webcams: fill missed frames from neighbours.
        shape = _interpolate_missing(shape, conf[:, hand].sum(axis=1) > 0)
        hands.append(np.where(resting[:, k][:, None, None], 0.0, shape))

    feats = np.concatenate(
        [arms.reshape(len(idx), -1)] + [HAND_WEIGHT * h.reshape(len(idx), -1) for h in hands],
        axis=1,
    )
    return feats.astype(np.float32), wrist_y.astype(np.float32), idx


def _interpolate_missing(x: np.ndarray, present: np.ndarray) -> np.ndarray:
    """Linearly fill frames where present is False (zeros if never present)."""
    if present.all():
        return x
    if not present.any():
        return np.zeros_like(x)
    frames = np.arange(len(x))
    known = np.flatnonzero(present)
    flat = x.reshape(len(x), -1)
    filled = np.stack([np.interp(frames, known, flat[known, j]) for j in range(flat.shape[1])], axis=1)
    return filled.reshape(x.shape).astype(x.dtype)


def _mirror(feats: np.ndarray) -> np.ndarray:
    """Swap left/right body sides and flip x (a left-handed signer -> right-handed)."""
    arms = feats[:, :8].reshape(-1, 4, 2)[:, [1, 0, 3, 2]]
    hands = feats[:, 8:].reshape(-1, 2, 21, 2)[:, [1, 0]]
    arms = arms * np.array([-1, 1], np.float32)
    hands = hands * np.array([-1, 1], np.float32)
    return np.concatenate([arms.reshape(len(feats), -1), hands.reshape(len(feats), -1)], axis=1)


def _resample(feats: np.ndarray, length: int = SEQ_LEN) -> np.ndarray:
    src = np.linspace(0, len(feats) - 1, length)
    lo = np.floor(src).astype(int)
    hi = np.minimum(lo + 1, len(feats) - 1)
    frac = (src - lo)[:, None]
    return (feats[lo] * (1 - frac) + feats[hi] * frac).astype(np.float32)


def _active_runs(wrist_y: np.ndarray, fps: float) -> List[Tuple[int, int]]:
    """[start, end) frame ranges where a hand is raised, gaps/noise smoothed."""
    active = (wrist_y < ACTIVE_WRIST_Y).any(axis=1)
    runs, start = [], None
    for i, a in enumerate(np.append(active, False)):
        if a and start is None:
            start = i
        elif not a and start is not None:
            runs.append([start, i])
            start = None

    min_gap, min_len = MIN_GAP_S * fps, MIN_SIGN_S * fps
    merged: List[List[int]] = []
    for run in runs:
        if merged and run[0] - merged[-1][1] < min_gap:
            merged[-1][1] = run[1]
        else:
            merged.append(run)
    return [(s, e) for s, e in merged if e - s >= min_len]


# ---------------------------------------------------------------------------
# Template database
# ---------------------------------------------------------------------------

def _template_files() -> List[str]:
    return sorted(f for f in os.listdir(POSE_DIR) if f.endswith(".pose"))


def _cache_key(files: List[str]) -> str:
    h = hashlib.sha1(FEATURE_VERSION.encode())
    for f in files:
        h.update(f.encode())
        h.update(str(os.path.getsize(os.path.join(POSE_DIR, f))).encode())
    return h.hexdigest()


def _template_from_pose(pose) -> Optional[np.ndarray]:
    feats, wrist_y, _ = _frame_features(pose.body.data[:, 0], pose.body.confidence[:, 0])
    if len(feats) < 2:
        return None
    runs = _active_runs(wrist_y, float(pose.body.fps))
    if runs:  # keep from first raise to last lower (multi-part signs stay whole)
        feats = feats[runs[0][0]:runs[-1][1]]
    return _resample(feats)


def _build_templates() -> Tuple[List[str], np.ndarray]:
    from pose_format import Pose

    files = _template_files()
    key = _cache_key(files)
    if os.path.exists(CACHE_PATH):
        cached = np.load(CACHE_PATH, allow_pickle=False)
        if str(cached["key"]) == key:
            return list(cached["glosses"]), cached["features"]

    glosses, feats = [], []
    for f in files:
        with open(os.path.join(POSE_DIR, f), "rb") as fh:
            template = _template_from_pose(Pose.read(fh.read()))
        if template is not None:
            glosses.append(f[:-len(".pose")])
            feats.append(template)
    features = np.stack(feats)
    np.savez(CACHE_PATH, key=key, glosses=np.array(glosses), features=features)
    return glosses, features


_templates: Optional[Tuple[List[str], np.ndarray]] = None
_templates_lock = threading.Lock()


def _dictionary_templates() -> Tuple[List[str], np.ndarray]:
    """e-TSL template glosses and features, built once (cached in models/)."""
    global _templates
    with _templates_lock:
        if _templates is None:
            _templates = _build_templates()
        return _templates


# ---------------------------------------------------------------------------
# Personal examples ("teach" mode)
# ---------------------------------------------------------------------------
# One e-TSL video per sign cannot cover how differently people sign. Measured
# on another signer (TSL-51, 44 words, all 2,058 signs possible): top-1 was
# 19.5% from the dictionary alone and 93% after teaching one example per word,
# without lowering accuracy on untaught words. Examples are stored as MediaPipe
# landmarks (.pose) + the gloss, so features are recomputed if they change.

_personal: Optional[Tuple[List[str], np.ndarray]] = None
_personal_lock = threading.Lock()


def _personal_files() -> List[Tuple[str, str]]:
    """[(pose path, gloss)] of all stored personal examples."""
    if not os.path.isdir(PERSONAL_DIR):
        return []
    out = []
    for name in sorted(os.listdir(PERSONAL_DIR)):
        if name.endswith(".json"):
            with open(os.path.join(PERSONAL_DIR, name), encoding="utf8") as fh:
                gloss = json.load(fh)["gloss"]
            out.append((os.path.join(PERSONAL_DIR, name[:-5] + ".pose"), gloss))
    return out


def _personal_templates() -> Tuple[List[str], np.ndarray]:
    global _personal
    with _personal_lock:
        if _personal is None:
            from pose_format import Pose

            glosses, feats = [], []
            for path, gloss in _personal_files():
                if gloss not in sign_info() or not os.path.exists(path):
                    continue
                with open(path, "rb") as fh:
                    template = _template_from_pose(Pose.read(fh.read()))
                if template is not None:
                    glosses.append(gloss)
                    feats.append(template)
            _personal = (glosses, np.stack(feats) if feats else np.zeros((0, SEQ_LEN, 0), np.float32))
        return _personal


def personal_counts() -> dict:
    """gloss -> number of stored personal examples."""
    counts: dict = {}
    for _, gloss in _personal_files():
        counts[gloss] = counts.get(gloss, 0) + 1
    return counts


def add_personal_example(video_path: str, gloss: str) -> int:
    """Store one recording of `gloss` as a personal example; returns its count."""
    import uuid

    if gloss not in sign_info():
        raise KeyError(gloss)
    frames, fps = _read_frames(video_path)
    pose = extract_pose(frames, fps)
    if _template_from_pose(pose) is None:
        raise VideoError("ตรวจไม่พบผู้ใช้ในวิดีโอ กรุณาให้เห็นไหล่และมือทั้งสองข้าง")
    feats, wrist_y, _ = _frame_features(pose.body.data[:, 0], pose.body.confidence[:, 0])
    if not _active_runs(wrist_y, fps):
        raise VideoError("ไม่พบท่ามือในวิดีโอ กรุณายกมือขึ้นทำท่าให้อยู่ในกล้อง")
    os.makedirs(PERSONAL_DIR, exist_ok=True)
    name = uuid.uuid4().hex
    with open(os.path.join(PERSONAL_DIR, name + ".pose"), "wb") as fh:
        pose.write(fh)
    with open(os.path.join(PERSONAL_DIR, name + ".json"), "w", encoding="utf8") as fh:
        json.dump({"gloss": gloss}, fh, ensure_ascii=False)
    _invalidate_personal()
    return personal_counts().get(gloss, 0)


def delete_personal_examples(gloss: str) -> int:
    """Remove all personal examples of `gloss`; returns how many were removed."""
    removed = 0
    for path, g in _personal_files():
        if g == gloss:
            for f in (path, path[:-5] + ".json"):
                if os.path.exists(f):
                    os.remove(f)
            removed += 1
    _invalidate_personal()
    return removed


def _invalidate_personal() -> None:
    global _personal
    with _personal_lock:
        _personal = None


def get_templates() -> Tuple[List[str], np.ndarray, np.ndarray]:
    """All templates: (glosses, features, is_personal). Glosses may repeat."""
    d_glosses, d_feats = _dictionary_templates()
    p_glosses, p_feats = _personal_templates()
    if not p_glosses:
        return d_glosses, d_feats, np.zeros(len(d_glosses), bool)
    return (
        d_glosses + p_glosses,
        np.concatenate([d_feats, p_feats]),
        np.r_[np.zeros(len(d_glosses), bool), np.ones(len(p_glosses), bool)],
    )


# ---------------------------------------------------------------------------
# Matching
# ---------------------------------------------------------------------------

def dtw_distances(query: np.ndarray, templates: np.ndarray) -> np.ndarray:
    """Banded DTW distance of one (L, D) query to every (N, L, D) template."""
    n, length, _ = templates.shape
    cost = np.sqrt(np.maximum(
        (templates ** 2).sum(-1)[:, :, None]
        + (query ** 2).sum(-1)[None, None, :]
        - 2 * np.einsum("nid,jd->nij", templates, query),
        0,
    ))
    acc = np.full((n, length + 1, length + 1), np.inf, np.float32)
    acc[:, 0, 0] = 0
    for i in range(1, length + 1):
        for j in range(max(1, i - DTW_BAND), min(length, i + DTW_BAND) + 1):
            best = np.minimum(np.minimum(acc[:, i - 1, j], acc[:, i, j - 1]), acc[:, i - 1, j - 1])
            acc[:, i, j] = cost[:, i - 1, j - 1] + best
    return acc[:, length, length] / (2 * length)


@dataclass
class Candidate:
    gloss: str
    text: str
    score: float      # relative similarity among the top-k (sums to 1)
    distance: float
    personal: bool = False  # best match was one of the user's own examples


@dataclass
class SignSegment:
    start_s: float
    end_s: float
    candidates: List[Candidate]


MAX_RUNS_PER_SIGN = 3  # a sign may itself lower the hands (e.g. two-part signs)


def recognize_features(feats: np.ndarray, wrist_y: np.ndarray, fps: float) -> List[SignSegment]:
    glosses, templates, is_personal = get_templates()
    runs = [r for r in _active_runs(wrist_y, fps) if r[1] - r[0] >= 2]

    # Some signs lower the hands mid-sign, so one rest does not always mean a
    # new sign. Group consecutive active runs into signs, choosing the
    # grouping with the lowest duration-weighted DTW distance (DP over runs).
    dist_cache = {}

    def group_dist(a: int, b: int) -> np.ndarray:  # runs a..b-1 as one sign
        if (a, b) not in dist_cache:
            query = _resample(feats[runs[a][0]:runs[b - 1][1]])
            dist_cache[(a, b)] = np.minimum(dtw_distances(query, templates),
                                            dtw_distances(_mirror(query), templates))
        return dist_cache[(a, b)]

    n = len(runs)
    best = [0.0] + [np.inf] * n
    back = [0] * (n + 1)
    for b in range(1, n + 1):
        for a in range(max(0, b - MAX_RUNS_PER_SIGN), b):
            duration = runs[b - 1][1] - runs[a][0]
            total = best[a] + float(group_dist(a, b).min()) * duration
            if total < best[b]:
                best[b], back[b] = total, a
    groups, b = [], n
    while b > 0:
        groups.append((back[b], b))
        b = back[b]

    segments = []
    for a, b in reversed(groups):
        dist = group_dist(a, b)
        # Best template per gloss (a gloss can have dictionary + personal ones).
        top, seen = [], set()
        for i in np.argsort(dist):
            if glosses[i] not in seen:
                seen.add(glosses[i])
                top.append(i)
                if len(top) == TOP_K:
                    break
        d = dist[top]
        # Softmax over the top-k with a temperature relative to the best match.
        weights = np.exp(-(d - d[0]) / max(0.1 * d[0], 1e-6))
        weights /= weights.sum()
        segments.append(SignSegment(
            start_s=runs[a][0] / fps,
            end_s=runs[b - 1][1] / fps,
            candidates=[
                Candidate(glosses[i], gloss_to_thai(glosses[i]), float(w), float(di), bool(is_personal[i]))
                for i, w, di in zip(top, weights, d)
            ],
        ))
    return segments


# ---------------------------------------------------------------------------
# Video input
# ---------------------------------------------------------------------------

MAX_VIDEO_S = 20     # hard cap (UI limits recordings to 15 s)
TARGET_FPS = 15      # frames sent to MediaPipe per second of video
MAX_WIDTH = 640


class VideoError(ValueError):
    pass


def _read_frames(path: str) -> Tuple[List[np.ndarray], float]:
    """Decode a video, keeping ~TARGET_FPS downscaled RGB frames.

    Frames are picked by their timestamps rather than the container's fps,
    which browser recordings (WebM) often report wrongly. Returns the frames
    and their effective fps.
    """
    import cv2

    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise VideoError("ไม่สามารถเปิดไฟล์วิดีโอได้")
    too_long = VideoError(f"วิดีโอยาวเกิน {MAX_VIDEO_S} วินาที")
    frames, stamps = [], []
    decoded = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            decoded += 1
            stamp = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
            if decoded > 1 and stamp <= 0:  # no timestamps: assume 30 fps
                stamp = (decoded - 1) / 30.0
            if stamp > MAX_VIDEO_S or decoded > MAX_VIDEO_S * 240:
                raise too_long
            if stamps and stamp - stamps[-1] < 0.9 / TARGET_FPS:
                continue
            h, w = frame.shape[:2]
            if w > MAX_WIDTH:
                frame = cv2.resize(frame, (MAX_WIDTH, round(h * MAX_WIDTH / w)))
            frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            stamps.append(stamp)
    finally:
        cap.release()

    if len(frames) < 2:
        raise VideoError("วิดีโอไม่มีเฟรมที่อ่านได้")
    span = stamps[-1] - stamps[0]
    fps = (len(frames) - 1) / span if span > 0 else TARGET_FPS
    return frames, fps


def extract_pose(frames: List[np.ndarray], fps: float):
    from pose_format.utils.holistic import load_holistic

    h, w = frames[0].shape[:2]
    # reuse=False: a fresh tracker per request, so concurrent requests and
    # tracking state never leak between videos.
    return load_holistic(frames, fps=fps, width=w, height=h, progress=False,
                         additional_holistic_config={}, reuse=False)


def recognize_video(path: str) -> Tuple[List[SignSegment], int]:
    """Returns recognized sign segments and the number of frames analysed."""
    frames, fps = _read_frames(path)
    pose = extract_pose(frames, fps)
    feats, wrist_y, _ = _frame_features(pose.body.data[:, 0], pose.body.confidence[:, 0])
    if len(feats) < 2:
        raise VideoError("ตรวจไม่พบผู้ใช้ในวิดีโอ กรุณาให้เห็นไหล่และมือทั้งสองข้าง")
    return recognize_features(feats, wrist_y, fps), len(frames)
