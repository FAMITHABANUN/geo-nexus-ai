from pypdf import PdfReader


def extract_text_from_pdf(file_path):

    # Open the PDF document
    reader = PdfReader(file_path)

    extracted_text = ""

    # Read each page
    for page_number, page in enumerate(reader.pages, start=1):

        page_text = page.extract_text() or ""

        extracted_text += f"\n--- Page {page_number} ---\n"
        extracted_text += page_text

    return extracted_text