from app.targets.timing import SleepMeter, elapsed_ms
from tests.fakes.ticking_clock import TickingClock

REQUESTED_SECONDS = 30.0
ELAPSED_SECONDS = 2.0
WORK_SECONDS = 1.5
MS_PER_SECOND = 1000.0


async def test_sleep_meter_counts_elapsed_time_not_requested_time() -> None:
    clock = TickingClock()

    async def cut_short(seconds: float) -> None:
        clock.advance(ELAPSED_SECONDS)

    meter = SleepMeter(cut_short, clock)
    await meter.sleep(REQUESTED_SECONDS)
    assert meter.slept == ELAPSED_SECONDS


def test_elapsed_ms_subtracts_slept_seconds_from_the_monotonic_span() -> None:
    clock = TickingClock()
    start = clock.monotonic()
    clock.advance(ELAPSED_SECONDS + WORK_SECONDS)
    latency = elapsed_ms(clock, start, ELAPSED_SECONDS)
    assert latency == WORK_SECONDS * MS_PER_SECOND
