# Thai Sign Language Translation System
## Project master brief, technical memory, and future-LLM handoff

**Status snapshot:** 8 November 2026  
**Academic context:** B.Sc. (Information and Communication Technology), Faculty of Information and Communication Technology, Mahidol University, 2026 capstone project  
**Project title in the proposal:** *Sign Language Translation System* (ระบบแปลภาษามือ)

> **Important status note.** This document combines (1) the uploaded 42-page proposal, (2) the available repository archive whose files are dated 3 November 2026, (3) the nine-page Draw.io diagram source uploaded on 7 November 2026, (4) the 13 exported image filenames listed by the student on 8 November 2026, and (5) project details reported in conversations through 8 November 2026. The repository archive is not the latest `Boon` branch checkout. Where the archive, proposal, and later project-state notes differ, the discrepancy is called out instead of silently choosing one. Check the live repository before making code changes or treating an old implementation detail as current.

---

# Part A — Professor-facing project explanation

## 1. Project overview

This capstone project investigates and develops an application for translation between Thai and Thai Sign Language (ThSL). Its central technical focus is the Thai-text-to-ThSL direction: Thai text is processed and converted into a sequence of ThSL glosses, the glosses are matched with available sign-pose resources, and the resulting pose sequence is presented as a signing animation. The project compares multiple approaches for generating the gloss sequence, with particular attention to translation quality, vocabulary validity, handling of unseen words, repeated glosses, and processing time.

The broader application is designed to support the reverse direction as well. In the proposed ThSL-to-Thai workflow, a user supplies a sign-language video through file upload or camera recording; the system processes the visual input, recognizes the signs, constructs a sign sequence, and converts that sequence into Thai text. This reverse-direction workflow is part of the project's intended scope and system design. However, the current backend endpoint returns mock output rather than performing sign recognition and Thai sentence generation. It must therefore be described as planned or under development, not as a completed translation capability.

The project also aims to create an original, human-designed signing avatar. The intended work includes preparing the artwork, rigging the avatar for signing movement, connecting the avatar to the generated signing motion, and evaluating the presentation with ThSL users. At the current status snapshot, the operational Thai-to-ThSL output is an MP4 skeleton/pose animation. The original avatar artwork/rig/renderer is planned and has not yet been integrated into the running translation pipeline.

The project's three main objectives, as stated in the proposal, are:

1. **Integrated translation application:** develop an application that supports Thai-to-ThSL and ThSL-to-Thai translation.
2. **Translation-approach evaluation:** compare approaches for Thai-to-ThSL translation and identify a suitable approach or combination based on translation performance and processing efficiency.
3. **Signing-avatar development:** create an original human-designed signing avatar, integrate it into the system to represent ThSL output, and evaluate it with ThSL users.

The key distinction throughout the project is between the **target system** and the **functionality currently implemented**. The system diagrams describe the intended overall system, while the implementation status described below is narrower.

## 2. Background and motivation

The project is motivated by communication barriers between Deaf ThSL users and people who do not know ThSL. The proposal discusses the need for tools that can help users access information and communicate in routine situations, while recognizing that automated translation should support rather than replace human interpreters.

Thai and ThSL are different languages; translating Thai text into ThSL is not simply a matter of replacing each Thai word with a sign. ThSL uses manual components such as hand shape, hand orientation, location, and movement, as well as non-manual components such as upper-body posture, head movement, facial expression, and lip movement. Changes in these components can affect meaning. The languages also differ in grammatical ordering. The proposal gives the example of a basic Object–Subject–Verb order in ThSL where spoken Thai commonly uses Subject–Verb–Object. Negation and question formation also involve language-specific ordering or non-manual features.

Gloss notation is used as an intermediate representation. A gloss is a written label for a sign, commonly represented by a Thai or English word. It makes the sign sequence accessible to text-processing and machine-translation methods. A gloss sequence is not itself a complete representation of every manual and non-manual feature of a natural sign-language utterance; the downstream pose/animation representation and the limitations of the available sign data remain important.

## 3. Previous work and the project's starting point

The project builds on **Thai2ThSL**, a previous Mahidol University senior project. According to the proposal, Thai2ThSL contains two main stages:

- **Text-to-Gloss:** Thai input is tokenized and translated into a ThSL gloss sequence using a Transformer trained from scratch.
- **Gloss-to-Pose:** the system looks up pose files for individual glosses, combines them, trims and smooths the resulting sequence, and visualizes it as a skeleton-pose video.

The proposal describes the Thai2ThSL parallel corpus as 42,000 Thai–ThSL pairs generated from a categorized vocabulary and 40 Thai-to-ThSL conversion rules, with the rules based on prior work and the ThSL dictionary and verified by the Ratchasuda Institute. The original split contains 33,600 training pairs, 4,200 validation pairs, and 4,200 test pairs. The pose resources were rebuilt from 2,044 videos from the Electronic Thai Sign Language Dictionary (e-TSL), processed with MediaPipe Holistic.

The proposal identifies several limitations of the previous work and the inherited data:

- reliance on hand-written conversion rules and a limited vocabulary;
- difficulty translating words whose meaning or sign choice depends on context;
- repeated glosses or unrelated gloss substitutions in model output;
- missing or inconsistently named pose files, which can prevent a generated gloss from being visualized;
- possible duplicate sentence pairs across data splits, which can inflate evaluation scores;
- sensitivity to Thai tokenization, because Thai text does not consistently mark word boundaries with spaces;
- skeleton output that can make some hand gestures and facial expressions difficult to perceive.

The current project extends that starting point by investigating pretrained neural translation and LLM-based translation alongside the original Transformer approach, rebuilding and improving the data/pose pipeline, creating an integrated front end and back end, and planning an original avatar-based output.

## 4. Main research problem and contribution

The project addresses three connected questions:

