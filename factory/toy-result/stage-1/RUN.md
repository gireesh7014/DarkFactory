# stage-1 — a shared counter

A tiny HTTP service that stores one number in process memory. The counter starts
at `0` when the service starts.

## Build and start

Run from the result repository root (the parent of `stage-1/`):

```sh
docker build -t toy-stage-1 ./stage-1
docker run --rm -p 8080:8080 --cpus=2 --memory=3g toy-stage-1
```

The service binds `0.0.0.0` and reads the listening port from `PORT` (default
`8080`). It is ready as soon as `GET /health` returns `200` (well within the
60-second startup budget). No manual steps are required after `docker run`.

To use a different port:

```sh
docker run --rm -e PORT=9000 -p 9000:9000 --cpus=2 --memory=3g toy-stage-1
```

Dependencies are installed during the Docker build; nothing is fetched at run
time.

## Endpoints

| Request | Response | Effect |
|---|---|---|
| `GET /health` | `200 {"status":"ok"}` | None |
| `GET /counter` | `200 {"value":0}` | Returns the current value; does not change it |
| `POST /counter/increment` | `200 {"value":1}` | Adds exactly 1 and returns the new value |
| `POST /_test/reset` with `{"value":7}` | `204`, empty body | Replaces the value with 7 |

All endpoints are public. JSON responses use
`Content-Type: application/json; charset=utf-8`.

Example session:

```sh
curl localhost:8080/health            # {"status":"ok"}
curl localhost:8080/counter           # {"value":0}
curl -X POST localhost:8080/counter/increment   # {"value":1}
curl -X POST localhost:8080/counter/increment -d '{}'   # {"value":2}
curl localhost:8080/counter           # {"value":2}
curl -X POST localhost:8080/_test/reset -d '{"value":7}'   # 204
curl localhost:8080/counter           # {"value":7}
```

All clients share one counter. Increment accepts an empty request body or `{}`.
Reset is synchronous: once it returns, the next read sees the seeded value.

## Tests

Local checks (no Docker required):

```sh
python3 -m unittest discover -s stage-1/tests -v
```

They cover the four endpoints, shared-state sequencing, increment with empty
and `{}` bodies, synchronous and repeated resets, reset boundaries (0 and
1,000,000), concurrent increments, and error paths (404/405/400).

## Stop

`Ctrl-C` in the foreground, or `docker stop <container>`; `docker run --rm`
removes the container on exit.
