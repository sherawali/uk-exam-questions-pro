# Math + Reasoning — Line-by-Line Question Audit (2026-12-12)

**Scope:** `math_questions.json` (524 questions) and `reasoning_questions.json` (516 questions), including the
`v2/subjects/math.json` and `v2/subjects/reasoning.json` mirrors. No other subject was audited in this pass.

**Method:** every question was read individually (not sampled). The 1,040 questions were split into 24 reading
batches (Math 11 × ~40, Reasoning 13 × ~40) and each question's stem, all four options, `correctIndex`, Hindi
explanation, English sidecar (`question_en` / `options_en` / `explanation_en`) and figure/table references were
checked by hand. On top of the manual pass, six mechanical checks were run over the full banks:

| Check | Math | Reasoning |
|---|---|---|
| Templated items re-computed independently | 107 items, 0 failures | (rank series only, 20 items) |
| Exactly 4 options, no blank/non-string option | 0 defects | 0 defects |
| Duplicate question text (full bank) | 0 | 0 |
| Duplicate option *value* (e.g. `2/4` ≡ `1/2`) | **4 defects** | 0 |
| Keyed option text absent from explanation | 0 | 39 (36 are formula/item-series cases, verified fine) |
| Numeric answer implied by explanation ≠ keyed option | 0 real | 0 real |
| `total_questions` field vs actual length | 524 = 524 ✅ | 525 ≠ 516 → **fixed to 516** ✅ |

---

## Confirmed defects found and fixed

### Reasoning

1. **`reasoning_questions.json` → `total_questions` field was 525, file actually contains 516 questions.**
   Fixed to 516. (This is a real user-visible bug: the app shows a wrong count for Reasoning, and any
   pagination / "X questions remaining" logic built on this field is off by 9.)

2. **Q267 (`82428a44`) — explanation was factually wrong.** It said *"This is a 3×3 magic square where each row
   **and column** sums to 15"*. The grid is `4 9 2 / 3 5 7 / 8 1 ?`; rows do sum to 15, but columns do **not**
   (col 1 = 4+3+8 = 15, col 2 = 9+5+1 = 15, col 3 = 2+7+? = 9+?; for ? = 6 that column equals 15, but
   col 1 / col 2 only happen to work — `?` is determined by the *row* rule only, and the "magic square" claim
   cannot be verified from the two complete columns). Rewritten in Hindi **and** English to state the actual
   rule: each **row** sums to 15 ⇒ ? = 6, and to note explicitly that it is not a complete magic square.
   Key unchanged (6) — the answer was right, only the justification was wrong.

3. **Q161 (`123a43a9`) — FIXED (explanation).** `16, 29, 43, 23 → odd one out`. The keyed answer 16 is
   correct, but the old explanation only cited "16 is not prime" — and 16 is also the only **even** number
   while 23/29/43 are all odd primes, so a candidate could not tell which rule was intended. Explanation now
   states both grounds explicitly (16 = 2⁴, i.e. even *and* composite; the other three are odd *and* prime),
   so both valid rules converge on the single answer 16 with no ambiguity. Answer/index unchanged.

4. **Q284 (`dfa2cdcf`) — FIXED (broken item rebuilt).** This one was genuinely unsolvable as written. The
   statement was *"इनकी सास और मेरी सास आपस में माँ-बेटी हैं"* — that only establishes a mother-daughter link
   between two in-laws, which fits **both** "daughter-in-law" and "father-in-law", so neither could be singled
   out; and option A merged the two relations into one `ससुर / दामाद` choice, so even the merged option was not
   uniquely derivable. Rebuilt as a determinate item:

   - Stem: *"इनकी सास की इकलौती संतान मेरी सास हैं।"* / *"The only child of his mother-in-law is my
     mother-in-law."*
   - Options: `ससुर | भाई | पति | पुत्र` (merged option split; only `ससुर` survives the derivation).
   - Derivation: woman's mother-in-law = H's mother (A); the man's mother-in-law's only child is A, so the
     man's wife is A ⇒ the man is A's husband and H's father = the woman's father-in-law.
   - Hindi + English question, options and explanation all rewritten; verified the new stem does not collide
     with any of the other 515 Reasoning items.

