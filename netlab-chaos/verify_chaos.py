import json
import os
import socket
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Mapping

COMPOSE_FILE = Path(__file__).resolve().parent / "docker-compose.yml"
HTTPS_PORT = int(os.environ.get("NETLAB_HTTPS_PORT", "8443"))
SQUID_PORT = int(os.environ.get("NETLAB_SQUID_PORT", "3128"))

REQUIRED_CN = "netlab.local"
REQUIRED_DNS_SANS = {"netlab.local", "nginx-lb", "localhost"}
REQUIRED_IP_SANS = {"127.0.0.1"}


def validate_peer_cert(peercert: dict[str, Any] | None) -> dict[str, Any]:
    if not peercert:
        raise AssertionError("TLS peer certificate dictionary is empty; verification did not run with CERT_REQUIRED")

    common_names = [
        value
        for rdn in peercert.get("subject", ())
        for key, value in rdn
        if key == "commonName"
    ]
    if REQUIRED_CN not in common_names:
        raise AssertionError(f"Expected CN={REQUIRED_CN}, got {common_names}")

    san_entries = peercert.get("subjectAltName", ())
    dns_sans = {val for kind, val in san_entries if kind == "DNS"}
    ip_sans = {val for kind, val in san_entries if kind == "IP Address"}

    missing_dns = REQUIRED_DNS_SANS - dns_sans
    if missing_dns:
        raise AssertionError(f"Certificate missing DNS SANs: {sorted(missing_dns)}")

    missing_ips = REQUIRED_IP_SANS - ip_sans
    if missing_ips:
        raise AssertionError(f"Certificate missing IP SANs: {sorted(missing_ips)}")

    return {
        "cn": common_names[0],
        "dns_sans": sorted(dns_sans),
        "ip_sans": sorted(ip_sans),
    }


def parse_cache_status(headers: Mapping[str, str]) -> str:
    lowered = {k.lower(): v for k, v in headers.items()}
    for header_name in ("x-cache", "x-cache-lookup"):
        raw = lowered.get(header_name, "")
        tokens = raw.replace(",", " ").replace(";", " ").upper().split()
        if "HIT" in tokens:
            return "HIT"
        if "MISS" in tokens:
            return "MISS"
    raise ValueError(f"No HIT/MISS token found in X-Cache or X-Cache-Lookup headers: {dict(headers)}")


def assert_round_robin(statuses: list[int], upstreams: list[str]) -> None:
    if not statuses or len(statuses) != len(upstreams):
        raise AssertionError("Round-robin sample list cannot be empty or mismatched")
    non_200 = [code for code in statuses if code != 200]
    if non_200:
        raise AssertionError(f"Expected all HTTP 200 responses, got non-200 codes: {non_200}")
    observed = set(upstreams)
    expected = {"upstream-1", "upstream-2"}
    if not expected.issubset(observed):
        raise AssertionError(f"Expected traffic across {sorted(expected)}, observed only {sorted(observed)}")


def assert_failover(
    statuses: list[int],
    upstreams: list[str],
    killed: str = "upstream-1",
    survivor: str = "upstream-2",
) -> None:
    if not statuses or len(statuses) != len(upstreams):
        raise AssertionError("Failover sample list cannot be empty or mismatched")
    errors = [code for code in statuses if code >= 500 or code != 200]
    if errors:
        raise AssertionError(f"Zero-5xx failover violated; got status codes: {statuses}")
    observed = set(upstreams)
    if killed in observed:
        raise AssertionError(f"Killed upstream {killed} still appeared in responses: {upstreams}")
    if observed != {survivor}:
        raise AssertionError(f"Expected 100% failover to {survivor}, observed {sorted(observed)}")


