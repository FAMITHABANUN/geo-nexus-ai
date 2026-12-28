
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError


MAX_PDF_PAGES = 500


def validate_pdf_file(file_path):
    """
    Confirm that a stored file is a readable, unencrypted PDF within the
    page limit. Raises ValueError with a safe, user-presentable message.
    """

    pdf_path = Path(file_path)

    try:
        reader = PdfReader(str(pdf_path), strict=False)

        if reader.is_encrypted:
            raise ValueError("Encrypted PDF documents are not supported.")

        page_count = len(reader.pages)

        if page_count == 0:
            raise ValueError("The PDF document contains no pages.")

        if page_count > MAX_PDF_PAGES:
            raise ValueError(
                f"The PDF exceeds the maximum allowed page count "
                f"of {MAX_PDF_PAGES}."
            )

        # Force the parser to resolve the first page so that structurally
        # broken documents are rejected at upload time.
        reader.pages[0]

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            "The uploaded file is not a valid or readable PDF document."
        ) from error


def extract_text_from_pdf(file_path):

    pdf_path = Path(file_path)

    if not pdf_path.is_file():
        raise ValueError("The requested PDF file was not found.")

    try:
        reader = PdfReader(str(pdf_path), strict=True)

        if reader.is_encrypted:
            raise ValueError("Encrypted PDF documents are not supported.")

        page_count = len(reader.pages)

        if page_count == 0:
            raise ValueError("The PDF document contains no pages.")

        if page_count > MAX_PDF_PAGES:
            raise ValueError(
                f"The PDF exceeds the maximum allowed page count "
                f"of {MAX_PDF_PAGES}."
            )

        extracted_pages = []

        for page_number, page in enumerate(
            reader.pages,
            start=1
        ):

            page_text = page.extract_text() or ""

            extracted_pages.append(
                f"\n--- Page {page_number} ---\n{page_text}"
            )

        return "".join(extracted_pages)

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            "The PDF document could not be read safely."
        ) from error
