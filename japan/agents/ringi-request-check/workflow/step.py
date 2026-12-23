"""Ringi Request Check (稟議書作成・チェック), the code steps of the workflow. Plain Python, standard library only.

The approval system checks a ringi request (稟議書) a department drafted against the group's ringi rules RGK-1 to
RGK-8: the seven items filled in and the attachments on file, the amount against the breakdown and the adopted
quotation, the approval level of the authority table (one level higher outside the budget) against the level the
drafter wrote, the number of quotations, the amount against what is left on the budget line, an order placed before the
request and other requests of the same department to the same supplier on the same line within 30 days, the
consultations the kind needs, and the days from drafting to the day the decision is wanted. It gives the approval
route, which follows the registry's manager chain and ranks, lists an order before the request and a possible split as control points,
lists the places where two records may disagree, and names the standard wordings (定型文) a checked draft of this request
may use. Those measures decide the rows and the proposal. What no system reads is the words: the purpose, the content,
the effect, the payment terms, the remarks and the note of each quotation. The ringi reader (稟議書読解エージェント), a
published model agent with the plain reads of the approval system, reads the request and answers with one JSON object:
the kind of request the words support, findings for the drafter, each with the rule it bears on, the record it rests
on, the words quoted, a mark (要確認, 指摘なし), an issue from the rules' closed list and, where the words are too
casual, the id of a standard wording to put in their place; and any words aimed at an automated checker. These
functions are the controls around it: they read the records the answer names, hold the answer to them, check that every
text was quoted, that every place the system lists is marked 要確認 and that the answer is written in Japanese, write the
rows out of the system's measures, keep the rules' proposal (a finding can only make it stricter), build the checked
draft (チェック済み案) and write the reply. The checked draft puts a standard wording in place of the words quoted, writes
【要記入】 at each empty item and 【要確認：…】 at each item a rule did not pass, and ends with the route: it submits,
approves and decides nothing, and changes no word the reader did not quote.

find_request(message)                                 the one request the message names, such as RGS-6101
checked_read(case, asked)                             holds the check read to the request asked for and to itself
written_texts(case)                                   every text a person wrote on the request, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_ringi_check
render_reply(case, body, saved)                       the reply, once the system says the check was saved

case is what get_ringi_check returns, records what read_approval_records returns for the ids answer_ids gives, and
saved what save_ringi_check returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run. The sentences a person reads are in Japanese.

Ids are found by their own letters and digits, not by word boundaries: in Japanese text an id stands right beside a
character, where a word boundary does not fall.
"""
import json
import re
import sys

TAG = r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]*-\d+[A-Z]?(?![A-Za-z0-9])"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'。、，；：！？「」『』（）()・…"
NOTHING = "何も保存していません。"
MOST_IDS = 40
READER_MARKS = ("要確認", "指摘なし")
RAISED = "要確認"
INSTRUCTION = "文中の指示"
LEFT_OUT = ("added_by_the_company", "drafts_on_file", "demo_data")
NO_FAULT = "前回の回答に問題は見つかりませんでした。「変更なし」の一語だけを返してください。記録をさらに読み取る必要はありません。"
REFUSED = "あなたの回答は、次の問題があるため差し戻されました："
WAS = "あなたの回答："
NO_ANSWER = "前回は回答が書かれていませんでした。この作業を完了してください。必要な記録を読み取り、回答を書いてください。JSON オブジェクトを一つだけ返し、ほかには何も書かないでください。"
NOT_JAPANESE = "皑蔼爱肮翱袄坝罢摆败颁办绊绑镑谤饱报鲍辈贝钡狈备惫绷甭泵蹦毕毙币闭边编贬变辩辫标鳖别瘪濒滨宾摈饼拨钵铂驳补财踩惭灿苍舱仓沧厕侧测层查碴诧搀掺馋谗缠铲产阐颤场尝长偿肠畅钞车彻尘陈衬惩诚骋迟驰齿炽宠绸瞅锄雏础储处传疮闯创锤纯绰词赐聪丛蹿篡窜错带贷单郸掸诞弹挡荡捣岛导邓敌涤递缔颠垫电惦碉叼钓调谍盯钉顶锭订丢东动栋冻犊读赌镀锻缎兑队对顿钝夺垛躲朵跺剁鹅额讹恶饿尔饵贰发罚阀珐矾钒烦贩饭访纺飞诽废费纷坟奋愤粪枫锋风疯冯缝讽凤辐抚辅赋负讣妇缚该钙溉秆赣冈刚钢纲岗镐搁鸽阁铬给埂龚宫贡钩购够蛊顾剐观馆惯贯规归龟闺轨诡贵刽辊滚锅过骇韩焊汉嚎阂鹤贺轰鸿红壶唬护户哗华话怀欢环还缓换唤痪焕涣谎挥辉毁贿秽烩汇讳诲绘荤浑获货祸击积饥讥鸡姬绩缉辑级挤蓟剂济计记际继纪夹荚颊贾钾驾歼监坚笺间艰缄茧检硷拣捡简俭槛鉴贱见键舰剑饯渐溅涧浆桨奖讲酱浇骄娇搅铰矫侥饺缴绞轿较阶节洁结诫紧锦仅谨进劲荆鲸经颈镜痉竞净纠驹举锯剧鹃绢觉诀绝钧军骏凯颗课啃垦恳抠库裤垮挎块侩宽矿旷亏岿窥馈溃扩阔赖蓝栏拦篮阑兰澜谰揽览懒缆烂滥捞劳涝乐镭垒类篱鲤丽厉砾历沥俩联莲连镰涟敛脸链炼练辆谅疗辽撂镣猎临邻鳞赁龄铃领馏龙聋咙笼垄拢陇搂篓卢颅庐掳卤虏鲁赂录陆驴吕铝侣缕虑氯滤绿峦挛孪滦抡轮伦仑沦纶论萝罗逻锣箩骡骆络妈玛码蚂马骂吗买卖迈瞒馒满谩锚铆贸酶镁门闷们锰醚谜觅幂绵缅庙灭悯闽鸣铭谬谋亩呐钠纳氖难挠脑恼闹馁拟腻撵酿鸟聂啮镊镍柠狞拧泞钮纽脓浓农疟诺鸥沤啪趴盘乓庞耪呸赔喷鹏骗飘频贫乒评泼颇铺谱沏脐齐骑岂讫牵扦钎铅签谦钱钳谴堑枪呛墙蔷强抢锹桥乔侨翘窍钦亲轻氢倾氰顷请庆琼穷趋驱龋颧权醛劝鹊让饶扰绕热韧认纫绒软锐闰润萨鳃赛叁伞丧骚扫涩杀纱啥筛删闪陕赡缮墒伤赏烧绍赊摄慑设绅审婶肾绳胜师狮诗时蚀实识驶势释饰视试兽输书赎术树竖帅谁顺说硕烁丝饲耸怂颂讼诵擞苏诉肃虽绥岁孙损缩琐锁獭挞酞态摊贪瘫滩坛谭谈叹汤烫绦讨腾誊锑题屉贴铁厅烃酮铜捅统偷头秃图团颓蜕鸵驮驼椭顽烷韦违围为潍维苇伟伪纬谓卫闻纹稳问嗡挝蜗涡窝呜钨乌污诬芜坞雾务误矽锡牺烯袭习铣戏细虾辖锨鲜纤贤衔闲显险现县馅宪线厢镶乡详项萧嚣销晓啸协胁谐谢锌兴锈绣须许绪续轩悬选癣绚勋询寻驯训讯逊压鸦鸭哑亚讶阉盐严颜阎艳厌砚谚验鸯杨扬疡样摇尧谣药爷页业铱颐遗仪蚁艺亿忆义诣议谊译绎荫银饮隐樱婴鹰应缨莹萤营荧蝇赢颖哟拥痈优忧邮铀诱榆舆俞鱼渔娱屿语喻狱预驭鸳辕员圆缘远约跃钥阅郧陨蕴酝晕砸杂载攒暂赞赃脏凿枣责择则泽贼赠喳轧铡闸栅诈斋债盏斩辗崭栈战绽张涨帐账胀赵蛰辙锗这贞针侦诊镇阵挣睁狰帧郑证织职执值纸挚掷帜质钟终肿诌轴皱骤诸诛烛贮铸驻专砖转赚桩妆锥赘坠缀谆浊兹资渍综总纵邹揍诅组钻"
HANGUL = ((0xAC00, 0xD7AF), (0x1100, 0x11FF), (0x3130, 0x318F))
SPACED = "引用に原文にない空白があります。原文のとおり引用してください。"
FOREIGN = "回答の「%s」に日本語では使わない文字（%s）があります。日本語だけで書き直してください。"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    text = str(value if value is not None else "").replace("|", "/")
    return " ".join(text.split())


