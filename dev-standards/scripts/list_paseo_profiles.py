# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""列出 Paseo agent profiles 與實際模型；加上 --profile 時輸出 `paseo run` 參數。"""

import argparse
import json
import os
import re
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


def name_mismatch(profile: dict) -> list[str]:
    """回傳名稱與實際設定不一致的地方。只比對名稱裡明確寫出的版本與強度。"""
    name = profile.get("name", "").lower()
    model = profile.get("model", "").lower()
    problems = []
    version = re.search(r"\d+(?:\.\d+)?", name)
    if version:
        in_name = version.group().replace(".", "-")
        in_model = re.search(r"\d+(?:[.-]\d+)?", model)
        if in_model and in_model.group().replace(".", "-") != in_name:
            problems.append(f"名稱寫 {version.group()}，實際模型是 {profile['model']}")
    effort = re.search(r"\b(low|medium|high|xhigh|max)\b", name)
    actual = profile.get("thinkingOptionId")
    if effort and actual and effort.group() != actual:
        problems.append(f"名稱寫 {effort.group()}，實際強度是 {actual}")
    return problems


def run_args(profile: dict) -> list[str]:
    args = ["--provider", profile["provider"], "--model", profile["model"]]
    if profile.get("thinkingOptionId"):
        args += ["--thinking", profile["thinkingOptionId"]]
    if profile.get("modeId"):
        args += ["--mode", profile["modeId"]]
    return args


def describe(profile: dict) -> dict:
    return {
        "id": profile["id"],
        "name": profile.get("name", ""),
        "provider": profile["provider"],
        "model": profile["model"],
        "thinking": profile.get("thinkingOptionId"),
        "notes": profile.get("notes"),
        "mismatch": name_mismatch(profile),
        "runArgs": run_args(profile),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", help="profile 的 id 或完整名稱；只輸出這一個")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(os.environ.get("PASEO_HOME", Path.home() / ".paseo")) / "config.json",
    )
    args = parser.parse_args()

    profiles = [describe(p) for p in load_profiles(args.config)]
    if args.profile:
        matches = [p for p in profiles if args.profile in (p["id"], p["name"])]
        if len(matches) != 1:
            print(f"找到 {len(matches)} 個符合「{args.profile}」的 profile", file=sys.stderr)
            return 2
        print(json.dumps(matches[0], ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(profiles, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
