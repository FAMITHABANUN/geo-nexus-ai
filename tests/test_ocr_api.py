
import io
from unittest import mock

import pytest

from document_processing import ocr
from tests.test_ocr import HAS_ENGINE, scan_image
from tests.test_uploads import post

pytest_plugins = ("tests.test_uploads",)


def png_bytes():
    buffer = io.BytesIO()
    scan_image().save(buffer, "PNG")
    return buffer.getvalue()


@pytest.mark.skipif(not HAS_ENGINE, reason="Tesseract not installed")
def test_image_analysis_saves_ocr_and_facts(geo):
    response = post(
        geo,
        "/analyze-document",
        "scan.png",
        png_bytes(),
        "image/png",
    )

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["ocr"]["used"]
    assert body["ai_analysis"]["ocr"]["used"]
    assert any(
        fact["page_number"] == 1
        for fact in body["advanced_facts"]["items"]
    )


def test_image_without_engine_returns_503(geo):
    with mock.patch.object(
        ocr,
        "_ocr",
        side_effect=ocr.OcrUnavailableError(
            "OCR engine is not installed."
        ),
    ):
        response = post(
            geo,
            "/extract-text",
            "scan.png",
            png_bytes(),
            "image/png",
        )

    assert response.status_code == 503


def test_spoofed_image_is_rejected(geo):
    response = post(
        geo,
        "/analyze-document",
        "scan.png",
        b"not an image",
        "image/png",
    )

    assert response.status_code == 400