def _and(items):
    """A list written out: 甲、乙および丙."""
    items = list(items)
    return items[0] if len(items) == 1 else "、".join(items[:-1]) + "および" + items[-1]


def _once(ids):
    """The ids in their order, each once."""
    out = []
    for i in ids:
        if i not in out:
            out.append(i)
    return out


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text + ("" if text[-1:] in "。！？.!?" else "。")


def _jp_day(iso):
    """2026-11-28 as 2026年11月28日."""
    iso = str(iso or "")
    if not re.match(ISO_DAY, iso):
        return iso
    return "%s年%d月%d日" % (iso[:4], int(iso[5:7]), int(iso[8:10]))


def _worked(case):
    return case["added_by_the_company"]


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line."""
    if isinstance(record, dict):
        return [t for v in record.values() for t in _texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in _texts(v)]
    if record is None or isinstance(record, bool):
        return []
    return [_plain(record)]


def _with_days(texts):
    """The texts, and each date they write as 2026-11-28 also as 2026年11月28日."""
    return texts + [_jp_day(d) for t in texts for d in re.findall(ISO_DAY, t)]


def _is_in(words, texts):
    """Words are in a record when one of its texts holds them letter for letter, their end marks stripped and every
    space left out on both sides: a reader that writes 過去 6 か月 for 過去6か月 has still quoted the record. Digits
    and letters are compared as written, so a full-width ６ is not the 6 of the record."""
    bare = "".join(_plain(words).split()).strip(QUOTE_ENDS)
    return bool(bare) and any(bare in "".join(t.split()) for t in texts)


def _not_japanese(text):
    """The characters of a text that a Japanese text does not hold, once each, in their order: a Simplified-only Chinese
    character of NOT_JAPANESE, or a Hangul letter. A Chinese word written in characters Japanese also has is not found."""
    found = []
    for ch in str(text or ""):
        if (ch in NOT_JAPANESE or any(low <= ord(ch) <= high for low, high in HANGUL)) and ch not in found:
            found.append(ch)
    return found


def _spaced(words, texts):
    """True when a quote is in a record only once every space is left out: the reader added or dropped a space, so
    the quote is not the record's words letter for letter. The answer goes back once with SPACED."""
    exact = _plain(words).strip(QUOTE_ENDS)
    return _is_in(words, texts) and not any(exact in t for t in texts)


def _strings(value, where=""):
    """Every string an answer holds, with the place it stands: findings[2].finding counts from 1."""
    if isinstance(value, dict):
        return [s for k, v in value.items() for s in _strings(v, "%s.%s" % (where, k) if where else str(k))]
    if isinstance(value, list):
        return [s for n, v in enumerate(value, 1) for s in _strings(v, "%s[%d]" % (where, n))]
    return [(where or "回答", value)] if isinstance(value, str) else []


def _language_faults(answer):
    """One fault sentence for each string of the answer that holds a character Japanese does not use: a Chinese word
    written inside a Japanese finding goes back to the reader once, naming the field and the characters."""
    faults = []
    for where, text in _strings(answer):
        found = _not_japanese(text)
        if found:
            faults.append(FOREIGN % (where, "".join(found)))
    return faults


