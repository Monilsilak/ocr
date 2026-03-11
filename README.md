# OCR Platform Backend (Python)

A REST backend for OCR over handwritten notes, receipts, bills, and other document images.

## Features
- OCR with **open-source engines**:
  - `pytesseract` (default available)
  - `paddleocr` (optional, enabled if installed)
- Image preprocessing using OpenCV for improved OCR quality.
- Extracted key fields from OCR text (date, total amount, invoice/receipt number).
- Output formats:
  - JSON text response
  - Downloadable `.txt`
  - Downloadable `.pdf`

## Tech stack
- FastAPI
- OpenCV
- pytesseract
- Optional PaddleOCR
- ReportLab (PDF generation)

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> `pytesseract` requires the Tesseract binary to be installed on your OS.

Optional PaddleOCR:
```bash
pip install paddleocr
```

## Run
```bash
uvicorn app.main:app --reload
```

## API
### Health
`GET /health`

### OCR processing
`POST /ocr/process`

**Form fields**
- `file`: image file (`image/*`)
- `output_format`: one of `text`, `txt`, `pdf`
- `engine`: one of `auto`, `tesseract`, `paddle`

#### Example cURL (JSON output)
```bash
curl -X POST "http://127.0.0.1:8000/ocr/process" \
  -F "file=@sample_receipt.jpg" \
  -F "output_format=text" \
  -F "engine=auto"
```

#### Example cURL (TXT download)
```bash
curl -X POST "http://127.0.0.1:8000/ocr/process" \
  -F "file=@sample_receipt.jpg" \
  -F "output_format=txt" \
  -F "engine=tesseract" \
  -o ocr_output.txt
```

#### Example cURL (PDF download)
```bash
curl -X POST "http://127.0.0.1:8000/ocr/process" \
  -F "file=@sample_receipt.jpg" \
  -F "output_format=pdf" \
  -F "engine=tesseract" \
  -o ocr_output.pdf
```

OpenAPI docs:
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
