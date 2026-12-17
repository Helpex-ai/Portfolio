"""Очередь фоновых задач на asyncio с повторами и экспоненциальной паузой."""
import asyncio, logging
from typing import Any, Awaitable, Callable

Job = Callable[[], Awaitable[Any]]

class JobQueue:
    def __init__(self, workers: int = 4, retries: int = 3, delay: float = 0.5):
        if workers < 1 or retries < 0:
            raise ValueError("workers >= 1, retries >= 0")
        self.workers, self.retries, self.delay = workers, retries, delay
        self.queue: asyncio.Queue[Job] = asyncio.Queue()
        self.failed: list[tuple[Job, Exception]] = []
        self.done = 0

    def add(self, job: Job) -> None:
        self.queue.put_nowait(job)

    async def _run(self, job: Job) -> None:
        for attempt in range(self.retries + 1):
            try:
                await job()
                self.done += 1
                return
            except Exception as e:
                logging.warning("attempt %d failed: %s", attempt + 1, e)
                if attempt == self.retries:
                    self.failed.append((job, e))
                else:
                    await asyncio.sleep(self.delay * 2 ** attempt)

    async def _worker(self) -> None:
        while True:
            job = await self.queue.get()
            try:
                await self._run(job)
            finally:
                self.queue.task_done()

    async def join(self) -> None:
        tasks = [asyncio.create_task(self._worker()) for _ in range(self.workers)]
        await self.queue.join()
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
