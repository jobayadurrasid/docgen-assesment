"""Builds the template context and renders the Word document."""

import logging
import os
import shutil
import subprocess
from pathlib import Path

import httpx
from docxtpl import DocxTemplate

from app.utils import calculate_total, format_amount, format_date, safe_filename

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = BASE_DIR / "templates" / "application_template.docx"
OUTPUT_DIR = BASE_DIR / "output"


def _load_dotenv(env_path: Path = BASE_DIR / ".env") -> None:
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key and value:
            os.environ.setdefault(key, value)


_load_dotenv()


def build_context(data):
    """Build the docxtpl template context from an application request dict."""
    items = [
        {**item, "amount_display": format_amount(item["amount"])}
        for item in data["items"]
    ]
    total = calculate_total(data["items"])
    context = {
        "applicant_name": data["applicant_name"].strip(),
        "address": (data.get("address") or "").strip(),
        "application_date": format_date(data["application_date"]),
        "is_priority": bool(data.get("is_priority")),
        "currency": (data.get("currency") or "BDT").strip() or "BDT",
        "items": items,
        "total": total,
        "total_display": format_amount(total),
        "item_count": len(items),
    }
    if data.get("remarks"):
        context["remarks"] = data["remarks"]
    if ref := (data.get("reference_number") or "").strip():
        context["reference_number"] = ref
    context["summary"] = generate_summary(context)
    return context


def generate_summary(context):
    """Generate a short application summary via LLM env key, or deterministic fallback."""
    priority_note = " Priority processing requested." if context.get("is_priority") else ""
    fallback = (
        f"{context['applicant_name']} submitted {context['item_count']} fee item(s) "
        f"totaling {context['currency']} {context['total_display']} "
        f"on {context['application_date']}.{priority_note}"
    )
    prompt = (
        "Write one concise 2-3 sentence summary for an application fee statement:\n"
        f"Applicant: {context['applicant_name']}, Date: {context['application_date']}, "
        f"Items: {context['item_count']}, Total: {context['currency']} {context['total_display']}, "
        f"Priority: {context['is_priority']}."
    )

    if openai_key := os.getenv("OPENAI_API_KEY"):
        openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        try:
            resp = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {openai_key}"},
                json={
                    "model": openai_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 120,
                },
                timeout=10.0,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()
        except Exception as exc:
            logger.warning("OpenAI summary failed, using fallback: %s", exc)
            return fallback

    if gemini_key := os.getenv("GEMINI_API_KEY"):
        gemini_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        try:
            resp = httpx.post(
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{gemini_model}:generateContent",
                headers={"x-goog-api-key": gemini_key},
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=10.0,
            )
            resp.raise_for_status()
            return (
                resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            )
        except Exception as exc:
            logger.warning("Gemini summary failed, using fallback: %s", exc)
            return fallback

    return fallback


def render_document(context):
    """Fill the Word template and save it in the output folder. Returns the path."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    doc = DocxTemplate(str(TEMPLATE_PATH))
    doc.render(context)
    out_path = OUTPUT_DIR / safe_filename(context["applicant_name"])
    doc.save(str(out_path))
    return out_path


def convert_to_pdf(docx_path):
    """Convert a .docx file to PDF with LibreOffice (if installed). Returns the PDF path or None."""
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return None
    subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(Path(docx_path).parent), str(docx_path)],
        check=True,
        capture_output=True,
    )
    pdf_path = Path(docx_path).with_suffix(".pdf")
    return pdf_path if pdf_path.exists() else None
