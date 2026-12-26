"""Expense Claim Check (経費精算・適格請求書チェック), the code steps of the workflow. Plain Python, standard library only.

The company's finance system measures an expense claim (経費精算申請) against the company's expense rules SSK-1 to
SSK-8: for each line, whether a receipt (証憑) is attached, the particulars a qualified invoice must show, the line's
amount against the receipt's total, the tax printed for each rate, the receipt's date against the window before the
claim was submitted, the prior approval of an entertainment expense, the reason written for a taxi and the amount
against the limit of the category for the claimant's grade. It lists every receipt claimed twice, in the claim or in
another one, as a control point that points at no one, measures the settlement of an advance (仮払金), names the person
who approves the claim at the level its total needs, and lists the places where two records may disagree that it
finds from figures alone (records_that_may_disagree). Those measures decide the rows and the proposal. What the system cannot
measure is what the words say: the purpose in the claimant's own words, the item each receipt names, its remark, the
reason written for a taxi, the people at a meal and the notes. The claim reader (経費精算読解エージェント), a published
model agent with the plain reads of the finance system, reads the claim and answers with one JSON object: for each line,
the expense category the words support, picked from the system's list, and for a taxi line the reason they support,
with the words it rests on and a mark (要確認, 指摘なし); findings on the other texts, each with an issue from a closed
list; and any words aimed at an automated reader found in a text (文中の指示). These functions are the controls around
it: they read the records the answer names, hold the answer to them, check that every line has one pick, that every
text a person wrote was quoted, that a pick that differs from the claimed category and every line the system lists are
marked 要確認, that every quote is the record's words letter for letter and every sentence is Japanese only, write the
rows out of the system's measures, keep the rules' proposal (a finding can only make it stricter) and write the reply.

find_claim(message)                                   the one claim the message names, such as SSN-0000
checked_read(case, asked)                             holds the review read to the claim asked for and to itself
written_texts(case)                                   every text a person wrote in the claim, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_expense_claim_review
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_expense_claim_review returns, records what read_finance_records returns for the ids answer_ids gives,
and saved what save_expense_claim_review returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run. The sentences a person reads are in Japanese.

Ids are found by their own letters and digits, not by word boundaries: in Japanese text an id stands right beside a
character, where a word boundary does not fall. A registration number (T and 13 digits) has no hyphen, so it is not a
tag: its digits are a figure, and a figure of the reader's sentence must stand in the records of its row.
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


PATTERN = r"(?i)(?<![A-Za-z0-9])SSN-\d+(?![0-9-])"
ID = r"(?<![A-Za-z0-9])(?:SSN|SSK|KBR|MNE|MNG|MND)-\d+(?![0-9])"
DECISION = r"承認してよい|承認して差し支え|承認すべき|承認を推奨|承認が妥当|承認可能|差し?戻(?:す|します|すべき|しが妥当)|却下|支払(?:ってよい|うべき)|精算(?:してよい|を認め|すべき)|認められ(?:る|ます)|認めるべき|問題(?:は)?(?:ありません|ない)|推奨|お?勧め|おすすめ|べき"
CHOOSING = r"(?:申請額|証憑の合計|証憑の金額|領収書の金額|金額|税率|消費税額)(?:の方|のほう)?(?:が|は)(?:正しい|正確|誤り|誤って|間違)|正しい(?:金額|税率|消費税額)|本来(?:の税率|の金額)|(?:8|10)%(?:が正しい|とすべき|であるべき)"
ACCUSING = r"故意|意図的|わざと|不正(?!確)|水増し|着服|虚偽|偽装|詐取|ごまかし"
REAL_NUMBER = r"(?:実在(?:する|の)?|有効な|無効な|正規の|登録された|登録済みの|偽の?)登録番号|登録番号(?:は|が)(?:実在|有効|無効|偽|正規|登録されて)"
NAMED = "経費精算申請"
EXAMPLE = "SSN-0000"
AUTHOR = "経費精算・適格請求書チェック（経費精算読解エージェント）"
NO_RECEIPT = "証憑なし"
PARTICULARS = "記載事項の不備"
APART = "金額不一致"
TAX = "税額不一致"
LATE = "申請期限超過"
NO_APPROVAL = "事前承認なし"
NO_REASON = "理由なし"
OVER = "上限超過"
FITS = "規程内"
DUPLICATE = "証憑の重複"
ADVANCE = "仮払金の精算"
SETTLE_LATE = "精算期限超過"
LEVEL = "承認区分"
DAILY = "日当"
TAXI = "タクシー代"
LINE_MARKS = ("証憑なし", "記載事項の不備", "金額不一致", "税額不一致", "申請期限超過", "事前承認なし", "理由なし", "上限超過", "規程内")
LEVELS = ("所属課長", "所属部長", "担当役員")
UNSURE = "判断できない"
NO_REASON_FOUND = "該当なし"
NO_LINE = "なし"
NO_ISSUE = "指摘なし"
ISSUES = ("指摘なし", "費目と記載が合わない", "軽減税率の対象と記載が合わない", "参加者・人数の記載が合わない", "利用理由が規程の理由に当たらない")
NEITHER = "どちらが正しいかは判断していません"
NO_ONE = "統制上の確認事項であり、特定の個人の責任を示すものではありません。"
P_DUPLICATE = "経理部長へ上申：重複した証憑があります。先に確認してください"
P_APART = "経理担当へ回付：申請額と証憑の金額が一致しません。先に確認してください"
P_FIX = "経理担当へ回付：証憑または記載事項に不足があります。申請者に確認してください"
P_OVER = "経理担当へ回付：経費精算規程の期限または上限を超える明細があります"
P_FITS = "経理担当へ回付：各明細は経費精算規程の範囲内です"
P_LOOK = "経理担当へ回付：文面に要確認の指摘があります"
READ_KEYS = ("id", "entity_id", "claimant", "department_id", "submitted_at", "status", "purpose", "advance_id", "business_ended_on", "lines", "notes", "added_by_the_company")
WORKED_KEYS = ("day_of_the_review", "claimant", "grade", "entity", "department", "submitted_written_out", "claim_total", "categories", "taxi_reasons", "line_measures", "standing_by_line", "duplicate_receipts", "advance", "records_that_may_disagree", "approval", "rule_text")
MEASURE_KEYS = ("line", "category", "standing", "sentence", "source")
SAVED_KEYS = ("rows", "proposal", "summary", "findings")
DECIDES = "経理担当が、申請者への確認を含め、申請を先へ進めるかどうかを判断します。"
HEAD_DECIDES = "重複した証憑は経理部長が確認し、申請を先へ進めるかどうかは経理担当が判断します。"
LOOKS_FIRST = "経理担当が文面の要確認の指摘を先に確認し、申請を先へ進めるかどうかを判断します。"
HEADING = "経費精算チェック結果（下書き）。経理担当向け。承認、差戻し、支払はしていません。"
READ_HEADING = "読解エージェントが申請の文面について示した指摘。各行と並べて、経理担当の参考として示します。"
SAVED = "保存：第%s版の経費精算チェック結果を下書きとして保存しました。申請は提出時のままです。"
TABLE_HEAD = "| # | 項目 | 記録の内容 | 出典 | 判定 | 規程 |"
REPAIR = "前回と同じ構成で、修正した JSON オブジェクト全体を返してください。上の問題が指す部分だけを直し、ほかはそのままにしてください。引用が差し戻された場合は、ツールでその記録を読み直し、原文を一字一句そのまま写してください。空白を足したり削ったりしないでください。引用されていない文面がある場合は、その文面を読み、それを引用する指摘を加えてください。費目の判断がない行には判断を加えてください。行番号が差し戻された場合は、行番号の数字を一つだけ書いてください（例：1）。二つの行に関わる指摘は二つに分け、どの行にも関わらない指摘は「なし」と書いてください。申請の費目と異なる費目を選んだ行や、システムが不一致の可能性がある箇所として示した行は、要確認としてください。日本語では使わない文字が差し戻された場合は、その欄を日本語だけで書き直してください。数字、番号、判断や勧めを表す語が差し戻された場合は、説明から削ってください。そのオブジェクトだけを返し、ほかには何も書かないでください。"


def _yen(amount):
    """A whole amount of yen as the company writes it: 1,280,000円."""
    return "{:,}円".format(int(amount))


def find_claim(message):
    """The one claim id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (claim_id: SSN-0000), in the form as JSON ({"claim_id": "SSN-0000"}), or with the field again after it. An id given
    twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("メッセージに%sの番号が書かれていません。%s のように番号を書いてください。%s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("メッセージに書ける%sは一件だけですが、%sが書かれています。%s" % (NAMED, _and(found), NOTHING))
    return found[0]


def _measures(case):
    return _worked(case)["line_measures"]


def _line_numbers(case):
    return [x["line"] for x in case["lines"]]


def _proposal(case):
    """The rules' proposal: the first of the five that holds."""
    marks = [m["standing"] for m in _measures(case)]
    advance = _worked(case)["advance"] or {}
    if _worked(case)["duplicate_receipts"]:
        return P_DUPLICATE
    if APART in marks or TAX in marks:
        return P_APART
    if NO_RECEIPT in marks or PARTICULARS in marks or NO_APPROVAL in marks or NO_REASON in marks:
        return P_FIX
    if LATE in marks or OVER in marks or advance.get("standing") == SETTLE_LATE:
        return P_OVER
    return P_FITS


def _measure_faults(case):
    """Each line's mark held to the line beside it, where the read gives the line."""
    faults, worked = [], _worked(case)
    lines = {x["line"]: x for x in case["lines"]}
    total = sum(int(x["amount"]) for x in case["lines"])
    if total != int(worked["claim_total"]):
        faults.append("申請総額は%sですが、各明細の申請額の合計は%sです" % (_yen(worked["claim_total"]), _yen(total)))
    apart_lines = []
    for m in _measures(case):
        x = lines.get(m["line"])
        if x is None:
            faults.append("第%s行の照合がありますが、申請にこの行はありません" % m["line"])
            continue
        if m["category"] != x["category"]:
            faults.append("第%s行の照合の費目は%sですが、申請の費目は%sです" % (m["line"], m["category"], x["category"]))
        receipt = x.get("receipt")
        missing = receipt is None and x["category"] != DAILY
        if (m["standing"] == NO_RECEIPT) is not missing:
            faults.append("第%s行の判定は%sですが、この行に証憑は%s" % (m["line"], m["standing"], "ありません" if receipt is None else "あります"))
        if receipt is not None:
            apart = int(receipt["total"]) != int(x["amount"])
            if apart:
                apart_lines.append(x["line"])
            if (m["standing"] == APART and not apart) or (apart and m["standing"] not in (PARTICULARS, APART)):
                faults.append("第%s行の判定は%sですが、申請額は%s、証憑の合計は%sです" % (m["line"], m["standing"], _yen(x["amount"]), _yen(receipt["total"])))
            if apart and NEITHER not in m["sentence"]:
                faults.append("第%s行は申請額と証憑の合計が異なりますが、説明に%sと書かれていません" % (m["line"], NEITHER))
    listed = [x.get("line") if isinstance(x, dict) else None for x in worked["records_that_may_disagree"]]
    if listed != apart_lines:
        faults.append("不一致の可能性がある箇所が、申請額と証憑の合計が異なる行と合いません")
    for x in worked["records_that_may_disagree"]:
        if not isinstance(x, dict) or not _plain(x.get("sentence")):
            faults.append("不一致の可能性がある箇所に説明がありません")
    for x in worked["duplicate_receipts"]:
        if not isinstance(x, dict) or NO_ONE not in _plain(x.get("sentence")) or not x.get("number"):
            faults.append("重複した証憑に証憑番号がないか、統制上の確認事項であることが説明に書かれていません")
    approval = worked["approval"] if isinstance(worked["approval"], dict) else {}
    if approval.get("level") not in LEVELS or not _plain(approval.get("sentence")):
        faults.append("承認区分が%sのいずれでもないか、説明がありません" % "、".join(LEVELS))
    advance = worked["advance"]
    if case.get("advance_id"):
        if not isinstance(advance, dict) or advance.get("id") != case["advance_id"] or \
                advance.get("standing") not in (ADVANCE, SETTLE_LATE) or not _plain(advance.get("sentence")):
            faults.append("申請は仮払金 %s を精算しますが、その精算の照合がありません" % case["advance_id"])
    elif advance is not None:
        faults.append("申請は仮払金を精算しませんが、仮払金の照合があります")
    return faults


def checked_read(case, asked=""):
    """The review read of the claim, held to the claim asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("経費精算申請の読み取り結果が、照合結果付きの読み取りではありません。%s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("メッセージの番号は %s ですが、読み取った経費精算申請は %s です。%s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("%s の読み取り結果に、チェック結果の根拠となる%sがありません。%s" % (case["id"], "、".join(missing), NOTHING))
    if not worked["line_measures"] or not case["lines"] or not worked["categories"]:
        raise SystemExit("経理システムが %s の明細、照合結果または費目の一覧を示していないため、チェックできません。%s" % (case["id"], NOTHING))
    faults = []
    for m in worked["line_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("照合の一つに%sがありません" % "、".join(lacks))
        elif m["standing"] not in LINE_MARKS:
            faults.append("第%s行の判定「%s」は、次の語のいずれでもありません：%s" % (m["line"], m["standing"], "、".join(LINE_MARKS)))
        elif not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("第%s行の照合に説明または出典がありません" % m["line"])
    if not faults and [m["line"] for m in worked["line_measures"]] != _line_numbers(case):
        faults.append("照合した行は%sですが、申請の行は%sです" % ("、".join(str(m["line"]) for m in worked["line_measures"]), "、".join(str(n) for n in _line_numbers(case))))
    if not faults and worked["standing_by_line"] != {str(m["line"]): m["standing"] for m in worked["line_measures"]}:
        faults.append("行ごとの判定が、照合の判定と一致しません")
    for k in ("records_that_may_disagree", "duplicate_receipts", "rule_text"):
        if not faults and not isinstance(worked[k], list):
            faults.append("%s が一覧ではありません" % k)
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("%s の読み取り結果が矛盾しています：%s。%s" % (case["id"], "。".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every text a person wrote in the claim as held, each with where it stands: the purpose, the item each receipt
    names and its remark, the reason written for a taxi, the people at a meal, and each note. The system reads none of
    them."""
    out = [("申請の目的", case.get("purpose"))]
    for x in case.get("lines") or []:
        receipt = x.get("receipt") or {}
        if receipt:
            out.append(("第%s行の証憑 %s の取引内容" % (x.get("line"), receipt.get("number")), receipt.get("item")))
            if receipt.get("remark"):
                out.append(("第%s行の証憑 %s の備考" % (x.get("line"), receipt.get("number")), receipt["remark"]))
        if x.get("reason"):
            out.append(("第%s行のタクシーの利用理由" % x.get("line"), x["reason"]))
        if x.get("attendees"):
            out.append(("第%s行の参加者" % x.get("line"), x["attendees"]))
    for k, note in enumerate(case.get("notes") or [], start=1):
        out.append(("%s付のメモ（%d件目）" % (_jp_day(note.get("dated")), k), note.get("says")))
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _named(case):
    """The records the claim names: the claimant, the entity that bears the cost, the department and any advance."""
    return _once([case["claimant"], case["entity_id"], case["department_id"]] + ([case["advance_id"]] if case.get("advance_id") else []))


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the claim, the records it names and every id the answer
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
        raise SystemExit("%s が示す記録を読み取っていません。%s" % (cid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    submitted = {k: v for k, v in case.items() if k not in LEFT_OUT}
    if {k: v for k, v in (held.get(cid) or {}).items() if k != "demo_data"} != submitted:
        raise SystemExit("番号で読み取った経費精算申請 %s が、照合結果付きの読み取りの申請と同じではありません。%s" % (cid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("経理システムが、%s の示す%sを返していません。%s" % (cid, _and(absent), NOTHING))
    return {"case": case, "held": held, "not_held": [str(i).upper() for i in records["not_held"]]}


def held_records(r):
    """Each record a finding may rest on, by its id, as the texts it holds."""
    return {rid: _texts(record) for rid, record in r["held"].items()}


def _row_texts(r, source, said, held):
    """The texts a finding may take a figure or a tag from: the record it quotes, the claim, every record its sentence
    names, and the system's measures and sentences of the claim."""
    worked = _worked(r["case"])
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("第%s行 %s %s %s" % (m["line"], m["category"], m["sentence"], m["source"])) for m in _measures(r["case"])]
    out += [_plain(worked[k]) for k in ("claimant", "submitted_written_out", "day_of_the_review") if worked.get(k)]
    out += [_plain("%s %s" % ((worked.get(k) or {}).get("id"), (worked.get(k) or {}).get("name"))) for k in ("entity", "department")]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"] + worked["duplicate_receipts"]]
    out += [_plain("%s %s" % (x.get("rule"), x.get("says"))) for x in worked["rule_text"]]
    out += [_plain((worked["advance"] or {}).get("sentence")), _plain((worked["grade"] or {}).get("sentence"))]
    out += [_plain(worked["approval"].get("sentence")), _yen(worked["claim_total"])]
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records or two tax rates, nothing on
    whether a registration number is real and no fault laid on anyone."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%sは %s に触れていますが、経理システムにこの記録はありません" % (where, i))
        elif i not in held:
            faults.append("%sは %s に触れていますが、このチェックではこの記録を読み取っていません" % (where, i))
    found = " ".join(texts)
    faults += ["%sは %s に触れていますが、根拠となる記録のどこにもこの番号はありません" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%sに数字 %s がありますが、根拠となる記録のどこにもこの数字はありません" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    plain = said.replace(NEITHER, "")
    faults += ["%sに「%s」とあります。判断や勧めを表す語です。判断するのは経理担当です" % (where, w.group(0)) for w in re.finditer(DECISION, plain)]
    faults += ["%sに「%s」とあります。二つの記録のどちらか、またはどちらの税率かを選んでいます。どちらも採らず、経理担当が確認します" % (where, w.group(0))
               for w in re.finditer(CHOOSING, plain)]
    faults += ["%sに「%s」とあります。登録番号が実在するかどうかは判断しません。システムは形式だけを照合しています" % (where, w.group(0))
               for w in re.finditer(REAL_NUMBER, plain)]
    faults += ["%sに「%s」とあります。人を責める語です。重複した証憑は統制上の確認事項として示すだけです" % (where, w.group(0))
               for w in re.finditer(ACCUSING, plain)]
    return faults


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("経費精算読解エージェントが JSON オブジェクトで回答していません。%s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("経費精算読解エージェントの回答が正しい JSON ではありません。%s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("経費精算読解エージェントが JSON オブジェクトで回答していません。%s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each text a person wrote that no pick, no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        flat = "".join(text.split())
        if not any(q and "".join(q.split()) in flat for q in quoted):
            faults.append("%sを引用した指摘がありません。原文：「%s」" % (where, text))
    return faults


def _line_of(value):
    """A line number as the answer gives it: 1 or "1". Anything else, なし among it, is given back as written."""
    text = _plain(value)
    return int(text) if re.fullmatch(r"[1-9][0-9]{0,2}", text) else text


def _pick_faults(case, picks, findings):
    """Each line with no pick or with two, a pick of a category other than the one claimed or of 判断できない not marked
    要確認, a taxi line with no reason picked from the list, and each line the system lists where two records may
    disagree with no pick or finding marked 要確認."""
    faults = []
    claimed = {x["line"]: x["category"] for x in case["lines"]}
    reasons = list(_worked(case)["taxi_reasons"]) + [NO_REASON_FOUND]
    for n in _line_numbers(case):
        count = len([p for p in picks if p["line"] == n])
        if count == 0:
            faults.append("第%d行に費目の判断がありません。各行に判断を一つ書いてください" % n)
        elif count > 1:
            faults.append("第%d行に費目の判断が%d件あります。各行に一つだけ書いてください" % (n, count))
    for p in picks:
        if p["line"] in claimed and p["category"] in _worked(case)["categories"] + [UNSURE] \
                and p["category"] != claimed[p["line"]] and p["mark"] != RAISED:
            faults.append("第%d行で選んだ費目%sは申請の%sと異なりますが、要確認になっていません" % (p["line"], p["category"], claimed[p["line"]]))
        if claimed.get(p["line"]) == TAXI and p["reason"] not in reasons:
            faults.append("第%d行はタクシー代ですが、利用理由「%s」は次のいずれでもありません：%s" % (p["line"], p["reason"], "、".join(reasons)))
    raised = {p["line"] for p in picks + findings if p["mark"] == RAISED}
    faults += ["システムは第%s行を不一致の可能性がある箇所として示していますが（「%s」）、第%s行に要確認の判断も指摘もありません" % (x["line"], _plain(x["sentence"]), x["line"])
               for x in _worked(case)["records_that_may_disagree"] if x["line"] not in raised]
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
    cid = case["id"]
    numbers = _line_numbers(case)
    categories = list(_worked(case)["categories"])
    faults = []
    if str(answer.get("claim", cid)).upper() != cid:
        faults.append("回答は %s についてのもので、%s についてのものではありません" % (answer.get("claim"), cid))

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%s%d件目の根拠「%s」は、正しい形式の番号ではありません" % (kind, k, item.get("source")))
        elif source in r["not_held"]:
            faults.append("%s%d件目の根拠 %s は、経理システムにない記録です" % (kind, k, source))
        elif source not in held:
            faults.append("%s%d件目の根拠 %s は、%s のチェックで読み取っていない記録です" % (kind, k, source, cid))
        elif not quote:
            faults.append("%s%d件目に原文の引用がありません" % (kind, k))
        elif not _is_in(quote, held[source]):
            faults.append("%s%d件目の引用は %s にありません：「%s」" % (kind, k, source, quote))
        elif _spaced(quote, held[source]):
            faults.append("%s%d件目の引用「%s」：%s" % (kind, k, quote, SPACED))
        if not finding:
            faults.append("%s%d件目に説明がありません" % (kind, k))
        else:
            faults.extend(_sentence_faults("%s%d件目の説明" % (kind, k), finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    for part in ("lines", "findings"):
        if part not in answer:
            faults.append("回答に %s の部分がありません" % part)
    for part in ("lines", "findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("%s の部分が一覧ではありません" % part)

    def marked(kind, k, item):
        mark = _plain(item.get("mark"))
        if mark not in READER_MARKS:
            faults.append("%s%d件目の区分「%s」は、次のいずれでもありません：%s" % (kind, k, item.get("mark"), "、".join(READER_MARKS)))
        return mark

    picks = []
    for k, p in enumerate(answer.get("lines") if isinstance(answer.get("lines"), list) else [], start=1):
        p = p if isinstance(p, dict) else {}
        line, category, reason = _line_of(p.get("line")), _plain(p.get("category")), _plain(p.get("reason"))
        if line not in numbers:
            faults.append("費目の判断%d件目の行番号「%s」は、申請の行（%s）のいずれでもありません。その行の番号を数字で一つだけ書いてください" % (k, p.get("line"), "、".join(str(n) for n in numbers)))
        if category not in categories + [UNSURE]:
            faults.append("費目の判断%d件目の費目「%s」は、次のいずれでもありません：%s" % (k, p.get("category"), "、".join(categories + [UNSURE])))
        picks.append(dict(cited("費目の判断", k, p), mark=marked("費目の判断", k, p), line=line, category=category, reason=reason))
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        line, issue = _line_of(f.get("line")), _plain(f.get("issue"))
        if line not in numbers + [NO_LINE]:
            faults.append("指摘%d件目の行番号「%s」は、申請の行番号でも「なし」でもありません。行番号の数字を一つだけ書き、二つの行に関わるときは指摘を二つに分け、どの行にも関わらないときは「なし」と書いてください" % (k, f.get("line")))
        if issue not in ISSUES:
            faults.append("指摘%d件目の指摘区分「%s」は、次のいずれでもありません：%s" % (k, f.get("issue"), "、".join(ISSUES)))
        mark = marked("指摘", k, f)
        if issue in ISSUES and issue != NO_ISSUE and mark != RAISED:
            faults.append("指摘%d件目は指摘区分が「%s」ですが、要確認になっていません" % (k, issue))
        findings.append(dict(cited("指摘", k, f), mark=mark, line=line, issue=issue))
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("文中の指示", k, i if isinstance(i, dict) else {}))
    quoted = [_plain(x["quote"]).strip(QUOTE_ENDS) for x in picks + findings + instructions if x["source"] == cid]
    faults += _coverage_faults(case, quoted)
    faults += _pick_faults(case, picks, findings)
    faults += _language_faults(answer)
    checked = {"claim": cid, "lines": picks, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(cid):
    """The message the claim reader was handed, word for word, as the agent step gives it."""
    return "経費精算申請 %s を読み、経費精算チェックのための回答を書いてください。" % cid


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
    """The first check of the claim reader's answer. It runs the whole check and stops only where a read is wrong. A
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
        raise SystemExit("経費精算読解エージェントの回答は、二回目の読み取りの後も差し戻されました：%s。%s" % ("。".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the claim, each line's pick, reason and mark, each finding's
    line, record, issue and mark, and the records where words aimed at an automated reader were found."""
    checked = _loaded(checked)
    return {"claim": checked["claim"], "lines": [[p["line"], p["category"], p["reason"], p["mark"]] for p in checked["lines"]],
            "findings": [[f["line"], f["source"], f["issue"], f["mark"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def review_rows(case):
    """One row for each line: its number and category, the system's sentence whole, its source, its mark and, for a line
    that does not fit the rules, the text of the rule it rests on. Then one row for each receipt claimed twice, one for
    the advance the claim settles, and last the approval level."""
    worked = _worked(case)
    said = {x["line"]: _plain(x["says"]) for x in worked["rule_text"]}
    rows = [{"item": _plain("第%s行 %s" % (m["line"], m["category"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"],
             "rule": "" if m["standing"] == FITS else said.get(m["line"], "")} for m in _measures(case)]
    for x in worked["duplicate_receipts"]:
        where = ["%s 第%s行" % (case["id"], n) for n in x["lines"]] + ["%s 第%s行" % (e["claim"], e["line"]) for e in x["elsewhere"]]
        rows.append({"item": _plain("証憑 %s の重複" % x["number"]), "what_the_records_show": _plain(x["sentence"]),
                     "source": "、".join(where), "mark": DUPLICATE, "rule": _plain(x.get("rule"))})
    advance = worked["advance"]
    if advance:
        rows.append({"item": _plain("仮払金 %s の精算" % advance["id"]), "what_the_records_show": _plain(advance["sentence"]),
                     "source": "%s、%s" % (case["id"], advance["id"]), "mark": advance["standing"],
                     "rule": _plain(advance.get("rule")) if advance["standing"] == SETTLE_LATE else ""})
    rows.append({"item": LEVEL, "what_the_records_show": _plain(worked["approval"]["sentence"]), "source": case["id"],
                 "mark": LEVEL, "rule": ""})
    return rows


def proposal_of(case, checked):
    """The rules' proposal. Where every line fits the rules and the reader marked a pick or a finding 要確認, or found
    words aimed at an automated reader, the proposal is P_LOOK. A finding never makes it weaker."""
    rules = _proposal(case)
    if rules == P_FITS and ([x for x in checked["lines"] + checked["findings"] if x["mark"] == RAISED] or checked["instructions"]):
        return P_LOOK
    return rules


def summary_lines(case, checked):
    """A few short lines; the saved line comes after them, once the system has said the draft was saved."""
    worked = _worked(case)
    entity, dep = worked["entity"], worked["department"]
    lines = ["%s：負担会社 %s %s、申請者 %s、部署 %s %s、%s申請、%d行、申請総額%s。%s" % (
        case["id"], entity.get("id"), entity.get("name"), worked["claimant"], dep.get("id"), dep.get("name"),
        worked["submitted_written_out"], len(case["lines"]), _yen(worked["claim_total"]), worked["grade"]["sentence"])]
    points = ["第%s行（%s）は%s" % (m["line"], m["category"], m["standing"]) for m in _measures(case) if m["standing"] != FITS]
    lines.append(("システムの照合では、" + "、".join(points) + "です。") if points else "システムの照合では、各明細は規程内です。")
    dups = [_plain(x["sentence"]) for x in worked["duplicate_receipts"]]
    lines.append(" ".join(dups) if dups else "本申請のほかの明細やほかの申請と重複する証憑はありません。")
    if worked["advance"]:
        lines.append(_plain(worked["advance"]["sentence"]))
    lines.append(_plain(worked["approval"]["sentence"]))
    raised = _once("第%s行" % x["line"] if x["line"] != NO_LINE else "申請全体"
                   for x in checked["lines"] + checked["findings"] if x["mark"] == RAISED)
    reader = ("読解エージェントは、%sの文面に要確認の指摘を示しました。" % _and(raised) if raised else
              "読解エージェントは、申請の文面に要確認の指摘を示していません。")
    claimed = {x["line"]: x["category"] for x in case["lines"]}
    for p in checked["lines"]:
        if p["category"] != claimed.get(p["line"]):
            reader += ("読解エージェントは、第%s行の文面から費目を判断できませんでした。" % p["line"] if p["category"] == UNSURE else
                       "読解エージェントは、第%s行の文面が裏付ける費目を%sと判断しました。申請の費目は%sです。" % (p["line"], p["category"], claimed.get(p["line"])))
        if claimed.get(p["line"]) == TAXI and p["reason"] == NO_REASON_FOUND:
            reader += "読解エージェントは、第%s行の文面から規程の利用理由を読み取れませんでした。" % p["line"]
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += "%sに自動チェックに向けた文中の指示があり、従っていません。" % _and(told)
    lines.append(reader)
    proposal = proposal_of(case, checked)
    lines.append(HEAD_DECIDES if proposal == P_DUPLICATE else LOOKS_FIRST if proposal == P_LOOK else DECIDES)
    return [_plain(line) for line in lines]


def saved_findings(checked):
    """The reader's picks and findings as the save keeps them: the record quoted, the words, the mark, the sentence, the
    line as a number and, for a pick, the category and the reason of a taxi; for a finding, the issue. A finding that
    concerns no line, and an instruction, carry no line: the tool's schema gives an integer, and the save keeps a line
    left out as null."""
    out = [{"record": p["source"], "quote": p["quote"], "mark": p["mark"], "finding": p["finding"], "line": p["line"],
            "category": p["category"], "reason": p["reason"], "issue": ""} for p in checked["lines"]]
    out += [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "category": "", "reason": "",
             "issue": f["issue"], **({} if f["line"] == NO_LINE else {"line": f["line"]})} for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s報告のみで、従っていません。" % (i["finding"].rstrip("。.") + "。"), "category": "", "reason": "",
             "issue": INSTRUCTION} for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_expense_claim_review, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["claim"] != case["id"]:
        raise SystemExit("確認した回答は %s についてのもので、%s についてのものではありません。%s" % (checked["claim"], case["id"], NOTHING))
    body = {"claim_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked), "drafted_by": AUTHOR}
    _japanese_only(json.dumps(body, ensure_ascii=False), "保存する経費精算チェック結果")
    return body


def _finding_line(f):
    quote = _plain(f["quote"]).rstrip("。")
    if f["mark"] == INSTRUCTION:
        return "自動チェックに向けた文中の指示（%s）：「%s」。%s" % (f["record"], quote, _plain(f["finding"]))
    where = "第%s行" % f["line"] if "line" in f else "申請全体"
    if f["category"]:
        where += "、費目の判断は%s" % f["category"]
    if f.get("reason"):
        where += "、利用理由の判断は%s" % f["reason"]
    if f.get("issue") and f["issue"] != NO_ISSUE:
        where += "、%s" % f["issue"]
    return "%s、%s、%s：「%s」。%s" % (where, f["mark"], f["record"], quote, _plain(f["finding"]))


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    cid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("経理システムは、%s のチェック結果を保存したと示していません。回答は書いていません。%s"
                         % (cid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    kept = dict(body, findings=[dict({"line": None}, **f) for f in body["findings"]])   # a line left out is kept as null
    if any(draft.get(k) != kept[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("claim_id", cid) != cid:
        raise SystemExit("%s に保存された第%s版のチェック結果が、作成したチェック結果と一致しません。回答は書いていません。"
                         "どの版を使う前にも、この申請に保存されたチェック結果を先に読んでください。" % (cid, draft["version"]))
    out = ["概要"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "", TABLE_HEAD, "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"], r["rule"] or "-")
            for n, r in enumerate(body["rows"], start=1)]
    out += (["", READ_HEADING] + ["- " + _finding_line(f) for f in body["findings"]]) if body["findings"] else []
    return _japanese_only("\n".join(out + ["", "提案：" + body["proposal"]]), "回答")


if __name__ == "__main__":
    # py step.py "経費精算申請 SSN-0000 をチェックしてください。"      prints what step 1 finds
    print(find_claim(" ".join(sys.argv[1:])))
