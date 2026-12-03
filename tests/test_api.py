import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from app import db, services
from app.main import app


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
    assert body["total"] == "4,000.50"

    generated_path = Path(body["file_path"])
    assert generated_path.exists()
    with zipfile.ZipFile(generated_path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    assert "2,500.50" in xml
    assert "03/12/2026" in xml

    docs = client.get("/documents").json()
    assert len(docs) == 1
    assert docs[0]["applicant_name"] == "Rahim Uddin"
    assert docs[0]["file_path"] == str(generated_path)
