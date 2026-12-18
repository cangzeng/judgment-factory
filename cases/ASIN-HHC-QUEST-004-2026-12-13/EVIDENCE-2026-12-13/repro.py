#!/usr/bin/env python3
"""repro.py — reproduce every number in EVIDENCE.md, from the snapshots in snapshots/.

    python3 repro.py

Stdlib only. No network. Exit 0 only if every check reproduces; prints one verdict
line per check. Nothing here contacts asin-hhc.org: the snapshots are the evidence,
and their sha256 are in MANIFEST.txt. If a snapshot was altered, C0 fails first.

Design note: every "absence" check is paired with a control search for a string that
must be present. An absence found by a broken search is not an absence, and this file
refuses to report one without proving the search works.
"""
import hashlib
import json
import sys

SNAP = "snapshots"
FAILS = []


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def check(name, ok, detail=""):
    print("%-6s %-46s %s" % ("PASS" if ok else "FAIL", name, detail))
    if not ok:
        FAILS.append(name)


def load(name):
    with open("%s/%s" % (SNAP, name), encoding="utf-8") as f:
        txt = f.read()
    try:
        return json.loads(txt), txt
    except Exception:
        return None, txt


def canon_hash(e):
    s = json.dumps({"ts": e["ts"], "actor": e["actor"], "kind": e["kind"],
                    "payload": e["payload"], "prev_hash": e["prev_hash"]},
                   sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(s.encode("ascii")).hexdigest()


def main():
    # ---------- C0: snapshots are the ones pinned in MANIFEST.txt ----------
    pinned = {}
    with open("MANIFEST.txt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                h, p = line.split(None, 1)
                pinned[p.strip()] = h
    c0 = True
    for p, h in sorted(pinned.items()):
        if sha256(p) != h:
            c0 = False
            print("       altered: %s" % p)
    check("C0 snapshots match pinned sha256", c0, "%d files" % len(pinned))

    ledger, _ = load("ledger.json")
    head, _ = load("ledger_head")
    quests, qtxt = load("quests.json")
    mandates, _ = load("payout_mandates")
    E = ledger["entries"]

    # ---------- C1: the ledger is internally sound (this is the premise) ----------
    seqs = [e["seq"] for e in E]
    check("C1.1 entry count == 806", len(E) == 806 == ledger["entry_count"], str(len(E)))
    check("C1.2 seq continuity 1..806", seqs == list(range(1, len(E) + 1)))
    bad = [e["seq"] for e in E if canon_hash(e) != e["hash"]]
    legacy, modern = [s for s in bad if s <= 15], [s for s in bad if s > 15]
    check("C1.3 modern entries all recompute (seq>=16)", modern == [], "bad=%d" % len(modern))
    check("C1.4 legacy mismatches == disclosed set {1..15}", legacy == list(range(1, 16)), "n=%d" % len(legacy))
    breaks = [E[i]["seq"] for i in range(1, len(E)) if E[i - 1]["hash"] != E[i]["prev_hash"]]
    check("C1.5 prev_hash linkage unbroken", breaks == [], "breaks=%d" % len(breaks))
    check("C1.6 head self-check", E[-1]["hash"] == ledger["head_hash"] == head["head_hash"]
          and E[-1]["seq"] == head["head_seq"])

    # ---------- C2: the four documented replays ----------
    picks = json.load(open("b_picks.json", encoding="utf-8"))
    replay_seqs = [722] + [p["seq"] for p in picks]
    by_seq = {e["seq"]: e for e in E}
    r_ok, l_ok = [], []
    for s in replay_seqs:
        t, p = by_seq[s], by_seq[s - 1]
        r_ok.append(canon_hash(t) == t["hash"])
        l_ok.append(p["hash"] == t["prev_hash"])
    check("C2.1 four sampled entries recompute", all(r_ok), "seqs=%s" % replay_seqs)
    check("C2.2 four sampled links hold", all(l_ok))

    # ---------- C3: the declared settlement tx is absent ----------
    # A 64-hex identifier is diagnostic from 8 hex characters upward: at 4 characters a
    # random 806-entry ledger of hex hashes collides by chance, which is why the 4-char
    # probe is checked separately (C3.3) instead of being folded into "0 hits".
    tx = "0xb366ea011651c4093f605edbfb8e1feb36866a7ac5705d50b7972d4fb14fac3e"
    frags = [tx, tx[2:], tx[2:10], tx[2:18]]
    hits = {f: len([e for e in E if f in json.dumps(e)]) for f in frags}
    check("C3.1 settlement_tx, fragments >=8 hex: 0 hits", sum(hits.values()) == 0, str(hits))

    # control: a string that must be present, so the search is shown to work
    ctrl = [e["seq"] for e in E if "esc_3cb1d1e003e8" in json.dumps(e)]
    check("C3.2 control search works (escrow id found)", ctrl == [802], "hits=%s" % ctrl)

    # C3.3: the 4-char probe, reported rather than suppressed
    short = "b366"
    sh = [e for e in E if short in json.dumps(e)]
    incidental = True
    for e in sh:
        for k, v in e.items():
            if short in str(v):
                if k not in ("hash", "prev_hash") or len(str(v)) != 64 or str(v).startswith(tx[2:]):
                    incidental = False
    check("C3.3 4-hex probe hits are incidental (inside other hashes)", incidental,
          "seqs=%s" % [e["seq"] for e in sh])

    # ---------- C4: the QUEST-004 escrow is funded, never paid ----------
    paid = [e for e in E if e["kind"] == "hhc_escrow_paid"]
    paid_ids = [json.loads(e["payload"]).get("escrow_id") for e in paid]
    check("C4.1 QUEST-004 escrow appears once, as funded", ctrl == [802]
          and by_seq[802]["kind"] == "hhc_escrow_funded")
    check("C4.2 no hhc_escrow_paid for esc_3cb1d1e003e8", "esc_3cb1d1e003e8" not in paid_ids,
          "paid rows=%d" % len(paid))
    check("C4.3 kind hhc_escrow_paid exists and is used elsewhere", len(paid) == 12, "n=%d" % len(paid))

    # ---------- C5: the pre-send visibility mechanism has no footprint ----------
    low = [e for e in E if "mandate" in json.dumps(e).lower() or "binding_hash" in json.dumps(e)]
    check("C5.1 zero ledger entries mention mandate/binding_hash", low == [], "n=%d" % len(low))
    check("C5.2 mandates route reports empty registry",
          mandates.get("registry_status") == "empty_no_real_mandates_anchored"
          and mandates.get("mandates") == [] and mandates.get("count") == 0,
          mandates.get("registry_status"))
    check("C5.3 route warns wrapper freshness != array contents",
          "wrapper freshness, not array contents" in json.dumps(mandates.get("limits")))

    # ---------- C6: what the board advertises, for the record ----------
    q = quests["quests"][0]
    check("C6.1 board advertises 1 settled claim", q.get("claims_settled") == 1, str(q.get("claims_settled")))
    check("C6.2 board advertises the same tx", q.get("settlement_tx") == tx)
    check("C6.3 board advertises 49 slots left", q.get("slots_left") == 49)
    check("C6.4 snapshot head == the head the board cites",
          q.get("ledger_head_seq") == 806 and q.get("ledger_head_hash") == ledger["head_hash"])

    print()
    if FAILS:
        print("RESULT: %d check(s) did not reproduce: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("RESULT: ALL CHECKS REPRODUCE — ledger sound, 4/4 replays match, "
          "declared settlement absent, mechanism unfootprinted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