1. **How should Thai text be converted into a ThSL gloss sequence?** The answer is not assumed in advance. A Transformer baseline, fine-tuned mT5, a retrieval-augmented LLM, and a hybrid/fallback strategy are considered as alternative configurable approaches.
2. **How can generated glosses be connected reliably to actual sign data?** The system needs vocabulary checks, handling for gloss variants and synonyms, pose lookup, processing of pose sequences, and useful warnings when a word or sign resource is unavailable.
3. **How should the resulting sign sequence be presented and evaluated?** The current output is a skeleton animation. The target work includes an original signing avatar and evaluation of output clarity and user perception. The reverse ThSL-to-Thai direction is also represented in the target application, although its recognition pipeline is not currently implemented.

The intended contribution is therefore not just another gloss model. It is an evaluated Thai-to-ThSL translation pipeline connected to pose resources and an application interface, together with a broader target design for bidirectional translation and avatar-based sign presentation.

## 5. Intended scope

The proposal groups the scope into five areas:

### 5.1 Thai-to-ThSL translation

The application accepts Thai text. It performs input normalization and language-processing steps, generates a ThSL gloss sequence using the selected approach, checks and resolves supported gloss forms, retrieves corresponding sign poses, prepares the signing sequence, and displays the generated output. It should warn users when input words are unknown, glosses are not represented in the pose database, or other unsupported content is encountered.

### 5.2 ThSL-to-Thai translation

The intended interface accepts a sign-language recording through file upload or device-camera recording. The target workflow validates and prepares the video, extracts frames or visual features, recognizes a sequence of signs, maps the recognized signs to Thai-language content, and returns Thai text together with confidence/status information and warnings. The recognition and Thai sentence-generation components are not yet implemented in the current backend; this is target functionality rather than a completed feature.

### 5.3 Translation-approach investigation

Multiple Thai-to-ThSL approaches are compared using consistent data and evaluation procedures. The proposal identifies translation quality, vocabulary validity, repetition behavior, and processing time as important comparison dimensions. It also intends to investigate a suitable recognition/translation approach for ThSL-to-Thai, using appropriate metrics and test data if that direction is implemented within the project scope.

### 5.4 Signing-avatar development

The intended avatar work includes original human-designed artwork, preparation and rigging for signing movement, integration with the signing animation or skeleton system, presentation as the visual form of ThSL output, and evaluation of clarity, comprehensibility, and user perception. The avatar is not currently integrated into the running system.

### 5.5 Application development

The application provides interfaces for both translation directions and integrates the front end with back-end services. It presents translation results or warnings/errors. The current client is built with Next.js, TypeScript, and Tailwind CSS; the backend is built with FastAPI and Python.

## 6. Research methodology and model comparison

### 6.1 Dataset and split

The proposal describes `datasets/deepcut.csv` as the working parallel-corpus file. It contains Thai sentences segmented with the Deepcut tokenizer and corresponding gloss sequences, with `[start]` and `[end]` markers around the gloss sequence. The stated original size is 42,000 pairs. A fixed shuffle seed of 10 produces an 80/10/10 split:

| Split | Number of pairs | Approximate proportion |
|---|---:|---:|
| Training | 33,600 | 80% |
| Validation | 4,200 | 10% |
| Test | 4,200 | 10% |
| **Total** | **42,000** | **100%** |

The proposal explicitly identifies duplicate removal and cross-split leakage control as necessary. Its methodology text marks the implementation and final counts as TODOs. The repository archive dated 3 November contains deduplication-related scripts, but the existence of those scripts alone does not prove that the final comparison used a single deduplicated, leakage-controlled split. The final thesis should report the exact deduplication procedure, counts removed, split seed, and final sizes that were actually used.

Because the corpus is generated from rules and a fixed vocabulary, a random held-out test set may mostly measure how well a model learned the generated patterns. The proposal therefore defines an unseen-word analysis: a test sentence is considered unseen when at least one Thai token does not occur in the training sentences. This analysis is important for interpreting generalization.

### 6.2 Gloss vocabulary and normalization

The project uses a closed gloss vocabulary for checking whether the generated glosses are valid. Gloss strings can include punctuation or sense numbers, for example `แขก(2)`, `หนุ่ม/สาว`, or `จ.ภูเก็ต`. The proposal distinguishes:

- **Strict evaluation:** gloss strings must match exactly.
- **Normalized evaluation:** punctuation characters such as parentheses, periods, and slashes are removed before comparison, so equivalent formatting variants can be treated as the same form.

This distinction matters because the Transformer vectorizer may remove punctuation even when the pose lookup can resolve the normalized output to a corresponding stored filename. The final implementation should use one clearly documented normalization policy for validation, metrics, and pose lookup, while preserving strict scores where useful.

### 6.3 Thai input representation

The proposal compares different representations rather than forcing all model families to use the same tokenizer:

| Approach | Input representation | Tokenization/segmentation |
|---|---|---|
| Transformer baseline | Thai text segmented with Deepcut | Word-level vocabulary learned from training data |
| Fine-tuned mT5 | Thai text with spaces removed | mT5 SentencePiece subwords |
| RAG-LLM | Thai text with spaces removed | LLM tokenizer; retrieval uses character-level TF-IDF |

This design tests whether a word-level Thai tokenizer and a multilingual subword model behave differently, particularly on words absent from training.

### 6.4 Transformer baseline

The baseline follows the Thai2ThSL encoder–decoder Transformer approach, implemented with TensorFlow/Keras and custom encoder, decoder, and positional-embedding components. The proposal describes loading a pretrained checkpoint rather than necessarily retraining it for every comparison. Greedy decoding is used, with a guard against emitting the same gloss twice consecutively because the model can otherwise loop on repeated outputs.

**Version/implementation point to verify:** the proposal text refers to a `thai2thsl-deepcut.hdf5` checkpoint, while the 3 November repository archive's `thai2thsl.py` selects a completed run using metadata files matching `models/fair-<tokenizer>-s*.json`, with `TOKENIZER_ENGINE = "newmm"` in that snapshot. These may reflect different project revisions or experimental runs. The final report must identify the exact model checkpoint, tokenizer, split, vocabulary, and configuration that produced each reported result.

### 6.5 Fine-tuned mT5

The proposed pretrained model is `google/mt5-small`. The proposal describes fine-tuning it on the same Thai–gloss training pairs, using Thai text with spaces removed as the source and gloss sequences without the start/end markers as the target. SentencePiece provides subword tokenization.

