"""What a Japanese text must not hold: the tests of the service read every Japanese string it can return through these.

A Chinese-made model can write a Chinese word inside a Japanese document, and the characters give it away when they
are characters no Japanese character set holds. NOT_JAPANESE is the 1,076 most frequent Simplified Chinese characters
of that kind; Hangul is never Japanese either; and every kanji a Japanese company writes can be written in cp932, the
character set Japanese office software reads. The same set is copied, as one string, into the step.py of every agent
of the japan pack (a Code step may not read a file or depend on a codec), and a test holds the copies to this one.
"""

NOT_JAPANESE = (
    "皑蔼爱肮翱袄坝罢摆败颁办绊绑镑谤饱报鲍辈贝钡狈备惫绷甭泵蹦毕毙币闭边编贬变辩辫标鳖别瘪濒滨宾摈饼拨钵"
    "铂驳补财踩惭灿苍舱仓沧厕侧测层查碴诧搀掺馋谗缠铲产阐颤场尝长偿肠畅钞车彻尘陈衬惩诚骋迟驰齿炽宠绸瞅锄"
    "雏础储处传疮闯创锤纯绰词赐聪丛蹿篡窜错带贷单郸掸诞弹挡荡捣岛导邓敌涤递缔颠垫电惦碉叼钓调谍盯钉顶锭订"
    "丢东动栋冻犊读赌镀锻缎兑队对顿钝夺垛躲朵跺剁鹅额讹恶饿尔饵贰发罚阀珐矾钒烦贩饭访纺飞诽废费纷坟奋愤粪"
    "枫锋风疯冯缝讽凤辐抚辅赋负讣妇缚该钙溉秆赣冈刚钢纲岗镐搁鸽阁铬给埂龚宫贡钩购够蛊顾剐观馆惯贯规归龟闺"
    "轨诡贵刽辊滚锅过骇韩焊汉嚎阂鹤贺轰鸿红壶唬护户哗华话怀欢环还缓换唤痪焕涣谎挥辉毁贿秽烩汇讳诲绘荤浑获"
    "货祸击积饥讥鸡姬绩缉辑级挤蓟剂济计记际继纪夹荚颊贾钾驾歼监坚笺间艰缄茧检硷拣捡简俭槛鉴贱见键舰剑饯渐"
    "溅涧浆桨奖讲酱浇骄娇搅铰矫侥饺缴绞轿较阶节洁结诫紧锦仅谨进劲荆鲸经颈镜痉竞净纠驹举锯剧鹃绢觉诀绝钧军"
    "骏凯颗课啃垦恳抠库裤垮挎块侩宽矿旷亏岿窥馈溃扩阔赖蓝栏拦篮阑兰澜谰揽览懒缆烂滥捞劳涝乐镭垒类篱鲤丽厉"
    "砾历沥俩联莲连镰涟敛脸链炼练辆谅疗辽撂镣猎临邻鳞赁龄铃领馏龙聋咙笼垄拢陇搂篓卢颅庐掳卤虏鲁赂录陆驴吕"
    "铝侣缕虑氯滤绿峦挛孪滦抡轮伦仑沦纶论萝罗逻锣箩骡骆络妈玛码蚂马骂吗买卖迈瞒馒满谩锚铆贸酶镁门闷们锰醚"
    "谜觅幂绵缅庙灭悯闽鸣铭谬谋亩呐钠纳氖难挠脑恼闹馁拟腻撵酿鸟聂啮镊镍柠狞拧泞钮纽脓浓农疟诺鸥沤啪趴盘乓"
    "庞耪呸赔喷鹏骗飘频贫乒评泼颇铺谱沏脐齐骑岂讫牵扦钎铅签谦钱钳谴堑枪呛墙蔷强抢锹桥乔侨翘窍钦亲轻氢倾氰"
    "顷请庆琼穷趋驱龋颧权醛劝鹊让饶扰绕热韧认纫绒软锐闰润萨鳃赛叁伞丧骚扫涩杀纱啥筛删闪陕赡缮墒伤赏烧绍赊"
    "摄慑设绅审婶肾绳胜师狮诗时蚀实识驶势释饰视试兽输书赎术树竖帅谁顺说硕烁丝饲耸怂颂讼诵擞苏诉肃虽绥岁孙"
    "损缩琐锁獭挞酞态摊贪瘫滩坛谭谈叹汤烫绦讨腾誊锑题屉贴铁厅烃酮铜捅统偷头秃图团颓蜕鸵驮驼椭顽烷韦违围为"
    "潍维苇伟伪纬谓卫闻纹稳问嗡挝蜗涡窝呜钨乌污诬芜坞雾务误矽锡牺烯袭习铣戏细虾辖锨鲜纤贤衔闲显险现县馅宪"
    "线厢镶乡详项萧嚣销晓啸协胁谐谢锌兴锈绣须许绪续轩悬选癣绚勋询寻驯训讯逊压鸦鸭哑亚讶阉盐严颜阎艳厌砚谚"
    "验鸯杨扬疡样摇尧谣药爷页业铱颐遗仪蚁艺亿忆义诣议谊译绎荫银饮隐樱婴鹰应缨莹萤营荧蝇赢颖哟拥痈优忧邮铀"
    "诱榆舆俞鱼渔娱屿语喻狱预驭鸳辕员圆缘远约跃钥阅郧陨蕴酝晕砸杂载攒暂赞赃脏凿枣责择则泽贼赠喳轧铡闸栅诈"
    "斋债盏斩辗崭栈战绽张涨帐账胀赵蛰辙锗这贞针侦诊镇阵挣睁狰帧郑证织职执值纸挚掷帜质钟终肿诌轴皱骤诸诛烛"
    "贮铸驻专砖转赚桩妆锥赘坠缀谆浊兹资渍综总纵邹揍诅组钻"
)
HANGUL = ((0xAC00, 0xD7AF), (0x1100, 0x11FF), (0x3130, 0x318F))
KANJI = ((0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF), (0x20000, 0x2FFFF))


def _in(ch: str, ranges) -> bool:
    return any(low <= ord(ch) <= high for low, high in ranges)


def not_japanese(text: str) -> list:
    """The characters of a text that a Japanese text does not hold, once each, in the order they stand: a character
    of NOT_JAPANESE, a Hangul letter, or a kanji that cp932 cannot write."""
    found = []
    for ch in str(text):
        bad = ch in NOT_JAPANESE or _in(ch, HANGUL)
        if not bad and _in(ch, KANJI):
            try:
                ch.encode("cp932")
            except UnicodeEncodeError:
                bad = True
        if bad and ch not in found:
            found.append(ch)
    return found
