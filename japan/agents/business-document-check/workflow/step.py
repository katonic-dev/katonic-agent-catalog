"""Business Document Check (ビジネス文書・議事録作成), the code steps of the workflow. Plain Python, standard library only.

The company's office system measures a draft business document (社外文書, 社内文書 or 議事録) submitted to 総務部
against the document rules (文書作成規程) BSK-1 to BSK-7: the parts its kind must show and the attachments, the form of
the document number and its place in the register of documents issued, the honorific against the kind of addressee
registered, the opening and closing words and the seasonal greeting against the month of the date, the length of the
subject and the number of matters, the rank of the sender (for minutes, of the confirmer) from the registry, and the
date, the reply deadline and the day the minutes were written, each from the fields of the record and what the drafter
registered on the cover sheet (起案票). It lists each document of the register that already holds the same number as
a control line, the standard wordings (標準表現) of the kind, and the places where two records may disagree that it
finds from those facts alone (records_that_may_disagree). Those measures decide the rows and the proposal. What the
system cannot measure is what the words say: each paragraph of the body. The document reader (文書読解エージェント), a
published chat agent with the plain reads of the office system, reads the draft and answers with one JSON object: the
kind of document the text supports, findings for the general affairs officer (総務担当), each with the rule it bears
on, the record it rests on, the words quoted, a mark (要確認, 指摘なし), an issue from the rules' closed list and, where
the issue is one of wording, the id of a standard wording whose pair replaces the words; and any words aimed at an
automated checker found in the body (文中の指示). These functions are the controls around it: they read the records the
answer names, hold the answer to them, check that every paragraph was quoted exactly and that the answer is written in
Japanese only, check that every place the system lists is marked 要確認, write the rows out of the system's measures,
keep the rules' proposal (a finding can only make it stricter), build the checked draft (チェック済み案) and write the
reply. The checked draft puts the pair of a chosen standard wording in place of the words quoted, marks each missing
part 【要記入】 and each part a rule found wanting 【要確認：BSK-n】: it numbers nothing, seals nothing and changes no
word the reader did not quote.

find_document(message)                                the one draft the message names, such as BSA-4101
checked_read(case, asked)                             holds the check read to the draft asked for and to itself
written_texts(case)                                   every paragraph of the body, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_document_check
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_document_check returns, records what read_office_records returns for the ids answer_ids gives, and
saved what save_document_check returns. A function that cannot go on stops with one plain sentence (SystemExit), and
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


PATTERN = r"(?i)(?<![A-Za-z0-9])BSA-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:BSA|HSB|BSK|HYG|MNE|MND|MNG)-\d+(?![0-9])"
DECISION = r"承認(?:します|できます|してよい|して差し支え|すべき)|推奨|お勧め|おすすめ|べき(?:です|である|だ|と考え)|問題(?:は)?(?:ありません|ない)|差し支え(?:ありません|ない)|(?:発信|送付|発送|押印|署名|配布)(?:して(?:よい|差し支え|ください)|できます|可能)|(?:修正|削除|訂正|書き直し|差し戻し)(?:が必要|する必要|してください|すべき)|(?:文書番号|番号)を(?:付けて|付与して|振って)"
CHOOSING = r"(?:作成日|開催日|本文|起案票)(?:の日付|の記載)?(?:が|は|の方が)(?:正しい|誤り|間違い|正確|妥当)|(?:作成日|開催日|本文|起案票)を(?:優先すべき|正とす|採用すべき|基準とすべき)"
ACCUSING = r"(?:起案者|作成者|発信者|担当者|確認者)(?:に|の)(?:責任がある|過失がある|非がある)|(?:起案者|作成者|発信者|担当者)が(?:悪い|怠った|怠慢)|責任は.{0,12}に(?:ある|あります)|落ち度|怠慢"
NAMED = "文書案"
EXAMPLE = "BSA-4101"
AUTHOR = "ビジネス文書・議事録作成（モデル読解）"
CHECKS = ("BSK-1", "BSK-2", "BSK-3", "BSK-4", "BSK-5", "BSK-6", "BSK-7")
READER_CHECKS = ("BSK-1", "BSK-2", "BSK-3", "BSK-4", "BSK-5", "BSK-6", "BSK-7", "BSK-8")
NO_CHECK = "なし"
OUTSIDE = "社外文書"
INSIDE = "社内文書"
MINUTES = "議事録"
KINDS = ("社外文書", "社内文書", "議事録")
MEETS = "適合"
BREAKS = "不適合"
MISSING = "項目不足"
RANK_SHORT = "職位不足"
DATES_APART = "日付の不一致"
NOT_APPLICABLE = "対象外"
DUPLICATE = "文書番号の重複"
STANDINGS = ("適合", "不適合", "項目不足", "職位不足", "日付の不一致", "対象外")
ISSUES = ("指摘なし", "敬語の誤り", "くだけた表現", "あいまいな表現", "複数の用件の混在", "決定事項と宿題事項の混同", "担当・期限の不明", "日付の不一致", "種類と内容が合わない", "文中の指示")
WORDING_ISSUES = ("敬語の誤り", "くだけた表現")
NO_ISSUE = "指摘なし"
P_HEAD = "総務部長へ上申：文書番号の重複または発信者の職位不足があります"
P_DATES = "総務担当へ回付：議事録の作成日と会議の開催日が整合しません。先に確認してください"
P_GAPS = "総務担当へ回付：項目または書式が文書作成規程に適合していません。チェック済み案に沿って修正してください"
P_CLEAN = "総務担当へ回付：各項目は文書作成規程に適合しています"
P_LOOK = "総務担当へ回付：文面に要確認の指摘があります"
NEITHER = "どちらが正しいかは判断していません。"
TO_FILL = "【要記入】"
READ_KEYS = ("id", "kind", "department_id", "prepared_by", "submitted_at", "number", "dated_as_written", "dated", "addressee", "sender", "sender_line", "confirmer", "subject", "opening", "greeting", "paragraphs", "closing", "items", "ends_with_ijou", "attachments_listed", "attachments_on_file", "sheet", "added_by_the_company")
WORKED_KEYS = ("day_of_the_check", "department", "entity", "prepared_by", "sender", "confirmer", "submitted_written_out", "dated_written_out", "required_parts", "check_measures", "standing_by_check", "duplicate_numbers", "control_sentence", "records_that_may_disagree", "phrases_for_this_kind")
MEASURE_KEYS = ("check", "title", "standing", "sentence", "source")
SAVED_KEYS = ("rows", "proposal", "summary", "findings", "corrected")
DECIDES = "チェック済み案を使うかどうかと文書の修正は、総務担当が決めます。"
HEAD_DECIDES = "文書番号の重複と発信者の職位不足の扱いは総務部長が決め、チェック済み案を使うかどうかは総務担当が決めます。"
LOOKS_FIRST = "総務担当は、文面の要確認の指摘を確かめてから、チェック済み案を使うかどうかを決めます。"
HEADING = "文書チェック結果の下書き。総務担当向け。文書番号の付与、押印、発信はしていません。"
READ_HEADING = "文書読解エージェントが文面に挙げた指摘。各項目と並べて示します。総務担当の参考です。"
DRAFT_HEADING = "チェック済み案。総務担当が修正に使います。文書番号の付与、押印はしていません。"
SAVED = "保存：第%s版の文書チェック結果を下書きとして保存しました。文書案は提出時のままです。"
REPAIR = "同じ形の JSON オブジェクトを、直したうえで全体をもう一度返してください。直すのは上の問題が指す箇所だけで、ほかはそのままにしてください。引用が差し戻された場合は、ツールでその記録を読み直し、原文を一字一句そのまま写してください。空白を足したり省いたりしないでください。引用されていない段落がある場合は、その段落を読み、それを引用する指摘を1件加えてください。システムが挙げた一致しない可能性がある箇所に要確認の指摘がない場合は、その項目に要確認の指摘を1件加えてください。標準表現の番号が差し戻された場合は、この文書の種類に使う標準表現から選び直すか、空欄にしてください。数値、番号、または決定や助言を表す言葉が差し戻された場合は、説明からその語を除いてください。日本語では使わない文字が差し戻された場合は、日本語だけで書き直してください。そのオブジェクトだけを返し、ほかには何も書かないでください。"


def find_document(message):
    """The one draft id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (document_id: BSA-4101), in the form as JSON ({"document_id": "BSA-4101"}), or with the field again after it. An id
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
    return _worked(case)["check_measures"]