The proposal's training configuration is:

| Setting | Proposed value |
|---|---|
| Pretrained checkpoint | `google/mt5-small` |
| Maximum source/target length | 64 tokens |
| Learning rate | `5e-4` |
| Warm-up ratio | 0.05 |
| Weight decay | 0.01 |
| Training batch size | 32 |
| Evaluation batch size | 64 |
| Maximum epochs | 40 |
| Early stopping | Patience 3 on validation loss |
| Checkpoint | Best validation loss; keep last 2 checkpoints |
| Precision | bfloat16 |
| Framework in proposal | PyTorch 2.2.1, Transformers 4.39.3, Hugging Face Seq2SeqTrainer |

The proposed inference procedure uses beam search with five beams and checks the n-best candidates against the closed gloss vocabulary. The first candidate whose glosses are all valid is returned; if none qualifies, the top candidate is returned and flagged as invalid.

At one point in the project history, the expected `models/thai2gloss-mt5` output directory and model weight files were not found. A future run should verify that training has completed and that the checkpoint/tokenizer are actually present before trying to use the mT5 backend. Do not infer that a model was successfully trained simply because `train_mt5.py` exists.

### 6.6 Retrieval-augmented LLM

The LLM approach is retrieval-augmented and, in the described implementation, is not fine-tuned on the corpus. The pipeline is:

1. Remove Deepcut spaces from the input Thai sentence.
2. Compare the sentence with training sentences using character-level TF-IDF with 1–3 character n-grams.
3. Retrieve the 12 most similar training examples.
4. Construct a prompt containing the retrieved Thai–gloss examples, the target sentence, strict output rules, and the allowed gloss vocabulary.
5. Ask a locally hosted LLM to output only the ThSL gloss sequence.
6. Parse the response, remove formatting/reasoning artifacts, and validate every gloss against the vocabulary.
7. Retry once with corrective feedback if invalid glosses are produced; if invalid tokens remain after the allowed retry, discard them or otherwise follow the configured failure policy.

The retrieval pool should contain training examples only to avoid retrieving validation or test answers. The proposal also describes a local llama.cpp server with an OpenAI-compatible API, a temperature of zero, an output limit of 1,024 tokens, and a context window of 39,424 tokens.

**Reported local serving configuration in the project history:** `http://127.0.0.1:9931/v1/chat/completions`, model alias `local-model`, context setting `39424`, and a Qwen GGUF model served by llama.cpp. A model identifier used during setup was `HauhauCS/Qwen3.8-27B-Uncensored-HauhauCS-Aggressive-MTP-GGUF:IQ2_M`. Treat that as a tested/configuration-history detail, not a permanent project requirement; verify the actual server model and quantization before reproducing experiments.

### 6.7 Hybrid/automatic approach

The hybrid strategy runs mT5 first because it is expected to be faster than the local LLM. If no mT5 beam candidate satisfies the gloss-vocabulary constraint, it falls back to the LLM. This is a deterministic vocabulary-validity routing rule.

Its limitation is important: it detects invalid output, not all translation errors. If mT5 returns a valid but semantically incorrect gloss sequence, the hybrid system will not automatically escalate to the LLM. The final evaluation should report the fallback frequency and the latency cost of fallback requests.

### 6.8 Configurable backends

The system should treat model choices as alternatives selected by configuration, not as mandatory consecutive stages. The current backend options discussed in the project are:

- Transformer baseline;
- fine-tuned mT5;
- retrieval-augmented LLM;
- automatic/hybrid routing, currently mT5 followed by LLM fallback when vocabulary validation fails.

The exact number of approaches is not a fixed requirement. Final selection should be based on experimental evidence, processing efficiency, and suitability for the application.

## 7. Pose database and signing-output pipeline

### 7.1 Rebuilding the pose resources

The proposal states that the original Thai2ThSL pose files were unavailable and the pose database was rebuilt using 2,044 e-TSL dictionary videos. MediaPipe Holistic was used to obtain pose information, and pose files were organized around gloss names.

The system must account for mismatches between the name used by a model and the name used by the dictionary resource. The proposal and backend code describe handling for sense-numbered signs, gloss variants, multi-word signs, synonym pairs, and glosses whose matching pose file is not available. Missing poses should be reported rather than silently presented as a complete translation.

### 7.2 Pose processing

The Thai-to-ThSL processing path uses the following general stages:

1. Retrieve a pose file for each available gloss.
2. Reduce MediaPipe Holistic data to the required landmarks.
3. Normalize the pose data.
4. Trim idle frames at the beginning and end of signs using a small classifier.
5. Concatenate the individual poses into one sequence, applying smoothing.
6. Correct wrist positions and scale the resulting motion.
7. Render an MP4 skeleton/pose animation.

The proposal describes the frame-trimming classifier as a small dense neural network with a 120–60–1 structure, using elbow, wrist, and finger coordinates. The code imports pose utilities from `spoken-to-signed-translation` and uses a locally modified trimming implementation.

A prior integration issue was that the imported `trim_pose()` helper's function signature did not match how the project needed to call it (`trim_pose() takes 1 positional arg but 3 were given`). The project addressed this with a local `thsl_trim_pose(...)` implementation/adapter in `modified_trim_pose.py`. A future assistant should inspect this local implementation before trying to revert to the upstream helper.

### 7.3 Video output and warnings

The current implementation produces an MP4 skeleton video, not the final original-avatar animation. The backend saves a generated video under a unique filename and returns a URL with the gloss list and warning metadata. The implementation uses an intermediate render file (reported in the repository snapshot as `quick_test.mp4`) and a lock so that two requests do not overwrite the same intermediate file while rendering. Generated videos are served through a static `/videos` route.

Warnings may cover:

- unknown Thai input words;
- glosses without matching pose files;
- unsupported pronouns or other skipped input;
- names that cannot be finger-spelled because the name is too long or the relevant letter poses are unavailable.

The warnings are part of the system's reliability design: users should be told when content was omitted or could not be visualized.

### 7.4 Pronoun and name handling

The backend contains special handling for Thai pronouns and personal names. The intended reason is that some pronouns have no direct corresponding sign in the inherited vocabulary, and the Thai word `ผม` can refer either to a first-person pronoun or to hair depending on context.

