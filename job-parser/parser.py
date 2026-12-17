"""Асинхронный сбор удалённых вакансий из открытого API Remotive."""
import argparse, asyncio, csv
from collections import Counter
import httpx

URL = "https://remotive.com/api/remote-jobs"

async def fetch(client: httpx.AsyncClient, query: str) -> list[dict]:
    r = await client.get(URL, params={"search": query})
    r.raise_for_status()
    q = query.lower()
    return [j for j in r.json()["jobs"] if q in (j["title"] + " " + " ".join(j.get("tags", []))).lower()]

def unique(batches: list[list[dict]]) -> list[dict]:
    return list({job["id"]: job for batch in batches for job in batch}.values())

def safe(value: str) -> str:
    """Защита от формул при открытии CSV в Excel."""
    return "'" + value if value.startswith(("=", "+", "-", "@")) else value

def save(jobs: list[dict], path: str) -> None:
    fields = ["title", "company_name", "salary", "url"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows({k: safe(str(j.get(k) or "")) for k in fields} for j in jobs)

async def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("queries", nargs="+")
    p.add_argument("-o", "--out", default="jobs.csv")
    args = p.parse_args()
    async with httpx.AsyncClient(timeout=20) as client:
        jobs = unique(await asyncio.gather(*(fetch(client, q) for q in args.queries)))
    save(jobs, args.out)
    print(f"Найдено: {len(jobs)}")
    for company, n in Counter(j["company_name"] for j in jobs).most_common(5):
        print(f"  {company}: {n}")

if __name__ == "__main__":
    asyncio.run(main())
