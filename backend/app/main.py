from __future__ import annotations

import shutil
import uuid
import zipfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .document_formatter import find_libreoffice, process_document
from .settings_store import SettingsStore


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
OUTPUT_DIR = DATA_DIR / "outputs"
SETTINGS_PATH = DATA_DIR / "settings.json"

store = SettingsStore(SETTINGS_PATH)
jobs: dict[str, dict[str, Any]] = {}

app = FastAPI(title="Word 文档格式规范化工具")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "libreoffice": bool(find_libreoffice())}


@app.get("/api/settings")
def get_settings() -> dict[str, Any]:
    return store.read()


@app.put("/api/settings")
def put_settings(settings: dict[str, Any]) -> dict[str, Any]:
    return store.write(settings)


@app.post("/api/format")
async def format_files(files: list[UploadFile] = File(...)) -> dict[str, Any]:
    if not files:
        raise HTTPException(status_code=400, detail="请至少上传一个 Word 文件。")

    job_id = uuid.uuid4().hex
    job_dir = OUTPUT_DIR / job_id
    input_dir = UPLOAD_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    input_dir.mkdir(parents=True, exist_ok=True)

    job = {"job_id": job_id, "status": "processing", "files": [], "download_url": f"/api/jobs/{job_id}/download"}
    jobs[job_id] = job
    settings = store.read()

    for upload in files:
        item = {"name": upload.filename, "status": "processing", "output_name": None, "error": None}
        job["files"].append(item)
        try:
            extension = Path(upload.filename or "").suffix.lower()
            if extension not in {".docx", ".doc"}:
                raise RuntimeError("仅支持 .docx 和 .doc 文件。")
            safe_name = Path(upload.filename or f"{uuid.uuid4().hex}{extension}").name
            source = input_dir / safe_name
            with source.open("wb") as file:
                shutil.copyfileobj(upload.file, file)
            output = process_document(source, job_dir, settings)
            item["status"] = "completed"
            item["output_name"] = output.name
        except Exception as exc:
            item["status"] = "failed"
            item["error"] = str(exc)
        finally:
            await upload.close()

    job["status"] = "completed" if any(item["status"] == "completed" for item in job["files"]) else "failed"
    _prepare_download(job_id)
    return job


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> dict[str, Any]:
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="未找到处理任务。")
    return job


@app.get("/api/jobs/{job_id}/download")
def download_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="未找到处理任务。")
    download_path = Path(job["download_path"])
    if not download_path.exists():
        raise HTTPException(status_code=404, detail="下载文件不存在。")
    media_type = "application/zip" if download_path.suffix == ".zip" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return FileResponse(download_path, filename=download_path.name, media_type=media_type)


def _prepare_download(job_id: str) -> None:
    job = jobs[job_id]
    job_dir = OUTPUT_DIR / job_id
    completed = [item for item in job["files"] if item["status"] == "completed" and item["output_name"]]
    if not completed:
        job["download_path"] = str(job_dir)
        return
    if len(completed) == 1:
        job["download_path"] = str(job_dir / completed[0]["output_name"])
        return

    zip_path = job_dir / "formatted_documents.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for item in completed:
            output_path = job_dir / item["output_name"]
            archive.write(output_path, arcname=item["output_name"])
    job["download_path"] = str(zip_path)
