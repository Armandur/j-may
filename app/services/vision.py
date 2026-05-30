"""Claude Vision-baserad avläsning av pumpskärm, kvitto och odometer.

Tre tool_use-scheman med numeriska fält (slipper svensk kommatecken-parsing).
API-nyckel och modell läses från settings (env). Bränslegrad är valfri -
pumpskärmar visar sällan oktantal."""

import base64

from anthropic import AsyncAnthropic
from loguru import logger

from app.services import app_settings


class VisionError(Exception):
    """Skanning kunde inte utföras (t.ex. saknad API-nyckel)."""


def _client() -> AsyncAnthropic:
    api_key = app_settings.get_anthropic_api_key()
    if not api_key:
        raise VisionError(
            "Vision är inte konfigurerad - sätt API-nyckel i /admin eller ANTHROPIC_API_KEY"
        )
    return AsyncAnthropic(api_key=api_key)


async def _run_tool(image_bytes: bytes, system: str, tool: dict, text: str) -> dict:
    client = _client()
    b64 = base64.standard_b64encode(image_bytes).decode("ascii")
    response = await client.messages.create(
        model=app_settings.get_claude_model(),
        max_tokens=512,
        system=system,
        tools=[tool],
        tool_choice={"type": "tool", "name": tool["name"]},
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/jpeg",
                            "data": b64,
                        },
                    },
                    {"type": "text", "text": text},
                ],
            }
        ],
    )
    for block in response.content:
        if block.type == "tool_use" and block.name == tool["name"]:
            data = block.input or {}
            logger.info("vision {} extraherade: {}", tool["name"], list(data.keys()))
            return data
    logger.warning("vision {} returnerade inget tool_use-block", tool["name"])
    return {}


async def scan_auto(image_bytes: bytes, grade_labels: list[str]) -> dict:
    """Klassificera bilden (pump/kvitto/odometer) och extrahera relevanta värden
    i ett enda anrop. Returnerar 'kind' plus de fält som kunde läsas."""
    grade_prop = {
        "type": "string",
        "description": (
            "Bränslegrad om den syns. Använd ETT av: "
            + ", ".join(grade_labels)
            + ". Lämna tomt annars."
        ),
    }
    tool = {
        "name": "extract_scan",
        "description": "Klassificera bilden och spara avlästa värden",
        "input_schema": {
            "type": "object",
            "properties": {
                "kind": {
                    "type": "string",
                    "enum": ["pump", "receipt", "odometer", "unknown"],
                    "description": "Vad bilden visar",
                },
                "fuel_quantity": {"type": "number", "description": "Tankad mängd (pump/kvitto)"},
                "price_per_unit": {"type": "number", "description": "Pris per enhet"},
                "total_amount": {"type": "number", "description": "Totalbelopp"},
                "odo_reading": {
                    "type": "integer",
                    "description": "Total mätarställning om instrumentpanel (ej trippmätare)",
                },
                **({"fuel_grade": grade_prop} if grade_labels else {}),
            },
            "required": ["kind"],
        },
    }
    system = (
        "Bilden är antingen (a) en bensinpumps display, (b) ett tankningskvitto, "
        "eller (c) en bils instrumentpanel med mätarställning. Avgör vilket och "
        "sätt 'kind'. Fyll bara i de fält du tydligt kan läsa - gissa aldrig. "
        "För instrumentpanel: returnera den totala mätarställningen (odometer), "
        "inte trippmätaren. Sätt kind='unknown' om bilden inte är någon av dessa."
    )
    return await _run_tool(image_bytes, system, tool, "Vad visar bilden och vilka värden kan du läsa?")


