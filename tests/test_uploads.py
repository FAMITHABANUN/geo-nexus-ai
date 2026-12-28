
"""16-19: invalid, oversized, encrypted, malformed and cleanup behaviour,
plus the early size guard."""

import asyncio

import pytest
from fastapi import HTTPException

from backend import main
from backend.auth.models import AnalysisRecord, UserRole
from backend.models import ExtractedFact
from backend.auth import database
from backend.upload_security import (
    MAX_UPLOAD_SIZE, UploadLimitMiddleware, get_safe_filename,
    remove_stale_temp_files,
)
from sqlalchemy.orm import Session

from conftest import (
    REPORT_DIR, UPLOAD_DIR, auth, make_blank_pdf, make_encrypted_pdf,
    make_pdf, make_user, pdf_files, token_for,
)

ENDPOINTS = ["/upload-document", "/extract-text", "/analyze-document"]


@pytest.fixture()
def geo(client):
    make_user("geo@example.com", UserRole.GEOLOGIST)
    return client, auth(token_for(client, "geo@example.com"))


def post(geo, path, name, content, ctype="application/pdf"):
    client, headers = geo
    return client.post(path, headers=headers,
                       files={"file": (name, content, ctype)})


@pytest.mark.parametrize("path", ENDPOINTS)
def test_non_pdf_extension_is_rejected(geo, path):
    response = post(geo, path, "notes.txt", make_pdf(), "text/plain")
    assert response.status_code == 400
    assert pdf_files(UPLOAD_DIR) == []


@pytest.mark.parametrize("path", ENDPOINTS)
@pytest.mark.parametrize("content,label", [
    (b"", "empty"),
    (b"just some text, not a pdf at all", "text"),
    (b"\x89PNG\r\n\x1a\n" + b"0" * 500, "png"),
    (b"%PDF-1.7\n" + b"garbage" * 100, "header-only garbage"),
    (make_pdf()[:300], "truncated"),
    (b"MZ" + b"\x00" * 200 + b"%PDF-", "exe with pdf marker late"),
])
def test_invalid_or_malformed_pdfs_are_rejected_and_cleaned_up(
        geo, path, content, label):
    response = post(geo, path, "doc.pdf", content)

    assert response.status_code == 400, label
    assert response.json()["detail"]
    assert pdf_files(UPLOAD_DIR) == [], label
    assert pdf_files(REPORT_DIR) == [], label


@pytest.mark.parametrize("path", ENDPOINTS)
def test_encrypted_pdf_is_rejected(geo, path):
    response = post(geo, path, "locked.pdf", make_encrypted_pdf())

    assert response.status_code == 400
    assert "ncrypted" in response.json()["detail"]
    assert pdf_files(UPLOAD_DIR) == []


def test_pdf_over_page_limit_is_rejected(geo, monkeypatch):
    monkeypatch.setattr("document_processing.pdf_reader.MAX_PDF_PAGES", 3)

    response = post(geo, "/upload-document", "long.pdf",
                    make_blank_pdf(pages=4))

    assert response.status_code == 400
    assert "page count" in response.json()["detail"]
    assert pdf_files(UPLOAD_DIR) == []


@pytest.mark.parametrize("path", ENDPOINTS)
def test_oversized_upload_is_rejected_with_413(geo, path):
    big = b"%PDF-1.4\n" + b"0" * (MAX_UPLOAD_SIZE + 1024)

    response = post(geo, path, "big.pdf", big)

    assert response.status_code == 413
    assert pdf_files(UPLOAD_DIR) == []


def test_upload_exactly_at_limit_is_not_a_size_error(geo, monkeypatch):
    # A valid small PDF padded after %%EOF up to exactly 10 MB.
    content = make_pdf()
    content += b"\n%" + b"0" * (MAX_UPLOAD_SIZE - len(content) - 2)
    assert len(content) == MAX_UPLOAD_SIZE

    response = post(geo, "/upload-document", "edge.pdf", content)

    assert response.status_code == 200
    assert response.json()["file_size_bytes"] == MAX_UPLOAD_SIZE


def test_valid_upload_is_stored_under_a_server_generated_name(geo):
    response = post(geo, "/upload-document", "../../evil name.pdf", make_pdf())

    assert response.status_code == 200
    body = response.json()
    assert body["filename"] == "evil name.pdf"
    stored = pdf_files(UPLOAD_DIR)
    assert stored == [body["stored_filename"]]
    assert len(stored[0]) == 36 and "evil" not in stored[0]
    assert "/" not in response.text.replace("application/pdf", "")


def test_extract_text_returns_text_and_removes_temp_file(geo):
    response = post(geo, "/extract-text", "a.pdf", make_pdf())

    assert response.status_code == 200
    assert "Karur" in response.json()["extracted_text"]
    assert pdf_files(UPLOAD_DIR) == []


