from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response

from app.ocr_service import OCRService
from app.schemas import OCREngine, OCRTextResponse, OutputFormat

app = FastAPI(
    title="OCR Platform Backend",
    description="OCR API for handwritten notes, receipts, bills and document images.",
    version="1.0.0",
)

ocr_service = OCRService()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ocr/process", response_model=OCRTextResponse, responses={200: {"content": {"application/pdf": {}, "text/plain": {}}}})
async def process_ocr(
    file: UploadFile = File(..., description="Image file (JPG, PNG, etc.)"),
    output_format: OutputFormat = Form(default=OutputFormat.text),
    engine: OCREngine = Form(default=OCREngine.auto),
):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Input must be an image file")

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    try:
        result = ocr_service.extract_text(image_bytes=image_bytes, engine=engine.value)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"OCR processing failed: {exc}") from exc

    extracted_fields = ocr_service.extract_fields(result.text)

    if output_format == OutputFormat.text:
        payload = OCRTextResponse(
            engine_used=result.engine_used,
            text=result.text,
            extracted_fields=extracted_fields,
        )
        return JSONResponse(content=payload.model_dump())

    if output_format == OutputFormat.txt:
        txt_bytes = ocr_service.make_txt_bytes(result.text)
        return Response(
            content=txt_bytes,
            media_type="text/plain",
            headers={"Content-Disposition": 'attachment; filename="ocr_output.txt"'},
        )

    if output_format == OutputFormat.pdf:
        pdf_bytes = ocr_service.make_pdf_bytes(result.text)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="ocr_output.pdf"'},
        )

    raise HTTPException(status_code=400, detail="Unsupported output format")
