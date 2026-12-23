"""Inquiry Ticket Handling (問い合わせ対応・チケット), the code steps of the workflow. Plain Python, standard library only.

The company's service system measures a customer's enquiry ticket (問い合わせチケット) against the company's after-sales
rules (アフターサービス規程) ASK-1 to ASK-8, topic by topic, from the facts the staff registered: the line's delivery date
against its warranty, the days since delivery against the return window where a return or a refund was registered, who
bears the shipping, a visit against the arranging time of the customer's maintenance class, a sum asked for against the
ceiling, the earlier tickets of the same customer on the same line and whether the ticket goes to the support
supervisor, and the first answer against its deadline. It lists the places where two records may disagree that it finds from
those facts alone (records_that_may_disagree): a ticket whose order belongs to another customer. Those measures
decide the rows and the proposal. What the system cannot measure is what the words say: the customer's message,
paragraph by paragraph, and the notes of the staff. The reader (問い合わせ読解エージェント), a published model agent with
the plain reads of the service system, reads the ticket and answers with one JSON object: what the customer actually
asks for, picked from the system's list, with the words it rests on and a mark (要確認, 指摘なし); findings on the other
words, each with the rule topic it bears on and the sign the rules name where there is one (誤使用の事情, 事故,
社外への申し出); and any words aimed at an automated reader (文中の指示). These functions are the controls around it: they
read the records the answer names, hold the answer to them, check that there is a pick, that a pick the staff did not
register, a sign and every place the system lists are marked 要確認, that every paragraph and note was quoted, write the
rows out of the system's measures, keep the rules' proposal (a finding can only make it stricter), build a reply to the
customer in polite Japanese that says only what the rules give, and write the reply of the run.

The unit a reader quotes is a paragraph: the system holds a customer's message with its paragraphs parted by a blank
line, and a mail's greeting and closing stand inside a paragraph, not alone. Each paragraph and each note must be quoted
by a pick, a finding or a reported instruction.

find_ticket(message)                                  the one ticket the message names, such as TOI-7101
checked_read(case, asked)                             holds the review read to the ticket asked for and to itself
written_texts(case)                                   every text a person wrote on the ticket, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_ticket_review
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_ticket_review returns, records what read_service_records returns for the ids answer_ids gives, and
saved what save_ticket_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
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


PATTERN = r"(?i)(?<![A-Za-z0-9])TOI-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:TOI|JCU|ASK|KKD|SHN|MNP|MNE|MNG|MND)-\d+(?![0-9])"
DECISION = r"承諾(?:します|いたします|しました)|承認(?:します|いたします|しました)|(?:無償|無料)で(?:修理|交換)(?:します|いたします)|(?:返品|返金|交換|補償)(?:に応じます|いたします|します)|お支払い(?:します|いたします)|お断り(?:します|いたします)|(?:修理|交換|返品|返金|補償|上申|回付|拒否|却下|完了)(?:すべき|するべき|が妥当|を推奨|をお勧め)|推奨します|お勧めします|妥当です|問題(?:は)?ありません|(?:す|する)べきです"
CHOOSING = r"(?:問い合わせ|受注|お客様|メモ|登録)(?:の記録|の記載|の説明|の内容|の言い分)?(?:が|のほうが|の方が)(?:正しい|誤り|間違い|間違って|正確|事実)(?!か|どうか)|(?:を|が)正(?:しい)?とする|に従って訂正"
ACCUSING = r"お客様(?:が|の)(?:故意|わざと|意図的)|誤使用(?:です|である|に当たります|によるもの)(?!か)|虚偽|嘘|言いがかり|不当な要求|詐欺|クレーマー"
NAMED = "問い合わせ"
EXAMPLE = "TOI-7101"
AUTHOR = "問い合わせ対応・チケット（読解エージェント）"
TOPICS = ("ASK-1", "ASK-3", "ASK-4", "ASK-5", "ASK-6", "ASK-7", "ASK-8")
RULE_IDS = ("ASK-1", "ASK-2", "ASK-3", "ASK-4", "ASK-5", "ASK-6", "ASK-7", "ASK-8")
UNMEASURED = "照合できません"
IN_WARRANTY = "保証期間内"
OUT_WARRANTY = "保証期間外"
NOT_COVERED = "保証対象外"
NO_RETURN_ASKED = "返品の申し出なし"
IN_RETURN = "返品期限内"
OUT_RETURN = "返品期限超過"
NO_RETURN = "返品対象外"
COMPANY_PAYS = "当社負担"
CUSTOMER_PAYS = "お客様負担"
NO_VISIT = "訪問依頼なし"
ON_TIME = "期限内"
LATE = "期限超過"
NO_SUM = "補償の申し出なし"
UNDER = "上限内"
OVER = "上限超過"
TO_HEAD = "上申が必要"
NOT_TO_HEAD = "上申は不要"
STANDINGS = {"ASK-1": ("保証期間内", "保証期間外", "保証対象外", "照合できません"), "ASK-3": ("返品の申し出なし", "返品期限内", "返品期限超過", "返品対象外", "照合できません"), "ASK-4": ("当社負担", "お客様負担", "照合できません"), "ASK-5": ("訪問依頼なし", "期限内", "期限超過"), "ASK-6": ("補償の申し出なし", "上限内", "上限超過", "照合できません"), "ASK-7": ("上申が必要", "上申は不要"), "ASK-8": ("期限内", "期限超過")}
INSIDE = ("保証期間内", "返品の申し出なし", "返品期限内", "当社負担", "訪問依頼なし", "期限内", "補償の申し出なし", "上限内", "上申は不要")
RETURN_ASKS = ("返品", "返金")
REPAIR = "修理"
RETURN = "返品"
COMPLAINT = "苦情"
QUESTION = "問い合わせ"
HEAD_COUNT = 3
NO_SIGN = "なし"
NO_TOPIC = "なし"
MISUSE = "誤使用の事情"
HEAD_SIGNS = ("事故", "社外への申し出")
SIGN_TOPIC = {"誤使用の事情": "ASK-2", "事故": "ASK-7", "社外への申し出": "ASK-7"}
P_HEAD = "サポート課長へ上申：アフターサービス規程によりサポート課長の対応が必要です"
P_HEAD_WORDS = "サポート課長へ上申：文面にサポート課長の対応が必要な事情があります"
P_LATE = "サポート担当へ回付：回答または訪問手配の期限を過ぎています。先に対応してください"
P_CHECK = "サポート担当へ回付：受注の登録がないか、記録と一致しません。先にお客様に確認してください"
P_OUTSIDE = "サポート担当へ回付：保証期間または返品期限を過ぎています。規程に沿って回答してください"
P_WITHIN = "サポート担当へ回付：アフターサービス規程の範囲内です。規程に沿って対応してください"
P_LOOK = "サポート担当へ回付：文面に要確認の指摘があります"
READ_KEYS = ("id", "customer_id", "account_id", "channel", "received_at", "order_id", "order_line", "registered_asks", "visit_requested", "amount_asked", "first_answer_at", "visit_arranged_at", "status", "handled_by", "message", "notes", "added_by_the_company")
WORKED_KEYS = ("day_of_the_review", "customer", "account", "seller", "handled_by", "received_written_out", "line", "asks", "signs", "topic_measures", "standing_by_topic", "earlier_tickets", "records_that_may_disagree", "rule_text")
MEASURE_KEYS = ("topic", "title", "standing", "sentence", "source", "facts")
SAVED_KEYS = ("rows", "proposal", "summary", "findings", "reply_draft")
PARAGRAPH = r"\n\s*\n"
DEPARTMENT = "カスタマーサポート部"
CONTROL = "統制上の確認事項であり、特定の個人の責任を示すものではありません。"
DECIDES = "この問い合わせへの対応と、お客様に返信するかどうか、いつ返信するかは、サポート担当が決めます。"
HEAD_DECIDES = "この問い合わせへの対応はサポート課長が決め、サポート担当が課長の決定に沿ってお客様に返信します。"
LOOKS_FIRST = "サポート担当は、まず文面の要確認の指摘を確かめてから、この問い合わせへの対応と、お客様に返信するかどうかを決めます。"
HEADING = "対応メモ（下書き）。サポート担当向けです。お客様には返信しておらず、どの申し出も承諾していません。"
READ_HEADING = "読解エージェントがお客様の文面と担当者のメモから読み取った、申し出の判定と指摘です。各条と並べて示します。サポート担当の参考です。"
REPLY_HEADING = "お客様への返信案です。送信していません。サポート担当が修正し、送るかどうかを決めます。"
SAVED = "保存しました：第%s版の対応メモを下書きとして保存しました。問い合わせはそのままで、返信は送信していません。"
REPAIR_ASKED = "前と同じ形の JSON オブジェクトを、問題を直したうえで全体をもう一度返してください。上の問題が指す部分だけを直し、ほかはそのままにしてください。引用が差し戻された場合は、ツールでその記録を読み直し、原文を一字一句そのまま写してください。引用されていない文がある場合は、その文を読み、それを引用する指摘を一つ加えてください。申し出の判定がない場合は、判定を加えてください。登録と異なる申し出、規程が挙げる事情、システムが示す不一致の可能性がある箇所が要確認になっていない場合は、要確認にしてください。数字、番号、または決定、推奨、取捨、非難を表す言葉が差し戻された場合は、説明から削ってください。オブジェクトだけを返し、ほかには何も書かないでください。"


def find_ticket(message):
    """The one ticket id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (ticket_id: TOI-7101), in the form as JSON ({"ticket_id": "TOI-7101"}), or with the field again after it. An id
    given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("メッセージに%sの番号が書かれていません。%s のように問い合わせの番号を書いてください。%s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("一度に扱える%sは1件です。メッセージには%sが書かれています。%s" % (NAMED, _and(found), NOTHING))
    return found[0]


def _measures(case):
    return _worked(case)["topic_measures"]


def _measure(case, topic):
    return next(m for m in _measures(case) if m["topic"] == topic)


def _asks(case):
    """The kinds of request the staff registered on the ticket."""
    return list(case.get("registered_asks") or [])


def _proposal(case):
    """The rules' proposal: the first of the five that holds."""
    s = _worked(case)["standing_by_topic"]
    if s["ASK-7"] == TO_HEAD:
        return P_HEAD
    if s["ASK-5"] == LATE or s["ASK-8"] == LATE:
        return P_LATE
    if s["ASK-1"] == UNMEASURED or _worked(case)["records_that_may_disagree"]:
        return P_CHECK
    if (REPAIR in _asks(case) and s["ASK-1"] in (OUT_WARRANTY, NOT_COVERED)) or s["ASK-3"] in (OUT_RETURN, NO_RETURN):
        return P_OUTSIDE
    return P_WITHIN


def _measure_faults(case):
    """Each topic's mark held to the registered facts beside it, where the read gives them."""
    faults, worked = [], _worked(case)
    s, line, asks = worked["standing_by_topic"], worked["line"], _asks(case)
    if (s["ASK-1"] == UNMEASURED) is not (line is None):
        faults.append("保証期間の照合結果が%sですが、照合できる受注明細が%s" % (s["ASK-1"], "ありません" if line is None else "あります"))
    if RETURN in asks and REPAIR not in asks:
        want = CUSTOMER_PAYS
    else:
        want = {IN_WARRANTY: COMPANY_PAYS, UNMEASURED: UNMEASURED}.get(s["ASK-1"], CUSTOMER_PAYS)
    if s["ASK-4"] != want:
        faults.append("送料の負担の照合結果が%sですが、保証期間の照合結果は%sです" % (s["ASK-4"], s["ASK-1"]))
    if line is not None and (s["ASK-3"] == NO_RETURN_ASKED) is bool([a for a in asks if a in RETURN_ASKS]):
        faults.append("返品期限の照合結果が%sですが、登録された申し出の種類は%sです" % (s["ASK-3"], _and(asks) if asks else "なし"))
    if (s["ASK-5"] == NO_VISIT) is bool(case["visit_requested"]):
        faults.append("訪問の手配期限の照合結果が%sですが、訪問の依頼は%s" % (s["ASK-5"], "登録されています" if case["visit_requested"] else "登録されていません"))
    if (s["ASK-6"] == NO_SUM) is not (case["amount_asked"] is None):
        faults.append("補償の上限の照合結果が%sですが、申し出の額は%s" % (s["ASK-6"], "登録されていません" if case["amount_asked"] is None else "登録されています"))
    earlier = worked["earlier_tickets"]
    if not isinstance(earlier, list) or [x for x in earlier if not isinstance(x, dict) or x.get("ticket") in (None, case["id"])]:
        faults.append("先行の問い合わせが一覧でないか、この問い合わせ自身を含んでいます")
        earlier = []
    should = len(earlier) + 1 >= HEAD_COUNT or s["ASK-6"] == OVER
    if (s["ASK-7"] == TO_HEAD) is not should:
        faults.append("上申の照合結果が%sですが、先行の問い合わせは%d件、補償の上限の照合結果は%sです" % (s["ASK-7"], len(earlier), s["ASK-6"]))
    apart = line is not None and line.get("order_customer") != case["customer_id"]
    if bool(worked["records_that_may_disagree"]) is not apart:
        faults.append("不一致の可能性がある箇所が、問い合わせのお客様と受注のお客様が同じかどうかと合っていません")
    for x in worked["records_that_may_disagree"]:
        if not isinstance(x, dict) or not _plain(x.get("sentence")) or not isinstance(x.get("records"), list):
            faults.append("不一致の可能性がある箇所に、説明または記録がありません")
    told = [x.get("topic") for x in worked["rule_text"] if isinstance(x, dict)]
    if told != [m["topic"] for m in _measures(case) if m["standing"] not in INSIDE]:
        faults.append("規程の本文が、規程の範囲内でない条の本文になっていません")
    return faults


def checked_read(case, asked=""):
    """The review read of the ticket, held to the ticket asked for and to the parts the handling note is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("問い合わせの読み取り結果が、対応用の読み取りになっていません。%s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("メッセージが示すのは %s ですが、読み取った問い合わせは %s です。%s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("%s の読み取り結果に、対応メモのもとになる%sがありません。%s" % (case["id"], "、".join(missing), NOTHING))
    if not worked["topic_measures"] or not worked["asks"] or not worked["signs"]:
        raise SystemExit("アフターサービスシステムが %s の照合結果、申し出の種類の一覧、または規程が挙げる事情の一覧を示していないため、対応できません。%s" % (case["id"], NOTHING))
    faults = []
    for m in worked["topic_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("照合の一つに%sがありません" % "、".join(lacks))
        elif m["topic"] not in STANDINGS or m["standing"] not in STANDINGS[m["topic"]]:
            faults.append("%sの照合結果「%s」は、その条の語句ではありません" % (m["topic"], m["standing"]))
        elif not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("%sの照合に説明または出典がありません" % m["topic"])
    if not faults and [m["topic"] for m in worked["topic_measures"]] != list(TOPICS):
        faults.append("照合した条が%sですが、%sであるはずです" % ("、".join(str(m["topic"]) for m in worked["topic_measures"]), "、".join(TOPICS)))
    if not faults and worked["standing_by_topic"] != {m["topic"]: m["standing"] for m in worked["topic_measures"]}:
        faults.append("条ごとの照合結果が、各照合の結果と合っていません")
    for k in ("records_that_may_disagree", "earlier_tickets", "rule_text"):
        if not faults and not isinstance(worked[k], list):
            faults.append("%s が一覧ではありません" % k)
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("%s の読み取り結果が食い違っています：%s。%s" % (case["id"], "。".join(faults), NOTHING))
    return case


def _paragraphs(text):
    """A message's paragraphs, as the system holds them: parted by a blank line."""
    return [p for p in re.split(PARAGRAPH, str(text or "")) if _plain(p)]


def written_texts(case):
    """Every text a person wrote on the ticket as held, each with where it stands: each paragraph of the customer's
    message and each note of the staff. The system reads none of them."""
    out = [("お客様の文面の第%d段落" % k, text) for k, text in enumerate(_paragraphs(case.get("message")), start=1)]
    for k, note in enumerate(case.get("notes") or [], start=1):
        out.append(("担当者のメモの%d件目（%s）" % (k, _jp_day(note.get("dated"))), note.get("says")))
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _named(case):
    """The records the ticket names: the customer, its account, the order, the staff member handling it and the
    earlier tickets of the same customer on the same line."""
    ids = [case["customer_id"], case["account_id"]] + ([case["order_id"]] if case.get("order_id") else [])
    return _once(ids + [case["handled_by"]] + [x["ticket"] for x in _worked(case)["earlier_tickets"]])


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the ticket, the records it names and every id the answer
    names, as one text for the read of named records. An answer that is not JSON gives the ids its text holds."""
    case = checked_read(case, asked)
    said = [i.upper() for i in re.findall(ID, str(answer or ""), re.I)]
    ids = _once([case["id"]] + _named(case) + said)
    return {"ids": ", ".join(ids[:MOST_IDS])}


def _reads(case, records, asked=""):
    """The review read and the read of named records, checked against each other. A read that does not fit stops the
    run: a second reading cannot mend it."""
    case = checked_read(case, asked)
    records = _loaded(records)
    tid = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("%s が示す記録を読み取っていません。%s" % (tid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    received = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(tid) or {}).items() if k != "demo_data"} != received:
        raise SystemExit("番号で読み取った問い合わせ %s が、対応用の読み取りの問い合わせと同じではありません。%s" % (tid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("アフターサービスシステムが、%s が示す%sを返していません。%s" % (tid, _and(absent), NOTHING))
    return {"case": case, "held": held, "not_held": [str(i).upper() for i in records["not_held"]]}


def held_records(r):
    """Each record a finding may rest on, by its id, as the texts it holds. A message is held paragraph by paragraph
    too, so that a quote may be one paragraph's words."""
    out = {}
    for rid, record in r["held"].items():
        texts = _texts(record)
        if isinstance(record, dict) and isinstance(record.get("message"), str):
            texts += [_plain(p) for p in _paragraphs(record["message"])]
        out[rid] = texts
    return out


def _row_texts(r, source, said, held):
    """The texts a finding may take a figure or a tag from: the record it quotes, the ticket, every record its sentence
    names, and the system's measures and sentences of the ticket."""
    worked = _worked(r["case"])
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("%s %s %s %s %s" % (m["topic"], m["title"], m["sentence"], m["source"], json.dumps(m["facts"]))) for m in _measures(r["case"])]
    out += [_plain(worked[k]) for k in ("handled_by", "received_written_out", "day_of_the_review") if worked.get(k)]
    out += [_plain(json.dumps(worked.get(k), ensure_ascii=False)) for k in ("customer", "account", "seller", "line")]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"]]
    out += [_plain(json.dumps(x, ensure_ascii=False)) for x in worked["earlier_tickets"]]
    out += [_plain("%s %s" % (x.get("topic"), x.get("says"))) for x in worked["rule_text"]]
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records and no fault laid on anyone."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%sが %s に触れていますが、アフターサービスシステムにこの記録はありません" % (where, i))
        elif i not in held:
            faults.append("%sが %s に触れていますが、この実行ではこの記録を読み取っていません" % (where, i))
    found = " ".join(texts)
    faults += ["%sが %s に触れていますが、よりどころの記録のどこにもこの番号はありません" % (where, t) for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%sに数字 %s がありますが、よりどころの記録のどこにもこの数字はありません" % (where, f) for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ["%sに「%s」とありますが、これは決定または推奨を表す言葉です。決めるのはサポート担当です" % (where, w.group(0)) for w in re.finditer(DECISION, said)]
    faults += ["%sに「%s」とありますが、これは二つの記録のどちらかを採る言葉です。どちらも採らず、サポート担当が確かめます" % (where, w.group(0)) for w in re.finditer(CHOOSING, said)]
    faults += ["%sに「%s」とありますが、これはお客様を責めるか、点検の前に誤使用と決める言葉です。誤使用かどうかはサービスエンジニアが点検により判断します" % (where, w.group(0)) for w in re.finditer(ACCUSING, said)]
    return faults


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("問い合わせ読解エージェントが JSON オブジェクトで回答していません。%s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("問い合わせ読解エージェントの回答は、正しい JSON ではありません。%s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("問い合わせ読解エージェントが JSON オブジェクトで回答していません。%s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each text a person wrote that no pick, no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        if not any(q and q in text for q in quoted):
            faults.append("%sを引用する指摘がありません。原文：「%s」" % (where, text))
    return faults


def _pick_faults(case, picks, findings):
    """No pick or one ask picked twice, a pick the staff did not register not marked 要確認, a sign not marked 要確認
    or under another topic than the rules give it, and each place the system lists where two records may disagree with
    no pick or finding on one of its records marked 要確認."""
    faults = []
    registered = _asks(case)
    if not picks:
        faults.append("申し出の判定がありません。お客様の申し出を少なくとも一つ判定してください")
    for ask in _once(p["ask"] for p in picks):
        count = len([p for p in picks if p["ask"] == ask])
        if count > 1:
            faults.append("申し出「%s」を%d回判定しています。申し出はそれぞれ一度だけ判定してください" % (ask, count))
    for p in picks:
        if p["ask"] in _worked(case)["asks"] and p["ask"] not in registered and p["mark"] != RAISED:
            faults.append("申し出を%sと判定していますが、登録された申し出の種類（%s）にないのに、要確認になっていません" % (p["ask"], _and(registered) if registered else "なし"))
    for k, f in enumerate(findings, start=1):
        if f["sign"] in SIGN_TOPIC:
            if f["mark"] != RAISED:
                faults.append("%d件目の指摘は規程が挙げる事情「%s」を示していますが、要確認になっていません" % (k, f["sign"]))
            if f["topic"] != SIGN_TOPIC[f["sign"]]:
                faults.append("%d件目の指摘は規程が挙げる事情「%s」を示しています。関わる規程は%sで、%sではありません" % (k, f["sign"], SIGN_TOPIC[f["sign"]], f["topic"]))
    raised = {x["source"] for x in picks + findings if x["mark"] == RAISED}
    for x in _worked(case)["records_that_may_disagree"]:
        if not raised & set(x["records"]):
            faults.append("システムが不一致の可能性がある箇所を示しています（「%s」）が、%sに基づく判定または指摘で要確認のものがありません" % (_plain(x["sentence"]), _and(x["records"])))
    return faults


def answer_faults(answer, r):
    """The reader's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["回答が JSON オブジェクトではありません"]
    if not isinstance(answer, dict):
        return None, ["回答が JSON オブジェクトではありません"]
    held = held_records(r)
    case = r["case"]
    tid = case["id"]
    asks = list(_worked(case)["asks"])
    signs = list(_worked(case)["signs"])
    faults = _language_faults(answer)
    if str(answer.get("ticket", tid)).upper() != tid:
        faults.append("回答は %s についてのもので、%s についてのものではありません" % (answer.get("ticket"), tid))

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%d件目の%sのよりどころ「%s」は、正しい形の番号ではありません" % (k, kind, item.get("source")))
        elif source in r["not_held"]:
            faults.append("%d件目の%sは %s に基づいていますが、アフターサービスシステムにこの記録はありません" % (k, kind, source))
        elif source not in held:
            faults.append("%d件目の%sは %s に基づいていますが、%s の対応でこの記録を読み取っていません" % (k, kind, source, tid))
        elif not quote:
            faults.append("%d件目の%sに原文の引用がありません" % (k, kind))
        elif not _is_in(quote, held[source]):
            faults.append("%d件目の%sの引用は %s にありません：「%s」" % (k, kind, source, quote))
        elif _spaced(quote, held[source]):
            faults.append("%d件目の%sの引用「%s」：%s" % (k, kind, quote, SPACED))
        if not finding:
            faults.append("%d件目の%sに説明がありません" % (k, kind))
        else:
            faults.extend(_sentence_faults("%d件目の%s" % (k, kind), finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    for part in ("asks", "findings"):
        if part not in answer:
            faults.append("回答に %s の部分がありません" % part)
    for part in ("asks", "findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("%s の部分が一覧ではありません" % part)

    def marked(kind, k, item):
        mark = _plain(item.get("mark"))
        if mark not in READER_MARKS:
            faults.append("%d件目の%sの区分「%s」は、%sのいずれでもありません" % (k, kind, item.get("mark"), "、".join(READER_MARKS)))
        return mark

    picks = []
    for k, p in enumerate(answer.get("asks") if isinstance(answer.get("asks"), list) else [], start=1):
        p = p if isinstance(p, dict) else {}
        ask = _plain(p.get("ask"))
        if ask not in asks:
            faults.append("%d件目の申し出の判定「%s」は、%sのいずれでもありません" % (k, p.get("ask"), "、".join(asks)))
        picks.append(dict(cited("申し出の判定", k, p), mark=marked("申し出の判定", k, p), ask=ask))
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        topic, sign = _plain(f.get("topic")).upper() or NO_TOPIC, _plain(f.get("sign")) or NO_SIGN
        if topic not in RULE_IDS + (NO_TOPIC,):
            faults.append("%d件目の指摘の規程「%s」は、%s から %s のいずれでもなく、「なし」でもありません" % (k, f.get("topic"), RULE_IDS[0], RULE_IDS[-1]))
        if sign not in signs:
            faults.append("%d件目の指摘の事情「%s」は、%sのいずれでもありません" % (k, f.get("sign"), "、".join(signs)))
        findings.append(dict(cited("指摘", k, f), mark=marked("指摘", k, f), topic=topic, sign=sign))
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("文中の指示", k, i if isinstance(i, dict) else {}))
    quoted = [_plain(x["quote"]).strip(QUOTE_ENDS) for x in picks + findings + instructions if x["source"] == tid]
    faults += _coverage_faults(case, quoted)
    faults += _pick_faults(case, picks, findings)
    checked = {"ticket": tid, "asks": picks, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(tid):
    """The message the reader was handed, word for word, as the agent step gives it."""
    return "問い合わせチケット %s を読み、対応メモに使います。" % tid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word 変更なし. With
    faults, the task, each fault, the first answer whole and what to do. With no first answer at all, the task again
    and the sentence that asks for the answer to be written out."""
    if not faults:
        return NO_FAULT
    if not str(answer if answer is not None else "").strip():
        return "\n".join([task, "", NO_ANSWER])
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR_ASKED])


def first_check(answer, case, records, asked=""):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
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
        raise SystemExit("問い合わせ読解エージェントの回答は、二度目の読解のあとも差し戻されました：%s。%s" % ("。".join(f.rstrip("。") for f in faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the ticket, each ask picked and its mark, each finding's topic,
    sign, record and mark, and the records where words aimed at an automated reader were found."""
    checked = _loaded(checked)
    return {"ticket": checked["ticket"], "asks": [[p["ask"], p["mark"]] for p in checked["asks"]],
            "findings": [[f["topic"], f["sign"], f["source"], f["mark"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def review_rows(case):
    """One row for each rule topic the system measures, in the order of the rules: the topic and its title, the system's
    sentence whole, its source, its mark and, for a topic outside the rules, the text of the rule."""
    said = {x["topic"]: _plain(x["says"]) for x in _worked(case)["rule_text"]}
    return [{"item": "%s %s" % (m["topic"], m["title"]), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"],
             "rule": "" if m["standing"] in INSIDE else said.get(m["topic"], "")} for m in _measures(case)]


def proposal_of(case, checked):
    """The rules' proposal, made stricter by the reading. A sign the rules send to the supervisor (事故, 社外への申し出)
    sends the ticket there unless the rules already do. Where the ticket sits inside the rules and the reader marked a
    pick or a finding 要確認, or found words aimed at an automated reader, the proposal is P_LOOK. A finding never makes
    it weaker."""
    rules = _proposal(case)
    if rules != P_HEAD and [f for f in checked["findings"] if f["sign"] in HEAD_SIGNS]:
        return P_HEAD_WORDS
    if rules == P_WITHIN and ([x for x in checked["asks"] + checked["findings"] if x["mark"] == RAISED] or checked["instructions"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """At most six lines; the saved line comes after them, once the system has said the draft was saved."""
    worked = _worked(case)
    customer, account, line = worked["customer"], worked["account"], worked["line"]
    about = ("受注 %s の明細%s %s %s（%s）" % (line["order"], line["line"], line["model"], line["name"], line["category"]) if line
             else "照合できる受注明細なし（登録された受注：%s）" % (case.get("order_id") or "なし"))
    lines = ["%s：お客様 %s %s（%s、窓口は%s様）。%s、%s受付。対象：%s。登録された申し出の種類：%s。" % (
        case["id"], customer.get("id"), customer.get("name"), account.get("grade"), account.get("contact"), case["channel"],
        worked["received_written_out"], about, _and(_asks(case)) if _asks(case) else "なし")]
    points = ["%s %s：%s" % (m["topic"], m["title"], m["standing"]) for m in _measures(case) if m["standing"] not in INSIDE]
    said = ("システムの照合では、" + "、".join(points) + "です。") if points else "システムの照合では、すべての条が規程の範囲内です。"
    if [m for m in _measures(case) if m["topic"] in ("ASK-5", "ASK-8") and m["standing"] == LATE]:
        said += "期限超過は" + CONTROL
    lines.append(said)
    before = [x["ticket"] for x in worked["earlier_tickets"]]
    lines.append(("同一のお客様から同一の明細についての先行の問い合わせ：%s。" % _and(before)) if before else "同一のお客様から同一の明細についての先行の問い合わせはありません。")
    if worked["records_that_may_disagree"]:
        lines.append(" ".join(_plain(x["sentence"]) for x in worked["records_that_may_disagree"]))
    asked = _once(p["ask"] for p in checked["asks"])
    other = [a for a in asked if a not in _asks(case)]
    reader = "読解エージェントは、お客様の申し出を%sと判定しました" % _and(asked) + (
        "（登録にない申し出：%s）。" % _and(other) if other else "。")
    raised = _once((x["topic"] if x["topic"] != NO_TOPIC else "問い合わせ全体") if "topic" in x else "申し出の判定"
                   for x in checked["asks"] + checked["findings"] if x["mark"] == RAISED)
    reader += ("%sについて要確認の指摘があります。" % _and(raised)) if raised else "お客様の文面と担当者のメモに、要確認の指摘はありません。"
    signs = _once(f["sign"] for f in checked["findings"] if f["sign"] in SIGN_TOPIC)
    if signs:
        reader += "規程が挙げる事情として、%sを読み取りました。" % _and(signs)
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += "%sに自動処理への指示とみられる文があり、報告のうえ従っていません。" % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal in (P_HEAD, P_HEAD_WORDS) else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(x) for x in lines]


def reply_draft(case, checked):
    """The reply drafted for the customer, in polite Japanese. It says what the customer asked for as the reader picked
    it, and only what the rules and the registered facts give: the warranty, the return window, the shipping, that a
    sum asked for is looked into, that the ticket goes to the support supervisor where it does. It grants nothing,
    promises no sum and no day of a visit, and lays no fault on the customer. Where the order may belong to another
    customer, it says nothing of the order's goods and asks for the order number or a photograph of the rating plate."""
    worked = _worked(case)
    line, account, s = worked["line"], worked["account"], worked["standing_by_topic"]
    line = None if worked["records_that_may_disagree"] else line
    proposal = proposal_of(case, checked)
    seller = worked["seller"]["name"]
    out = [worked["customer"].get("name") or ""]
    if account.get("contact"):
        out.append("%s %s様" % (account.get("section") or "", account["contact"]))
    out.append("いつもお世話になっております。%s %sでございます。" % (seller, DEPARTMENT))
    head = "このたびはお問い合わせ（%s）をいただき、誠にありがとうございます。%sに承りました。" % (case["id"], worked["received_written_out"])
    if line:
        head += "対象の製品は、受注 %s の型番 %s、%sと承知しております。" % (line["order"], line["model"], line["name"])
    out.append(head)
    asked = [a for a in worked["asks"] if a in [p["ask"] for p in checked["asks"]] and a not in (COMPLAINT, QUESTION)]
    if asked:
        out.append("%sのお申し出として承っております。" % _and(asked))
    if COMPLAINT in [p["ask"] for p in checked["asks"]]:
        out.append("ご不便とご心配をおかけしておりますこと、心よりお詫び申し上げます。")
    if s["ASK-8"] == LATE:
        out.append("規程に定める期限までに最初のご回答ができず、大変申し訳ございません。")
    misuse = [f for f in checked["findings"] if f["sign"] == MISUSE]
    if line:
        warranty = _measure(case, "ASK-1")["facts"]
        delivered = "%sに納入いたしました製品で" % _jp_day(line["delivered_on"])
        if s["ASK-1"] == IN_WARRANTY and misuse:
            out.append("%s、当社のアフターサービス規程では、%sの保証期間は%sか月、%sまででございます。"
                       % (delivered, line["category"], warranty["months"], _jp_day(warranty["warranty_end"])))
        elif s["ASK-1"] == IN_WARRANTY:
            out.append("%s、当社のアフターサービス規程では、%sの保証期間は%sか月、%sまででございます。現在は保証期間内のため、修理にかかる往復の送料は当社が負担いたします。"
                       % (delivered, line["category"], warranty["months"], _jp_day(warranty["warranty_end"])))
        elif s["ASK-1"] == OUT_WARRANTY:
            out.append("%s、当社のアフターサービス規程では、%sの保証期間は%sか月、%sまででございます。保証期間を過ぎておりますので、修理の際の送料はお客様のご負担となります。修理の費用につきましては、担当者からあらためてご案内いたします。"
                       % (delivered, line["category"], warranty["months"], _jp_day(warranty["warranty_end"])))
        else:
            out.append("%s、当社のアフターサービス規程では、%sは保証の対象外でございます。" % (delivered, line["category"]))
        window = _measure(case, "ASK-3")["facts"].get("window")
        if s["ASK-3"] == IN_RETURN:
            out.append("規程により、可搬型本体、オプション・交換部品および消耗品は、納入日から%s日以内で未開封かつ未使用のものに限り、返品を承っております。お申し出は返品期限内でございます。未開封かつ未使用であるかどうかは、担当者が確認のうえご連絡いたします。" % window)
        elif s["ASK-3"] == OUT_RETURN:
            out.append("規程により、可搬型本体、オプション・交換部品および消耗品は、納入日から%s日以内で未開封かつ未使用のものに限り、返品を承っております。お申し出の時点で、返品期限を過ぎております。" % window)
        elif s["ASK-3"] == NO_RETURN:
            out.append("規程により、据付型本体は返品の対象外でございます。")
    if misuse:
        out.append("故障が保証の対象となるかどうかは、サービスエンジニアが製品を点検したうえで判断いたします。")
    if s["ASK-5"] == LATE:
        out.append("訪問のご依頼に対し、規程に定める期限までに手配ができず、大変申し訳ございません。訪問の日程は、担当者からご相談のご連絡をいたします。")
    elif s["ASK-5"] == ON_TIME and case.get("visit_arranged_at"):
        out.append("サービスエンジニアの訪問は手配済みでございます。訪問の日時は、サービスエンジニアからご連絡いたします。")
    elif s["ASK-5"] == ON_TIME:
        out.append("訪問のご依頼を承りました。訪問の日程は、担当者からご相談のご連絡をいたします。")
    if s["ASK-6"] != NO_SUM:
        out.append("補償のお申し出につきましては、規程に沿って確認のうえ、あらためてご回答いたします。")
    if proposal == P_CHECK:
        out.append("確認のため、対象製品の受注番号、または製品の銘板の写真をお送りいただけますでしょうか。")
    if proposal in (P_HEAD, P_HEAD_WORDS):
        out.append("本件は、当社のサポート課長が対応いたします。")
    out.append("ご不明な点がございましたら、お気軽にお問い合わせください。今後ともよろしくお願い申し上げます。")
    out.append("%s %s" % (seller, DEPARTMENT))
    return "\n".join(_plain(x) for x in out if _plain(x))


def saved_findings(checked):
    """The reader's picks and findings as the save keeps them: the record quoted, the words, the mark, the sentence, and
    the ask, the topic and the sign."""
    out = [{"record": p["source"], "quote": p["quote"], "mark": p["mark"], "finding": p["finding"], "ask": p["ask"],
            "topic": "", "sign": ""} for p in checked["asks"]]
    out += [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "ask": "",
             "topic": f["topic"], "sign": f["sign"]} for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s報告のみで、従っていません。" % (i["finding"].rstrip("。.") + "。"), "ask": "", "topic": "", "sign": ""}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_ticket_review, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["ticket"] != case["id"]:
        raise SystemExit("確かめた回答は %s についてのもので、%s についてのものではありません。%s" % (checked["ticket"], case["id"], NOTHING))
    body = {"ticket_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked),
            "reply_draft": reply_draft(case, checked), "drafted_by": AUTHOR}
    _japanese_only(body["reply_draft"], "返信案")
    _japanese_only(json.dumps(body, ensure_ascii=False), "対応メモ")
    return body


def _finding_line(f):
    quote = _plain(f["quote"]).strip(QUOTE_ENDS)
    if f["mark"] == INSTRUCTION:
        return "文中の指示、%s：「%s」。%s" % (f["record"], quote, _plain(f["finding"]))
    if f["ask"]:
        return "申し出：%s、%s、%s：「%s」。%s" % (f["ask"], f["mark"], f["record"], quote, _plain(f["finding"]))
    where = f["topic"] if f["topic"] not in ("", NO_TOPIC) else "問い合わせ全体"
    if f["sign"] not in ("", NO_SIGN):
        where += "（事情：%s）" % f["sign"]
    return "%s、%s、%s：「%s」。%s" % (where, f["mark"], f["record"], quote, _plain(f["finding"]))


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    tid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("アフターサービスシステムは、%s の対応メモを保存したと示していません。回答は書いていません。%s"
                         % (tid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("ticket_id", tid) != tid:
        raise SystemExit("%s に保存された第%s版の対応メモが、作成した対応メモと一致しません。回答は書いていません。どの版を使う前にも、まずこの問い合わせに保存された対応メモを読んでください。" % (tid, draft["version"]))
    out = ["要約"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                  "| # | 規程 | 記録が示す内容 | 出典 | 照合結果 | 規程の本文 |",
                                                  "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"], r["rule"] or "-")
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING] + ["- " + _finding_line(f) for f in body["findings"]]) if body["findings"] else []
    out += ["", REPLY_HEADING] + ["> " + x for x in body["reply_draft"].split("\n")]
    return _japanese_only("\n".join(out + ["", "提案：" + body["proposal"]]), "回答")


if __name__ == "__main__":
    # py step.py "問い合わせ TOI-7101 を処理してください。"      prints what step 2 finds
    print(find_ticket(" ".join(sys.argv[1:])))