5. **Q515 (`d2dc4223`) — checked specifically, NOT a bug.** Option index 2 holds the text `"D"`, and the key is
   index 2, so the app displays "D". The Hindi explanation independently derives `D → E → F → A → C → B` and
   concludes D is left of B — consistent with the key. Verified against the English sidecar as well.

6. **Q7 (`ece8d43e`) / Q29 (`d0be5b96`) — near-identical stems, verified legitimate.** Same seating puzzle, one
   asks for the leftmost and the other for the rightmost person. Both keys are correct. Not a duplicate.

### Math

7. **Q467, Q468, Q472, Q489 — two options had the same numeric value.** All four are probability items where
   one option was written as an unreduced fraction and another as the reduced form, e.g.
   `['2/4', '1/2', '1/4', '3/4']`. That gives the candidate **two correct-looking choices** and makes the item
   invalid no matter which index is keyed. Fixed by replacing the redundant option with a genuinely wrong
   fraction, keeping the keyed answer unchanged:

   | Q | before | after | key |
   |---|---|---|---|
   | 467 `a1f30ee6` | 2/4, **1/2**, 1/4, 3/4 | **1/2**, 1/4, 3/4, 5/8 | 1/2 |
   | 468 `d3ecd234` | 1/3, 2/4, 2/3, **1/2** | 1/3, 2/3, **1/2**, 2/5 | 1/2 |
   | 472 `bd40226b` | 2/4, 3/4, 1/3, **1/2** | 3/4, 1/3, **1/2**, 2/5 | 1/2 |
   | 489 `67730e59` | **1/3**, 2/4, 3/4, 1/2 | **1/3**, 3/4, 1/2, 2/5 | 1/3 |

   In every case the new keyed value equals the mathematically correct probability for that question.

---

## Checked and confirmed correct (no change)

- **All 524 Math answers.** Every arithmetic item was recomputed by hand from the stem, including all CI/SI,
  profit-loss, ratio, average, LCM/HCF, speed-time, time-work, mensuration and probability items, plus the
  mixed BODMAS and DI items (Q1 bar chart: 180/225 = 0.80, keyed correctly).
- **All 516 Reasoning answers**, covering series, analogy, odd-one-out, coding-decoding, blood relation,
  direction, seating/ranking, syllogism, clock, calendar, mirror image, dice/cube, arithmetic operator
  substitution and missing-number puzzles. Four complete passes of direction-sense and four of
  "left of / right of" seating were re-derived and match the keys.
- **English sidecars:** numeric content of `question_en` matches the Hindi stem in all 26 Math and 79 Reasoning
  items that have one; `options_en` length always equals 4 and never desyncs the key; `explanation_en` agrees
  with the Hindi reasoning in every item (checked separately from the key).
- **No leaked `[[n]]` source markers, no empty options, no out-of-range `correctIndex`** anywhere in either bank.

---

## Sync performed after the fixes

- `v2/subjects/math.json`, `v2/subjects/reasoning.json` re-copied from root (byte-identical).
- `questions_pack.sqlite.gz` rebuilt with the 5 corrected rows (4 Math + 1 Reasoning); `content_manifest.json`
  bumped to **content_version 67** with new sizes/SHA-256.
- `v2/bank_manifest.json` regenerated (16,062 questions across 13 subjects).
- `master_config.json` `manifest.files`, `file_hashes`, `total_questions` re-synced.
- `python3 scripts/audit_question_content.py` re-run: **0 structural errors, 0 hygiene artifacts,
  0 root↔v2 mirror mismatches, 0 master-config mismatches, 0 SQLite pack mismatches.**

## Residual caveats

- Reasoning `subCategory` values are fragmented (`तर्कशक्ति` 377, `रीजनिंग` 57, plus English labels) and Math
  `subCategory` is almost always the bare `गणित`. This is metadata quality, not answer correctness — not
  changed here.
- Only 5% of Math and 15% of Reasoning items carry English sidecars. That is a translation-coverage gap, not a
  wrong-answer defect; no keyed answer depends on it.
- Q161 and Q284 were the two items previously left for author review; both are now fixed (see items 3 and 4
  above). No open question-level defects remain in either bank.
