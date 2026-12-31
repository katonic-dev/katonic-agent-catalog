# لائحة دراسة المنافسات في مجموعة غيمران (محاكاة)

**In English.** The bid rules of Ghaymaran Group, a simulated air-conditioning group in Saudi Arabia: eight rules, GTR-1 to GTR-8, that say when a tender may be entered: activity, certificates, bank guarantees, days left, similar projects, penalty and payment terms, capacity, and contradictions in the booklet. The tenders system holds the same records and measures a booklet against them. These documents are written from those records by `demo-saudi-company/tools/make_bid_rule_documents.py`. Nothing here describes a real company, rule or law.

«لائحة دراسة المنافسات في مجموعة غيمران» في ثمانية ملفات، لكل قاعدة ملف. يحفظ نظام المنافسات السجلات نفسها ويقيس الكراسات وفقها. تكتب الأداة `demo-saudi-company/tools/make_bid_rule_documents.py` هذه الملفات من تلك السجلات، وتصلح مصدر معرفة يبحث فيه الموظفون.

> مجموعة غيمران مجموعة شركات افتراضية، وهذه الوثيقة بيانات محاكاة. لا تصف شركة حقيقية ولا نظامًا رسميًا ولا جهة قائمة، وحدود اللائحة قواعد داخلية للمجموعة.

| القاعدة | النتائج الممكنة | الملف |
|---|---|---|
| GTR-1 النطاق والنشاط | ضمن النشاط، خارج النشاط | [gtr-01.md](gtr-01.md) |
| GTR-2 الشهادات والوثائق | الشهادات سارية، شهادة منتهية، شهادة غير مسجلة | [gtr-02.md](gtr-02.md) |
| GTR-3 الضمانات البنكية | ضمن المتاح، يتجاوز المتاح | [gtr-03.md](gtr-03.md) |
| GTR-4 المدة المتبقية | مدة كافية، مدة تحتاج إلى موافقة، مدة غير كافية | [gtr-04.md](gtr-04.md) |
| GTR-5 الخبرات السابقة | خبرات كافية، خبرات غير كافية | [gtr-05.md](gtr-05.md) |
| GTR-6 غرامة التأخير وشروط الدفع | شروط قياسية، شروط تحتاج إلى موافقة، شروط غير مقبولة | [gtr-06.md](gtr-06.md) |
| GTR-7 الطاقة التنفيذية | طاقة كافية، طاقة غير كافية | [gtr-07.md](gtr-07.md) |
| GTR-8 التعارض والالتزامات والاستفسارات | لا تعارض مسجل، تعارض في البيانات | [gtr-08.md](gtr-08.md) |

يقرر مدير إدارة المنافسات الدخول في المنافسة وما يُرسل من الاستفسارات، ويقرر نائب الرئيس التنفيذي للأعمال إذا وُجد شرط غير مستوف.
