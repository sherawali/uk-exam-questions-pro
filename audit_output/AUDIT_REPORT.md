# UKPSC/UKSSSC Question Bank — Full Audit, Correction & Verification Report

**Generated:** 2026-12-04 (UTC) · **Pass 2 (distractor/attribution fixes):** 2026-12-05 (UTC)
**Auditor:** automated pipeline + web fact-verification (Arena.ai Agent Mode)
**Scope:** 16,824 canonical questions across 14 banks (13 subject banks + high_court_mock_01)

---

## 1. Executive summary

| Metric | Value |
|---|---|
| Total questions audited | **16,824** (113 batches of 150, all completed 113/113) |
| UUIDs | 16,824 unique · 0 missing · 0 duplicated |
| Structural errors (4 options, correctIndex bounds, explanations, `[[n]]` artifacts, options_en parity) | **0** |
| Records changed vs original (repairs + corrections) | **509** (1,053 field-level changes) |
| Records untouched (byte-identical content) | **16,315** |
| Records flagged NEEDS_REVIEW | **59** (0 placeholder-distractor + 59 unresolved-token/residual flags) |
| Placeholder-distractor records | **28 → 0** (all rewritten with real, clearly-wrong distractors) |
| Devanagari corruption tokens fixed | 375 token fixes + 22 char-map rules; 2,426 fix applications |
| Unresolved (flagged, not guessed) tokens | 65 distinct, 97 occurrences |
| Fact-verified corrections applied (with sources) | **37 fields / 22 records** (cumulative, passes 1+2) |
| Distractor rewrites (keyed answer never touched) | **198 fields / 38 records** |
| Web verification log entries | 21 (verification_sources.json) |
| Exact duplicate groups | 24 groups / 52 records (6 had keyed-answer conflicts — **all 6 resolved**, see §3.4) |
| Near-duplicate pairs (Jaccard ≥ 0.82) | 6,394 (top 50 listed; no deletions) |
| Originals overwritten | **None** — all corrections are in the working copy + git history |

**Pipeline integrity:** `scripts/audit_question_content.py` passes with 0 structural errors,
0 mirror mismatches, 0 master_config mismatches, 0 SQLite pack mismatches after the run.
`questions_pack.sqlite.gz` and `content_manifest.json` / `v2/bank_manifest.json` were
regenerated so every consumer (app pack, manifests) is in parity with the corrected JSON.

---

## 2. What was audited

1. **Schema & structural audit** (all 16,824): field-presence census, 4-option enforcement,
   `correctIndex` in-range int, non-empty explanations, `options_en` length parity,
   `[[n]]` source-marker leakage, duplicate/blank options, invalid JSON.
2. **Batched content audit** (`audit_pipeline/pipeline.py`): 113 batches × ~150 questions with a
   master ID list (`master_list.json`), per-batch result files (`results/`), progress file with
   auto-resume (`progress.json`). Every batch completed; nothing skipped, lost or repeated.
3. **Deduplication pass**: exact (normalized-text) and near (char-token Jaccard) detection →
   `audit_output/duplicate_questions.json`.
4. **Content-hygiene sweeps**: placeholder distractors, internal authoring notes, mojibake,
   Devanagari corruption, invisible glyphs (ZWSP/NBSP/ZWNJ/ZWJ/PUA), Cyrillic/Arabic/Bengali/
   Hangul/Thai/Hebrew contamination.
5. **Web fact-verification** of flagged factual anchors (priority: official UKPSC/UKSSSC &
   Uttarakhand govt portals, PIB, PRS, NIST, state repositories; then established press).
   No coaching site is used as sole evidence. Nothing fabricated; unresolvable claims are
   flagged NEEDS_REVIEW instead of guessed.

---

## 3. Corrections applied (working copy; originals untouched)

### 3.1 Devanagari corruption repair (312 records, 643 fields)
History.json indices ~1083–1232 are the epicentre (OCR/encoding damage). A 4-layer repair
engine (`audit_pipeline/repair.py`) was built and verified anchor-by-anchor against English
glosses present in the same records:

- **Layer 0** — 65 tokens whose true reading is NOT confidently known are *protected* from
  every rewrite and flagged (e.g. `शु³ल`, `मणि³कवाचकार`, `ि³वक`): no guessing.
- **Layer 1** — 375 exact token fixes verified in context (e.g. `वकिल्प→विकल्प`,
  `ए³शन→एक्शन` (Kakori Train Action), `हे³टर→हेक्टर` (Hector Munro), `ए³ट→एक्ट` (Rowlatt Act),
  `साल्ट व³स्र→साल्ट वर्क्स` (Dandi), `कोट्र ऑफ डायरे³टस्र→कोर्ट ऑफ डायरेक्टर्स` (1858 Act),
  `Èलेग→प्लेग`, `नৃত্য→नृत্য` (Bengali-script contamination), `реcheck→recheck` (Cyrillic)).
