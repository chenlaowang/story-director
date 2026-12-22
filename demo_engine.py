"""演示模式引擎：未配置 API Key 时，提供严格遵循《老白故事课》的全 7 步互动体验。"""

from typing import Any, Dict, List
from principles import SIXTEEN_QUESTIONS


def get_demo_options(session: Dict[str, Any], step: str, scene_index: int = 0) -> Dict[str, Any]:
    is_zhihu = (session.get("platform") or "zhihu") == "zhihu"

    if step == "seed":
        return {
            "is_demo": True,
            "tip": "（演示模式）先选一个让你自己兴奋、一句话能说清矛盾的故事核！",
            "options": [
                {
                    "id": "seed-1",
                    "title": "《母亲留下的第三把钥匙》" if is_zhihu else "《深夜外卖备注：千万别按四楼门铃》",
                    "source_type": "生活观察 · 亲情悬疑" if is_zhihu else "命题限制 · 规则悬疑",
                    "hook_type": "好奇型 + 困境型",
                    "one_liner": (
                        "总以为母亲偏心的精算师女儿，葬礼后收到一把不知开哪扇门的铜钥匙，却顺藤摸瓜撞见母亲隐瞒二十年的“第二份人生”。"
                        if is_zhihu
                        else "急需手术费的夜班骑手连续三晚接到同一张高价急单，却发现收货人姓名竟是他三年前失踪的妹妹。"
                    ),
                    "reader_emotion": "前虐后燃、信息差反转、克制催泪" if is_zhihu else "窒息紧张、规则智斗、高燃逆转",
                    "conflict_seed": "大姐要立刻卖老屋抵债，主角必须在过户前查清真相。" if is_zhihu else "超时扣款失踪，遵守备注却会错过救妹妹的唯一窗口。",
                },
                {
                    "id": "seed-2",
                    "title": "《年终奖八百块，我把核心账本还给了客户》" if is_zhihu else "《重生订婚宴，我当众抢走了恶女剧本》",
                    "source_type": "社会事件 · 职场博弈" if is_zhihu else "类型杂交 · 脑洞爽文",
                    "hook_type": "对弈型 + 钓鱼型",
                    "one_liner": (
                        "背锅五年的首席审计发现期权早被悄悄转走，决定用一场合法审计把整个管理层拖上谈判桌。"
                        if is_zhihu
                        else "被设计净身出户的文物修复师回到订婚宴前半小时，意外能听见所有宾客对一件古董的“真话”。"
                    ),
                    "reader_emotion": "不公正待遇引发强烈代偿、冷静反杀" if is_zhihu else "节奏飞起、降维打击、密集爽点",
                    "conflict_seed": "对手用行业封杀威胁，主角必须在竞业生效前完成证据闭环。" if is_zhihu else "直接掀桌会被当疯子，必须在落槌前让黑手自吞假货。",
                },
                {
                    "id": "seed-3",
                    "title": "《替身合同到期那天，老板求我别治他的失眠》" if is_zhihu else "《全家把我卖给盲眼大佬冲喜，三天后他求我当家》",
                    "source_type": "执念白日梦 · 都市情感" if is_zhihu else "执念反差 · 甜爽反转",
                    "hook_type": "钓鱼型 + 对弈型",
                    "one_liner": (
                        "假扮亡妻声音哄富豪入睡的配音演员，在合约最后七天录到一段证明“亡妻根本没死”的通话。"
                        if is_zhihu
                        else "被原生家庭当筹码的会计女孩嫁入豪门，却发现“失明”丈夫一直装瞎查内鬼，两人被迫结盟。"
                    ),
                    "reader_emotion": "禁忌张力、层层反转、清醒独立" if is_zhihu else "先抑后扬、双强互试、糖里带刀",
                    "conflict_seed": "交出录音拿钱走人，还是揭穿真相避免成为下一个目标。" if is_zhihu else "穿帮就得死，亲爸还在门外举着话筒等敲诈。",
                },
                {
                    "id": "seed-4",
                    "title": "《同学聚会晒存款，我结清了班长的救命账单》" if is_zhihu else "《我绑定真话系统，却在最虚伪的豪门当管家》",
                    "source_type": "生活观察 · 世情反转" if is_zhihu else "脑洞限制 · 轻喜打脸",
                    "hook_type": "对弈型 + 信息差" if is_zhihu else "有趣抓手 + 对弈型",
                    "one_liner": (
                        "曾被全班诬陷“偷班费”的返乡修理工，十年后在聚会上发现诬陷他的人正求他签拆迁同意书。"
                        if is_zhihu
                        else "靠察言观色活命的金牌管家，被迫每晚对主人说一句刺骨真话，否则记忆倒退一天。"
                    ),
                    "reader_emotion": "十年压抑后的体面清算、有余味" if is_zhihu else "荒诞好笑、爽点密集、层层揭伪善",
                    "conflict_seed": "本只想拿回清白，却发现当年真正拿钱的人是最护着他的旧友。" if is_zhihu else "真话越狠越接近老爷子死因，必须体面递刀。",
                },
            ],
        }

    if step == "engine":
        return {
            "is_demo": True,
            "tip": "（演示模式）五问查发动机，规定情境查“这辆车开在哪条路上”。",
            "options": [
                {
                    "id": "eng-a",
                    "label": "方案 A · 冷静清算型（高智商对弈）",
                    "five_questions": {
                        "protagonist": "林砚，31岁资深精算/审计师。数据能力极强，却习惯用“不算感情只算账”保护自己。",
                        "goal": "72 小时过户期限前，查清关键信物背后的秘密账户与原始记录，阻止恶意低价转让。",
                        "obstacle": "个人（精明霸道的既得利益者）+ 环境（公证漏洞与倒计时）+ 内心（害怕被亲情/信任再次抛弃）。",
                        "stakes": "关系死亡 + 自我认同死亡：不仅真相永久被抹，赖以生存的“算清账就不受伤”信念彻底崩塌。",
                        "why_now": "公证处今日下达最后通牒，买家与对手已在门框贴上交接通知，明早九点即刻过户。",
                    },
                    "situation": "梅雨季的窄小客厅/会议室，众目睽睽下的旧账与权力差；称呼、座位处处带刺。",
                    "likability": {
                        "injustice": "守夜扛责的是主角，当众分配利益时却被嫌“多事”。",
                        "save_the_cat": "临走前默默把受伤的旧猫/被牵连的小辈先安置妥当。",
                        "competence": "一眼算出对方债务清单里三处重复计息的假账。",
                    },
                    "three_layers": {
                        "event": "能否在 72 小时内夺回秘密并揭穿假账？",
                        "emotion": "纠缠多年的误解与亏欠，能否真正和解？",
                        "theme": "继续信“算清得失才不被伤害”，还是学会“允许不完美与托付”？",
                    },
                },
                {
                    "id": "eng-b",
                    "label": "方案 B · 狠辣反杀型（极致情绪代偿）",
                    "five_questions": {
                        "protagonist": "沈念，29岁顶尖合规顾问，外柔内刚、极擅长细节留痕，弱点是太看重体面。",
                        "goal": "今晚八点大会前拿到原始底稿，当众推翻伪造签字并收回属于自己的份额。",
                        "obstacle": "权威对手（表面温柔实则操控全场）+ 制度（审核全在对方手中）+ 内心（掀桌将背负社死骂名）。",
                        "stakes": "社会性死亡 + 梦想死亡：十年心血归零，被钉死在行业黑名单上。",
                        "why_now": "对手刚把盖好假章的追责函发进全员大群，限今晚八点前签字认罪。",
                    },
                    "situation": "灯火通明的长桌会场，道德绑架与众口一词的围猎。",
                    "likability": {
                        "injustice": "替对方扛最脏的活，出事第一秒却被推出当替罪羊。",
                        "save_the_cat": "火烧眉毛仍帮吓哭的实习生删掉会被牵连的消息。",
                        "competence": "当场用三个时间戳撕开对方谎言的第一道口子。",
                    },
                    "three_layers": {
                        "event": "能否今晚八点前绝地翻盘、保住清白？",
                        "emotion": "曾经信任的导师/家人，到底有没有一刻把她当自己人？",
                        "theme": "继续靠忍让换“体面”，还是亲手砸碎伪善规则、长出獠牙？",
                    },
                },
                {
                    "id": "eng-c",
                    "label": "方案 C · 悬疑双刃型（危机不断加码）",
                    "five_questions": {
                        "protagonist": "周明屿，27岁旧物修复师，观察力惊人却因三年前的失误长期失眠内疚。",
                        "goal": "顺着信物线索找回被抹去的原始记录，救出唯一知情人。",
                        "obstacle": "熟人伪装的幕后操控者抢先半拍 + 证据每晚减少 + 怀疑当年祸事是自己造成的。",
                        "stakes": "人身自由/身体死亡 + 关系死亡：失手则知情人消失、自己成替罪人。",
                        "why_now": "匿名包裹昨晚送达，里面装着本该三年前烧毁的一半旧照片。",
                    },
                    "situation": "停电楼道与潮湿储藏室，双方各藏秘密却装作毫不知情。",
                    "likability": {
                        "injustice": "替真正过错方背了三年黑锅，还遭背后指点。",
                        "save_the_cat": "深夜淋雨也先帮楼下独居老人修牢窗户插销。",
                        "competence": "仅凭折痕与受潮边缘判断寄件人住在本楼三层以内。",
                    },
                    "three_layers": {
                        "event": "能否在期限前揭开真相、脱身保命？",
                        "emotion": "三年前疏远/失踪的那个人，还能不能重逢？",
                        "theme": "继续躲在愧疚里逃避，还是承认局限、扛起眼前选择？",
                    },
                },
            ],
        }

    if step == "spine":
        return {
            "is_demo": True,
            "tip": "（演示模式）高潮前至少两次「成功转折」：推翻预期、带来快痛感、开辟新方向！",
            "options": [
                {
                    "id": "spine-a",
                    "label": "走势 A · 稳健反杀流（经典强爽感）",
                    "description": "狠狠受压蓄怒 → 40%付费卡点假胜遇伏 → 谷底二次翻面 → 亮底牌三层同爆。",
                    "five_beats": [
                        {"beat": "1 平衡被打破", "content": "开场遭不公压迫，意外拿到关键信物，被迫下场。"},
                        {"beat": "2 行动遇纠葛", "content": "主动取证初尝小胜，却撞上对手精心布下的假局。"},
                        {"beat": "3 危机到谷底", "content": "盟友反水或证据被毁，最珍视之物被夺，旧招破产。"},
                        {"beat": "4 高潮直面解决", "content": "放弃旧执念、付出真实代价，引爆早已埋下的底牌。"},
                        {"beat": "5 结局余味", "content": "对手自食其果，主角带着新信念离场，似而不同。"},
                    ],
                    "abcd": {
                        "A": "起：主角长期忍让克制，习惯用算账/妥协换安稳。",
                        "B": "承：突发事件逼主角出手调查，拿到看似稳赢的证据。",
                        "C1": "转一（付费卡点）：证据竟然是对手故意放出的诱饵，反将主角架上绝路。",
                        "C2": "转二（谷底惊变）：被迫查另一条隐线，却发现真相与原先认知完全相反。",
                        "D": "合：主角放下原本执念，用新选择完成清算与和解，回扣开场。",
                    },
                    "paywall_hint": "第 4 场结尾（约 40%）：刚以为赢定了，对手微笑着拿出反证把主角推上悬崖。",
                    "emotion_curve": [
                        {"stage": "开场", "label": "隐忍失衡", "value": -10},
                        {"stage": "激励", "label": "被迫入局", "value": -45},
                        {"stage": "试探", "label": "初获线索", "value": 20},
                        {"stage": "卡点", "label": "假胜遇伏", "value": 40},
                        {"stage": "逼近", "label": "反扑加压", "value": -55},
                        {"stage": "谷底", "label": "一无所有", "value": -90},
                        {"stage": "转机", "label": "顿悟新选", "value": -15},
                        {"stage": "高潮", "label": "三层同爆", "value": 95},
                        {"stage": "余味", "label": "似而不同", "value": 60},
                    ],
                },
                {
                    "id": "spine-b",
                    "label": "走势 B · 高能双反转（悬疑烧脑流）",
                    "description": "以为揪出凶手 → 中点推翻定性 → 谷底二次反转揭示真正动机，后劲极强。",
                    "five_beats": [
                        {"beat": "1 平衡被打破", "content": "反常事件与倒计时齐至，被迫与不可信之人合作。"},
                        {"beat": "2 行动遇纠葛", "content": "顺明线抓“恶人”，得手瞬间发现时间线根本对不上。"},
                        {"beat": "3 危机到谷底", "content": "被自己推进的局反噬，唯一信任的关系撕裂。"},
                        {"beat": "4 高潮直面解决", "content": "将计就计公开对局，揭开第二层隐秘并担代价。"},
                        {"beat": "5 结局余味", "content": "一个安静细节揭示当年未被说出口的温柔或寒意。"},
                    ],
                    "abcd": {
                        "A": "起：主角带着明确执念与偏见重返旧局。",
                        "B": "承：步步设局逼对方露馅，暗中收齐铁证。",
                        "C1": "转一（中点翻盘）：铁证摊开，上面签的名字竟然是主角自己当年的笔迹。",
                        "C2": "转二（灵魂黑夜）：怀疑所有记忆时，在一件旧物上发现伪造痕迹。",
                        "D": "合：当众拆穿真正布局者，坦然担责走出阴影。",
                    },
                    "paywall_hint": "第 4 场结尾（约 42%）：铁证翻开的一瞬，签名竟是主角自己的笔迹。",
                    "emotion_curve": [
                        {"stage": "开场", "label": "冷峻入场", "value": 0},
                        {"stage": "激励", "label": "旧案重燃", "value": -35},
                        {"stage": "推进", "label": "逼近目标", "value": 30},
                        {"stage": "卡点", "label": "自证陷阱", "value": -65},
                        {"stage": "加压", "label": "信任破裂", "value": -40},
                        {"stage": "谷底", "label": "真相崩塌", "value": -95},
                        {"stage": "觉醒", "label": "发现旧物", "value": 10},
                        {"stage": "高潮", "label": "终极反转", "value": 90},
                        {"stage": "余味", "label": "余音绕梁", "value": 50},
                    ],
                },
                {
                    "id": "spine-c",
                    "label": "走势 C · 代价成长流（催泪余味向）",
                    "description": "赢了所有理、算清所有账，却在最痛一刻懂了最珍贵的东西不需要赢。",
                    "five_beats": [
                        {"beat": "1 平衡被打破", "content": "细小裂痕被撕开，带着防御被迫收拾烂摊子。"},
                        {"beat": "2 行动遇纠葛", "content": "用老办法强硬推进，越推进关系越冷、误会越深。"},
                        {"beat": "3 危机到谷底", "content": "赢下表面争夺那一刻，却永远失去最在意的人。"},
                        {"beat": "4 高潮直面解决", "content": "极安静的抉择中主动放弃执念，做出前所未有的行动。"},
                        {"beat": "5 结局余味", "content": "缠绕多年的结终于松开，留一个温暖动作。"},
                    ],
                    "abcd": {
                        "A": "起：把冷漠与算账当铠甲，坚信不先低头就不受伤。",
                        "B": "承：用最理性的手段一步步夺回主导权。",
                        "C1": "转一（情感裂痕）：手段奏效，可最珍视的B线人物失望转身离开。",
                        "C2": "转二（旧物真相）：翻出旧物才懂对方当年笨拙炽热的保护。",
                        "D": "合：亲手放弃最看重的筹码，用笨拙的真心完成成长。",
                    },
                    "paywall_hint": "第 4 场结尾：赢了道理，最在乎的人却平静说“我不要这个家了”。",
                    "emotion_curve": [
                        {"stage": "开场", "label": "冷漠防备", "value": -5},
                        {"stage": "激励", "label": "裂痕撕开", "value": -40},
                        {"stage": "硬扛", "label": "步步占优", "value": 25},
                        {"stage": "卡点", "label": "关系骤裂", "value": -60},
                        {"stage": "追查", "label": "窥见一角", "value": -20},
                        {"stage": "谷底", "label": "彻底失落", "value": -92},
                        {"stage": "破防", "label": "读懂真相", "value": 15},
                        {"stage": "高潮", "label": "克制放手", "value": 85},
                        {"stage": "余味", "label": "热泪微甜", "value": 70},
                    ],
                },
            ],
        }

    if step == "arc":
        return {
            "is_demo": True,
            "tip": "（演示模式）弧光靠两记重拳：第一记戳裂旧信念，第二记用行动诞生新选择。",
            "options": [
                {
                    "id": "arc-a",
                    "label": "弧光 A · 从「算清得失」到「敢于托付」",
                    "first_strike": "第 3–4 场：自以为算准筹码，却被一个反证击裂安全铠甲。",
                    "second_strike": "第 7–8 场：彻底放弃赢下账面利益，亮出软肋换回真正重要的人与真相。",
                    "table": [
                        {"dim": "信念", "start": "算清账就不受伤", "end": "真关系值得冒受伤的风险", "action": "从锁死抽屉到主动交出钥匙/底牌"},
                        {"dim": "情感对象", "start": "把对方当风险源", "end": "看见对方是独立会痛的人", "action": "从替对方决定到伸手问“你想怎么走”"},
                        {"dim": "底线/代价", "start": "绝不能失控丢脸", "end": "愿为公正与所爱承担失控", "action": "亲手放弃稳赚的名利份额"},
                    ],
                    "opponent_mirror": "对手是主角旧信念的黑暗极化版——把一切明码标价，比主角更冷更狠。",
                    "b_story": "B 线人物有自己独立目标，总用反话戳破“你不是不在乎，你是怕输”。",
                },
                {
                    "id": "arc-b",
                    "label": "弧光 B · 从「体面隐忍」到「自带锋芒」",
                    "first_strike": "第 3 场：再次退让换平静，却换来更肆无忌惮的羞辱与栽赃。",
                    "second_strike": "第 7–8 场：撕碎温顺外壳，冷静狠辣地亲手接管规则。",
                    "table": [
                        {"dim": "信念", "start": "够乖够忍总会被看见", "end": "边界必须靠手里有刀来守", "action": "从默收残局到当众把证据拍在桌上"},
                        {"dim": "情感对象", "start": "迁就讨好怕被抛弃", "end": "只对珍惜自己的人温柔", "action": "果断切断道德绑架关系"},
                        {"dim": "底线/代价", "start": "死守好人标签", "end": "宁背骂名不丢尊严", "action": "高潮主动自曝“不完美”，击碎绑架"},
                    ],
                    "opponent_mirror": "对手同样精通“体面”，但把体面当逼人自证的武器。",
                    "b_story": "肆意清醒的同龄人/小辈，先被主角嫌冲动，关键时刻教会主角说“不”。",
                },
                {
                    "id": "arc-c",
                    "label": "弧光 C · 从「执念翻旧账」到「放下并重生」",
                    "first_strike": "第 4 场：拼命追查的真相，竟然证明自己的执念也伤过无辜。",
                    "second_strike": "第 7–8 场：不再把人生方向盘交给仇人，完成当下责任与宽恕。",
                    "table": [
                        {"dim": "信念", "start": "十倍报复才算活过来", "end": "停止自毁才是真解脱", "action": "留存公正证据但不越线同归于尽"},
                        {"dim": "情感对象", "start": "把身边人当查案工具", "end": "珍惜眼前活生生的人", "action": "关键时刻弃线索先救人"},
                        {"dim": "底线/代价", "start": "为真相可牺牲一切", "end": "守住做人干净底线", "action": "主动放弃非法反杀的捷径"},
                    ],
                    "opponent_mirror": "对手恰恰是没走出来的“另一个主角”。",
                    "b_story": "代表温暖当下生活的配角，提醒主角别为赢昨天弄丢明天。",
                },
            ],
        }

    if step == "climax":
        return {
            "is_demo": True,
            "tip": "（演示模式）高潮从最高点倒推！每件底牌和每个决定都必须在前文公平埋因。",
            "options": [
                {
                    "id": "climax-a",
                    "label": "高潮 A · 宣泄式三层同爆（爽感拉满）",
                    "tone": "宣泄式高潮 · 挣来的酣畅释放",
                    "core_feeling": "积压的所有委屈与不公，在这一刻用铁证与主动选择连本带利讨回来。",
                    "pressure_and_cost": "最后 10 分钟公开场合，主角必须亲手交出软肋才能启动反杀开关。",
                    "active_choice": "拒绝私下和解的诱惑，当众按下公开按钮，亲手完成最后一击。",
                    "three_layers_explosion": {
                        "event": "假账/诡计当众败露，对手彻底失势。",
                        "emotion": "误解消除，B 线关系死里逃生紧紧站在一起。",
                        "theme": "忍让不是美德，清醒自选才是底气。",
                    },
                    "foreshadow_props": [
                        {"prop": "缺角铜钥匙/旧信封", "plant": "第 1 场随手放进大衣内袋", "payoff": "第 8 场成为开启核心凭证的物理钥匙"},
                        {"prop": "留底记账/录音习惯", "plant": "第 2 场被对手嘲笑小题大做", "payoff": "第 8 场卡死时间线漏洞反将一军"},
                        {"prop": "反常口头禅/称呼", "plant": "第 3 场看似闲聊一笔带过", "payoff": "第 7–8 场戳穿伪造证词破绽"},
                    ],
                    "info_gap": "希区柯克式紧张：第 6 场后读者知道主角暗留底牌，屏息看对手踏入圈套。",
                    "ending_image": "开场孤身雨夜攥空盒 → 终场天晴把钥匙放桌上推门走入人群。",
                },
                {
                    "id": "climax-b",
                    "label": "高潮 B · 含蓄式千钧重（余味炸裂）",
                    "tone": "含蓄式高潮 · 越克制越扎心",
                    "core_feeling": "最痛的不是嘶吼打脸，而是极安静的一个动作、一句短话让人破防。",
                    "pressure_and_cost": "所有人以为死局已定；主角选择主动放下争来的筹码。",
                    "active_choice": "亲手归还/删除会伤及无辜的最后筹码，留一个利落新动作。",
                    "three_layers_explosion": {
                        "event": "危机在安静交接瞬间解除，对手失去操控支点。",
                        "emotion": "压抑多年的人终于不再试探，一个眼神和解/告别。",
                        "theme": "放手与成全，才是真正的强大。",
                    },
                    "foreshadow_props": [
                        {"prop": "未寄出的旧车票/收据", "plant": "第 2 场夹在旧本子里", "payoff": "第 8 场揭示对方当年未说出口的保护"},
                        {"prop": "没修好的旧表/门锁", "plant": "第 1 场象征隔阂停滞", "payoff": "第 9 场轻响修好，无声和解"},
                        {"prop": "“随便你”的潜台词", "plant": "第 3 场冷淡回避", "payoff": "第 8 场改成具体短词，千钧重"},
                    ],
                    "info_gap": "角色知观众晚知：安静动作落下那一秒读者恍然拍腿。",
                    "ending_image": "开场两碗冷汤无人动筷 → 终场热气散开：“趁热喝吧。”",
                },
                {
                    "id": "climax-c",
                    "label": "高潮 C · 代价式双翻转（冷冽狠辣）",
                    "tone": "代价式高潮 · 赢了局也伤了心",
                    "core_feeling": "胜利不是廉价童话，正因够狠够真才久久难忘。",
                    "pressure_and_cost": "“两个都想要、两个都会失去”的终极墙角局。",
                    "active_choice": "砍断退路，自损八百彻底击垮对手一千。",
                    "three_layers_explosion": {
                        "event": "对手覆灭，主角全身而退但失去安稳身份。",
                        "emotion": "错付信任回不来，但守住最干净底线。",
                        "theme": "真相必须付出代价，且主角配得上。",
                    },
                    "foreshadow_props": [
                        {"prop": "备用断交/辞职协议", "plant": "第 3 场藏在文件夹底层", "payoff": "第 8 场亲手签下日期终结僵局"},
                        {"prop": "对手送的手表/礼物", "plant": "第 1 场象征虚伪恩情", "payoff": "第 8 场当众摘下归还划清边界"},
                        {"prop": "旧伤疤/弱点", "plant": "第 2 场被对手试探利用", "payoff": "第 8 场主动当饵引对手踩雷"},
                    ],
                    "info_gap": "最后十秒揭晓主角自第 5 场起就在布这盘“弃子局”。",
                    "ending_image": "开场小心翼翼坐长桌末位 → 终场在新窗口给自己倒一杯热茶。",
                },
            ],
        }

    if step == "scenes":
        return {
            "is_demo": True,
            "tip": "（演示模式）每场都要求起点价值 ≠ 终点价值，可随时点「换3种走法」或直接微调。",
            "options": [{"id": "scenes-main", "label": "推荐九场施工表", "scenes": build_demo_scenes(session)}],
        }

    if step == "6_scene":
        scenes = ((session.get("choices") or {}).get("scenes") or {}).get("scenes") or build_demo_scenes(session)
        cur = scenes[scene_index] if 0 <= scene_index < len(scenes) else scenes[0]
        return {
            "is_demo": True,
            "tip": f"（演示模式）已为第 {scene_index + 1} 场准备 3 种新走法。",
            "options": [
                {
                    **cur,
                    "id": f"alt-{scene_index}-a",
                    "label": "走法 A · 加码压迫（冲突拧更紧）",
                    "want": f"{cur.get('want', '')}（且时间窗口骤缩一半）",
                    "obstacle": f"{cur.get('obstacle', '')}；对方已提前封死最容易的退路。",
                    "end_value": "局势骤滑向更险峻的死角（强负面钩子）",
                    "hook": "门外忽然传来不该出现的脚步声，手里东西刚露出一半。",
                },
                {
                    **cur,
                    "id": f"alt-{scene_index}-b",
                    "label": "走法 B · 潜台词暗战（冰山对白 + 无声动作）",
                    "info_action": "表面客气寒暄递水，实则每句都在试探对方底线和昨晚行踪。",
                    "start_value": "看似礼貌平静",
                    "end_value": "双方底牌隐约相撞，撕破一层纸",
                    "hook": "临走对方轻声问了一句旧事——恰恰戳中主角最大秘密。",
                },
                {
                    **cur,
                    "id": f"alt-{scene_index}-c",
                    "label": "走法 C · 意外转向（开辟新方向）",
                    "info_action": "硬碰硬中途惊觉对方其实也在防备第三股力量。",
                    "end_value": "敌友边界动摇，升级为真假同盟",
                    "hook": "对方悄悄塞来纸条：“别信门口的人。”",
                },
            ],
        }

    return {"is_demo": True, "tip": "", "options": []}


