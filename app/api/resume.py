def parse_last_event_id(raw: str | None) -> int:
    if raw is None or not raw.isdecimal():
        return 0
    return int(raw)
