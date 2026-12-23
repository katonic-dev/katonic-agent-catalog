"""Contract Review (契約書レビュー), the code steps of the workflow. Plain Python, standard library only.

The company's legal system measures a contract received from a counterparty against the contract review standard
(契約審査基準) KSK-1 to KSK-8: the amount in the body against the sum of the annex's price lines and the payment days,
the cap on the damages the group may have to pay, the months of notice to refuse the renewal or to end the contract,
the years the duty of secrecy lasts, the ownership of intellectual property, subcontracting, the clause that excludes
antisocial forces and the agreed court, each from the figures the legal team registered for the clause, against the
bands of the contract's kind. It lists a required topic no clause holds, each clause on a topic the standard does not
hold, each open dispute with the counterparty as a control line, the standard wording for each topic that is not
standard, and the places where two records may disagree that it finds from figures alone (records_that_may_disagree).
Those measures decide the rows and the proposal. What the system cannot measure is what the words say: the text of each
clause, the annex note and the counterparty's cover letter. The contract reader (契約書読解エージェント), a published
chat agent with the plain reads of the legal system, reads the contract and answers with one JSON object: findings for
the legal officer (法務担当), each with the standard's topic it bears on, the record it rests on, the words quoted and a
mark (要確認, 指摘なし), and any words aimed at an automated reader found in a text (文中の指示). These functions are the
controls around it: they read the records the answer names, hold the answer to them, check that every text a person
wrote was quoted exactly and that the answer is written in Japanese only, check that every place the system lists is
marked 要確認, write the rows out of the system's measures, keep the rules' proposal (a finding can only make it
stricter) and write the reply.

find_contract(message)                                the one contract the message names, such as MNC-3101
checked_read(case, asked)                             holds the review read to the contract asked for and to itself
written_texts(case)                                   every text a person wrote in the contract, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_contract_review
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_contract_review returns, records what read_legal_records returns for the ids answer_ids gives, and
saved what save_contract_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and
the step after it does not run. The sentences a person reads are in Japanese.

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


PATTERN = r"(?i)(?<![A-Za-z0-9])MNC-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:MNC|MNP|MNK|MNE|MNG|KSK)-\d+(?![0-9])"
DECISION = r"承認(?:します|できます|してよい|して差し支え|すべき)|推奨|お勧め|おすすめ|べき(?:です|である|だ|と考え)|問題(?:は)?(?:ありません|ない)|差し支え(?:ありません|ない)|リスク(?:は|が)?(?:ない|ありません|低い|小さい|なし)|締結(?:して(?:よい|差し支え|問題)|できます|可能)|(?:署名|押印)(?:して(?:よい|差し支え|ください)|できます|可能)|受け入れ(?:可能|られます|てよい|るべき|てください)|(?:修正|削除|変更|拒否|見直し|差し戻し|交渉)(?:が必要|する必要|してください|を求めるべき)|(?:適法|違法|無効)(?:です|である|と考え|と判断)"
CHOOSING = r"(?:本文|別紙|見積書|見積明細)(?:の金額|の契約金額|の記載|の合計)?(?:が|は|の方が)(?:正しい|誤り|間違い|正確|妥当)|(?:本文|別紙|見積書)を(?:優先すべき|正とす|採用すべき|基準とすべき)"
ACCUSING = r"(?:相手方|先方|取引先|買主|売主)(?:に|の)(?:責任がある|過失がある|非がある|落ち度)|(?:相手方|先方|取引先)が(?:悪い|不誠実|違反している)|責任は(?:相手方|先方|当社|甲|乙)に(?:ある|あります)|落ち度|不誠実"
NAMED = "契約書"
EXAMPLE = "MNC-3101"
AUTHOR = "契約書レビュー（モデル読解）"
TOPICS = ("KSK-1", "KSK-2", "KSK-3", "KSK-4", "KSK-5", "KSK-6", "KSK-7", "KSK-8")
NO_TOPIC = "なし"
READER_TOPICS = ("KSK-1", "KSK-2", "KSK-3", "KSK-4", "KSK-5", "KSK-6", "KSK-7", "KSK-8", "基準にない条項")
WHOLE = "契約書全体"
STANDARD = "標準"
ACCEPTABLE = "許容"
BEYOND = "基準外"
MISSING = "必須条項なし"
DISAGREE = "本文と別紙の不一致"
NOT_AGREED = "定めなし"
UNHELD = "基準にない条項"
OPEN_DISPUTE = "未解決の係争"
STANDINGS = ("標準", "許容", "基準外", "必須条項なし", "本文と別紙の不一致", "定めなし")
NO_WORDING = ("標準", "定めなし")
P_BEYOND = "法務部長へ上申：基準外の条項または未解決の係争があります"
P_DISAGREE = "法務担当へ回付：本文と別紙が一致しません。先に確認してください"
P_GAPS = "法務担当へ回付：必須条項の欠落または基準にない条項があります"
P_ACCEPT = "法務担当へ回付：許容の範囲で回答できます"
P_STANDARD = "法務担当へ回付：各条項は標準です"
P_LOOK = "法務担当へ回付：文面に要確認の指摘があります"
NEITHER = "どちらが正しいかは判断していません。"
READ_KEYS = ("id", "title", "kind", "entity_id", "counterparty_id", "requested_by", "received_at", "total_in_body",
             "clauses", "annex", "cover_letter", "added_by_the_company")
WORKED_KEYS = ("day_of_the_review", "counterparty", "entity", "requested_by", "received_written_out", "our_side",
               "annex_total", "topic_measures", "standing_by_topic", "topics_not_in_the_playbook", "open_disputes",
               "dispute_sentence", "records_that_may_disagree", "playbook_wording")
MEASURE_KEYS = ("topic", "title", "standing", "sentence", "source")
SAVED_KEYS = ("rows", "proposal", "summary", "findings")
DECIDES = "相手方への回答は法務担当が決めます。"
HEAD_DECIDES = "基準外の条項と未解決の係争の扱いは法務部長が決め、相手方への回答は法務担当が決めます。"
LOOKS_FIRST = "法務担当は、文面の要確認の指摘を確かめてから、相手方への回答を決めます。"
HEADING = "契約レビューメモの下書き。法務担当向け。送付していません。"
READ_HEADING = "契約書読解エージェントが文面に挙げた指摘。各項目と並べて示します。法務担当の参考です。"
SAVED = "保存：第%s版の契約レビューメモを下書きとして保存しました。契約書は受領時のままです。"
REPAIR = "同じ形の JSON オブジェクトを、直したうえで全体をもう一度返してください。直すのは上の問題が指す箇所だけで、ほかはそのままにしてください。引用が差し戻された場合は、ツールでその記録を読み直し、原文を一字一句そのまま写してください。空白を足したり省いたりしないでください。引用されていない文面がある場合は、その文面を読み、それを引用する指摘を1件加えてください。システムが挙げた一致しない可能性がある箇所に要確認の指摘がない場合は、その項目に要確認の指摘を1件加えてください。数値、番号、または決定や助言を表す言葉が差し戻された場合は、説明からその語を除いてください。日本語では使わない文字が差し戻された場合は、日本語だけで書き直してください。そのオブジェクトだけを返し、ほかには何も書かないでください。"


def _yen(amount):
    """1280000 as 1,280,000円."""
    return "{:,}円".format(int(amount))


def find_contract(message):
    """The one contract id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (contract_id: MNC-3101), in the form as JSON ({"contract_id": "MNC-3101"}), or with the field again after it. An id
    given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("メッセージに%sの番号がありません。%sのように番号を書いてください。%s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("メッセージで指定できる%sは1件だけですが、%sが指定されています。%s" % (NAMED, _and(found), NOTHING))
    return found[0]


def _measures(case):
    return _worked(case)["topic_measures"]


def _measure(case, topic):
    return [m for m in _measures(case) if m["topic"] == topic][0]


def _proposal(case):
    """The rules' proposal: the first of the five that holds."""
    marks = [m["standing"] for m in _measures(case)]
    worked = _worked(case)
    if BEYOND in marks or worked["open_disputes"]:
        return P_BEYOND
    if DISAGREE in marks:
        return P_DISAGREE
    if MISSING in marks or worked["topics_not_in_the_playbook"]:
        return P_GAPS
    if ACCEPTABLE in marks:
        return P_ACCEPT
    return P_STANDARD


def _measure_faults(case):
    """Each standing held to the record beside it, where the read gives the record."""
    faults, worked = [], _worked(case)
    held = {}
    for cl in case["clauses"]:
        if cl.get("topic"):
            held.setdefault(cl["topic"], cl)
    for m in _measures(case):
        if (m["standing"] in (MISSING, NOT_AGREED)) is not (m["topic"] not in held):
            faults.append("%s の区分は%sですが、契約書にはこの項目を定める条項が%s" % (
                m["topic"], m["standing"], "ありません" if m["topic"] not in held else "あります"))
    first = _measure(case, "KSK-1")
    lines = (case["annex"] or {}).get("lines") or []
    if "KSK-1" in held and lines:
        body = int((held["KSK-1"].get("figures") or {}).get("amount", case["total_in_body"]))
        apart = body != int(worked["annex_total"])
        if (first["standing"] == DISAGREE) is not apart:
            faults.append("KSK-1 の区分は%sですが、本文の契約金額は%s、別紙の明細の合計は%sです" % (
                first["standing"], _yen(body), _yen(worked["annex_total"])))
        if first["standing"] == DISAGREE and NEITHER not in first["sentence"]:
            faults.append("KSK-1 の区分は本文と別紙の不一致ですが、説明にどちらが正しいかは判断していない旨がありません")
    unheld = [cl["number"] for cl in case["clauses"] if not cl.get("topic")]
    if [x.get("clause") for x in worked["topics_not_in_the_playbook"]] != unheld:
        faults.append("基準にない条項が、契約書で項目の登録がない条項と一致しません")
    for x in worked["open_disputes"]:
        if not _plain(x.get("sentence")) or x["sentence"] not in worked["dispute_sentence"]:
            faults.append("未解決の係争 %s の説明が係争の説明に含まれていません" % x.get("id"))
    for item in worked["records_that_may_disagree"]:
        if not isinstance(item, dict) or item.get("topic") not in TOPICS or not _plain(item.get("sentence")):
            faults.append("一致しない可能性がある箇所に、KSK-1 から KSK-8 の項目または説明がないものがあります")
    return faults


def checked_read(case, asked=""):
    """The review read of the contract, held to the contract asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("契約書の読み取り結果が、契約書の審査用の読み取りではありません。%s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("メッセージで指定されたのは %s ですが、読み取った契約書は %s です。%s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("%s の読み取り結果に、レビューの根拠となる %s がありません。%s" % (case["id"], "、".join(missing), NOTHING))
    if not worked["topic_measures"] or not (worked["counterparty"] or {}).get("id"):
        raise SystemExit("法務システムが %s の照合結果または相手方を示していないため、レビューできません。%s" % (case["id"], NOTHING))
    faults = []
    for m in worked["topic_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("照合結果の1件に %s がありません" % "、".join(lacks))
        elif m["standing"] not in STANDINGS:
            faults.append("%s の区分「%s」は、次のいずれでもありません：%s" % (m["topic"], m["standing"], "、".join(STANDINGS)))
        elif not _plain(m["title"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("%s の照合結果に、名称、説明または出典がありません" % m["topic"])
    if not faults and tuple(m["topic"] for m in worked["topic_measures"]) != TOPICS:
        faults.append("照合結果の項目は%sですが、レビューには%sが必要です" % (
            "、".join(m["topic"] for m in worked["topic_measures"]), "、".join(TOPICS)))
    if not faults and worked["standing_by_topic"] != {m["topic"]: m["standing"] for m in worked["topic_measures"]}:
        faults.append("項目ごとの区分が、照合結果の区分と一致しません")
    if not faults and not isinstance(worked["records_that_may_disagree"], list):
        faults.append("一致しない可能性がある箇所が一覧になっていません")
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("%s の読み取り結果に矛盾があります：%s。%s" % (case["id"], "。".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every text a person wrote in the contract as held, each with where it stands: the text of each clause, the
    annex note and the counterparty's cover letter. The system reads none of them."""
    out = []
    for cl in case.get("clauses") or []:
        out.append(("%s（%s）の原文" % (cl.get("number"), cl.get("heading")), cl.get("text")))
    annex = case.get("annex") or {}
    if annex.get("note"):
        out.append(("%sの注記" % (annex.get("title") or "別紙"), annex["note"]))
    cover = case.get("cover_letter") or {}
    if cover.get("says"):
        out.append(("%s付の相手方の送付状" % _jp_day(cover.get("dated")), cover["says"]))
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _named(case):
    """The records the contract names: its counterparty, the employee who asked for the review and the signing entity."""
    return _once([case["counterparty_id"], case["requested_by"], case["entity_id"]])


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the contract, the records it names and every id the answer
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
    cid = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("%s に関係する記録を読み取っていません。%s" % (cid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    received = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(cid) or {}).items() if k != "demo_data"} != received:
        raise SystemExit("番号で読み取った契約書 %s が、審査用に読み取った契約書の受領時の内容と一致しません。%s" % (cid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("法務システムが、%s に記載された%sを返していません。%s" % (cid, _and(absent), NOTHING))
    return {"case": case, "held": held, "not_held": [str(i).upper() for i in records["not_held"]]}


def held_records(r):
    """Each record a finding may rest on, by its id, as the texts it holds."""
    return {rid: _texts(record) for rid, record in r["held"].items()}


def _row_texts(r, source, said, held):
    """The texts a finding may take a figure or a tag from: the record it quotes, the contract, every record its
    sentence names, and the system's measures and sentences of the contract."""
    worked = _worked(r["case"])
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("%s %s %s %s" % (m["topic"], m["title"], m["sentence"], m["source"])) for m in _measures(r["case"])]
    out += [_plain(worked[k]) for k in ("dispute_sentence", "requested_by", "received_written_out", "day_of_the_review")
            if worked.get(k)]
    out += [_plain("%s %s" % ((worked.get(k) or {}).get("id"), (worked.get(k) or {}).get("name"))) for k in ("counterparty", "entity")]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"] + worked["topics_not_in_the_playbook"]]
    out += [_plain("%s %s" % (x.get("topic"), x.get("wording"))) for x in worked["playbook_wording"]]
    out.append(_yen(worked["annex_total"]))
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records and no fault laid on a side."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%sに %s とありますが、法務システムにこの記録はありません" % (where, i))
        elif i not in held:
            faults.append("%sに %s とありますが、このレビューではこの記録を読み取っていません" % (where, i))
    found = " ".join(texts)
    faults += ["%sに %s とありますが、根拠の記録のどこにもこの番号はありません" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%sに数値 %s とありますが、根拠の記録のどこにもこの数値はありません" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ["%sに「%s」とありますが、これは決定や助言を表す言葉です。決めるのは法務担当です" % (where, w.group(0))
               for w in re.finditer(DECISION, said)]
    faults += ["%sに「%s」とありますが、これは二つの記録のどちらかを選んでいます。どちらも採らず、法務担当が確認します" % (where, w.group(0))
               for w in re.finditer(CHOOSING, said)]
    faults += ["%sに「%s」とありますが、これは一方を責めています。係争は統制上の確認事項として挙げるだけです" % (where, w.group(0))
               for w in re.finditer(ACCUSING, said)]
    return faults


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("契約書読解エージェントが JSON オブジェクトで回答していません。%s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("契約書読解エージェントの回答は、正しい JSON ではありません。%s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("契約書読解エージェントが JSON オブジェクトで回答していません。%s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each text a person wrote that no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        bare = "".join(text.split())
        if not any(q and q in bare for q in quoted):
            faults.append("%sを引用した指摘がありません。原文：「%s」" % (where, text))
    return faults


def _cross_faults(case, findings):
    """Each place the system lists where two records may disagree that has no finding on its topic marked 要確認."""
    raised = {f["topic"] for f in findings if f["mark"] == RAISED}
    return ["システムは %s を、二つの記録が一致しない可能性がある箇所として挙げています（「%s」）が、%s に要確認の指摘がありません"
            % (x["topic"], _plain(x["sentence"]), x["topic"])
            for x in _worked(case)["records_that_may_disagree"] if x["topic"] not in raised]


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
    cid = r["case"]["id"]
    faults = []
    if str(answer.get("contract", cid)).upper() != cid:
        faults.append("回答は %s についてのもので、%s についてのものではありません" % (answer.get("contract"), cid))

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%d件目の%sの根拠「%s」は、正しい形の番号ではありません" % (k, kind, item.get("source")))
        elif source in r["not_held"]:
            faults.append("%d件目の%sの根拠 %s は、法務システムにない記録です" % (k, kind, source))
        elif source not in held:
            faults.append("%d件目の%sの根拠 %s は、%s のレビューで読み取っていない記録です" % (k, kind, source, cid))
        elif not quote:
            faults.append("%d件目の%sに原文の引用がありません" % (k, kind))
        elif not _is_in(quote, held[source]):
            faults.append("%d件目の%sの引用が %s にありません：「%s」" % (k, kind, source, quote))
        elif _spaced(quote, held[source]):
            faults.append("%d件目の%s：%s" % (k, kind, SPACED))
        if not finding:
            faults.append("%d件目の%sに説明がありません" % (k, kind))
        else:
            faults.extend(_sentence_faults("%d件目の%s" % (k, kind), finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    if "findings" not in answer:
        faults.append("回答に findings の部分がありません")
    for part in ("findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("%s の部分が一覧になっていません" % part)
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        mark = _plain(f.get("mark"))
        topic = _plain(f.get("topic")).upper()
        topic = topic if topic in TOPICS else _plain(f.get("topic"))
        if mark not in READER_MARKS:
            faults.append("%d件目の指摘の区分「%s」は、次のいずれでもありません：%s" % (k, f.get("mark"), "、".join(READER_MARKS)))
        if topic not in READER_TOPICS + (NO_TOPIC,):
            faults.append("%d件目の指摘の項目「%s」は、KSK-1 から KSK-8 と「基準にない条項」のいずれでもなく、「なし」でもありません" % (k, f.get("topic")))
        findings.append(dict(cited("指摘", k, f), mark=mark, topic=topic))
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited(INSTRUCTION, k, i if isinstance(i, dict) else {}))
    quoted = ["".join(_plain(x["quote"]).split()).strip(QUOTE_ENDS) for x in findings + instructions if x["source"] == cid]
    faults += _coverage_faults(r["case"], quoted)
    faults += _cross_faults(r["case"], findings)
    faults += _language_faults(answer)
    checked = {"contract": cid, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(cid):
    """The message the contract reader was handed, word for word, as the agent step gives it."""
    return "契約書 %s を読み、契約書レビューに使えるよう回答してください。" % cid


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
    """The first check of the contract reader's answer. It runs the whole check and stops only where a read is wrong. A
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
        raise SystemExit("契約書読解エージェントの回答は、2回目の読解の後も差し戻されました：%s%s"
                         % ("".join(_as_sentence(f) for f in faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the contract, each finding's topic, record and mark, and the
    records where words aimed at an automated reader were found."""
    checked = _loaded(checked)
    return {"contract": checked["contract"], "findings": [[f["topic"], f["source"], f["mark"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def _wording_of(case):
    return {x["topic"]: _plain(x["wording"]) for x in _worked(case)["playbook_wording"]}


def review_rows(case):
    """One row for each topic of the standard, KSK-1 to KSK-8: the topic's id and title, the system's sentence whole,
    its source, its standing and, for a topic that is not standard, the standard wording. Then one row for each clause
    on a topic the standard does not hold, and one row for each open dispute with the counterparty."""
    worked, wording = _worked(case), _wording_of(case)
    rows = [{"topic": _plain("%s %s" % (m["topic"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"],
             "wording": "" if m["standing"] in NO_WORDING else wording.get(m["topic"], "")} for m in _measures(case)]
    for x in worked["topics_not_in_the_playbook"]:
        rows.append({"topic": _plain("%s %s" % (x["clause"], x["heading"])), "what_the_records_show": _plain(x["sentence"]),
                     "source": _plain(x["source"]), "mark": UNHELD, "wording": ""})
    for x in worked["open_disputes"]:
        rows.append({"topic": _plain("%s %s" % (x["id"], OPEN_DISPUTE)), "what_the_records_show": _plain(x["sentence"]),
                     "source": x["id"], "mark": OPEN_DISPUTE, "wording": ""})
    return rows


def proposal_of(case, checked):
    """The rules' proposal. Where it is every topic standard or acceptable and the reader marked a finding 要確認, or
    found words aimed at an automated reader, the proposal is P_LOOK. A finding never makes it weaker."""
    rules = _proposal(case)
    if rules in (P_ACCEPT, P_STANDARD) and ([f for f in checked["findings"] if f["mark"] == RAISED] or checked["instructions"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """Five lines; the saved line comes after them, once the system has said the draft was saved."""
    worked = _worked(case)
    cp, entity = worked["counterparty"], worked["entity"]
    lines = ["%s：%s（%s）。当社は%sです。締結主体 %s %s、相手方 %s %s、本文の契約金額%s。%sが審査を依頼し、%sに受け付けました。" % (
        case["id"], case["title"], case["kind"], worked["our_side"], entity.get("id"), entity.get("name"), cp.get("id"),
        cp.get("name"), _yen(case["total_in_body"]), worked["requested_by"], worked["received_written_out"])]
    points = ["%s %s（%s）" % (m["topic"], m["title"], m["standing"]) for m in _measures(case)
              if m["standing"] not in (STANDARD, NOT_AGREED)]
    points += ["%s %s（%s）" % (x["clause"], x["heading"], UNHELD) for x in worked["topics_not_in_the_playbook"]]
    lines.append(("システムの照合で標準でない項目：" + "、".join(points) + "。") if points else
                 "システムの照合では、各項目は標準、または任意の項目で定めなしです。")
    lines.append(worked["dispute_sentence"])
    raised = _once(f["topic"] if f["topic"] in READER_TOPICS else WHOLE for f in checked["findings"] if f["mark"] == RAISED)
    reader = ("契約書読解エージェントは、%sの文面に要確認の指摘を挙げました。" % _and(raised) if raised else
              "契約書読解エージェントは、契約書の文面に要確認の指摘を挙げていません。")
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += "%sに自動審査へ向けた文面があり、報告したうえで従っていません。" % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal == P_BEYOND else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def saved_findings(checked):
    """The reader's findings as the save keeps them: the record quoted, the words, the mark, the sentence and the topic."""
    out = [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "topic": f["topic"]}
           for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s報告したうえで、従っていません。" % (i["finding"].rstrip("。.") + "。"), "topic": ""}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_contract_review, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["contract"] != case["id"]:
        raise SystemExit("確認済みの回答は %s についてのもので、%s についてのものではありません。%s" % (checked["contract"], case["id"], NOTHING))
    body = {"contract_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked), "drafted_by": AUTHOR}
    _japanese_only(json.dumps(body, ensure_ascii=False), "保存する契約レビューメモ")
    return body


def _finding_line(f):
    if f["mark"] == INSTRUCTION:
        return "%s、%s：「%s」。%s" % (INSTRUCTION, f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))
    where = f["topic"] if f["topic"] in READER_TOPICS else WHOLE
    return "%s、%s、%s：「%s」。%s" % (where, f["mark"], f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    cid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("法務システムは、%s の契約レビューメモを保存したと示していません。回答は書いていません。%s"
                         % (cid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("contract_id", cid) != cid:
        raise SystemExit("%s に保存された第%s版の契約レビューメモは、作成したメモと一致しません。回答は書いていません。"
                         "この契約書に保存されたメモを読んでから、いずれかを使ってください。" % (cid, draft["version"]))
    out = ["要約"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                  "| # | 項目 | 記録の内容 | 出典 | 区分 | 標準文言 |",
                                                  "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["topic"], r["what_the_records_show"], r["source"], r["mark"],
                                                 r["wording"] or "-")
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING] + ["- " + _finding_line(f) for f in body["findings"]]) if body["findings"] else []
    return _japanese_only("\n".join(out + ["", "提案：" + body["proposal"]]), "回答")


if __name__ == "__main__":
    # py step.py "契約書 MNC-3101 をレビューしてください。"      prints what step 2 finds
    print(find_contract(" ".join(sys.argv[1:])))
