# Thai Sign Language (ThSL) datasets — sources and citations

Compiled 10 November 2026 for the ThSL → Thai recognition work. Each entry
records what was **verified first-hand** (from the dataset card, API, or
Crossref/arXiv metadata) and what is only **second-hand** (from other pages).
Re-check licences before using any data in the final thesis.

| # | Dataset | Signers | Vocabulary | Licence | Access | Use for this project |
|---|---|---|---|---|---|---|
| 1 | e-TSL dictionary videos (already in use: `backend/words/`, `backend/e-tsl-pose/`) | 1 per sign (several across the dictionary) | 2,058 videos / 1,921 entries | see the citation already in the proposal | have it | Current templates (one example per sign) |
| 2 | TSL-51 (Hugging Face) | 2 interpreters + 1 researcher (+ web-scraped clips) | 51 signs + null; 76 sentences | CC BY-NC-SA 4.0 | public download | Cross-signer **test set** (44/50 signs overlap e-TSL); extra templates |
| 3 | TSL-ONE-S (IEEE Access 2026) | 29 | 184 glosses, 4,152 videos | not stated publicly | no public link found — contact authors | Best multi-signer word-level set if obtainable |
| 4 | Thai Sign Language Multi Signer Dataset (Kaggle) | multiple (count not stated) | ~10 words + "finish"/"none" (second-hand) | MIT | Kaggle account download, 6.6 GB | Small multi-signer set; check word list first |
| 5 | Thai sign-language digits (ICPRAM 2023) | 21 | digits 1–9 (~63 videos each) | not verified | via paper/authors | Digits only |
| 6 | YouTube-SL-25, Thai subset | 1 channel | continuous, not glossed (~7 h, 106 videos, second-hand) | see paper (YouTube video IDs) | video IDs from the paper | Not word-level; low priority |
| 7 | Thai Sign Language Database, NADT (th-sl.com) | — | ~8,086 words (second-hand) | © NADT; terms forbid bots/data collection | **ask permission** | Dictionary videos, only with written permission |
| 8 | Ratchasuda College, Mahidol University | — | — | — | institutional contact | Same university; already verified the Thai2ThSL rules — best route to record more signers |

## Everything downloaded for this project (cite these)

All files are stored locally under `backend/datasets/` (gitignored, never
committed). Cite every row with the BibTeX entry named in the last column.

| Downloaded | Source URL | Files | Size | Licence | Used for | BibTeX key |
|---|---|---|---|---|---|---|
| 10 Nov 2026 | https://huggingface.co/datasets/Namonpas/thai-sign-language-tsl51 | `metadata/` (all CSVs) | 18 MB | CC BY-NC-SA 4.0 | labels for all TSL-51 files | `viriyaroj2026tsl51` |
| 10 Nov 2026 | same | `videos/user_sign/` (547 single-sign MP4s) | 290 MB | CC BY-NC-SA 4.0 | word-level test (`eval_tsl51.py`) | `viriyaroj2026tsl51` |
| 10 Nov 2026 | same | `videos/user_sentence/` (252 sentence MP4s) | 363 MB | CC BY-NC-SA 4.0 | sentence test (`eval_tsl51_sentences.py`) | `viriyaroj2026tsl51` |
| 10 Nov 2026 | same | `landmarks/expert_primary_02.zip`, `landmarks/expert_primary_03.zip` (2 interpreters, MediaPipe landmarks) | 1.1 GB | CC BY-NC-SA 4.0 | training the sign-similarity model | `viriyaroj2026tsl51` |

Not downloaded on purpose: `landmarks/expert_scraped.zip` (clips scraped from
th-sl.com, the Royal Society and TTRS dictionaries; the dataset card warns
about copyright) and the Kaggle multi-signer set (decision of 10 Nov 2026).

Data already in the repository before this work (e-TSL videos and poses,
the Thai↔ThSL corpus `fair_newmm.csv`) is cited as in the project proposal.

Licence note: CC BY-NC-SA 4.0 requires attribution, non-commercial use only,
and the same licence for anything derived from the data (for example a model
trained on it) if it is shared.

---

## 1. e-TSL dictionary videos (current data)

