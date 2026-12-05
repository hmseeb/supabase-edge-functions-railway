#!/usr/bin/env python3
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
config = json.loads((root / "template.json").read_text())
services = config["services"]
expected = {
    "db", "gateway", "auth", "rest", "realtime-dev", "storage",
    "meta", "functions", "studio", "pooler",
}
assert set(services) == expected
assert "bucket" not in config, "Railway's API cannot provision bucket instances"
assert [name for name, service in services.items() if "domain" in service] == ["gateway"]
assert services["gateway"]["domain"]["targetPortOnSource"] == 8000
assert services["gateway"]["healthcheckPath"] == "/healthz"
assert services["db"]["volume"]["mountPath"] == "/var/lib/postgresql/data"
assert services["storage"]["volume"]["mountPath"] == "/var/lib/storage"
assert services["storage"]["variables"]["STORAGE_BACKEND"] == "file"
assert services["storage"]["variables"]["FILE_STORAGE_BACKEND_PATH"] == "/var/lib/storage"
ipv6_binds = {
    "auth": ("GOTRUE_API_HOST", "::"),
    "storage": ("SERVER_HOST", "::"),
    "meta": ("PG_META_HOST", "::"),
    "studio": ("HOSTNAME", "::"),
    "rest": ("PGRST_SERVER_HOST", "*6"),
}
for name, (key, value) in ipv6_binds.items():
    actual = services[name]["variables"].get(key)
    assert actual == value, f"{name}.{key} is {actual!r}; Railway private networking is IPv6"
assert "healthcheckPath" not in services["auth"], "Auth migrations outrun Railway's healthcheck window"
assert all("latest" not in service["image"] for service in services.values())
for name in ("gateway", "storage", "studio", "functions"):
    assert "JWT_SECRET" in services[name]["variables"], f"{name} needs JWT_SECRET to derive API keys"

upstream_pins = {
    "auth": "supabase/gotrue:v2.199.0",
    "rest": "postgrest/postgrest:v14.18",
    "realtime-dev": "supabase/realtime:v2.177.1",
    "meta": "supabase/postgres-meta:v0.100.1",
}
for name, image in upstream_pins.items():
    assert services[name]["image"] == image, f"{name} must match self-hosted/v0.8.6: {services[name]['image']}"
for name in ("db", "gateway", "functions", "pooler", "storage", "studio"):
    assert services[name]["image"] == f"ghcr.io/hmseeb/supabase-railway-{name}:v0.8.6-r1", name
assert "PGRST_APP_SETTINGS_JWT_SECRET" not in services["rest"]["variables"], (
    "v0.8.4 stopped exposing JWT_SECRET as a database setting"
)

rt = services["realtime-dev"]["variables"]
assert rt["RELEASE_COOKIE"].startswith("${{secret("), "Realtime needs a generated Erlang cookie (upstream entrypoint is not shipped)"
assert rt["GEN_RPC_SOCKET_IP"] == "127.0.0.1"
assert rt["CLUSTER_STRATEGIES"] == ""
assert "DNS_NODES" not in rt
assert "POSTGREST_URL" not in services["storage"]["variables"], "v0.8.6 dropped POSTGREST_URL"
assert "PGRST_DB_USE_LEGACY_GUCS" not in services["rest"]["variables"]
assert services["auth"]["variables"]["GOTRUE_DB_MAX_IDLE_POOL_SIZE"] == "10"

blob = json.dumps(config)
assert "—" not in blob, "em dash is forbidden in template copy"
refs = re.findall(r"\$\{\{([^}]+)\}\}", blob)
for ref in refs:
    assert not re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-", ref), f"UUID reference: {ref}"
    namespace = ref.split(".", 1)[0].strip()
    if namespace.startswith("secret(") or namespace in {"RAILWAY_PUBLIC_DOMAIN"}:
        continue
    assert namespace in expected, f"unknown reference namespace: {ref}"

print("ok: template topology and references")
