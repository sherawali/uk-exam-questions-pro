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

## Current Affairs full sweep (options, keys, explanations)

Scope: all 3,042 records in `v2/subjects/current_affairs.json` (mirrored to `current_affairs_questions.json`). Every stem, all four options, `correctIndex`, the Hindi explanation and the English `question_en` / `options_en` / `explanation_en` sidecars were inspected programmatically and then read in bulk.

### 7. Garbled and truncated options rebuilt (68 records)

Corrupted option strings were replaced with coherent, topically correct distractors:

- Year fragments alone as options (`2018 )`, `2021 )`, `2022 )`, `2006 बीजिंग)`), broken tokens (`-2.0`, `1.0`, `-1`, `998 MW)`, `59 k TPA)`) and half-words (`सि स्टम`, `गा इडेड मि सा इल`, `ट्रॉ फी`, `तैयारि यों`) — the half-words were also fixed in stems and explanations.
- Options that were a prefix/substring of the key (e.g. `-2 A/2B में demand aggregator…` under the SIGHT question) were rewritten so no option is a truncation of another.
- Where the key itself was a malformed fragment the whole option set was rebuilt: Aditya-L1 Lagrange point, NPS Vatsalya, National Science Day, Olympic individual gold, SCO membership, Article 370 (72nd National Film Awards), `Narora`/Rudram-2 DRDO test, ₹5,000 Mukhyamantri Utthan coaching aid, hill allowance, Tehri PSP, irrigation bill, 72nd Film Awards, and the `Jhellum`/`NDB Knowledge Portal` records.
- `0451d8ae` (Bharat Ratna 2024) asked "which former PM from 1991 reforms" but was keyed to "All of the above (5 in 2024)". Key is now **पी.वी. नरसिम्हा राव** with options restricted to the four PMs.
- `855e43b8` (Padma 2026, Uttarakhand) option 1 previously contained an internal "trap" sentence; rewritten as a clean statement about **भगत सिंह कोश्यारी — पद्म भूषण (लोक कार्य)**.
- `9ad1350f` listed **उदय कोटक** among Padma Vibhushan 2026 awardees — he received the Padma Bhushan. Option replaced with **के. टी. थॉमस**; explanation now lists all five Vibhushan awardees.
- `e13ffd73`, `ed5f402d`, `7808d1c6`, `81b068e6`, `ca-uk-2026-1117` and `5f8c4632` had truncated stem fragments as distractors; each now has four complete parallel options.

### 8. Numeric option sets made arithmetically sane (639 sets sorted)

Auto-generated numeric distractors were sorted into ascending order while keeping `correctIndex` on the same string, and contradictory qualifiers were removed (e.g. a distractor `5 (सभी सीटें)` when only 5 seats exist and the key is 5; `6 (सभी सीटें)` for a 5-seat state). Cross-checks confirmed the intended answers, e.g. **103 medals / 7th place** at the 38th National Games, **85 medals (21-27-37), 4th place** at Aichi-Nagoya 2026, **131 Padma awards (5-13-113)**, **39 medals (13-17-9), 4th** at Glasgow 2026 and **Anant Nag** for the 56th Dadasaheb Phalke Award.

### 9. English sidecar repaired (was broken on 200+ records)

Earlier repair passes had blanked `options_en` to `—`. All 3,042 records now have four distinct English options, a `question_en` and an `explanation_en`:

- 58 records got hand-written English option sets mirroring the Hindi options (Padma, BRICS, SCO, quantum mission, UCC, budget tables, GI tags, books/festivals match-ups).
- 44 numeric-answer records simply reuse the Hindi option string, which is already digits (₹/%, years, counts).
- The remainder were auto-mirrored where the option was purely numeric and hand-filled where it was not.
- Duplicate English options (`(variant 1..3)`, repeated `Miss India`, `6 World Cups`, `CNS`, `CBDT`) were removed.

