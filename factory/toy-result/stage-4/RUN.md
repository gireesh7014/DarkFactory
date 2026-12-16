# stage-4 — concurrent shared counter with chosen increments

A tiny HTTP service that stores one number in process memory and serves a page
at `/` showing the counter value and an increment button. The counter starts at
`0` when the service starts. Stage 1's API is unchanged.

## Build and start

Run from the result repository root (the parent of `stage-4/`):

```sh
docker build -t toy-stage-4 ./stage-4
docker run --rm -p 8080:8080 --cpus=2 --memory=3g toy-stage-4
```

The service binds `0.0.0.0` and reads the listening port from `PORT` (default
`8080`). It is ready as soon as `GET /health` returns `200` (well within the
60-second startup budget). No manual steps are required after `docker run`.

To use a different port:

```sh
docker run --rm -e PORT=9000 -p 9000:9000 --cpus=2 --memory=3g toy-stage-4
```

Dependencies are installed during the Docker build; nothing is fetched at run
time.

## Endpoints

| Request | Response | Effect |
|---|---|---|
| `GET /` | `200 text/html` | Serves the counter page |
| `GET /health` | `200 {"status":"ok"}` | None |
| `GET /counter` | `200 {"value":0}` | Returns the current value; does not change it |
| `POST /counter/increment` with no body, `{}`, or `{"by":1}` | `200 {"value":1}` | Adds exactly 1 and returns the new value |
| `POST /counter/increment` with `{"by":5}` from 7 | `200 {"value":12}` | Adds 5 atomically |
| `POST /counter/increment` with `{"by":0}`, `{"by":-1}`, `{"by":"5"}`, or a fraction | `400` | Does not change the counter |
| `POST /_test/reset` with `{"value":7}` | `204`, empty body | Replaces the value with 7 |

All endpoints are public. JSON responses use
`Content-Type: application/json; charset=utf-8`.

Example session:

```sh
curl localhost:8080/health            # {"status":"ok"}
curl localhost:8080/counter           # {"value":0}
curl -X POST localhost:8080/counter/increment   # {"value":1}
curl -X POST localhost:8080/counter/increment -d '{}'   # {"value":2}
curl -X POST localhost:8080/counter/increment -d '{"by":5}'   # adds five
curl localhost:8080/counter           # {"value":2}
curl -X POST localhost:8080/_test/reset -d '{"value":7}'   # 204
curl localhost:8080/counter           # {"value":7}
```

All clients share one counter. Increment accepts an empty request body or `{}` as
an increment of 1, or a positive integer `by`. Invalid amounts return 400 without
changing the value. The amount is applied under the same lock as the read and
write, so concurrent increments cannot lose an amount. Reset is synchronous: once
it returns, the next read sees the seeded value.

## Page

`GET /` returns HTML with two elements, located by `data-testid`:

- `counter-value` — visible text containing only the current integer
- `increment-button` — a button that POSTs to `/counter/increment` once per click
  and displays the returned value

On load the page reads `GET /counter`; after each click it shows the returned
incremented value. Reloading the page shows the server's current value,
including increments made by another client. All assets are served from the
container; no CDN is used.

## Tests

Local checks (no Docker required):

```sh
python3 -m unittest discover -s stage-4/tests -v
```

They cover the API and page behavior inherited from prior stages, omitted/empty
increment bodies and explicit `by=1`, positive increments, invalid amounts with
unchanged state and a successful next request, six simultaneous 20-client
unit-increment bursts, six simultaneous weighted bursts using amounts 1 through
20, error paths (404/405/400), and the page at `/` (HTML, the two `data-testid`
elements exactly once, no external assets, API working alongside the page).

## Stop

`Ctrl-C` in the foreground, or `docker stop <container>`; `docker run --rm`
removes the container on exit.
