#!/usr/bin/env python3
"""Autonomous question-bank audit pipeline for uk-exam-questions-pro.

Scope (canonical bank = content_manifest.json total_questions):
  * v2/subjects/*.json          -> 13 subject banks (16,684 questions)
  * high_court_mock_01.json     -> high_court_clerk (140 questions)

Subcommands:
  extract  build master_list.json + batches of N questions + progress.json
  audit    run structural/duplicate/risk checks over batches (resumable)
  dedupe   global exact + near-duplicate analysis
  summary  aggregate everything into audit_output/

Progress is persisted after every batch; re-running `audit` resumes from the
last completed batch. Original files are never modified.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIPE = ROOT / "audit_pipeline"
BATCHES = PIPE / "batches"
RESULTS = PIPE / "results"
FINDINGS = PIPE / "findings"
OUT = ROOT / "audit_output"
BATCH_SIZE = 150

SUBJECT_FILES = {
    "agriculture": "v2/subjects/agriculture.json",
    "computer": "v2/subjects/computer.json",
    "current_affairs": "v2/subjects/current_affairs.json",
    "economics": "v2/subjects/economics.json",
    "environment": "v2/subjects/environment.json",
    "general_hindi": "v2/subjects/general_hindi.json",
    "geography": "v2/subjects/geography.json",
    "history": "v2/subjects/history.json",
    "math": "v2/subjects/math.json",
    "polity": "v2/subjects/polity.json",
    "reasoning": "v2/subjects/reasoning.json",
    "science": "v2/subjects/science.json",
    "uttarakhand_gk": "v2/subjects/uttarakhand_gk.json",
    "high_court_clerk": "high_court_mock_01.json",
}

ARTIFACT_RE = re.compile(r"\[\[\s*\d+\s*\]\]")
YEAR_RE = re.compile(r"\b(1[6-9]\d{2}|20\d{2})\b")
NUM_RE = re.compile(r"(\d+[.,]?\d*\s*(?:%|करोड़|लाख|मीटर|कि\.मी|किमी|किलोमीटर|वर्ग|km|crore|lakh|million|गेज़|वर्ष|minutes|मेंट))", re.IGNORECASE)
ALL_OF_THE_ABOVE_RE = re.compile(
    r"(सभी\s*उपर्युक्त|उपरोक्त\s*सभी|इनमें से कोई नहीं|कोई नहीं|all of the above|none of the above|both a and c|a and c only|1 and 2 only|d are correct|All the above|None of these)",
    re.IGNORECASE,
)
Hindi_RE = re.compile(r"[\u0900-\u097F]")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_questions():
    """Load every canonical bank question with its provenance."""
    records = []
    for sid, rel in SUBJECT_FILES.items():
        path = ROOT / rel
        data = json.loads(path.read_text(encoding="utf-8"))
        if sid == "high_court_clerk":
            qs = data.get("questions", [])
        elif isinstance(data, list):
            qs = data
        else:
            qs = data.get("questions", [])
        for idx, q in enumerate(qs):
            qid = q.get("uuid") or f"{sid}#idx{idx}"
            records.append({
                "subject": sid,
                "source_file": rel,
                "index_in_file": idx,
                "id": qid,
                "question": q.get("question") or q.get("questionText") or "",
            })
    return records


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = text.lower()
    text = re.sub(r"[\s\.,;:!?\"'()\[\]{}/|–—]+", " ", text)
    return text.strip()


def normalize_soft(text: str) -> str:
    """Gentler normalization for option comparison: keeps minus signs and
    math symbols so '-64' never collides with '64' and ';' never with ':'."""
    text = unicodedata.normalize("NFKC", text or "")
    text = text.lower()
    text = re.sub(r"[\s\"'()\[\]{}/|–—]+", " ", text)
    text = re.sub(r"[;:!?]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tokenize(text: str):
    return set(normalize(text).split())


# --------------------------------------------------------------------------
# extract
# --------------------------------------------------------------------------
def cmd_extract():
    records = load_questions()
    master = {
        "generated_at": now_iso(),
        "total_questions": len(records),
        "batch_size": BATCH_SIZE,
        "subjects": {sid: sum(1 for r in records if r["subject"] == sid) for sid in SUBJECT_FILES},
        "records": records,
    }
    (PIPE / "master_list.json").write_text(
        json.dumps(master, ensure_ascii=False), encoding="utf-8")

    BATCHES.mkdir(parents=True, exist_ok=True)
    for f in BATCHES.glob("batch_*.json"):
        f.unlink()
    n_batches = 0
    for start in range(0, len(records), BATCH_SIZE):
        chunk = records[start:start + BATCH_SIZE]
        bnum = start // BATCH_SIZE
        batch = {
            "batch": bnum,
            "start": start,
            "end": start + len(chunk) - 1,
            "ids": [r["id"] for r in chunk],
            "questions": [
                {
                    "id": r["id"],
                    "subject": r["subject"],
                    "source_file": r["source_file"],
                    "index_in_file": r["index_in_file"],
                    "question": r["question"],
                }
                for r in chunk
            ],
        }
        (BATCHES / f"batch_{bnum:04d}.json").write_text(
            json.dumps(batch, ensure_ascii=False), encoding="utf-8")
        n_batches += 1

    progress = {
        "updated_at": now_iso(),
        "total_batches": n_batches,
        "completed_batches": [],
        "pending_batches": list(range(n_batches)),
        "questions_total": len(records),
        "questions_audited": 0,
    }
    (PIPE / "progress.json").write_text(
        json.dumps(progress, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"extract: {len(records)} questions -> {n_batches} batches of <= {BATCH_SIZE}")


# --------------------------------------------------------------------------
# structural audit per question
# --------------------------------------------------------------------------
def load_full_question(subject: str, source_file: str, idx: int):
    return None  # placeholder to keep linters quiet


def audit_question(subject: str, q: dict) -> dict:
    """Return {errors:[], warnings:[], risk_flags:[]} for one bank question."""
    errors, warnings, risks = [], [], []

    qtext = q.get("question")
    options = q.get("options")
    ci = q.get("correctIndex")
    expl = q.get("explanation")

    # --- hard structural errors -------------------------------------
    if not isinstance(qtext, str) or not qtext.strip():
        errors.append("empty_question_text")
    if not isinstance(options, list) or len(options) < 2:
        errors.append(f"invalid_options({type(options).__name__}:{len(options) if isinstance(options, list) else 'NA'})")
        options = options if isinstance(options, list) else []
    else:
        if len(options) != 4:
            warnings.append(f"option_count={len(options)}")
        if any(not isinstance(o, str) or not o.strip() for o in options):
            errors.append("blank_or_nonstring_option")
        norm_opts = [normalize_soft(o) for o in options if isinstance(o, str)]
        if len(set(norm_opts)) != len(norm_opts):
            errors.append("duplicate_options_within_question")
    if isinstance(ci, bool) or not isinstance(ci, int) or not (isinstance(options, list) and 0 <= ci < len(options)):
        errors.append(f"invalid_correctIndex({ci!r})")
    if not isinstance(expl, str) or not expl.strip():
        errors.append("empty_explanation")
    u = q.get("uuid")
    if not isinstance(u, str) or not u.strip():
        errors.append("missing_uuid")

    # --- english mirror checks ---------------------------------------
    extra = q.get("extra_data") if isinstance(q.get("extra_data"), dict) else {}
    opts_en = extra.get("options_en")
    if opts_en is not None:
        if not isinstance(opts_en, list) or len(opts_en) != len(options):
            errors.append("options_en_length_mismatch")

    # --- hygiene ------------------------------------------------------
    def texts(obj):
        if isinstance(obj, str):
            yield obj
        elif isinstance(obj, dict):
            for v in obj.values():
                yield from texts(v)
        elif isinstance(obj, list):
            for v in obj:
                yield from texts(v)

    if any(ARTIFACT_RE.search(t) for t in texts(q)):
        errors.append("leaked_citation_marker")

    # --- soft flags ----------------------------------------------------
    if isinstance(ci, int) and isinstance(options, list) and 0 <= ci < len(options):
        correct_opt = options[ci] if isinstance(options[ci], str) else ""
        if ALL_OF_THE_ABOVE_RE.search(correct_opt):
            warnings.append("correct_option_is_all_or_none_of_the_above")
        # suspicious: another option nearly identical to the correct one
        for j, o in enumerate(options):
            if j != ci and isinstance(o, str) and normalize_soft(o) and normalize_soft(o) == normalize_soft(correct_opt):
                errors.append("duplicate_options_within_question")
                break

    # --- web-verification risk flags -----------------------------------
    combined = " ".join([str(qtext or "")] + [str(o) for o in (options or []) if isinstance(o, str)])
    if YEAR_RE.search(combined):
        risks.append("contains_year")
    if NUM_RE.search(combined) or "₹" in combined or "crore" in combined.lower():
        risks.append("contains_number")
    if subject == "current_affairs":
        risks.append("current_affairs_subject")
    if subject == "uttarakhand_gk":
        risks.append("uttarakhand_gk_subject")
    fact_q = re.search(r"(कितन|कब|कौन|किसने|किस वर्ष|Which|When|Who|In which year|What is the|की स्थापना|किस राज्य|किस नदी|राजधानी|मुख्यालय)", str(qtext or ""))
    if fact_q:
        risks.append("factual_wh_question")
    return {"errors": errors, "warnings": warnings, "risk_flags": sorted(set(risks))}


def cmd_audit():
    RESULTS.mkdir(parents=True, exist_ok=True)
    progress = json.loads((PIPE / "progress.json").read_text(encoding="utf-8"))
    total_batches = progress["total_batches"]

    # cache full question lists by source_file (bounded: <= 14 files)
    cache = {}

    def full_q(subject, source_file, idx):
        if source_file not in cache:
            data = json.loads((ROOT / source_file).read_text(encoding="utf-8"))
            cache[source_file] = data.get("questions", data) if isinstance(data, dict) else data
        return cache[source_file][idx]

    audited = 0
    for bnum in range(total_batches):
        rfile = RESULTS / f"batch_{bnum:04d}.result.json"
        if rfile.exists():
            r = json.loads(rfile.read_text(encoding="utf-8"))
            audited += len(r["results"])
            continue
        batch = json.loads((BATCHES / f"batch_{bnum:04d}.json").read_text(encoding="utf-8"))
        results = []
        for item in batch["questions"]:
            q = full_q(item["subject"], item["source_file"], item["index_in_file"])
            check = audit_question(item["subject"], q)
            results.append({
                "id": item["id"],
                "subject": item["subject"],
                "source_file": item["source_file"],
                "index_in_file": item["index_in_file"],
                **check,
            })
        rfile.write_text(json.dumps({"batch": bnum, "audited_at": now_iso(), "results": results},
                                    ensure_ascii=False), encoding="utf-8")
        audited += len(results)
        progress["completed_batches"] = sorted(set(progress.get("completed_batches", []) + [bnum]))
        progress["pending_batches"] = [b for b in range(total_batches) if b not in progress["completed_batches"]]
        progress["questions_audited"] = audited
        progress["updated_at"] = now_iso()
        (PIPE / "progress.json").write_text(json.dumps(progress, ensure_ascii=False, indent=1), encoding="utf-8")
        if (bnum + 1) % 10 == 0:
            print(f"audit: batch {bnum+1}/{total_batches} done ({audited} questions)")

    progress["questions_audited"] = audited
    progress["updated_at"] = now_iso()
    (PIPE / "progress.json").write_text(json.dumps(progress, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"audit complete: {audited} questions across {total_batches} batches")


# --------------------------------------------------------------------------
# duplicates
# --------------------------------------------------------------------------
def cmd_dedupe():
    records = load_questions()
    full = []
    cache = {}

    def qs_for(source_file):
        if source_file not in cache:
            data = json.loads((ROOT / source_file).read_text(encoding="utf-8"))
            cache[source_file] = data.get("questions", data) if isinstance(data, dict) else data
        return cache[source_file]

    for r in records:
        q = qs_for(r["source_file"])[r["index_in_file"]]
        full.append({**r, "q": q})

    # exact duplicates on normalized question text
    exact_groups = defaultdict(list)
    for rec in full:
        key = normalize(rec["question"])
        if key:
            exact_groups[key].append(rec["id"])
    exact = {k: v for k, v in exact_groups.items() if len(v) > 1}

    # near duplicates: blocking on 6-token shingles + jaccard
    tok_map = {}
    for rec in full:
        toks = tokenize(rec["question"])
        if len(toks) >= 4:
            tok_map[rec["id"]] = (rec, toks)

    blocks = defaultdict(set)
    for qid, (rec, toks) in tok_map.items():
        for sh in sorted(toks):
            pass
    # blocking: use each token as a key, but cap block size
    tok_index = defaultdict(list)
    for qid, (rec, toks) in tok_map.items():
        for t in toks:
            if len(t) >= 3:
                tok_index[t].append(qid)
    candidate_pairs = set()
    for t, qids in tok_index.items():
        if 2 <= len(qids) <= 40:
            for i in range(len(qids)):
                for j in range(i + 1, len(qids)):
                    candidate_pairs.add((qids[i], qids[j]))
    near = []
    seen_pairs = set()
    for a, b in candidate_pairs:
        if a > b:
            a, b = b, a
        if (a, b) in seen_pairs:
            continue
        ra, ta = tok_map[a]
        rb, tb = tok_map[b]
        if normalize(ra["question"]) == normalize(rb["question"]):
            continue  # already exact
        inter = len(ta & tb)
        union = len(ta | tb)
        if union and inter / union >= 0.82:
            seen_pairs.add((a, b))
            near.append({
                "ids": [a, b],
                "jaccard": round(inter / union, 3),
                "questions": [ra["question"][:180], rb["question"][:180]],
                "subjects": [ra["subject"], rb["subject"]],
            })
    near.sort(key=lambda x: -x["jaccard"])

    out = {
        "generated_at": now_iso(),
        "method": {
            "exact": "NFKC+lowercase+punctuation-normalized full question text",
            "near": "token Jaccard >= 0.82 over inverted-index candidate pairs (cross-subject included)",
        },
        "exact_duplicate_groups": len(exact),
        "exact_duplicate_records": sum(len(v) for v in exact.values()),
        "near_duplicate_pairs": len(near),
        "groups": [
            {"normalized_text": k[:200], "ids": v} for k, v in sorted(exact.items(), key=lambda kv: -len(kv[1]))
        ],
        "near_pairs": near,
    }
    (FINDINGS / "duplicates.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"dedupe: {len(exact)} exact groups ({out['exact_duplicate_records']} records), {len(near)} near pairs")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "extract"
    {"extract": cmd_extract, "audit": cmd_audit, "dedupe": cmd_dedupe}[cmd]()


if __name__ == "__main__":
    main()