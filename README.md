# Aurvia Threshold Verification Dashboard

FastAPI backend with a React frontend for evaluating stream variance. This single-command application calculates stream deviation against a maximum variance threshold.

## Project Overview

This application computes the average (mean) of a series of numerical stream values and checks whether the deviation of any single stream value from the calculated average exceeds the maximum acceptable variance.

- **STABLE**: All stream values lie within `max_variance` of the average.
- **CRITICAL**: One or more stream values deviate from the average by more than `max_variance`.

## Folder Structure

```
aurvia-screening-app/
│
├── app.py
├── requirements.txt
├── README.md
│
└── templates/
      └── index.html
```

## Requirements

- Python 3.8+
- The dependencies listed in `requirements.txt`:
  - `fastapi`
  - `uvicorn`
  - `pydantic`
  - `pandas`

## Installation

1. Navigate to the project directory:
   ```bash
   cd aurvia-screening-app
   ```
2. Create and activate a python virtual environment (recommended):
   ```bash
   # On macOS/Linux
   python3 -m venv venv
   source venv/bin/activate

   # On Windows
   python -m venv venv
   .\venv\Scripts\activate
   ```
3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Run Instructions

Start the server using `uvicorn`:
```bash
uvicorn app:app --reload
```
Once running, open your web browser and navigate to:
**[http://localhost:8000](http://localhost:8000)**

The frontend index dashboard loads from port 8000 and connects to the FastAPI backend API.

## Example API Request

### Endpoint
`POST /api/threshold`

### Request Payload
```json
{
  "stream_values": [10, 15, 22, 19],
  "max_variance": 5
}
```

### Example `curl` Command
```bash
curl -X POST http://localhost:8000/api/threshold \
  -H "Content-Type: application/json" \
  -d '{"stream_values": [10, 15, 22, 19], "max_variance": 5}'
```

### Success Response (STABLE)
```json
{
  "average": 16.5,
  "status": "STABLE"
}
```

### Success Response (CRITICAL)
If you lower the `max_variance` threshold (e.g., to `2`), values will exceed it:
```bash
curl -X POST http://localhost:8000/api/threshold \
  -H "Content-Type: application/json" \
  -d '{"stream_values": [10, 15, 22, 19], "max_variance": 2}'
```
```json
{
  "average": 16.5,
  "status": "CRITICAL"
}
```

### Error Validation Response
Any malformed inputs, missing parameters, strings, or negative variance values will return an HTTP 400 response with detailed feedback:
```json
{
  "detail": [
    "Variance must be positive (greater than or equal to 0)."
  ]
}
```

## Features
- **Strict Pydantic Validation**: Uses strict mode alongside custom pre-validators to reject boolean values and strings.
- **Graceful Exception Management**: Intercepts request validation exceptions and malformed JSON decode issues, returning them as clean, friendly user-facing lists with HTTP 400 Bad Request.
- **Form UX**: Submit buttons are disabled during processing with active spinner states. Focus is automatically placed on page load, and form submissions support keyboard shortcuts (Enter to submit, Clear to reset).