### 10. Stems and explanations de-cluttered

- Removed internal meta markers from stems: `एक जाल प्रश्न (Trap Question):`, `एक गहरा … प्रश्न:`, `(सीधा ट्रैप)`, `(फिर से ट्रैप, बिना meta)` — 8 stems rewritten; three remaining `ट्रैप`/`कैमरा ट्रैप` hits are legitimate subject matter (trap shooting, camera traps).
- Removed source-attribution leakage (`Testbook सूची`, `टेस्टबुक के अनुसार`, `कई साइट्स`) from stems and explanations.
- Re-aligned every `सही उत्तर … है` / "The correct answer is" tail with the actual keyed option (14 records were asserting a different answer than the key, including the Bharat Ratna case above).
- Rewrote two stub explanations (agriculture shot, Olympic symbol) and all explanations whose option set changed, in both Hindi and English.

### 11. Duplicate records merged (5 removed)

Five exact duplicates were deleted from the Current Affairs bank, keeping the richer copy: two Shailesh Matiyani / PM-JANMAN variants, PMGSY allocation, VB-G RAM G funding ratio, Sickle-cell PM-JANMAN. Question count 3,047 → **3,042**.

### 12. Pack and manifests rebuilt

Deleted the five duplicate rows from the pack, re-synced all 3,042 Current Affairs rows (`options_json`, `correct_answer`, `explanation`, `extra_data`, `question_text`), re-gzipped `questions_pack.sqlite.gz`, and regenerated `content_manifest.json` (content_version **60**), `master_config.json`, `v2/bank_manifest.json` and `v2/mocks_index.json`. JSON files are re-saved with the repository's 2-space indentation.

`python3 scripts/audit_question_content.py` now reports **0** structural errors, **0** source-reference artifacts, **0** root/v2 mirror mismatches, **0** master-config count mismatches and **0** SQLite pack mismatches across 31,462 readable records.

### Verification sources used in this pass

- Padma Awards 2026 — PIB / MHA press note (131 awards: 5 Vibhushan, 13 Bhushan, 113 Shri; Bhagat Singh Koshyari, Public Affairs, Uttarakhand): <https://www.pib.gov.in/PressReleasePage.aspx?PRID=2218547>
- 72nd National Film Awards and Dadasaheb Phalke Award — PIB and President of India releases (Article 370 Best Feature Film; Anant Nag Phalke award for 2024, presented 22 Sep 2026): <https://www.pib.gov.in/PressReleasePage.aspx?PRID=2286143>, <https://www.presidentofindia.gov.in/press_releases/president-india-presents-72nd-national-film-awards-confers-dadasaheb-phalke-award>
- Asian Games 2026 final tally — Olympics.com and The Hindu (85 medals: 21-27-37, 4th; China 341, Japan 269, Korea 150): <https://www.olympics.com/en/news/asian-games-2026-medal-tally-india-winners-table-list>
- 38th National Games 2025 — Sportstar final table (Uttarakhand 7th, 24-35-44 = 103): <https://sportstar.thehindu.com/other-sports/national-games-2025-medal-tally-february-13-uttarakhand-gold-silver-bronze-position-ranking-news/article69220652.ece>
- Commonwealth Games 2026 — DD News/Wikipedia (India 4th, 39 medals: 13-17-9): <https://ddnews.gov.in/en/commonwealth-games-2026-india-finish-fourth-with-39-medals-boxing-leads-record-haul/>

## 13. Final pre-merge sweep (content_version 61)

**Result:** bank reduced 3,042 → **3,014** questions; audit `audit_question_content.py` exit 0; pack rows 16,898 = manifest total.

### 13.1 Duplicate removal (28 records)
Collapsed exact and near-exact duplicates (identical stem + identical option set + identical keyed answer), keeping the best-written record of each pair/cluster:

