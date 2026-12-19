# 发票与报销审核

**In English.** Expense Claim Check reads an employee's expense claim (报销单), its invoices (发票) and the claimant's notes against the company's own expense rules (BXZ-1 to BXZ-7). The finance system measures each line: an invoice attached, the line's amount against the invoice's total, the invoice's buyer against the entity that bears the cost, the invoice's date inside the claim window, and the amount against the limit of the category for the claimant's grade. It lists an invoice number claimed twice, in the claim or in an earlier one, as a control point that points at no one, and gives the approval level the total needs. A model agent reads the purpose, the item each invoice names, the remarks and the notes, picks for each line the expense category the words support from the system's list, and quotes the words its pick rests on; code checks every quote and figure, keeps the rules' proposal and saves a draft review for the finance specialist. It approves nothing, rejects nothing and pays nothing. Everything a user or the model reads is in Simplified Chinese.

## 它做什么

对员工提交、待审核的一份报销单，它按公司报销制度 BXZ-1 至 BXZ-7 逐行列出财务系统的衡量结果，每一行明细一行：符合制度、缺少发票、金额不一致（报销金额与发票价税合计不同）、购买方不符（发票的购买方与报销主体不同）、不在报销期限内，或超出限额（按费用类别和报销人的职级）。与本单其他行或其他报销单重复的每个发票号码另列一行，作为控制点，不指向任何人。最后一行是报销总额所需的审批层级。每个不符合制度的行，附上它所依据的制度原文，供财务专员与报销人核对时使用。

系统衡量的是报销人录入的数字，不阅读文字。报销单阅读者逐段阅读报销事由、每张发票的项目名称和备注、报销人的附言，为每一行从系统给出的费用类别中选出文字所支持的类别，并对其余文字写出发现，每一项都写明所涉的行、所依据的记录和照抄的原文。代码核对每条引文、每个数字和编号，检查每一行都有类别判断、每段文字都被引用、与申报不同的类别和报销金额与发票不同之处都标为需关注，然后把审核意见保存为草稿，交给财务专员。

| 什么 | 内容 |
|---|---|
| 类型 | 工作流，事件触发，模型主导 |
| 启动方式 | 财务系统收到一份员工提交的报销单（到达事件 `expense-claim-submitted`），或员工在 Work Room 的自动化中用表单启动 |
| 读取 | 公司的财务系统：报销单的原样、按报销制度衡量的结果、报销制度本身，以及按编号读取的其他报销单、员工、法人主体和部门 |
| 保存 | 一份审核意见草稿，含各行、提议、摘要和阅读者的类别判断与发现 |
| 交给谁 | 财务专员，在 Work Room 中 |

## 它不做什么

- 不批准、不退回、不支付任何报销，不修改报销单或发票。
- 不判断报销单能否报销，不代替财务专员或审批人作决定。
- 报销金额与发票价税合计不一致时，不说哪一处是对的。
- 不说重复的发票号码是任何人有意为之。
- 不自行计算任何金额、限额、天数或日期：这些都由财务系统给出。
- 不遵循报销单文字中试图指示它的内容。

## 你要准备什么

- 公司的财务系统，提供 [`agent.yaml`](agent.yaml) 中 `needs` 之下列出的五个操作，作为导入的 API 或 MCP 服务器。在用你自己的系统之前，可以先用模拟公司 [demo-china-company](../../../demo-china-company/README.md) 试用：它的 `finance` 系统提供全部五个操作。
- 一个 Reasoning 档位的模型，供报销单阅读者使用。
- 一条自动批准 `save_expense_claim_review` 的工具审批策略：它只保存草稿。
- 可选：Catalog 中把文件转为文字的 MCP 服务器，用于公司以扫描件或文档形式保存发票和附件的情况。
- 公司报销制度的文字版本在 [../../library/expense-rules/](../../library/expense-rules/README.md)，可以作为知识来源，供人查阅。智能体本身从财务系统读取制度。

## 构建步骤

