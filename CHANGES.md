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