def build_demo_scenes(session: Dict[str, Any]) -> List[Dict[str, Any]]:
    target = int(session.get("target_words") or 12000)
    per = max(900, round(target / 9 / 100) * 100)
    props = ((session.get("choices") or {}).get("climax") or {}).get("foreshadow_props") or []
    p1 = props[0]["prop"] if len(props) > 0 else "缺角铜钥匙"
    p2 = props[1]["prop"] if len(props) > 1 else "留底记录"
    return [
        {"index": 0, "title": "第 1 场：开场日常与裂痕", "tag": "开场钩子 · 讨喜三招", "target_words": per, "characters": "主角、核心施压者、旁观亲信", "want": "体面收尾眼前最后一件事", "obstacle": "对方当众制造不公正待遇逼主角低头", "info_action": f"自然埋下{p1}，加一个善意小动作", "start_value": "隐忍平静（≈0）", "end_value": "平衡砸碎，被迫应战（-45）", "hook": "一条不该发给他的消息突然弹在屏幕上。", "beats": [{"stage": "起拍", "action": "300字内切入冲突边缘"}, {"stage": "承拍", "action": "旁观起哄施压"}, {"stage": "转拍", "action": "反常克制但令人心凉的动作"}, {"stage": "收拍", "action": "信物/消息出现，倒计时开始"}]},
        {"index": 1, "title": "第 2 场：激励事件与第一次决定", "tag": "正式入局 · 倒计时", "target_words": per, "characters": "主角、知情配角", "want": "查清对方为何挑今天动手", "obstacle": "时间紧、旧人闭口、外围被打点", "info_action": f"展示专业本事，埋下{p2}习惯", "start_value": "犹豫观望（-20）", "end_value": "退路封死主动入局（-35）", "hook": "角落里发现一份日期对不上的旧凭证。", "beats": [{"stage": "起拍", "action": "找知情人试探"}, {"stage": "承拍", "action": "用细节拆穿托辞"}, {"stage": "转拍", "action": "对手同步封死退路"}, {"stage": "收拍", "action": "迈出回不了头的第一步"}]},
        {"index": 2, "title": "第 3 场：第一记重拳与旧招试探", "tag": "第一记转折 · 信念受裂", "target_words": per, "characters": "主角、B线人物、眼线", "want": "用老办法独自拿到关键证据", "obstacle": "旧招首次失灵，B线戳破逃避", "info_action": "展现 B 线独立目标与碰撞", "start_value": "笃信老办法（+15）", "end_value": "旧信念出现裂缝（-30）", "hook": "对手早已带人等在下一个路口。", "beats": [{"stage": "起拍", "action": "独自行动推开 B 线"}, {"stage": "承拍", "action": "B 线反击不愿当工具人"}, {"stage": "转拍", "action": "线索突断老办法落空"}, {"stage": "收拍", "action": "分歧中被迫联手"}]},
        {"index": 3, "title": "第 4 场：中点博弈与假胜利陷阱", "tag": "★ 付费卡点 · 40%悬崖", "target_words": per + 200, "characters": "主角、核心对手、众人", "want": "亮证据赢下第一回合", "obstacle": "对手反手借力打力更狠反杀", "info_action": "最后 200 字抛出惊人信息差翻面", "start_value": "胜券在握（+40）", "end_value": "假胜瞬崩跌入深渊（-65）", "hook": "对方微笑翻开底纸：“你真以为只有我在撒谎？”", "beats": [{"stage": "起拍", "action": "当众甩出证据"}, {"stage": "承拍", "action": "对手装弱反咬"}, {"stage": "转拍", "action": "抛出反证一秒翻盘"}, {"stage": "收拍", "action": "众人眼神剧变，章尾定格"}]},
        {"index": 4, "title": "第 5 场：新轨道下的潜流调查", "tag": "成功转折后 · 局势升级", "target_words": per, "characters": "主角、B线人物", "want": "核实中点反转找出破绽", "obstacle": "名声受损、只剩最后 24 小时", "info_action": "埋入第 3 件细节伏笔，A/B 线互改", "start_value": "混乱怀疑（-50）", "end_value": "抓到破绽重燃方向（+10）", "hook": "时间差指向从没怀疑过的第三处地点。", "beats": [{"stage": "起拍", "action": "短暂喘息自我怀疑"}, {"stage": "承拍", "action": "B 线带来关键刺激"}, {"stage": "转拍", "action": "盯住被忽略的时间漏洞"}, {"stage": "收拍", "action": "连夜冒风险核实"}]},
        {"index": 5, "title": "第 6 场：盟友裂缝与坏人逼近", "tag": "高压围剿 · 冲突升级", "target_words": per, "characters": "主角、B线、对手", "want": "悄悄取出核心原始物证", "obstacle": "对手用软肋威逼并挑拨关系", "info_action": "无对白高张力动作戏 + 锋利潜台词", "start_value": "以为有希望（+15）", "end_value": "当场堵死筹码耗尽（-70）", "hook": "“交东西保平安，不交天亮身败名裂。”", "beats": [{"stage": "起拍", "action": "无声潜入细节拉满"}, {"stage": "承拍", "action": "灯光骤亮对手现身"}, {"stage": "转拍", "action": "二选一威逼与挑拨"}, {"stage": "收拍", "action": "交表面筹码稳住局势"}]},
        {"index": 6, "title": "第 7 场：一无所有与灵魂黑夜", "tag": "谷底 · 第二记转折前夜", "target_words": per, "characters": "主角、旧物/B线回响", "want": "挽回崩盘局面与破裂信任", "obstacle": "最珍视凭证被毁、旧策略彻底破产", "info_action": "直面不敢承认的错误信念", "start_value": "勉强侥幸（-65）", "end_value": "绝望谷底但顿悟萌发（-92→-15）", "hook": f"手指触到{p1}，终于看懂它真正的用法。", "beats": [{"stage": "起拍", "action": "坏结果接踵封死退路"}, {"stage": "承拍", "action": "最后求和被彻底拒绝"}, {"stage": "转拍", "action": "独处静默看清错误信念"}, {"stage": "收拍", "action": "A/B 交汇生出新决定"}]},
        {"index": 7, "title": "第 8 场：高潮——主动选择与三层同爆", "tag": "★ 全篇最高峰 · 伏笔全收", "target_words": per + 300, "characters": "主角、对手、B线、见证者", "want": "以新信念完成清算与救赎", "obstacle": "对手最后疯狂反扑", "info_action": f"回收{p1}与{p2}，用行动而非说教证明主题", "start_value": "绝对劣势（-50）", "end_value": "付出代价三层同爆（+95）", "hook": "喧嚣散去，主角走向门外等待的人。", "beats": [{"stage": "起拍", "action": "对手得意宣布终局"}, {"stage": "承拍", "action": "主角平静抛回收铁证"}, {"stage": "转拍", "action": "死局里亲手付出代价绝杀"}, {"stage": "收拍", "action": "三层问题同爆释放"}]},
        {"index": 8, "title": "第 9 场：余味与新平衡", "tag": "终场画面 · 似而不同", "target_words": max(800, per - 200), "characters": "主角、B线人物", "want": "克制收尾展示新姿态", "obstacle": "绝不再开新战场", "info_action": "与第 1 场画面形成似而不同的镜像", "start_value": "微倦释然（+75）", "end_value": "余韵悠长真正成长（+65）", "hook": "干净利落的一句短话/动作落幕。", "beats": [{"stage": "起拍", "action": "简短交代对手结局"}, {"stage": "承拍", "action": "克制的短对话"}, {"stage": "转拍", "action": "开场物件再现意义已变"}, {"stage": "收拍", "action": "象征新生活的动作收束"}]},
    ]


