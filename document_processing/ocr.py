
"""OCR for scanned PDF pages and PNG/JPEG/TIFF images (local Tesseract only).

Confidence is Tesseract's mean word confidence (0-100). It indicates legibility,
not whether a value is geologically correct.
"""

import logging
import os
import re

import pypdfium2
import pytesseract
from PIL import Image, ImageOps

logger = logging.getLogger("geo_nexus.ocr")

TESSDATA_DIR = os.getenv("TESSDATA_DIR") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "tessdata",
)

IMAGE_FORMATS = {
    ".png": "PNG",
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".tif": "TIFF",
    ".tiff": "TIFF",
}

MIN_TEXT_CHARS = 20
MAX_OCR_PAGES = 30
MAX_PIXELS = 40_000_000
RENDER_DPI = 300
PAGE_TIMEOUT = 60
LOW_CONFIDENCE = 70.0

_PAGE_MARKER = re.compile(r"\n--- Page (\d+) ---\n")

GEOLOGICAL_FIELD_LABEL = re.compile(
    r"^\s*(?:"
    r"document\s+id|"
    r"survey\s+location|"
    r"location|"
    r"survey\s+date|"
    r"borehole\s+id|"
    r"mineral|"
    r"depth|"
    r"rock\s+type|"
    r"lithology|"
    r"formation|"
    r"latitude|"
    r"longitude"
    r")\s*:",
    re.IGNORECASE,
)


class OcrUnavailableError(RuntimeError):
    pass


def validate_image_file(path, suffix):
    """Raise ValueError unless the uploaded image is valid and readable."""
    try:
        with Image.open(path) as image:
            if image.format != IMAGE_FORMATS[suffix]:
                raise ValueError(
                    "File content does not match its extension."
                )

            frames = getattr(image, "n_frames", 1)

            if frames > MAX_OCR_PAGES:
                raise ValueError(
                    f"Images are limited to {MAX_OCR_PAGES} pages."
                )

            for index in range(frames):
                image.seek(index)

                if image.width * image.height > MAX_PIXELS:
                    raise ValueError("Image dimensions are too large.")

                image.load()

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            "The uploaded file is not a valid or readable image."
        ) from error


def _reconstruct_spatial_text(data):
    """Reconstruct OCR text using the actual visual positions of words."""

    words = []
    original_lines = {}

    for i, word in enumerate(data["text"]):
        word = word.strip()

        try:
            confidence = float(data["conf"][i])
        except (TypeError, ValueError):
            continue

        if not word or confidence < 0:
            continue

        left = int(data["left"][i])
        top = int(data["top"][i])
        height = max(int(data["height"][i]), 1)

        key = (
            data["block_num"][i],
            data["par_num"][i],
            data["line_num"][i],
        )

        original_lines.setdefault(key, []).append(word)

        words.append({
            "text": word,
            "left": left,
            "top": top,
            "height": height,
            "center_y": top + height / 2,
            "confidence": confidence,
        })

    original_text = "\n".join(
        " ".join(line) for line in original_lines.values()
    )

    if not words:
        return original_text

    # Group words into visual rows. A small vertical tolerance allows
    # words with slightly different bounding-box heights to share a row.
    rows = []

    for word in sorted(
        words,
        key=lambda item: (item["center_y"], item["left"]),
    ):
        matching_row = None

        for row in rows:
            tolerance = max(
                8,
                min(word["height"], row["height"]) * 0.55,
            )

            if abs(word["center_y"] - row["center_y"]) <= tolerance:
                matching_row = row
                break

        if matching_row is None:
            rows.append({
                "words": [word],
                "center_y": word["center_y"],
                "height": word["height"],
            })

        else:
            matching_row["words"].append(word)

            matching_row["center_y"] = sum(
                item["center_y"]
                for item in matching_row["words"]
            ) / len(matching_row["words"])

            matching_row["height"] = max(
                item["height"]
                for item in matching_row["words"]
            )

    spatial_lines = [
        " ".join(
            item["text"]
            for item in sorted(
                row["words"],
                key=lambda item: item["left"],
            )
        )
        for row in sorted(
            rows,
            key=lambda row: row["center_y"],
        )
    ]

    # Only use spatial reconstruction when multiple geological field
    # labels are recognised. Ordinary documents retain Tesseract's
    # original reading order.
    labelled_rows = sum(
        bool(GEOLOGICAL_FIELD_LABEL.search(line))
        for line in spatial_lines
    )

    if labelled_rows >= 2:
        return "\n".join(spatial_lines)

    return original_text