- **Layer 2** — 22 mechanical conjunct rules (`ज़→ज़`, `ड़→ड़`, `ढ़→ढ़`, `फ़→फ़`,
  `Â→त्`, `Æ→न्`, `Ã→थ्`, `º→ज्`, `Å→ध्`, `Á→ण्`, …), each verified against unambiguous
  corpus contexts.
- **Safety nets** — residual-corrupt-char scan and a Devanagari-gated `°`/`³` detector
  (legit uses like `45°`, `35°C`, `ENM³/घंटा` are never touched). After repair: **0 orphan
  residual characters**; every remaining suspect glyph sits inside a protected unresolved token.
- Invisible glyphs (ZWSP ×292, NBSP ×96, ZWNJ ×12, ZWJ ×1, PUA ×2) removed; bare `rightarrow`
  artifacts → `→` (LaTeX `\rightarrow` preserved).
- **Pass-2 completion** — one field the pass-1 repair had left partially damaged was finished:
  `bddf1cb4…` (history) explanation `उत्पि° → उत्पत्ति` ("नाम की उत्पत्ति").

Full before/after for every field: `audit_output/devanagari_corruption_curated.json` and
`audit_output/correction_log.json`.

### 3.2 Fact-verified content corrections (pass 1 — 29 fields in the correction table; 31 log fields)
Each carries `before`/`after`, reason, source title + direct URL, verification date and
confidence in `audit_output/correction_log.json`:

| Record | Correction | Evidence |
|---|---|---|
| `b4dc1339…` Budget 2025-26 | Explanation wrongly credited CM Dhami → **FM Prem Chand Aggarwal, 20 Feb 2025** (₹1,01,175.33 cr stands) | budget.uk.gov.in |
| `7032b328…` डोला-पालकी | HC judgement **21 Feb 1936** (Allahabad), not 1941; 14 May 1941 = All-Party Conference, Lansdowne | state-history repositories |
| `0be0d5cd…` Land Pooling 2025 | Named the actual **Land Pooling Scheme (Implementation) Rules, 2025**; removed internal note | uk.gov.in |
| `2d801fc8…` BRICS 2026 Gaza | Replaced `recheck` note with verified citations: declaration **paras 30/31/33** (Oct 2025 ceasefire, 1967 borders/East Jerusalem two-state, UNRWA + ICJ provisional measures) | official New Delhi Declaration PDF + TASS |
| `98aed252…` BRICS secondary sanctions | **Para 22** verified verbatim (non-UNSC sanctions contrary to intl. law/UN Charter) | official declaration + TASS |
| `b63556f8…` BRICS declaration size | 45-page, 11-member consensus verified; **140-point figure NOT independently confirmed → confidence medium** | Indian Express/TASS |
| `6b4852a5…` Vatsalya/Ghasiyari/Palayan | Vatsalya ₹3,000/mo→21y and Ghasyari silage ₹2.75/kg (75% subsidy) verified; **Palayan flagged as unverified scheme claim** | wecd.uk.gov.in, Cooperative Dept |
| `78c1ed23…` UK Budget 2026-27 health | **₹4,916 cr (+1% over ₹4,862 cr RE)** verified | PRS Legislative Research |
| `73a1ca40…` Semicon India | **₹76,000 cr**, approved 15 Dec 2021, MeitY/ISM | ism.gov.in + press |
| `d8a58d1b…` MSSY solar | **20–200 kW** (20/25/50/100/200 categories), **250 MW** state target | UREDA msy.uk.gov.in + UERC order |
| `b455b990…` Urban Challenge Fund | **Sept 2026 flows**, ₹1 lakh cr CA, FY2025-26→FY2030-31 (+3y) | PIB Release 2288504 + PIB FAQ |
| `921e4509…` UK UCC wills | **3 registration modes** (form / handwritten-typed upload / ≤3-min video) | SCC Online + The Hindu |
| `9eef61bd…`/`4cd4b157…` National Quantum Mission | IIT-Madras+C-DOT = **Quantum Communication hub**; **152 researchers / 43 institutions / 14 Technical Groups / 17 Project Teams, 17 states+2 UTs** | PIB PRID 2205926 |
| `a839c7be…` HNDL | Standard definition restated; unverifiable `PQC 2029/33` dates **removed** | NIST PQC |
| `e22bc875…` FutureSkills/IndiaAI/Bhashini | Bhashini-22 + IndiaAI ₹10,372 cr/10,000+ GPUs verified; **FutureSkills "10 tech/4 lakh" NOT confirmable → NEEDS_REVIEW note** | PIB/IndiaAI + TOI |

