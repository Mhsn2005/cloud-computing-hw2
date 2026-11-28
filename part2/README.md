# Lab queue

Run file tests on Linux from this directory.

```sh
python -m pip install -r requirements-dev.txt
pytest
```

Set `APP_PORT=8000` in a local `.env`, then run:

```sh
docker compose up -d --build --scale app=3
python tools/concurrent_join.py --url http://localhost:8000 --drain
```

Single replica with a direct port: `docker compose -f compose.yaml -f compose.single.yaml up -d --build`.
Import the collection in `postman/` and set its `baseUrl` to the published port.

For Redis and Prometheus, use a separate project and an empty test queue:

```sh
APP_PORT=8010 docker compose -p hw2-redis -f compose.yaml -f compose.redis.yaml up -d --build --scale app=3
python tools/redis_experiment.py
```

Prometheus uses `localhost:9090`. The experiment intentionally stops and recreates that project's Redis container.
