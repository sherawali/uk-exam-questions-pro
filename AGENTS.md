# Devbhoomi Guru Question Bank Rules

1. **Canonical Editable Files:**
   - Edit ONLY `v2/subjects/*.json` and `v2/mocks/**/*.json`.
   - Do NOT manually edit `v2/bank_manifest.json`, `v2/mocks_index.json`, `master_config.json`, `content_manifest.json`, `questions_pack.sqlite.gz`, or `ukpsc_real_pyq_papers.json`. CI (`scripts/autopilot_build.py`) rebuilds and mirrors them automatically on merge to `main`.
2. **Never Use `[skip ci]`:**
   - Never include `[skip ci]` in commit messages or PR titles; skipping CI leaves Cloudflare Pages and `questions_pack.sqlite.gz` stale.
3. **Strict Canonical Question Schema:**
   - `uuid`: Non-empty unique string (UUID v4).
   - `question`: Non-empty Devanagari Hindi string (no `[[n]]`, no invisible `\u200b`/`\u200c`/`\u200d`, no markdown `**`).
   - `options`: Array of exactly 4 non-empty strings. Keep `"उपर्युक्त सभी"` / `"इनमें से कोई नहीं"` at index 3 and `"1 और 2 दोनों"` at index 2.
   - `correctIndex`: Integer `0..3` (0-based). Must match `options[correctIndex]` and `extra_data.options_en[correctIndex]`.
   - `explanation`: Non-empty Hindi explanation matching `correctIndex`.
   - `extra_data`: `{ "question_en": "...", "options_en": [4 strings], "explanation_en": "..." }`.
4. **Validation Before PR:**
   - Run `python scripts/audit_question_content.py --pr` before opening a PR.
