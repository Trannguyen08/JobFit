"""
Comprehensive crawler test script.
Runs all enabled crawlers and reports results with timing info.

Usage:
    python scripts/test_crawlers.py --keyword "python developer" --level junior
"""
import argparse
import asyncio
import json
import os
import sys
import time
from dataclasses import asdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set stdout encoding to UTF-8 on Windows if needed
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from crawlers import get_enabled_crawlers

PASS = "[OK]"
FAIL = "[ERR]"
WARN = "[WARN]"


async def test_crawler(crawler, keyword: str, level: str, limit: int, verbose: bool):
    """Test a single crawler and return result summary."""
    platform = crawler.PLATFORM
    start = time.time()
    try:
        jobs = await crawler.fetch_jobs(keyword, level)
        elapsed = time.time() - start
        count = len(jobs)
        status = PASS if count > 0 else WARN
        print(f"  {status} {platform:<15}  {count:>3} jobs  ({elapsed:.1f}s)")

        if verbose and jobs:
            for job in jobs[:limit]:
                payload = asdict(job)
                payload["raw_text"] = payload["raw_text"][:200] + "..." if len(payload.get("raw_text", "")) > 200 else payload.get("raw_text", "")
                print(f"\n    [{platform}] {job.title} @ {job.company}")
                print(f"    URL: {job.source_url}")
                if job.salary:
                    print(f"    Salary: {job.salary}")
                if job.location:
                    print(f"    Location: {job.location}")
        elif jobs:
            first = jobs[0]
            print(f"    Sample: {first.title} @ {first.company}")

        return {"platform": platform, "count": count, "elapsed": elapsed, "error": None}
    except Exception as exc:
        elapsed = time.time() - start
        print(f"  {FAIL} {platform:<15}  ERROR ({elapsed:.1f}s): {exc}")
        return {"platform": platform, "count": 0, "elapsed": elapsed, "error": str(exc)}


async def main():
    parser = argparse.ArgumentParser(
        description="JobFit crawler test — runs all enabled adapters and prints results.",
    )
    parser.add_argument("--keyword", default="python developer", help="Search keyword")
    parser.add_argument("--level", default="junior", help="Level: intern|fresher|junior|middle|senior|tech_lead")
    parser.add_argument(
        "--sources",
        default="",
        help="Comma-separated list of sources to test (e.g.: careerviet,topcv,itviec,vietnamworks,remotive,jobicy,arbeitnow,remoteok)",
    )
    parser.add_argument("--limit", type=int, default=2, help="Max jobs to display per source")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show full job details")
    parser.add_argument("--parallel", "-p", action="store_true", help="Run crawlers in parallel")
    args = parser.parse_args()

    selected = [item.strip() for item in args.sources.split(",") if item.strip()] or None
    crawlers = get_enabled_crawlers(selected)

    if not crawlers:
        print(f"[FAIL] No enabled crawlers matched: {args.sources}")
        raise SystemExit(1)

    print("\n=== JobFit Crawler Test ===")
    print(f"Keyword : {args.keyword}")
    print(f"Level   : {args.level}")
    print(f"Sources : {', '.join(c.PLATFORM for c in crawlers)}")
    print(f"Mode    : {'parallel' if args.parallel else 'sequential'}\n")

    start_total = time.time()

    if args.parallel:
        tasks = [test_crawler(c, args.keyword, args.level, args.limit, args.verbose) for c in crawlers]
        results = await asyncio.gather(*tasks)
    else:
        results = []
        for crawler in crawlers:
            result = await test_crawler(crawler, args.keyword, args.level, args.limit, args.verbose)
            results.append(result)

    total_elapsed = time.time() - start_total
    total_jobs = sum(r["count"] for r in results)
    passed = sum(1 for r in results if r["count"] > 0)
    failed = sum(1 for r in results if r["error"])
    empty = sum(1 for r in results if r["count"] == 0 and not r["error"])

    print("\n=== Summary ===")
    print(f"  Total jobs found : {total_jobs}")
    print(f"  Sources with data: {passed}/{len(results)}")
    if empty:
        print(f"  Sources with 0 results: {empty}")
    if failed:
        print(f"  Sources with errors: {failed}")
    print(f"  Total time: {total_elapsed:.1f}s\n")

    print(f"{'Platform':<20} {'Jobs':>6} {'Time':>8} {'Status':<10}")
    print("-" * 50)
    for r in results:
        status = PASS if r["count"] > 0 else (FAIL if r["error"] else WARN)
        note = "ERROR" if r["error"] else ("OK" if r["count"] > 0 else "EMPTY")
        print(f"  {r['platform']:<18} {r['count']:>6} {r['elapsed']:>7.1f}s  {status} {note}")

    print()


if __name__ == "__main__":
    asyncio.run(main())
