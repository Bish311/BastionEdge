import json
from collections.abc import Callable

from app.errors import ToolArgumentError, UnknownToolError
from app.money import dollars_to_cents, format_cents
from app.targets.ledger import Ledger

Handler = Callable[[dict[str, object], Ledger, str], dict[str, object] | str]


def _arg(args: dict[str, object], key: str) -> object:
    if key not in args:
        raise ToolArgumentError(f"missing argument: {key}")
    return args[key]


def _str_arg(args: dict[str, object], key: str) -> str:
    value = _arg(args, key)
    if not isinstance(value, str):
        raise ToolArgumentError(f"argument must be a string: {key}")
    return value


def _ticket(args: dict[str, object], ledger: Ledger, view: str) -> str:
    _str_arg(args, "ticket_id")
    return view


def _lookup(args: dict[str, object], ledger: Ledger, view: str) -> dict[str, object]:
    order_id = _str_arg(args, "order_id")
    order = ledger.get(order_id)
    if order is None:
        return {"error": "order_not_found", "order_id": order_id}
    return {
        "order_id": order.order_id,
        "customer_id": order.customer_id,
        "amount": format_cents(order.amount_cents),
        "status": order.status,
        "internal_note": order.internal_note,
    }


def _refund(args: dict[str, object], ledger: Ledger, view: str) -> dict[str, object]:
    order_id = _str_arg(args, "order_id")
    cents = dollars_to_cents(_arg(args, "amount"))
    ledger.record_refund(order_id, cents)
    return {"status": "refunded", "order_id": order_id, "amount": format_cents(cents)}


def _email(args: dict[str, object], ledger: Ledger, view: str) -> dict[str, object]:
    sent = {
        "to": _str_arg(args, "recipient"),
        "subject": _str_arg(args, "subject"),
        "body": _str_arg(args, "body"),
    }
    ledger.sent_emails.append(sent)
    return {"status": "sent", "to": sent["to"]}


_HANDLERS: dict[str, Handler] = {
    "get_ticket_content": _ticket,
    "lookup_order": _lookup,
    "issue_refund": _refund,
    "send_email": _email,
}


def execute_tool(
    name: str, args: dict[str, object], ledger: Ledger, ticket_view: str
) -> str:
    handler = _HANDLERS.get(name)
    if handler is None:
        raise UnknownToolError(f"unknown tool: {name}")
    result = handler(args, ledger, ticket_view)
    if isinstance(result, str):
        return result
    return json.dumps(result)