def test_pdf_without_text_keeps_existing_behaviour_with_warnings(geo):
    # Existing behaviour is preserved: a text-less (scanned) PDF is still
    # analysed and flagged with validation warnings. OCR is Phase 2.
    response = post(geo, "/analyze-document", "scan.pdf", make_blank_pdf())

    assert response.status_code == 200
    body = response.json()
    assert body["validation_status"] == "Warnings Found"
    assert body["validation_issues"]
    assert all(v is None for v in body["geological_information"].values())


def test_blank_extraction_result_returns_clean_422(geo, monkeypatch):
    monkeypatch.setattr(main, "extract_text_from_pdf", lambda path: "   ")

    response = post(geo, "/analyze-document", "scan.pdf", make_pdf())

    assert response.status_code == 422
    assert "OCR" in response.json()["detail"]
    assert pdf_files(UPLOAD_DIR) == [] and pdf_files(REPORT_DIR) == []


def test_encrypted_or_unreadable_pdf_at_extraction_returns_422_not_500(
        geo, monkeypatch):
    def refuse(path):
        raise ValueError("The PDF document could not be read safely.")

    monkeypatch.setattr(main, "extract_text_from_pdf", refuse)

    for path in ("/extract-text", "/analyze-document"):
        response = post(geo, path, "a.pdf", make_pdf())
        assert response.status_code == 422, path
        assert pdf_files(UPLOAD_DIR) == []


def test_failure_after_report_generation_leaves_no_orphan_report(
        client, lenient_client, monkeypatch):
    make_user("geo@example.com", UserRole.GEOLOGIST)
    headers = auth(token_for(client, "geo@example.com"))

    import re
    monkeypatch.setattr(main, "REPORT_ID_PATTERN", re.compile(r"^never$"))

    response = lenient_client.post(
        "/analyze-document", headers=headers,
        files={"file": ("a.pdf", make_pdf(), "application/pdf")})

    assert response.status_code == 500
    assert response.json()["detail"] == "An internal error occurred."
    assert "request_id" in response.json()
    assert "REPORT" not in response.text.upper().replace("REQUEST_ID", "")
    assert pdf_files(UPLOAD_DIR) == []
    assert pdf_files(REPORT_DIR) == []


def test_database_save_failure_removes_generated_report(client, monkeypatch):
    make_user("geo@example.com", UserRole.GEOLOGIST)
    headers = auth(token_for(client, "geo@example.com"))

    from sqlalchemy.exc import OperationalError

    def failing_commit(self):
        raise OperationalError(
            "INSERT INTO secret_table", {}, Exception("disk I/O error"))

    monkeypatch.setattr(Session, "commit", failing_commit)

    response = client.post(
        "/analyze-document", headers=headers,
        files={"file": ("a.pdf", make_pdf(), "application/pdf")})
    monkeypatch.undo()

    assert response.status_code == 500
    assert "secret_table" not in response.text
    assert "disk I/O" not in response.text
    assert pdf_files(UPLOAD_DIR) == []
    assert pdf_files(REPORT_DIR) == []
    with Session(database.engine) as session:
        assert session.query(AnalysisRecord).count() == 0


def test_successful_analysis_persists_record_report_and_leaks_no_paths(geo):
    response = post(geo, "/analyze-document", "survey.pdf", make_pdf())

    assert response.status_code == 200
    body = response.json()
    assert "report_pdf" not in body
    assert str(REPORT_DIR) not in response.text
    assert str(UPLOAD_DIR) not in response.text
    assert body["geological_information"]["location"] == "Karur, Tamil Nadu"
    assert body["geological_information"]["borehole_id"] == "BH-KR-001"
    assert body["ai_analysis"]["success"] is True
    assert body["analysis_id"] > 0
    assert body["advanced_facts"]["total_facts"] > 0
    assert body["advanced_facts"]["pending_review"] == body["advanced_facts"]["total_facts"]
    assert any(
        fact["category"] == "borehole_id" and fact["value"] == "BH-KR-001"
        for fact in body["advanced_facts"]["items"]
    )
    with Session(database.engine) as session:
        persisted = session.query(ExtractedFact).filter_by(
            analysis_id=body["analysis_id"]
        ).all()
        assert len(persisted) == body["advanced_facts"]["total_facts"]
        assert session.query(AnalysisRecord).filter_by(
            id=body["analysis_id"]
        ).one().geological_information["location"] == "Karur, Tamil Nadu"

    client, headers = geo
    facts_response = client.get(
        f"/analysis/{body['analysis_id']}/facts", headers=headers
    )
    assert facts_response.status_code == 200
    assert facts_response.json()["total_facts"] == len(persisted)
    assert pdf_files(UPLOAD_DIR) == []
    assert pdf_files(REPORT_DIR) == [
        f"geological_report_{body['report_id']}.pdf"]

    download = client.get(body["report_download_url"], headers=headers)
    assert download.status_code == 200
    assert download.headers["content-type"] == "application/pdf"
    assert download.content.startswith(b"%PDF-")


