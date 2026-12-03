# Changes

## Part 2: Bug Fixes

1. **Server fails to start (`ModuleNotFoundError: No module named 'docx_tpl'`)**
   - **Where:** `app/services.py` (module import)
   - **Why:** Package name typo: `docx_tpl` instead of `docxtpl`.
   - **How:** Changed the import to `from docxtpl import DocxTemplate`.

2. **Applicant data leaks between `/generate` requests**
   - **Where:** `app/services.py` (`build_context`)
   - **Why:** `context={}` used a mutable default dictionary, so optional keys such as `remarks` persisted across subsequent calls.
   - **How:** Changed the default to `context=None` and initialized a fresh dictionary inside `build_context` when `context is None`.

3. **Request without `address` crashes the server**
   - **Where:** `app/services.py` (`build_context`)
   - **Why:** `data["address"].strip()` raised `AttributeError` when `address` was `None`.
   - **How:** Changed to `(data.get("address") or "").strip()`.

4. **Document total is too small and suffers from floating-point inaccuracy**
   - **Where:** `app/utils.py` (`calculate_total`)
   - **Why:** `range(len(items) - 1)` skipped the last item, and summing raw `float` values caused IEEE-754 precision errors (e.g., `0.1 + 0.2 != 0.3`).
   - **How:** Summed all items using `Decimal(str(item["amount"]))` and converted the exact result back to `float`.

5. **Amounts lose decimal digits (paisa)**
   - **Where:** `app/utils.py` (`format_amount`)
   - **Why:** `f"{int(amount):,}"` truncated the fractional part by casting to `int`.
   - **How:** Formatted with `f"{Decimal(str(amount)):,.2f}"` to preserve two decimal places with comma grouping.

6. **Date on the document is wrong (`03/00/2026`)**
   - **Where:** `app/utils.py` (`format_date`)
   - **Why:** `strftime("%d/%M/%Y")` used `%M` (minutes) instead of `%m` (month).
   - **How:** Changed the format string to `"%d/%m/%Y"`.

7. **Bangla names and duplicate names overwrite each other's files**
   - **Where:** `app/utils.py` (`safe_filename`)
   - **Why:** `re.sub(r"[^A-Za-z0-9]+", "_", ...)` stripped all non-ASCII characters (leaving `".docx"` for Bangla names) and added no uniqueness suffix.
   - **How:** Added a `"document"` fallback when the sanitized name is empty and appended a short `uuid4().hex[:8]` suffix so every generated file is non-empty and unique.

8. **`/documents` mixes up `applicant_name` and `file_path`**
   - **Where:** `app/db.py` (`save_document`)
   - **Why:** The `INSERT` parameter tuple passed `(file_path, applicant_name, ...)` in reverse order relative to `(applicant_name, file_path, ...)`.
   - **How:** Fixed the parameter order to `(applicant_name, file_path, total_amount, datetime.now().isoformat())`.

9. **SQL injection and crash on apostrophes in `search_documents`**
   - **Where:** `app/db.py` (`search_documents`)
   - **Why:** Direct f-string SQL interpolation (`LIKE '%{name}%'`) broke on names containing single quotes (e.g., `"Sean O'Brien"`) and exposed SQL injection.
   - **How:** Switched to a parameterized query with `(f"%{name}%",)`.

10. **Amount column in the Word fee table is empty**
    - **Where:** `templates/application_template.docx` (`word/document.xml`)
    - **Why:** The template used the misspelled placeholder `{{ item.amount_dispaly }}` instead of `{{ item.amount_display }}`.
    - **How:** Updated the placeholder in `word/document.xml` to `{{ item.amount_display }}`.

## Part 3: Extensions

1. **Optional `reference_number`**
   - **Where:** `app/models.py` (`ApplicationRequest`), `app/services.py` (`build_context`), `templates/application_template.docx`
   - **What:** Added optional `reference_number`. When provided, `Reference No: <value>` is rendered directly under `Applicant Name` via `{%p if reference_number %}` so omitted/empty values leave no blank line or `"None"`.

2. **Optional `currency` (default `"BDT"`)**
   - **Where:** `app/models.py` (`ApplicationRequest`), `app/services.py` (`build_context`), `app/main.py` (`generate`), `templates/application_template.docx`
   - **What:** Added optional `currency` defaulting to `"BDT"`. Rendered `{{ currency }} {{ item.amount_display }}` and `{{ currency }} {{ total_display }}` in the document while keeping `amount_display` and `total_display` numeric-only for backwards compatibility with existing unit tests.

3. **Input validation**
   - **Where:** `app/models.py` (`Item`, `ApplicationRequest`)
   - **What:** Added `Field` constraints (`min_length=1` on `applicant_name`, `description`, `items`, `currency`; `gt=0` on `amount`; `application_date: date = Field(le=date.today())`) so invalid dates (e.g., `2026-02-30`), future dates, empty items, or non-positive amounts return HTTP 422 instead of HTTP 500.

4. **Monthly report & automatic legacy DB migration**
   - **Where:** `app/db.py` (`init_db`, `save_document`, `get_monthly_report`), `app/main.py` (`generate`, `monthly_report`)
   - **What:** Added `application_date` column to `documents`. On startup, `init_db()` inspects `PRAGMA table_info(documents)` and automatically adds `application_date` and backfills it from `substr(created_at, 1, 10)` for legacy databases without losing existing records. Added `GET /reports/monthly?year=...` using SQL `GROUP BY`, `COUNT(*)`, and `ROUND(SUM(total_amount), 2)`.

5. **Document download endpoint**
   - **Where:** `app/main.py` (`download_document`)
   - **What:** Added `GET /documents/{doc_id}/download` returning the `.docx` via `FileResponse`, or HTTP 404 if the record ID or file on disk does not exist.

## Bonus

1. **Optional PDF conversion**
   - **Where:** `app/main.py` (`generate`)
   - **What:** Added `include_pdf: bool = False` query parameter on `POST /generate`; when enabled, calls `convert_to_pdf(file_path)` and returns `"pdf_path"` in the response (`None` if LibreOffice is unavailable).

2. **AI summary**
   - **Where:** `app/services.py` (`generate_summary`, `build_context`), `templates/application_template.docx`
   - **What:** Added `Summary: {{ summary }}` to the template. `generate_summary()` reads `OPENAI_API_KEY` or `GEMINI_API_KEY` from the environment (never hardcoded) and falls back to a deterministic summary when no key is set or a request fails.

3. **Legacy database data quality repair**
   - **Where:** `scripts/repair_legacy_db.py`
   - **What:** `sample_data/legacy_documents.db` contains three legacy data bugs: (a) `applicant_name` and `file_path` are swapped in all 6 rows, (b) row 4 has an empty Bangla filename `output/.docx`, and (c) row 5 has floating-point noise `0.30000000000000004` in `total_amount`. Added an idempotent repair script (`--dry-run` supported, creates a `.bak` backup before writing) that fixes all three issues safely.
