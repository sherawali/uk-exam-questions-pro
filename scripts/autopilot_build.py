import glob
import gzip
import hashlib
import json
import os
import shutil
import sqlite3
from datetime import datetime, timezone

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2_DIR = os.path.join(REPO_DIR, "v2")
V2_MOCKS_DIR = os.path.join(V2_DIR, "mocks")
V2_SUBJECTS_DIR = os.path.join(V2_DIR, "subjects")
LEGACY_PYQ_PATH = os.path.join(REPO_DIR, "ukpsc_real_pyq_papers.json")

FILE_TO_SUBJ = {
    "agriculture_questions.json": "agriculture",
    "computer_questions.json": "computer",
    "current_affairs_questions.json": "current_affairs",
    "economics_questions.json": "economics",
    "environment_questions.json": "environment",
    "geography_questions.json": "geography",
    "hindi_questions.json": "general_hindi",
    "history_questions.json": "history",
    "math_questions.json": "math",
    "polity_questions.json": "polity",
    "reasoning_questions.json": "reasoning",
    "science_questions.json": "science",
    "uttarakhand_questions.json": "uttarakhand_gk",
}


def infer_exam_folder(paper):
    pid = str(paper.get("post_id") or paper.get("postId") or paper.get("exam_id") or "").strip().lower()
    mid = str(paper.get("id") or "").strip().lower()
    if pid and pid not in ("", "ro_aro"):
        return pid
    if "ro_aro" in mid:
        return "ukpsc_ro_aro"
    if "high_court" in mid or "hc_steno" in mid:
        return "uk_high_court_clerk"
    if "lower_pcs" in mid:
        return "ukpsc_lower_pcs"
    if "upper" in mid:
        return "ukpsc_upper_pcs"
    if "fro" in mid:
        return "ukpsc_fro"
    if "scaler" in mid:
        return "uksssc_scaler"
    if "inter_level" in mid:
        return "uksssc_inter_level"
    if "graduate" in mid:
        return "uksssc_graduate_level"
    if "constable" in mid:
        return "uk_police_constable"
    if "police_si" in mid:
        return "uk_police_si"
    if "ukpsc_pyq" in mid:
        return "ukpsc_pyq"
    if "uksssc" in mid:
        return "uksssc_pyq"
    return "general_mocks"


def bootstrap_v2_from_legacy():
    os.makedirs(V2_MOCKS_DIR, exist_ok=True)
    os.makedirs(V2_SUBJECTS_DIR, exist_ok=True)

    # 1. Split legacy ukpsc_real_pyq_papers.json if v2/mocks is empty
    existing_mocks = glob.glob(os.path.join(V2_MOCKS_DIR, "*", "*.json"))
    if not existing_mocks and os.path.exists(LEGACY_PYQ_PATH):
        legacy = json.load(open(LEGACY_PYQ_PATH, encoding="utf-8"))
        for paper in legacy.get("papers", []):
            mid = paper.get("id") or f"paper_{paper.get('paper_number', 0)}"
            folder = infer_exam_folder(paper)
            dest_dir = os.path.join(V2_MOCKS_DIR, folder)
            os.makedirs(dest_dir, exist_ok=True)
            dest_file = os.path.join(dest_dir, f"{mid}.json")
            with open(dest_file, "w", encoding="utf-8") as f:
                json.dump(paper, f, ensure_ascii=False, indent=2)
        print(f"Bootstrapped {len(legacy.get('papers', []))} mocks into v2/mocks/")

    # 2. Keep root *_questions.json mirrored from canonical v2/subjects/*.json
    for root_fn, subj_id in FILE_TO_SUBJ.items():
        v2_fp = os.path.join(V2_SUBJECTS_DIR, f"{subj_id}.json")
        root_fp = os.path.join(REPO_DIR, root_fn)
        if os.path.exists(v2_fp):
            with open(v2_fp, "rb") as f:
                v2_bytes = f.read()
            root_bytes = open(root_fp, "rb").read() if os.path.exists(root_fp) else b""
            if v2_bytes != root_bytes:
                shutil.copy2(v2_fp, root_fp)
                print(f"Mirrored v2/subjects/{subj_id}.json -> {root_fn}")
        elif os.path.exists(root_fp):
            shutil.copy2(root_fp, v2_fp)
            print(f"Seeded {root_fn} -> v2/subjects/{subj_id}.json")


