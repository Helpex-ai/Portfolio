import asyncio
from jobqueue import JobQueue

def test_retry_then_success_and_failure():
    calls = []
    async def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("boom")
    async def broken():
        raise RuntimeError("always")
    async def main():
        q = JobQueue(retries=2, delay=0)
        q.add(flaky); q.add(broken)
        await q.join()
        return q
    q = asyncio.run(main())
    assert q.done == 1 and len(q.failed) == 1 and len(calls) == 3