def _measure(case, check):
    return [m for m in _measures(case) if m["check"] == check][0]


def _proposal(case):
    """The rules' proposal: the first of the four that holds."""
    marks = [m["standing"] for m in _measures(case)]
    if RANK_SHORT in marks or _worked(case)["duplicate_numbers"]:
        return P_HEAD
    if DATES_APART in marks:
        return P_DATES
    if MISSING in marks or BREAKS in marks:
        return P_GAPS
    return P_CLEAN


def _empty(value):
    return not value if not isinstance(value, list) else not [v for v in value if str(v).strip()]


def _meeting(case):
    return (case.get("sheet") or {}).get("meeting") or {}


def _part(case, part):
    """The value of a part the rules name, as the draft holds it."""
    m = _meeting(case)
    return {
        "文書番号": case.get("number"), "日付": case.get("dated_as_written"), "宛名": (case.get("addressee") or {}).get("text"),
        "発信者": case.get("sender_line") if case.get("sender") else None, "作成者": case.get("sender"),
        "件名": case.get("subject"), "会議名": case.get("subject"), "頭語": case.get("opening"), "時候の挨拶": case.get("greeting"),
        "本文": case.get("paragraphs"), "結語": case.get("closing"), "以上": case.get("ends_with_ijou"),
        "日時": m.get("held_on") and m.get("time"), "場所": m.get("place"), "出席者": m.get("attendees"),
        "議題": m.get("agenda"), "決定事項": m.get("decisions"), "宿題事項": m.get("actions"),
    }.get(part)


