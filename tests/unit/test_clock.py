from datetime import UTC, datetime, timedelta

from app.clock import Clock, FixedClock, SystemClock


def test_fixed_clock_steps() -> None:
    clock = FixedClock(datetime(2026, 11, 28, tzinfo=UTC), timedelta(seconds=1))
    assert clock.now().second == 0
    assert clock.now().second == 1


def test_fixed_clock_without_step_is_constant() -> None:
    clock = FixedClock(datetime(2026, 11, 28, tzinfo=UTC))
    assert clock.now() == clock.now()


def test_system_clock_is_utc_aware() -> None:
    clock: Clock = SystemClock()
    assert clock.now().utcoffset() == timedelta(0)


def test_fixed_clock_monotonic_follows_the_step() -> None:
    clock = FixedClock(datetime(2026, 11, 28, tzinfo=UTC), timedelta(seconds=2))
    first = clock.monotonic()
    assert clock.monotonic() - first == 2.0


def test_system_clock_monotonic_never_goes_back() -> None:
    clock: Clock = SystemClock()
    first = clock.monotonic()
    assert clock.monotonic() >= first
