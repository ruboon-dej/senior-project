# To-do — ThSL → Thai recognition

Last updated: 10 Nov 2026. Deadline: about January 2027.
Tick a box (`[x]`) when done. Claude updates this file as work progresses.

## Your tasks

### This week

- [ ] **Download the TSL-ONE-S paper** and save it as `docs/papers/tsl-one-s.pdf`
      (this folder is ignored by git; papers must not be pushed).
      - IEEE Xplore: https://ieeexplore.ieee.org/document/11421897/
      - DOI 10.1109/ACCESS.2026.3670970 (IEEE Access is open access; use your
        library login if it asks).
      - Claude then reads it for the corresponding author's email and the
        data-availability statement.
- [ ] **Send the TSL-ONE-S dataset request email** (draft 1 in
      `docs/dataset-request-emails.md`). Fill in your name, student ID, email,
      advisor; send to the corresponding author from the paper.
- [ ] **Send the Ratchasuda College email** (draft 2 in the same file), or ask
      your advisor who the right contact is.
      Why now: replies take weeks; more signers is the one thing Claude cannot
      produce, and it decides whether the trained model (weeks 6–8) is worth it.

### Before mid-November

- [ ] **Meet your advisor** about the final evaluation. Questions to settle:
  - [ ] Who signs in the final test: you, a Deaf signer, or an interpreter?
  - [ ] Free signing, or a fixed list of sentences?
  - [ ] Is word error rate (WER) an acceptable measure?
  - [ ] Is the 95 % WER baseline fine to report as the starting point?
  - [ ] Fine to use TSL-51 (CC BY-NC-SA 4.0) for training and testing?

### Ongoing

- [ ] **Learn signs** from the dictionary videos, starting with the 44 words
      shared by e-TSL and TSL-51 (list below), so your practice matches the
      test words.
- [ ] **Teach those words** once you sign them confidently: open
      `/translate/thsl-to-thai/teach`, pick a word, record it once or twice.
      Teaching raised accuracy from 19.5 % to 93 % in the TSL-51 experiment.
      Only teach signs you are sure are correct.
- [ ] *(Optional)* Start the thesis **method chapter**: template matching,
      test sets, baseline numbers, dataset citations (`docs/thsl-datasets.md`).

The 44 words shared by TSL-51 and e-TSL:

กลัว, กิน, ขนมปัง, ขอบคุณ, ขอโทษ, ข้าว, คุณ, ฉัน, ชอบ, ชื่อ, ดี, ด้วยกัน,
ตลาด, ถาม, ทำงาน, ทำไม, ที่ไหน, น้อง, บ้าน, พรุ่งนี้, พี่, ภาษามือ, ยาย,
ร้อน, วันนี้, วันหยุด, สบายดี, สวัสดี, หูหนวก, อย่า, อะไร, เช้า, เรียก,
เรียน, เหงา, เหนื่อย, แต่งงาน, แมว, แม่, โกรธ, โรงเรียน, โสด, ไข่, ไป

Note: TSL-51 signs สวัสดี and ขอบคุณ differently from e-TSL. Learn the
e-TSL version (the one shown on the teach page).

## Claude's tasks (for your information)

| Weeks | Work | Status |
|---|---|---|
| 1 | Commit baseline, download TSL-51, sentence test set + baseline | done — WER 95.0 % (test) |
| 2–3 | Sign-linguistics features (location vs face/body, hand shape, movement) | in progress |
| 3–5 | Sentence recognition without pauses (sign spotting) + sign order from the corpus | to do |
| 5–6 | Train the ThSL → Thai sentence model (reverse of your corpus); later you try Qwen / Llama | to do |
| 6–8 | Train the sign-similarity model on TSL-51 interpreter landmarks | to do |
| 8 | Freeze, final numbers, demo | to do |

## Decisions already made (10 Nov 2026)

- Never push to GitHub (especially `main`); local commits on
  `thsl-to-thai-camera` only.
- Downloads allowed up to 10 GB; every download is logged with its citation
  in `docs/thsl-datasets.md`.
- TSL-51 may be used for training; its user-recorded videos stay test-only.
- Training framework: Keras / TensorFlow. Kaggle set skipped.
  Fingerspelling out of scope for now. No paid LLM API.
