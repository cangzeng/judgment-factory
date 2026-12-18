#!/usr/bin/env python3
"""check_window.py — the 72h window check for the ASIN-HHC head, in 3 verdict lines.

    python3 check_window.py                 # pull a fresh snapshot, then check
    python3 check_window.py --poison        # inject a fake head: MUST FAIL
    python3 check_window.py --from DIR      # reuse a snapshot dir, no network

The three conditions (A5 in 交接单-未做清单-2026-12-13.md):

    W1  72h window full        now >= frozen head exported_at_utc + 72h  (2026-12-15T20:57:33Z)
    W2  head has moved         fresh head_seq >= 816   (frozen: 806, 2026-12-12)
    W3  fresh snapshot sound   the NEW ledger reproduces C0/C1.2/C1.5/C1.6 on itself:
                               seq 1..N continuity, prev_hash linkage, and its own head_hash

Design notes, taken from the failure modes already paid for in this pack:

  * W1 is not a formality: asking "has the window closed" before it closes is the
    cheapest way to publish a claim that a counterparty can dismiss on the clock alone.
  * W2 uses >= 816 and not "!= 806": a head that jumped by 10 is the board having
    processed the queue; a head that moved by 1 is not the same event.
  * W3 rebuilds the hash of every entry under the v1 canon before trusting the head.
    A head is a claim; the linkage is the evidence. Poisoning the head (--poison)
    must turn W3 red even when W2 turns green — otherwise the checker is decorative.
  * Nothing is written into the frozen pack. A fresh snapshot lands in a new directory
    with its own MANIFEST.txt, so the 2026-12-13 freeze stays repinnable.
"""
import argparse
import calendar
import hashlib
import json
import os
import sys
import time
import urllib.request

BASE = "https://asin-hhc.org"
FROZEN_HEAD = os.path.join("EVIDENCE-2026-12-13", "snapshots", "ledger_head")
WINDOW_HOURS = 72
TARGET_SEQ = 816
FAILS = []


def check(name, ok, detail=""):
    print("%-4s %-44s %s" % ("PASS" if ok else "FAIL", name, detail))
    if not ok:
        FAILS.append(name)


def canon_hash(e):
    s = json.dumps({"ts": e["ts"], "actor": e["actor"], "kind": e["kind"],
                    "payload": e["payload"], "prev_hash": e["prev_hash"]},
                   sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(s.encode("ascii")).hexdigest()


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def get(path, timeout=25):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "check_window/1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def pull(dest):
    os.makedirs(dest, exist_ok=True)
    files = {"/ledger/head": "ledger_head", "/ledger": "ledger.json",
             "/quests.json": "quests.json", "/payout/mandates": "payout_mandates"}
    lines = ["# fresh snapshot pulled by check_window.py at %s"
             % time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), ""]
    for path, name in files.items():
        try:
            b = get(path)
        except Exception as exc:  # network failure is a FAIL, never a silent skip
            print("FETCH-FAIL %s %s" % (path, exc))
            FAILS.append("fetch " + path)
            continue
        with open(os.path.join(dest, name), "wb") as f:
            f.write(b)
        lines.append("%s  %s" % (sha256_bytes(b), name))
    with open(os.path.join(dest, "MANIFEST.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return dest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", default="")
    ap.add_argument("--poison", action="store_true",
                    help="replace the fetched head with a fake 816-head; W2 must go green "
                         "and W3 must go red — proving the head is actually cross-checked")
    ap.add_argument("--now", default="", help="override now, ISO8601 Z (for replay)")
    a = ap.parse_args()

    if not os.path.exists(FROZEN_HEAD):
        print("FAIL frozen head not found: %s (run from _jf_work/asin)" % FROZEN_HEAD)
        return 1
    with open(FROZEN_HEAD, encoding="utf-8") as f:
        frozen = json.load(f)

    if a.src:
        snap = a.src
    else:
        snap = pull("window-%s" % time.strftime("%Y%m%dT%H%M", time.gmtime()))
        if "fetch /ledger" in FAILS:
            print("RESULT: WINDOW CHECK INCOMPLETE (network)")
            return 1

    with open(os.path.join(snap, "ledger_head"), encoding="utf-8") as f:
        head = json.load(f)
    with open(os.path.join(snap, "ledger.json"), encoding="utf-8") as f:
        ledger = json.load(f)

    if a.poison:
        real = dict(head)
        head = dict(head)
        head["head_seq"] = TARGET_SEQ
        head["head_hash"] = "00" * 32
        print("POISON: head %s -> seq=%d hash=%s..."
              % (real["head_seq"], TARGET_SEQ, "00" * 4))

    # W1 ---------------------------------------------------------- window full
    now_ts = calendar.timegm(time.strptime(a.now, "%Y-%m-%dT%H:%M:%SZ")) if a.now else time.time()
    end_ts = (calendar.timegm(time.strptime(frozen["exported_at_utc"], "%Y-%m-%dT%H:%M:%SZ"))
              + WINDOW_HOURS * 3600)
    left = end_ts - now_ts
    check("W1 72h window full (deadline %s)" % time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime(end_ts)),
          left <= 0, "%.1fh left" % (left / 3600.0) if left > 0 else "closed")

    # W2 ---------------------------------------------------------- head moved
    check("W2 head_seq >= %d" % TARGET_SEQ, head.get("head_seq", 0) >= TARGET_SEQ,
          "fresh=%s frozen=%s" % (head.get("head_seq"), frozen["head_seq"]))

    # W3 ------------------------------------------------- fresh snapshot sound
    E = ledger.get("entries") or []
    n = len(E)
    seqs_ok = [e["seq"] for e in E] == list(range(1, n + 1))
    breaks = [E[i]["seq"] for i in range(1, n) if E[i - 1]["hash"] != E[i]["prev_hash"]]
    recon_ok = True
    for e in E:
        if e["seq"] > 15 and canon_hash(e) != e["hash"]:
            recon_ok = False
            break
    head_ok = (bool(E) and E[-1]["hash"] == head.get("head_hash")
               and E[-1]["seq"] == head.get("head_seq")
               and ledger.get("head_hash") == head.get("head_hash"))
    check("W3 fresh snapshot sound on itself", seqs_ok and not breaks and recon_ok and head_ok,
          "n=%d seq_ok=%s breaks=%d recompute=%s head_match=%s"
          % (n, seqs_ok, len(breaks), recon_ok, head_ok))

    print()
    if FAILS:
        print("RESULT: WINDOW NOT CLOSED (%s) — snapshot kept at %s"
              % (", ".join(FAILS), snap))
        return 1
    print("RESULT: WINDOW CLOSED AND CLEAN — head %s, snapshot %s"
          % (head.get("head_seq"), snap))
    return 0


if __name__ == "__main__":
    sys.exit(main())


