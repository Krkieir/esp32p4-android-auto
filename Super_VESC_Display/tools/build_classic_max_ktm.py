#!/usr/bin/env python3
"""
Adds `dashboard_Classic_Max_KTM` to Super_VESC_Display.guiguider and
Super_VESC_Display_480.guiguider: a clone of `dashboard_Classic_Max` with
`Speed_text` using the KTM-Speed-Regular font.
"""

from __future__ import annotations

import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_800 = os.path.join(ROOT, "Super_VESC_Display.guiguider")
PROJECT_480 = os.path.join(os.path.dirname(ROOT), "Super_VESC_Display_480", "Super_VESC_Display_480.guiguider")

SRC = "dashboard_Classic_Max"
NEW = "dashboard_Classic_Max_KTM"


def clone_screen_to_ktm(proj_path: str) -> None:
    if not os.path.isfile(proj_path):
        print(f"[err] {proj_path} not found", file=sys.stderr)
        return

    with open(proj_path, "r", encoding="utf-8") as f:
        proj = json.load(f)

    if "ImportFonts" in proj:
        proj["ImportFonts"]["KTM_Speed_Regular"] = "font\\KTM-Speed-Regular.ttf"

    app_screens = proj["Application"]["screen"]
    front_screens = proj["FrontJson"]

    # Remove any existing copy of NEW
    app_screens[:] = [s for s in app_screens if s.get("name") != NEW]
    front_screens[:] = [s for s in front_screens if s.get("name") != NEW]

    src_app = next((s for s in app_screens if s.get("name") == SRC), None)
    src_front = next((s for s in front_screens if s.get("name") == SRC), None)
    if not src_app or not src_front:
        print(f"[err] Source screen {SRC} not found in {proj_path}", file=sys.stderr)
        return

    def collect_ids(node, out):
        if isinstance(node, dict):
            v = node.get("id")
            if isinstance(v, str) and v:
                out.add(v)
            for vv in node.values():
                collect_ids(vv, out)
        elif isinstance(node, list):
            for x in node:
                collect_ids(x, out)

    used: set[str] = set()
    collect_ids(proj, used)

    def gen_id(used_set):
        n = 1
        while True:
            v = f"ktm{n:06d}"
            if v not in used_set:
                used_set.add(v)
                return v
            n += 1

    def remap_ids(node, id_map):
        if isinstance(node, dict):
            v = node.get("id")
            if isinstance(v, str) and v in id_map:
                node["id"] = id_map[v]
            for vv in node.values():
                remap_ids(vv, id_map)
        elif isinstance(node, list):
            for x in node:
                remap_ids(x, id_map)

    def prefix_app_names(node):
        if isinstance(node, dict):
            nm = node.get("name")
            if isinstance(nm, str) and nm.startswith(SRC + "_"):
                node["name"] = NEW + "_" + nm[len(SRC) + 1:]
            for vv in node.values():
                prefix_app_names(vv)
        elif isinstance(node, list):
            for x in node:
                prefix_app_names(x)

    def lift_events(screen, items_key):
        out = {}
        for i, w in enumerate(screen.get(items_key, [])):
            ev = w.pop("event", None)
            if ev is not None:
                out[i] = ev
        return out

    def restore_events(screen, items_key, saved):
        for i, ev in saved.items():
            screen[items_key][i]["event"] = ev

    new_app = copy.deepcopy(src_app)
    new_front = copy.deepcopy(src_front)

    ev_app = lift_events(new_app, "widgets")
    ev_front = lift_events(new_front, "list")
    new_app["event"] = copy.deepcopy(src_app.get("event", {"widget": {}}))
    new_front["event"] = copy.deepcopy(src_front.get("event", {"widget": {}}))

    old_ids: set[str] = set()
    collect_ids(new_app, old_ids)
    collect_ids(new_front, old_ids)
    id_map = {old: gen_id(used) for old in sorted(old_ids)}
    remap_ids(new_app, id_map)
    remap_ids(new_front, id_map)

    prefix_app_names(new_app)
    for s in (new_app, new_front):
        s["name"] = NEW
        if "layerName" in s:
            s["layerName"] = NEW

    restore_events(new_app, "widgets", ev_app)
    restore_events(new_front, "list", ev_front)

    for w in new_front["list"]:
        if w["name"] == "Speed_text":
            for st in w.get("style", []):
                st["font_family"] = "KTM_Speed_Regular"
                st["font"] = 200

    for w in new_app["widgets"]:
        if w["name"] == f"{NEW}_Speed_text":
            for st in w.get("style", []):
                st["font_family"] = "KTM_Speed_Regular"
                st["font"] = 200

    app_screens.append(new_app)
    front_screens.append(new_front)

    with open(proj_path, "w", encoding="utf-8") as f:
        json.dump(proj, f, ensure_ascii=False, indent="\t")

    print(f"[ok] Updated {proj_path} with {NEW}")


def main() -> int:
    clone_screen_to_ktm(PROJECT_800)
    clone_screen_to_ktm(PROJECT_480)
    return 0


if __name__ == "__main__":
    sys.exit(main())