The 3 November repository snapshot includes logic that:

- maps `ดิฉัน` and `ข้าพเจ้า` to `ฉัน`;
- maps `ผม` to `ฉัน` when it is used as a first-person pronoun, while retaining it in hair-related contexts;
- maps `เรา` to `พวกเรา`;
- drops certain unsupported pronouns in the current code path and reports them where supported;
- detects possible Thai personal names using PyThaiNLP's name resources;
- attempts to finger-spell eligible names using Thai consonant poses, with a maximum length limit in the inspected code snapshot;
- skips or warns about names that cannot be represented with the available letter poses.

The exact supported pronoun/name policy should be checked against the current `Boon` branch before documenting it as final behavior, because this is implementation logic rather than a fixed linguistic specification.

## 8. Application architecture and API

### 8.1 Front end

The client is built with Next.js, React, TypeScript, and Tailwind CSS. Its layout follows a translator-style interface with an input area and an output area. The user can choose a translation direction and interact with the relevant page.

The Thai-to-ThSL page accepts Thai text and displays the gloss sequence, generated video, and warnings/errors. The proposal describes a 600 ms pause after typing before the request is sent. The PDF attachment and microphone controls are prototypes/placeholders rather than end-to-end implemented input pipelines. The character-selection page exists in the interface but is currently a placeholder and is not connected to a functioning avatar renderer.

The ThSL-to-Thai page includes a video upload/preview flow and camera recording components. The frontend can prepare or submit media, but the current backend's translation response is mock data; the existence of the upload/camera UI does not mean that sign recognition is implemented.

### 8.2 Back end

The server is built with FastAPI and Python. The main responsibilities are request routing, Thai input preprocessing, selecting a gloss backend, accessing sign-pose resources, processing pose sequences, rendering videos, managing output files, and returning structured responses.

The API routes in the project are:

| Endpoint | Input | Current behavior |
|---|---|---|
| `GET /api/health` | No body | Health/status response |
| `POST /api/translate/thai-to-thsl` | JSON body containing `text` | Integrated Thai-to-ThSL path: normalization, gloss generation, pose lookup/processing, MP4 output, glosses and warnings |
| `POST /api/translate/thsl-to-thai` | Multipart video upload, field `video` | Endpoint/interface exists, but currently returns a fixed mock Thai sentence and a placeholder confidence value; no real sign recognition or sentence generation |
| `/videos/<filename>` | Static file request | Serves generated MP4 output from the backend output directory |

The front end communicates with the back end through a configurable API base URL, normally pointing to the local FastAPI server during development.

### 8.3 Separation of services

The architecture separates the client interface from the API and model/resource layers. This allows the translation model to be changed without redesigning the user interface, provided the API contract remains stable. The target architecture also identifies an optional local or hosted model-inference runtime for the LLM path, sign-recognition resources for the reverse direction, avatar artwork/rig assets, temporary input media, and generated signing output files.

The architecture diagram groups the system into four layers:

1. **Client / Presentation Layer:** user-facing interface and results.
2. **Application / Service Layer:** API, request routing, translation orchestration, output handling.
3. **Model and Resource Layer:** gloss models, vocabulary, pose database, trimming classifier, optional LLM client, planned sign-recognition model, planned avatar assets.
4. **Offline Research and Evaluation Workflow:** datasets, training/validation/test splits, comparison experiments, error analysis, and model selection.

## 9. Evaluation plan

### 9.1 Test sets

The proposal describes three forms of evaluation data:

- **Held-out test set:** 4,200 pairs before deduplication, used for the main quantitative comparison.
- **Seen/unseen analysis:** the held-out set is partitioned according to whether the Thai tokens occur in the training set.
- **Natural-sentence probe set:** 40 hand-written sentences intended to test everyday language outside the generator's templates and cases involving pronouns and ambiguous uses of `ผม`. The proposal treats this set as qualitative rather than as a basis for statistical significance claims.

### 9.2 Automatic metrics

The proposal identifies these metrics:

| Metric | What it measures | Preferred direction |
|---|---|---|
| Exact match | Whether the complete gloss sequence matches the reference; strict and normalized versions | Higher |
| Word Error Rate (WER) | Substitutions, insertions, and deletions relative to reference length | Lower |
| BLEU-4 | Corpus-level n-gram overlap of gloss sequences | Higher |
| chrF | Character n-gram F-score | Higher |
| Bag-of-gloss F1 | Gloss overlap while ignoring order | Higher |
| Order-only error | Whether the glosses are correct but in the wrong order | Lower |
| Invalid-gloss rate | Outputs containing glosses outside the vocabulary | Lower |
| Repeated-gloss rate | Outputs repeating the same gloss consecutively | Lower |
| Latency | Mean and 95th-percentile time for gloss generation, excluding pose rendering | Lower |

The proposal also recommends sentence-level error analysis. The named categories include collapse to unrelated glosses, repeated glosses, wrong sense number, wrong word choice, order-only error, invalid gloss, and segmentation failure versus a genuinely missing word. A visual review tool is described for examining glosses and the associated pose videos.

### 9.3 Logging and reproducibility

The comparison script in the 3 November repository snapshot writes a timestamped run directory under `backend/logs/`, with a run log, configuration metadata, per-sentence CSV results, and summary outputs. It records the selected backends, sample count, random seed, metrics, latencies, and errors. In that script, `--n 0` means the whole test set; a positive `--n` selects a sample. Preserve the complete log directory for every final experiment so that values in the thesis can be traced to individual examples and configurations.

The proposal mentions bootstrap confidence intervals and a paired-bootstrap comparison, but the proposal marks parts of the statistical protocol as TODO. The inspected repository comparison script computes a bootstrap confidence interval for mean WER; do not claim the paired significance test has been completed unless the current branch and experiment logs confirm it.

### 9.4 Preliminary comparison reported in the proposal

The proposal includes a preliminary single-run comparison between a Transformer and mT5 on the 4,200-pair test set. The table below reproduces the proposal's values; these are **preliminary results**, not the final multi-run conclusion.

