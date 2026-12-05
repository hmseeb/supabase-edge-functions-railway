#!/usr/bin/env python3
from pathlib import Path

root = Path(__file__).resolve().parents[1]
dockerfile = (root / "images/functions/Dockerfile").read_text()
assert '"--ip", "::"' in dockerfile, (
    "Edge Runtime must listen on :: because Railway private networking is IPv6"
)
assert '"--user-worker-request-idle-timeout", "150000"' in dockerfile, (
    "self-hosted/v0.8.6 sets a 150s user worker idle timeout; main/index.ts keeps its wall clock above it"
)
assert '"--event-worker", "/home/deno/functions/main/events"' in dockerfile, (
    "v0.8.6 routes runtime logs through the events worker"
)
for name in ("main/memory-pressure.ts", "main/logging.ts", "main/events/index.ts", "deno.jsonc"):
    assert (root / "images/functions/functions" / name).is_file(), f"v0.8.6 main router needs {name}"
print("ok: Edge Runtime binds IPv6 and matches v0.8.6 runtime flags")
