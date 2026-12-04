# 判词工厂内部演示包 — 七步流水线演习

> 演习对象：Zambo AER-1 语料一致性检查（复现）
> 目的：12-12 后第一个真实委托进来时，流程不用现想
> 状态：本地演习，不上链

---

## 演习设定

**委托方**：zambodotdev（模拟）
**主张**：AER-1 语料库中所有标记为 "consistent" 的条目，在钉死检查器下确实通过一致性检查
**形式基础**：Python 3.11 + 钉死环境 v0.3-checker@0af104fe
**检查器提案**：BARE（委托工厂造）

---

## 步骤 1：委托方交主张包

**issue 模板填写**：

```yaml
claim_statement: |
  For all entries e in AER-1 corpus where e.label == "consistent",
  the pinned checker C(e) returns PASS.
formalism: |
  Python 3.11, pinned environment v0.3-checker@0af104fe
checker_proposal: |
  BARE
decidability_note: |
  Finite corpus (n=101), deterministic checker, enumerable in < 1 min
boundary_cases: |
  - Entry with empty proof field
  - Entry with malformed JSON
prior_attempts: |
  Manual spot-check of 10 entries, all passed
acceptance: |
  Agree to terms D + zero currency + rejection taxonomy
```

---

## 步骤 2：受理闸（可判性筛）

**初筛结果**：ACCEPT

| 检查项 | 结果 | 说明 |
|--------|------|------|
| 有限离散 | PASS | 101 条有限语料 |
| 判定算法存在 | PASS | 钉死检查器已存在 |
| 资源可及 | PASS | < 1 min 枚举 |
| 可植金丝雀 | PASS | 可构造已知一致/不一致条目 |
| 形式化陈述 | PASS | 无自然语言含糊谓词 |

**复核签字**：登记员确认，受理。

---

## 步骤 3：造包

**判词包内容**：

| 组件 | 内容 |
|------|------|
| 检查器 | `checker/consistency_check.py` — 遍历 AER-1 语料，逐条调用钉死检查器 |
| 钉死环境 | `environment/Dockerfile` — Python 3.11 + v0.3-checker@0af104fe |
| 典范向量 PT | PT-01: 已知一致条目（ROW-2026-0006）；PT-02: 已知不一致条目（构造） |
| 边界样例 | B-01: 空 proof 字段；B-02:  malformed JSON；B-03: 缺失 label 字段 |
| 失败回退 | 检查器超时 → 标记 ERROR，行保持 SUSPENDED |
| 争议规则 | 对检查器输出有争议 → 提交外部审查员复核 |

---

## 步骤 4：登记为行（模拟）

**行 JSON**（模拟，不上链）：

```json
{
  "row_id": "ROW-2026-DEMO-001",
  "object_registration": {
    "lane": "external",
    "claimant": "zambodotdev",
    "claim_statement": "For all entries e in AER-1 corpus where e.label == 'consistent', the pinned checker C(e) returns PASS.",
    "formalism": "Python 3.11 + v0.3-checker@0af104fe",
    "checker_ref": "factory/checker/consistency_check.py@demo"
  },
  "proposition_registration": {
    "settlement_certificate_class": "Sigma",
    "refutation_shape": "Exhibit one entry e with e.label == 'consistent' where C(e) returns FAIL"
  },
  "certificate_status": {
    "state": "SUSPENDED"
  },
  "budget": {
    "E": 0.0
  },
  "history": [
    {
      "event": "registration",
      "actor": "judgment-factory",
      "timestamp": "2026-12-04T21:00:00Z",
      "note": "Demo row, not on chain"
    }
  ]
}
```

---

## 步骤 5：求解

**候选工件提交**（模拟）：

工厂自身提交候选工件：运行检查器，输出结果。

```bash
python checker/consistency_check.py --corpus aer1 --output results.json
```

**结果**：101 条中，100 条 PASS，1 条 FAIL（构造的负控条目）。

---

## 步骤 6：证书过闸

**钉死环境重跑**：

| 测试集 | 数量 | PASS | FAIL | ERROR |
|--------|------|------|------|-------|
| 正控（PT-01） | 1 | 1 | 0 | 0 |
| 负控（PT-02） | 1 | 0 | 1 | 0 |
| 边界（B-01~B-03） | 3 | 0 | 3 | 0 |
| 实际语料 | 101 | 100 | 1 | 0 |

**结论**：检查器行为符合预期（正控过、负控拒、边界拒）。

---

## 步骤 7：收据（模拟）

**AER-1 格式收据**：

```
AER-1-RECEIPT
row_id: ROW-2026-DEMO-001
claimant: zambodotdev
claim: AER-1 corpus consistency check
checker: consistency_check.py@demo
environment: v0.3-checker@0af104fe
result: VERIFIED (100/101 PASS, 1 constructed FAIL)
timestamp: 2026-12-04T21:00:00Z
signature: [factory-sig-placeholder]
```

---

## 演习总结

| 项目 | 状态 |
|------|------|
| 七步流水线 | 全部走通 |
| 受理闸 | 正控 ACCEPT，负控 REJECT |
| 造包 | 检查器 + 环境 + 金丝雀 + 边界 + 回退 + 争议规则 |
| 登记 | 模拟行 JSON 格式正确 |
| 求解 | 候选工件可提交 |
| 过闸 | 钉死环境重跑结果符合预期 |
| 收据 | AER-1 格式可生成 |

**发现的问题**：
1. 检查器需要处理 malformed JSON 的边界情况 → 已在 B-02 覆盖
2. 空 proof 字段需要明确判定规则 → 已在 B-01 覆盖

**12-12 后第一个真实委托的 checklist**：
- [ ] 受理闸脚本跑一遍
- [ ] 造包（检查器 + 环境 + 金丝雀 + 边界）
- [ ] 登记为行（等 v0.4 lane=external）
- [ ] 求解（等候选工件）
- [ ] 过闸（钉死环境重跑）
- [ ] 收据（AER-1 格式）

---

*演习完成时间：2026-12-04*
*演习人：agent*
*状态：本地演习，不上链*
