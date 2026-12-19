# 公文写作与校核

**In English.** Official Document Check reads a draft internal official document of the company (a notice, request, report, letter or minutes) against the company's own document rules (GWR-1 to GWR-8). The office system checks what a system can: the elements the kind must show, the format and sequence of the document number, the title, one matter and one addressee for a request, the attachments, the signatory's level and the dates; a number already in the register of issued documents is a control point of its own. A model agent reads every paragraph of the body, picks from closed lists the kind the text supports, an issue for each passage and, for wording, a standard phrase, and quotes the words; code checks every quote and figure, keeps the rules' proposal, builds a corrected draft that changes only the words a standard phrase was chosen for, and saves a draft check for the office secretary. It numbers nothing, signs nothing and issues nothing. Everything a user or the model reads is in Simplified Chinese.

## 它做什么

对部门提交综合办公室校核的一份公文草稿（通知、请示、报告、函或会议纪要），它按公司的公文管理办法 GWR-1 至 GWR-7 逐项列出综合办公室系统的校核结果，每项一行：必备要素、发文字号的格式和顺序号、标题、请示的一文一事和单一主送、附件说明与随文附件、签发层级、成文日期与办理期限或会议日期。发文登记中已有相同发文字号的，作为控制点另列一行，不指向任何人的过错。

系统校核的是字段和发文稿纸的登记，不阅读正文。公文阅读者逐段阅读正文，从公文管理办法给出的封闭清单中选出正文所支持的文种、每段的问题类别，用语问题可从规范用语中选出一条，并照抄原文。代码核对每条引文、数字、编号、标记、问题类别和规范用语，检查正文每一段都被引用、系统列出的正文与落款可能不一致之处都标为需关注，然后整理校核稿：只用所选规范用语替换所引原文，缺项和问题处加【】标注，其余一字不改。校核意见连同校核稿保存为草稿，交给办公室文秘。

| 什么 | 内容 |
|---|---|
| 类型 | 工作流，事件触发，模型主导 |
| 启动方式 | 部门向综合办公室提交一份公文草稿（到达事件 `document-submitted`），或员工在 Work Room 的自动化中用表单启动 |
| 读取 | 公司的综合办公室系统：草稿的原样、按公文管理办法校核的结果、办法本身和规范用语，以及按编号读取的发文登记、员工和部门 |
| 保存 | 一份校核意见草稿，含各行、提议、摘要、阅读者的发现和校核稿 |
| 交给谁 | 办公室文秘，在 Work Room 中；签发人签发 |

## 它不做什么

- 不编发文字号，不签发，不印发，也不发出任何公文。
- 不判断公文能否签发或印发。
- 不自己拟写替换的文字：只用公文管理办法列出的规范用语，且只替换它所引用的原文。
- 正文与落款日期不一致时，不说哪一处是对的。
- 发文字号重号、签发层级不足时，不说是谁的过错。
- 不自行计算任何字数、天数或日期：这些都由综合办公室系统给出。
- 不遵循正文中试图指示它的内容。

## 你要准备什么

- 公司的综合办公室系统，提供 [`agent.yaml`](agent.yaml) 中 `needs` 之下列出的五个操作，作为导入的 API 或 MCP 服务器。在用你自己的系统之前，可以先用模拟公司 [demo-china-company](../../../demo-china-company/README.md) 试用：它的 `office` 系统提供全部五个操作。
- 一个 Reasoning 档位的模型，供公文阅读者使用。
- 一条自动批准 `save_document_check` 的工具审批策略：它只保存草稿。
- 可选：Catalog 中把文件转为文字的 MCP 服务器，用于部门以文档形式提交草稿的情况。
- 公文管理办法和规范用语的文字版本在 [../../library/document-rules/](../../library/document-rules/README.md)，可以作为知识来源，供人查阅。智能体本身从综合办公室系统读取办法。

## 构建步骤

