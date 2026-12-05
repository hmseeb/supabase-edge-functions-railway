#!/usr/bin/env python3
"""Apply template.json (images + variables) onto the published config.

  bump.py draft    fresh template UUID, fresh service/volume UUIDs, NOT published
  bump.py publish  upsert the PUBLISHED template in place (same id)
  bump.py diff     print what would change against the published config
"""

import copy
import json
import pathlib
import sys
import uuid
from typing import Any

SKILL = pathlib.Path("~/.claude/skills/create-template-for-railway/scripts").expanduser()
sys.path.insert(0, str(SKILL))
import rw  # pyright: ignore[reportMissingImports]

ROOT = pathlib.Path(__file__).parent
WORKSPACE = "fc4796db-2c6c-4354-a564-d4a1d900af53"
PUBLISHED_ID = "674917a9-be35-4b28-b5f2-a697c199f41a"
SHEET = json.loads((ROOT / "template.json").read_text())

RELEASE_COOKIE_DESC = "Generated Erlang cookie for the single Realtime node. Do not change."


def published() -> dict[str, Any]:
    t = rw.gql(
        "query($id:String!){template(id:$id){serializedConfig}}", {"id": PUBLISHED_ID}
    )["template"]["serializedConfig"]
    return json.loads(t) if isinstance(t, str) else t


def apply_sheet(config: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(config)
    by_name = {s["name"]: s for s in out["services"].values()}
    assert set(by_name) == set(SHEET["services"]), (sorted(by_name), sorted(SHEET["services"]))
    for name, want in SHEET["services"].items():
        svc = by_name[name]
        svc["source"] = {"image": want["image"]}
        old = svc.get("variables", {})
        new: dict[str, Any] = {}
        for key, value in want["variables"].items():
            spec = dict(old.get(key, {"isOptional": value == ""}))
            spec["defaultValue"] = value
            spec["isOptional"] = spec.get("isOptional", value == "")
            if key == "RELEASE_COOKIE":
                spec["description"] = RELEASE_COOKIE_DESC
            new[key] = spec
        svc["variables"] = new
        deploy = svc.setdefault("deploy", {})
        if want.get("startCommand"):
            deploy["startCommand"] = want["startCommand"]
        if want.get("healthcheckPath"):
            deploy["healthcheckPath"] = want["healthcheckPath"]
    return out


def fresh(config: dict[str, Any]) -> dict[str, Any]:
    ids = {old: str(uuid.uuid4()) for old in config["services"]}
    out: dict[str, Any] = {"services": {}}
    for old, svc in config["services"].items():
        c = copy.deepcopy(svc)
        if c.get("volumeMounts"):
            c["volumeMounts"] = {str(uuid.uuid4()): m for m in c["volumeMounts"].values()}
        out["services"][ids[old]] = c
    return out


def upsert(template_id: str, name: str, config: dict[str, Any]) -> dict[str, Any]:
    return rw.gql(
        """mutation($id: String!, $input: TemplateUpsertConfigInput!) {
             templateUpsertConfig(id: $id, input: $input) { id code }
           }""",
        {
            "id": template_id,
            "input": {
                "name": name,
                "workspaceId": WORKSPACE,
                "serializedConfig": config,
                "canvasConfig": {},
            },
        },
        internal=True,
    )["templateUpsertConfig"]


def main() -> None:
    mode = sys.argv[1]
    base = published()
    target = apply_sheet(base)
    if mode == "diff":
        a = {s["name"]: s for s in base["services"].values()}
        b = {s["name"]: s for s in target["services"].values()}
        for n in sorted(a):
            if a[n]["source"] != b[n]["source"]:
                print(n, "image", a[n]["source"]["image"], "->", b[n]["source"]["image"])
            for k in sorted(set(a[n]["variables"]) | set(b[n]["variables"])):
                x = a[n]["variables"].get(k, {}).get("defaultValue")
                y = b[n]["variables"].get(k, {}).get("defaultValue")
                if x != y:
                    print(n, k, repr(x), "->", repr(y))
    elif mode == "draft":
        tid = str(uuid.uuid4())
        saved = upsert(tid, "Supabase Bump Draft 20261205", fresh(target))
        print(json.dumps(saved))
    elif mode == "publish":
        saved = upsert(PUBLISHED_ID, SHEET["name"], target)
        print(json.dumps(saved))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
