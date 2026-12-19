# ThaiSL Translator — Mockup

A Google-Translate-style UI for Thai ↔ Thai Sign Language (ThSL), built as
two independent projects so the frontend and backend can be developed and
deployed separately.

```
thsl-translator/
├── frontend/   Next.js + TypeScript + Tailwind (the UI)
└── backend/    FastAPI (mock translation endpoints, ready to plug in your model)
```

## Why this stack

- **Frontend — Next.js + TypeScript + Tailwind**: works great on desktop
  today, and since it's just React under the hood, making it responsive for
  mobile later is a styling change, not a rewrite.
- **Backend — FastAPI (Python)**: your existing Thai2ThSL pipeline
  (`thai2thsl/app.py` in the model repo) is already Python/TensorFlow, so
  the backend can eventually import that code directly instead of needing a
  translation layer between languages.
- **Separation**: the frontend only knows about two REST endpoints
  (`/api/translate/thai-to-thsl` and `/api/translate/thsl-to-thai`). Nothing
  in the frontend needs to change when the backend swaps from mock data to
  your real model — see the `TODO` comments in
  `backend/routers/translate.py`.

## Running it locally

### Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate   # optional but recommended
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

Visit `http://localhost:8000/docs` for interactive API docs (auto-generated
by FastAPI).

#### Running Backend the first time
Please install e-tsl-pose.tar, convert them to normal folder, and put it in the backend directory.
Additionally, download the model-datasets.tar, convert them, pull out files inside models folder and combine them with the existing files in there, and put the whole datasets folder in the backend directory.

These 2 .tar files are accesible via https://drive.google.com/drive/folders/1Qu6MWlXaRNMoeyAtvIbUBBYnpAR0o-gS

For a person who use 5070 ti please run this
```bash
python -m pip install torch==2.7.1 \
  --index-url https://download.pytorch.org/whl/cu128
```

Please train the model first by running
```bash
python train_mt5.py
```

### Frontend

```bash
cd frontend
cp .env.local.example .env.local
npm install
npm run dev
```

#### When running Frontend for the first time
Please check whther nvm is installed yet. via
```bash
command -v nvm
```
See if there is anything returned or not.

If nothing is installed, run
```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
```

Then
```bash
source ~/.zshrc
```

Visit `http://localhost:3000`.

## What's mocked right now

- `POST /api/translate/thai-to-thsl` — splits the input text into words as
  fake "glosses" and always returns the same sample video URL.
- The microphone button on the Thai→ThSL page is a visual placeholder (not
  wired to the Web Speech API yet).

## ThSL → Thai (camera / video recognition)

`POST /api/translate/thsl-to-thai` (multipart field `video`, WebM/MP4/MOV,
max 20 s) is implemented in `backend/thsl2thai.py`:

1. The video is sampled at ~15 fps and run through MediaPipe Holistic
   (`pose_format.utils.holistic.load_holistic`) — the same extractor used to
   build `backend/e-tsl-pose/`.
2. Arm and hand landmarks are normalized by shoulder position/width; missed
   hand detections are interpolated and lowered (resting) hands are mapped to
   a fixed value, so close webcam framing does not hurt matching.
3. The video is split into signs wherever both hands drop to rest; each sign
   is matched against all 2,058 dictionary poses with DTW (one-shot template
   matching; mirrored matching also covers left-handed signers).
4. The response holds the Thai text, the per-sign top-5 candidates with
   relative scores, English meanings, links to the dictionary video, and
   warnings for low-confidence signs.

The first request builds a template cache at
`backend/models/thsl_templates.npz` (a few seconds; rebuilt automatically when
the pose files or feature version change). Signers should keep shoulders and
both hands in view and lower their hands briefly between signs. Thai output is
the recognized words in signing order (no ThSL→Thai grammar reordering yet).

**Local data (gitignored, copy from the team drive):**

- `backend/words/` — e-TSL source videos + `metadata.json` per word. Used for
  Thai/English names and the "dictionary reference" video (`/reference/...`).
  Optional: recognition works without it.
- `backend/test_clips/` — created by "Save as test clip" on the ThSL→Thai page.

**Live skeleton overlay:** the camera view draws MediaPipe's face, body, arm,
hand and finger landmarks in real time (in the browser, `@mediapipe/tasks-vision`).
Its runtime and model are self-hosted — run once after `npm install`:

```bash
cd frontend
npm run setup:mediapipe   # -> public/mediapipe/ (wasm + holistic_landmarker.task)
```

**Measuring accuracy on real signing:** record on the ThSL→Thai page, type the
words you actually signed under "Save as test clip", then:

```bash
cd backend && python eval_thsl_clips.py   # sign count, exact match, top-1/top-5, WER
```

**Teach mode (personal examples):** `/translate/thsl-to-thai/teach` lets a
signer record their own example of any dictionary sign. Examples are stored as
landmarks in `backend/personal_signs/` (gitignored) and matched alongside the
e-TSL templates.

**Measured accuracy** (all 2,058 signs possible):

| Test | Top-1 | Top-5 |
|---|---|---|
| e-TSL videos, webcam-style crops (same signers as the dictionary) | 93–97% | 96–99% |
| Another signer, TSL-51 test split, dictionary only | 19.5% | 35.0% |
| Same, after teaching 1 example per word | 93.0% | 96.4% |

Teaching half of the words leaves the untaught half unchanged (17.3% top-1).
Reproduce the TSL-51 rows with `cd backend && python eval_tsl51.py` (needs
`backend/datasets/tsl51/`, see `docs/thsl-datasets.md`).

## What to build next

1. Replace the mock logic in `backend/routers/translate.py` with real calls
   into your Thai2ThSL / ThSL2Thai pipelines.
2. Decide how generated videos are served (e.g. save to disk / object
   storage and return a URL, or stream bytes directly).
3. Wire up the microphone button (Web Speech API) on the frontend.
4. If you want the "select desired gloss/symbol" disambiguation step from
   your sketch (for ambiguous words), that would slot in as a step between
   submitting text and playing the video — happy to help design that when
   you're ready.
5. Add authentication / rate limiting before deploying publicly.

# Installing LLM
```bash
curl -LsSf https://llama.app/install.sh | sh
```