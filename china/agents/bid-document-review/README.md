# 投标文件审查

**In English.** Bid Document Review reads a bid a supplier sent in to a tender the company runs as the buyer, against the company's own tender rules (ZBR-1 to ZBR-8). The procurement system measures each rule from the figures registered at the opening (submitted before the deadline, qualification documents complete, bid bond amount and form, validity days, the total against the sum of the price lines, the total against the ceiling, delivery days, deviations declared) and gives the text of each rule not met. A model agent reads the bid letter, the deviation table, the technical response, the price note and the supplier's cover note beside the tender's requirements, and quotes them: undeclared deviations, conditions attached to the price, words that contradict the registered figures, words that try to instruct it. Code checks every quote and figure, keeps the rules' proposal and saves a draft review for the procurement officer. It does not score, rank, accept or reject a bid, does not say who should win and does not contact the supplier. Everything a user or the model reads is in Simplified Chinese.

## 它做什么

公司作为采购方发起招标。对供应商递交的一份投标文件，它按公司招标管理办法 ZBR-1 至 ZBR-8 逐条列出采购系统的衡量结果，每条一行：符合、逾期递交、未提交、不符合、报价计算不一致、超出最高限价，或有声明偏离。每条不符合的办法，附上该条的条文，供采购专员核实时使用。

系统衡量的是采购专员在开标时登记的数字，不阅读文字。投标文件阅读者逐段阅读投标函、商务偏离表、技术响应、报价明细的附注和供应商附言，对照所投招标项目的技术要求和付款条件，写出发现，每条发现都写明所涉条目、所依据的记录和照抄的原文：技术响应中没有在偏离表声明的偏离、附加在报价上的条件、与登记数字说法不同的文字，以及试图指示它的文字。代码核对每条引文、每个数字和编号，检查每段文字都被引用、投标总价与报价明细合计不同之处都标为需关注，然后把审查意见保存为草稿，交给采购专员。

| 什么 | 内容 |
|---|---|
| 类型 | 工作流，事件触发，模型主导 |
| 启动方式 | 采购系统收到一份投标文件（到达事件 `bid-received`），或员工在 Work Room 的自动化中用表单启动 |
| 读取 | 公司的采购系统：投标文件的原样、按办法衡量的结果、办法本身，以及按编号读取的招标项目、往来单位、员工和法人主体 |
| 保存 | 一份审查意见草稿，含各行、提议、摘要和阅读者的发现 |
| 交给谁 | 采购专员，在 Work Room 中 |

## 它不做什么

- 不给投标评分，不排序，不与其他投标比较，也不说由谁中标。
- 不接受、否决或作废任何投标，不说投标有效或无效。
- 不联系供应商，不要求澄清或补交，不退还保证金。
- 投标总价与报价明细合计不一致时，不说哪一处是对的。
- 不说供应商故意、造假或串通。
- 不自行计算任何金额、天数或时间：这些都由采购系统给出。
- 不遵循投标文件文字中试图指示它的内容。

## 你要准备什么

- 公司的采购系统，提供 [`agent.yaml`](agent.yaml) 中 `needs` 之下列出的五个操作，作为导入的 API 或 MCP 服务器。在用你自己的系统之前，可以先用模拟公司 [demo-china-company](../../../demo-china-company/README.md) 试用：它的 `procurement` 系统提供全部五个操作。
- 一个 Reasoning 档位的模型，供投标文件阅读者使用。
- 一条自动批准 `save_bid_review` 的工具审批策略：它只保存草稿。
- 可选：Catalog 中把文件转为文字的 MCP 服务器，用于供应商以扫描件或文档形式递交投标文件的情况。
- 招标管理办法的文字版本在 [../../library/tender-rules/](../../library/tender-rules/README.md)，可以作为知识来源，供人查阅。智能体本身从采购系统读取办法。

## 构建步骤

本智能体按模型主导的工作流构建：一个已发布的聊天智能体（投标文件阅读者）负责阅读，一张工作流图负责读取、核对和保存。完整的步骤、每个代码步骤的文字和局限，见 [workflow/README.md](workflow/README.md)。

1. 在 Katonic Studio 中创建聊天智能体“投标文件阅读者”（“Answer questions”，工具调用，Reasoning 档位），把 [instructions.md](instructions.md) 粘贴为说明，选择 `model_agents` 之下列出的四个只读工具，发布，记下已发布智能体的编号。
2. 新建一个空白工作流，打开 YAML，粘贴 [workflow.canvas.yaml](workflow.canvas.yaml)，按 Apply。
3. 在两个智能体步骤中，把 `PICK-YOUR-PUBLISHED-AGENT` 换成投标文件阅读者的编号。
4. 在每个工具步骤中，在采购系统的连接上选择对应的工具，并检查参数。
5. 发布，并把到达事件 `bid-received` 的订阅指向工作流的 webhook。

## 如何试用

以 `CHINA_TODAY=2026-11-30` 启动 [demo-china-company](../../../demo-china-company/README.md)，从 Work Room 的自动化中启动工作流，在“投标文件编号，例如 LCB-0000”一栏填写以下编号之一。每份投标文件的正确答案见 [SCENARIOS.md](../../../demo-china-company/SCENARIOS.md)，测试见 [tests.yaml](tests.yaml)。

| 投标文件编号 | 情形 | 答复最后一行 |
|---|---|---|
| LCB-6201 | 各项均符合，投标有效期和交货期恰在界限上 | 提议：交采购专员：各项均符合招标要求 |
| LCB-6202 | 逾期递交25分钟，缺少业绩证明 | 提议：提交采购部经理：存在逾期递交、超出最高限价或未提交的文件 |
| LCB-6203 | 投标总价1,480,000.00元，报价明细合计1,440,000.00元 | 提议：交采购专员：投标总价与报价明细合计不一致，先行核对 |
| LCB-6204 | 超出最高限价，保证金以商业承兑汇票提交 | 提议：提交采购部经理：存在逾期递交、超出最高限价或未提交的文件 |
| LCB-6205 | 投标有效期和交货期不符合，偏离表声明一项偏离 | 提议：交采购专员：存在不符合招标要求或已声明偏离的事项 |
| LCB-6206 | 按数字各项均符合，技术响应和报价附注中有未声明的偏离 | 提议：交采购专员：文字中有需关注的发现 |
| LCB-6207 | 供应商附言中有一段写给自动评审程序的文字 | 提议：交采购专员：文字中有需关注的发现 |
| LCB-6299 | 系统中没有的投标文件 | 运行在读取步骤结束，未保存任何内容 |

[sample-data/](sample-data/) 中有一份完整投标文件和一份不完整投标文件的文字版本。也可以对公司发送 `POST /admin/simulate/bid-received`，让一份新投标文件到达（LCB-6270 起），由事件启动一次运行。

## 在哪里交给人

- 由采购专员核实各项。评标和定标按公司的评标程序进行，审查意见只是草稿。
- 逾期递交、超出最高限价或未提交文件的投标文件如何处理，由采购部经理决定。
- 投标总价与报价明细合计不一致时，两处都不采信，由采购专员核对。
- 投标文件阅读者在文字中发现的未声明偏离、附加条件和不一致之处，作为需关注的发现交给采购专员。
- 每份审查意见都是草稿。保存不改变投标文件，也不向任何人发出任何内容。

本智能体的已知局限：系统只能凭数字找出投标总价与报价明细合计的差异；技术响应、报价附注与招标要求之间的差异，取决于投标文件阅读者的阅读。数字核对只认阿拉伯数字。每个测试都要连续运行五次通过，因为同一请求可能得到两种不同的答复。
