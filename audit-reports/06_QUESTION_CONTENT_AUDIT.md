# Question-bank content audit — 2 December 2026

## Scope and honest limits

This audit covered all **29,774 readable question records** in the current checkout:

- **16,684** questions across 13 canonical subject banks (`v2/subjects/*.json`)
- **12,950** questions across 103 readable mock papers in `ukpsc_real_pyq_papers.json`
- **140** questions in the standalone `high_court_mock_01.json`

The root-level subject JSON files are compatibility mirrors of the v2 subject banks. The automated audit checks that these copies remain in sync.

There are also **9 encrypted Pro mock files containing 1,300 questions** according to `pro_mocks_manifest.json`. Their question text and answers are not present in readable form in this repository, so they could not be checked in this pass. The report does **not** claim that every factual statement in the readable banks has been independently source-verified. The repeatable checks cover schema, answer-index bounds, explanation presence, English-option count, mirror parity, and known citation-marker leakage. Human/source verification was applied to the concrete factual findings below.

## Results

| Check / finding | Result |
| --- | ---: |
| Readable question records structurally scanned | 29,774 |
| Invalid/missing question, options, answer index, or explanation | 0 |
| English option-count mismatches | 0 |
| Root/v2 subject mirror mismatches | 0 |
| Subject JSON vs SQLite pack question/option/key/explanation mismatches | 0 |
| Pack SHA/size/row-count metadata mismatches | 0 |
| Stale subject counts in `master_config.json` remaining | 0 (3 corrected) |
| Confirmed wrong factual answer/explanation records corrected | 9 |
| Questions with leaked `[[n]]` citation artifacts cleaned | 24 |
| Citation markers removed from Hindi/English text | 50 |
| Other translation/wording defects corrected | 2 |
| Encrypted mock questions not content-audited | 1,300 |

Some categories overlap: for example, one corrected current-affairs answer also had an inline citation artifact.

The corrected question records were propagated to `questions_pack.sqlite.gz`; after reconciling with the latest `main` content, all **16,684 subject-bank rows** were synchronized to their JSON question, option, answer-key, and explanation fields. `content_manifest.json` is now at content version **51** with a refreshed compressed-pack checksum. Three stale subject counts in `master_config.json` (Current Affairs, Reasoning, and Science) were aligned with the actual banks.

## Corrections made

### 1. Uttarakhand — 38th National Games tally (5 question records)

The previous bank variously claimed 69 medals/15 gold, 85 medals, and 102 medals with 43 bronze. These conflicted with the published final tally. The five affected records were corrected to **103 total medals: 24 gold, 35 silver, 44 bronze**, and the question whose old options omitted the right total now includes 103 as the keyed answer.

Verification: Olympics.com, [National Games 2025 medal tally](https://www.olympics.com/en/news/national-games-2025-medal-tally-table).

### 2. Aichi–Nagoya 2026 Asian Games (3 question records)

- Corrected the schedule explanation from **43 sports / 469 medal events** to **41 sports / 461 medal events**.
- Corrected China's final tally from **143 gold / 256 total** to **169 gold / 341 total** in both India-medal-count explanations.

Verification: Olympics.com, [competition schedule](https://www.olympics.com/en/news/asian-games-2026-competition-schedule-released) and [final medal table](https://www.olympics.com/en/news/asian-games-2026-medal-tally-india-winners-table-list).

### 3. Mission Amrit Sarovar (1 question record)

The question incorrectly stated a target of 75 water structures **per block** and attributed that claim to the Union Budget 2024–25. It now asks about Mission Amrit Sarovar and states the published target accurately: construct or rejuvenate at least **75 water bodies in every district**. The explanation no longer attributes it to that budget.

Verification: Press Information Bureau, [Mission Amrit Sarovar](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2122478&reg=3&lang=2).

### 4. `hindx-0019` — 'अपराजित' में उपसर्ग (issue #228, 1 question record)

The question `'अपराजित' शब्द में कौन-सा उपसर्ग है?` was keyed to **`अप`** with the explanation *"अप + जित = अपराजित"*. That segmentation is wrong — `अप + जित` gives **अपजित**, not अपराजित. The correct break-up is **अ + पराजित**, where **`अ`** is the निषेधवाचक (negative) उपसर्ग and **पराजित** is the root word ("जो पराजित न हुआ हो / अजेय").

- Correct answer changed to **`अ`** (`correctIndex` 3 → 1); options and UUID unchanged.
- Hindi and English explanations rewritten with the correct break-up and with a note that `अपि`/`परा`/`अप` do not form this word.
- Fixed in `v2/mocks/uksssc_graduate_level/uksssc_graduate_level_mock_09.json` and propagated to the legacy bridge `ukpsc_real_pyq_papers.json` (`version` 4.4.4 → 4.4.5).

Reference: Monier-Williams/Sanskrit dictionaries derive अपराजित as **अ-पराजित** ("unconquered"); Hindi grammar lists `अ` (निषेध/अभाव) with examples such as अमर, अटल, **अपराजित** — see the [Hindi उपसर्ग examples list](https://www.hindicbse.com/p/upsarg.html).

### 5. SQLite pack rebuilt (content_version 54 → 55)

`questions_pack.sqlite.gz` still carried **108 obsolete rows** (104 template-cloned and 4 duplicate `uttarakhand_gk` records) that commit `276401a` had already removed from `uttarakhand_questions.json`; a later in-place pack sync rewrote matching rows without dropping them, so `master_config.json` (6,816) and the audit disagreed with the banks (6,708). The obsolete rows were deleted, the pack re-gzipped, and `content_manifest.json`, `master_config.json` (manifest count, top-level total, subject-bank badge), `v2/bank_manifest.json` and `v2/mocks_index.json` regenerated. `python3 scripts/audit_question_content.py` now passes with **0** structural errors, **0** source-reference artifacts, **0** root/v2 mirror mismatches, **0** master-config count mismatches and **0** SQLite pack mismatches across **31,316** readable records.

### 6. Translation and explanation hygiene

- Replaced the malformed geothermal-energy option “जल-भोजन / water-feeding” with **heating and cooling**, and made the option/explanation include water purification and community development consistently.
- Corrected the English translation of the Hindi distractor “मंगल” from “Fortunate” to **Mars**.
- Removed 50 leaked inline `[[n]]` source-reference tokens from 24 questions' Hindi/English explanations. These were internal reference artifacts, not usable citations.

## Repeatable checks

Run:

```sh
python scripts/audit_question_content.py
```

The script currently passes with zero structural errors, zero leaked source-reference markers, and zero root/v2 mirror mismatches. It is a regression check for data integrity and known hygiene defects—not a substitute for checking each claim against authoritative sources.
