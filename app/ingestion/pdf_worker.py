import asyncio
import functools
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

PDF_WORKERS = 1
PDF_EXECUTOR = ThreadPoolExecutor(max_workers=PDF_WORKERS, thread_name_prefix="pdf")


async def run_pdf_job[**P, T](
    job: Callable[P, T], *args: P.args, **kwargs: P.kwargs
) -> T:
    loop = asyncio.get_running_loop()
    call = functools.partial(job, *args, **kwargs)
    return await loop.run_in_executor(PDF_EXECUTOR, call)
