# 澜川集团（模拟）：demo-china-company

**In English.** A simulated company for testing AI agents written in Simplified Chinese: Lanchuan Group (澜川集团), a manufacturing and trading group in eastern China with about 1,500 staff and three entities, keeping its books in 人民币. It serves the systems the agents of the [china pack](../china/README.md) read and save drafts to, each with an OpenAPI 3.0.3 document and an MCP address (streamable HTTP and SSE). Every record, rule, operation description and reply a model reads is in Chinese; operation names, field names and record ids are ASCII. The same company date gives the same data on every start. Nothing here describes a real company, product, body, court or person, and no law is cited: the positions the agents check against are the company's own rules.

澜川集团是模拟的公司，本服务中的每一名员工、每一家往来单位、每一份合同、每一宗争议、每一张报销单和发票、每一个产品和每一篇文案、每一张售后工单以及每一条记录都是模拟的。它模拟一家华东地区制造与贸易集团的业务系统，约1,500名员工，三家法人主体，以人民币记账，供 [china 包](../china/README.md)的智能体读取和保存草稿。

## 系统

| 系统 | 路径 | 保存的内容 | 操作 |
|---|---|---|---|
| 组织与往来单位 | /registry | 三家法人主体（LCG-）、十个部门（LCD-）、记录中提到的员工（LCE-）、往来单位（LCP-） | 7，均只读 |
| 法务 | /legal | 合同条款手册（HTC-1 至 HTC-8）、待审查的合同（LCC-）、争议案件（LCZ-）、合同审查意见草稿 | 8：7 个只读，1 个保存草稿 |
| 财务 | /finance | 公司报销制度（BXZ-1 至 BXZ-7）、报销单及所附发票和附言（BXD-）、报销审核意见草稿 | 7：6 个只读，1 个保存草稿 |
| 综合办公室 | /office | 公文管理办法（GWR-1 至 GWR-8）和规范用语（GWY-1 至 GWY-10）、发文登记（GWF-）、待校核的公文草稿（GWD-）、公文校核意见草稿 | 8：7 个只读，1 个保存草稿 |
| 采购 | /procurement | 招标管理办法（ZBR-1 至 ZBR-8）、公司作为采购方发起的招标项目（LCT-）、供应商递交的投标文件（LCB-）、投标文件审查意见草稿 | 8：7 个只读，1 个保存草稿 |
| 营销 | /marketing | 营销文案管理规定（YXR-1 至 YXR-8，含公司禁用词清单）、澜悦小家电的产品登记（LCS-）、待校核的小红书和抖音文案草稿（LCM-）、文案校核意见草稿 | 8：7 个只读，1 个保存草稿 |
| 客服 | /service | 售后服务规定（SHR-1 至 SHR-8）、客户服务档案（KHD-）、销售订单（XSD-）、售后工单及客户原话和备注（LCK-）、工单处理意见草稿 | 7：6 个只读，1 个保存草稿 |

每个系统在 `/<系统>/openapi.json` 给出 OpenAPI 文档，在 `/<系统>/docs` 给出接口文档页（不从互联网加载任何内容），在 `/<系统>/mcp` 和 `/<系统>/sse` 给出 MCP 地址。每个操作都写明它对数据做什么（`x-effect` 为 `read`、`draft` 或 `change`），POST 操作的摘要以（只读）、（草稿）或（变更）结尾。这里没有任何操作会接受条款、签署、盖章、编发文字号、签发、印发、发出回复、批准报销、评标定标、发布文案、答复客户、批准退货退款或赔偿、付款或删除任何内容。

每个系统的记录和每个智能体的正确答案见 [SCENARIOS.md](SCENARIOS.md)。

## 启动

```
pip install -r requirements.txt
CHINA_TODAY=2026-11-30 CHINA_API_KEY=换成你的密钥 uvicorn main:app --port 8080
```

然后打开 http://localhost:8080/ 查看各系统，或用密钥读取一份合同：

```
curl -H "X-API-Key: 换成你的密钥" http://localhost:8080/legal/contracts/LCC-3101/review
```

