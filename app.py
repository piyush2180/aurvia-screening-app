import os
from typing import List, Union

import pandas as pd
import uvicorn
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI(
    title="Threshold Verification API",
    description="Backend service for analyzing stream values against acceptable variance thresholds.",
    version="1.0.0"
)


class ThresholdRequest(BaseModel):
    stream_values: List[Union[int, float]] = Field(
        ...,
        description="List of numeric values in the stream. Cannot be empty."
    )
    max_variance: Union[int, float] = Field(
        ...,
        description="Maximum acceptable variance threshold. Must be >= 0."
    )

    model_config = {
        "strict": True,
        "json_schema_extra": {
            "example": {
                "stream_values": [10, 15, 22, 19],
                "max_variance": 5
            }
        }
    }

    @field_validator("stream_values", mode="before")
    @classmethod
    def validate_stream_values(cls, v):
        if not isinstance(v, list):
            raise ValueError("Stream values must be a list of numbers.")
        if len(v) == 0:
            raise ValueError("Please enter at least one number.")

        for idx, item in enumerate(v):
            # In Python, bool is a subclass of int, so we reject it explicitly
            if isinstance(item, bool):
                raise ValueError(f"Value at index {idx} must be a number, not a boolean.")
            if not isinstance(item, (int, float)):
                raise ValueError(f"Value at index {idx} must be a number.")
        return v

    @field_validator("max_variance", mode="before")
    @classmethod
    def validate_max_variance(cls, v):
        if isinstance(v, bool):
            raise ValueError("Variance must be a number, not a boolean.")
        if not isinstance(v, (int, float)):
            raise ValueError("Variance must be a positive numeric value.")
        if v < 0:
            raise ValueError("Variance must be positive (greater than or equal to 0).")
        return v


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    friendly_errors = []

    for err in errors:
        loc = err.get("loc", [])
        field = loc[-1] if loc else "body"
        msg = err.get("msg", "Invalid input")
        err_type = err.get("type", "")

        if "json decode error" in msg.lower() or "json_invalid" in err_type:
            friendly_errors.append("Malformed JSON payload. Please check your inputs format.")
            continue

        if msg.startswith("Value error, "):
            msg = msg[len("Value error, "):]

        if field == "stream_values":
            if "Field required" in msg:
                friendly_errors.append("Please enter at least one number.")
            elif "list" in msg:
                friendly_errors.append("Stream values must be formatted as a list of numbers.")
            else:
                friendly_errors.append(msg)
        elif field == "max_variance":
            if "Field required" in msg:
                friendly_errors.append("Maximum variance field is required.")
            else:
                friendly_errors.append(msg)
        else:
            friendly_errors.append(f"{field}: {msg}")

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": friendly_errors}
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 400:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": ["Malformed JSON payload. Please check your inputs format."]}
        )
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": [exc.detail]}
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": ["An unexpected error occurred on the server. Please try again."]}
    )


@app.post("/api/threshold")
async def check_threshold(payload: ThresholdRequest):
    series = pd.Series(payload.stream_values)
    average = float(series.mean())
    max_deviation = float(series.sub(average).abs().max())

    status_str = "CRITICAL" if max_deviation > payload.max_variance else "STABLE"

    return {
        "average": round(average, 2),
        "status": status_str
    }


TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates")
INDEX_HTML_PATH = os.path.join(TEMPLATES_DIR, "index.html")


@app.get("/", response_class=HTMLResponse)
async def serve_dashboard():
    if not os.path.exists(INDEX_HTML_PATH):
        return HTMLResponse(
            content="""
            <html>
                <head><title>Error</title></head>
                <body style="font-family: sans-serif; text-align: center; margin-top: 100px;">
                    <h1>Configuration Error</h1>
                    <p>The dashboard template was not found.</p>
                </body>
            </html>
            """,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    with open(INDEX_HTML_PATH, "r", encoding="utf-8") as f:
        html_content = f.read()

    return HTMLResponse(content=html_content)


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