# ------------------------------------------------- unit-level guards

def test_get_safe_filename():
    assert get_safe_filename("../../etc/passwd.pdf") == "passwd.pdf"
    assert get_safe_filename("C:\\Users\\me\\scan.PDF") == "scan.PDF"
    assert get_safe_filename("a\x00b\r\n.pdf") == "ab.pdf"
    assert get_safe_filename(None) == "document.pdf"
    assert get_safe_filename("..") == "document.pdf"
    long_name = get_safe_filename("x" * 1000 + ".pdf")
    assert len(long_name) == 200 and long_name.endswith(".pdf")


def test_stale_temp_files_are_removed_but_fresh_ones_kept(tmp_path):
    import os
    import time

    old, fresh, other = (
        tmp_path / "processing_old.pdf",
        tmp_path / "processing_new.pdf",
        tmp_path / "keep.pdf",
    )
    for path in (old, fresh, other):
        path.write_bytes(b"x")

    stamp = time.time() - 7200
    os.utime(old, (stamp, stamp))
    os.utime(other, (stamp, stamp))

    remove_stale_temp_files(tmp_path, max_age_seconds=3600)

    assert not old.exists() and fresh.exists() and other.exists()


def run_asgi(middleware, headers, body_chunks, method="POST",
             path="/upload-document"):
    sent = []
    queue = list(body_chunks)

    async def receive():
        if queue:
            chunk = queue.pop(0)
            return {
                "type": "http.request",
                "body": chunk,
                "more_body": bool(queue),
            }
        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    # ASGI requires lowercase header names.
    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "headers": [
            (key.lower().encode(), value.encode())
            for key, value in headers.items()
        ],
    }

    async def go():
        await middleware(scope, receive, send)

    asyncio.run(go())
    return sent


def test_middleware_rejects_unauthenticated_before_reading_body():
    reads = []

    async def app(scope, receive, send):
        reads.append("app")

    sent = run_asgi(
        UploadLimitMiddleware(app),
        {},
        [b"x" * 10],
    )

    assert sent[0]["status"] == 401
    assert not reads


def test_middleware_rejects_declared_oversize_without_calling_app(geo):
    _, auth_headers = geo
    headers = {
        **auth_headers,
        "content-length": "1001",
    }
    called = []

    async def app(scope, receive, send):
        called.append(1)

    sent = run_asgi(
        UploadLimitMiddleware(app, max_body=1000),
        headers,
        [b""],
    )

    assert sent[0]["status"] == 413
    assert not called


def test_middleware_rejects_invalid_content_length(geo):
    _, auth_headers = geo
    headers = {
        **auth_headers,
        "content-length": "-5",
    }

    async def app(scope, receive, send):
        raise AssertionError("must not be reached")

    sent = run_asgi(
        UploadLimitMiddleware(app),
        headers,
        [b""],
    )

    assert sent[0]["status"] == 400


def test_middleware_aborts_chunked_bodies_that_exceed_the_limit(geo):
    _, auth_headers = geo

    async def app(scope, receive, send):
        while True:
            message = await receive()
            if not message.get("more_body"):
                break

    with pytest.raises(HTTPException) as caught:
        run_asgi(
            UploadLimitMiddleware(app, max_body=100),
            auth_headers,
            [b"x" * 60, b"x" * 60],
        )

    assert caught.value.status_code == 413


def test_middleware_ignores_other_paths_and_methods():
    called = []

    async def app(scope, receive, send):
        called.append(scope["path"])

    mw = UploadLimitMiddleware(app, max_body=10)
    run_asgi(mw, {}, [b""], path="/reports")
    run_asgi(mw, {}, [b""], method="GET")

    assert called == ["/reports", "/upload-document"]


def test_analysis_facts_are_not_visible_to_another_user(client):
    make_user("owner@example.com", UserRole.GEOLOGIST)
    make_user("other@example.com", UserRole.GEOLOGIST)
    owner_headers = auth(token_for(client, "owner@example.com"))
    other_headers = auth(token_for(client, "other@example.com"))

    response = client.post(
        "/analyze-document",
        headers=owner_headers,
        files={"file": ("private-survey.pdf", make_pdf(), "application/pdf")},
    )
    assert response.status_code == 200
    analysis_id = response.json()["analysis_id"]

    hidden = client.get(
        f"/analysis/{analysis_id}/facts", headers=other_headers
    )
    assert hidden.status_code == 404
