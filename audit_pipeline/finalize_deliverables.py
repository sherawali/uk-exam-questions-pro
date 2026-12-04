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
        exact_groups.append({
            "normalized_text": g["normalized_text"],
            "ids": ids,
            "count": len(ids),
            "needs_review": any(u in conflict_ids for u in ids),
            "action": ("REVIEW_KEYED_ANSWER_CONFLICT before deduping" if any(u in conflict_ids for u in ids)
                       else "safe to dedupe (identical question text); keep one ID per app decision"),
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
        "exact_groups_needing_review": sum(1 for g in exact_groups if g["needs_review"]),
        "near_duplicate_pairs_total": len(near_pairs),
        "near_duplicate_pairs_jaccard_ge_090": len(high),
        "near_duplicate_pairs_jaccard_082_to_090": len(mid),
        "exact_groups": exact_groups,
        "exact_duplicate_answer_conflicts": conflicts,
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
    fact_corrections = sum(b["fields_fact_corrected"] for b in summary["banks"].values())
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
    (OUT / "audit_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("duplicates:", len(exact_groups), "groups /", sum(g["count"] for g in exact_groups), "records;",
          len(near_pairs), "near pairs")
    print("verification entries:", len(vlog))
    print("needs_review:", len(needs), "(placeholders:", flagged_ph, ")")
    print("fact-correction fields:", fact_corrections)


if __name__ == "__main__":
    main()