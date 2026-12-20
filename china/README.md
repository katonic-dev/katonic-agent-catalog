# 面向中国企业的 AI 智能体：6 个带测试的示例

**In English.** Six AI agent examples for companies in China, written natively in Simplified Chinese and built on the Katonic platform: contract review against the company's own contract clause playbook, the check of an expense claim and its invoices against the company's own expense rules, the check of a draft internal official document against the company's own document rules, the review of a supplier's bid to a tender the company runs, against the company's own tender rules, the check of a marketing copy draft for 小红书 and 抖音 against the company's own copy rules, and the handling of an after-sales ticket against the company's own after-sales rules. It is specified against one simulated company, Lanchuan Group (澜川集团), a manufacturing and trading group in eastern China with about 1,500 staff, whose systems run with their tests in [demo-china-company](../demo-china-company/README.md). Everything a user or the model reads is in Chinese: the records, the rules, the instructions, the tests and the replies. Code, operation names and record ids stay in ASCII. Each agent prepares the work and a named person decides; no agent accepts, signs, seals, scores a bid, sends or pays.

6 个 AI 智能体示例，面向中国企业，用简体中文原生编写，构建在 Katonic 平台上。它们依据一家模拟公司编写：澜川集团，一家位于华东地区的制造与贸易集团，约1,500名员工，下设制造和贸易两家企业，以人民币记账。它的业务系统连同测试在 [demo-china-company](../demo-china-company/README.md) 中运行，合同条款手册在 [library/playbook](library/playbook/README.md) 中，公司报销制度在 [library/expense-rules](library/expense-rules/README.md) 中，公文管理办法在 [library/document-rules](library/document-rules/README.md) 中，招标管理办法在 [library/tender-rules](library/tender-rules/README.md) 中，营销文案管理规定在 [library/copy-rules](library/copy-rules/README.md) 中，售后服务规定在 [library/service-rules](library/service-rules/README.md) 中，都可作为知识来源。

每个智能体都遵循一条规则：它准备工作，由一位具名的人作决定。没有智能体会接受条款、签署、盖章、批准报销、编发文字号、签发、评标定标、发布文案、答复客户、批准退货退款或赔偿、向外发出任何内容或付款。答复的最后一行把决定交给一个具名的岗位。

## 阅读下表之前要知道的三件事

- **模型主导的工作流。** 系统衡量数字，模型阅读文字，代码核对模型的回答：每条引文、每个数字和编号都要与读到的记录一致，由人写下的每段文字都要被引用，系统列出的每一处可能不一致之处都要标为需关注。不合格的回答退回一次，第二次仍不合格的，运行停止，不保存任何内容。
- **系统负责计算。** 金额、合计、天数和立场都由公司的系统给出，每个都附一句说明。智能体的工作是阅读。数字恰在界限上时，系统的说明写明落在哪一边。
- **公司自己的制度。** 智能体依据的立场是公司的制度，保存在 `library/` 中。页面和数据不引用任何法律条文，不提及任何真实的公司、产品、机构、法院或个人。

## 智能体

| # | 智能体 | 做什么 | 类型和形式 | 人在哪里使用 |
|---|---|---|---|---|
| | **法务与合同** | | | |
| 1 | [合同审查](agents/contract-review/) | 对交易对方发来的采购或销售合同，按合同条款手册 HTC-1 至 HTC-8 逐个主题列出立场，另列缺少的必备条款、手册未涉及的条款、正文与附件的金额差异和未结争议，附手册标准措辞，交法务专员 | 工作流，事件触发，模型主导 | Work Room，自动化 |
| | **财务与报销** | | | |
| 2 | [发票与报销审核](agents/expense-claim-check/) | 对员工提交的报销单，按公司报销制度 BXZ-1 至 BXZ-7 逐行列出缺少发票、金额不一致、购买方不符、不在报销期限内或超出限额，另列重复的发票号码和审批层级；阅读者判断文字所支持的费用类别，交财务专员 | 工作流，事件触发，模型主导 | Work Room，自动化 |
| | **综合办公室** | | | |
| 3 | [公文写作与校核](agents/official-document-check/) | 对部门提交的公文草稿（通知、请示、报告、函、会议纪要），按公文管理办法 GWR-1 至 GWR-7 逐项列出要素、发文字号、标题、一文一事、附件、签发层级和日期的校核结果，另列重号的发文字号，按规范用语整理校核稿，交办公室文秘 | 工作流，事件触发，模型主导 | Work Room，自动化 |
| | **采购与招标** | | | |
| 4 | [投标文件审查](agents/bid-document-review/) | 公司作为采购方发起招标，对供应商递交的投标文件，按招标管理办法 ZBR-1 至 ZBR-8 逐条列出递交时间、资格证明文件、投标保证金、投标有效期、报价计算、最高限价、交货期和偏离声明的衡量结果；阅读者对照招标项目的要求阅读投标函、偏离表、技术响应、报价附注和附言，找出未声明的偏离和附加条件，交采购专员。不评分、不排序、不说由谁中标 | 工作流，事件触发，模型主导 | Work Room，自动化 |
| | **品牌营销** | | | |
| 5 | [营销文案校核](agents/marketing-copy-check/) | 对品牌营销部为小红书和抖音拟写的文案草稿，按营销文案管理规定 YXR-1 至 YXR-7 逐项列出促销价与立减金额、促销期、产品参数、卖点依据、促销说明、标题与话题标签和审核人的校核结果，另列促销价与立减金额不一致之处；阅读者找出禁用词、没有卖点依据的功效宣称、与登记不一致的数字和与其他品牌的比较，只为标出的原文拟写改写，交品牌专员 | 工作流，事件触发，模型主导 | Work Room，自动化 |
| | **客户服务与售后** | | | |
| 6 | [客服工单处理](agents/service-ticket-handling/) | 对客户提出的售后工单，按售后服务规定 SHR-1 至 SHR-8 逐个条目列出保修期、退货期限、运费、上门响应时限、赔偿上限、交售后主管和答复期限的衡量结果，另列同一货物此前的工单；阅读者判断客户实际提出的诉求，读出与记录不符的说法和人为损坏、安全事故、对外投诉等情形，并起草只写规定所给内容的回复草稿，交售后专员 | 工作流，事件触发，模型主导 | Work Room，自动化 |

目录中各包的全部智能体：[all agents](../docs/all-agents.md)。

## 智能体如何连接公司的系统

1. **导入的 API。** 公司把已有 API 的 OpenAPI 文件交给平台，每个操作成为一个工具。
2. **MCP 服务器**，运行在公司自己的集群中。
3. **知识来源。** 公司自己的制度文件，按每位读者的权限编入索引。

在连接你自己的系统之前，模拟公司 [`demo-china-company/`](../demo-china-company/README.md) 提供前两种方式，它的[场景页](../demo-china-company/SCENARIOS.md)给出每个用例的正确答案。

## 模拟数据

澜川集团并不存在。本包中它的每一名员工、每一家往来单位、每一份合同和每一条记录都是模拟的，出现之处都标明是模拟的。