def get_demo_prose(session: Dict[str, Any], scene_index: int) -> str:
    scenes = ((session.get("choices") or {}).get("scenes") or {}).get("scenes") or build_demo_scenes(session)
    scene = scenes[scene_index] if 0 <= scene_index < len(scenes) else scenes[0]
    title = ((session.get("choices") or {}).get("seed") or {}).get("title") or "未命名原创故事"
    protagonist = (((session.get("choices") or {}).get("engine") or {}).get("five_questions") or {}).get("protagonist", "林砚").split("，")[0]
    props = ((session.get("choices") or {}).get("climax") or {}).get("foreshadow_props") or []
    prop = props[0]["prop"] if props else "缺角铜钥匙"

    return (
        f"（演示模式样板 —— 点击左侧「配置 API Key」填入 Google Gemini 或 DeepSeek 密钥后，"
        f"将根据你的全部拍板连贯生成整篇 {session.get('target_words', 12000)} 字《{title}》）\n\n"
        f"雨点砸在玻璃上，闷得人胸口发紧。\n\n"
        f"{protagonist}盯着桌面上推过来的那张纸，没伸手去接。纸页边缘沾着一点没擦干的茶渍。\n\n"
        f"“你签了，大家都体面。”对面的人把钢笔往桌沿推了半寸，“非要把话说到难看，对你有什么好处？”\n\n"
        f"屋里安静了一瞬，十几道视线隔着薄雾落过来，等他像从前那样把委屈咽回去。\n\n"
        f"{protagonist}指腹隔着口袋摩挲那枚冰凉的{prop}，把凉茶往桌心挪了半格，正好压住落款日期。\n\n"
        f"“签字可以。”他说，“不过先核对一件事——昨夜十一点四十，这间屋子的灯是谁关的？”\n\n"
        f"对面那人的手指停了半秒。\n\n"
        f"“行。”{protagonist}站起身合上笔记本，“既然都不急着对时间，明早九点公证处见。”\n\n"
        f"走廊声控灯啪地灭了。黑暗里手机骤然亮起，陌生号码发来一张照片：昨夜十一点三十八分，门外停着一辆不该出现在这里的黑色轿车。\n\n"
        f"（本场翻转：{scene.get('start_value')} → {scene.get('end_value')} | 衔接钩子：{scene.get('hook')}）"
    )