def _ocr(image):
    """Return reconstructed text and mean word confidence for one image."""

    image = ImageOps.exif_transpose(image)

    if image.mode in ("RGBA", "LA", "P"):
        rgba = image.convert("RGBA")

        image = Image.alpha_composite(
            Image.new("RGBA", rgba.size, "white"),
            rgba,
        )

    image = image.convert("L")

    # Read configuration at call time so environment settings are honoured.
    if os.getenv("TESSERACT_CMD"):
        pytesseract.pytesseract.tesseract_cmd = os.environ["TESSERACT_CMD"]

    if not os.path.isfile(os.path.join(TESSDATA_DIR, "eng.traineddata")):
        raise OcrUnavailableError(
            "English OCR language data is missing from the tessdata directory."
        )

    os.environ["TESSDATA_PREFIX"] = TESSDATA_DIR

    try:
        data = pytesseract.image_to_data(
            image,
            lang=os.getenv("OCR_LANG", "eng"),
            timeout=PAGE_TIMEOUT,
            output_type=pytesseract.Output.DICT,
        )

    except pytesseract.TesseractNotFoundError as error:
        raise OcrUnavailableError(
            "OCR engine is not installed on the server."
        ) from error

    except Exception as error:
        logger.warning("OCR failed for a page: %s", error)

        raise ValueError(
            "OCR could not process a page."
        ) from error

    scores = []

    for i, word in enumerate(data["text"]):
        if not word.strip():
            continue

        try:
            score = float(data["conf"][i])
        except (TypeError, ValueError):
            continue

        if score >= 0:
            scores.append(score)

    text = _reconstruct_spatial_text(data)

    confidence = (
        round(sum(scores) / len(scores), 1)
        if scores
        else None
    )

    return text, confidence


def _page(number, text, method, confidence=None):
    return {
        "page_number": number,
        "text": text,
        "method": method,
        "confidence": confidence,
    }


def _summary(pages, warnings):
    ocr_pages = [
        page for page in pages
        if page["method"] == "ocr"
    ]

    scores = [
        page["confidence"]
        for page in ocr_pages
        if page["confidence"] is not None
    ]

    mean = (
        round(sum(scores) / len(scores), 1)
        if scores
        else None
    )

    low = [
        page["page_number"]
        for page in ocr_pages
        if (
            page["confidence"] is not None
            and page["confidence"] < LOW_CONFIDENCE
        )
    ]

    if low:
        warnings.append(
            "Low OCR confidence on page(s) "
            + ", ".join(map(str, low))
            + "; verify extracted values against the original."
        )

    if not ocr_pages:
        quality = "not_used"

    elif mean is None:
        quality = "no_text"

    else:
        quality = (
            "good" if mean >= 85
            else "fair" if mean >= LOW_CONFIDENCE
            else "low"
        )

    return {
        "used": bool(ocr_pages),
        "quality": quality,
        "mean_confidence": mean,
        "page_count": len(pages),
        "warnings": warnings,
        "pages": [
            {
                key: page[key]
                for key in (
                    "page_number",
                    "method",
                    "confidence",
                )
            }
            for page in pages
        ],
    }


def _result(pages, warnings=None):
    text = "".join(
        f"\n--- Page {page['page_number']} ---\n{page['text']}"
        for page in pages
    )

    return {
        "text": text,
        "pages": pages,
        "ocr": _summary(pages, warnings or []),
    }


def extract_pdf_document(path, embedded_text):
    """Add OCR text to PDF pages that contain little embedded text."""

    parts = _PAGE_MARKER.split(embedded_text)

    if len(parts) < 3:
        pages = [
            _page(1, embedded_text, "text")
        ]

        return {
            "text": embedded_text,
            "pages": pages,
            "ocr": _summary(pages, []),
        }

    pages = [
        _page(int(number), text, "text")
        for number, text in zip(
            parts[1::2],
            parts[2::2],
        )
    ]

    targets = [
        page for page in pages
        if len("".join(page["text"].split())) < MIN_TEXT_CHARS
    ]

    if len(targets) > MAX_OCR_PAGES:
        raise ValueError(
            f"This PDF needs OCR on more than {MAX_OCR_PAGES} pages. "
            "Please split it."
        )

    warnings = []

    if targets:
        pdf = pypdfium2.PdfDocument(str(path))

        try:
            for entry in targets:
                number = entry["page_number"]

                try:
                    page = pdf[number - 1]
                    width, height = page.get_size()

                    scale = min(
                        RENDER_DPI / 72,
                        (
                            MAX_PIXELS / max(width * height, 1)
                        ) ** 0.5,
                    )

                    text, confidence = _ocr(
                        page.render(scale=scale).to_pil()
                    )

                except OcrUnavailableError:
                    warnings.append(
                        "OCR is unavailable on the server; "
                        "scanned pages were not read."
                    )
                    break

                except Exception:
                    logger.warning(
                        "Could not OCR PDF page %s",
                        number,
                        exc_info=True,
                    )

                    warnings.append(
                        f"OCR failed on page {number}."
                    )
                    continue

                if text:
                    entry.update(
                        text=text,
                        method="ocr",
                        confidence=confidence,
                    )

                else:
                    warnings.append(
                        f"No text was recognised on page {number}."
                    )

        finally:
            pdf.close()

    return _result(pages, warnings)


def extract_image_document(path):
    """Extract text from every frame of an image or multipage TIFF."""

    pages = []

    with Image.open(path) as image:
        for index in range(getattr(image, "n_frames", 1)):
            image.seek(index)

            text, confidence = _ocr(image.copy())

            pages.append(
                _page(
                    index + 1,
                    text,
                    "ocr",
                    confidence,
                )
            )

    if not any(page["text"] for page in pages):
        raise ValueError(
            "OCR found no readable text in this image."
        )

    return _result(pages)
