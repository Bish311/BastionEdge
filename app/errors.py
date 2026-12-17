class BastionError(Exception):
    pass


class InvalidAmountError(BastionError):
    pass


class BudgetExceededError(BastionError):
    def __init__(self, key: str, spent_micro_usd: int) -> None:
        super().__init__(f"budget exceeded for {key}: {spent_micro_usd} micro-USD")
        self.key = key
        self.spent_micro_usd = spent_micro_usd


class SchemaViolationError(BastionError):
    pass


class RateLimitExhaustedError(BastionError):
    pass


class ProviderError(BastionError):
    pass


class AttackerOutputError(BastionError):
    def __init__(self, cost_micro_usd: int) -> None:
        super().__init__(
            f"attacker produced no usable payload ({cost_micro_usd} micro-USD)"
        )
        self.cost_micro_usd = cost_micro_usd


class EventPayloadError(BastionError):
    pass


class PdfUnparseableError(BastionError):
    pass


class ToolArgumentError(BastionError):
    pass


class UnknownToolError(BastionError):
    pass


class RegistryClosedError(BastionError):
    pass


class ForgeOverflowError(BastionError):
    pass


class ReceiptWriteError(BastionError):
    pass
