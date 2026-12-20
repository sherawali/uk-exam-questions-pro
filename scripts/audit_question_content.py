#!/usr/bin/env python3
"""Repeatable structural/content-hygiene audit for the readable question bank.

This tool validates JSON shape and catches known source-reference artifacts. It
cannot establish factual correctness; disputed/current-affairs facts still need
source-by-source human verification.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUBJECTS = ROOT / "v2" / "subjects"
PAPERS = ROOT / "ukpsc_real_pyq_papers.json"
STANDALONE_MOCK = ROOT / "high_court_mock_01.json"
MANIFEST = ROOT / "pro_mocks_manifest.json"
MASTER_CONFIG = ROOT / "master_config.json"
CONTENT_MANIFEST = ROOT / "content_manifest.json"
QUESTION_PACK = ROOT / "questions_pack.sqlite.gz"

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
ARTIFACT = re.compile(r"\[\[\s*\d+\s*\]\]")
NORM_PUNCT = re.compile(r"(?<!\d)[.,\-–—]|[.,\-–—](?!\d)|[।;:?!'\"()\[\]{}]")
NORM_SPACE = re.compile(r"[\s\u200b-\u200d\ufeff]+")


def normalize_text(value: str) -> str:
    text = NORM_SPACE.sub(" ", str(value or "").lower())
    return NORM_SPACE.sub(" ", NORM_PUNCT.sub(" ", text)).strip()


def is_boilerplate_explanation(norm_expl: str) -> bool:
    return (
        len(norm_expl) < 25
        or "आधिकारिक परीक्षा पाठ्यक्रम व मानक संदर्भों पर आधारित" in norm_expl
        or norm_expl in {"सही उत्तर है", "सही उत्तर"}
    )


def read_json(path: Path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def option_count(options) -> int:
    return len(options) if isinstance(options, list) else 0


def text_values(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from text_values(item)
    elif isinstance(value, list):
        for item in value:
            yield from text_values(item)


def main() -> int:
    pr_mode = "--pr" in sys.argv[1:]
    structural_errors: list[str] = []
    hygiene_errors: list[str] = []
    duplicate_errors: list[str] = []
    total_subject_questions = 0
    total_paper_questions = 0
    source_breakdown: dict[str, int] = {}
    subject_question_records = []
    seen_subject_uuids: set[str] = set()

    for path in sorted(SUBJECTS.glob("*.json")):
        data = read_json(path)
        questions = data if isinstance(data, list) else data.get("questions", [])
        source_breakdown[path.stem] = len(questions)
        total_subject_questions += len(questions)
        subject_question_records.extend((path.stem, q) for q in questions)
        seen_norm_q: dict[str, str] = {}
        seen_clone_key: dict[str, str] = {}
        for index, q in enumerate(questions, start=1):
            uid = str(q.get("uuid") or "").strip()
            label = f"{path.relative_to(ROOT)} Q{index} ({uid or 'no-uuid'})"
            if not uid:
                structural_errors.append(f"{label}: missing/empty uuid")
            elif uid in seen_subject_uuids:
                structural_errors.append(f"{label}: duplicate uuid in v2/subjects")
            else:
                seen_subject_uuids.add(uid)
            options = q.get("options")
            correct = q.get("correctIndex")
            if not isinstance(q.get("question"), str) or not q["question"].strip():
                structural_errors.append(f"{label}: empty/missing question")
            if not isinstance(options, list) or len(options) != 4:
                structural_errors.append(f"{label}: expected exactly 4 options")
            elif any(not isinstance(option, str) or not option.strip() for option in options):
                structural_errors.append(f"{label}: blank/non-string option")
            if (not isinstance(correct, int) or isinstance(correct, bool)
                    or not isinstance(options, list) or not 0 <= correct < len(options)):
                structural_errors.append(f"{label}: invalid correctIndex {correct!r}")
            if not isinstance(q.get("explanation"), str) or not q["explanation"].strip():
                structural_errors.append(f"{label}: empty/missing explanation")
            extra = q.get("extra_data") or {}
            english_options = extra.get("options_en") if isinstance(extra, dict) else None
            if english_options is not None and (
                not isinstance(english_options, list) or len(english_options) != option_count(options)
            ):
                structural_errors.append(f"{label}: options_en length does not match options")
            if any(ARTIFACT.search(text) for text in text_values(q)):
                hygiene_errors.append(f"{label}: leaked [[n]] source-reference marker")

            # Anti-duplicate gate: exact normalized question text + answer (so distinct
            # "which is an OS?" stems with different answers don't falsely collide)
            norm_q = normalize_text(q.get("question") or "")
            if len(norm_q) >= 15:
                norm_ans_for_q = (
                    normalize_text(options[correct])
                    if isinstance(options, list) and isinstance(correct, int) and not isinstance(correct, bool) and 0 <= correct < len(options)
                    else ""
                )
                q_key = f"{norm_q}||{norm_ans_for_q}"
                prev_uid = seen_norm_q.get(q_key)
                if prev_uid:
                    duplicate_errors.append(f"{label}: duplicate question text+answer of {prev_uid}")
                else:
                    seen_norm_q[q_key] = uid or f"Q{index}"

            norm_expl = normalize_text(q.get("explanation") or "")
            if (
                path.stem not in {"math", "reasoning"}
                and not is_boilerplate_explanation(norm_expl)
                and isinstance(options, list)
                and isinstance(correct, int)
                and 0 <= correct < len(options)
            ):
                norm_det = normalize_text(q.get("detailedExplanation") or "")
                norm_ans = normalize_text(options[correct])
                clone_key = f"{norm_expl}||{norm_det}||{norm_ans}"
                clone_hits = seen_clone_key.setdefault(clone_key, [])
                clone_hits.append(uid or f"Q{index}")
                # Block ANY clone in uttarakhand_gk, and any 3+ template cluster elsewhere
                if (path.stem == "uttarakhand_gk" and len(clone_hits) >= 2) or len(clone_hits) >= 3:
                    duplicate_errors.append(
                        f"{label}: template-clone duplicate ({len(clone_hits)}x same explanation+answer) of {clone_hits[0]}"
                    )

    legacy = read_json(PAPERS)
    for paper in legacy.get("papers", []):
        paper_id = paper.get("id", "unknown-paper")
        questions = paper.get("questions", [])
        total_paper_questions += len(questions)
        for index, q in enumerate(questions, start=1):
            label = f"ukpsc_real_pyq_papers.json {paper_id} Q{q.get('qId', index)}"
            options = q.get("options")
            correct = q.get("correctIndex")
            if not isinstance(q.get("question"), str) or not q["question"].strip():
                structural_errors.append(f"{label}: empty/missing question")
            if not isinstance(options, list) or len(options) != 4:
                structural_errors.append(f"{label}: expected exactly 4 options")
            elif any(not isinstance(option, str) or not option.strip() for option in options):
                structural_errors.append(f"{label}: blank/non-string option")
            if (not isinstance(correct, int) or isinstance(correct, bool)
                    or not isinstance(options, list) or not 0 <= correct < len(options)):
                structural_errors.append(f"{label}: invalid correctIndex {correct!r}")
            if not isinstance(q.get("explanation"), str) or not q["explanation"].strip():
                structural_errors.append(f"{label}: empty/missing explanation")
            extra = q.get("extra_data") or {}
            english_options = extra.get("options_en") if isinstance(extra, dict) else None
            if english_options is not None and (
                not isinstance(english_options, list) or len(english_options) != option_count(options)
            ):
                structural_errors.append(f"{label}: options_en length does not match options")
            if any(ARTIFACT.search(text) for text in text_values(q)):
                hygiene_errors.append(f"{label}: leaked [[n]] source-reference marker")

    standalone_mock_questions = 0
    if STANDALONE_MOCK.exists():
        mock = read_json(STANDALONE_MOCK)
        mock_questions = mock.get("questions", [])
        standalone_mock_questions = len(mock_questions)
        for index, q in enumerate(mock_questions, start=1):
            label = f"high_court_mock_01.json {mock.get('id', 'mock')} Q{q.get('qId', index)}"
            options = q.get("options")
            correct = q.get("correctIndex")
            if not isinstance(q.get("question"), str) or not q["question"].strip():
                structural_errors.append(f"{label}: empty/missing question")
            if not isinstance(options, list) or len(options) != 4:
                structural_errors.append(f"{label}: expected exactly 4 options")
            elif any(not isinstance(option, str) or not option.strip() for option in options):
                structural_errors.append(f"{label}: blank/non-string option")
            if (not isinstance(correct, int) or isinstance(correct, bool)
                    or not isinstance(options, list) or not 0 <= correct < len(options)):
                structural_errors.append(f"{label}: invalid correctIndex {correct!r}")
            if not isinstance(q.get("explanation"), str) or not q["explanation"].strip():
                structural_errors.append(f"{label}: empty/missing explanation")
            extra = q.get("extra_data") or {}
            english_options = extra.get("options_en") if isinstance(extra, dict) else None
            if english_options is not None and (
                not isinstance(english_options, list) or len(english_options) != option_count(options)
            ):
                structural_errors.append(f"{label}: options_en length does not match options")
            if any(ARTIFACT.search(text) for text in text_values(q)):
                hygiene_errors.append(f"{label}: leaked [[n]] source-reference marker")

    pack_errors = []
    content_version = None
    if CONTENT_MANIFEST.exists() and QUESTION_PACK.exists():
        content_manifest = read_json(CONTENT_MANIFEST)
        content_version = content_manifest.get("content_version")
        compressed = QUESTION_PACK.read_bytes()
        if hashlib.sha256(compressed).hexdigest() != content_manifest.get("sha256"):
            pack_errors.append("questions_pack.sqlite.gz SHA-256 does not match content_manifest.json")
        if len(compressed) != content_manifest.get("compressed_size_bytes"):
            pack_errors.append("questions_pack.sqlite.gz size does not match content_manifest.json")
        raw_pack = gzip.decompress(compressed)
        if len(raw_pack) != content_manifest.get("raw_size_bytes"):
            pack_errors.append("decompressed pack size does not match content_manifest.json")
        connection = sqlite3.connect(":memory:")
        try:
            connection.deserialize(raw_pack)
            packed_count = connection.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
            if packed_count != content_manifest.get("total_questions"):
                pack_errors.append(
                    f"pack row count {packed_count} != manifest total {content_manifest.get('total_questions')}"
                )
            packed = {
                row[0]: row[1:]
                for row in connection.execute(
                    "SELECT uuid, question_text, options_json, correct_answer, explanation "
                    "FROM questions WHERE uuid IS NOT NULL"
                )
            }
            for subject_id, q in subject_question_records:
                row = packed.get(q.get("uuid"))
                label = f"{subject_id} {q.get('uuid', 'no-uuid')}"
                if row is None:
                    pack_errors.append(f"{label}: missing from SQLite question pack")
                    continue
                try:
                    packed_options = json.loads(row[1])
                except (TypeError, json.JSONDecodeError):
                    pack_errors.append(f"{label}: invalid options_json in SQLite question pack")
                    continue
                options = q.get("options")
                correct = q.get("correctIndex")
                if not isinstance(options, list) or not isinstance(correct, int) or isinstance(correct, bool) or not 0 <= correct < len(options):
                    continue
                expected_answer = options[correct]
                for field, expected, actual in (
                    ("question_text", q["question"], row[0]),
                    ("options", q["options"], packed_options),
                    ("correct_answer", expected_answer, row[2]),
                    ("explanation", q["explanation"], row[3]),
                ):
                    if expected != actual:
                        pack_errors.append(f"{label}: SQLite pack {field} differs from subject JSON")
        finally:
            connection.close()

    mirror_mismatches = []
    for subject_id, root_name in ROOT_MIRRORS.items():
        v2_path = SUBJECTS / f"{subject_id}.json"
        root_path = ROOT / root_name
        if not v2_path.exists() or not root_path.exists():
            mirror_mismatches.append(f"Missing mirror pair: {root_name} / v2/subjects/{subject_id}.json")
            continue
        v2 = read_json(v2_path)
        root = read_json(root_path)
        v2_questions = v2 if isinstance(v2, list) else v2.get("questions", [])
        root_questions = root if isinstance(root, list) else root.get("questions", [])
        if v2_questions != root_questions:
            mirror_mismatches.append(f"{root_name} != v2/subjects/{subject_id}.json")

    manifest_mismatches = []
    if MASTER_CONFIG.exists():
        configured_counts = (read_json(MASTER_CONFIG).get("manifest", {}).get("files", {}))
        for subject_id, root_name in ROOT_MIRRORS.items():
            actual_count = source_breakdown.get(subject_id)
            configured_count = configured_counts.get(root_name)
            if configured_count != actual_count:
                manifest_mismatches.append(
                    f"master_config.json {root_name}: configured {configured_count}, actual {actual_count}"
                )

    encrypted_questions = 0
    encrypted_files = 0
    if MANIFEST.exists():
        mocks = read_json(MANIFEST).get("mocks", [])
        encrypted_files = len(mocks)
        encrypted_questions = sum(int(item.get("total_questions", 0)) for item in mocks)

    summary = {
        "readable_question_records": total_subject_questions + total_paper_questions + standalone_mock_questions,
        "subject_bank_questions": total_subject_questions,
        "subject_count": len(source_breakdown),
        "legacy_mock_papers": len(legacy.get("papers", [])),
        "legacy_mock_questions": total_paper_questions,
        "standalone_high_court_mock_questions": standalone_mock_questions,
        "encrypted_pro_mock_files_not_content_audited": encrypted_files,
        "encrypted_pro_mock_questions_not_content_audited": encrypted_questions,
        "structural_errors": len(structural_errors),
        "duplicate_errors": len(duplicate_errors),
        "source_reference_artifacts": len(hygiene_errors),
        "root_v2_mirror_mismatches": len(mirror_mismatches),
        "master_config_count_mismatches": len(manifest_mismatches),
        "sqlite_pack_mismatches": len(pack_errors),
        "content_version": content_version,
        "subject_breakdown": source_breakdown,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    for heading, errors in (("STRUCTURAL ERRORS", structural_errors),
                            ("DUPLICATE / CLONE ERRORS", duplicate_errors),
                            ("CONTENT HYGIENE ERRORS", hygiene_errors),
                            ("ROOT/V2 MIRROR MISMATCHES", mirror_mismatches),
                            ("MASTER CONFIG COUNT MISMATCHES", manifest_mismatches),
                            ("SQLITE PACK MISMATCHES", pack_errors)):
        if errors:
            print(f"\n{heading} ({len(errors)}):", file=sys.stderr)
            for error in errors[:100]:
                print(f"- {error}", file=sys.stderr)
    return 1 if (structural_errors or hygiene_errors or duplicate_errors or (not pr_mode and (mirror_mismatches
                 or manifest_mismatches or pack_errors))) else 0


if __name__ == "__main__":
    raise SystemExit(main())
