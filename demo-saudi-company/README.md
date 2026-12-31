# مجموعة غيمران (محاكاة): demo-saudi-company

**In English.** A simulated company for testing AI agents written in Arabic: Ghaymaran Group (مجموعة غيمران), a family-owned cooling and air-conditioning group in Saudi Arabia with about 1,800 staff and four companies, keeping its books in riyals. It serves the systems the agents of the saudi pack read and save drafts to, each with an OpenAPI 3.0.3 document and an MCP address (streamable HTTP and SSE). Every record, rule, operation description and reply a model reads is in Arabic; operation names, field names and record ids are ASCII. The same company date gives the same data on every start. Nothing here describes a real company, product, authority, court or person, every tax number and commercial register number follows a fixed simulated scheme, and no law is cited: the positions the agents check against are the company's own rules.

مجموعة غيمران مجموعة شركات افتراضية، وكل ما في هذه الخدمة من موظفين وجهات متعاملة وسجلات بيانات محاكاة. تحاكي الخدمة أنظمة مجموعة عائلية تعمل في التبريد والتكييف، يعمل فيها نحو 1,800 موظف في أربع شركات، وحساباتها بالريال، ومنتجاتها تحمل العلامة نسماف. وفي هذه الأنظمة يقرأ وكلاء حزمة saudi السجلات ويحفظون المسودات.

## الأنظمة

| النظام | المسار | المحتوى | العمليات |
|---|---|---|---|
| السجل الموحد للمجموعة | /registry | شركات المجموعة (GMC-)، والإدارات (GMD-)، والموظفون الوارد ذكرهم في السجلات (GME-)، والجهات المتعاملة (GMP-) | 7، وكلها قراءة |

لكل نظام مواصفة OpenAPI على `/<النظام>/openapi.json`، وصفحة توثيق على `/<النظام>/docs` لا تحمّل شيئًا من الإنترنت، وعنوانا MCP على `/<النظام>/mcp` و`/<النظام>/sse`. وتبين كل عملية أثرها في البيانات: قيمة `x-effect` هي `read` أو `draft` أو `change`، وينتهي ملخص كل عملية POST بإحدى العبارات (قراءة فقط) أو (مسودة) أو (تغيير). ولا توجد عملية تعتمد طلبًا أو توقع عقدًا أو تصرف مبلغًا أو تقدم عرضًا أو ترسل رسالة أو تحذف سجلًا.

سجلات كل نظام والإجابة الصحيحة لكل وكيل في [SCENARIOS.md](SCENARIOS.md).

## التشغيل

```
pip install -r requirements.txt
SAUDI_TODAY=2026-11-30 SAUDI_API_KEY=YOUR_KEY uvicorn main:app --port 8080
```

افتح http://localhost:8080/ لعرض الأنظمة. ولقراءة جهة متعاملة واحدة مع المفتاح:

```
curl -H "X-API-Key: YOUR_KEY" http://localhost:8080/registry/counterparties/GMP-201
```

| الإعداد | المعنى |
|---|---|
| `SAUDI_TODAY` | تاريخ الشركة (YYYY-MM-DD). تُحسب منه جميع تواريخ البيانات، فالتاريخ نفسه يعطي البيانات نفسها عند كل تشغيل. إذا تُرك فهو تاريخ يوم التشغيل |
| `SAUDI_API_KEY` | مفتاح API، ويُرسل في الترويسة `X-API-Key` أو `Authorization: Bearer`. إذا تُرك على جهاز شخصي أنشأت الخدمة مفتاحًا وعرضته مرة واحدة، وهو إلزامي على العنقود |
| `SAUDI_AUTH=off` | يوقف التحقق من المفتاح. للجهاز الشخصي فقط، وترفض الخدمة العمل به على العنقود |
| `SAUDI_WEBHOOKS` و`SAUDI_WEBHOOK_HOSTS` | الاشتراكات في أحداث الوصول (قائمة JSON)، والخوادم المسموح بالإرسال إليها |
| `DATA_DIR` | تُكتب الحالة في ملف JSON في هذا المجلد. إذا تُرك بقيت الحالة في الذاكرة وحدها |

## ربط وكيل ذكاء اصطناعي

