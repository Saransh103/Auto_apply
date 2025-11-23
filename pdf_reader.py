import fitz  # PyMuPDF
import os

def pdf_to_markdown(pdf_path):
    """
    Reads a PDF and converts its text content to markdown.
    Includes full exception handling for file, PDF format, and parsing errors.
    """

    try:
        # ----------------------------------------------------
        # Validate file path
        # ----------------------------------------------------
        if not pdf_path or not isinstance(pdf_path, str):
            return "❌ ERROR: Invalid PDF path supplied."

        if not os.path.exists(pdf_path):
            return f"❌ ERROR: PDF file not found → {pdf_path}"

        # ----------------------------------------------------
        # Attempt to open PDF
        # ----------------------------------------------------
        try:
            doc = fitz.open(pdf_path)
        except Exception as e:
            return f"❌ ERROR: Failed to open PDF. It may be corrupted or unreadable.\n→ {str(e)}"

        markdown = ""

        # ----------------------------------------------------
        # Extract text page-by-page
        # ----------------------------------------------------
        try:
            if len(doc) == 0:
                return "❌ ERROR: PDF contains no pages."

            for page in doc:
                blocks = page.get_text("dict").get("blocks", [])

                for b in blocks:
                    if "lines" in b:
                        for line in b["lines"]:
                            for span in line["spans"]:
                                text = span.get("text", "")

                                # Simple heading heuristic
                                if span.get("size", 0) > 15:
                                    markdown += f"\n# {text}\n"
                                else:
                                    markdown += text + " "
                        markdown += "\n\n"
        except Exception as e:
            return f"❌ ERROR: Failed while reading PDF content.\n→ {str(e)}"

        if markdown.strip() == "":
            return "⚠ PDF processed, but no readable text found."

        print("PDF Read Successfully")
        return markdown

    except Exception as e:
        return f"❌ Unexpected error in pdf_to_markdown(): {str(e)}"