def get_demo_diagnosis(session: Dict[str, Any]) -> Dict[str, Any]:
    drafts = session.get("scenes_draft") or []
    done_cnt = sum(1 for d in drafts if isinstance(d, dict) and len((d.get("content") or "").strip()) > 30)
    items = []
    for q in SIXTEEN_QUESTIONS:
        score = 2
        note = "当前框架已覆盖该核心原则，建议结合成稿朗读再核对。"
        if done_cnt < 9 and q["id"] in (12, 16):
            score = 1
            note = f"当前完成 {done_cnt}/9 场，全篇生成后再复查高潮与终场闭环。"
        elif q["id"] == 15:
            score = 1
            note = "重点检查直说病与AI套话，建议对冲突重场用「升级潜台词」。"
        elif q["id"] == 7:
            score = 1
            note = "检查是否用心理说明替代了可见动作与物件细节。"
        items.append({**q, "score": score, "note": note})
    total = sum(x["score"] for x in items)
    return {
        "is_demo": True,
        "total_score": total,
        "max_score": 32,
        "summary": f"（演示模式体检）已生成 {done_cnt}/9 场，健康度预估 {total}/32。修改优先级：先结构（1–5、8–12）→ 再人物（6–7、13–14）→ 最后对白文字（15–16）。",
        "items": items,
    }
