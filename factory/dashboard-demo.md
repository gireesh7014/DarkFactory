# Try the Exposure dashboard

This example reproduces the [dashboard screenshot](assets/exposure-dashboard.png) with data for four fictional deployments. It uses the [Stage 4 image](exposure/stage-4/Dockerfile) unchanged. You need Docker and Bash on Linux, macOS or WSL2. No BAND account or model key is needed.

## Start a disposable fleet

Run the block from the root of `DarkFactory`. It starts a new container on localhost port 18080 with an anonymous volume. The initialization request runs only inside that new container. It replaces the contents of its empty database. The sample names and tokens below are local demo values.

```bash
(
  set -eu
  docker build -t exposure-preview factory/exposure/stage-4
  id=$(docker run --rm -d --name exposure-preview -v /data -p 127.0.0.1:18080:8080 exposure-preview)
  docker exec -i "$id" python - <<'PY'
import json
import time
from itertools import count
from urllib.request import Request, urlopen

base = "http://127.0.0.1:8080"
for attempt in range(50):
    try:
        with urlopen(base + "/health", timeout=1) as response:
            if json.load(response)["status"] == "ok":
                break
    except OSError:
        time.sleep(0.2)
else:
    raise SystemExit("The service did not start. Check docker logs exposure-preview.")

sequence = count(1)
def post(path, body, role=None):
    headers = {"Content-Type": "application/json"}
    if role:
        headers["Authorization"] = "Bearer " + role + "-demo"
        headers["Idempotency-Key"] = "preview-" + str(next(sequence))
    request = Request(base + path, json.dumps(body).encode(), headers)
    with urlopen(request, timeout=5) as response:
        response.read()

fleet = [
    ("gateway", "wren", "kestrel"),
    ("checkout", "plain", "harbor"),
    ("catalog", "wren", "saffron"),
    ("inbox", "plain", "orbit"),
]
post("/_test/reset", {
    "teams": [{"team_id": "north", "token": "north-demo"}],
    "deployments": [{"deployment_id": name, "team_id": "north", "criticality": 3,
                     "windows": [0, 3]} for name, _, _ in fleet],
    "feed_token": "feed-demo", "scanner_token": "scanner-demo", "ops_token": "ops-demo",
})
for _, ecosystem, package in fleet:
    for version in ["1.0.0", "2.0.0"]:
        post("/releases", {"ecosystem": ecosystem, "package": package,
                           "version": version, "day": 0}, "feed")
for name, ecosystem, package in fleet:
    post(f"/deployments/{name}/scans", {"day": 1, "packages": [
        {"ecosystem": ecosystem, "package": package, "version": "1.0.0"}
    ]}, "scanner")
for i, (_, ecosystem, package) in enumerate(fleet):
    post("/advisories", {
        "advisory_id": f"ADV-{i+1:02d}", "package": package, "ecosystem": ecosystem,
        "ranges": [{"introduced": "1.0.0", "fixed": "2.0.0"}],
        "severity": 70 + i * 5, "likelihood": 180 + i * 40, "day": 3 + i,
    }, "feed")
print("Open http://127.0.0.1:18080/dashboard and enter ops-demo.")
PY
)
```

## Explore the result

1. Open the [local dashboard](http://127.0.0.1:18080/dashboard), enter `ops-demo` and choose **Open dashboard**.
2. Check day 6. The fleet has four open exposures, zero overdue, zero exploited and a risk total of 930.
3. Choose **wren**. The table shows `catalog` and `gateway`. Choose **plain** to see `checkout` and `inbox`. The summary cards still describe the whole fleet.
4. Choose **All ecosystems** and **Refresh**. All four rows return.

The same data is available over HTTP. This read asks what the service knew on day 4 about day 4. At that point only the first two advisories had arrived.

```bash
curl -fsS -H 'Authorization: Bearer ops-demo' 'http://127.0.0.1:18080/summary?as_of=4&known=4'
```

## Stop the demo

Docker removes the disposable container and its anonymous volume when the container stops.

```bash
docker stop exposure-preview
```

[Back to the project](../README.md) · [Stage 4 startup guide](exposure/stage-4/RUN.md)