- Local folder `backend/words/<entry>/` with `metadata.json` (`wrd_word_th`,
  `wrd_word_en`, `wrd_meaning_en`, sign/video ids) and `sign<k>_video_<id>.mp4`.
- Verified in this repository: the 2,058 `.pose` files in `backend/e-tsl-pose/`
  were extracted from exactly these videos (identical frame counts for all
  2,055 matched pairs; 3 poses have no video: `รถแท็กซี่`, `ลม`, `อาจจะ`).
- Cite with the e-TSL reference already used in the proposal.

## 2. TSL-51: Thai Sign Language Dataset

- URL: https://huggingface.co/datasets/Namonpas/thai-sign-language-tsl51
- Verified from the dataset card and Hugging Face API (created 13 Mar 2026):
  - 51 signs + `null_act`, 76 sentence templates (3–6 signs each).
  - Expert (primary) data: 2 Thai Sign Language interpreters, 10–23 clips per
    sign; published as **MediaPipe Holistic landmarks only** (shoulders,
    elbows, wrists, 6 face points, both hands; normalized x/y), plus 31
    augmented variants per clip.
  - Expert (web-scraped): 122 clips from NADT th-sl.com, Royal Society of
    Thailand and TTRS dictionaries (landmarks; the card warns about copyright).
  - User data: 547 isolated-sign videos and 252 sentence videos (MP4 +
    landmarks) recorded by the researcher.
  - Sizes: `videos/user_sign` 290 MB, `videos/user_sentence` 363 MB,
    `landmarks/` 1.9 GB (`expert_primary_02.zip` 765 MB,
    `expert_primary_03.zip` 370 MB, `expert_scraped.zip` 632 MB), `metadata/` 18 MB.
  - Licence: CC BY-NC-SA 4.0 (non-commercial; share-alike for derived data).
  - Context: Master's project of Namonpas Viriyaroj, Faculty of Commerce and
    Accountancy, Chulalongkorn University (academic year 2025), advisor
    Asst. Prof. Puripant Ruchikachorn.
- Overlap with e-TSL (checked here): 44 of its 50 distinct Thai words exist in
  e-TSL. Missing: แฟน, เที่ยว, เกิด, ง่วง, อยู่บ้าน, กรุงเทพ.

```bibtex
@dataset{viriyaroj2026tsl51,
  title  = {{TSL-51}: Thai Sign Language Dataset},
  author = {Viriyaroj, Namonpas},
  year   = {2026},
  publisher = {Hugging Face},
  url    = {https://huggingface.co/datasets/Namonpas/thai-sign-language-tsl51},
  note   = {CC BY-NC-SA 4.0}
}
```

### How TSL-51 is used in this project

- Downloaded files: see "Everything downloaded for this project" above.
- First decision (10 Nov 2026): evaluation only. Updated the same day: the
  expert (interpreter) landmarks may also be used for **training**; the
  user-recorded videos stay the test set, so test signers are never trained
  on. The "teach mode" experiment uses the dataset's
  `calib` clips as simulated personal examples and its `test` clips for
  scoring (`backend/eval_tsl51.py`).
- Results (all 2,058 e-TSL signs possible; 44 shared words; 329 test clips):
  dictionary only 19.5 % top-1 / 35.0 % top-5; with one taught example per
  word 93.0 % / 96.4 %.
- Not every TSL-51 sign is the same variant as e-TSL (visibly different:
  สวัสดี, ขอบคุณ; likely ด้วยกัน). This lowers the dictionary-only score for
  every method alike.

## 3. TSL-ONE-S

- Verified via Crossref: journal article in *IEEE Access*, vol. 14, 2026,
  pp. 37845–37870, DOI 10.1109/ACCESS.2026.3670970. An earlier preprint is on
  SSRN (DOI 10.2139/ssrn.5603879, 2025).
- From the abstract (IEEE Xplore / SSRN listing): 4,152 videos, 184 commonly
  used glosses, 29 signers recorded at nine schools across Thailand;
  signer-independent baselines: I3D 79.69 %, SPOTER 80.83 % top-1.
- Access: no download link or data-availability statement found online.
  Read the paper's data-availability section, then email the corresponding
  author.