def run_compose(*args: str) -> str:
    cmd = ["docker", "compose", "-f", str(COMPOSE_FILE), *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({' '.join(cmd)}):\n{proc.stderr.strip()}")
    return proc.stdout


def fetch_nginx_cert_pem() -> str:
    pem = run_compose("exec", "-T", "nginx-lb", "cat", "/etc/nginx/certs/server.crt")
    if "BEGIN CERTIFICATE" not in pem:
        raise RuntimeError("Failed to retrieve PEM certificate from nginx-lb")
    return pem


def build_verified_ssl_context(cert_pem: str) -> ssl.SSLContext:
    ctx = ssl.create_default_context(cadata=cert_pem)
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.check_hostname = True
    return ctx


def verify_tls_handshake(ctx: ssl.SSLContext) -> dict[str, Any]:
    with socket.create_connection(("127.0.0.1", HTTPS_PORT), timeout=5) as raw_sock:
        with ctx.wrap_socket(raw_sock, server_hostname="netlab.local") as tls_sock:
            tls_version = tls_sock.version()
            if tls_version not in {"TLSv1.2", "TLSv1.3"}:
                raise AssertionError(f"Unexpected TLS protocol version: {tls_version}")
            cert_info = validate_peer_cert(tls_sock.getpeercert())
            cert_info["tls_version"] = tls_version
            return cert_info


def https_probe(ctx: ssl.SSLContext, path: str) -> tuple[int, str, dict[str, Any]]:
    req = urllib.request.Request(
        f"https://127.0.0.1:{HTTPS_PORT}{path}",
        headers={"Host": "netlab.local", "Connection": "close"},
    )
    try:
        with urllib.request.urlopen(req, timeout=5, context=ctx) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            upstream_hdr = resp.headers.get("X-Upstream-ID", "")
            upstream_id = upstream_hdr or body.get("upstream_id", "")
            return resp.status, upstream_id, body
    except urllib.error.HTTPError as exc:
        return exc.code, "", {}


def wait_for_service_healthy(service: str, timeout_sec: float = 20.0) -> None:
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        out = run_compose("ps", "--format", "json", service).strip()
        if out:
            first_line = out.splitlines()[0]
            data = json.loads(first_line)
            if data.get("Health") == "healthy":
                return
        time.sleep(1.0)
    raise TimeoutError(f"Service {service} did not become healthy within {timeout_sec}s")


def squid_fetch(target_url: str) -> tuple[int, dict[str, str], dict[str, Any]]:
    proxy_handler = urllib.request.ProxyHandler({"http": f"http://127.0.0.1:{SQUID_PORT}"})
    opener = urllib.request.build_opener(proxy_handler)
    req = urllib.request.Request(target_url, headers={"Connection": "close"})
    with opener.open(req, timeout=5) as resp:
        headers = dict(resp.headers.items())
        body = json.loads(resp.read().decode("utf-8"))
        return resp.status, headers, body


def main() -> int:
    cert_pem = fetch_nginx_cert_pem()
    ssl_ctx = build_verified_ssl_context(cert_pem)

    tls_summary = verify_tls_handshake(ssl_ctx)
    print(
        f"[PASS] TLS handshake verified ({tls_summary['tls_version']}, "
        f"CN={tls_summary['cn']}, DNS={tls_summary['dns_sans']}, IP={tls_summary['ip_sans']})"
    )

    rr_statuses: list[int] = []
    rr_upstreams: list[str] = []
    for i in range(8):
        code, upstream, _ = https_probe(ssl_ctx, f"/api/round-robin?seq={i}")
        rr_statuses.append(code)
        rr_upstreams.append(upstream)
    assert_round_robin(rr_statuses, rr_upstreams)
    print(f"[PASS] Nginx round-robin active across upstreams: {rr_upstreams}")

    run_compose("kill", "upstream-1")
    try:
        fo_statuses: list[int] = []
        fo_upstreams: list[str] = []
        for i in range(8):
            code, upstream, _ = https_probe(ssl_ctx, f"/api/failover?seq={i}")
            fo_statuses.append(code)
            fo_upstreams.append(upstream)
        assert_failover(fo_statuses, fo_upstreams, killed="upstream-1", survivor="upstream-2")
        print(f"[PASS] Chaos container-kill failover (0 5xx, 100% survivor routing): {fo_upstreams}")
    finally:
        run_compose("start", "upstream-1")

    wait_for_service_healthy("upstream-1")
    # Wait past Nginx fail_timeout=5s so upstream-1 re-enters rotation.
    time.sleep(5.5)
    rec_statuses: list[int] = []
    rec_upstreams: list[str] = []
    for i in range(6):
        code, upstream, _ = https_probe(ssl_ctx, f"/api/recovery?seq={i}")
        rec_statuses.append(code)
        rec_upstreams.append(upstream)
    assert_round_robin(rec_statuses, rec_upstreams)
    print(f"[PASS] Upstream-1 recovery verified in LB pool: {rec_upstreams}")

    cache_url = f"http://nginx-lb:8080/cache?probe={uuid.uuid4().hex}"
    code1, hdrs1, body1 = squid_fetch(cache_url)
    status1 = parse_cache_status(hdrs1)
    if code1 != 200 or status1 != "MISS":
        raise AssertionError(f"Expected initial Squid cache MISS (HTTP 200), got {code1} / {status1}: {hdrs1}")

    code2, hdrs2, body2 = squid_fetch(cache_url)
    status2 = parse_cache_status(hdrs2)
    if code2 != 200 or status2 != "HIT":
        raise AssertionError(f"Expected second Squid cache HIT (HTTP 200), got {code2} / {status2}: {hdrs2}")
    if body1 != body2:
        raise AssertionError(f"Cached payload mismatch: {body1} != {body2}")

    print(
        f"[PASS] Squid proxy caching verified: 1st={status1} "
        f"(X-Cache={hdrs1.get('X-Cache')}), 2nd={status2} (X-Cache={hdrs2.get('X-Cache')})"
    )
    print("ALL NETLAB CHAOS CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
