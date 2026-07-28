import gzip
import re
from urllib.parse import urljoin
from urllib.request import Request, urlopen


BASE = "https://careerviet.vn/viec-lam/Python-Developer-kc1-vi.html"


def fetch(url: str) -> str:
    body = urlopen(
        Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8"}),
        timeout=25,
    ).read()
    if body.startswith(b"\x1f\x8b"):
        body = gzip.decompress(body)
    return body.decode("utf-8", "ignore")


html = fetch(BASE)
srcs = re.findall(r'<script[^>]+src="([^"]+\.js)"', html)
print("scripts", len(srcs))
needles = ["job-search", "search-job", "jobSearch", "searchJob", "/api/", "graphql", "keyword", "jobs"]
for src in srcs:
    url = urljoin(BASE, src)
    try:
        text = fetch(url)
    except Exception as exc:
        print("ERR", url, exc)
        continue
    hits = [needle for needle in needles if needle in text]
    if not hits:
        continue
    print("\nCHUNK", url, hits, "len", len(text))
    for needle in ["baseURL", "axios.create", "bc=", "TJ=", "https://", "/jsk/jobs/", "/jsk/jobs?", "SEARCH", "searchJob", "getJobs", "jobSearch"] + hits[:4]:
        idx = text.find(needle)
        if idx >= 0:
            print(needle, text[max(0, idx - 400):idx + 900])
