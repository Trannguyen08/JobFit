import gzip
from urllib.request import Request, urlopen


url = "https://careerviet.vn/viec-lam/Python-Developer-kc1-vi.html"
body = urlopen(
    Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
        },
    ),
    timeout=20,
).read()
if body.startswith(b"\x1f\x8b"):
    body = gzip.decompress(body)
html = body.decode("utf-8", "ignore")

print("len", len(html))
print(html[:500])
print([(token, html.find(token)) for token in ["job-item", "job-list", "data-job", "company", "ks3", "search-job", "/jobs/", ".html"]])
for token in ["__next_f", "jobName", "jobTitle", "companyName", "job_title", "jobList", "items"]:
    idx = html.find(token)
    print("TOKEN", token, idx, html[max(0, idx - 150): idx + 350].replace("\n", " ")[:500] if idx >= 0 else "")
for token in ["api", "jobs/search", "search-job", "keyword", "careerbuilder.vn", "ajax"]:
    idx = html.find(token)
    print("API_TOKEN", token, idx, html[max(0, idx - 250): idx + 500].replace("\n", " ")[:700] if idx >= 0 else "")

seen = set()
for part in html.split('href="')[1:]:
    href = part.split('"', 1)[0]
    if ("/search-job/" not in href and "/viec-lam/" not in href) or href in seen:
        continue
    seen.add(href)
    idx = html.find(href)
    snippet = html[max(0, idx - 120): idx + 220].replace("\n", " ")
    print(href)
    print(snippet[:300])