def validate_and_build_mocks():
    mock_files = sorted(glob.glob(os.path.join(V2_MOCKS_DIR, "*", "*.json")))
    index_entries = []
    all_papers = []
    errors = []

    for fp in mock_files:
        raw_bytes = open(fp, "rb").read()
        sha = hashlib.sha256(raw_bytes).hexdigest()
        paper = json.loads(raw_bytes.decode("utf-8"))
        mid = paper.get("id", os.path.splitext(os.path.basename(fp))[0])
        qs = paper.get("questions", [])

        # Validate questions
        for q in qs:
            opts = q.get("options", [])
            if len(opts) < 2:
                errors.append(f"{mid} Q{q.get('qId')}: <2 options")
            ci = q.get("correctIndex")
            if isinstance(ci, int) and (ci < 0 or ci >= len(opts)):
                errors.append(f"{mid} Q{q.get('qId')}: invalid correctIndex {ci}")
            ed = q.get("extra_data")
            if isinstance(ed, dict) and "options_en" in ed:
                if len(ed["options_en"]) != len(opts):
                    errors.append(f"{mid} Q{q.get('qId')}: options_en len mismatch")

        rel_path = os.path.relpath(fp, REPO_DIR).replace("\\", "/")
        is_archived = mid in ("ukpsc_pyq_paper_37", "ukpsc_pyq_paper_38")
        index_entries.append({
            "id": mid,
            "exam_id": paper.get("exam_id") or infer_exam_folder(paper),
            "post_id": paper.get("post_id") or paper.get("postId") or infer_exam_folder(paper),
            "paper_number": paper.get("paper_number") or paper.get("paperNumber") or 1,
            "title_hi": paper.get("title_hi") or paper.get("title") or mid,
            "title_en": paper.get("title_en") or paper.get("title") or mid,
            "subtitle": paper.get("subtitle") or "",
            "year_badge": paper.get("year_badge") or "2026",
            "total_questions": len(qs),
            "duration_minutes": paper.get("duration_minutes") or paper.get("durationMinutes") or 120,
            "negative_marking": paper.get("negative_marking") or paper.get("negativeMarking") or 0.25,
            "is_pro_only": paper.get("is_pro_only", True),
            "is_booklet_only": paper.get("is_booklet_only", False),
            "access_tier": paper.get("access_tier") or ("pro" if paper.get("is_pro_only", True) else "free"),
            "is_new": bool(paper.get("is_new", False)),
            "new_badge": paper.get("new_badge") or paper.get("newBadge"),
            "added_at": paper.get("added_at") or paper.get("created_at"),
            "commission": paper.get("commission") or ("ukpsc" if "ukpsc" in mid else "uksssc"),
            "exam_tag_hi": paper.get("exam_tag_hi") or paper.get("examTagHi"),
            "exam_tag_en": paper.get("exam_tag_en") or paper.get("examTagEn"),
            "is_archived": is_archived,
            "file_path": rel_path,
            "sha256": sha,
        })
        all_papers.append(paper)

    if errors:
        raise SystemExit("QA ERRORS:\n" + "\n".join(errors[:20]))

    mocks_index = {
        "version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "total_mocks": len(index_entries),
        "mocks": index_entries,
    }
    with open(os.path.join(V2_DIR, "mocks_index.json"), "w", encoding="utf-8") as f:
        json.dump(mocks_index, f, ensure_ascii=False, indent=2)

    # Legacy Bridge: keep ukpsc_real_pyq_papers.json updated for <=1.6.9 APKs
    if os.path.exists(LEGACY_PYQ_PATH):
        legacy = json.load(open(LEGACY_PYQ_PATH, encoding="utf-8"))
    else:
        legacy = {}
    legacy["papers"] = all_papers
    with open(LEGACY_PYQ_PATH, "w", encoding="utf-8") as f:
        json.dump(legacy, f, ensure_ascii=False, indent=2)

    print(f"Built v2/mocks_index.json ({len(index_entries)} mocks) + legacy bridge.")


