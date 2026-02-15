from fastapi import FastAPI, UploadFile, File, HTTPException, Form, Query
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import os
import json
import tempfile
from typing import List, Optional
import magic
import aiofiles
from pydantic import BaseModel, Field, validator, ValidationError
from backend import rag_service  # Import the new service

# Assuming docstrange is available. If not, this will fail and we'll need to adjust.
# The user prompt implies 'DocumentExtractor' is the class.
try:
    from docstrange import DocumentExtractor
except ImportError:
    DocumentExtractor = None
    print("WARNING: docstrange not found. Install it to use the extractor.")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"message": "DocStrange Backend is running"}


class ExtractionSchema(BaseModel):
    type: str = Field("object", pattern="^object$")
    properties: dict

    @validator("properties")
    def validate_properties(cls, v):
        if not v:
            raise ValueError("Schema must have at least one property.")
        for key in v.keys():
            if not key or not key.strip():
                raise ValueError("Property keys cannot be empty.")
        return v


ALLOWED_MIMES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/tiff",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",  # .docx
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",  # .xlsx
}


async def validate_file(file: UploadFile):
    # 1. Header Check (Fast fail)
    if file.content_type not in ALLOWED_MIMES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported media type: {file.content_type}. Allowed: PDF, Images, Office docs.",
        )

    # 2. Magic Check (Deep inspection)
    # Read first 2KB to sniff type
    content_header = await file.read(2048)
    await file.seek(0)  # Reset cursor

    mime = magic.from_buffer(content_header, mime=True)
    if mime not in ALLOWED_MIMES:
        # Fallback for some office docs that might appear as zip
        if mime == "application/zip" and (
            file.filename.endswith(".docx") or file.filename.endswith(".xlsx")
        ):
            pass  # Accept docx/xlsx which are zips
        else:
            raise HTTPException(
                status_code=422, detail=f"File validation failed. Detected type: {mime}"
            )


async def save_upload_file(file: UploadFile) -> str:
    suffix = os.path.splitext(file.filename)[1] if file.filename else ""
    # Create temp file but close descriptor immediately so we can open async
    fd, tmp_path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)

    try:
        async with aiofiles.open(tmp_path, "wb") as out_file:
            while content := await file.read(1024 * 1024):  # 1MB chunks
                await out_file.write(content)
    except Exception as e:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    return tmp_path


