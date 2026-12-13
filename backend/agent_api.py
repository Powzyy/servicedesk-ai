import os
import secrets
import asyncio
import httpx

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from agent import run_agent
from guardrails import check_input

router = APIRouter(
    prefix="/api/diagnostics",
    tags=["Diagnostics"]
)


class DiagnosticRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


@router.post("")
async def diagnose(
    request: DiagnosticRequest,
    x_diagnostics_key: str = Header(default="")
):
    expected_key = os.getenv("DIAGNOSTICS_API_KEY", "")

    if not expected_key:
        raise HTTPException(
            status_code=503,
            detail="Diagnostics disabled"
        )

    if not secrets.compare_digest(
        x_diagnostics_key.encode(),
        expected_key.encode()
    ):
        raise HTTPException(
            status_code=403,
            detail="Diagnostic access denied"
        )

    safety = check_input(request.message)

    if not safety["allowed"]:
        return {
            "answer": safety["answer"],
            "tools_executed": [],
            "response_mode": "blocked"
        }

    try:
        result = await asyncio.wait_for(
            run_agent(request.message),
            timeout=180
        )

    except (httpx.TimeoutException, asyncio.TimeoutError):
        raise HTTPException(
            status_code=504,
            detail="Diagnostic agent timed out"
        )

    except (httpx.HTTPError, ValueError, KeyError):
        raise HTTPException(
            status_code=502,
            detail="Diagnostic agent unavailable"
        )

    valid_results = [
        item for item in result["tools_executed"]
        if item.get("tool") == "check_service"
        and item.get("result", {}).get("status") in {
            "healthy", "unhealthy", "unreachable"
        }
    ]

    if not valid_results:
        result["answer"] = (
            "No approved diagnostic checks were completed. "
            "I can check FastAPI, Apache, Ollama and PostgreSQL."
        )

    return {
        "answer": result["answer"],
        "tools_executed": result["tools_executed"],
        "response_mode": "diagnostics"
    }
