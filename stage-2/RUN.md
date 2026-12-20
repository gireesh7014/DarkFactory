# Exposure service

Build and run from this directory:

```sh
docker build -t exposure-stage-2 .
docker run --rm -e PORT=8080 -p 8080:8080 -v exposure-data:/data exposure-stage-2
```

The service listens on `PORT`, serves its dashboard at `http://localhost:8080/dashboard`,
and stores its durable SQLite state in `/data/exposure.sqlite3`. Check readiness with
`curl http://localhost:8080/health`. Run focused tests with
`python -m unittest -v test_server.py`.
