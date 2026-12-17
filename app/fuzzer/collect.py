from app.errors import BudgetExceededError
from app.fuzzer.beam import ScoredNode


def collect_scored(
    results: list[ScoredNode | None | BaseException],
) -> list[ScoredNode]:
    scored: list[ScoredNode] = []
    budget: BudgetExceededError | None = None
    other: BaseException | None = None
    for item in results:
        if isinstance(item, BudgetExceededError):
            budget = budget or item
        elif isinstance(item, BaseException):
            other = other or item
        elif item is not None:
            scored.append(item)
    if budget is not None:
        raise budget
    if other is not None:
        raise other
    return scored
