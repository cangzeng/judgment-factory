#!/usr/bin/env python3
"""ε 账本管理脚本 — 追加条目、验证规则、生成年报、自测正控

用法：
    python epsilon_ledger.py add <entry_json>     # 追加条目
    python epsilon_ledger.py validate             # 验证账本规则
    python epsilon_ledger.py report               # 生成 ε 年报
    python epsilon_ledger.py selftest             # 正控：假过必须被拒、真账本不得被写

`selftest` runs on a temporary copy, so the real ledger is never touched by a
test. A ledger that records the factory's own error rate may not also be a
ledger that a test can write into.
"""

import json
import os
import shutil
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path


LEDGER_PATH = Path(os.environ.get("JF_LEDGER")
                   or (Path(__file__).parent / "epsilon_ledger.json"))

NON_EVIDENCE = "non_evidence_test_record"


def load_ledger():
    with open(LEDGER_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_ledger(ledger):
    with open(LEDGER_PATH, 'w', encoding='utf-8') as f:
        json.dump(ledger, f, indent=2, ensure_ascii=False)
        f.write("\n")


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
        print("REJECTED: false_pass=%s > 0，该包回炉不上架" % entry["false_pass"])
        return None

    ledger["entries"].append(entry)
    save_ledger(ledger)
    print("ADDED: %s" % entry["run_id"])
    return entry


def _validate(ledger):
    errors = []
    for i, entry in enumerate(ledger["entries"]):
        required = ["run_id", "package_id", "claimant", "canary_set",
                    "boundary_set", "false_pass", "false_reject",
                    "trials", "environment_tag", "timestamp"]
        for field in required:
            if field not in entry:
                errors.append("Entry %d: missing field '%s'" % (i, field))

        if entry.get("false_pass", 0) > 0:
            errors.append("Entry %d: false_pass=%s > 0 (rule violation)"
                          % (i, entry["false_pass"]))

        trials = entry.get("trials", {})
        if "canary" not in trials or "boundary" not in trials:
            errors.append("Entry %d: trials missing 'canary' or 'boundary'" % i)
    return errors


def validate_ledger():
    ledger = load_ledger()
    errors = _validate(ledger)
    skipped = sum(1 for e in ledger["entries"] if e.get("evidence_status") == NON_EVIDENCE)
    if errors:
        print("VALIDATION FAILED:")
        for e in errors:
            print("  - %s" % e)
        return False
    print("VALIDATION PASSED: %d entries, all rules satisfied" % len(ledger["entries"]))
    if skipped:
        print("  (%d entry marked %s, excluded from the annual report)" % (skipped, NON_EVIDENCE))
    return True


def generate_report():
    """生成 ε 年报。non_evidence 条目不进分母。"""
    ledger = load_ledger()
    all_entries = ledger["entries"]
    entries = [e for e in all_entries if e.get("evidence_status") != NON_EVIDENCE]
    skipped = len(all_entries) - len(entries)

    if not entries:
        print("No evidence entries in ledger (%d non-evidence rows excluded)" % skipped)
        return

    total_canary = sum(e["trials"]["canary"] for e in entries)
    total_boundary = sum(e["trials"]["boundary"] for e in entries)
    total_false_pass = sum(e["false_pass"] for e in entries)
    total_false_reject = sum(e["false_reject"] for e in entries)

    print("=" * 60)
    print("ε 年报 — 判词工厂质量报告")
    print("=" * 60)
    print("报告生成时间: %s" % datetime.now(timezone.utc).isoformat())
    print("账本版本: %s" % ledger['ledger_version'])
    print("冻结时间: %s" % ledger.get('frozen_at', 'N/A'))
    print()
    print("计入跑测次数: %d" % len(entries))
    if skipped:
        print("非证据条目（测试残留，不计入）: %d" % skipped)
    print("金丝雀测试总数: %d" % total_canary)
    print("边界测试总数: %d" % total_boundary)
    print()
    fp = total_false_pass / total_canary * 100 if total_canary else 0
    fr = total_false_reject / total_boundary * 100 if total_boundary else 0
    print("假过率 (false_pass): %d/%d = %.2f%%" % (total_false_pass, total_canary, fp))
    print("假拒率 (false_reject): %d/%d = %.2f%%" % (total_false_reject, total_boundary, fr))
    print()

    env_groups = {}
    for e in entries:
        env_groups.setdefault(e["environment_tag"], []).append(e)
    print("按环境分组:")
    for tag, group in env_groups.items():
        print("  %s: %d 次跑测" % (tag, len(group)))
    print("=" * 60)


def selftest():
    """正控。在临时副本上跑，真账本零写入。"""
    src = LEDGER_PATH
    tmpdir = tempfile.mkdtemp(prefix='jf-epsilon-')
    tmp = Path(tmpdir) / 'ledger.json'
    shutil.copyfile(src, tmp)
    before = src.read_bytes()

    os.environ['JF_LEDGER'] = str(tmp)
    globals()['LEDGER_PATH'] = tmp

    failures = []

    base = {
        "package_id": "JF-SELFTEST-1",
        "claimant": "selftest",
        "canary_set": ["PT-01"],
        "boundary_set": ["B-01"],
        "false_pass": 1,
        "false_reject": 0,
        "trials": {"canary": 33, "boundary": 8},
        "environment_tag": "selftest",
    }

    # 1. a fabricated pass must be refused
    n_before = len(load_ledger()["entries"])
    r = add_entry(dict(base))
    n_after = len(load_ledger()["entries"])
    if r is not None or n_after != n_before:
        failures.append("a false_pass=1 entry was accepted (or the file grew)")

    # 2. a clean entry must be accepted, and must land
    clean = dict(base, false_pass=0, package_id="JF-SELFTEST-2")
    r = add_entry(clean)
    n_after2 = len(load_ledger()["entries"])
    if r is None or n_after2 != n_before + 1:
        failures.append("a clean entry was refused, or did not land")

    # 3. validate must catch an injected violation written straight to disk
    led = load_ledger()
    led["entries"].append(dict(clean, run_id="injected", false_pass=3,
                               timestamp="2026-01-01T00:00:00+00:00"))
    save_ledger(led)
    errs = _validate(load_ledger())
    if not any("false_pass=3" in e for e in errs):
        failures.append("validate did not catch an injected false_pass=3 row")

    shutil.rmtree(tmpdir, ignore_errors=True)
    globals()['LEDGER_PATH'] = src

    if src.read_bytes() != before:
        failures.append("the real ledger changed during selftest")

    if failures:
        print("SELFTEST FAILED:")
        for f in failures:
            print("  - %s" % f)
        return False
    print("SELFTEST PASSED: false pass refused, clean entry landed, injected row caught, "
          "real ledger untouched")
    return True


def main():
    if len(sys.argv) < 2:
        print("Usage: python epsilon_ledger.py [add|validate|report|selftest]")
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
        sys.exit(0 if validate_ledger() else 1)

    elif cmd == "report":
        generate_report()

    elif cmd == "selftest":
        sys.exit(0 if selftest() else 1)

    else:
        print("Unknown command: %s" % cmd)
        sys.exit(1)


if __name__ == "__main__":
    main()