```bibtex
@article{chalotonpised2026tslones,
  title   = {{TSL-ONE-S}: A Real-World Thai Sign Language Dataset With Deep Learning Benchmarks},
  author  = {Chalotonpised, Jirapong and Chen, Wen-Hui and Vijitkunsawat, Wuttichai and Lin, Yu-Chen},
  journal = {IEEE Access},
  volume  = {14},
  pages   = {37845--37870},
  year    = {2026},
  doi     = {10.1109/ACCESS.2026.3670970}
}
```

## 4. Thai Sign Language Multi Signer Dataset (Kaggle)

- URL: https://www.kaggle.com/datasets/kornkachornkhumyato/km-research-multi-signer-dataset
- Verified via Kaggle API: title "Thai Sign Language Multi Signer Dataset",
  owner kornkachorn khumyato, licence MIT, 6,584,855,551 bytes, last updated
  4 Jul 2026. No description on the page.
- Second-hand (GitHub data-source tracker): 10 Thai sign words plus
  "finish" and "none" classes, multiple signers. Confirm the word list after
  downloading (requires a Kaggle account).

```bibtex
@misc{khumyato2026multisigner,
  title  = {Thai Sign Language Multi Signer Dataset},
  author = {Khumyato, Kornkachorn},
  year   = {2026},
  howpublished = {Kaggle},
  url    = {https://www.kaggle.com/datasets/kornkachornkhumyato/km-research-multi-signer-dataset},
  note   = {MIT licence}
}
```

## 5. Thai sign-language digit videos

- Verified via Crossref: Vijitkunsawat, Racharak, Nguyen, Nguyen Minh,
  *Proceedings of the 12th International Conference on Pattern Recognition
  Applications and Methods (ICPRAM)*, 2023, pp. 775–782,
  DOI 10.5220/0011643700003411.
- From the paper page: about 63 videos per digit, 21 signers. Digits only.

```bibtex
@inproceedings{vijitkunsawat2023digits,
  title     = {Video-Based Sign Language Digit Recognition for the {Thai} Language: A New Dataset and Method Comparisons},
  author    = {Vijitkunsawat, Wuttichai and Racharak, Teeradaj and Nguyen, Chau and Nguyen Minh, Le},
  booktitle = {Proceedings of the 12th International Conference on Pattern Recognition Applications and Methods (ICPRAM)},
  pages     = {775--782},
  year      = {2023},
  doi       = {10.5220/0011643700003411}
}
```

(Check the fourth author's name format against the paper's PDF; Crossref
lists it as "Nguyen Minh".)

## 6. YouTube-SL-25 (Thai subset)

- Verified via arXiv: Garrett Tanzer and Biao Zhang, arXiv:2407.11144, 2024.
- Second-hand: Thai portion ≈ 106 videos, ≈ 7 hours, one channel; continuous
  signing with captions, not glossed signs.

```bibtex
@misc{tanzer2024youtubesl25,
  title  = {{YouTube-SL-25}: A Large-Scale, Open-Domain Multilingual Sign Language Parallel Corpus},
  author = {Tanzer, Garrett and Zhang, Biao},
  year   = {2024},
  eprint = {2407.11144},
  archivePrefix = {arXiv}
}
```

## 7. Thai Sign Language Database — National Association of the Deaf in Thailand

- URL: https://www.th-sl.com/
- Second-hand: ≈ 8,086 words; terms of use forbid bots and data collection.
  Do not scrape. Ask NADT for written permission if needed.

## 8. Ratchasuda College, Mahidol University

- URL: https://rs.mahidol.ac.th/
- Not a dataset. The proposal states the Thai2ThSL rules were verified by
  the Ratchasuda Institute; as the same university, it is the most practical
  partner for recording additional signers (with consent forms).

## Secondary sources used to locate the above

- GitHub data-source tracker: https://github.com/juleshenry/marionet/issues/162
- TSL-ONE-S on IEEE Xplore: https://ieeexplore.ieee.org/document/11421897/
- TSL-ONE-S preprint on SSRN: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5603879
- Digits paper: https://www.scitepress.org/Papers/2023/116437/116437.pdf
- Project that trained on TSL-51 (reports 42–60 % leave-one-signer-out top-1): https://github.com/lolpopo567/Fang