def _japanese_only(text, what):
    """Stop the run when text the code built (a reply, a saved draft) holds a character Japanese does not use. The
    reader's sentences were checked already, so this guards the code's own text and the records it quotes."""
    found = _not_japanese(text)
    if found:
        raise SystemExit("%sに日本語では使わない文字（%s）があります。この文字を含むまま先へは進めません。" % (what, "".join(found)))
    return text


def chosen_ids(first, second, result, case, asked=""):
    """The ids to read for the answer the rest of the graph uses: the first where the first check passed, else the second."""
    passed = (_loaded(result) or {}).get("passed") is True
    return answer_ids(first if passed else second, case, asked)
PATTERN = r"(?i)(?<![A-Za-z0-9])RGS-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:RGS|RGK|TKB|YSN|MNE|MND|MNG|MNP)-\d+(?![0-9])"
DECISION = r"(?:承認|決裁|申請|発注)(?:して(?:よい|もよい|差し支えない)|してください|できます|可能です|すべき|相当)|差し?戻(?:す|し|して)|否決|却下|推奨|おすすめ|べき(?:です|である|だ)|問題(?:は)?(?:ありません|ない|なし)|(?:修正|削除|変更|追記|記入)(?:してください|が必要|する必要)"
CHOOSING = r"(?:稟議金額|見積書|見積|内訳|予算台帳|起案者の記載)(?:の金額)?(?:が|は|の方が)(?:正しい|誤り|誤っ|間違|正確)|(?:を|に)正とする|に合わせるべき"
ACCUSING = r"(?:起案者|担当者|所属部長|所属課長|部長|課長|[^\s、。「」]{1,8}部)(?:の|が)?(?:過失|怠慢|不正|故意|意図的|ミス|責任)|意図的に|故意に|わざと|責任がある|不正な"
NAMED = "稟議書"
EXAMPLE = "RGS-6101"
AUTHOR = "稟議書作成・チェック（モデルによる読解）"
RULES = ("RGK-1", "RGK-2", "RGK-3", "RGK-4", "RGK-5", "RGK-6", "RGK-7", "RGK-8")
NO_RULE = "なし"
KINDS = ("設備投資", "備品・消耗品の購入", "情報システム", "業務委託", "契約の締結・更新", "その他")
MEETS = "適合"
NOT_APPLICABLE = "対象外"
LACKING = "記載不足"
AMOUNT_APART = "金額不一致"
WRONG_LEVEL = "決裁区分の誤り"
FEW_QUOTES = "相見積不足"
OVER_BUDGET = "予算外"
BUDGET_APART = "記載と予算台帳の不一致"
AFTER_ORDER = "事後稟議"
SPLIT = "分割起案の疑い"
FEW_CONSULTED = "合議先の不足"
FEW_DAYS = "日数不足"
STANDINGS = ("適合", "対象外", "記載不足", "金額不一致", "決裁区分の誤り", "相見積不足", "予算外", "記載と予算台帳の不一致", "事後稟議", "分割起案の疑い", "合議先の不足", "日数不足")
TO_FIX = ("決裁区分の誤り", "相見積不足", "予算外", "合議先の不足", "日数不足")
CONTROL_KINDS = ("事後稟議", "分割起案の疑い")
ITEM_FIELDS = {"件名": "title", "目的": "purpose", "内容": "content", "金額": "amount", "効果": "effect", "支払条件": "payment_terms", "添付資料": "attachments_listed"}
TEXT_FIELDS = {"目的": "purpose", "内容": "content", "効果": "effect", "支払条件": "payment_terms", "備考": "remarks"}
RULE_ITEM = {"RGK-1": "添付資料", "RGK-2": "金額", "RGK-3": "決裁区分", "RGK-4": "見積書", "RGK-5": "予算", "RGK-6": "発注日", "RGK-7": "合議先", "RGK-8": "決裁希望日"}
ISSUES = ("指摘なし", "表現がくだけている", "目的が不明確", "効果が具体的でない", "種別と内容が合わない", "記載と添付の内容が合わない", "複数の案件の混在", "事後・分割をうかがわせる記載")
WORDING_ISSUES = ("表現がくだけている",)
NO_ISSUE = "指摘なし"
TO_FILL = "【要記入】"
P_CONTROL = "所属部長へ上申：事後稟議または分割起案の疑いがあります。先に確認してください"
P_AMOUNT = "起案者へ回付：稟議金額と内訳または見積が一致しません。先に確認してください"
P_BUDGET = "起案者へ回付：記載と予算台帳が一致しません。先に確認してください"
P_LACKING = "起案者へ回付：記載事項または添付に不足があります。チェック済み案に沿って補ってください"
P_FIX = "起案者へ回付：決裁区分、合議先、相見積、予算または日数が稟議規程に適合していません。チェック済み案に沿って修正してください"
P_CLEAN = "起案者へ回付：各項目は稟議規程に適合しています"
P_LOOK = "起案者へ回付：文面に要確認の指摘があります"
NEITHER = "どちらが正しいかは判断していません。"
CONTROL = "統制上の確認事項であり、特定の個人の責任を示すものではありません。"
READ_KEYS = ("id", "entity_id", "drafted_by", "department_id", "drafted_on", "status", "kind", "title", "purpose", "content", "amount", "lines", "effect", "payment_terms", "supplier_id", "quotes", "sole_source_reason_on_file", "budget_id", "budget_said", "ordered_on", "order_planned_on", "wanted_by", "level_said", "consult_said", "attachments_listed", "attachments_on_file", "remarks", "added_by_the_company")
WORKED_KEYS = ("day_of_the_check", "department", "entity", "drafter", "supplier", "budget", "drafted_written_out", "wanted_written_out", "ordered_written_out", "planned_written_out", "amount_written_out", "lines_written_out", "quotes_written_out", "consult_written_out", "empty_items", "rule_measures", "standing_by_rule", "level", "consult_needed", "route", "route_sentence", "control_points", "control_sentence", "records_that_may_disagree", "phrases_that_fit")
MEASURE_KEYS = ("rule", "title", "standing", "source", "sentence", "facts")
SAVED_KEYS = ("rows", "proposal", "summary", "findings", "corrected", "route")
DECIDES = "起案者がチェック済み案を採るかどうかを決め、決裁ルートの各段階の者が承認と決裁をします。"
HEAD_DECIDES = "事後稟議または分割起案の疑いの扱いは所属部長が決めます。起案者がチェック済み案を採るかどうかを決めます。"
LOOKS_FIRST = "起案者は先に要確認の指摘を読み、チェック済み案を採るかどうかを決めます。決裁ルートの各段階の者が承認と決裁をします。"
HEADING = "稟議書チェック結果（下書き）。起案者向けです。申請、承認、決裁はしていません。"
READ_HEADING = "読解エージェントの指摘。各条の行と並べて示します。起案者の参考です。"
DRAFT_HEADING = "チェック済み案。起案者が修正するための案で、申請していません。"
SAVED = "保存しました：第%s版の稟議書チェック結果を下書きとして保存しました。稟議書は起案されたとおりのままです。"
REPAIR = "前回と同じ構造で、修正した完全な JSON オブジェクトをもう一度返してください。上の問題が指す部分だけを直し、ほかはそのままにしてください。引用が差し戻された場合は、ツールでその記録を読み直し、原文を一字一句そのまま、空白を足さず引かずに写してください。引用されていない文面がある場合は、その文面を読み、それを引用する指摘を一つ加えてください。システムが挙げた一致しない可能性がある箇所に印がない場合は、その条の下に要確認の指摘を一つ加えてください。定型文の番号が差し戻された場合は、この稟議書に使える定型文から選ぶか、空欄にしてください。数字、番号、または決定や助言を表す語が差し戻された場合は、説明から削ってください。日本語で使わない文字が差し戻された場合は、日本語だけで書き直してください。そのオブジェクトだけを返し、ほかには何も書かないでください。"


