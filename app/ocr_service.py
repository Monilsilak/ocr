from __future__ import annotations

import io
import re
from dataclasses import dataclass

import cv2
import numpy as np
import pytesseract

from app.schemas import ExtractedFields

try:
    from paddleocr import PaddleOCR
except Exception:  # paddleocr is optional at runtime
    PaddleOCR = None


_DATE_PATTERNS = [
    r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
    r"\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b",
]
_TOTAL_PATTERNS = [
    r"(?i)(?:total|grand total|amount due)\s*[:\-]?\s*\$?\s*([\d,]+\.\d{2})",
    r"\$\s*([\d,]+\.\d{2})",
]
_INVOICE_PATTERNS = [
    r"(?i)(?:invoice|receipt)\s*(?:no\.?|number|#)\s*[:\-]?\s*([A-Z0-9-]+)",
]


@dataclass
class OCRResult:
    text: str
    engine_used: str


class OCRService:
    def __init__(self) -> None:
        self._paddle_client = None

    def preprocess_image(self, image_bytes: bytes) -> np.ndarray:
        image_array = np.frombuffer(image_bytes, dtype=np.uint8)
        image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("Invalid image or unsupported format")

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        denoised = cv2.medianBlur(gray, 3)
        thresholded = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            2,
        )
        return thresholded

    def run_tesseract(self, processed_image: np.ndarray) -> OCRResult:
        config = "--oem 3 --psm 6"
        text = pytesseract.image_to_string(processed_image, config=config)
        return OCRResult(text=text.strip(), engine_used="tesseract")

    def _get_paddle(self) -> PaddleOCR:
        if PaddleOCR is None:
            raise RuntimeError("PaddleOCR is not installed")
        if self._paddle_client is None:
            self._paddle_client = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
        return self._paddle_client

    def run_paddle(self, processed_image: np.ndarray) -> OCRResult:
        paddle = self._get_paddle()
        # PaddleOCR expects RGB image
        rgb = cv2.cvtColor(processed_image, cv2.COLOR_GRAY2RGB)
        raw = paddle.ocr(rgb, cls=True)

        lines: list[str] = []
        for block in raw or []:
            for line in block or []:
                if line and len(line) > 1:
                    lines.append(str(line[1][0]))
        return OCRResult(text="\n".join(lines).strip(), engine_used="paddle")

    def extract_text(self, image_bytes: bytes, engine: str) -> OCRResult:
        processed = self.preprocess_image(image_bytes)
        if engine == "tesseract":
            return self.run_tesseract(processed)
        if engine == "paddle":
            return self.run_paddle(processed)

        # auto fallback strategy: try paddle, then tesseract
        if engine == "auto":
            try:
                result = self.run_paddle(processed)
                if result.text:
                    return result
            except Exception:
                pass
            return self.run_tesseract(processed)

        raise ValueError(f"Unsupported OCR engine: {engine}")

    def extract_fields(self, text: str) -> ExtractedFields:
        def first_match(patterns: list[str]) -> str | None:
            for pattern in patterns:
                match = re.search(pattern, text)
                if match:
                    return match.group(1) if match.groups() else match.group(0)
            return None

        return ExtractedFields(
            total_amount=first_match(_TOTAL_PATTERNS),
            date=first_match(_DATE_PATTERNS),
            invoice_number=first_match(_INVOICE_PATTERNS),
        )

    @staticmethod
    def make_txt_bytes(text: str) -> bytes:
        return text.encode("utf-8")

    @staticmethod
    def make_pdf_bytes(text: str) -> bytes:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas

        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        y = height - 50

        pdf.setFont("Helvetica", 11)
        for line in text.splitlines() or [""]:
            if y < 50:
                pdf.showPage()
                pdf.setFont("Helvetica", 11)
                y = height - 50
            pdf.drawString(50, y, line[:120])
            y -= 16

        pdf.save()
        return buffer.getvalue()