افتح `/connect` في الخدمة وهي تعمل (الرابط في الصفحة الأولى)، واختر الأنظمة وما يُسمح للوكيل به. تكتب الصفحة، وفيها عنوان هذه الخدمة: أمرًا من سطر واحد للتحقق من العنوان والمفتاح، وملف المشروع `.mcp.json` لعميل MCP، وبيانات الربط لأي عميل آخر، وثلاثة طلبات تضع علامة على التشغيل وتبين ما فعله الوكيل. لا تعرض الصفحة المفتاح، بل تكتب `YOUR_KEY` مكانه. والاختيار الأول هو القراءة وحفظ المسودات فقط، فلا يستطيع وكيل رُبط من هذه الصفحة تغيير البيانات ما لم يُختر العنوان الذي يضم كل العمليات.

تعريفات الأدوات كلها على JSON Schema القياسي. ومواصفة OpenAPI من الإصدار 3.0 تكتب «أكبر من» بصيغة خاصة بها (`"exclusiveMinimum": true`)، وترفض بعض جهات تقديم النماذج قائمة أدوات مكتوبة بهذه الصيغة، ولذلك تكتب قائمة أدوات MCP القيد نفسه بالصيغة القياسية، ويفحص `tests/test_tool_definitions_are_standard.py` كل أداة.

## عمليات المختبِر

| العملية | الأثر |
|---|---|
| `POST /admin/reset` | تعيد جميع البيانات إلى حالتها الأولى |
| `POST /admin/reset/<النظام>` | تعيد ما غيّره ذلك النظام وحده |
| `POST /admin/simulate/<نوع الوصول>` | تحاكي وصول سجل واحد. أنواع الوصول والسجل الذي يصل في قسم كل نظام من [SCENARIOS.md](SCENARIOS.md) |
| `GET /admin/changes` و`GET /admin/calls` | ما تغير عن البيانات الأولى، والعمليات التي استُدعيت. بعد `POST /admin/mark` يمكن إضافة `?since=mark` |

## قواعد البيانات

- البيانات كلها محاكاة. لا يرد فيها اسم شركة أو منتج أو جهة أو محكمة أو شخص حقيقي، ولا يُستشهد فيها بنص نظام، والمدن مذكورة بأسمائها وحدها بلا عنوان.
- الأرقام الضريبية وأرقام السجلات التجارية على صيغة ثابتة لا تلتبس برقم حقيقي: الرقم الضريبي 15 رقمًا، أولها 3999 ثم 00000 وآخرها 3، والسجل التجاري 10 أرقام أولها 9999. وعناوين البريد تحت `example.sa` و`example.com` فقط، ولا ترد أرقام هواتف ولا حسابات بنكية. ويفحص `tests/test_api.py` ذلك كله.
- تُحسب التواريخ كلها من تاريخ الشركة، وهي ميلادية. ولا يرد في السجلات لفظ يتغير معناه بتغير يوم القراءة، مثل «أمس» أو اسم يوم من أيام الأسبوع.
- أرقام السجلات ثلاثة أحرف كبيرة ثم شرطة ثم أرقام، وكل بادئة لمجموعة سجلات واحدة: GMC وGMD وGME وGMP (السجل الموحد للمجموعة).
- المبالغ بالريال على الصيغة 12,500 ريال أو 1,196.00 ريال، والتواريخ في الجمل على الصيغة 27 نوفمبر 2026 وفي الحقول على الصيغة 2026-11-27.
- أيام العمل من الأحد إلى الخميس.

## الاختبارات

```
pip install -r requirements-dev.txt
pytest -q
```

تفحص الاختبارات الخدمة، وتفحص بها مجلدات الوكلاء في حزمة saudi، وتشغل خطوات الكود لكل سير عمل على الجهاز نفسه. وتكتب أدوات `tools/` الصفحات المولدة من البيانات والكود: يكتب `join_scenarios.py` الصفحة SCENARIOS.md، ويكتب `make_workflow_files.py` ملفات خطوات الكود لكل سير عمل. أما `step_shared.py` فهو الجزء المشترك الذي يبدأ به كل ملف `step.py` في الحزمة.