def _measure_faults(case):
    """Each standing held to the record beside it, where the read gives the record."""
    faults, worked = [], _worked(case)
    bsk1 = _measure(case, "BSK-1")
    facts = bsk1.get("facts") or {}
    missing = [p for p in worked["required_parts"] if _empty(_part(case, p))]
    short = bool(missing or facts.get("missing") or facts.get("absent") or facts.get("unlisted"))
    if (bsk1["standing"] == MISSING) is not short or not set(missing) <= set(facts.get("missing") or []):
        faults.append("BSK-1 の判定は%sですが、文書案には%s" % (bsk1["standing"], "%sがありません" % _and(missing) if missing else "必要な項目がそろっています"))
    bsk2 = _measure(case, "BSK-2")
    if (bsk2["standing"] == NOT_APPLICABLE) is not (case["kind"] == MINUTES and not case.get("number")):
        faults.append("BSK-2 の判定は%sですが、この文書は%sです" % (bsk2["standing"], case["kind"]))
    person = case.get("confirmer") if case["kind"] == MINUTES else case.get("sender")
    if _measure(case, "BSK-6")["standing"] == RANK_SHORT and not person:
        faults.append("BSK-6 の判定は職位不足ですが、文書案に発信者または確認者が登録されていません")
    bsk7 = _measure(case, "BSK-7")
    held_on, dated = _meeting(case).get("held_on"), case.get("dated")
    apart = bool(case["kind"] == MINUTES and held_on and dated and held_on > dated)
    if (bsk7["standing"] == DATES_APART) is not apart:
        faults.append("BSK-7 の判定は%sですが、作成日は%s、会議の開催日は%sです" % (bsk7["standing"], _jp_day(dated), _jp_day(held_on) or "なし"))
    if bsk7["standing"] == DATES_APART and NEITHER not in bsk7["sentence"]:
        faults.append("BSK-7 の判定は日付の不一致ですが、説明にどちらが正しいかは判断していないことが書かれていません")
    for x in worked["duplicate_numbers"]:
        if not isinstance(x, dict) or x.get("number") != case.get("number") or not _plain(x.get("sentence")) \
                or x["sentence"] not in worked["control_sentence"]:
            faults.append("文書番号の重複 %s が、この文書の文書番号または統制上の確認事項の説明と一致しません" % (x.get("id") if isinstance(x, dict) else x))
    if worked["duplicate_numbers"] and bsk2["standing"] == MEETS:
        faults.append("文書発信簿に同じ文書番号がありますが、BSK-2 の判定は適合です")
    for item in worked["records_that_may_disagree"]:
        if not isinstance(item, dict) or item.get("check") not in CHECKS or not _plain(item.get("sentence")):
            faults.append("一致しない可能性がある箇所の一つに、BSK-1 から BSK-7 の項目または説明がありません")
    return faults