def build_bank_manifest():
    subj_files = sorted(glob.glob(os.path.join(V2_SUBJECTS_DIR, "*.json")))
    subjects_meta = []
    total_q = 0
    for fp in subj_files:
        raw_bytes = open(fp, "rb").read()
        sha = hashlib.sha256(raw_bytes).hexdigest()
        raw = json.loads(raw_bytes.decode("utf-8"))
        qs = raw if isinstance(raw, list) else raw.get("questions", [])
        subj_id = os.path.splitext(os.path.basename(fp))[0]
        chapters = sorted(set((q.get("topic") or "").strip() for q in qs if (q.get("topic") or "").strip()))
        subjects_meta.append({
            "subject_id": subj_id,
            "total_questions": len(qs),
            "chapters_count": len(chapters),
            "chapters": chapters,
            "file_path": os.path.relpath(fp, REPO_DIR).replace("\\", "/"),
            "sha256": sha,
        })
        total_q += len(qs)

    cm_path = os.path.join(REPO_DIR, "content_manifest.json")
    cm = json.load(open(cm_path, encoding="utf-8")) if os.path.exists(cm_path) else {}
    manifest = {
        "version": cm.get("content_version", 48),
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "total_questions": total_q,
        "subjects": subjects_meta,
    }
    with open(os.path.join(V2_DIR, "bank_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"Built v2/bank_manifest.json ({len(subjects_meta)} subjects, {total_q} Qs).")


def sync_master_config_manifest():
    """Keep master_config.json manifest.files, file_hashes & total_questions synced with root *_questions.json."""
    mc_path = os.path.join(REPO_DIR, "master_config.json")
    if not os.path.exists(mc_path):
        return

    with open(mc_path, encoding="utf-8") as f:
        mc = json.load(f)

    files_counts = {}
    file_hashes = {}
    total_q = 0

    for root_fn in sorted(FILE_TO_SUBJ.keys()):
        fp = os.path.join(REPO_DIR, root_fn)
        if not os.path.exists(fp):
            continue
        raw_bytes = open(fp, "rb").read()
        file_hashes[root_fn] = hashlib.sha256(raw_bytes).hexdigest()
        raw = json.loads(raw_bytes.decode("utf-8"))
        qs = raw if isinstance(raw, list) else raw.get("questions", [])
        count = len(qs)
        files_counts[root_fn] = count
        total_q += count

    manifest = mc.get("manifest")
    if not isinstance(manifest, dict):
        manifest = {}

    old_files = manifest.get("files", {})
    old_hashes = manifest.get("file_hashes", {})
    old_total = mc.get("total_questions")
    has_stray_keys = any(k.endswith("_questions.json") for k in manifest.keys())

    if (
        old_files == files_counts
        and old_hashes == file_hashes
        and old_total == total_q
        and manifest.get("total_questions") == total_q
        and not has_stray_keys
    ):
        print("master_config.json manifest already up-to-date.")
        return

    now_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    # Rebuild manifest cleanly (strips any stray *_questions.json keys outside 'files')
    mc["manifest"] = {
        "total_questions": total_q,
        "files": files_counts,
        "file_hashes": file_hashes,
    }
    mc["total_questions"] = total_q
    mc["last_updated"] = now_iso
    mc["last_sync"] = now_iso
    if isinstance(mc.get("home_config"), dict):
        badges = mc["home_config"].get("badges")
        if isinstance(badges, dict) and isinstance(badges.get("subject_bank"), dict):
            badges["subject_bank"]["tag"] = f"{total_q:,}"

    with open(mc_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(mc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"Updated master_config.json manifest ({len(files_counts)} files, {total_q} total Qs).")


def build_sqlite_pack():
    """Rebuild questions_pack.sqlite.gz and content_manifest.json from v2/subjects/*.json if content changed."""
    gz_path = os.path.join(REPO_DIR, "questions_pack.sqlite.gz")
    cm_path = os.path.join(REPO_DIR, "content_manifest.json")
    hc_path = os.path.join(REPO_DIR, "high_court_mock_01.json")

    subj_files = sorted(glob.glob(os.path.join(V2_SUBJECTS_DIR, "*.json")))
    if not subj_files:
        return

    # Compute deterministic content fingerprint of all rows before rebuilding
    row_fingerprints = []
    rows_to_insert = []
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for fp in subj_files:
        subj_id = os.path.splitext(os.path.basename(fp))[0]
        raw = json.load(open(fp, "r", encoding="utf-8"))
        qs = raw if isinstance(raw, list) else raw.get("questions", [])
        for q in qs:
            opts = q.get("options", [])
            ci = q.get("correctIndex", 0)
            ca = opts[ci] if isinstance(opts, list) and isinstance(ci, int) and 0 <= ci < len(opts) else ""
            ed = q.get("extra_data")
            ed_str = json.dumps(ed, ensure_ascii=False, sort_keys=True) if isinstance(ed, (dict, list)) else (ed or "{}")
            opts_str = json.dumps(opts, ensure_ascii=False)
            uid = str(q.get("uuid") or "").strip()
            q_txt = q.get("question") or ""
            exp = q.get("explanation") or ""
            diff = q.get("difficulty") or "medium"
            topic = q.get("topic") or ""
            qtype = q.get("questionType") or "mcq"
            marks = float(q.get("marks") or 1.0)
            neg = float(q.get("negativeMarks") or 0.25)
            row_fingerprints.append(f"{uid}|{subj_id}|{q_txt}|{opts_str}|{ca}|{exp}|{ed_str}")
            rows_to_insert.append((
                uid, "generic", "generic", subj_id, q_txt, None, qtype,
                opts_str, ca, exp, diff, topic, marks, neg, 60, ed_str,
                0, 0, 1, 1, now_iso, "cdn"
            ))

    if os.path.exists(hc_path):
        hc_raw = json.load(open(hc_path, "r", encoding="utf-8"))
        for q in hc_raw.get("questions", []):
            opts = q.get("options", [])
            ci = q.get("correctIndex", 0)
            ca = opts[ci] if isinstance(opts, list) and isinstance(ci, int) and 0 <= ci < len(opts) else ""
            ed = q.get("extra_data")
            ed_str = json.dumps(ed, ensure_ascii=False, sort_keys=True) if isinstance(ed, (dict, list)) else (ed or "{}")
            opts_str = json.dumps(opts, ensure_ascii=False)
            uid = str(q.get("uuid") or "").strip()
            q_txt = q.get("question") or ""
            exp = q.get("explanation") or ""
            row_fingerprints.append(f"{uid}|high_court_clerk|{q_txt}|{opts_str}|{ca}|{exp}|{ed_str}")
            rows_to_insert.append((
                uid, "uk_high_court_clerk", "high_court_clerk", "high_court_clerk",
                q_txt, None, q.get("questionType") or "mcq", opts_str, ca, exp,
                q.get("difficulty") or "medium", q.get("topic") or "",
                float(q.get("marks") or 1.0), float(q.get("negativeMarks") or 0.25),
                60, ed_str, 0, 0, 1, 1, now_iso, "cdn"
            ))

    content_sig = hashlib.sha256("\n".join(row_fingerprints).encode("utf-8")).hexdigest()
    old_cm = json.load(open(cm_path, "r", encoding="utf-8")) if os.path.exists(cm_path) else {}
    if old_cm.get("content_signature") == content_sig and os.path.exists(gz_path):
        print("questions_pack.sqlite.gz content unchanged; skipping rebuild.")
        return

    temp_db = os.path.join(REPO_DIR, "_temp_pack.sqlite")
    if os.path.exists(temp_db):
        os.remove(temp_db)

    conn = sqlite3.connect(temp_db)
    cur = conn.cursor()
    cur.execute("""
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
            marks REAL DEFAULT 1,
            negative_marks REAL DEFAULT 0.25,
            time_weight REAL DEFAULT 1.0,
            extra_data TEXT,
            is_premium INTEGER DEFAULT 0,
            is_bookmarked INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            version TEXT,
            last_sync TEXT,
            source TEXT DEFAULT 'cdn'
        )
    """)
    cur.executemany("""
        INSERT OR REPLACE INTO questions (
            uuid, exam_id, post_id, subject_id,
            question_text, question_text_hindi, question_type,
            options_json, correct_answer, explanation,
            difficulty, topic, marks, negative_marks,
            time_weight, extra_data, is_premium, is_bookmarked,
            is_active, version, last_sync, source
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, rows_to_insert)
    cur.execute("CREATE INDEX idx_q_subject ON questions(subject_id)")
    cur.execute("CREATE INDEX idx_q_topic ON questions(topic)")
    cur.execute("CREATE INDEX idx_q_difficulty ON questions(difficulty)")
    cur.execute("CREATE INDEX idx_q_uuid ON questions(uuid)")
    conn.commit()
    breakdown = dict(cur.execute("SELECT subject_id, COUNT(*) FROM questions GROUP BY subject_id ORDER BY subject_id").fetchall())
    total_q = sum(breakdown.values())
    conn.execute("VACUUM")
    conn.close()

    raw_size = os.path.getsize(temp_db)
    with open(temp_db, "rb") as f_in, gzip.open(gz_path, "wb", compresslevel=9) as f_out:
        shutil.copyfileobj(f_in, f_out)
    os.remove(temp_db)

    comp_bytes = open(gz_path, "rb").read()
    comp_size = len(comp_bytes)
    sha256 = hashlib.sha256(comp_bytes).hexdigest()

    new_ver = int(old_cm.get("content_version", 72)) + 1
    new_cm = {
        "content_version": new_ver,
        "total_questions": total_q,
        "raw_size_bytes": raw_size,
        "compressed_size_bytes": comp_size,
        "sha256": sha256,
        "content_signature": content_sig,
        "pack_filename": "questions_pack.sqlite.gz",
        "subject_breakdown": breakdown,
        "generated_at": now_iso,
    }
    with open(cm_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(new_cm, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"Rebuilt questions_pack.sqlite.gz v{new_ver}: {total_q} Qs, sha256={sha256[:12]}")


if __name__ == "__main__":
    bootstrap_v2_from_legacy()
    build_sqlite_pack()
    validate_and_build_mocks()
    build_bank_manifest()
    sync_master_config_manifest()
