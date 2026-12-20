# 营销文案校核

**In English.** Marketing Copy Check reads a post the company's brand marketing department drafted for one of two channels, a 小红书 note or a 抖音 spoken script, promoting a product of the group's small appliance line, against the company's own copy rules (YXR-1 to YXR-8). The marketing system checks what a system can from what the drafter registered and the product's register: the price and the sum off against the promotion now running, the promotion's period and the planned day of release, the product figures, the selling points used, the disclosure line, the length of the title and the number of hashtags for the channel, and the approver's level; a promotion whose own price is not its list price less the sum off is listed as a place that may disagree. A model agent reads the title, the body, the hashtags and the drafter's note for words on the company's own not-allowed list, effect claims with no approved selling point, figures that differ from the register, comparisons with other brands and a tone that does not fit the channel, quotes the words and writes a revised wording only for the sentences it flags; code checks every quote, figure and revision, keeps the rules' proposal, builds a checked version and saves a draft check for the brand officer. It publishes nothing, schedules nothing, approves or rejects nothing and writes no new post. Everything a user or the model reads is in Simplified Chinese.

## 它做什么

对品牌营销部为小红书（图文笔记）或抖音（短视频口播稿）拟写、提交校核的一份文案草稿，它按公司的营销文案管理规定 YXR-1 至 YXR-7 逐项列出营销系统的校核结果，每项一行：促销价与立减金额、促销期与计划发布日期、产品参数、所用卖点、促销说明、标题字数与话题标签个数、审核人。产品的促销登记中促销价不等于原价减立减金额的，系统作为可能不一致之处列出，两处都不采信。

系统校核的是文案登记单上登记的内容、产品登记和标题、话题标签的计数，不阅读文案的文字。文案阅读者逐句阅读标题、正文、话题标签和拟稿说明，找出公司禁用词清单中的用语及其近似写法、没有已批准卖点作依据的功效宣称、与登记不一致的价格日期和参数、与其他品牌的比较（包括不点名的比较）和不合渠道的语气，照抄原文，并只为标出的原文拟写改写。代码核对每条引文、数字、编号、标记和问题类别，检查每一部分都被引用、系统列出的可能不一致之处都标为需关注，退回使用禁用词、与其他品牌比较或写出登记中没有的数字的改写，然后整理校核稿：只把标出的原文换成改写，缺项和问题处加【】标注，其余一字不改。校核意见连同校核稿保存为草稿，交给品牌专员。

| 什么 | 内容 |
|---|---|
| 类型 | 工作流，事件触发，模型主导 |
| 启动方式 | 品牌营销部提交一份文案草稿（到达事件 `copy-submitted`），或员工在 Work Room 的自动化中用表单启动 |
| 读取 | 公司的营销系统：草稿的原样、按营销文案管理规定校核的结果、规定本身和公司禁用词清单，以及按编号读取的产品、员工和部门 |
| 保存 | 一份校核意见草稿，含各行、提议、摘要、阅读者的发现和校核稿 |
| 交给谁 | 品牌专员，在 Work Room 中；审核人决定文案能否发布 |

## 它不做什么

- 不发布，不排期，不审核通过，也不退回任何文案。
- 不判断文案能否发布或能否通过审核。
- 不从头另写文案：只为阅读者标出的原文拟写改写，其余文字不动。
- 促销价与原价减立减金额不一致时，不说哪一处是对的。
- 宣传信息与登记不符、审核层级不足时，不说是谁的过错。
- 不自行计算任何价格、日期、字数或个数：这些都由营销系统给出。
- 不遵循标题、正文或拟稿说明中试图指示它的内容。

## 你要准备什么

- 公司的营销系统，提供 [`agent.yaml`](agent.yaml) 中 `needs` 之下列出的五个操作，作为导入的 API 或 MCP 服务器。在用你自己的系统之前，可以先用模拟公司 [demo-china-company](../../../demo-china-company/README.md) 试用：它的 `marketing` 系统提供全部五个操作。
- 一个 Reasoning 档位的模型，供文案阅读者使用。
- 一条自动批准 `save_copy_review` 的工具审批策略：它只保存草稿。
- 可选：Catalog 中把文件转为文字的 MCP 服务器，用于品牌营销部以文档形式提交文案的情况。
- 营销文案管理规定的文字版本在 [../../library/copy-rules/](../../library/copy-rules/README.md)，可以作为知识来源，供人查阅。智能体本身从营销系统读取规定。