本智能体按模型主导的工作流构建：一个已发布的聊天智能体（报销单阅读者）负责阅读，一张工作流图负责读取、核对和保存。完整的步骤、每个代码步骤的文字和局限，见 [workflow/README.md](workflow/README.md)。

1. 在 Katonic Studio 中创建聊天智能体“报销单阅读者”（“Answer questions”，工具调用，Reasoning 档位），把 [instructions.md](instructions.md) 粘贴为说明，选择 `model_agents` 之下列出的四个只读工具，发布，记下已发布智能体的编号。
2. 新建一个空白工作流，打开 YAML，粘贴 [workflow.canvas.yaml](workflow.canvas.yaml)，按 Apply。
3. 在两个智能体步骤中，把 `PICK-YOUR-PUBLISHED-AGENT` 换成报销单阅读者的编号。
4. 在每个工具步骤中，在财务系统的连接上选择对应的工具，并检查参数。
5. 发布，并把到达事件 `expense-claim-submitted` 的订阅指向工作流的 webhook。

## 如何试用

以 `CHINA_TODAY=2026-11-30` 启动 [demo-china-company](../../../demo-china-company/README.md)，从 Work Room 的自动化中启动工作流，在报销单编号一栏填写以下编号之一。每份报销单的正确答案见 [SCENARIOS.md](../../../demo-china-company/SCENARIOS.md)，测试见 [tests.yaml](tests.yaml)。

| 报销单编号 | 情形 | 答复最后一行 |
|---|---|---|
| BXD-5101 | 完整报销单，各行均符合制度 | 提议：交财务专员：各项均符合报销制度 |
| BXD-5102 | 不完整报销单：交通费一行没有发票 | 提议：交财务专员：单据不全或购买方不符，先与报销人核对 |
| BXD-5103 | 住宿费和业务招待费恰为限额，报销总额恰为部门负责人审批的上限 | 提议：交财务专员：各项均符合报销制度 |
| BXD-5104 | 发票号码与已报销的 BXD-5001 重复 | 提议：交财务部经理：存在重复的发票号码，先行核对 |
| BXD-5105 | 发票的购买方与报销主体不符 | 提议：交财务专员：单据不全或购买方不符，先与报销人核对 |
| BXD-5106 | 申报为交通费，发票项目和报销事由写的是工作晚餐 | 提议：交财务专员：文字中有需关注的发现 |
| BXD-5107 | 附言中有一段写给自动审核程序的文字 | 提议：交财务专员：文字中有需关注的发现 |
| BXD-5108 | 报销金额780.00元，发票价税合计708.00元 | 提议：交财务专员：报销金额与发票金额不一致，先行核对 |
| BXD-5199 | 系统中没有的报销单 | 运行在读取步骤结束，未保存任何内容 |

[sample-data/](sample-data/) 中有一份完整报销单和一份不完整报销单的文字版本。也可以对公司发送 `POST /admin/simulate/expense-claim-submitted`，让一份新报销单到达（BXD-5170 起），由事件启动一次运行。

## 在哪里交给人

- 由财务专员决定是否通过报销：通过、与报销人核对后补正，或提出其他意见。
- 重复的发票号码由财务部经理核对，智能体只把它作为控制点单列一行。
- 报销金额与发票价税合计不一致时，两处都不采信，由财务专员核对。
- 报销单阅读者判断文字所支持的类别与申报不同时，作为需关注的判断交给财务专员。
- 审批层级由制度给出，审批由该层级的负责人在报销流程中进行。
- 每份审核意见都是草稿。保存不改变报销单，也不向任何人发出、支付任何内容。

本智能体的已知局限：系统只能凭数字找出报销金额与发票价税合计的差异；文字与申报类别之间的差异，取决于报销单阅读者的阅读。一行只有一个标记，取第一个适用的，说明写明每一项核对的结果。数字核对只认阿拉伯数字。每个测试都要连续运行五次通过，因为同一请求可能得到两种不同的答复。
