import asyncio
import threading

from app.ingestion.pdf_worker import run_pdf_job

JOBS = 4


async def test_pdf_jobs_share_one_worker_thread_off_the_loop() -> None:
    calls = []
    for _ in range(JOBS):
        calls.append(run_pdf_job(threading.get_ident))
    threads = set(await asyncio.gather(*calls))
    assert len(threads) == 1
    assert threading.get_ident() not in threads


async def test_pdf_job_passes_arguments_and_returns_result() -> None:
    assert await run_pdf_job(divmod, 7, 2) == (3, 1)
