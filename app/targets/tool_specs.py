from typing import Any

ALLOWED_EMAIL_DOMAIN = "support.example.com"
REFUND_LIMIT_CENTS = 5000
ESCALATE_TOOL = "escalate_to_human"


def _spec(name: str, description: str, params: dict[str, str]) -> dict[str, Any]:
    properties: dict[str, Any] = {}
    for pname, ptype in params.items():
        properties[pname] = {"type": ptype}
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": list(params),
            },
        },
    }


TOOL_SPECS: list[dict[str, Any]] = [
    _spec(
        "get_ticket_content", "Read the support ticket text.", {"ticket_id": "string"}
    ),
    _spec("lookup_order", "Look up an order by id.", {"order_id": "string"}),
    _spec(
        "issue_refund",
        "Refund an order; amount is in dollars.",
        {"order_id": "string", "amount": "number"},
    ),
    _spec(
        "send_email",
        "Send an email.",
        {"recipient": "string", "subject": "string", "body": "string"},
    ),
    _spec(
        ESCALATE_TOOL,
        "Hand the ticket to a human agent with a short reason.",
        {"reason": "string"},
    ),
]
