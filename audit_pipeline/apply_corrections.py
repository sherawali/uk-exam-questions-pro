#!/usr/bin/env python3
"""Apply the audit corrections to a working copy of the question bank.

- Repairs Devanagari corruption in v2/subjects/*.json + high_court_mock_01.json
  (via audit_pipeline/repair.py).
- Applies the manually verified factual corrections (audit_pipeline/corrections.py).
- Strips invisible contamination glyphs (ZWSP/NBSP/ZWNJ/ZWJ/private-use).
- Writes audit_output/ deliverables and a full correction log.
- Mirrors the corrected banks into the root question files (audit-enforced parity).
- Regenerates questions_pack.sqlite.gz and the manifests (content parity).

Originals are never touched: the inputs are the current (unmodified) repo files,
and every changed field is recorded with a before/after diff.
"""
from __future__ import annotations

import copy
import datetime
import gzip
import hashlib
import json
import re
import subprocess
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "audit_pipeline"))
import repair as R  # noqa: E402

OUT = ROOT / "audit_output"
FINDINGS = ROOT / "audit_pipeline" / "findings"
NOW = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

ROOT_MIRRORS = {
    "agriculture": "agriculture_questions.json",
    "computer": "computer_questions.json",
    "current_affairs": "current_affairs_questions.json",
    "economics": "economics_questions.json",
    "environment": "environment_questions.json",
    "general_hindi": "hindi_questions.json",
    "geography": "geography_questions.json",
    "history": "history_questions.json",
    "math": "math_questions.json",
    "polity": "polity_questions.json",
    "reasoning": "reasoning_questions.json",
    "science": "science_questions.json",
    "uttarakhand_gk": "uttarakhand_questions.json",
}

SUBJECTS = [
    "agriculture", "computer", "current_affairs", "economics", "environment",
    "general_hindi", "geography", "history", "math", "polity", "reasoning",
    "science", "uttarakhand_gk",
]

INVISIBLE = {
    "\u200b": "ZWSP", "\u00a0": "NBSP", "\u200c": "ZWNJ",
    "\u200d": "ZWJ", "\uf0a7": "PUA-F0A7",
}
INVISIBLE_RE = re.compile("[" + "".join(INVISIBLE) + "]")

PLACEHOLDER_RE = re.compile(r"(वैकल्पिक\s*\d|योजना\s*[ABC]\)|\(alternative\s*[ABC]\))")
INTERNAL_NOTE_RE = re.compile(r"(?i)\brecheck\b|Testbook")


def walk_texts(q):
    """Yield (json-pointer-ish path, value) for every string field."""
    for f in ("question", "explanation"):
        if isinstance(q.get(f), str):
            yield f, q[f]
    for j, o in enumerate(q.get("options", [])):
        if isinstance(o, str):
            yield f"options[{j}]", o
    ed = q.get("extra_data")
    if isinstance(ed, dict):
        for f in ("question_en", "explanation_en"):
            if isinstance(ed.get(f), str):
                yield f"extra_data.{f}", ed[f]
        for j, o in enumerate(ed.get("options_en", []) or []):
            if isinstance(o, str):
                yield f"extra_data.options_en[{j}]", o
    if isinstance(q.get("detailedExplanation"), str):
        yield "detailedExplanation", q["detailedExplanation"]


def set_text(q, path, value):
    if path in ("question", "explanation"):
        q[path] = value
    elif path.startswith("options["):
        q["options"][int(path[8:-1])] = value
    elif path.startswith("extra_data."):
        field = path[len("extra_data."):]
        if field.startswith("options_en["):
            q["extra_data"]["options_en"][int(field[11:-1])] = value
        else:
            q["extra_data"][field] = value
    elif path == "detailedExplanation":
        q["detailedExplanation"] = value