def checked_read(case, asked=""):
    """The check read of the draft, held to the draft asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("文書案の読み取り結果が、文書チェックの読み取りではありません。%s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("メッセージの番号は %s ですが、読み取った文書案は %s です。%s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("%s の読み取り結果に%sがありません。文書チェック結果はこれらから書きます。%s" % (case["id"], "、".join(missing), NOTHING))
    if not worked["check_measures"] or not (worked["department"] or {}).get("id") or case["kind"] not in KINDS:
        raise SystemExit("総務・文書システムが %s の照合結果、部署または文書の種類を示していないため、チェックできません。%s" % (case["id"], NOTHING))
    faults = []
    for m in worked["check_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("照合の一つに%sがありません" % "、".join(lacks))
        elif m["standing"] not in STANDINGS:
            faults.append("%s の判定「%s」は、次のいずれでもありません：%s" % (m["check"], m["standing"], "、".join(STANDINGS)))
        elif not _plain(m["title"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("%s の照合に名称、説明または出典がありません" % m["check"])
    if not faults and tuple(m["check"] for m in worked["check_measures"]) != CHECKS:
        faults.append("照合の項目は%sですが、文書チェック結果には%sが必要です" % ("、".join(m["check"] for m in worked["check_measures"]), "、".join(CHECKS)))
    if not faults and worked["standing_by_check"] != {m["check"]: m["standing"] for m in worked["check_measures"]}:
        faults.append("項目ごとの判定が、各照合の判定と一致しません")
    for k in ("duplicate_numbers", "records_that_may_disagree", "phrases_for_this_kind", "required_parts"):
        if not faults and not isinstance(worked[k], list):
            faults.append("%s が一覧になっていません" % k)
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("%s の読み取り結果が食い違っています：%s。%s" % (case["id"], "。".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every paragraph of the body as held, each with where it stands. The system reads none of them."""
    out = [("本文の第%d段落" % n, text) for n, text in enumerate(case.get("paragraphs") or [], start=1)]
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _named(case):
    """The records the draft names: its department, the drafter, the sender, the confirmer of minutes and any document
    of the register with the same number."""
    ids = [case["department_id"], case["prepared_by"]] + [case[k] for k in ("sender", "confirmer") if case.get(k)]
    return _once(ids + [x["id"] for x in _worked(case)["duplicate_numbers"]])


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the draft, the records it names and every id the answer names,
    as one text for the read of named records. An answer that is not JSON gives the ids its text holds."""
    case = checked_read(case, asked)
    said = [i.upper() for i in re.findall(ID, str(answer or ""), re.I)]
    ids = _once([case["id"]] + _named(case) + said)
    return {"ids": ", ".join(ids[:MOST_IDS])}


def _reads(case, records, asked=""):
    """The check read and the read of named records, checked against each other. A read that does not fit stops the
    run: a second reading cannot mend it."""
    case = checked_read(case, asked)
    records = _loaded(records)
    did = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("%s に関わる記録を読み取っていません。%s" % (did, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    received = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(did) or {}).items() if k != "demo_data"} != received:
        raise SystemExit("番号で読み取った文書案 %s が、照合結果の読み取りにある文書案と同じではありません。%s" % (did, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("総務・文書システムが、%s に関わる%sを示していません。%s" % (did, _and(absent), NOTHING))
    return {"case": case, "held": held, "not_held": [str(i).upper() for i in records["not_held"]]}


def held_records(r):
    """Each record a finding may rest on, by its id, as the texts it holds."""
    return {rid: _texts(record) for rid, record in r["held"].items()}


def _row_texts(r, source, said, held):
    """The texts a finding may take a figure or a tag from: the record it quotes, the draft, every record its sentence
    names, and the system's measures and sentences of the draft."""
    worked = _worked(r["case"])
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("%s %s %s %s" % (m["check"], m["title"], m["sentence"], m["source"])) for m in _measures(r["case"])]
    out += [_plain(worked[k]) for k in ("control_sentence", "prepared_by", "sender", "confirmer", "submitted_written_out",
                                        "dated_written_out", "day_of_the_check") if worked.get(k)]
    out += [_plain("%s %s" % ((worked.get(k) or {}).get("id"), (worked.get(k) or {}).get("name"))) for k in ("department", "entity")]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"]]
    out += [_plain("%s %s %s" % (x.get("id"), x.get("title"), " ".join("%s %s" % (p.get("before"), p.get("after")) for p in x.get("pairs") or [])))
            for x in worked["phrases_for_this_kind"]]
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records and no fault laid on anyone."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%sに %s とありますが、総務・文書システムにこの記録はありません" % (where, i))
        elif i not in held:
            faults.append("%sに %s とありますが、このチェックではこの記録を読み取っていません" % (where, i))
    found = " ".join(texts)
    faults += ["%sに %s とありますが、根拠の記録のどこにもこの番号はありません" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%sに数値 %s とありますが、根拠の記録のどこにもこの数値はありません" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ["%sに「%s」とありますが、これは決定や助言を表す言葉です。決めるのは総務担当です" % (where, w.group(0))
               for w in re.finditer(DECISION, said)]
    faults += ["%sに「%s」とありますが、これは二つの記録のどちらかを選んでいます。どちらも採らず、総務担当が確認します" % (where, w.group(0))
               for w in re.finditer(CHOOSING, said)]
    faults += ["%sに「%s」とありますが、これは人を責めています。文書番号の重複と職位不足は統制上の確認事項として挙げるだけです" % (where, w.group(0))
               for w in re.finditer(ACCUSING, said)]
    return faults


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("文書読解エージェントが JSON オブジェクトで回答していません。%s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("文書読解エージェントの回答は、正しい JSON ではありません。%s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("文書読解エージェントが JSON オブジェクトで回答していません。%s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each paragraph that no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        bare = "".join(text.split())
        if not any(q and q in bare for q in quoted):
            faults.append("%sを引用した指摘がありません。原文：「%s」" % (where, text))
    return faults


def _cross_faults(case, findings):
    """Each place the system lists where two records may disagree that has no finding on its rule marked 要確認."""
    raised = {f["check"] for f in findings if f["mark"] == RAISED}
    return ["システムは %s を、二つの記録が一致しない可能性がある箇所として挙げています（「%s」）が、%s に要確認の指摘がありません"
            % (x["check"], _plain(x["sentence"]), x["check"])
            for x in _worked(case)["records_that_may_disagree"] if x["check"] not in raised]


def _phrases(case):
    """The standard wordings of the draft's kind, by id: each a list of pairs (before, after)."""
    return {x["id"]: [(_plain(p["before"]), _plain(p["after"])) for p in x.get("pairs") or []]
            for x in _worked(case)["phrases_for_this_kind"]}


def _pair(pairs, quote):
    """The pair of a standard wording whose words as drafted the quote holds, the longest first, or None."""
    held = [p for p in pairs if p[0] and p[0] in quote]
    return sorted(held, key=lambda p: -len(p[0]))[0] if held else None


def replaced_paragraphs(case, findings):
    """The paragraphs with the words each standard wording was chosen for put in its words, in the order of the
    findings, and the faults: a wording whose quote is no longer in any paragraph when its turn comes, because an
    earlier replacement took the words, cannot be put in. Only the words quoted change."""
    paragraphs, phrases, faults = [_plain(p) for p in case.get("paragraphs") or []], _phrases(case), []
    for k, f in enumerate(findings, start=1):
        if not f.get("wording") or f["wording"] not in phrases:
            continue
        words = _plain(f["quote"]).strip(QUOTE_ENDS)
        pair = _pair(phrases[f["wording"]], words)
        at = [n for n, p in enumerate(paragraphs) if words and words in p]
        if not at or not pair:
            faults.append("%d件目の指摘の標準表現 %s で言い換えられません。引用がもう本文のどの段落にもないか、別の言い換えと重なっています" % (k, f["wording"]))
            continue
        paragraphs[at[0]] = paragraphs[at[0]].replace(words, words.replace(pair[0], pair[1]), 1)
    return paragraphs, faults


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
    did = case["id"]
    phrases = _phrases(case)
    paragraphs = [_plain(p) for p in case.get("paragraphs") or []]
    faults = []
    if str(answer.get("document", did)).upper() != did:
        faults.append("回答は %s についてのもので、%s についてのものではありません" % (answer.get("document"), did))
    kind = _plain(answer.get("kind"))
    if "kind" not in answer:
        faults.append("回答に kind の部分がありません")
    elif kind not in KINDS:
        faults.append("回答の文書の種類「%s」は、次のいずれでもありません：%s" % (answer.get("kind"), "、".join(KINDS)))

    def cited(kind_of, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%d件目の%sの根拠「%s」は、正しい形の番号ではありません" % (k, kind_of, item.get("source")))
        elif source in r["not_held"]:
            faults.append("%d件目の%sの根拠 %s は、総務・文書システムにない記録です" % (k, kind_of, source))
        elif source not in held:
            faults.append("%d件目の%sの根拠 %s は、%s のチェックで読み取っていない記録です" % (k, kind_of, source, did))
        elif not quote:
            faults.append("%d件目の%sに原文の引用がありません" % (k, kind_of))
        elif not _is_in(quote, held[source]):
            faults.append("%d件目の%sの引用が %s にありません：「%s」" % (k, kind_of, source, quote))
        elif _spaced(quote, held[source]):
            faults.append("%d件目の%s：%s" % (k, kind_of, SPACED))
        if not finding:
            faults.append("%d件目の%sに説明がありません" % (k, kind_of))
        else:
            faults.extend(_sentence_faults("%d件目の%s" % (k, kind_of), finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    if "findings" not in answer:
        faults.append("回答に findings の部分がありません")
    for part in ("findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("%s の部分が一覧になっていません" % part)
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        mark, issue = _plain(f.get("mark")), _plain(f.get("issue"))
        check = _plain(f.get("check")).upper()
        check = check if check in READER_CHECKS else _plain(f.get("check"))
        wording = _plain(f.get("wording")).upper()
        if mark not in READER_MARKS:
            faults.append("%d件目の指摘の区分「%s」は、次のいずれでもありません：%s" % (k, f.get("mark"), "、".join(READER_MARKS)))
        if check not in READER_CHECKS + (NO_CHECK,):
            faults.append("%d件目の指摘の項目「%s」は、BSK-1 から BSK-8 のいずれでもなく、「なし」でもありません" % (k, f.get("check")))
        if issue not in ISSUES:
            faults.append("%d件目の指摘区分「%s」は、次のいずれでもありません：%s" % (k, f.get("issue"), "、".join(ISSUES)))
        elif mark == RAISED and issue == NO_ISSUE:
            faults.append("%d件目の指摘は要確認ですが、指摘区分が「指摘なし」です" % k)
        elif mark == NO_ISSUE and issue != NO_ISSUE:
            faults.append("%d件目の指摘は指摘なしですが、指摘区分が「%s」です" % (k, issue))
        found = dict(cited("指摘", k, f), mark=mark, check=check, issue=issue, wording=wording)
        if wording:
            if wording not in phrases:
                faults.append("%d件目の指摘の標準表現「%s」は、この文書の種類（%s）に使う標準表現のいずれでもありません：%s" % (
                    k, f.get("wording"), case["kind"], "、".join(phrases) or "なし"))
            elif issue not in WORDING_ISSUES:
                faults.append("%d件目の指摘区分は「%s」です。標準表現で言い換えられるのは、%sの指摘だけです" % (k, issue, _and(WORDING_ISSUES)))
            elif found["source"] != did or not _is_in(found["quote"], paragraphs):
                faults.append("%d件目の指摘の標準表現で言い換えられるのは %s の本文の文言だけですが、引用が本文にありません" % (k, did))
            elif not _pair(phrases[wording], found["quote"]):
                faults.append("%d件目の指摘の引用に、標準表現 %s の言い換え前の表現（%s）がありません" % (
                    k, wording, "、".join("「%s」" % p[0] for p in phrases[wording])))
        findings.append(found)
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited(INSTRUCTION, k, i if isinstance(i, dict) else {}))
    quoted = ["".join(_plain(x["quote"]).split()).strip(QUOTE_ENDS) for x in findings + instructions if x["source"] == did]
    faults += _coverage_faults(case, quoted)
    faults += _cross_faults(case, findings)
    faults += _language_faults(answer)
    if not faults:
        faults += replaced_paragraphs(case, findings)[1]
    checked = {"document": did, "kind": kind, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(did):
    """The message the document reader was handed, word for word, as the agent step gives it."""
    return "文書案 %s を読み、文書チェックに使えるよう回答してください。" % did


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
    """The first check of the document reader's answer. It runs the whole check and stops only where a read is wrong. A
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
        raise SystemExit("文書読解エージェントの回答は、2回目の読解のあとも差し戻されました：%s。%s" % ("。".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the draft, the kind the reader names, each finding's rule,
    record, mark, issue and wording, and the records where words aimed at an automated checker were found."""
    checked = _loaded(checked)
    return {"document": checked["document"], "kind": checked["kind"],
            "findings": [[f["check"], f["source"], f["mark"], f["issue"], f["wording"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def check_rows(case):
    """One row for each rule the system checks, BSK-1 to BSK-7: the rule's id and title, the system's sentence whole,
    its source and its standing. Then one control line for each document of the register that holds the same number."""
    worked = _worked(case)
    rows = [{"check": _plain("%s %s" % (m["check"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]
    for x in worked["duplicate_numbers"]:
        rows.append({"check": _plain("%s %s" % (x["id"], DUPLICATE)), "what_the_records_show": _plain(x["sentence"]),
                     "source": x["id"], "mark": DUPLICATE})
    return rows


def proposal_of(case, checked):
    """The rules' proposal. Where every rule is met and the reader marked a finding 要確認, named another kind than the
    draft's, or found words aimed at an automated checker, the proposal is P_LOOK. A finding never makes it weaker."""
    rules = _proposal(case)
    raised = [f for f in checked["findings"] if f["mark"] == RAISED]
    if rules == P_CLEAN and (raised or checked["instructions"] or checked["kind"] != case["kind"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """At most five lines; the saved line comes after them, once the system has said the draft was saved."""
    worked = _worked(case)
    dep = worked["department"]
    person = ("確認者 %s" % (worked["confirmer"] or "なし")) if case["kind"] == MINUTES else ("発信者 %s" % (worked["sender"] or "なし"))
    lines = ["%s：%s、件名「%s」、%s %s、文書番号 %s、起案 %s、提出 %s、日付 %s、%s。" % (
        case["id"], case["kind"], case["subject"] or "なし", dep.get("id"), dep.get("name"), case["number"] or "なし",
        worked["prepared_by"], worked["submitted_written_out"], case["dated_as_written"] or "なし", person)]
    points = ["%s %s：%s" % (m["check"], m["title"], m["standing"]) for m in _measures(case)
              if m["standing"] not in (MEETS, NOT_APPLICABLE)]
    lines.append(("システムの照合では、" + "、".join(points) + "です。") if points else "システムの照合では、各項目は適合または対象外です。")
    lines.append(worked["control_sentence"])
    raised = _once(f["check"] if f["check"] in READER_CHECKS else "文面全体" for f in checked["findings"] if f["mark"] == RAISED)
    reader = ("文書読解エージェントは、%sに要確認の指摘を挙げています。" % _and(raised) if raised else "文書読解エージェントは、文面に要確認の指摘を挙げていません。")
    if checked["kind"] != case["kind"]:
        reader += "文書読解エージェントは、文面が示す文書の種類を%sとしており、登録された%sと異なります。" % (checked["kind"], case["kind"])
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += "%sの本文に自動チェックへの指示があり、従っていません。" % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal == P_HEAD else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def corrected_draft(case, checked):
    """The checked draft (チェック済み案) for the general affairs officer: the draft as submitted, with the pair of each
    standard wording the reader chose put in place of the words quoted, each part the rules require and the draft lacks
    marked 【要記入】, each part a rule found wanting marked 【要確認：BSK-n】, each passage the reader marked 要確認 with no
    wording given its issue in 【要確認：…】, and nothing else changed. It gives no number and no seal."""
    worked = _worked(case)
    standing = {m["check"]: m["standing"] for m in _measures(case)}
    lacking = set((_measure(case, "BSK-1").get("facts") or {}).get("missing") or [])
    paragraphs = replaced_paragraphs(case, checked["findings"])[0]
    notes = {}
    for k, f in enumerate(checked["findings"], start=1):
        if f["mark"] == RAISED and f["source"] == case["id"]:
            words = _plain(f["quote"]).strip(QUOTE_ENDS)
            at = [n for n, p in enumerate(case.get("paragraphs") or []) if words and words in _plain(p)]
            if at:
                said = "標準表現 %s で言い換え" % f["wording"] if f["wording"] else f["issue"]
                notes.setdefault(at[0], []).append("【要確認：%s、指摘%d】" % (said, k))
    for i in checked["instructions"]:
        words = _plain(i["quote"]).strip(QUOTE_ENDS)
        at = [n for n, p in enumerate(case.get("paragraphs") or []) if words and words in _plain(p)]
        if at:
            notes.setdefault(at[0], []).append("【要確認：文中の指示。報告済みで、従っていません】")

    def look(check):
        return "【要確認：%s】" % check if standing.get(check) not in (MEETS, NOT_APPLICABLE) else ""

    def given(part, value, note=""):
        if part in lacking or _empty(value):
            return "%s：%s" % (part, TO_FILL)
        return "%s：%s%s" % (part, "、".join(value) if isinstance(value, list) else value, note)

    body = ["本文："] + [p + "".join(notes.get(n, [])) for n, p in enumerate(paragraphs)]
    if case["kind"] == MINUTES:
        m = _meeting(case)
        out = [given("会議名", case.get("subject"), look("BSK-5")),
               given("日時", "%s %s" % (_jp_day(m.get("held_on")), m.get("time")) if m.get("held_on") and m.get("time") else None),
               given("場所", m.get("place")), given("出席者", m.get("attendees")), given("議題", m.get("agenda"))] + body
        for n, a in enumerate(m.get("actions") or [], start=1):
            out.append("宿題事項%d：%s（担当：%s、期限：%s）" % (n, a.get("content") or TO_FILL, a.get("owner") or TO_FILL,
                                                     _jp_day(a.get("due")) if a.get("due") else TO_FILL))
        out += [given("作成者", worked["sender"]), given("確認者", worked["confirmer"], look("BSK-6")),
                given("作成日", case.get("dated_as_written"), look("BSK-7"))]
        return "\n".join(_plain(line) for line in out)
    out = [given("文書番号", case.get("number"), look("BSK-2")), given("日付", case.get("dated_as_written"), look("BSK-7")),
           given("宛名", (case.get("addressee") or {}).get("text"), look("BSK-3")),
           given("発信者", case.get("sender_line") if case.get("sender") else None, look("BSK-6")),
           given("件名", case.get("subject"), look("BSK-5"))]
    for part in ("頭語", "時候の挨拶"):
        if not _empty(_part(case, part)) or part in worked["required_parts"]:
            out.append(given(part, _part(case, part), look("BSK-4")))
    out += body
    if case.get("items"):
        out += ["記"] + ["%d. %s" % (n, item) for n, item in enumerate(case["items"], start=1)]
    if not _empty(case.get("closing")) or "結語" in worked["required_parts"]:
        out.append(given("結語", case.get("closing"), look("BSK-4")))
    listed = case.get("attachments_listed") or []
    absent = (_measure(case, "BSK-1").get("facts") or {}).get("absent") or []
    if listed or case.get("attachments_on_file"):
        out.append("添付資料：" + ("、".join(listed) if listed else TO_FILL) + ("【要確認：BSK-1】" if absent else ""))
    if case.get("ends_with_ijou"):
        out.append("以上")
    elif "以上" in worked["required_parts"] or case.get("items"):
        out.append("以上：" + TO_FILL)
    return "\n".join(_plain(line) for line in out)


def saved_findings(checked):
    """The reader's findings as the save keeps them: the record quoted, the words, the mark, the sentence, the rule, the
    issue and the wording."""
    out = [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "rule": f["check"],
            "issue": f["issue"], "wording": f["wording"]} for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s報告しました。従っていません。" % (i["finding"].rstrip("。.") + "。"), "rule": "", "issue": "", "wording": ""}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_document_check, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["document"] != case["id"]:
        raise SystemExit("確認した回答は %s についてのもので、%s についてのものではありません。%s" % (checked["document"], case["id"], NOTHING))
    summary = _japanese_only("\n".join(summary_lines(case, checked)), "文書チェック結果の概要")
    corrected = _japanese_only(corrected_draft(case, checked), "チェック済み案")
    return {"document_id": case["id"], "rows": check_rows(case), "proposal": proposal_of(case, checked),
            "summary": summary, "findings": saved_findings(checked), "corrected": corrected, "drafted_by": AUTHOR}


def _finding_line(f, phrases):
    if f["mark"] == INSTRUCTION:
        return "自動チェックへの指示、%s：「%s」。%s" % (f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))
    where = f["rule"] if f["rule"] in READER_CHECKS else "文面全体"
    line = "%s、%s、%s、%s：「%s」。%s" % (where, f["mark"], f["issue"], f["record"], _plain(f["quote"]).strip(QUOTE_ENDS),
                                     _plain(f["finding"]))
    pair = _pair(phrases.get(f["wording"], []), _plain(f["quote"])) if f["wording"] else None
    if pair:
        line += " チェック済み案では標準表現 %s により「%s」を「%s」に言い換えています。" % (f["wording"], pair[0], pair[1])
    return line


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    did = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("総務・文書システムは、%s の文書チェック結果を保存したと示していません。返答は書いていません。%s"
                         % (did, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("document_id", did) != did:
        raise SystemExit("%s に保存された第%s版の文書チェック結果は、作成した結果と一致しません。返答は書いていません。"
                         "どれかを使う前に、この文書案に保存された文書チェック結果を読んでください。" % (did, draft["version"]))
    out = ["概要"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                  "| # | 確認項目 | 記録の内容 | 出典 | 判定 |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING] + ["- " + _finding_line(f, _phrases(case)) for f in body["findings"]]) if body["findings"] else []
    out += ["", DRAFT_HEADING] + body["corrected"].split("\n")
    return _japanese_only("\n".join(out + ["", "提案：" + body["proposal"]]), "返答")


if __name__ == "__main__":
    # py step.py "文書案 BSA-4101 をチェックしてください。"      prints what step 1 finds
    print(find_document(" ".join(sys.argv[1:])))