| Metric | Transformer | mT5 |
|---|---:|---:|
| Normalized exact match | 81.5% | 79.9% |
| Strict exact match | 72.6% | 79.9% |
| Normalized WER (95% CI) | 9.1% [8.4, 9.8] | 6.2% [5.8, 6.6] |
| BLEU-4 (0–100) | 87.5 | 86.9 |
| chrF | 93.8 | 96.2 |
| Bag-of-gloss F1 | 0.922 | 0.939 |
| Invalid-gloss rate | 15.2% | 15.6% |
| WER on sentences containing unseen words | 59.0% | 6.6% |
| WER on sentences containing only seen words | 4.3% | 6.2% |
| Mean / 95th-percentile latency | 0.083 / 0.105 s | 0.934 / 1.388 s |

The proposal reports that 366 of 4,200 test sentences (8.7%) contain at least one unseen Thai word. In this preliminary run, the Transformer is much faster and performs better on seen-word sentences, while mT5 handles unseen words substantially better. The result illustrates a speed-versus-coverage trade-off and motivates comparing multiple methods.

The result needs cautious interpretation for three reasons already noted in the proposal: the corpus is rule-generated, the test data may share the generator's patterns, and the comparison was a single run. Tokenization, normalization, and BLEU implementations can also affect score comparability with the original Thai2ThSL publication. Final claims should be based on the project's final deduplicated split and reproducible experiments.

## 10. Human evaluation and user study

The proposal argues that automatic metrics alone cannot establish whether Deaf users understand the signing output. It proposes evaluation with ThSL instructors or Deaf signers. Participants would review a fixed set of sentences and rate signing comprehensibility and gloss-order correctness using a 5-point Likert scale, then complete the System Usability Scale (SUS) questionnaire.

The proposal says the skeleton-video output is to be evaluated because previous evaluators had difficulty seeing facial expressions and some hand gestures. It expects a small participant group and recommends reporting the participant count clearly. The proposal still contains TODOs to confirm the participant group, ethics approval, and final study protocol. If the original avatar is completed, its clarity, comprehensibility, and user perception should be evaluated as specified in the objectives/scope.

## 11. Development stack and working environment

### 11.1 Repository and folders

The active project has been reported at:

```text
/opt/senior-project
```

The active development branch reported in conversation is `Boon`. The repository separates:

```text
senior-project/
├── backend/   # FastAPI, Python, translation/pose/evaluation code
└── frontend/  # Next.js, TypeScript, React, Tailwind CSS
```

An earlier code archive named `senior-project-main.zip` was uploaded and inspected. Its files are dated 3 November 2026 and should be treated as a historical snapshot, not as a verified copy of the current `Boon` branch.

### 11.2 Backend environment

The recent development environment is a Conda environment at:

```text
/opt/conda-data/envs/senior
```

with Python 3.11. The backend stack in the proposal and repository includes FastAPI, Uvicorn, Pydantic, TensorFlow/Keras, PyTorch, Hugging Face Transformers, PyThaiNLP, NumPy, pandas, scikit-learn, SentencePiece, ONNX Runtime, MediaPipe, pose-format, vidgear, sacreBLEU, and the `spoken-to-signed-translation` pose utilities.

Versions found in the inspected requirements/proposal snapshot include FastAPI 0.111.0, Uvicorn 0.30.1, TensorFlow 2.15.0.post1, Keras 2.15, NumPy 1.26.4, pandas 2.2.3, PyThaiNLP 5.4.0, ONNX Runtime 1.20.1, pose-format 0.14.1, MediaPipe 0.10.21, vidgear 0.3.3, PyTorch 2.2.1, Transformers 4.39.3, and sacreBLEU 2.5.1. Treat the current `backend/requirements.txt` on branch `Boon` as authoritative when installing; dependency pins have changed during debugging.

A separate earlier model environment exists at `/opt/thsl-env` with Python 3.10.13 for the original Thai2ThSL repository. Do not accidentally run project comparison code in the wrong environment. A prior error occurred because the shell was in `(base)`, where NumPy was unavailable; a later run also exposed a missing `sacrebleu` dependency. After activating the intended environment, check `python --version`, `which python`, and `pip check` before running experiments.

### 11.3 Frontend environment

The frontend uses Next.js, React, TypeScript, and Tailwind CSS. The inspected package snapshot uses Next.js 16.3.5 and React 19.1.0. Next.js 16.3.5 requires Node.js 20.9.0 or newer, while a prior development shell reported Node.js 18.19.1. This version mismatch must be fixed before expecting the frontend to build reliably. The student prefers to keep large development installations away from the small `/home` partition, so the location of nvm and caches has been considered.

### 11.4 Hardware and GPU notes

The student has reported an NVIDIA GeForce RTX 5070 Ti with approximately 12.5 GB of memory on the Ubuntu development machine. The proposal's mT5 training table lists an RTX 3080 Ti, which does not match the later hardware report and should be corrected or explained in the final thesis. TensorFlow in the separate backend environment has previously logged that CUDA drivers were not found and that the GPU would not be used. A GPU being present in the machine does not mean that TensorFlow or PyTorch in every environment is configured to use it. Verify the actual framework/device configuration and log it with experiments.

### 11.5 Local LLM runtime and model storage

The LLM is served locally through llama.cpp's OpenAI-compatible chat-completions interface. The project has used port 9931 and the URL listed above. Model files and caches were intended to be stored under `/opt` rather than `/home` because `/home` has limited free space. The environment variable `LLAMA_CACHE=/opt/llama-models` was set during one setup attempt, but a check at that time showed the target directory was nearly empty; confirm the actual runtime cache/model path rather than assuming this variable relocated all llama.cpp files.

## 12. Known implementation issues and debugging history

The following issues have appeared during development and are useful context for future debugging:

1. **Pose trimming function signature:** the upstream `trim_pose()` call did not match the required arguments. A local `thsl_trim_pose(...)` implementation/adapter was introduced. Inspect it before replacing it.
2. **Pose database paths:** a missing pose file/path was reported under `backend/e-tsl-pose/`. Confirm that the resource archive has been extracted into the expected directory and that the exact gloss filename/variant exists.
3. **Video rendering:** an earlier API request reached the Thai-to-ThSL processing steps but returned HTTP 500 during pose-video rendering. The project later addressed rendering/dependency/path issues; the current status reported in later conversation is that the Thai-to-ThSL pipeline runs through MP4 rendering. Re-test after environment or dependency changes.
4. **Intermediate output serialization:** the renderer uses a shared intermediate file in the inspected code. The lock prevents concurrent requests from overwriting it. Keep the lock or refactor to unique per-request intermediate paths before enabling concurrent rendering.
5. **TensorFlow GPU availability:** logs have shown CPU-only execution because CUDA drivers were not found in that environment. Confirm actual devices rather than relying on the GPU hardware name.
6. **mT5 checkpoint availability:** at one point, `models/thai2gloss-mt5` and model weight files were absent. Train or restore the checkpoint before selecting the mT5 backend.
7. **Wrong Python environment:** running evaluation from `(base)` led to missing NumPy; a separate missing `sacrebleu` error also occurred. Always use the intended environment and run dependency checks.
8. **Node version:** Next.js 16.3.5 needs Node >=20.9.0, but the prior system Node was 18.19.1.
9. **README drift:** the inspected repository archive README still describes both translation endpoints as mocked, but the archived `routers/translate.py` already contains a real Thai-to-ThSL flow and a mocked ThSL-to-Thai endpoint. The README should be updated to reflect the actual branch implementation.
10. **Evaluation reproducibility:** the evaluation script supports logging and per-sentence results. Use the full test set (`--n 0`) for final runs, not just the default sample, and preserve each timestamped log folder.

## 13. Current implementation status

This table is the safest high-level summary as of 8 November 2026, based on the latest project-state notes and the inspected historical source archive.

| Component | Status | Accurate description |
|---|---|---|
| Project repository and frontend/backend integration | Implemented | Next.js frontend and FastAPI backend are separated and connected through REST endpoints. |
| Thai-to-ThSL input and request flow | Implemented | The backend receives Thai text and processes it through the translation pipeline. |
| Thai input normalization | Implemented | Pronoun handling, tokenization, unknown-word checks, and some name handling are present. |
| Gloss-generation options | Implemented/integration in progress | Transformer, mT5, local RAG-LLM, and auto/hybrid selection are supported in the project code/configuration; verify available checkpoints and current branch. |
| Pose lookup and processing | Implemented | Glosses are matched to pose resources; poses are processed and combined. Missing resources can be reported. |
| MP4 skeleton/pose rendering | Implemented | The current Thai-to-ThSL output is an MP4 skeleton animation. |
| Output URLs and warnings | Implemented | The backend returns glosses, a video URL, and warning information. |
| ThSL-to-Thai frontend page | Prototype | The upload/camera interface and request contract exist. |
| ThSL-to-Thai recognition model/pipeline | Not implemented in the current backend | The backend returns mock Thai text and a placeholder confidence value. |
| Microphone / speech input | Prototype | UI control exists, but end-to-end transcription is not implemented. |
| PDF text extraction/input | Prototype | The frontend attachment control exists; actual PDF text extraction/translation is not completed. |
| Character selection | Placeholder | UI exists but is not connected to an operational avatar selection/rendering pipeline. |
| Original signing avatar | Planned | Artwork, rigging, motion binding, and avatar presentation still need implementation/integration. |
| User study with ThSL users | Planned / protocol to confirm | Proposal describes Likert ratings and SUS, but participant count and ethics approval remain to be confirmed. |
| Public/production hosting | Not finalized | Local development is established; hosting, authentication, and rate limiting remain to be specified. |

## 14. System diagrams and report placement

The latest Draw.io source available in the conversation contains nine logical diagrams. The exported JPGs were split into 13 files to improve readability. The listed image filenames and intended groupings are:

### Functional Decomposition — four image parts

1. `High-level FDD (1.0–3.0).jpg`
2. `High-level FDD (4.0–6.0).jpg`
3. `Low-level FDD (1.0–3.0).jpg`
4. `Low-level FDD (4.0–6.0).jpg`

The six top-level functions are application interaction, Thai-to-ThSL translation, ThSL-to-Thai recognition/translation, signing-avatar development/presentation, translation-approach evaluation, and translation/media resource management.

### Data Flow Diagrams — four images

1. `DFD L0.jpg` — context diagram.
2. `DFD L1.jpg` — overall application data flow.
3. `DFD L2 Thai-ThSL.jpg` — detailed Thai-to-ThSL workflow.
4. `DFD L2 ThSL-Thai.jpg` — target ThSL-to-Thai workflow.

The diagrams distinguish current functionality from planned paths, particularly for avatar presentation and the ThSL-to-Thai recognition pipeline.

### Structure Charts — four images

1. `Backend Service Structure.jpg` — backend service organization.
2. `Backend Structure.jpg` — Thai-to-ThSL backend structure, part 1.
3. `Backend Structure - 2.jpg` — Thai-to-ThSL backend structure, part 2.
4. `Frontend Structure.jpg` — frontend organization and interface components.

### System Architecture — one image

1. `System Architecture.jpg` — layered target architecture and offline research/evaluation workflow.

The report placement previously agreed is:

- Keep the existing end-to-end pipeline diagram as Figure 4.1 in Section 4.1 (Research Design and Scope).
- Place the new diagrams together in Section 4.7 (System Design and Deployment), under Functional Decomposition, Data Flow Diagrams, Structure Charts, and System Architecture.
- Replace the old simplified architecture figure with the new, more complete system architecture diagram.
- Use unique LaTeX labels for every figure. Each split image part receives its own caption/figure number.
- Fit each image by both maximum width and maximum height while preserving aspect ratio. The current LaTeX helper used in the working draft is:

```latex
\newcommand{\fitdiagram}[1]{%
    \includegraphics[
        width=\linewidth,
        height=0.68\textheight,
        keepaspectratio
    ]{\detokenize{#1}}%
}
```

The expected directory is `figures/chap4/`. Keep the filenames exactly matched to the exported files. If Unicode dashes in FDD filenames cause a LaTeX path issue, rename them to ASCII hyphens and update the paths.