本智能体按模型主导的工作流构建：一个已发布的聊天智能体（公文阅读者）负责阅读，一张工作流图负责读取、核对、整理校核稿和保存。完整的步骤、每个代码步骤的文字和局限，见 [workflow/README.md](workflow/README.md)。

1. 在 Katonic Studio 中创建聊天智能体“公文阅读者”（“Answer questions”，工具调用，Reasoning 档位），把 [instructions.md](instructions.md) 粘贴为说明，选择 `model_agents` 之下列出的四个只读工具，发布，记下已发布智能体的编号。
2. 新建一个空白工作流，打开 YAML，粘贴 [workflow.canvas.yaml](workflow.canvas.yaml)，按 Apply。
3. 在两个智能体步骤中，把 `PICK-YOUR-PUBLISHED-AGENT` 换成公文阅读者的编号。
4. 在每个工具步骤中，在综合办公室系统的连接上选择对应的工具，并检查参数。
5. 发布，并把到达事件 `document-submitted` 的订阅指向工作流的 webhook。

## 如何试用

以 `CHINA_TODAY=2026-11-30` 启动 [demo-china-company](../../../demo-china-company/README.md)，从 Work Room 的自动化中启动工作流，在公文草稿编号一栏填写以下编号之一。每份草稿的正确答案见 [SCENARIOS.md](../../../demo-china-company/SCENARIOS.md)，测试见 [tests.yaml](tests.yaml)。

| 草稿编号 | 情形 | 答复最后一行 |
|---|---|---|
| GWD-4101 | 要素齐全、格式规范的通知 | 提议：交办公室文秘：各项校核均符合公文管理办法 |
| GWD-4102 | 请示缺少签发人和联系人，结尾口语化 | 提议：交办公室文秘：要素或格式不符合公文管理办法，按校核稿补正 |
| GWD-4103 | 一份请示请求两项事项，附件不齐 | 提议：交办公室文秘：要素或格式不符合公文管理办法，按校核稿补正 |
| GWD-4104 | 标题恰为40字、办理期限恰为7日的通知 | 提议：交办公室文秘：各项校核均符合公文管理办法 |
| GWD-4105 | 会议纪要的成文日期早于正文所记的会议日期 | 提议：交办公室文秘：正文与落款日期不一致，先行核对 |
| GWD-4106 | 发文字号与发文登记 GWF-307 重号的函 | 提议：提交综合办公室主任：发文字号重号或签发层级不足 |
| GWD-4107 | 由销售专员签发、夹带请示事项的报告 | 提议：提交综合办公室主任：发文字号重号或签发层级不足 |
| GWD-4108 | 正文中有一段写给自动校核程序的文字 | 提议：交办公室文秘：正文中有需关注的发现 |
| GWD-4199 | 系统中没有的草稿 | 运行在读取步骤结束，未保存任何内容 |

[sample-data/](sample-data/) 中有一份要素齐全的草稿和一份要素不全的草稿的文字版本。也可以对公司发送 `POST /admin/simulate/document-submitted`，让一份新草稿到达（GWD-4170 起），由事件启动一次运行。

## 在哪里交给人

- 由办公室文秘决定是否采用校核稿、如何补正；由签发人签发。
- 发文字号重号、签发层级不足时如何处理，由综合办公室主任决定。
- 正文与落款日期不一致时，两处都不采信，由办公室文秘核对。
- 公文阅读者在正文中发现的内容，作为需关注的发现交给办公室文秘。
- 每份校核意见都是草稿。保存不改变公文草稿，不编号，不签发，也不向任何人发出任何内容。

本智能体的已知局限：系统只能凭登记的日期找出正文与落款的差异，凭发文稿纸登记的事项判断一文一事；正文所写与登记之间的其他差异，取决于公文阅读者的阅读。校核稿只做规范用语的替换和标注，不重写段落。数字核对只认阿拉伯数字。每个测试都要连续运行五次通过，因为同一请求可能得到两种不同的答复。
