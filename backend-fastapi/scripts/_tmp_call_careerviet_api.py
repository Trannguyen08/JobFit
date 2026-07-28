from urllib.request import Request, urlopen


url = "https://internal-api.careerviet.vn/api/v1/js/jsk/jobs/public?keyword=python%20developer&page=1&limit=5&sort=dv"
body = urlopen(
    Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json",
            "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
            "x-lang": "vi",
            "Referer": "https://careerviet.vn/viec-lam/Python-Developer-kc1-vi.html",
        },
    ),
    timeout=20,
).read()
print(body.decode("utf-8", "ignore")[:5000])