**Diagram-review caution:** the diagrams are target-system documentation, not evidence that every depicted component is implemented. The latest extracted diagram text marks the reverse recognizer and avatar as planned. If revising the DFDs again, verify that data-store identifiers represent the same stores consistently between parent and child DFD levels.

## 15. Open questions and decisions to resolve

These are the highest-value items to confirm with the project advisor and before final submission.

### Scope and academic claims

1. **Bidirectional scope versus actual implementation:** Chapter 1 objectives/scope include ThSL-to-Thai recognition/translation and evaluation, while Chapter 4.1 currently says the reverse-direction interface is a prototype and that recognition is future work/not evaluated. Decide whether to implement and evaluate the reverse direction or revise the objectives, scope, expected outcomes, and diagrams so they match the feasible deliverable.
2. **Avatar commitment:** the objectives and expected outcomes promise an original avatar and user evaluation, while the running system currently produces skeleton MP4 output. Confirm the avatar work plan, required level of integration, evaluation method, and timeline.
3. **Meaning of “both directions”:** clearly distinguish a UI that exposes both directions from a working bidirectional translation engine.
4. **User-study protocol:** confirm target participant group, number, recruitment, ethics approval, consent, study tasks, Likert items, and SUS administration.
5. **Deployment:** decide whether the final user study will use a locally hosted system, a university-hosted server, or another deployment arrangement. Specify authentication, access control, and rate limiting if exposed beyond local development.

### Data and model experiments

6. **Deduplication and leakage:** execute and document the actual duplicate-removal/cross-split procedure. Report original and final counts for every split. Do not rely only on a TODO statement or the presence of helper scripts.
7. **Baseline checkpoint and tokenizer:** reconcile the proposal's `thai2thsl-deepcut.hdf5` description with the historical source snapshot's `fair-newmm` model-selection metadata. Document the exact run and input representation used for each result.
8. **mT5 artifacts and final training:** verify that the intended checkpoint exists, record the final epoch, best validation loss, training duration, seed, and checkpoint path. The proposal's preliminary result and training setup should not be mistaken for proof that the latest checkpoint is ready.
9. **LLM reproducibility:** record the actual Qwen/model identifier, quantization, server build/version, context configuration, prompt version, retrieval top-k, temperature, and vocabulary source. Use a fixed configuration for final experiments.
10. **Vocabulary consistency:** verify whether the LLM's generation vocabulary is derived from training data only, and whether the evaluation script's invalid-gloss vocabulary is also training-only and normalized consistently. The historical `llm_gloss.py` snapshot builds its generation vocabulary from the training split; the historical comparison script constructs a metric vocabulary using train + validation + test. Confirm or correct this difference in the current branch.
11. **Full evaluation and seeds:** run the entire held-out set, use multiple seeds where applicable, save complete per-sentence logs, and report confidence intervals. Confirm whether paired bootstrap tests have actually been implemented and executed before claiming statistical significance.
12. **Real-sentence probe:** finalize the 40-sentence probe set and describe its limitations; do not mix qualitative probe results with held-out test-set significance claims.
13. **Latency conditions:** record hardware, CPU/GPU selection, batch size, server state, warm-up, and whether timing includes retrieval or model startup. The proposal defines generation latency excluding pose rendering; preserve that definition or explicitly justify a change.

### Software and documentation

14. Update README and environment instructions to match the current branch rather than the old mock-project wording.
15. Confirm the intended Python environment, dependency lock/pins, Node >=20.9.0 for the inspected Next.js version, and whether the GPU is actually used.
16. Verify that `e-tsl-pose/`, model checkpoints, `datasets/`, and output directories are present at the paths expected by the current backend.
17. Complete the proposal's timeline/schedule section.
18. Recheck the bibliography: the proposal itself contains entries that need verification (for example, DOI/venue/page metadata and the government statistics PDF link/format). This handoff does not certify reference accuracy.

## 16. Recommended next steps

A practical order of work is:

1. Freeze the current code revision and environment details (commit hash, branch, Python/Node versions, dependency files, model checkpoint hashes, and data file hashes).
2. Establish one reproducible, deduplicated train/validation/test split and record its counts.
3. Ensure the Transformer, mT5, RAG-LLM, and hybrid systems all use the same test sentences and documented vocabulary/normalization rules.
4. Run full and repeatable evaluations with saved logs; perform error analysis on the same output files.
5. Resolve missing/variant pose resources and test the end-to-end Thai-to-ThSL route on a fixed set of real sentences.
6. Confirm with the advisor which deliverables are mandatory for ThSL-to-Thai recognition and the avatar. Adjust scope or implementation accordingly rather than leaving a mismatch in the thesis.
7. Complete the avatar and/or reverse-direction pipeline only to the agreed project scope, then conduct the user evaluation with appropriate approvals.
8. Update the frontend, README, deployment description, methodology, diagrams, and final results so they describe the same system version.

---

# Part B — Technical handoff for a future LLM

## 17. How a future assistant should work on this project

Use this section as context when handing the project to another model or starting a new ChatGPT conversation.

### Project facts that should be preserved

- The repository is `/opt/senior-project`, and the active branch reported by the student is `Boon`.
- The project is a Thai Sign Language translation capstone, not a generic sign-language demo.
- Thai-to-ThSL is the implemented direction: text normalization/preprocessing, configurable gloss generation, gloss/pose lookup, pose processing, MP4 skeleton rendering, and warnings.
- ThSL-to-Thai is currently a mock endpoint. Do not describe it as implemented recognition.
- Original avatar artwork/rig and avatar-based output are planned, not currently integrated.
- Model choices are alternatives/configurable paths. Do not impose a fixed number of models or require every model to be used sequentially.
- Do not promise support for every Thai word, every sign, all natural language, real-time translation under all conditions, full non-manual expression capture, production cloud hosting, or mobile support unless those are independently demonstrated and explicitly added to scope.
- The current MP4 output is a skeleton/pose animation. Do not call it the finished avatar output.
- Preserve existing API contracts and interfaces unless the student specifically asks to redesign them.
- When debugging, inspect the current branch first. The `senior-project-main.zip` archive examined in this work is dated 3 November and is not guaranteed to match the latest branch.

