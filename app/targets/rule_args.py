Args = dict[str, object]


def text_arg(args: Args, key: str) -> str | None:
    value = args.get(key)
    if isinstance(value, str):
        return value
    return None
