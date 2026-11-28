import os
from time import perf_counter

from prometheus_client import Counter, Gauge, Histogram, generate_latest
from redis import Redis, RedisError

from app.queue import clean_name
from app.server import serve

REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "route", "status"])
ERRORS = Counter("http_errors_total", "HTTP errors", ["status"])
LATENCY = Histogram("http_request_duration_seconds", "HTTP latency", ["route"],
                    buckets=(.001, .0025, .005, .01, .025, .05, .1, .25, .5, 1, 2))
DB = Histogram("queue_db_operation_seconds", "Redis operation latency", ["operation"])
LENGTH = Gauge("queue_length", "Current shared queue length")
DB_UP = Gauge("queue_db_up", "Application can read Redis")


class RedisQueue:
    def __init__(self, client):
        self.client = client

    def call(self, operation, *args):
        with DB.labels(operation).time():
            try:
                return getattr(self.client, operation)("lab-queue", *args)
            except RedisError as error:
                raise ConnectionError("database unavailable") from error

    def join(self, path, name):
        return self.call("rpush", clean_name(name))

    def take(self, path):
        person = self.call("lpop")
        if person is None:
            raise LookupError("empty")
        return person

    def observe(self, method, path, status, started):
        route = path if path in {"/join", "/next", "/health", "/metrics"} else "unknown"
        REQUESTS.labels(method, route, status).inc()
        LATENCY.labels(route).observe(perf_counter() - started)
        if status >= 400:
            ERRORS.labels(status).inc()

    def metrics(self):
        try:
            LENGTH.set(self.call("llen"))
            DB_UP.set(1)
        except ConnectionError:
            LENGTH.set(float("nan"))
            DB_UP.set(0)
        return generate_latest().decode()


if __name__ == "__main__":
    client = Redis.from_url(os.environ["REDIS_URL"], decode_responses=True,
                            socket_connect_timeout=.5, socket_timeout=.5)
    serve("0.0.0.0", 8000, "/tmp", RedisQueue(client))