### 3.3 Pass 2 — placeholder distractors rewritten (38 records / 198 fields)
The template placeholder family `वैकल्पिक N: … (योजना A/B/C)` (Hindi) and its English mirror
`(alternative A/B/C)` was found in **38 current_affairs records** (28 with Hindi placeholders,
10 with English-mirror placeholders only). In every record options 1–3 were rewritten with
**real, clearly-wrong distractors** (wrong domain / opposite statement / wrong full-form /
another district's real ODTP product). **The keyed answer (options[0], correctIndex) was never
touched** — verified programmatically before and after the rewrite. After the pass:
**0 placeholder strings remain anywhere in the 16,824-record corpus** (Hindi or English).

The 28 Hindi-placeholder records: `bc6714aa` NDB Knowledge Portal · `22e78644` PM-WANI ·
`da8bae0d` FutureSkills Prime · `66461bb9` UERC FiT/PPA · `8a9ac0ea` MSY Nano · `e0ee41d2`
NQM hubs · `aa0156b6` India-Russia bilaterals · `ba11cf36` PRAGATI · `0bf45ec9` ANRF PMECRG/PAIR ·
`51335562` ODTP Nainital · `35dc8071` NITI agri R&D · `b2487ed1` NAKSHA · `bec7649a` organic
tea estates · `179de378` Sanchar Saathi · `e3631c34` CEIR · `a46dbf40` Mission Karmayogi/iGOT ·
`781f7d36` DDU-Gramin Awas · `b2b53161` Nanda Gaura/Mahalakshmi · `dcb0e87c` CBAM · `7aceaf19`
Land Pooling TPS · `9bf762a8` UNSC reform · `2f230a54` MFN & SDT for LDCs · `11fa4dc6` LEADS 2025 ·
`f8f1428c` Humanity First · `1c95cf86` "अपना घर" trucker app · `0437102d` Waqf clarification ·
`e86b775a` BRICS trade/sanctions · `8fd82d38` Saur Sakhi camps.

The 10 English-mirror records: `39418b2f` Genome India/quantum · `6835a19a` HNDL defence ·
`8e330e40` NQM Triple Helix · `c66749fc` BRICS health hubs · `034ac0e3` BRICS "Left Out" ·
`fc80eb8a` Jal Sakhi/Drone Didi · `ef4e29aa` Guwahati Declaration · `3498259c` BRICS Hormuz
stance · `0f5bc0d1` BRICS energy security · `d156acbb` BRICS DPI agenda.

Note on `51335562` (ODTP Nainital): its distractors are the **real products of other districts**
(Champawat tea+shalu, Almora bal mithai+tweed, Chamoli rajma+carpet) — plausible but wrong for
Nainital; the keyed answer (आड़ू + मोमबत्ती) is preserved.

### 3.3b Pass 2 — source-attribution cleanup & enrichment (6 fields)
- `3ecf85fe…`, `51335562…` (question + question_en), `686836fb…` (explanation + options_en[0]):
  the coaching brand name **"Testbook" removed from question stems/option text** — it is not part
  of the Uttarakhand ODTP scheme. The ODTP facts themselves were verified against the state
  scheme (odtp.uk.gov.in); pairings unchanged.
- `51be0eae…` (डोला-पालकी twin of `7032b328…`): thin explanation enriched with the **verified
  1936 Allahabad HC fact** so both twins now agree; keyed answer unchanged.

### 3.4 Duplicate answer-conflict groups — resolved (documentation only)
The 6 exact-duplicate groups whose twins had differing option text were reviewed one by one;
**no keyed answer was wrong in any group**. Resolutions are recorded in
`duplicate_questions.json → conflict_resolutions`:
- 5 groups: wording/ordering variants of the same correct answer (e.g. "2007" vs "1 January
  2007", "जवाहरलाल नेहरू" vs "पंडित जवाहरलाल नेहरू") → no correction needed; optional dedupe.
- 1 group (`7032b328…`/`51be0eae…`): resolved by the pass-2 explanation enrichment above;
  `7032b328…` recommended as primary. **Nothing was deleted or merged** — the dedupe decision
  remains an app-side choice.

### 3.5 What was deliberately NOT changed
- **No questions added, deleted or re-keyed** beyond the corrections above; keyed answers
  (options[0]/correctIndex) of all 38 distractor-fixed records are byte-identical to the original.
- Legit `°`/`³` uses (degrees, µg/m³, Nm³, chemistry subscripts), Turkish `ı`, European proper
  nouns (é/è/â/ü/ö/ç), math/typography glyphs, emoji — all untouched.
- 65 unresolved corruption tokens (names/places/idioms): flagged, never guessed.
- `ukpsc_real_pyq_papers.json` (14,600 legacy questions, 118 papers) and encrypted
  `pro-mocks/*.enc` (1,300 questions): **not in the canonical 16,824 bank**; out of audit
  scope (documented in `content_manifest.json`/audit script as non-content-audited).

---

## 4. Deliverables (audit_output/)

| File | Contents |
|---|---|
| `audit_summary.json` | Headline counts, per-bank stats, review/dup/verification tallies (cumulative + this-run split) |
| `correction_log.json` | **Every** field change across both passes: ID, subject, file, field, original, corrected, reason, sources, verification date, confidence, audit status (**1,053 entries**: 818 TEXT_REPAIR + 37 FACTUAL_CORRECTION + 198 DISTRACTOR_FIX) |
| `devanagari_corruption_curated.json` | Before/after for all repaired fields + residual analysis |
| `needs_manual_review.json` | **59** records with reasons + required action (0 placeholder; 59 unresolved-token/residual) |
| `duplicate_questions.json` | 24 exact groups (52 records), 6 conflict groups **with resolutions**, 6,394 near pairs, top-50 list |
| `verification_sources.json` | 21 web-verification entries (claim, verdict, confidence, sources w/ URLs, dates) |
| `unresolved_tokens.json` | 65 tokens × occurrences × example IDs |
| `flagged_records.json` | UUID → reasons index |
| `bank_stats.json` | Per-bank repaired/corrected/distractor-fixed counts (pass-2 run) |
| Corrected bank | `v2/subjects/*.json` + root mirrors + `questions_pack.sqlite.gz` + regenerated manifests |

Supporting evidence: `audit_pipeline/` (pipeline.py, repair.py, corrections.py,
apply_corrections.py, finalize_deliverables.py, verification_log.jsonl, master_list.json,
progress.json, 113 batch files, 113 result files, findings/).

---

## 5. Final QC (Phase 8 + pass-2 re-run)

- ✅ Original vs corrected counts: **16,824 = 16,824** (no questions added/removed).
- ✅ Every original UUID present; 0 duplicates; 0 missing; 0 extra.
- ✅ All JSON valid; `scripts/audit_question_content.py`: 0 structural errors, 0 hygiene errors,
  0 mirror mismatches, 0 master_config mismatches, 0 SQLite pack mismatches.
- ✅ Answer indexes valid vs options for all 16,824 records; **0 invalid correctIndex**.
- ✅ Unaffected records byte-identical: **16,315 records untouched** vs original; git diff
  limited to the 509 changed records (mirrors keep their original CRLF formatting; v2 files
  keep LF, no trailing newline — same conventions as originals).
- ✅ Pass-2 delta vs pass-1 committed state: **42 records changed** (28 Hindi-placeholder +
  10 English-mirror + 2 Testbook-attribution + 1 enrichment + 1 repair completion),
  205 field-level log entries; every logged ID maps to a changed record and vice versa.
- ✅ **0 placeholder strings** (`वैकल्पिक`, `योजना A/B/C`, `(alternative A/B/C)`) remain in any
  field of any bank (Hindi or English), verified by full-corpus regex sweep.
- ✅ Every correction in `correction_log.json` is evidence-backed (source title + URL +
  verification date) or is a mechanical repair anchored to an in-record English gloss;
  distractor rewrites are authored clearly-wrong options with the key untouched.
- ✅ Unresolved items reported separately (`needs_manual_review.json`, `unresolved_tokens.json`).
- ✅ Count reconciliation: `content_manifest.json` = 16,824; `v2/bank_manifest.json` /
  `master_config.json.manifest` = 16,684 (13 subject banks only) — internally consistent,
  documented, not an error.

## 6. What remains for a human

1. **65 unresolved tokens / 59 flagged records** — mostly personal/place names in history.json
   ~1083–1232; each needs a source-check before any text is changed.
2. **24 exact-duplicate groups (52 records)** — optional app-side dedupe decision; the 6
   former answer-conflict groups are now resolved (§3.4) with `7032b328…` recommended as
   primary for the डोला-पालकी pair. Nothing was deleted.
3. **ODTP district-product list** — pairings match the state scheme, but official ODOP/ODTP
   lists vary by year; re-check against the current state notification.
4. **FutureSkills claim** in `e22bc875…` — "4 lakh / 10 tech" not independently confirmable.
5. **`da8bae0d…` (FutureSkills Prime distractors)** — the keyed answer is preserved, but the
   underlying "10 tech/4 lakh" figure in the explanation remains unverified (see 4).

**Honest limitation:** this is an automated audit with web verification against reliable
sources; it is not a substitute for subject-expert review of the 59 flagged records. All
verdicts, confidences and sources are recorded so a reviewer can audit the auditor.