from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import httpx

app = FastAPI()

JUDGE0_URL = "https://ce.judge0.com/submissions/?base64_encoded=false&wait=true"

LANGUAGE_IDS = {
    "c": 50,
    "cpp": 54,
    "java": 62,
    "python": 71
}


class RunRequest(BaseModel):
    language: str
    code: str
    input: str = ""


@app.get("/")
def home():
    return {
        "message": "CodePractice Backend is running!"
    }


@app.post("/run")
async def run_code(request: RunRequest):

    language = request.language.lower().strip()

    if language not in LANGUAGE_IDS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported language"
        )

    if not request.code.strip():
        raise HTTPException(
            status_code=400,
            detail="Code cannot be empty"
        )

    payload = {
        "source_code": request.code,
        "language_id": LANGUAGE_IDS[language],
        "stdin": request.input
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:

            response = await client.post(
                JUDGE0_URL,
                json=payload
            )

        if response.status_code not in [200, 201]:
            raise HTTPException(
                status_code=response.status_code,
                detail=response.text
            )

        result = response.json()

        return {
            "status": result.get("status", {}).get(
                "description",
                "Unknown"
            ),
            "output": result.get("stdout") or "",
            "error": (
                result.get("compile_output")
                or result.get("stderr")
                or result.get("message")
                or ""
            ),
            "time": result.get("time"),
            "memory": result.get("memory")
        }

    except httpx.RequestError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Judge0 connection error: {str(e)}"
        )
