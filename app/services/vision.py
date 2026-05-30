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


async def scan_pump(image_bytes: bytes, grade_labels: list[str]) -> dict:
    """Läs liter, pris/enhet, totalbelopp och ev. bränslegrad från en pumpskärm."""
    grade_prop = {
        "type": "string",
        "description": (
            "Bränslegrad om den syns på skärmen. Använd ETT av: "
            + ", ".join(grade_labels)
            + ". Lämna tomt om graden inte tydligt framgår (vanligt - "
            "oktantal väljs ofta på pumpen, inte på skärmen)."
        ),
    }
    tool = {
        "name": "extract_pump",
        "description": "Spara avlästa värden från en bensinpumps display",
        "input_schema": {
            "type": "object",
            "properties": {
                "fuel_quantity": {"type": "number", "description": "Tankad mängd (liter/kWh/kg)"},
                "price_per_unit": {"type": "number", "description": "Pris per enhet"},
                "total_amount": {"type": "number", "description": "Totalbelopp att betala"},
                **({"fuel_grade": grade_prop} if grade_labels else {}),
            },
        },
    }
    system = (
        "Du läser av en bensinpumps display. Extrahera de numeriska värdena "
        "exakt. Gissa inte värden som inte syns - lämna fältet tomt då."
    )
    return await _run_tool(image_bytes, system, tool, "Läs av pumpskärmen.")


async def scan_receipt(image_bytes: bytes) -> dict:
    """Läs totalbelopp och mängd från ett tankningskvitto."""
    tool = {
        "name": "extract_receipt",
        "description": "Spara avlästa värden från ett tankningskvitto",
        "input_schema": {
            "type": "object",
            "properties": {
                "total_amount": {"type": "number", "description": "Totalbelopp"},
                "fuel_quantity": {"type": "number", "description": "Tankad mängd"},
                "price_per_unit": {"type": "number", "description": "Pris per enhet om det anges"},
            },
        },
    }
    system = (
        "Du läser av ett tankningskvitto. Extrahera totalbelopp och tankad "
        "mängd. Lämna fält tomma om de inte framgår."
    )
    return await _run_tool(image_bytes, system, tool, "Läs av kvittot.")


async def scan_odometer(image_bytes: bytes) -> dict:
    """Läs mätarställningen från en instrumentpanel."""
    tool = {
        "name": "extract_odometer",
        "description": "Spara avläst mätarställning",
        "input_schema": {
            "type": "object",
            "properties": {
                "odo_reading": {
                    "type": "integer",
                    "description": "Totala mätarställningen (odometer), inte trippmätaren",
                },
            },
        },
    }
    system = (
        "Du läser av en bils instrumentpanel. Returnera den totala "
        "mätarställningen (odometer) som ett heltal. Förväxla inte med "
        "trippmätare (ofta kortare, med decimal)."
    )
    return await _run_tool(image_bytes, system, tool, "Läs av mätarställningen.")
