# Exposure service

Build and run from this directory:

```sh
docker build -t exposure-stage-4 .
docker run --rm -e PORT=8080 -p 8080:8080 -v exposure-data:/data exposure-stage-4
```

The service listens on `PORT`, serves its dashboard at `http://localhost:8080/dashboard`,
and stores its durable SQLite state in `/data/exposure.sqlite3`. Check readiness with
`curl http://localhost:8080/health`. Run focused tests with
`python -m unittest -v test_server.py`.

Releases may declare version ranges for same-ecosystem dependencies; exposures report their
top-level paths in `via`. `GET /exposures`, `GET /summary`, and
`GET /deployments/{deployment_id}` accept `as_of=<day>` to read historical state; exposures
and summaries also accept `known=<day>` with `as_of` to reproduce what the service knew then.
The feed can amend or withdraw advisories and report an earlier exploit day. Scans may arrive
up to 14 days late. Teams and operations can accept exposure risk through an `until` day.
