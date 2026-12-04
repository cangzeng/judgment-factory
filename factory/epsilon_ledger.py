#!/usr/bin/env python3
"""
ε 账本管理脚本 — 追加条目、验证规则、生成年报

用法：
    python epsilon_ledger.py add <entry_json>     # 追加条目
    python epsilon_ledger.py validate             # 验证账本规则
    python epsilon_ledger.py report               # 生成 ε 年报
"""

import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path


LEDGER_PATH = Path(__file__).parent / "epsilon_ledger.json"


def load_ledger():
    with open(LEDGER_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_ledger(ledger):
    with open(LEDGER_PATH, 'w', encoding='utf-8') as f:
        json.dump(ledger, f, indent=2, ensure_ascii=False)


def add_entry(entry_data):
    """追加条目，自动填充 run_id 和 timestamp"""
    ledger = load_ledger()

    entry = {
        "run_id": str(uuid.uuid4()),
        "package_id": entry_data.get("package_id", "JF-UNKNOWN"),
        "claimant": entry_data.get("claimant", "unknown"),
        "canary_set": entry_data.get("canary_set", []),
        "boundary_set": entry_data.get("boundary_set", []),
        "false_pass": entry_data.get("false_pass", 0),
        "false_reject": entry_data.get("false_reject", 0),
        "trials": entry_data.get("trials", {"canary": 0, "boundary": 0}),
        "environment_tag": entry_data.get("environment_tag", "unknown"),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    # 规则 1：金丝雀假过率 > 0 即拒绝
    if entry["false_pass"] > 0:
        print(f"REJECTED: false_pass={entry['false_pass']} > 0，该包回炉不上架")
        return None

    ledger["entries"].append(entry)
    save_ledger(ledger)
    print(f"ADDED: {entry['run_id']}")
    return entry


def validate_ledger():
    """验证账本规则"""
    ledger = load_ledger()
    errors = []

    for i, entry in enumerate(ledger["entries"]):
        # 检查必填字段
        required = ["run_id", "package_id", "claimant", "canary_set",
                    "boundary_set", "false_pass", "false_reject",
                    "trials", "environment_tag", "timestamp"]
        for field in required:
            if field not in entry:
                errors.append(f"Entry {i}: missing field '{field}'")

        # 规则 1：假过率必须为 0
        if entry.get("false_pass", 0) > 0:
            errors.append(f"Entry {i}: false_pass={entry['false_pass']} > 0 (rule violation)")

        # 检查 trials 结构
        trials = entry.get("trials", {})
        if "canary" not in trials or "boundary" not in trials:
            errors.append(f"Entry {i}: trials missing 'canary' or 'boundary'")

    if errors:
        print("VALIDATION FAILED:")
        for e in errors:
            print(f"  - {e}")
        return False
    else:
        print(f"VALIDATION PASSED: {len(ledger['entries'])} entries, all rules satisfied")
        return True


def generate_report():
    """生成 ε 年报"""
    ledger = load_ledger()
    entries = ledger["entries"]

    if not entries:
        print("No entries in ledger")
        return

    total_canary = sum(e["trials"]["canary"] for e in entries)
    total_boundary = sum(e["trials"]["boundary"] for e in entries)
    total_false_pass = sum(e["false_pass"] for e in entries)
    total_false_reject = sum(e["false_reject"] for e in entries)

    print("=" * 60)
    print("ε 年报 — 判词工厂质量报告")
    print("=" * 60)
    print(f"报告生成时间: {datetime.now(timezone.utc).isoformat()}")
    print(f"账本版本: {ledger['ledger_version']}")
    print(f"冻结时间: {ledger.get('frozen_at', 'N/A')}")
    print()
    print(f"总跑测次数: {len(entries)}")
    print(f"金丝雀测试总数: {total_canary}")
    print(f"边界测试总数: {total_boundary}")
    print()
    print(f"假过率 (false_pass): {total_false_pass}/{total_canary} = {total_false_pass/total_canary*100 if total_canary else 0:.2f}%")
    print(f"假拒率 (false_reject): {total_false_reject}/{total_boundary} = {total_false_reject/total_boundary*100 if total_boundary else 0:.2f}%")
    print()

    # 按环境 tag 分组
    env_groups = {}
    for e in entries:
        tag = e["environment_tag"]
        if tag not in env_groups:
            env_groups[tag] = []
        env_groups[tag].append(e)

    print("按环境分组:")
    for tag, group in env_groups.items():
        print(f"  {tag}: {len(group)} 次跑测")

    print("=" * 60)


def main():
    if len(sys.argv) < 2:
        print("Usage: python epsilon_ledger.py [add|validate|report]")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "add":
        if len(sys.argv) < 3:
            print("Usage: python epsilon_ledger.py add <entry_json>")
            sys.exit(1)
        with open(sys.argv[2], 'r', encoding='utf-8') as f:
            entry_data = json.load(f)
        add_entry(entry_data)

    elif cmd == "validate":
        validate_ledger()

    elif cmd == "report":
        generate_report()

    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()
