# Case ASIN-HHC QUEST-004 — 外部主张取证包（2026-12-13 冻结）

> **状态**：外部主张的取证记录，**已入册留存**；受理闸处置为 **R-temporal（第四层：经验观测命题，不可封）**，不构成工厂闭合行，不出具"主张为真/为假"的裁决。
> **本包不回答"付了没有"**：`manual_external_send` 是 spec 明示设计，"付了但没上账"与"没付"在公开记录上不可区分——不可区分就是本包记录的全部内容。

## 1. 案件标识

| 项 | 值 | 来源 |
|---|---|---|
| 外部主张位置 | `arc-open-governance/agent-consequence-challenge` issue #6 | EVIDENCE.md |
| 宣称结算 tx | `0xb366ea011651c4093f605edbfb8e1feb36866a7ac5705d50b7972d4fb14fac3e` | EVIDENCE.md |
| 托管 id | `esc_3cb1d1e003e8`（seq 802 `hhc_escrow_funded`，250.0；无 `hhc_escrow_paid`） | EVIDENCE.md |
| 冻结快照 head | seq 806 / `03c6dc1b9836ce3d…`，806 条 | EVIDENCE.md / ledger_head |
| 快照导出时刻 | 2026-12-12T20:57:33Z | ledger_head |
| 观察窗死线 | 2026-12-15T20:57Z（72h），升级条件 head_seq ≥ 816 | EVIDENCE.md §五 |
| 包版本 | v2，2026-12-13 08:00 (+08)，取代 v1 | EVIDENCE.md 头部 |

## 2. 目录与冻结值

原工作目录布局原样保留，工具内的相对路径不变，可直接复跑。

```
EVIDENCE-2026-12-13/                     # 2026-12-13 冻结包（MANIFEST 钉死）
  EVIDENCE.md                            7,589 B  0f14d07a99fc747c6…
  MANIFEST.txt                           871 B    76150788b11df973…（包外记录其自身 sha256）
  repro.py                               7,167 B  d0cbf09cff8d…
  b_picks.json                           339 B    7522513958d485f9…
  snapshots/ledger.json                   404,987 B c058ae0f243e95c7…
  snapshots/ledger_head                   723 B    5daedce1cd2755cf…
  snapshots/payout_acceptance-poll-procedure 12,656 B aba7313324cabef…
  snapshots/payout_mandates             6,307 B  bf8775681c6a2f8…
  snapshots/quests.json                  6,651 B  492afbac121b45c7…
window-20261213T1119/                    # 窗口未满时的复查快照（自有 MANIFEST）
  ledger.json / ledger_head / payout_mandates / quests.json / MANIFEST.txt
check_window.py                          # 72h 窗口三条件检查器（离线可 --from 复跑）
window-check-2026-12-13.txt              # 该次复查的保存读数
drafts/                                  # 可读草稿，非冻结件
  ASIN-HHC-…-v2-2026-12-13.docx          14,188 B  215117759b9b3836…
```

冻结包 7 条、窗口快照 4 条的 sha256 已逐条与各自 MANIFEST 核对一致（2026-12-18 复核，11/11 OK）。

## 3. 复现

```bash
# 冻结包：22 项检查，全绿才退出 0；仅标准库、无网络；任一快照被改 C0 先 FAIL
cd EVIDENCE-2026-12-13 && python repro.py

# 窗口复查（离线，复用已存快照；--now 复跑当时时刻）
cd .. && python check_window.py --from window-20261213T1119 --now 2026-12-13T11:19:00Z
```

**2026-12-18 在本环境（Python 3.13.16，stdlib only）复跑读数：**

- `repro.py`：22/22 PASS，exit 0。C0 七文件哈希钉死；C1 账本自洽（806 条、序号连续、现代段 791/791 复算、遗留段恰为披露的 1–15、链接断裂 0、head 自校验）；C2 四条抽样 4/4 命中；C3 宣称 tx ≥8 位前缀 0 命中（对照搜索命中 seq 802）；C4 托管仅入账无出账，`hhc_escrow_paid` 他处用过 12 次；C5 mandate/binding_hash 零足迹；C6 板面宣称 1 笔结算、同一 tx、49 槽在。
- `check_window.py`（2026-12-13 11:19Z 时点复跑）：**W1 FAIL**（距死线 57.6h）、**W2 FAIL**（fresh=806，未达 ≥816）、**W3 PASS**（n=806，序号连续、断裂 0、复算通过、head 匹配）；exit 1，与保存的 `window-check-2026-12-13.txt` 一致。

## 4. 受理闸处置（工厂口径）

- **分类：R-temporal**。主张依赖外部公共账本的后续观测与未来 72h 窗口，属第四层"物理经验命题"，观测不可在登记册钉死环境内重复；按工厂规格**永久拒收**，指向自然/公共复核，不进入机器可判行序列。
- 本包留存为外部主张的审计证据：检查器、冻结输入、对照读数俱在，任何人可独立重放。留存不等于闭合；包内任何读数均为"冻结 head 806 时账本状态"的记录，不构成对外部主体行为的定性。
- 红线遵守：不收钱；不出自然语言裁决；不写"主张为真"；不设客户榜；单 claimant 悬置计数按工厂规则另计。

## 5. 未闭合项（UNMEASURED，不替它补结论）

保存材料中**不存在**以下读数，台账按未测登记，不得写成"结论已升级"：

1. 窗口满后（2026-12-15T20:57Z 之后）用**全新快照**重跑 `repro.py` 的读数；
2. head_seq ≥ 816 状态下的 W1/W2/W3 复跑；
3. EVIDENCE.md §五预留的 **12-19 复核节点**记录。

升级为结论须三条件合取（窗口已满 ∧ head ≥ 816 且仍无足迹 ∧ 全新快照重跑 C0），缺一不升级。降级路径：出现 `hhc_escrow_paid` 指向该托管、或任何条目引用该 tx（≥8 位前缀）、或 mandates 出现该案 `binding_hash` 锚定记录，任一条成立即降级为"管道延迟"并记录补账 seq/ts 与时延。

## 6. 入册来源与取舍

- 交付包（F 盘 2026-12-15 目录）在场仅 6 个记录件，六个快照缺席；2026-12-18 在本地工作会话目录找回完整工作副本，6/6 冻结快照哈希与 MANIFEST 相符，`repro.py` 22/22 复跑通过后入册。
- **未上传**：v1 草稿 docx（已被 v2 取代，且两侧副本字节不一致）；`EVIDENCE.html` 与 `mkhtml2.py`（HTML 渲染产物，非冻结件）；工作目录根下的重复副本与临时文件。
- 包内 `quests.json` 中的 `token`/`payout_token`/`Bearer token from register` 字样为外部板面公开任务描述与 schema 占位文字，非本仓凭证；本包不含任何私钥、访问令牌或凭证材料。

## 7. 可推翻本包读数的证据（原包自列，留存备查）

1. 出现 `hhc_escrow_paid` 指向 `esc_3cb1d1e003e8`；
2. 任一账本条目引用该 tx（≥8 位前缀命中且字段为该 tx）；
3. `mandates[]` 出现该案 `binding_hash` 锚定记录（`anchored_at` 与 `anchor_ledger_seq` 非空）。
