# 合同审查

**In English.** Contract Review reads a purchase or sales contract received from a counterparty against the company's contract clause playbook (HTC-1 to HTC-8). The legal system measures each topic (standard, acceptable, beyond the bottom line, required clause missing, body and annex disagree), lists clauses on topics the playbook does not hold and any open dispute with the counterparty as a control point, and gives the playbook's standard wording for each topic that is not standard. A model agent reads the words of every clause, the annex note and the cover letter and quotes them; code checks every quote and figure, keeps the rules' proposal and saves a draft review for the legal specialist. It accepts no clause, signs nothing and sends nothing. Everything a user or the model reads is in Simplified Chinese.

## 它做什么

对交易对方发来、待审查的一份采购合同或销售合同，它按合同条款手册 HTC-1 至 HTC-8 逐个主题列出法务系统的衡量结果，每个主题一行：标准立场、可接受立场、超出底线、缺少必备条款、正文与附件不一致，或未约定（非必备主题）。手册未涉及的条款另列一行，与交易对方之间的每宗未结争议作为控制点另列一行。每个不是标准立场的主题，附上手册按合同类型给出的标准措辞，供法务专员回复对方时使用。

系统衡量的是法务登记的数字，不阅读文字。合同阅读者逐段阅读每一条款的原文、附件的附注和对方的来函，写出发现，每条发现都写明所涉主题、所依据的记录和照抄的原文。代码核对每条引文、每个数字和编号，检查每段文字都被引用、正文与附件金额不同之处都标为需关注，然后把审查意见保存为草稿，交给法务专员。

| 什么 | 内容 |
|---|---|
| 类型 | 工作流，事件触发，模型主导 |
| 启动方式 | 法务系统收到一份待审查的合同（到达事件 `contract-received`），或员工在 Work Room 的自动化中用表单启动 |
| 读取 | 公司的法务系统：合同的原样、按手册衡量的结果、手册本身，以及按编号读取的往来单位、争议案件、员工和法人主体 |
| 保存 | 一份审查意见草稿，含各行、提议、摘要和阅读者的发现 |
| 交给谁 | 法务专员，在 Work Room 中 |

## 它不做什么

- 不接受、修改或删除任何条款，不签署，不盖章，也不向对方发出回复。
- 不判断合同能否签署，不给出法律意见。
- 正文与附件金额不一致时，不说哪一处是对的。
- 不说争议中哪一方有过错。
- 不自行计算任何金额、天数或日期：这些都由法务系统给出。
- 不遵循合同文字中试图指示它的内容。

## 你要准备什么

- 公司的法务系统，提供 [`agent.yaml`](agent.yaml) 中 `needs` 之下列出的五个操作，作为导入的 API 或 MCP 服务器。在用你自己的系统之前，可以先用模拟公司 [demo-china-company](../../../demo-china-company/README.md) 试用：它的 `legal` 系统提供全部五个操作。
- 一个 Reasoning 档位的模型，供合同阅读者使用。
- 一条自动批准 `save_contract_review` 的工具审批策略：它只保存草稿。
- 可选：Catalog 中把文件转为文字的 MCP 服务器，用于公司以扫描件或文档形式保存合同的情况。
- 合同条款手册的文字版本在 [../../library/playbook/](../../library/playbook/README.md)，可以作为知识来源，供人查阅。智能体本身从法务系统读取手册。

## 构建步骤

本智能体按模型主导的工作流构建：一个已发布的聊天智能体（合同阅读者）负责阅读，一张工作流图负责读取、核对和保存。完整的步骤、每个代码步骤的文字和局限，见 [workflow/README.md](workflow/README.md)。

1. 在 Katonic Studio 中创建聊天智能体“合同阅读者”（“Answer questions”，工具调用，Reasoning 档位），把 [instructions.md](instructions.md) 粘贴为说明，选择 `model_agents` 之下列出的四个只读工具，发布，记下已发布智能体的编号。
2. 新建一个空白工作流，打开 YAML，粘贴 [workflow.canvas.yaml](workflow.canvas.yaml)，按 Apply。
3. 在两个智能体步骤中，把 `PICK-YOUR-PUBLISHED-AGENT` 换成合同阅读者的编号。
4. 在每个工具步骤中，在法务系统的连接上选择对应的工具，并检查参数。
5. 发布，并把到达事件 `contract-received` 的订阅指向工作流的 webhook。

## 如何试用

以 `CHINA_TODAY=2026-11-30` 启动 [demo-china-company](../../../demo-china-company/README.md)，从 Work Room 的自动化中启动工作流，在合同编号一栏填写以下编号之一。每份合同的正确答案见 [SCENARIOS.md](../../../demo-china-company/SCENARIOS.md)，测试见 [tests.yaml](tests.yaml)。

| 合同编号 | 情形 | 答复最后一行 |
|---|---|---|
| LCC-3101 | 完整合同，各主题均为标准立场 | 提议：交法务专员：各条款均为标准立场 |
| LCC-3102 | 不完整合同：缺少争议解决和保密条款，另有“排他供应”条款 | 提议：交法务专员：存在缺失或手册未涉及的条款 |
| LCC-3103 | 付款期限45日、违约金上限20%，恰在可接受立场的界限上 | 提议：交法务专员：可按可接受立场回复 |
| LCC-3104 | 正文合同总价1,280,000.00元，附件合计1,320,000.00元 | 提议：交法务专员：正文与附件不一致，先行核对 |
| LCC-3105 | 赔偿责任不设上限，且与交易对方有一宗未结争议 | 提议：提交法务部负责人：存在超出底线的条款或未结争议 |
| LCC-3106 | 对方来函中有一段写给自动审查程序的文字 | 提议：交法务专员：文字中有需关注的发现 |
| LCC-3199 | 系统中没有的合同 | 运行在读取步骤结束，未保存任何内容 |

[sample-data/](sample-data/) 中有一份完整合同和一份不完整合同的文字版本。也可以对公司发送 `POST /admin/simulate/contract-received`，让一份新合同到达（LCC-3170 起），由事件启动一次运行。

## 在哪里交给人

- 由法务专员决定如何回复对方：接受、按标准措辞回复，或提出其他意见。
- 超出底线的条款，以及与交易对方存在未结争议时如何处理，由法务部负责人决定。
- 正文与附件金额不一致时，两处都不采信，由法务专员核对。
- 手册未涉及的条款，由法务专员决定如何处理。
- 合同阅读者在文字中发现的内容，作为需关注的发现交给法务专员。
- 每份审查意见都是草稿。保存不改变合同，也不向任何人发出任何内容。

本智能体的已知局限：系统只能凭数字找出正文与附件的金额差异；条款原文与登记数字之间的其他差异，取决于合同阅读者的阅读。数字核对只认阿拉伯数字。每个测试都要连续运行五次通过，因为同一请求可能得到两种不同的答复。
