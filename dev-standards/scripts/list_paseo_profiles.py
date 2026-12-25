# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""列出 Paseo agent profiles 的名稱；加上 --profile 時輸出 `paseo run` 參數。"""

import argparse
import json
import os
import sys
from pathlib import Path


def load_profiles(config_path: Path) -> list[dict]:
    if not config_path.exists():
        raise SystemExit(f"找不到 Paseo 設定檔：{config_path}")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    profiles = config.get("daemon", {}).get("agentProfiles", [])
    if not profiles:
        raise SystemExit(f"{config_path} 沒有設定任何 agent profile")
    return profiles


def run_args(profile: dict) -> list[str]:
    args = ["--provider", profile["provider"], "--model", profile["model"]]
    if profile.get("thinkingOptionId"):
        args += ["--thinking", profile["thinkingOptionId"]]
    if profile.get("modeId"):
        args += ["--mode", profile["modeId"]]
    return args


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", help="profile 的 id 或完整名稱；只輸出這一個")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(os.environ.get("PASEO_HOME", Path.home() / ".paseo")) / "config.json",
    )
    args = parser.parse_args()

    profiles = load_profiles(args.config)
    if args.profile:
        matches = [p for p in profiles if args.profile in (p["id"], p.get("name"))]
        if len(matches) != 1:
            print(f"找到 {len(matches)} 個符合「{args.profile}」的 profile", file=sys.stderr)
            return 2
        print(json.dumps({"name": matches[0].get("name", ""), "runArgs": run_args(matches[0])}, ensure_ascii=False, indent=2))
        return 0
    listing = [{"id": p["id"], "name": p.get("name", ""), "notes": p.get("notes")} for p in profiles]
    print(json.dumps(listing, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