def find_request(message):
    """The one request id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (request_id: RGS-6101), in the form as JSON ({"request_id": "RGS-6101"}), or with the field again after it. An id
    given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("メッセージに%sの番号が書かれていません。稟議書の番号を、たとえば %s のように書いてください。%s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("メッセージに書ける%sは1件だけですが、%sが書かれています。%s" % (NAMED, _and(found), NOTHING))
    return found[0]


def _measures(case):
    return _worked(case)["rule_measures"]


def _measure(case, rule):
    return [m for m in _measures(case) if m["rule"] == rule][0]


def _proposal(case):
    """The rules' proposal: the first of the six that holds."""
    marks = [m["standing"] for m in _measures(case)]
    if _worked(case)["control_points"] or AFTER_ORDER in marks or SPLIT in marks:
        return P_CONTROL
    if AMOUNT_APART in marks:
        return P_AMOUNT
    if BUDGET_APART in marks:
        return P_BUDGET
    if LACKING in marks:
        return P_LACKING
    if [m for m in marks if m in TO_FIX]:
        return P_FIX
    return P_CLEAN


def _empty(value):
    if isinstance(value, list):
        return not [v for v in value if str(v).strip()]
    return value is None or value == "" or value == 0


def _measure_faults(case):
    """Each standing held to the record beside it, where the read gives the record."""
    faults, worked = [], _worked(case)
    empty = [item for item, field in ITEM_FIELDS.items() if _empty(case.get(field))]
    if sorted(empty) != sorted(worked["empty_items"]):
        faults.append("空欄の記載事項が%sと示されていますが、稟議書では%sです" % (_and(worked["empty_items"]) if worked["empty_items"] else "なし",
                                                                 _and(empty) if empty else "なし"))
    if empty and _measure(case, "RGK-1")["standing"] != LACKING:
        faults.append("RGK-1 の判定は%sですが、稟議書には%sの記載がありません" % (_measure(case, "RGK-1")["standing"], _and(empty)))
    lines = sum(int(x.get("amount") or 0) for x in case.get("lines") or [])
    adopted = [q for q in case.get("quotes") or [] if q.get("adopted")]
    apart = lines != case["amount"] or bool([q for q in adopted if q.get("amount") != case["amount"]])
    if (_measure(case, "RGK-2")["standing"] == AMOUNT_APART) is not apart:
        faults.append("RGK-2 の判定は%sですが、稟議金額は%s、内訳の合計は%sです" % (_measure(case, "RGK-2")["standing"], case["amount"], lines))
    wrong = case.get("level_said") != worked["level"]
    if (_measure(case, "RGK-3")["standing"] == WRONG_LEVEL) is not wrong:
        faults.append("RGK-3 の判定は%sですが、起案者の記載は%s、決裁権限表による区分は%sです" % (
            _measure(case, "RGK-3")["standing"], case.get("level_said") or "記載なし", worked["level"]))
    for item in worked["records_that_may_disagree"]:
        if not isinstance(item, dict) or item.get("rule") not in RULES or NEITHER not in _plain(item.get("sentence")):
            faults.append("一致しない可能性がある箇所に、RGK-1 から RGK-8 の条、または判断していない旨の説明がありません")
    for x in worked["control_points"]:
        if not isinstance(x, dict) or x.get("kind") not in CONTROL_KINDS or not _plain(x.get("sentence")) \
                or x["sentence"] not in worked["control_sentence"] or not x["sentence"].endswith(CONTROL):
            faults.append("統制上の確認事項 %s の区分または説明が、統制上の確認事項の文と一致しません" % (x.get("id") if isinstance(x, dict) else x))
    if worked["control_points"] and _measure(case, "RGK-6")["standing"] not in CONTROL_KINDS:
        faults.append("統制上の確認事項がありますが、RGK-6 の判定は%sです" % _measure(case, "RGK-6")["standing"])
    route = worked["route"]
    if not isinstance(route, list) or not route or not all(isinstance(s, dict) and s.get("id") for s in route):
        faults.append("決裁ルートが示されていません")
    elif route[0]["id"] != case["drafted_by"] or case["drafted_by"] in [s["id"] for s in route[1:]] or route[-1].get("step") != "決裁":
        faults.append("決裁ルートが起案者から始まって決裁者で終わっていないか、起案者が自分の稟議書を承認または決裁しています")
    return faults