| Kept | Removed |
|---|---|
| `3764e454` (UCF announcement — 3 copies) | `6ced02c0`, `b8808914`, `6e24e1c3` |
| `5bc15427` (health allocation growth 2025-26) | `211edabd` |
| `c2bf5c1f` (agriculture allocation growth 2025-26) | `b83c7ef9` |
| `8c616df2` (CM Aanchal Amrit objective) | `f51d1705` |
| `f328c02c` (Tehri lake development) | `30ea0cf6` |
| `8999465a` (renewable capacity global rank) | `2a134899` |
| `5f2fcc7b` (single-woman subsidy %) | `a7b8c9d0`, `7064711c` |
| `b8c9d0e1` (Teelu Rauteli award 2025-26) | `25ee5846` |
| `c9d0e1f2` (Teelu Rauteli award amount) | `737181ee` |
| `e8dacd6d` (special capital investment 2nd instalment) | `e1f2a3b4` |
| `82b5984e` (Syanachatti relief amount) | `813d282c` |
| `07aac63f` (Nanda Gaura allocation) | `6c1b1567` |
| `1d28873f` (AI Mission allocation) | `51385e9c` |
| `125e6e23` (pothole-free roads) | `1f2092f0` |
| `647ed6be` (Kumbh Mela allocation) | `c20f29cb` |
| `5d9255c1` (VB-G RAM G allocation) | `e1fa0871` |
| `fe9052eb` (Nirbhaya Fund allocation) | `2ce31109` |
| `d41f299d` (IPS Abhinav Kumar promotion) | `f75014bb` |
| `bc50da6e` (Padma 2026 total) | `34848078` |
| `369a77dd` (UCC ST exemption section) | `2687eecf` |
| `19afb18e` (PM-JANMAN PMAY target) | `6f69a88d` |
| `b739500b` (IndiaAI statements) | `28fa6fa3` |
| `ed8cf842` (Homestay/Udyamshala matching) | `cd02365e` |
| `5a055009` (SAWF president) | `ceee1ada` |
| `bf22d246` (melioidosis agent) | `46d45fbc` |

### 13.2 Explanation quality fixes
- **28 leftover internal notes removed** ("rechecked", "sites wrong", "कई साइट्स", "exam trap", "क्लासिक ट्रैप", "Testbook", "(पुनः…)").
- **40 explanations rewritten** in full exam-grade Hindi + English where content was shorthand or internally inconsistent.
- Two factual/coherence repairs:
  - `ca-nat-…-529211cc0046` (Stand-Up India, "कौन-सा कथन सही नहीं"): explanation now correctly justifies the MSME-ministry statement as the **wrong** one (earlier text contradicted its own key).
  - `d2b6c3f2` (ODTP matching): option C and explanation corrected — Chamoli = rajma/carpet, **tea/shalu = Champawat**; earlier version wrongly attributed tea/shalu to Chamoli.
  - `78c1ed23` (health budget): options were ₹1000/2000/3000/4916 cr — rebuilt as ₹2,916/3,916/4,916/5,916 cr with a real explanation.
  - `a62e72d8`: stray "(पुनः…)" removed from the stem.
- 69 instances of the "…है है।" duplicated-verb artifact fixed.
- Legitimate uses left intact: "कैमरा ट्रैप" (camera trap), "ट्रैप शूटिंग" (trap shooting).

### 13.3 Pack rebuild
- 28 rows deleted from `questions_pack.sqlite.gz`, 3,014 rows re-synced (`question_text`, `options_json`, `correct_answer`, `explanation`, `extra_data`); `correct_answer` now stores the **option text** (as the audit expects, not the index).
- content_version 60 → **61**; total_questions 16,926 → **16,898**; sha256/size recomputed after `autopilot_build.py`.
- `v2/bank_manifest.json` 16,694 Qs / 13 subjects, `v2/mocks_index.json` 118 mocks.
- Audit: 0 structural, 0 hygiene, 0 mirror, 0 manifest, 0 pack mismatches.
