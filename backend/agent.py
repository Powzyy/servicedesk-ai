import re
import os
import json
import asyncio
import httpx

from diagnostics import check_service

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL = os.getenv("AI_MODEL", "qwen3:8b")

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "check_service",
            "description": "Check live health of an approved server service.",
            "parameters": {
                "type": "object",
                "properties": {
                    "service": {
                        "type": "string",
                        "enum": [
                            "fastapi",
                            "apache",
                            "ollama",
                            "postgresql"
                        ]
                    }
                },
                "required": ["service"],
                "additionalProperties": False
            }
        }
    }
]

SYSTEM_PROMPT = """
You are the ServiceDesk AI diagnostic agent.

- Use tools to check live service health when requested.
- Never invent diagnostic results.
- Only diagnose the approved lab server services.
- Explain results naturally and concisely.
- Never claim to have checked a service without using a tool.
- Do not perform unauthorized changes.
- Do not recommend bypassing organizational policies.
- Never request passwords or credentials.
- You cannot execute shell commands or restart services.
"""


async def run_single_agent(message):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message}
    ]

    executed_tools = []

    async with httpx.AsyncClient(
        timeout=120.0,
        trust_env=False
    ) as client:

        for round_number in range(4):

            payload = {
                "model": MODEL,
                "messages": messages,
                "stream": False,
                "think": False,
                "options": {
                    "temperature": 0.1,
                    "num_predict": 768
                }
            }

            if round_number < 3:
                payload["tools"] = TOOLS

            response = await client.post(
                OLLAMA_URL,
                json=payload
            )

            response.raise_for_status()
            reply = response.json()["message"]
            calls = reply.get("tool_calls", [])

            if not calls:
                return {
                    "answer": reply.get("content", "").strip(),
                    "tools_executed": executed_tools
                }

            if (
                round_number == 3
                or len(executed_tools) + len(calls) > 6
            ):
                break

            messages.append(reply)

            for call in calls:
                function = call.get("function", {})
                name = function.get("name")
                arguments = function.get("arguments", {})

                if (
                    name == "check_service"
                    and isinstance(arguments, dict)
                    and set(arguments) == {"service"}
                ):
                    result = await check_service(
                        arguments["service"]
                    )
                else:
                    result = {
                        "status": "denied",
                        "message": "Invalid tool request."
                    }

                executed_tools.append({
                    "tool": name,
                    "result": result
                })

                messages.append({
                    "role": "tool",
                    "tool_name": name or "unknown",
                    "content": json.dumps(result)
                })

    return {
        "answer": "Diagnostic execution limit reached.",
        "tools_executed": executed_tools
    }




def is_full_health_check(message):
    return bool(re.fullmatch(
        r"(?:please\s+)?"
        r"(?:(?:can|could|would) you\s+)?"
        r"(?:check|verify|test)\s+"
        r"(?:the\s+)?(?:current\s+)?"
        r"(?:health\s+of\s+)?"
        r"(?:all|every)\s+"
        r"(?:(?:four|4)\s+)?"
        r"(?:(?:approved|infrastructure|server)\s+)?"
        r"(?:services|components|systems)"
        r"(?:\s+please)?[.!?]*"
        r"|(?:run a\s+)?full (?:health|system|diagnostic) check[.!?]*",
        message.strip(),
        re.IGNORECASE
    ))


async def run_agent(message):

    if not is_full_health_check(message):
        return await run_single_agent(message)

    services = [
        "fastapi",
        "apache",
        "ollama",
        "postgresql"
    ]

    results = await asyncio.gather(
        *(check_service(service) for service in services)
    )

    executed_tools = [
        {
            "tool": "check_service",
            "result": result
        }
        for result in results
    ]

    healthy = sum(
        result.get("status") == "healthy"
        for result in results
    )

    lines = [
        f"- **{service}**: {result.get('status', 'unknown')}"
        for service, result in zip(services, results)
    ]

    summary = (
        f"{healthy} of {len(services)} services "
        "passed their basic connectivity checks."
    )

    return {
        "answer": summary + "\n\n" + "\n".join(lines),
        "tools_executed": executed_tools
    }


if __name__ == "__main__":
    question = input("Diagnostic request: ")
    result = asyncio.run(run_agent(question))
    print(json.dumps(result, indent=2))