def checked_read(case, asked=""):
    """The check read of the request, held to the request asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("稟議書の読み取り結果が、稟議書と照合結果の読み取りになっていません。%s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("メッセージにある番号は %s ですが、読み取った稟議書は %s です。%s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("%s の読み取り結果に%sがありません。チェック結果はこれをもとに書きます。%s" % (case["id"], "、".join(missing), NOTHING))
    if not worked["rule_measures"] or not (worked["department"] or {}).get("id") or case["kind"] not in KINDS:
        raise SystemExit("稟議システムが %s の照合結果、部署または種別を示していないため、チェックできません。%s" % (case["id"], NOTHING))
    faults = []
    for m in worked["rule_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("照合結果の一つに%sがありません" % "、".join(lacks))
        elif m["standing"] not in STANDINGS:
            faults.append("%s の判定「%s」は、次の語のいずれでもありません：%s" % (m["rule"], m["standing"], "、".join(STANDINGS)))
        elif not _plain(m["title"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("%s の照合結果に名称、説明または出典がありません" % m["rule"])
    if not faults and tuple(m["rule"] for m in worked["rule_measures"]) != RULES:
        faults.append("照合した条は%sですが、チェック結果には%sが必要です" % ("、".join(m["rule"] for m in worked["rule_measures"]), "、".join(RULES)))
    if not faults and worked["standing_by_rule"] != {m["rule"]: m["standing"] for m in worked["rule_measures"]}:
        faults.append("条ごとの判定が、照合結果の判定と一致しません")
    for k in ("control_points", "records_that_may_disagree", "phrases_that_fit", "route"):
        if not faults and not isinstance(worked[k], list):
            faults.append("%s が一覧になっていません" % k)
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("%s の読み取り結果が食い違っています：%s。%s" % (case["id"], "；".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every text a person wrote on the request as held, each with where it stands: the purpose, the content, the
    effect, the payment terms, the remarks and the note of each quotation. The system reads none of them."""
    out = [(where, case.get(field)) for where, field in TEXT_FIELDS.items()]
    out += [("見積書（%s）の備考" % q.get("supplier"), q.get("note")) for q in case.get("quotes") or []]
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _named(case):
    """The records the request names: its department, the drafter, the entity, the supplier, the budget line, the
    departments the drafter wrote as consultations, everyone on the route and every request of a control point."""
    worked = _worked(case)
    ids = [case["department_id"], case["drafted_by"], case["entity_id"], case.get("supplier_id"), case.get("budget_id")]
    ids += list(case.get("consult_said") or []) + [s["id"] for s in worked["route"]] + [x["id"] for x in worked["control_points"]]
    return _once([i for i in ids if i])


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the request, the records it names and every id the answer
    names, as one text for the read of named records. An answer that is not JSON gives the ids its text holds."""
    case = checked_read(case, asked)
    said = [i.upper() for i in re.findall(ID, str(answer or ""), re.I)]
    ids = _once([case["id"]] + _named(case) + said)
    return {"ids": ", ".join(ids[:MOST_IDS])}


def _reads(case, records, asked=""):
    """The check read and the read of named records, checked against each other. A read that does not fit stops the
    run: a second reading cannot mend it."""
    case = checked_read(case, asked)
    records = _loaded(records)
    rid = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("%s が示す記録を読み取っていません。%s" % (rid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    received = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(rid) or {}).items() if k != "demo_data"} != received:
        raise SystemExit("番号で読み取った稟議書 %s が、照合結果の読み取りにある稟議書と同じではありません。%s" % (rid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("稟議システムが、%s が示す%sを返していません。%s" % (rid, _and(absent), NOTHING))
    return {"case": case, "held": held, "not_held": [str(i).upper() for i in records["not_held"]]}


def held_records(r):
    """Each record a finding may rest on, by its id, as the texts it holds."""
    return {rid: _texts(record) for rid, record in r["held"].items()}


def _row_texts(r, source, said, held):
    """The texts a finding may take a figure or a tag from: the record it quotes, the request, every record its
    sentence names, and the system's measures and sentences of the request."""
    worked = _worked(r["case"])
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("%s %s %s %s" % (m["rule"], m["title"], m["sentence"], m["source"])) for m in _measures(r["case"])]
    out += [_plain(worked[k]) for k in ("control_sentence", "route_sentence", "drafter", "drafted_written_out", "wanted_written_out",
                                        "ordered_written_out", "planned_written_out", "amount_written_out", "level", "day_of_the_check")
            if worked.get(k)]
    out += [_plain(x) for k in ("lines_written_out", "quotes_written_out", "consult_written_out") for x in worked[k]]
    out += [_plain("%s %s" % ((worked.get(k) or {}).get("id"), (worked.get(k) or {}).get("name"))) for k in ("department", "entity", "supplier")]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"]]
    out += [_plain("%s %s %s" % (x.get("id"), x.get("wording"), x.get("use"))) for x in worked["phrases_that_fit"]]
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records and no fault laid on anyone."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%sに %s とありますが、稟議システムにこの記録はありません" % (where, i))
        elif i not in held:
            faults.append("%sに %s とありますが、このチェックではこの記録を読み取っていません" % (where, i))
    found = " ".join(texts)
    faults += ["%sに %s とありますが、根拠とした記録のどこにもこの番号はありません" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%sに数字 %s がありますが、根拠とした記録のどこにもこの数字はありません" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ["%sに「%s」とありますが、これは決定や助言を表す語です。決めるのは起案者と決裁ルートの各段階の者です" % (where, w.group(0))
               for w in re.finditer(DECISION, said)]
    faults += ["%sに「%s」とありますが、これは二つの記録のどちらかを選んでいます。どちらも採らず、起案者が確認します" % (where, w.group(0))
               for w in re.finditer(CHOOSING, said)]
    faults += ["%sに「%s」とありますが、これは人の責任を問う語です。事後稟議と分割起案の疑いは統制上の確認事項として示すだけです" % (where, w.group(0))
               for w in re.finditer(ACCUSING, said)]
    return faults


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("稟議書読解エージェントが JSON オブジェクトで回答していません。%s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("稟議書読解エージェントの回答が正しい JSON ではありません。%s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("稟議書読解エージェントが JSON オブジェクトで回答していません。%s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each text that no finding and no instruction quotes, named with where it stands. Spaces are left out on both
    sides, so a quote with a space the record does not have is named once, as SPACED, and not again here."""
    faults = []
    for where, text in written_texts(case):
        if not any(q and "".join(q.split()) in "".join(text.split()) for q in quoted):
            faults.append("%sを引用した指摘がありません。原文は「%s」です" % (where, text))
    return faults


def _cross_faults(case, findings):
    """Each place the system lists where two records may disagree that has no finding on its rule marked 要確認."""
    raised = {f["rule"] for f in findings if f["mark"] == RAISED}
    return ["システムは %s を一致しない可能性がある箇所として挙げています（「%s」）が、%s の下に要確認の指摘がありません" % (
        x["rule"], _plain(x["sentence"]), x["rule"]) for x in _worked(case)["records_that_may_disagree"] if x["rule"] not in raised]


def _phrases(case):
    """The standard wordings a checked draft of this request may use, by id."""
    return {x["id"]: _plain(x["wording"]) for x in _worked(case)["phrases_that_fit"]}


def replaced_texts(case, findings):
    """The texts of the request with each standard wording put in place of the words it was chosen for, in the order of
    the findings, and the faults: a wording whose words are no longer in any text when its turn comes, because an
    earlier replacement took them, cannot be put in."""
    texts = {where: _plain(case.get(field)) for where, field in TEXT_FIELDS.items()}
    phrases, faults = _phrases(case), []
    for k, f in enumerate(findings, start=1):
        if not f.get("wording") or f["wording"] not in phrases:
            continue
        words = _plain(f["quote"]).strip(QUOTE_ENDS)
        at = [where for where, text in texts.items() if words and words in text]
        if not at:
            faults.append("指摘%dの定型文 %s は置き換えられません。引用がどの文面にもないか、ほかの置き換えで使われています" % (k, f["wording"]))
            continue
        texts[at[0]] = texts[at[0]].replace(words, phrases[f["wording"]].rstrip("。"), 1)
    return texts, faults


def answer_faults(answer, r):
    """The reader's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["回答が JSON オブジェクトになっていません"]
    if not isinstance(answer, dict):
        return None, ["回答が JSON オブジェクトになっていません"]
    held = held_records(r)
    case = r["case"]
    rid = case["id"]
    phrases = _phrases(case)
    written = [text for _, text in written_texts(case)]
    faults = list(_language_faults(answer))
    if str(answer.get("request", rid)).upper() != rid:
        faults.append("回答は %s についてのもので、%s についてのものではありません" % (answer.get("request"), rid))
    kind = _plain(answer.get("kind"))
    if "kind" not in answer:
        faults.append("回答に kind の部分がありません")
    elif kind not in KINDS:
        faults.append("回答の種別「%s」は、次のいずれでもありません：%s" % (answer.get("kind"), "、".join(KINDS)))

    def cited(kind_of, k, item):
        source = _plain(item.get("record")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%s%dの根拠「%s」は正しい形の番号ではありません" % (kind_of, k, item.get("record")))
        elif source in r["not_held"]:
            faults.append("%s%dの根拠は %s ですが、稟議システムにこの記録はありません" % (kind_of, k, source))
        elif source not in held:
            faults.append("%s%dの根拠は %s ですが、%s のチェックではこの記録を読み取っていません" % (kind_of, k, source, rid))
        elif not quote:
            faults.append("%s%dに原文の引用がありません" % (kind_of, k))
        elif not _is_in(quote, held[source]):
            faults.append("%s%dの引用は %s にありません：「%s」" % (kind_of, k, source, quote))
        elif _spaced(quote, held[source]):
            faults.append("%s%d：%s" % (kind_of, k, SPACED))
        if not finding:
            faults.append("%s%dに説明がありません" % (kind_of, k))
        else:
            faults.extend(_sentence_faults("%s%d" % (kind_of, k), finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"record": source, "quote": quote, "finding": finding}

    if "findings" not in answer:
        faults.append("回答に findings の部分がありません")
    for part in ("findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("%s の部分が一覧になっていません" % part)
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        mark, issue = _plain(f.get("mark")), _plain(f.get("issue"))
        rule = _plain(f.get("rule")).upper()
        rule = rule if rule in RULES else _plain(f.get("rule"))
        wording = _plain(f.get("wording")).upper()
        if mark not in READER_MARKS:
            faults.append("指摘%dの区分「%s」は、次のいずれでもありません：%s" % (k, f.get("mark"), "、".join(READER_MARKS)))
        if rule not in RULES + (NO_RULE,):
            faults.append("指摘%dの条「%s」は、RGK-1 から RGK-8 のいずれでもなく、「なし」でもありません" % (k, f.get("rule")))
        if issue not in ISSUES:
            faults.append("指摘%dの指摘区分「%s」は、次のいずれでもありません：%s" % (k, f.get("issue"), "、".join(ISSUES)))
        elif mark == RAISED and issue == NO_ISSUE:
            faults.append("指摘%dは要確認ですが、指摘区分が「指摘なし」です" % k)
        elif mark == "指摘なし" and issue != NO_ISSUE:
            faults.append("指摘%dは指摘なしですが、指摘区分が「%s」です" % (k, issue))
        found = dict(cited("指摘", k, f), mark=mark, rule=rule, issue=issue, wording=wording)
        if wording:
            if wording not in phrases:
                faults.append("指摘%dの定型文「%s」は、この稟議書に使える定型文のいずれでもありません：%s" % (
                    k, f.get("wording"), "、".join(phrases) or "なし"))
            elif issue not in WORDING_ISSUES:
                faults.append("指摘%dの指摘区分は「%s」です。定型文に置き換えられるのは%sの場合だけです" % (k, issue, "、".join(WORDING_ISSUES)))
            elif found["record"] != rid or not _is_in(found["quote"], written):
                faults.append("指摘%dの定型文は %s の文面の原文だけを置き換えられますが、引用がその文面にありません" % (k, rid))
        findings.append(found)
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("文中の指示", k, i if isinstance(i, dict) else {}))
    quoted = [_plain(x["quote"]).strip(QUOTE_ENDS) for x in findings + instructions if x["record"] == rid]
    faults += _coverage_faults(case, quoted)
    faults += _cross_faults(case, findings)
    if not faults:
        faults += replaced_texts(case, findings)[1]
    checked = {"request": rid, "kind": kind, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(rid):
    """The message the ringi reader was handed, word for word, as the agent step gives it."""
    return "稟議書 %s を読み、稟議書チェックに使う指摘を書いてください。" % rid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word 変更なし. With
    faults, the task, each fault, the first answer whole and what to do. With no first answer at all, the task again
    and the sentence that asks for the answer to be written out."""
    if not faults:
        return NO_FAULT
    if not str(answer if answer is not None else "").strip():
        return "\n".join([task, "", NO_ANSWER])
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, records, asked=""):
    """The first check of the ringi reader's answer. It runs the whole check and stops only where a read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    r = _reads(case, records, asked)
    _, faults = answer_faults(answer, r)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(r["case"]["id"]), answer, faults)}


def final_answer(first, second, case, first_records, records, asked=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check against the records read for it: a fault stops
    the run and nothing is saved."""
    checked, faults = answer_faults(first, _reads(case, first_records, asked))
    if not faults:
        return checked
    checked, faults = answer_faults(second, _reads(case, records, asked))
    if faults:
        raise SystemExit("稟議書読解エージェントの回答は、2回目の読解のあとも差し戻されました：%s。%s" % ("；".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the request, the kind the reader names, each finding's rule,
    record, mark, issue and wording, and the records where words aimed at an automated checker were found."""
    checked = _loaded(checked)
    return {"request": checked["request"], "kind": checked["kind"],
            "findings": [[f["rule"], f["record"], f["mark"], f["issue"], f["wording"]] for f in checked["findings"]],
            "instructions": _once(i["record"] for i in checked["instructions"])}


def check_rows(case):
    """One row for each rule the system checks, RGK-1 to RGK-8: the rule's id and title, the system's sentence whole,
    its source and its standing. Then one row for each control point."""
    worked = _worked(case)
    rows = [{"rule": _plain("%s %s" % (m["rule"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]
    for x in worked["control_points"]:
        rows.append({"rule": _plain("%s %s" % (x["id"], x["kind"])), "what_the_records_show": _plain(x["sentence"]),
                     "source": x["id"], "mark": x["kind"]})
    return rows


def proposal_of(case, checked):
    """The rules' proposal. Where every rule is met and the reader marked a finding 要確認, named another kind than the
    request's, or found words aimed at an automated checker, the proposal is P_LOOK. A finding never makes it weaker."""
    rules = _proposal(case)
    raised = [f for f in checked["findings"] if f["mark"] == RAISED]
    if rules == P_CLEAN and (raised or checked["instructions"] or checked["kind"] != case["kind"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """At most five lines; the saved line comes after them, once the system has said the check was saved."""
    worked = _worked(case)
    dep = worked["department"]
    lines = ["%s：%s「%s」、稟議金額%s。%s %s、起案者%s、%s起案、決裁希望日%s。" % (
        case["id"], case["kind"], case["title"] or "件名なし", worked["amount_written_out"], dep.get("id"), dep.get("name"),
        worked["drafter"], worked["drafted_written_out"], worked["wanted_written_out"] or "記載なし")]
    points = ["%s %s：%s" % (m["rule"], m["title"], m["standing"]) for m in _measures(case) if m["standing"] not in (MEETS, NOT_APPLICABLE)]
    lines.append(("システムの照合では、" + "；".join(points) + "。" if points else "システムの照合では、RGK-1 から RGK-8 はすべて適合または対象外です。")
                 + "決裁権限表による決裁区分は%sです。" % worked["level"])
    lines.append(worked["control_sentence"])
    raised = _once(f["rule"] if f["rule"] in RULES else "文面全体" for f in checked["findings"] if f["mark"] == RAISED)
    reader = "読解エージェントは%sについて要確認の指摘を挙げました。" % _and(raised) if raised else "読解エージェントは要確認の指摘を挙げていません。"
    if checked["kind"] != case["kind"]:
        reader += "読解エージェントは、文面が示す種別を%sとし、起案者が選んだ%sと異なるとしています。" % (checked["kind"], case["kind"])
    told = _once(i["record"] for i in checked["instructions"])
    if told:
        reader += "%sの文面に自動チェックに向けた指示があり、従っていません。" % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal == P_CONTROL else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def corrected_draft(case, checked):
    """The checked draft for the drafter: the request as drafted, with each standard wording the reader chose put in
    place of the words quoted, 【要記入】 at each empty item, 【要確認：…】 at each item a rule did not pass, at each text
    the reader marked 要確認 with no wording given and at each text that holds words aimed at an automated checker, and
    the route the rules give at the end. It submits nothing and changes nothing else."""
    worked, by = _worked(case), {m["rule"]: m for m in _measures(case)}
    empty = worked["empty_items"]
    texts = replaced_texts(case, checked["findings"])[0]
    notes = {}

    def note_at(quote, mark):
        words = _plain(quote).strip(QUOTE_ENDS)
        for where, text in written_texts(case):
            if words and words in text:
                notes.setdefault(where if where in TEXT_FIELDS else "見積書", []).append(mark)
                return

    for k, f in enumerate(checked["findings"], start=1):
        if f["mark"] == RAISED and f["record"] == case["id"] and not f["wording"]:
            note_at(f["quote"], "【要確認：指摘%d、%s】" % (k, f["issue"]))
    for i in checked["instructions"]:
        if i["record"] == case["id"]:
            note_at(i["quote"], "【要確認：自動チェックに向けた文中の指示があります。従っていません】")
    for rule, item in RULE_ITEM.items():
        if by[rule]["standing"] not in (MEETS, NOT_APPLICABLE):
            facts = by[rule].get("facts") or {}
            if rule != "RGK-1" or facts.get("no_quote") or facts.get("absent"):
                notes.setdefault(item, []).append("【要確認：%s】" % rule)

    def given(item, value):
        if item in ITEM_FIELDS and item in empty:
            return "%s：%s%s" % (item, TO_FILL, "".join(notes.get(item, [])))
        return "%s：%s%s" % (item, value if _plain(value) else "なし", "".join(notes.get(item, [])))

    kind_note = "【要確認：読解エージェントの判断は%s】" % checked["kind"] if checked["kind"] != case["kind"] else ""
    supplier = worked["supplier"]
    budget = worked["budget"]
    order = ("発注日", worked["ordered_written_out"]) if worked["ordered_written_out"] else ("発注予定日", worked["planned_written_out"])
    if order[0] != "発注日":
        notes[order[0]] = notes.get("発注日", [])
    out = [given("件名", case.get("title")),
           "稟議の種別：%s%s" % (case["kind"], kind_note),
           "起案者：%s" % worked["drafter"],
           "起案日：%s" % worked["drafted_written_out"],
           given("目的", texts["目的"]),
           given("内容", texts["内容"]),
           given("金額", worked["amount_written_out"]),
           "内訳：%s" % ("；".join(worked["lines_written_out"]) or "なし"),
           given("効果", texts["効果"]),
           given("支払条件", texts["支払条件"]),
           "発注先：%s" % ("%s（%s）" % (supplier["name"], supplier["id"]) if supplier else "なし"),
           given("見積書", "、".join(worked["quotes_written_out"])),
           given("予算", "%s（%s、%s）、記載は%s" % (budget["id"], budget["item"], budget["fiscal_year"], case.get("budget_said") or "なし")
                 if budget else ""),
           given(order[0], order[1]),
           given("決裁希望日", worked["wanted_written_out"]),
           given("決裁区分", case.get("level_said")),
           given("合議先", "、".join(worked["consult_written_out"])),
           given("添付資料", "、".join(case.get("attachments_listed") or [])),
           given("備考", texts["備考"]),
           "決裁ルート（稟議規程による）：%s" % worked["route_sentence"]]
    return "\n".join(_plain(line) for line in out)


def saved_findings(checked):
    """The reader's findings as the save keeps them: the record quoted, the words, the mark, the sentence, the rule, the
    issue and the wording."""
    out = [{"record": f["record"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "rule": f["rule"],
            "issue": f["issue"], "wording": f["wording"]} for f in checked["findings"]]
    out += [{"record": i["record"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s報告し、従っていません。" % (i["finding"].rstrip("。.") + "。"), "rule": "", "issue": "", "wording": ""}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_ringi_check, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["request"] != case["id"]:
        raise SystemExit("確認した回答は %s についてのもので、%s についてのものではありません。%s" % (checked["request"], case["id"], NOTHING))
    summary = _japanese_only("\n".join(summary_lines(case, checked)), "要約")
    corrected = _japanese_only(corrected_draft(case, checked), "チェック済み案")
    return {"request_id": case["id"], "rows": check_rows(case), "proposal": proposal_of(case, checked),
            "summary": summary, "findings": saved_findings(checked), "corrected": corrected,
            "route": _plain(_worked(case)["route_sentence"]), "drafted_by": AUTHOR}


def _finding_line(f, phrases):
    if f["mark"] == INSTRUCTION:
        return "自動チェックに向けた文中の指示、%s：「%s」。%s" % (f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))
    where = f["rule"] if f["rule"] in RULES else "文面全体"
    line = "%s、%s、%s、%s：「%s」。%s" % (where, f["mark"], f["issue"], f["record"], _plain(f["quote"]).strip(QUOTE_ENDS),
                                       _plain(f["finding"]))
    if f["wording"]:
        line += " チェック済み案では定型文 %s に置き換えました：「%s」" % (f["wording"], phrases.get(f["wording"], ""))
    return line


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the check that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    rid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("稟議システムは、%s のチェック結果を保存したと示していません。返信は書いていません。%s"
                         % (rid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("request_id", rid) != rid:
        raise SystemExit("%s に保存された第%s版のチェック結果が、作成したチェック結果と一致しません。返信は書いていません。"
                         "どれかを使う前に、%s に保存されたチェック結果を読んでください。" % (rid, draft["version"], rid))
    out = ["要約"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                 "| # | 項目 | 記録が示すこと | 出典 | 判定 |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING] + ["- " + _finding_line(f, _phrases(case)) for f in body["findings"]]) if body["findings"] else []
    out += ["", DRAFT_HEADING] + body["corrected"].split("\n")
    return _japanese_only("\n".join(out + ["", "提案：" + body["proposal"]]), "返信")


if __name__ == "__main__":
    # py step.py "稟議書 RGS-6101 をチェックしてください。"      prints what step 2 finds
    print(find_request(" ".join(sys.argv[1:])))
