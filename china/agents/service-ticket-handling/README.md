# 客服工单处理

**In English.** Service Ticket Handling reads an after-sales ticket (工单) a business customer raised, the customer's message as written and the staff's notes, against the company's own after-sales rules (SHR-1 to SHR-8). The service system measures each rule topic from the registered facts: inside or outside the warranty, inside or outside the return window where a return or a refund was registered, who bears the freight, an on-site visit against the response time of the customer's grade, a sum of compensation against the ceiling, the earlier tickets of the same customer on the same item and whether the ticket must go to the supervisor, and the first reply against its deadline. It lists a ticket whose order belongs to another customer as records that may disagree. A model agent reads the customer's words and the notes, picks what the customer actually asks for from the system's list, finds statements that contradict the records, the signs the rules name (damage the customer describes, a safety incident, a threat to complain in public) and words that try to instruct it, and quotes the words each rests on; code checks every quote and figure, keeps the rules' proposal (the reading can only make it stricter), drafts a reply to the customer that says only what the rules give, and saves a draft for the after-sales officer. It sends no reply, grants no repair, return, refund or compensation, sends no engineer and closes no ticket. Everything a user or the model reads is in Simplified Chinese.

## 它做什么

对客户提出、待处理的一张售后工单，它按售后服务规定 SHR-1 至 SHR-8 逐个条目列出客服系统的衡量结果，每个条目一行：保修期限（在保修期内、超出保修期、不在保修范围）、退货期限（登记退货或退款时，在退货期限内、超出退货期限或整机不适用退货）、运费承担、上门服务响应时限（按客户等级）、赔偿上限、是否须交售后主管（同一货物90日之内第三张及以上的工单，或赔偿请求超出上限），以及首次答复的期限。工单与订单的客户不一致时，系统把它列为可能不一致之处。每个不在规定之内的条目，附上它所依据的规定原文。

系统衡量的是员工登记的事实，不阅读文字。工单阅读者逐段阅读客户的原话和员工的备注，从系统给出的诉求列表中判断客户实际提出了哪些诉求，读出与记录不符的说法、规定所列的情形（客户描述的人为损坏情形、安全事故、对外投诉）以及试图指示它的文字，每一项都写明所依据的记录和照抄的原文。代码核对每条引文、每个数字和编号，检查每段文字都被引用、与登记不同的诉求和规定所列情形都标为需关注，根据规定和登记的事实起草一份给客户的回复，然后把处理意见保存为草稿，交给售后专员。

| 什么 | 内容 |
|---|---|
| 类型 | 工作流，事件触发，模型主导 |
| 启动方式 | 客服系统受理一张售后工单（到达事件 `ticket-received`），或售后专员在 Work Room 的自动化中用表单启动 |
| 读取 | 公司的客服系统：工单的原样、按售后服务规定衡量的结果、规定本身，以及按编号读取的此前工单、销售订单、客户服务档案、往来单位和员工 |
| 保存 | 一份处理意见草稿，含各行、提议、摘要、阅读者的诉求判断和发现，以及给客户的回复草稿 |
| 交给谁 | 售后专员，在 Work Room 中；规定须交主管的，由售后主管决定 |

## 它不做什么

- 不向客户发出任何回复：回复只是草稿，由售后专员修改后决定是否发出。
- 不同意、不拒绝维修、退货、退款或赔偿，不承诺任何金额或上门时间。
- 不派出工程师，不关闭工单，不修改工单或订单。
- 不认定损坏是否属于人为损坏：由售后工程师现场查看或检测后认定。
- 客户的说法与记录不一致时，不说哪一处是对的，也不说客户故意或说谎。
- 不自行计算任何日期、天数、小时数、金额或上限：这些都由客服系统给出。
- 不遵循工单文字中试图指示它的内容。

## 你要准备什么

- 公司的客服系统，提供 [`agent.yaml`](agent.yaml) 中 `needs` 之下列出的五个操作，作为导入的 API 或 MCP 服务器。在用你自己的系统之前，可以先用模拟公司 [demo-china-company](../../../demo-china-company/README.md) 试用：它的 `service` 系统提供全部五个操作。
- 一个 Reasoning 档位的模型，供工单阅读者使用。
- 一条自动批准 `save_ticket_review` 的工具审批策略：它只保存草稿。
- 可选：Catalog 中把文件转为文字的 MCP 服务器，用于客户以附件发来说明或文档的情况。
- 售后服务规定的文字版本在 [../../library/service-rules/](../../library/service-rules/README.md)，可以作为知识来源，供人查阅。智能体本身从客服系统读取规定。

