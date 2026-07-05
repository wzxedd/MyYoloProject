#!/usr/bin/env python3
import json
import os
import sys
import time
import urllib.error
import urllib.request


STATUS_URL = os.environ.get("RDK_STATUS_URL", "http://127.0.0.1:8090/api/status")
REFRESH_SEC = float(os.environ.get("RDK_MONITOR_REFRESH", "0.5"))


def clear():
    sys.stdout.write("\033[2J\033[H")


def fetch_status():
    with urllib.request.urlopen(STATUS_URL, timeout=2.0) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def fmt_target(target, idx):
    sort = target.get("sort") or {}
    bbox = target.get("bbox") or []
    bbox_text = "-"
    if len(bbox) == 4:
        bbox_text = "[%.1f, %.1f, %.1f, %.1f]" % tuple(float(x) for x in bbox)
    return (
        "%d. %-12s score=%-7s route=%-4s action=%-12s bbox=%s"
        % (
            idx,
            str(target.get("class_name", "-")),
            str(target.get("score", "-")),
            str(sort.get("route", "-")),
            str(sort.get("action", "-")),
            bbox_text,
        )
    )


def render(status, error=None):
    clear()
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    print("RDK X5 seal sorting realtime monitor")
    print("=" * 72)
    print("Time       :", now)
    print("Status URL :", STATUS_URL)
    print("Refresh    : %.1fs" % REFRESH_SEC)
    print()

    if error:
        print("SERVICE    : ERROR")
        print("Detail     :", error)
        print()
        print("Check service:")
        print("  cd /userdata/rdkstudio/projects/studio-default-project/MyYoloProject")
        print("  scripts/rdk/rdk_grasp_service.sh status")
        return

    targets = status.get("targets") or []
    sorting = status.get("sorting") or {}
    print("SERVICE    :", "RUNNING" if status.get("running") else "STOPPED")
    print("Error      :", status.get("error"))
    print("FPS        :", status.get("fps"))
    print("Frame ID   :", status.get("frame_id"))
    print("Frame size :", status.get("frame_size"))
    print("Targets    :", len(targets))
    print()
    print("Sorting total :", sorting.get("total", 0))
    print("Sorting counts:", sorting.get("counts", {}))
    print("Last decision :", sorting.get("last"))
    print()
    print("Current targets")
    print("-" * 72)
    if not targets:
        print("No target detected.")
    else:
        for i, target in enumerate(targets[:10], 1):
            print(fmt_target(target, i))
    print()
    print("Open Web UI: http://192.168.128.10:8090/")
    print("Press Ctrl+C to exit.")


def main():
    while True:
        try:
            render(fetch_status())
        except KeyboardInterrupt:
            print("\nMonitor stopped.")
            return 0
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            render({}, error=repr(exc))
        time.sleep(REFRESH_SEC)


if __name__ == "__main__":
    raise SystemExit(main())