@app.post("/upload")
async def upload_file(file: UploadFile = File(...), use_gpu: bool = Form(False)):
    if not DocumentExtractor:
        raise HTTPException(
            status_code=500, detail="DocumentExtractor library not available"
        )

    await validate_file(file)
    tmp_path = await save_upload_file(file)

    try:
        # Instantiate extractor with GPU option
        extractor = DocumentExtractor(gpu=use_gpu)

        # Process the file
        result = extractor.extract(tmp_path)

        # Original simple markdown return (assuming result is convertible to string or has a markdown property)
        # If result is an object, we might need result.markdown or similar.
        # For now, let's assume str(result) or result itself is the markdown if it's a simple extract.
        # But for Sprint 2, we know 'result' has methods like extract_data.
        # So likely result is an object. Let's try to get markdown from it if possible, or just return basic info.
        # If docstrange extract returns a wrapper object, maybe it has a .markdown or .text attribute.
        # I'll optimistically return it as is or cast to str.
        return {"markdown": str(result)}

        return {"markdown": str(result)}

    except Exception as e:
        # Catch generic errors but map them to 422 for processing issues
        # Ideally check for specific DocStrangeError if available
        raise HTTPException(
            status_code=422,  # Unprocessable Entity
            detail=f"Document processing failed: {str(e)}",
        )
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@app.post("/extract/fields")
async def extract_fields(
    file: UploadFile = File(...),
    fields: Optional[List[str]] = Query(None),
    use_gpu: bool = Form(False),
):
    """
    Extract specific fields from the document.
    Fields can be passed as query parameters: /extract/fields?fields=invoice_number&fields=total
    """
    if not DocumentExtractor:
        raise HTTPException(
            status_code=500, detail="DocumentExtractor library not available"
        )

    if not fields:
        raise HTTPException(status_code=400, detail="No fields specified")

    await validate_file(file)
    tmp_path = await save_upload_file(file)

    try:
        extractor = DocumentExtractor(gpu=use_gpu)
        result = extractor.extract(tmp_path)
        # Using the requested method signature
        data = result.extract_data(specified_fields=fields)
        return {"data": data}
    except Exception as e:
        raise HTTPException(
            status_code=422, detail=f"Field extraction failed: {str(e)}"
        )
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@app.post("/extract/schema")
async def extract_schema(
    file: UploadFile = File(...),
    schema: str = Form(
        ...,
        description="JSON Schema for extraction",
        examples=[
            {
                "summary": "Fatura (Invoice)",
                "value": '{"type": "object", "properties": {"invoice_id": {"type": "string"}, "total_amount": {"type": "number"}, "date": {"type": "string"}}}',
            },
            {
                "summary": "Contrato (Contract)",
                "value": '{"type": "object", "properties": {"parties": {"type": "array"}, "effective_date": {"type": "string"}, "term_months": {"type": "integer"}}}',
            },
        ],
    ),
    use_gpu: bool = Form(False),
):
    """
    Extract data based on a JSON schema provided as a string.
    """
    if not DocumentExtractor:
        raise HTTPException(
            status_code=500, detail="DocumentExtractor library not available"
        )

    try:
        # Parse JSON and Validate with Pydantic
        schema_dict = json.loads(schema)
        validated = ExtractionSchema(**schema_dict)
        # Use the validated dict to ensure we pass clean data
        schema_json = validated.dict()

    except json.JSONDecodeError:
        raise HTTPException(status_code=422, detail="Invalid JSON format in schema")
    except ValidationError as e:
        # Pydantic validation error
        raise HTTPException(
            status_code=422, detail=f"Invalid Schema Structure: {e.errors()}"
        )

    await validate_file(file)
    tmp_path = await save_upload_file(file)

    try:
        extractor = DocumentExtractor(gpu=use_gpu)
        result = extractor.extract(tmp_path)
        # Assuming there is a way to pass schema.
        # If extract_data handles it or if there's a specific method.
        # The task says "Implementar a lógica". I'll assume extract_data might take a schema or specified_fields.
        # If the library supports JSON schema, it might be result.extract_from_json_schema(schema_json)
        # Or result.extract_data(schema=schema_json).
        # I will use a hypothetical `extract_structured(schema=...)` or adapt.
        # Let's assume result.extract_data(schema=schema_json) for now as a best guess.
        # If that fails in tests/execution, I will adjust.
        # Actually, let's try to pass it to extract_data if it accepts kwargs.
        if hasattr(result, "extract_from_schema"):
            data = result.extract_from_schema(schema_json)
        else:
            # Fallback: maybe specified_fields can take a schema? Unlikely.
            # I'll stick with a generic naming for now or check docstrange if I could (I can't).
            # I'll use extract_data(schema=...)
            data = result.extract_data(json_schema=schema_json)

        return {"data": data}
    except Exception as e:
        raise HTTPException(
            status_code=422, detail=f"Schema extraction failed: {str(e)}"
        )
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@app.post("/extract/tables")
async def extract_tables(file: UploadFile = File(...), use_gpu: bool = Form(False)):
    """
    Extract tables from the document as CSV.
    """
    if not DocumentExtractor:
        raise HTTPException(
            status_code=500, detail="DocumentExtractor library not available"
        )

    await validate_file(file)
    tmp_path = await save_upload_file(file)

    try:
        extractor = DocumentExtractor(gpu=use_gpu)
        result = extractor.extract(tmp_path)
        # Requested method
        csv_content = result.extract_csv()
        return {"csv": csv_content}
    except Exception as e:
        raise HTTPException(
            status_code=422, detail=f"Table extraction failed: {str(e)}"
        )
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


class ChatRequest(BaseModel):
    context: str
    question: str


@app.post("/chat")
async def chat_with_document(request: ChatRequest):
    """
    Simple RAG/Chat endpoint.
    If OPENAI_API_KEY is key, it (hypothetically) calls OpenAI.
    Otherwise returns a mock response.
    """
    # Mock implementation for demonstration/fallback
    # In a real scenario, we would use langchain or openai client here.

    simple_response = (
        f"Simulated AI Response based on context length {len(request.context)} chars.\n"
        f"You asked: {request.question}\n\n"
        f"Answer: Based on the document provided, I can tell you that this is a simulated response "
        f"demonstrating the integration capability. To enable real LLM, configure the API Key."
    )

    # Use RAG Service for advanced processing (Chunking + Table Awareness)
    # real_response = rag_service.generate_answer(request.context, request.question)

    # For now, return the RAG debug info merged with simple response or just the RAG response
    rag_result = rag_service.generate_answer(request.context, request.question)

    return {
        "answer": rag_result["answer"],
        "debug_info": rag_result["debug_info"],
        "note": "Processed via Advanced RAG Service (Table-Aware)",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