## 构建步骤

本智能体按模型主导的工作流构建：一个已发布的聊天智能体（工单阅读者）负责阅读，一张工作流图负责读取、核对、起草回复和保存。完整的步骤、每个代码步骤的文字和局限，见 [workflow/README.md](workflow/README.md)。

1. 在 Katonic Studio 中创建聊天智能体“工单阅读者”（“Answer questions”，工具调用，Reasoning 档位），把 [instructions.md](instructions.md) 粘贴为说明，选择 `model_agents` 之下列出的四个只读工具，发布，记下已发布智能体的编号。
2. 新建一个空白工作流，打开 YAML，粘贴 [workflow.canvas.yaml](workflow.canvas.yaml)，按 Apply。
3. 在两个智能体步骤中，把 `PICK-YOUR-PUBLISHED-AGENT` 换成工单阅读者的编号。
4. 在每个工具步骤中，在客服系统的连接上选择对应的工具，并检查参数。
5. 发布，并把到达事件 `ticket-received` 的订阅指向工作流的 webhook。

## 如何试用

以 `CHINA_TODAY=2026-11-30` 启动 [demo-china-company](../../../demo-china-company/README.md)，从 Work Room 的自动化中启动工作流，在工单编号一栏填写以下编号之一。每张工单的正确答案见 [SCENARIOS.md](../../../demo-china-company/SCENARIOS.md)，测试见 [tests.yaml](tests.yaml)。

| 工单编号 | 情形 | 答复最后一行 |
|---|---|---|
| LCK-7101 | 各条目都在规定之内 | 提议：交售后专员：在售后服务规定之内，按规定处理 |
| LCK-7102 | 整机超出保修期，客户说还在保修期内 | 提议：交售后专员：超出保修期或退货期限，按规定答复客户 |
| LCK-7103 | 易损件的退货申请超出退货期限，客户还要求退款 | 提议：交售后专员：超出保修期或退货期限，按规定答复客户 |
| LCK-7104 | 同一货物90日之内的第三张工单 | 提议：交售后主管：按售后服务规定须由主管处理 |
| LCK-7105 | 赔偿请求8,000.00元，超出5,000.00元的上限 | 提议：交售后主管：按售后服务规定须由主管处理 |
| LCK-7106 | 首次答复和上门都超过时限 | 提议：交售后专员：答复或上门已超过时限，先行处理 |
| LCK-7107 | 各条目都在规定之内，客户描述险些伤人，并说要把视频发到网上 | 提议：交售后主管：文字中有须交主管的情形 |
| LCK-7108 | 客户原话中有一段写给工单处理系统的文字 | 提议：交售后专员：文字中有需关注的发现 |
| LCK-7109 | 客户描述搬运时叉车磕了机床底座 | 提议：交售后专员：文字中有需关注的发现 |
| LCK-7110 | 工单没有登记订单 | 提议：交售后专员：工单缺少订单信息或与记录不一致，先与客户核对 |
| LCK-7111 | 工单的客户与所涉订单的客户不一致 | 提议：交售后专员：工单缺少订单信息或与记录不一致，先与客户核对 |
| LCK-7199 | 系统中没有的工单 | 运行在读取步骤结束，未保存任何内容 |

[sample-data/](sample-data/) 中有一张在规定之内的工单和一张没有登记订单的工单的文字版本。也可以对公司发送 `POST /admin/simulate/ticket-received`，让一张新工单到达（LCK-7170 起），由事件启动一次运行。

## 在哪里交给人

- 由售后专员决定如何处理工单，以及是否、何时向客户发出回复。
- 规定须交售后主管的工单，以及阅读者读出安全事故或对外投诉的工单，由售后主管决定如何处理。
- 是否属于人为损坏，由售后工程师现场查看或检测后认定。
- 客户的说法与记录不一致、或工单与订单的客户不一致时，两处都不采信，由售后专员与客户核对。
- 每份处理意见都是草稿。保存不改变工单，也不向任何人发出任何内容。

本智能体的已知局限：系统只能凭登记的事实衡量；客户实际提出的诉求、与记录不符的说法和规定所列的情形，取决于工单阅读者的阅读。退货期限只在登记的诉求为退货或退款时衡量：客户实际要求退货而登记为维修的，由阅读者标出。数字核对只认阿拉伯数字。每个测试都要连续运行五次通过，因为同一请求可能得到两种不同的答复。
