"""OCR engine using Tesseract for PDF and image extraction."""
import io
import re
from pathlib import Path
from typing import Optional, Union

try:
    import pytesseract
    from PIL import Image
except ImportError:
    pytesseract = None
    Image = None

try:
    from pdf2image import convert_from_path
except ImportError:
    convert_from_path = None


def extract_text_from_image(image: Union[Image.Image, bytes, Path, str]) -> str:
    """Extract text from a single image using Tesseract."""
    if pytesseract is None or Image is None:
        return ""
    if isinstance(image, (str, Path)):
        image = Image.open(image).convert("RGB")
    elif isinstance(image, bytes):
        image = Image.open(io.BytesIO(image)).convert("RGB")
    return pytesseract.image_to_string(image)


def extract_text_from_pdf(pdf_path: Union[Path, str], first_page_only: bool = False) -> str:
    """Extract text from PDF by rendering pages to images then OCR."""
    if convert_from_path is None:
        return ""
    path = Path(pdf_path)
    if not path.exists():
        return ""
    try:
        pages = convert_from_path(str(path), dpi=200)
        if first_page_only and pages:
            pages = pages[:1]
        texts = [extract_text_from_image(p) for p in pages]
        return "\n".join(texts)
    except Exception:
        return ""


def extract_text_from_file(file_path: Union[Path, str], content: Optional[bytes] = None) -> str:
    """Dispatch to PDF or image extraction based on file type."""
    path = Path(file_path) if file_path else None
    suffix = (path.suffix or "").lower() if path else ""
    if content:
        if suffix == ".pdf":
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
                f.write(content)
                try:
                    return extract_text_from_pdf(f.name)
                finally:
                    Path(f.name).unlink(missing_ok=True)
        if suffix in (".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"):
            return extract_text_from_image(content)
    if path and path.exists():
        if suffix == ".pdf":
            return extract_text_from_pdf(path)
        if suffix in (".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"):
            return extract_text_from_image(path)
    return ""
