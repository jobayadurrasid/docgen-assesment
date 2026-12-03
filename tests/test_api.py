import json
import shutil
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from app import db, services
from app.main import app

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"


def test_generate_and_list_documents(tmp_path, monkeypatch):
    db_file = tmp_path / "test.db"
    out_dir = tmp_path / "output"
    db.init_db(db_file)

    monkeypatch.setattr(db, "DB_PATH", db_file)
    monkeypatch.setattr(services, "OUTPUT_DIR", out_dir)

    client = TestClient(app)
    resp = client.post(
        "/generate",
        json={
            "applicant_name": "Rahim Uddin",
            "address": "Dhaka",
            "application_date": "2026-12-03",
            "is_priority": True,
            "items": [
                {"description": "Application fee", "amount": 1500},
                {"description": "Verification", "amount": 2500.5},
            ],
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == "BDT 4,000.50"

    generated_path = Path(body["file_path"])
    assert generated_path.exists()
    with zipfile.ZipFile(generated_path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    assert "BDT 2,500.50" in xml
    assert "BDT 4,000.50" in xml
    assert "03/12/2026" in xml
    assert "Reference No:" not in xml
    assert "None" not in xml

    docs = client.get("/documents").json()
    assert len(docs) == 1
    assert docs[0]["applicant_name"] == "Rahim Uddin"
    assert docs[0]["file_path"] == str(generated_path)
    assert docs[0]["application_date"] == "2026-12-03"


def test_generate_with_reference_number_and_currency(tmp_path, monkeypatch):
    db_file = tmp_path / "test.db"
    out_dir = tmp_path / "output"
    db.init_db(db_file)

    monkeypatch.setattr(db, "DB_PATH", db_file)
    monkeypatch.setattr(services, "OUTPUT_DIR", out_dir)

    payload = json.loads((SAMPLE_DIR / "request_new_fields.json").read_text())
    client = TestClient(app)
    resp = client.post("/generate", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == "USD 40.75"

    with zipfile.ZipFile(body["file_path"]) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    assert "Reference No: YASS-2026-0142" in xml
    assert "USD 15.00" in xml
    assert "USD 40.75" in xml


def test_generate_rejects_invalid_inputs_with_422(tmp_path, monkeypatch):
    db_file = tmp_path / "test.db"
    out_dir = tmp_path / "output"
    db.init_db(db_file)

    monkeypatch.setattr(db, "DB_PATH", db_file)
    monkeypatch.setattr(services, "OUTPUT_DIR", out_dir)

    client = TestClient(app)

    invalid_payload = json.loads((SAMPLE_DIR / "request_invalid.json").read_text())
    assert client.post("/generate", json=invalid_payload).status_code == 422

    # Future date
    resp = client.post(
        "/generate",
        json={
            "applicant_name": "Future User",
            "application_date": "2099-01-01",
            "items": [{"description": "Fee", "amount": 100}],
        },
    )
    assert resp.status_code == 422

    # Empty items
    resp = client.post(
        "/generate",
        json={
            "applicant_name": "No Items",
            "application_date": "2026-12-03",
            "items": [],
        },
    )
    assert resp.status_code == 422


def test_legacy_db_migration_and_monthly_report(tmp_path, monkeypatch):
    db_file = tmp_path / "documents.db"
    out_dir = tmp_path / "output"
    shutil.copy2(SAMPLE_DIR / "legacy_documents.db", db_file)

    db.init_db(db_file)
    monkeypatch.setattr(db, "DB_PATH", db_file)
    monkeypatch.setattr(services, "OUTPUT_DIR", out_dir)

    docs = db.list_documents(db_path=db_file)
    assert len(docs) == 6
    assert docs[-1]["application_date"] == "2026-10-05"

    client = TestClient(app)
    payload = json.loads((SAMPLE_DIR / "request_new_fields.json").read_text())
    assert client.post("/generate", json=payload).status_code == 200

    resp = client.get("/reports/monthly", params={"year": 2026})
    assert resp.status_code == 200
    assert resp.json() == [
        {"month": "2026-10", "document_count": 2, "total_amount": 5800.5},
        {"month": "2026-11", "document_count": 3, "total_amount": 5100.3},
        {"month": "2026-12", "document_count": 2, "total_amount": 3240.75},
    ]


def test_download_document_and_404_cases(tmp_path, monkeypatch):
    db_file = tmp_path / "test.db"
    out_dir = tmp_path / "output"
    db.init_db(db_file)

    monkeypatch.setattr(db, "DB_PATH", db_file)
    monkeypatch.setattr(services, "OUTPUT_DIR", out_dir)

    client = TestClient(app)
    assert client.get("/documents/999/download").status_code == 404

    payload = json.loads((SAMPLE_DIR / "request_basic.json").read_text())
    gen = client.post("/generate", json=payload).json()
    dl = client.get(f"/documents/{gen['id']}/download")
    assert dl.status_code == 200
    assert dl.content[:2] == b"PK"

    Path(gen["file_path"]).unlink()
    assert client.get(f"/documents/{gen['id']}/download").status_code == 404


def test_generate_with_optional_pdf_and_summary(tmp_path, monkeypatch):
    db_file = tmp_path / "test.db"
    out_dir = tmp_path / "output"
    db.init_db(db_file)

    monkeypatch.setattr(db, "DB_PATH", db_file)
    monkeypatch.setattr(services, "OUTPUT_DIR", out_dir)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    fake_pdf = out_dir / "fake.pdf"
    monkeypatch.setattr(
        "app.main.convert_to_pdf",
        lambda p: fake_pdf,
    )

    client = TestClient(app)
    payload = json.loads((SAMPLE_DIR / "request_new_fields.json").read_text())
    resp = client.post("/generate?include_pdf=true", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["pdf_path"] == str(fake_pdf)

    with zipfile.ZipFile(body["file_path"]) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    assert "Summary: Nusrat Jahan submitted 2 fee item(s)" in xml


def test_legacy_repair_script_is_idempotent(tmp_path):
    from scripts.repair_legacy_db import repair_database

    db_file = tmp_path / "legacy.db"
    shutil.copy2(SAMPLE_DIR / "legacy_documents.db", db_file)

    first = repair_database(db_file)
    assert first == {"swapped_fields": 6, "empty_filenames": 1, "rounded_totals": 1}

    second = repair_database(db_file)
    assert second == {"swapped_fields": 0, "empty_filenames": 0, "rounded_totals": 0}

    rows = db.list_documents(db_path=db_file)
    by_id = {r["id"]: r for r in rows}
    assert by_id[1]["applicant_name"] == "Tanvir Ahmed"
    assert by_id[1]["file_path"] == "output/Tanvir_Ahmed.docx"
    assert by_id[4]["file_path"] == "output/document_legacy_4.docx"
    assert by_id[5]["total_amount"] == 0.3
