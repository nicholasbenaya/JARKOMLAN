# NetLab-as-Code: Reproducible Proxy, TLS & Chaos Failover Stack

Containerized network infrastructure lab replacing manual VM setup with an automated Docker Compose topology and a zero-dependency Python chaos/cache verifier.

## Architecture

```text
Client / Verifier (Python stdlib ssl + urllib)
  |
  +--> HTTPS :8443 (TLSv1.2/1.3, OpenSSL X.509 SAN cert) ---> [ nginx-lb ]
  |                                                               |     |
  +--> HTTP  :3128 ---> [ squid-proxy ] ---> HTTP :8080 ----------+     |
                         (X-Cache MISS/HIT)                       v     v
                                                           [upstream-1] [upstream-2]
                                                           (10.250.28.11) (10.250.28.12)
```

- **`cert-gen`** (`alpine/openssl:3.3.2`): one-shot container generating a 2048-bit RSA self-signed X.509 certificate (`CN=netlab.local`, SANs `DNS:netlab.local`, `DNS:nginx-lb`, `DNS:localhost`, `IP:127.0.0.1`) into shared volume `tls_certs`.
- **`upstream-1` & `upstream-2`** (`python:3.12-alpine`): HTTP/1.1 JSON origin servers emitting `X-Upstream-ID` and `Cache-Control: public, max-age=60` on fixed bridge IPs so upstream restarts never suffer from stale DNS caching.
- **`nginx-lb`** (`nginx:1.27-alpine`): round-robin reverse proxy and TLS terminator on `:8080` / `:8443` configured with `max_fails=1 fail_timeout=5s` and `proxy_next_upstream error timeout http_502 http_503 http_504` for zero-5xx failover.
- **`squid-proxy`** (`ubuntu/squid:5.2-22.04_beta`): caching forward proxy on `:3128` caching `nginx-lb:8080` responses in memory and surfacing `X-Cache` / `X-Cache-Lookup` headers.

## Quick Start (1-Command Lab Run)

From the repository root:

```bash
python -m unittest discover -s netlab-chaos -p "test_*.py" -v
docker compose -f netlab-chaos/docker-compose.yml up -d --wait
python netlab-chaos/verify_chaos.py
docker compose -f netlab-chaos/docker-compose.yml down -v
```

## Automated Checks (`verify_chaos.py`)

1. **OpenSSL TLS Handshake & Certificate SAN/CN**: Loads the generated certificate from `nginx-lb` into a strict `ssl.CERT_REQUIRED` context (`check_hostname=True`), connects to `127.0.0.1:8443`, and verifies TLSv1.2/1.3 negotiation plus `CN=netlab.local` and all required DNS/IP SANs.
2. **Round-Robin Load Balancing**: Sends 8 HTTPS probes and verifies HTTP 200 distribution across both `upstream-1` and `upstream-2`.
3. **Chaos Container-Kill Failover & Recovery**: Executes `docker compose kill upstream-1`, asserts 8 consecutive HTTPS requests succeed with zero 5xx responses and 100% routing to `upstream-2`, restarts `upstream-1`, and confirms automatic pool re-entry after `fail_timeout`.
4. **Squid Cache `MISS` -> `HIT`**: Sends a unique cacheable URL twice via `127.0.0.1:3128` and verifies `X-Cache: MISS` on first fetch followed by `X-Cache: HIT` with identical JSON payload on second fetch.