### Working commands and locations

Backend (from the backend directory, after activating the correct environment):

```bash
conda activate /opt/conda-data/envs/senior
cd /opt/senior-project/backend
python -m uvicorn main:app --reload --port 8000
```

Frontend:

```bash
cd /opt/senior-project/frontend
npm install
npm run dev
```

The frontend normally runs at `http://localhost:3000`; the backend normally runs at `http://localhost:8000`. The backend FastAPI docs are normally at `http://localhost:8000/docs`.

Evaluation (from the backend directory, using the intended environment):

```bash
python run_comparison.py --backends transformer mt5 --n 0 --tag full_test
```

The exact accepted backend names and command options must be checked in the current `run_comparison.py` and `gloss_backends.py`. The historical comparison script defaults to a sample of 300; `--n 0` means the full test set. It writes timestamped results under `backend/logs/` in the inspected snapshot.

LLM server configuration reported in project history:

```text
http://127.0.0.1:9931/v1/chat/completions
model alias: local-model
context setting: 39424 tokens
maximum generated tokens in proposal/code snapshot: 1024
retrieval top-k in historical llm_gloss.py: 12
```

The local serving model previously tested was a Qwen GGUF checkpoint. Verify the actual loaded model before reporting results.

### Before changing code

1. Run `git status --short --branch` and `git log -1 --oneline`.
2. Inspect current `README.md`, `backend/requirements.txt`, `backend/gloss_backends.py`, `backend/run_comparison.py`, and the relevant router/model file.
3. Confirm the active interpreter and dependency state (`which python`, `python --version`, `pip check`).
4. Check the model/data/pose files actually exist. Do not infer them from source code alone.
5. Keep model experiment outputs and logs. Do not overwrite evidence required for the thesis.
6. Explain changes in terms of the project's goals and current status; avoid unnecessary refactors or optional changes that make the project harder to finish.

### Avoid these mistakes

- Do not assume a mock UI means a working model exists behind it.
- Do not equate a generated gloss sequence with a validated ThSL translation.
- Do not equate a gloss with a complete sign, including all non-manual information.
- Do not claim a custom avatar is integrated while the system still renders skeleton MP4.
- Do not describe the preliminary single-run Transformer/mT5 table as final or statistically conclusive.
- Do not compare metrics from different tokenization, split, vocabulary, or normalization settings without explaining the difference.
- Do not say the data is deduplicated until the actual split-generation pipeline and resulting counts have been verified.
- Do not edit the proposal to claim a completed reverse translator unless the recognition and sentence-generation implementation is actually present and evaluated.
- Do not assume the `base` Conda environment is the correct one; earlier evaluation attempts failed there due to missing NumPy.

## 18. Suggested short project briefing to give a professor

The following passage is written in a more conversational academic style and can be adapted for a meeting or presentation:

> Our capstone project is a Thai Sign Language translation system designed to support communication between Thai-language users and ThSL users. The main technical work currently focuses on translating Thai text into ThSL gloss sequences and presenting the corresponding signs as an animation. We build on the previous Thai2ThSL project, but extend its translation stage by comparing several approaches: the existing Transformer baseline, a fine-tuned multilingual T5 model, a retrieval-augmented local LLM, and a hybrid method that can use the LLM when the mT5 output does not satisfy the gloss-vocabulary constraint.
>
> After generating glosses, the system checks whether the glosses can be matched to sign resources rebuilt from the Electronic Thai Sign Language Dictionary. The matching pose data is normalized, trimmed, concatenated, smoothed, corrected, and rendered as an MP4 skeleton animation. The application is separated into a Next.js frontend and a FastAPI backend. The backend returns the gloss sequence, video URL, and warnings for unsupported words or missing sign resources.
>
> A key research question is which gloss-generation approach offers the best balance between translation quality, coverage of unseen Thai words, vocabulary validity, and processing time. Our preliminary comparison suggests a trade-off: the Transformer is faster and performs well on seen words, while mT5 handles unseen words much better in the preliminary test. However, those results come from a single run on a rule-generated corpus, so we are treating them as preliminary and are working toward reproducible final experiments with careful duplicate and data-leakage control.
>
> The complete system design also includes ThSL-to-Thai translation and an original signing avatar. The current ThSL-to-Thai page supports the input interface, but the backend still returns mock output and does not yet perform sign recognition. Similarly, the current signing output is a skeleton animation; the original avatar artwork, rigging, and motion integration remain planned work. We would like to confirm with the advisor whether both of these are mandatory completed deliverables for the final capstone or whether the project should narrow its evaluated implementation while clearly documenting the remaining parts as future work.
>
> We also plan to evaluate the signing output with ThSL instructors or Deaf signers, using comprehensibility ratings and a usability questionnaire. The participant group, ethics approval, and final protocol still need confirmation. Our immediate priorities are to freeze a reproducible data split, complete and log the model comparisons, resolve pose-resource coverage, and agree on the final scope for the reverse-translation and avatar components.

---

## 19. Source and confidence notes

- The objectives, scope, methodology, preliminary result table, user-study outline, and several TODOs are based on the uploaded proposal `Senior_Project_Proposal (3).pdf` (42 pages, uploaded 7 November 2026).
- Code-level examples were checked against the uploaded `senior-project-main.zip`, whose internal files are dated 3 November 2026. It is a historical snapshot and its README is stale relative to the code it contains and the later project-state notes.
- The Draw.io source `ThaiSL_All_9_Figures_cleaned (1).drawio` contains nine logical diagrams. The 13 JPG export names and split grouping were provided by the student on 8 November 2026; the updated JPG bytes were not available for visual inspection in this session.
- Later development status (the active `Boon` branch, local environment, current endpoint behavior, and debugging outcomes) is included from conversations up to 8 November 2026. It should be checked against the live checkout before technical changes.
- The numerical preliminary comparison is transcribed from the proposal and is not independently reproduced here.
- This document does not independently verify the proposal's bibliography or certify that all cited papers support the exact claims. Reference metadata, URLs, DOIs, and in-text citation mappings should still be checked against the original sources before submission.