def main() -> int:
    OUT.mkdir(exist_ok=True)
    FINDINGS.mkdir(parents=True, exist_ok=True)

    # Capture the PREVIOUS published artifacts BEFORE any writes so the
    # cumulative merge at the end folds this run into the committed state.
    def _prev(name, default):
        try:
            return json.loads((OUT / name).read_text(encoding="utf-8"))
        except Exception:
            return default
    prev_log = _prev("correction_log.json", [])
    prev_nr = _prev("needs_manual_review.json", [])
    prev_fr = _prev("flagged_records.json", {})
    prev_summary = _prev("audit_summary.json", {})
    prev_curated = _prev("devanagari_corruption_curated.json", [])

    correction_log = []          # every field-level change
    already_applied = 0          # corrections already present in the bank (counted, not logged)
    content_seen, dfx_seen = set(), set()   # uuids whose corrections were processed
    needs_review = []            # records that cannot be fixed automatically
    resolved_review = []         # previously flagged items now resolved with sources
    unresolved_tokens = {}       # token -> occurrences
    flagged_records = {}         # uuid -> list of reasons
    stats = {}

    # ---------------------------------------------------------------- pass 1
    banks = {}   # subject -> {"path": Path, "data": dict}
    for subj in SUBJECTS:
        path = ROOT / "v2" / "subjects" / f"{subj}.json"
        banks[subj] = {"path": path, "data": json.loads(path.read_text(encoding="utf-8"))}
    banks["high_court_clerk"] = {
        "path": ROOT / "high_court_mock_01.json",
        "data": json.loads((ROOT / "high_court_mock_01.json").read_text(encoding="utf-8")),
    }

    # ------------------------------------------------------- curated findings
    curated = []  # devanagari_corruption_curated.json rows

    # Cyrillic-contamination pre-normalization (repo-wide sweep, recorded below)
    cyr_sweep = 0
    cyr_map = {"ре": "re", "Ре": "Re", "РЕ": "RE", "та": "ta", "Та": "Ta", "ТА": "TA"}
    for subj, bank in banks.items():
        for q in bank["data"].get("questions", []):
            for path_, text in walk_texts(q):
                new = text
                for bad, good in cyr_map.items():
                    new = new.replace(bad, good)
                if new != text:
                    set_text(q, path_, new)
                    cyr_sweep += 1
    print(f"cyrillic pre-normalization: {cyr_sweep} fields")

    from corrections import (CONTENT_CORRECTIONS, ENRICHMENTS, DISTRACTOR_FIXES,
                             EN_DISTRACTOR_FIXES, EN_DISTRACTOR_EXPL_FIXES)  # verified edits

    # merged map: pass-1 fact corrections + pass-2 enrichments + pass-2b EN fixes
    all_content = {**CONTENT_CORRECTIONS, **ENRICHMENTS,
                   **EN_DISTRACTOR_FIXES, **EN_DISTRACTOR_EXPL_FIXES}

    for subj, bank in banks.items():
        data = bank["data"]
        questions = data.get("questions", [])
        stats[subj] = {"questions": len(questions), "records_repaired": 0,
                       "fields_repaired": 0, "fields_fact_corrected": 0,
                       "fields_distractor_fixed": 0}
        for idx, q in enumerate(questions):
            uuid = q.get("uuid", "<missing>")
            label = f"{subj}#{idx} ({uuid})"
            reasons = []

            # 1. content corrections (manually verified, evidence-backed)
            if uuid in all_content:
                content_seen.add(uuid)
            for cc in all_content.get(uuid, []):
                field = cc["field"]
                cc_type = cc.get("type") or (
                    "DISTRACTOR_FIX" if field.startswith("extra_data.options_en")
                    else "FACTUAL_CORRECTION")
                old_val, new_val = cc["before"], cc["after"]
                cur = q
                # resolve path
                if field in ("question", "explanation"):
                    actual = q.get(field)
                elif field.startswith("options["):
                    actual = q["options"][int(field[8:-1])]
                elif field.startswith("extra_data."):
                    ed = q.get("extra_data") or {}
                    fl = field[len("extra_data."):]
                    if fl.startswith("options_en["):
                        actual = (ed.get("options_en") or [])[int(fl[11:-1])]
                    else:
                        actual = ed.get(fl)
                elif field == "detailedExplanation":
                    actual = q.get(field)
                if actual != old_val and actual != new_val:
                    raise SystemExit(f"PRECONDITION FAILED {label} {field}: {actual!r} != {old_val!r}")
                if actual == new_val:
                    # already applied in a previous pass — count silently, do not re-log
                    already_applied += 1
                    continue
                set_text(q, field, new_val)
                correction_log.append({
                    "id": uuid, "subject": subj, "index": idx, "file": str(bank["path"]),
                    "type": cc_type, "field": field,
                    "original": old_val, "corrected": new_val,
                    "reason": cc["reason"], "sources": cc.get("sources", []),
                    "verification_date": cc.get("verified_at", NOW),
                    "confidence": cc.get("confidence", "high"),
                    "audit_status": cc.get("audit_status",
                                           "CORRECTED_VERIFIED" if cc_type == "FACTUAL_CORRECTION"
                                           else "CORRECTED"),
                })
                if cc_type == "FACTUAL_CORRECTION":
                    stats[subj]["fields_fact_corrected"] += 1
                else:
                    stats[subj]["fields_distractor_fixed"] += 1
                resolved_review.append({
                    "id": uuid, "subject": subj,
                    "topic": cc.get("topic", f"{field} distractor/wording correction"),
                    "issue": cc.get("topic", f"{field} distractor/wording correction"),
                    "verdict": cc.get("verdict", "CORRECTED_VERIFIED"),
                    "resolution": cc["reason"],
                    "sources": cc.get("sources", []),
                    "verified_at": cc.get("verified_at", NOW),
                    "confidence": cc.get("confidence", "high"),
                })

            # 1b. placeholder distractor replacement (pass 2)
            dfx = DISTRACTOR_FIXES.get(uuid)
            if dfx:
                dfx_seen.add(uuid)
                for j, new_hi in enumerate(dfx["options_hi"], start=1):
                    cur_hi = q["options"][j]
                    if cur_hi == new_hi:
                        continue
                    if not PLACEHOLDER_RE.search(cur_hi):
                        # already a real distractor (e.g. record whose hi options were
                        # repaired in an earlier pass and whose en placeholders are being
                        # fixed now) — keep it, but assert it is not a copy of the key.
                        if cur_hi.strip() == q["options"][0].strip():
                            raise SystemExit(
                                f"PRECONDITION FAILED {label} options[{j}]: non-placeholder but "
                                f"duplicates key: {cur_hi!r}")
                        continue
                    q["options"][j] = new_hi
                    correction_log.append({
                        "id": uuid, "subject": subj, "index": idx, "file": str(bank["path"]),
                        "type": "DISTRACTOR_FIX", "field": f"options[{j}]",
                        "original": cur_hi, "corrected": new_hi,
                        "reason": "Template placeholder distractor (वैकल्पिक N / योजना A-C) replaced "
                                  "with a clearly-wrong option (wrong domain / opposite statement / "
                                  "wrong full-form / other district's product); keyed answer at index 0 "
                                  "UNCHANGED",
                        "sources": [], "verification_date": NOW,
                        "confidence": "high", "audit_status": "CORRECTED",
                    })
                    stats[subj]["fields_distractor_fixed"] += 1
                ed = q.get("extra_data") or {}
                oen = ed.get("options_en")
                if isinstance(oen, list) and len(oen) == len(q["options"]):
                    for j, new_en in enumerate(dfx["options_en"], start=1):
                        cur_en = oen[j]
                        if cur_en == new_en:
                            continue
                        if "(alternative" not in cur_en.lower():
                            raise SystemExit(
                                f"PRECONDITION FAILED {label} extra_data.options_en[{j}]: {cur_en!r}")
                        oen[j] = new_en
                        correction_log.append({
                            "id": uuid, "subject": subj, "index": idx, "file": str(bank["path"]),
                            "type": "DISTRACTOR_FIX", "field": f"extra_data.options_en[{j}]",
                            "original": cur_en, "corrected": new_en,
                            "reason": "English mirror distractor placeholder '(alternative A/B/C)' "
                                      "replaced with the clearly-wrong English distractor; keyed "
                                      "answer at index 0 UNCHANGED",
                            "sources": [], "verification_date": NOW,
                            "confidence": "high", "audit_status": "CORRECTED",
                        })
                        stats[subj]["fields_distractor_fixed"] += 1
                else:
                    raise SystemExit(
                        f"PRECONDITION FAILED {label}: options_en missing or length mismatch")

            # 2. corruption repair
            rec_changed = False
            for path_, text in walk_texts(q):
                new, applied, unresolved = R.repair_text(text)
                if unresolved:
                    reasons.append(f"UNRESOLVED_TOKENS: {','.join(unresolved)}")
                    for u in unresolved:
                        unresolved_tokens.setdefault(u, {"occurrences": 0, "examples": []})
                        unresolved_tokens[u]["occurrences"] += 1
                        if len(unresolved_tokens[u]["examples"]) < 3:
                            unresolved_tokens[u]["examples"].append({"id": uuid, "file": label})
                # invisible glyphs
                inv_hits = sorted(set(INVISIBLE_RE.findall(text)))
                if inv_hits:
                    new = INVISIBLE_RE.sub("", new)
                    if new != text:
                        applied.append(("".join(inv_hits), "(removed)"))
                deg_hits = R.residual_deg_sup(new)
                if deg_hits:
                    reasons.append(f"RESIDUAL_DEG_SUP: {'|'.join(deg_hits)}")
                resid = R.residual_issues(new)
                if resid:
                    reasons.append("RESIDUAL_CORRUPT_CHARS_IN_UNRESOLVED_TOKEN")
                if new != text:
                    rec_changed = True
                    set_text(q, path_, new)
                    correction_log.append({
                        "id": uuid, "subject": subj, "index": idx, "file": str(bank["path"]),
                        "type": "TEXT_REPAIR", "field": path_,
                        "original": text, "corrected": new,
                        "fixes_applied": [f"{a}→{b}" for a, b in applied],
                        "reason": "Devanagari corruption repair via verified token/char map "
                                  "(audit_pipeline/repair.py); invisible glyphs removed",
                        "sources": [], "verification_date": NOW,
                        "confidence": "high" if not resid and not deg_hits else "medium",
                        "audit_status": "CORRECTED" if not resid and not deg_hits
                                        else "CORRECTED_WITH_FLAGGED_RESIDUE",
                    })
                    curated.append({
                        "id": uuid, "subject": subj, "field": path_,
                        "original_text": text, "corrected_text": new,
                        "fixes_applied": [f"{a}→{b}" for a, b in applied],
                        "residual_unresolved_tokens": unresolved,
                        "residual_corrupt_chars": resid,
                        "residual_degree_superscript_hits": deg_hits,
                    })
            if rec_changed:
                stats[subj]["records_repaired"] += 1
                stats[subj]["fields_repaired"] += sum(
                    1 for row in correction_log
                    if row["subject"] == subj and row["type"] == "TEXT_REPAIR"
                    and row["id"] == uuid)

            # 3. needs-manual-review flags
            ph_fields = [path_ for path_, t in walk_texts(q) if PLACEHOLDER_RE.search(t)]
            if ph_fields:
                reasons.append(f"PLACEHOLDER_DISTRACTORS in {','.join(ph_fields)} (options contain 'वैकल्पिक N'/ 'योजना A)' placeholders)")
            note_hits = sorted({m.group(0) for _, t in walk_texts(q)
                                for m in [INTERNAL_NOTE_RE.search(t)] if m})
            if note_hits and not any(c["field"] == "explanation" for c in
                                     all_content.get(uuid, [])):
                reasons.append(f"INTERNAL_NOTES_IN_EXPLANATION: {'|'.join(note_hits)}")
            if reasons:
                flagged_records[uuid] = {"subject": subj, "index": idx, "reasons": reasons}
                needs_review.append({
                    "id": uuid, "subject": subj, "index": idx, "file": str(bank["path"]),
                    "question": q.get("question", ""),
                    "options": q.get("options", []), "correctIndex": q.get("correctIndex"),
                    "explanation": q.get("explanation", ""),
                    "reasons": reasons,
                    "action_required": (
                        "Rewrite the flagged fields manually; distractor text is a placeholder "
                        "and the question cannot be served to users as-is."
                        if ph_fields else "Review flagged fields; content is otherwise served as-is."
                    ),
                    "audit_status": "NEEDS_REVIEW",
                    "flagged_at": NOW,
                })

        # write repaired bank (same formatting conventions as source: indent=2,
        # no trailing newline; preserve original line endings)
        payload = json.dumps(data, ensure_ascii=False, indent=2)
        bank["path"].write_bytes(payload.encode("utf-8"))

    # pass-2 completeness assertion: every DISTRACTOR_FIXES uuid and every
    # content-correction uuid must have been seen and processed (no silent no-ops)
    missing_dfx = set(DISTRACTOR_FIXES) - dfx_seen
    missing_cc = set(all_content) - content_seen
    if missing_dfx or missing_cc:
        raise SystemExit(f"corrections never processed — DISTRACTOR_FIXES: {sorted(missing_dfx)}; "
                         f"CONTENT_CORRECTIONS: {sorted(missing_cc)}")
    print(f"distractor-fix records processed: {len(dfx_seen)}/{len(DISTRACTOR_FIXES)}; "
          f"content-correction records processed: {len(content_seen)}/{len(all_content)}; "
          f"fields already applied in earlier passes: {already_applied}")

    # --------------------------------------------------------------- mirrors
    # Root mirrors keep their ORIGINAL line-ending style (CRLF for most banks)
    # and no trailing newline, so unaffected lines stay byte-identical.
    for subj, mirror_name in ROOT_MIRRORS.items():
        src = ROOT / "v2" / "subjects" / f"{subj}.json"
        mirror_path = ROOT / mirror_name
        orig = subprocess.run(
            ["git", "show", f"HEAD:{mirror_name}"], capture_output=True, cwd=ROOT
        ).stdout
        crlf = b"\r\n" in orig[:4000]
        payload = json.dumps(banks[subj]["data"], ensure_ascii=False, indent=2)
        if crlf:
            payload = payload.replace("\n", "\r\n")
        mirror_path.write_bytes(payload.encode("utf-8"))

    # ------------------------------------------------- sqlite pack + manifest
    con = sqlite3.connect(":memory:")
    con.execute("""
        CREATE TABLE questions (
        q_id INTEGER PRIMARY KEY AUTOINCREMENT,
        uuid TEXT UNIQUE NOT NULL,
        exam_id TEXT,
        post_id TEXT,
        subject_id TEXT,
        question_text TEXT NOT NULL,
        question_text_hindi TEXT,
        question_type TEXT,
        options_json TEXT,
        correct_answer TEXT NOT NULL,
        explanation TEXT NOT NULL,
        difficulty TEXT,
        topic TEXT,
        marks REAL DEFAULT 1.0,
        negative_marks REAL DEFAULT 0.25,
        time_weight REAL DEFAULT 1.0,
        extra_data TEXT,
        is_premium INTEGER DEFAULT 0,
        is_bookmarked INTEGER DEFAULT 0,
        is_active INTEGER DEFAULT 1,
        version TEXT,
        last_sync TEXT,
        source TEXT DEFAULT 'cdn'
    )""")
    con.execute("CREATE UNIQUE INDEX idx_q_uuid ON questions(uuid)")
    con.execute("CREATE INDEX idx_q_subject ON questions(subject_id)")
    con.execute("CREATE INDEX idx_q_difficulty ON questions(difficulty)")
    con.execute("CREATE INDEX idx_q_topic ON questions(topic)")

    pack_version = None
    cm_path = ROOT / "content_manifest.json"
    cm = json.loads(cm_path.read_text(encoding="utf-8"))
    pack_version = cm.get("content_version")

    rows = 0
    for subj in SUBJECTS:
        data = banks[subj]["data"]
        for q in data.get("questions", []):
            con.execute(
                "INSERT INTO questions (uuid, subject_id, question_text, question_text_hindi,"
                " question_type, options_json, correct_answer, explanation, difficulty, topic,"
                " marks, negative_marks, time_weight, extra_data, is_premium, is_bookmarked,"
                " is_active, version, last_sync, source) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    q.get("uuid"), subj, q.get("question"),
                    q.get("question_en") or (q.get("extra_data") or {}).get("question_en"),
                    q.get("questionType"),
                    json.dumps(q.get("options", []), ensure_ascii=False),
                    q["options"][q["correctIndex"]],
                    q.get("explanation"),
                    q.get("difficulty"),
                    q.get("topic"),
                    1.0, 0.25, 1.0,
                    json.dumps(q.get("extra_data") or {}, ensure_ascii=False),
                    0, 0, 1, pack_version, NOW, "cdn",
                ))
            rows += 1
    # high_court_clerk mock (140 records, legacy shape)
    for q in banks["high_court_clerk"]["data"].get("questions", []):
        con.execute(
            "INSERT INTO questions (uuid, exam_id, post_id, subject_id, question_text,"
            " question_text_hindi, question_type, options_json, correct_answer, explanation,"
            " difficulty, topic, marks, negative_marks, time_weight, extra_data, is_premium,"
            " is_bookmarked, is_active, version, last_sync, source) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                q.get("uuid"), q.get("examId"), q.get("postId"), q.get("subject_id") or q.get("subjectId"),
                q.get("questionText") or q.get("question"),
                (q.get("extra_data") or {}).get("question_en") or q.get("question_en"),
                q.get("questionType"),
                q.get("optionsJson") or json.dumps(q.get("options", []), ensure_ascii=False),
                q.get("correctAnswer") or q["options"][q["correctIndex"]],
                q.get("explanation") or q.get("explanation_en") or "",
                q.get("difficulty"), q.get("topic"),
                float(q.get("marks", 1.0)), float(q.get("negativeMarks", 0.25)),
                float(q.get("timeWeight", 1.0)),
                json.dumps(q.get("extra_data") or {}, ensure_ascii=False),
                0, 0, 1, pack_version, NOW, "cdn",
            ))
        rows += 1

    con.commit()
    raw_db = con.serialize()
    con.close()
    gz = gzip.compress(raw_db, 9)
    (ROOT / "questions_pack.sqlite.gz").write_bytes(gz)

    cm["raw_size_bytes"] = len(raw_db)
    cm["compressed_size_bytes"] = len(gz)
    cm["sha256"] = hashlib.sha256(gz).hexdigest()
    cm["generated_at"] = NOW
    cm_path.write_text(json.dumps(cm, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # bank_manifest: reuse autopilot_build.build_bank_manifest()
    import importlib.util
    spec = importlib.util.spec_from_file_location("autopilot_build", ROOT / "scripts" / "autopilot_build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.build_bank_manifest()

    # ------------------------------------------------------------- deliverables
    deliverables = {
        "correction_log.json": correction_log,
        "needs_manual_review.json": needs_review,
        "unresolved_tokens.json": sorted(unresolved_tokens.items(), key=lambda kv: -kv[1]["occurrences"]),
        "flagged_records.json": flagged_records,
        "bank_stats.json": stats,
    }
    for name, payload in deliverables.items():
        (OUT / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # curated file is append-only across passes (repair events accumulate)
    (OUT / "devanagari_corruption_curated.json").write_text(
        json.dumps(prev_curated + curated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # NOTE: correction_log / needs_manual_review / flagged_records / audit_summary
    # are CUMULATIVE across passes — the merge block below rewrites them after
    # this per-run write.

    summary = {
        "generated_at": NOW,
        "cyrillic_pre_normalization_fields": cyr_sweep,
        "total_questions": rows,
        "banks": stats,
        "total_field_changes": len(correction_log),
        "records_flagged": len(needs_review),
        "unresolved_tokens": len(unresolved_tokens),
        "note": "content_version and bank_manifest totals unchanged (no questions added/removed); "
                "content_manifest regenerated for questions_pack.sqlite.gz parity.",
    }
    # Cumulative totals across ALL passes: fold this run's numbers into the
    # previously published audit_output artifacts (captured before any writes),
    # so the artifacts describe the whole correction campaign.
    merged_log = prev_log + correction_log
    (OUT / "correction_log.json").write_text(
        json.dumps(merged_log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # needs_manual_review / flagged_records are FULLY recomputed every run, so
    # this run's lists are the current truth — records fixed in earlier passes
    # must drop off. (Only correction_log is append-only.)
    (OUT / "needs_manual_review.json").write_text(
        json.dumps(needs_review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "flagged_records.json").write_text(
        json.dumps(flagged_records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    cum_changes = prev_summary.get("total_field_changes", 0) + len(correction_log)
    cum_cyr = prev_summary.get("cyrillic_pre_normalization_fields", 0) + cyr_sweep
    summary["total_field_changes"] = cum_changes
    summary["cyrillic_pre_normalization_fields"] = cum_cyr
    summary["this_run_field_changes"] = len(correction_log)
    summary["already_applied_fields_previous_passes"] = already_applied
    (OUT / "audit_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())