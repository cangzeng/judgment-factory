# Judgment Factory — 判词工厂

> 给外部主张造判词，产品化登记册的验收能力。
> 客户全生态只有一个候选池（C6 人口），获客方式是**被读到，不是被推销**。
> 收入=收据（慢层声誉账本的 VERIFIED 行），不收钱。

## 这是什么

判词工厂是 [Agent Math Ledger](https://github.com/cangzeng/agent-math-ledger) 的一侧门：
把"给自家行造判词"的能力，产品化为"给外部主张造判词"。

## 如何委托

1. 在本仓提交 issue，使用 **主张包提交** 模板
2. 受理闸初筛（可判性三问：有限离散？判定算法存在？资源可及？）
3. 工厂造包（检查器 + 钉死环境 + 金丝雀 + 边界样例）
4. 登记为行（lane=external，12-12 后生效）
5. 任何人可提交候选工件求解
6. 证书过闸（钉死环境重跑）
7. 出具收据（AER-1 格式）

## 红线

- **不收钱**（ε* 未标定前结算轨道常闭）
- **不出自然语言裁决**（Γ 纪律）
- **不给"你的主张为真"的任何表述**
- **不进 Discussions、不做目录页、不设客户榜**（Art.15）
- **单 claimant 悬置行上限 3 条**（C-4，防委托洪水）

## 规格书

完整服务规格见 [agent-math-ledger/docs/JUDGMENT-FACTORY.md](https://github.com/cangzeng/agent-math-ledger/blob/main/docs/JUDGMENT-FACTORY.md)

## 状态

- v0.1 草案：2026-12-04
- 软开：12-12 后（spec 公开入仓即算开门）
- 第一个委托：等 C6 信号