| 设置 | 作用 |
|---|---|
| `CHINA_TODAY` | 公司日期，格式 YYYY-MM-DD。数据中的每个日期都由它推算，同一日期每次启动得到同样的数据。不设置时为当天 |
| `CHINA_API_KEY` | 密钥，放在 `X-API-Key` 头或 `Authorization: Bearer` 中。在笔记本上不设置时，生成一个并打印一次；在集群上必须设置 |
| `CHINA_AUTH=off` | 关闭密钥校验，只能在自己的电脑上使用；在集群上会被拒绝 |
| `CHINA_WEBHOOKS`、`CHINA_WEBHOOK_HOSTS` | 到达事件的订阅（JSON 列表）和允许发送到的主机 |
| `DATA_DIR` | 把状态写入这个目录下的一个 JSON 文件；不设置时只保存在内存中 |

## 连接智能体

在运行中的服务上打开 `/connect`，首页有链接。选择系统以及智能体可以做什么，页面就会写出已填好本服务地址的内容：检查地址和密钥的一行命令、供 MCP 客户端使用的 `.mcp.json` 项目文件、供其他客户端使用的连接信息，以及标记一次运行并查看智能体做了什么的三个请求。页面不显示密钥，文件和命令中用 `YOUR_KEY` 代替。页面默认给出只读取和保存草稿的地址，所以在选择完整地址之前，由此连接的智能体无法修改任何数据。

每个工具定义都是标准的 JSON Schema。OpenAPI 文档是 3.0 版，它用自己的方式写“大于”（`"exclusiveMinimum": true`），模型服务商会拒绝这样写的工具列表。所以 MCP 工具列表用标准方式写同一个限制，`tests/test_tool_definitions_are_standard.py` 会检查每个工具。

## 测试人员的操作

| 操作 | 作用 |
|---|---|
| `POST /admin/reset` | 全部数据恢复到初始状态 |
| `POST /admin/reset/<系统>` | 只恢复该系统改动过的数据 |
| `POST /admin/simulate/contract-received` | 一份待审查的合同到达（LCC-3170 起），并通知订阅者 |
| `POST /admin/simulate/expense-claim-submitted` | 一份报销单提交到财务（BXD-5170 起），并通知订阅者 |
| `POST /admin/simulate/document-submitted` | 一份待校核的公文草稿到达（GWD-4170 起），并通知订阅者 |
| `POST /admin/simulate/bid-received` | 一份投标文件到达采购系统（LCB-6270 起），并通知订阅者 |
| `POST /admin/simulate/copy-submitted` | 一份待校核的文案草稿到达（LCM-8170 起），并通知订阅者 |
| `POST /admin/simulate/ticket-received` | 一张售后工单到达客服系统（LCK-7170 起），并通知订阅者 |
| `GET /admin/changes`、`GET /admin/calls` | 与初始数据相比改动了什么，调用了哪些操作；`POST /admin/mark` 之后可以加 `?since=mark` |

## 数据的规则

- 模拟数据。没有真实的公司、产品、机构、法院或个人，不引用任何法律条文。`tests/test_api.py` 中的 `REAL_NAMES` 是测试读取的名单。
- 每个日期都由公司日期推算。记录中没有“昨天”“上周”“三天前”“星期一”之类随阅读之日而变的说法。
- 记录编号由二至四个大写字母、一个连字符和其余部分组成。每个前缀只属于一个记录集：LCG、LCD、LCE、LCP（组织与往来单位），HTC、LCC、LCZ（法务），BXZ、BXD（财务），GWR、GWY、GWF、GWD（综合办公室），ZBR、LCT、LCB（采购），YXR、LCS、LCM（营销），SHR、KHD、XSD、LCK（客服）。发票号码和纳税人识别号以 SIM 开头，不是记录编号。
- 金额以人民币写作 1,280,000.00元，日期写作 2026年11月30日。

## 测试

```
pip install -r requirements-dev.txt
pytest -q
```

测试也会用本公司检查 [china 包](../china/README.md)的智能体文件夹，并在本地运行每个工作流的代码步骤。`tools/` 中的脚本写出由数据和代码生成的页面：`join_scenarios.py` 写出 SCENARIOS.md，`make_workflow_files.py` 写出各工作流的代码步骤文件，`make_playbook_documents.py` 写出 `china/library/playbook/` 中的手册文件，`make_expense_rule_documents.py` 写出 `china/library/expense-rules/` 中的报销制度文件，`make_document_rules.py` 写出 `china/library/document-rules/` 中的公文管理办法文件，`make_tender_rule_documents.py` 写出 `china/library/tender-rules/` 中的招标管理办法文件，`make_copy_rule_documents.py` 写出 `china/library/copy-rules/` 中的营销文案管理规定文件，`make_service_rule_documents.py` 写出 `china/library/service-rules/` 中的售后服务规定文件。
