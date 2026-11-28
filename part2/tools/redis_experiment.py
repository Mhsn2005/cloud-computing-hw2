import json
import statistics
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "http://localhost:8010"


def call(route, name=None):
    data = json.dumps({"name": name}).encode() if name is not None else b""
    t = time.perf_counter()
    try:
        with urlopen(Request(BASE + route, data=data), timeout=15) as r:
            return r.status, r.read().decode(), time.perf_counter() - t
    except HTTPError as e:
        return e.code, e.read().decode(), time.perf_counter() - t


def batch(count=200):
    names = [f"student-{i:03}" for i in range(count)]
    with ThreadPoolExecutor(32) as pool:
        joined = list(pool.map(lambda n: call("/join", n), names))
        assert sorted(int(b) for status, b, _ in joined if status == 200) == list(range(1, count + 1)), Counter(r[0] for r in joined)
        taken = list(pool.map(lambda _: call("/next"), names))
        assert Counter(b for status, b, _ in taken if status == 200) == Counter(names)
    assert call("/next")[:2] == (404, "empty")
    return [r[2] for r in joined + taken]


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True).strip()


def prom(path):
    with urlopen("http://localhost:9090/api/v1/" + path) as r:
        return json.load(r)["data"]


if __name__ == "__main__":
    print(docker("ps", "--filter", "label=com.docker.compose.project=hw2-redis"), flush=True)
    assert call("/join", " ")[:2] == (400, "invalid name")
    samples = []
    start = time.monotonic()
    rounds = 0
    while time.monotonic() - start < 125:
        samples.extend(batch())
        assert call("/join", " ")[0] == 400
        rounds += 1
        time.sleep(4)
    print(f"Rounds {rounds}. {len(samples)} valid requests. Mean {statistics.mean(samples)*1000:.2f} ms. Empirical p95 {sorted(samples)[int(.95*len(samples))-1]*1000:.2f} ms.", flush=True)
    queries = {
        "rate": 'sum(rate(http_requests_total{route!="/metrics"}[1m]))',
        "mean": 'sum(rate(http_request_duration_seconds_sum{route!="/metrics"}[1m]))/sum(rate(http_request_duration_seconds_count{route!="/metrics"}[1m]))',
        "p95": 'histogram_quantile(0.95,sum by(le)(rate(http_request_duration_seconds_bucket{route!="/metrics"}[1m])))',
        "errors": 'sum by(status)(rate(http_errors_total[1m]))',
        "redis": 'redis_up or redis_memory_used_bytes or redis_connected_clients',
        "queue": 'max(queue_length)',
        "db_latency": 'sum(rate(queue_db_operation_seconds_sum[1m]))/sum(rate(queue_db_operation_seconds_count[1m]))',
    }
    from pathlib import Path
    Path("work/queries.json").write_text(json.dumps(queries))
    for label, query in queries.items():
        print(label, prom("query?" + urlencode({"query": query})), flush=True)
    assert call("/join", "persist-redis")[:2] == (200, "1")
    docker("stop", "hw2-redis-db-1")
    try:
        print("DB stopped:", call("/join", "must-fail"), flush=True)
        assert call("/next")[:2] == (503, "database unavailable")
        time.sleep(12)
        print("During outage:", prom("query?" + urlencode({"query": "redis_up or queue_db_up"})), flush=True)
    finally:
        docker("rm", "hw2-redis-db-1")
        import os
        os.environ["APP_PORT"] = "8010"
        docker("compose", "-p", "hw2-redis", "--project-directory", "code/part2", "-f",
               "code/part2/compose.yaml", "-f", "code/part2/compose.redis.yaml", "up", "-d", "db")
    for _ in range(30):
        result = call("/next")
        if result[0] == 200:
            break
        time.sleep(1)
    assert result[:2] == (200, "persist-redis"), result
    assert call("/next")[:2] == (404, "empty")
    print("After DB container replacement:", result, flush=True)
    time.sleep(12)
    print("Recovery:", prom("query?" + urlencode({"query": "redis_up or queue_db_up"})), flush=True)
