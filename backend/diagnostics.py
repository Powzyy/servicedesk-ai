import asyncio
import httpx
import psycopg

SERVICE_ENDPOINTS = {
    "fastapi": "http://127.0.0.1:8000/health",
    "apache": "http://127.0.0.1:8080/",
    "ollama": "http://127.0.0.1:11434/api/tags"
}

ALLOWED_SERVICES = {
    "fastapi",
    "apache",
    "ollama",
    "postgresql"
}


async def check_database():
    async with await psycopg.AsyncConnection.connect(
        "dbname=servicedesk_ai connect_timeout=5"
    ) as conn:
        cursor = await conn.execute("SELECT 1")
        result = await cursor.fetchone()
        return result == (1,)


async def check_service(service: str):

    if not isinstance(service, str) or service not in ALLOWED_SERVICES:
        return {
            "status": "denied",
            "message": "Service is not on the approved list."
        }

    try:
        if service == "postgresql":
            healthy = await asyncio.wait_for(
                check_database(),
                timeout=8
            )

            return {
                "service": service,
                "status": "healthy" if healthy else "unhealthy",
                "check": "Database connectivity"
            }

        async with httpx.AsyncClient(
            timeout=5.0,
            trust_env=False,
            follow_redirects=False
        ) as client:
            response = await client.get(
                SERVICE_ENDPOINTS[service]
            )

        return {
            "service": service,
            "status": (
                "healthy"
                if response.status_code == 200
                else "unhealthy"
            ),
            "http_status": response.status_code
        }

    except (
        httpx.HTTPError,
        psycopg.Error,
        asyncio.TimeoutError
    ):
        return {
            "service": service,
            "status": "unreachable"
        }