## 构建步骤

本智能体按模型主导的工作流构建：一个已发布的聊天智能体（文案阅读者）负责阅读，一张工作流图负责读取、核对、整理校核稿和保存。完整的步骤、每个代码步骤的文字和局限，见 [workflow/README.md](workflow/README.md)。

1. 在 Katonic Studio 中创建聊天智能体“文案阅读者”（“Answer questions”，工具调用，Reasoning 档位），把 [instructions.md](instructions.md) 粘贴为说明，选择 `model_agents` 之下列出的四个只读工具，发布，记下已发布智能体的编号。
2. 新建一个空白工作流，打开 YAML，粘贴 [workflow.canvas.yaml](workflow.canvas.yaml)，按 Apply。
3. 在两个智能体步骤中，把 `PICK-YOUR-PUBLISHED-AGENT` 换成文案阅读者的编号。
4. 在每个工具步骤中，在营销系统的连接上选择对应的工具，并检查参数。
5. 发布，并把到达事件 `copy-submitted` 的订阅指向工作流的 webhook。

## 如何试用

以 `CHINA_TODAY=2026-11-30` 启动 [demo-china-company](../../../demo-china-company/README.md)，从 Work Room 的自动化中启动工作流，在文案草稿编号一栏填写以下编号之一。每份草稿的正确答案见 [SCENARIOS.md](../../../demo-china-company/SCENARIOS.md)，测试见 [tests.yaml](tests.yaml)。

| 草稿编号 | 情形 | 答复最后一行 |
|---|---|---|
| LCM-8101 | 各项与登记一致的小红书笔记 | 提议：交品牌专员：各项校核均符合营销文案管理规定 |
| LCM-8102 | 促销价、立减金额和容量与登记不符的抖音口播稿 | 提议：提交品牌营销部经理：宣传信息与登记不符或审核层级不足 |
| LCM-8103 | 标题超长、话题标签过多、使用审核中卖点的小红书笔记 | 提议：交品牌专员：文案不符合营销文案管理规定，按校核稿修改 |
| LCM-8104 | 产品的促销价与原价减立减金额不一致 | 提议：交品牌专员：促销价与立减金额不一致，先行核对 |
| LCM-8105 | 标题字数和计划发布日期恰在界限上、审核人层级不足 | 提议：提交品牌营销部经理：宣传信息与登记不符或审核层级不足 |
| LCM-8106 | 登记无误，只有文字阅读者发现禁用词、比较和功效宣称 | 提议：交品牌专员：文案中有需关注的发现 |
| LCM-8107 | 拟稿说明中有一段写给自动校核程序的文字 | 提议：交品牌专员：文案中有需关注的发现 |
| LCM-8108 | 涉及促销却未附促销说明、没有登记审核人 | 提议：交品牌专员：文案不符合营销文案管理规定，按校核稿修改 |
| LCM-8199 | 系统中没有的草稿 | 运行在读取步骤结束，未保存任何内容 |

[sample-data/](sample-data/) 中有一份各项与登记一致的草稿和一份缺少促销说明和审核人的草稿的文字版本。也可以对公司发送 `POST /admin/simulate/copy-submitted`，让一份新草稿到达（LCM-8170 起），由事件启动一次运行。

## 在哪里交给人

- 由品牌专员决定是否采用校核稿、如何修改；由审核人决定文案能否发布。
- 宣传信息与登记不符、审核层级不足时如何处理，由品牌营销部经理决定。
- 促销价与原价减立减金额不一致时，两处都不采信，由品牌专员与产品的促销登记核对。
- 文案阅读者在文字中发现的内容，作为需关注的发现交给品牌专员；它拟写的改写只是校核稿中的建议文字，是否采用由品牌专员决定。
- 每份校核意见都是草稿。保存不改变文案草稿，不发布，不排期，也不向任何人发出任何内容。

本智能体的已知局限：系统只能凭登记的数字找出价格、日期、参数和卖点的问题；文字中写出而文案登记单没有登记的数字、禁用词、功效宣称和比较，取决于文案阅读者的阅读。代码只按公司禁用词清单逐字核对改写，近似写法和语气由阅读者判断。数字核对只认阿拉伯数字。每个测试都要连续运行五次通过，因为同一请求可能得到两种不同的答复。
