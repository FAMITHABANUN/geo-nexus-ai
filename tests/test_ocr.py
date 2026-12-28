
"""OCR module tests. Real-engine cases are skipped if Tesseract is missing."""

import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas

from document_processing import ocr
from document_processing.pdf_reader import extract_text_from_pdf

HAS_ENGINE = shutil.which("tesseract") is not None


def scan_image():
    image = Image.new("RGB", (1600, 500), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=56)

    for row, line in enumerate(
        ["Location: Karur", "Mineral: Limestone", "Depth: 45 m"]
    ):
        draw.text(
            (60, 60 + row * 120),
            line,
            fill="black",
            font=font,
        )

    return image


def two_column_scan_image():
    image = Image.new("RGB", (1800, 1050), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=42)

    fields = [
        ("Document ID:", "OCR-KR-003"),
        ("Survey Location:", "Karur, Tamil Nadu"),
        ("Survey Date:", "17 December 2026"),
        ("Borehole ID:", "BH-KR-003"),
        ("Mineral:", "Quartz"),
        ("Depth:", "85 metres"),
        ("Rock Type:", "Metamorphic Rock"),
        ("Formation:", "Test Formation"),
        ("Latitude:", "10.9620"),
        ("Longitude:", "78.0790"),
    ]

    for row, (label, value) in enumerate(fields):
        y = 50 + row * 90
        draw.text((60, y), label, fill="black", font=font)
        draw.text((650, y), value, fill="black", font=font)

    return image


class OcrTests(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)

    @unittest.skipUnless(HAS_ENGINE, "Tesseract not installed")
    def test_images_of_each_format(self):
        for suffix in ocr.IMAGE_FORMATS:
            path = self.dir / f"a{suffix}"
            scan_image().save(path)
            ocr.validate_image_file(path, suffix)

            result = ocr.extract_image_document(path)

            self.assertIn("Karur", result["text"], suffix)
            self.assertGreater(result["ocr"]["mean_confidence"], 50)

    @unittest.skipUnless(HAS_ENGINE, "Tesseract not installed")
    def test_multipage_tiff(self):
        path = self.dir / "a.tiff"

        scan_image().save(
            path,
            save_all=True,
            append_images=[scan_image()],
        )

        result = ocr.extract_image_document(path)

        self.assertEqual(
            [p["page_number"] for p in result["pages"]],
            [1, 2],
        )

    @unittest.skipUnless(HAS_ENGINE, "Tesseract not installed")
    def test_mixed_pdf_ocrs_only_the_scanned_page(self):
        png = self.dir / "s.png"
        path = self.dir / "m.pdf"

        scan_image().save(png)

        pdf = canvas.Canvas(str(path), pagesize=(800, 250))
        pdf.drawString(
            40,
            200,
            "This page already has embedded geological text.",
        )
        pdf.showPage()
        pdf.drawImage(str(png), 0, 0, 800, 250)
        pdf.save()

        result = ocr.extract_pdf_document(
            path,
            extract_text_from_pdf(path),
        )

        self.assertEqual(
            [p["method"] for p in result["pages"]],
            ["text", "ocr"],
        )
        self.assertIn("Limestone", result["text"])

    @unittest.skipUnless(HAS_ENGINE, "Tesseract not installed")
    def test_two_column_geological_fields_are_reconstructed(self):
        image = two_column_scan_image()

        extracted_text, confidence = ocr._ocr(image)

        expected_lines = [
            "Document ID: OCR-KR-003",
            "Survey Location: Karur, Tamil Nadu",
            "Survey Date: 17 December 2026",
            "Borehole ID: BH-KR-003",
            "Mineral: Quartz",
            "Depth: 85 metres",
            "Rock Type: Metamorphic Rock",
            "Formation: Test Formation",
            "Latitude: 10.9620",
            "Longitude: 78.0790",
        ]

        for expected_line in expected_lines:
            with self.subTest(line=expected_line):
                self.assertIn(expected_line, extracted_text)

        self.assertGreater(confidence, 0)

    def test_bad_images_are_rejected(self):
        path = self.dir / "a.png"

        path.write_bytes(
            b"\x89PNG\r\n\x1a\n" + b"0" * 100
        )

        with self.assertRaises(ValueError):
            ocr.validate_image_file(path, ".png")

        scan_image().save(path, format="JPEG")

        with self.assertRaises(ValueError):
            ocr.validate_image_file(path, ".png")

        scan_image().save(path, format="PNG")

        with (
            mock.patch.object(ocr, "MAX_PIXELS", 100),
            self.assertRaises(ValueError),
        ):
            ocr.validate_image_file(path, ".png")

    def test_missing_engine_keeps_pdf_and_warns(self):
        path = self.dir / "b.pdf"

        pdf = canvas.Canvas(str(path))
        pdf.showPage()
        pdf.save()

        with mock.patch.object(
            ocr,
            "_ocr",
            side_effect=ocr.OcrUnavailableError("x"),
        ):
            result = ocr.extract_pdf_document(
                path,
                extract_text_from_pdf(path),
            )

        self.assertIn("unavailable", result["ocr"]["warnings"][0])

    def test_low_confidence_is_flagged(self):
        summary = ocr._summary(
            [ocr._page(1, "x", "ocr", 40.0)],
            [],
        )

        self.assertEqual(summary["quality"], "low")
        self.assertTrue(summary["warnings"])


if __name__ == "__main__":
    unittest.main()
