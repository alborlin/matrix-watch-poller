#!/usr/bin/env python3
"""
Matrix Watch Poller — Background polling script for Matrix room monitoring.

This script polls Matrix rooms via a matrix-nio REST bridge and exits when
new messages are found. Designed to run as a background process launched by
an AI agent (Claude Code), enabling a non-blocking poll loop.

The Cycle:
  1. Agent saves baseline event IDs to BASELINE_FILE
  2. Agent launches this script in background (run_in_background=true, timeout=600000)
  3. Script polls every POLL_INTERVAL seconds silently
  4. New messages found → prints them to stdout and EXITS
  5. Agent reads output, responds, adds sent event_id to baseline, restarts script

Usage:
  python3 matrix_poll.py                    # Use defaults
  python3 matrix_poll.py --interval 15      # Custom poll interval
  python3 matrix_poll.py --baseline /path   # Custom baseline file
"""

import urllib.request
import urllib.parse
import json
import time
import argparse
import sys


def parse_args():
    parser = argparse.ArgumentParser(description="Matrix room background poller")
    parser.add_argument("--api", default="http://localhost:8090", help="Bridge API URL")
    parser.add_argument("--key", default="3f056b62903601bf86f65e1ac2336ae035a3176b69f74f7a", help="API key")
    parser.add_argument("--self", default="@acei:acesquad.games", dest="self_account", help="Self account to filter")
    parser.add_argument("--baseline", default="/tmp/matrix_watch_baseline.json", help="Baseline event IDs file")
    parser.add_argument("--interval", type=int, default=8, help="Poll interval in seconds")
    parser.add_argument("--rooms", default=None, help="JSON file with room list (optional)")
    return parser.parse_args()


# Default rooms — edit this list or pass --rooms flag
DEFAULT_ROOMS = [
    ("Ace Red", "!SJODLXFVQyVDknOuip:acesquad.games"),
    ("Ace Orange", "!bJkLZkHsLYWjFhUOFz:acesquad.games"),
    ("Ace Blue", "!WjYEdKJtCABIMzegNR:acesquad.games"),
    ("Ace White", "!McwAvSDeeifXxOVpnK:acesquad.games"),
    ("Ace Silver", "!uqXlndtznqqboHecBn:acesquad.games"),
]


def load_baseline(path):
    try:
        with open(path) as f:
            return set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        print(f"WARNING: Could not load baseline from {path}, starting fresh", flush=True)
        return set()


def save_baseline(path, baseline):
    with open(path, "w") as f:
        json.dump(list(baseline), f)


def poll_room(api, key, room_id):
    encoded = urllib.parse.quote(room_id, safe="")
    req = urllib.request.Request(
        f"{api}/messages/{encoded}?limit=30",
        headers={"X-API-Key": key},
    )
    resp = urllib.request.urlopen(req, timeout=15)
    data = json.loads(resp.read())
    return data.get("messages", [])


def main():
    args = parse_args()

    if args.rooms:
        with open(args.rooms) as f:
            rooms = [(r["name"], r["room_id"]) for r in json.load(f)]
    else:
        rooms = DEFAULT_ROOMS

    baseline = load_baseline(args.baseline)

    while True:
        time.sleep(args.interval)
        new_found = {}

        for name, room_id in rooms:
            try:
                messages = poll_room(args.api, args.key, room_id)
                all_ids = [m["event_id"] for m in messages]
                new_msgs = [
                    m for m in messages
                    if m["event_id"] not in baseline and m.get("sender") != args.self_account
                ]
                baseline.update(all_ids)
                if new_msgs:
                    new_found[name] = {"room_id": room_id, "messages": new_msgs}
            except Exception as e:
                print(f"{name}: ERROR {e}", flush=True)

        if new_found:
            for name, info in new_found.items():
                print(f"NEW in {name}: {len(info['messages'])} message(s)", flush=True)
                for m in info["messages"]:
                    sender = m.get("sender", "?").split(":")[0].lstrip("@")
                    body = m.get("body", "")[:200]
                    msgtype = m.get("msgtype", "")
                    mxc = m.get("mxc_url", "")
                    extra = f" [IMAGE mxc={mxc}]" if msgtype == "m.image" else ""
                    print(f"  [{sender}] {body}{extra}", flush=True)
            save_baseline(args.baseline, baseline)
            break  # EXIT — agent responds, then restarts this script


if __name__ == "__main__":
    main()
