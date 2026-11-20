#!/usr/bin/env python3
from pathlib import Path

root = Path(__file__).resolve().parents[1]
dockerfile = (root / "images/functions/Dockerfile").read_text()
assert '"--ip", "::"' in dockerfile, (
    "Edge Runtime must listen on :: because Railway private networking is IPv6"
)
assert '"--user-worker-request-idle-timeout", "150000"' in dockerfile, (
    "self-hosted/v0.8.4 sets a 150s user worker idle timeout; main/index.ts keeps its wall clock above it"
)
for name in ("main/memory-pressure.ts", "deno.jsonc"):
    assert (root / "images/functions/functions" / name).is_file(), f"v0.8.4 main router needs {name}"
print("ok: Edge Runtime binds IPv6 and matches v0.8.4 runtime flags")
