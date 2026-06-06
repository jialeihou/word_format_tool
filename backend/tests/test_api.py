from pathlib import Path

from docx import Document
from fastapi.testclient import TestClient

from app.document_formatter import DEFAULT_SETTINGS
from app.main import app


client = TestClient(app)


def _write_docx(path: Path, paragraphs: list[str]) -> None:
    document = Document()
    for text in paragraphs:
        document.add_paragraph(text)
    document.save(path)


def test_settings_round_trip():
    response = client.get("/api/settings")
    assert response.status_code == 200
    payload = response.json()
    assert payload["styles"]["title"]["font"] == "方正小标宋简体"

    try:
        changed = payload.copy()
        changed["styles"]["body"]["line_spacing_pt"] = 30
        put_response = client.put("/api/settings", json=changed)
        assert put_response.status_code == 200
        assert put_response.json()["styles"]["body"]["line_spacing_pt"] == 30
    finally:
        client.put("/api/settings", json=DEFAULT_SETTINGS)


def test_batch_format_docx_returns_downloadable_zip(tmp_path: Path):
    first = tmp_path / "first.docx"
    second = tmp_path / "second.docx"
    _write_docx(first, ["关于测试的通知", "一、安排", "这是正文。"])
    _write_docx(second, ["会议纪要", "（1）事项", "正文。"])

    with first.open("rb") as first_file, second.open("rb") as second_file:
        response = client.post(
            "/api/format",
            files=[
                (
                    "files",
                    (
                        first.name,
                        first_file,
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    ),
                ),
                (
                    "files",
                    (
                        second.name,
                        second_file,
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    ),
                ),
            ],
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert len(payload["files"]) == 2
    assert all(item["status"] == "completed" for item in payload["files"])

    job_id = payload["job_id"]
    job_response = client.get(f"/api/jobs/{job_id}")
    assert job_response.status_code == 200
    assert job_response.json()["status"] == "completed"

    download_response = client.get(f"/api/jobs/{job_id}/download")
    assert download_response.status_code == 200
    assert download_response.headers["content-type"] == "application/zip"
