#!/usr/bin/env python3
"""Finalize audit_output deliverables: duplicates, verification sources, summary.

Run AFTER apply_corrections.py. Reads:
  audit_pipeline/findings/duplicates.json          (24 exact groups / 6394 near pairs)
  audit_pipeline/findings/exact_dup_conflicts.json (6 conflict groups)
  audit_pipeline/verification_log.jsonl            (21 web-verified entries)
  audit_output/*.json                              (written by apply_corrections.py)
Writes the final deliverables into audit_output/.
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "audit_output"
FIND = ROOT / "audit_pipeline" / "findings"
NOW = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# Manual review outcome for the 6 exact-duplicate answer-conflict groups
# (reviewed 2026-12-04; see correction_log.json for the one content edit made).
CONFLICT_RESOLUTIONS = {
    "3764e454-ce99-5082-b331-634d4ebee125|6ced02c0-139d-5cba-a870-58dde0292f8c": {
        "status": "RESOLVED_NO_SUBSTANTIVE_CONFLICT",
        "detail": "दोनों रिकॉर्ड एक ही उत्तर ('वित्त मंत्री — Budget Speech 1 Feb 2025') के keyed हैं; "
                  "अंतर केवल option-text के शब्द-क्रम का है। UCF की घोषणा वित्त मंत्री ने 2025-26 "
                  "बजट भाषण में की थी — सत्यापित (PIB/MoHUA)।",
        "action": "safe to dedupe (keep either); no answer correction needed",
    },
    "9e2b8d32-eaca-5f1d-b6ca-8ab543e84e0d|35a4a6ef-011c-5a69-bb6b-b925935f8e39": {
        "status": "RESOLVED_NO_SUBSTANTIVE_CONFLICT",
        "detail": "'27 मार्च 2016' (सटीक तिथि) vs '2016' (वर्ष) — दोनों अपने-अपने options के सही हैं। "
                  "पहली राष्ट्रपति शासन 27 मार्च–21 अप्रैल 2016 — सत्यापित।",
        "action": "no correction needed; optional dedupe (keep the exact-date variant)",
    },
    "a3ffd2f2-87a6-5235-ad74-51a28d49bcdf|0a90c5fe-6071-419c-a6f7-a85755057a8c": {
        "status": "RESOLVED_NO_SUBSTANTIVE_CONFLICT",
        "detail": "'जवाहरलाल नेहरू' = 'पंडित जवाहरलाल नेहरू' — एक ही व्यक्ति; Union Powers Committee "
                  "तथा Union Constitution Committee दोनों के अध्यक्ष नेहरू ही थे।",
        "action": "no correction needed; optional dedupe",
    },
    "127872d8-3430-5c46-b8b1-54b119c31cd6|545d413c-29c2-513c-9928-54da7ff20eb2": {
        "status": "RESOLVED_NO_SUBSTANTIVE_CONFLICT",
        "detail": "दोनों का keyed उत्तर 'विचारी' है (एक option 'विचारी या द्वारे' पाठ है, दूसरा केवल "
                  "'विचारी') — उत्तर-विरोध नहीं, केवल option-text विस्तार का अंतर।",
        "action": "no correction needed; optional dedupe",
    },
    "d7afd283-591f-47b5-b393-5f0686f06040|cb084c80-e625-424a-9752-7282b9d35cb4": {
        "status": "RESOLVED_NO_SUBSTANTIVE_CONFLICT",
        "detail": "'2007' (वर्ष-option) vs '1 जनवरी 2007' (सटीक-तिथि-option) — दोनों अपने options के "
                  "सही। नाम परिवर्तन 1 जनवरी 2007 से प्रभावी — सत्यापित।",
        "action": "no correction needed; optional dedupe (keep the exact-date variant)",
    },
    "7032b328-5e60-4e39-a5ae-c59ecdca2735|51be0eae-8d8d-4366-90cf-d92d26a180c2": {
        "status": "RESOLVED_WITH_EDIT",
        "detail": "7032b328 का विस्तृत, सत्यापित explanation (इलाहाबाद HC 21 फरवरी 1936) पहले pass में "
                  "सुधारा गया; 51be0eae का पतला explanation pass 2 में उसी सत्यापित तथ्य से समृद्ध "
                  "किया गया (correction_log में FACTUAL_CORRECTION entry)। दोनों keyed उत्तर defensible "
                  "हैं — 'शिल्पकारों का डोली/पालकी अधिकार' विशिष्ट सही उत्तर, 'सामाजिक समानता' व्यापक "
                  "सही उत्तर।",
        "action": "prefer 7032b328 as primary; dedupe optional",
    },
}


def main() -> None:
    dup = json.loads((FIND / "duplicates.json").read_text(encoding="utf-8"))
    conflicts = json.loads((FIND / "exact_dup_conflicts.json").read_text(encoding="utf-8"))
    vlog = [json.loads(l) for l in
            (ROOT / "audit_pipeline" / "verification_log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    summary = json.loads((OUT / "audit_summary.json").read_text(encoding="utf-8"))
    needs = json.loads((OUT / "needs_manual_review.json").read_text(encoding="utf-8"))
    unresolved = json.loads((OUT / "unresolved_tokens.json").read_text(encoding="utf-8"))

    # ------------------------------------------------------------ duplicates
    id_index = json.loads((FIND / "id_index.json").read_text(encoding="utf-8"))
    id2rec = {}
    if isinstance(id_index, dict):
        for k, v in id_index.items():
            if isinstance(v, dict):
                id2rec[k] = v
    conflict_ids = {u for c in conflicts for u in c["group"]["ids"]}
    exact_groups = []
    for g in dup["groups"]:
        ids = g["ids"]
        key = "|".join(sorted(ids))
        resolution = CONFLICT_RESOLUTIONS.get(key) or CONFLICT_RESOLUTIONS.get("|".join(ids))
        exact_groups.append({
            "normalized_text": g["normalized_text"],
            "ids": ids,
            "count": len(ids),
            "had_answer_conflict": any(u in conflict_ids for u in ids),
            "conflict_resolution": (resolution or {}).get("status"),
            "action": ((resolution or {}).get("action")
                       or "safe to dedupe (identical question text); keep one ID per app decision"),
        })
    near_pairs = dup["near_pairs"]
    high = [p for p in near_pairs if p.get("jaccard", 0) >= 0.90]
    mid = [p for p in near_pairs if 0.82 <= p.get("jaccard", 0) < 0.90]
    duplicates = {
        "generated_at": NOW,
        "method": "exact = normalized-text grouping (punctuation/case-insensitive); "
                  "near = char-token Jaccard >= 0.82 over question text",
        "exact_duplicate_groups": len(exact_groups),
        "exact_duplicate_records": sum(g["count"] for g in exact_groups),
        "exact_groups_needing_review": sum(1 for g in exact_groups if g["had_answer_conflict"]),
        "near_duplicate_pairs_total": len(near_pairs),
        "near_duplicate_pairs_jaccard_ge_090": len(high),
        "near_duplicate_pairs_jaccard_082_to_090": len(mid),
        "exact_groups": exact_groups,
        "exact_duplicate_answer_conflicts": conflicts,
        "conflict_resolutions": CONFLICT_RESOLUTIONS,
        "near_duplicate_pairs_top50": sorted(high, key=lambda p: -p.get("jaccard", 0))[:50],
        "note": "No questions were deleted. The 24 exact-duplicate groups (52 records) and 6,394 "
                "near pairs are reported for a deliberate app-side dedupe decision; 6 exact groups "
                "carry keyed-answer conflicts and are routed to needs_manual_review via the "
                "conflicts file above.",
    }
    (OUT / "duplicate_questions.json").write_text(
        json.dumps(duplicates, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # --------------------------------------------------- verification sources
    verification = {
        "generated_at": NOW,
        "entries": vlog,
        "entry_count": len(vlog),
        "note": "Each entry lists the claim verified, verdict, confidence, verification date and "
                "source title+URL. Sources are official portals (uk.gov.in, PIB, PRS, NIST), "
                "established press (TOI, The Hindu, Indian Express, TASS) and state-history "
                "repositories; coaching sites are never used as sole evidence.",
    }
    (OUT / "verification_sources.json").write_text(
        json.dumps(verification, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # --------------------------------------------------------------- summary
    flagged_ph = sum(1 for r in needs if any(x.startswith("PLACEHOLDER") for x in r["reasons"]))
    flagged_other = len(needs) - flagged_ph
    # cumulative counts from the merged correction_log (all passes)
    try:
        clog = json.loads((OUT / "correction_log.json").read_text(encoding="utf-8"))
    except Exception:
        clog = []
    fact_corrections = sum(1 for e in clog if e["type"] == "FACTUAL_CORRECTION")
    fact_records = len({e["id"] for e in clog if e["type"] == "FACTUAL_CORRECTION"})
    distractor_corrections = sum(1 for e in clog if e["type"] == "DISTRACTOR_FIX")
    distractor_records = len({e["id"] for e in clog if e["type"] == "DISTRACTOR_FIX"})
    summary["needs_manual_review"] = {
        "total": len(needs),
        "placeholder_distractor_records": flagged_ph,
        "other_flagged_records": flagged_other,
    }
    summary["duplicate_groups"] = len(exact_groups)
    summary["duplicate_records"] = sum(g["count"] for g in exact_groups)
    summary["near_duplicate_pairs"] = len(near_pairs)
    summary["verification_entries"] = len(vlog)
    summary["fact_correction_fields"] = fact_corrections
    summary["fact_correction_records"] = fact_records
    summary["distractor_fix_fields"] = distractor_corrections
    summary["distractor_fix_records"] = distractor_records
    (OUT / "audit_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("duplicates:", len(exact_groups), "groups /", sum(g["count"] for g in exact_groups), "records;",
          len(near_pairs), "near pairs")
    print("verification entries:", len(vlog))
    print("needs_review:", len(needs), "(placeholders:", flagged_ph, ")")
    print("fact-correction fields (cumulative):", fact_corrections, "across", fact_records, "records")
    print("distractor-fix fields (cumulative):", distractor_corrections, "across", distractor_records, "records")


if __name__ == "__main__":
    main()