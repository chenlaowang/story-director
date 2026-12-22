"""导演指挥台 LLM 编排引擎：结合《老白故事课》原则生成选项、流式写正文、场记摘要、精修与16问体检。"""

import json
import re
import time
from typing import Any, Callable, Dict, List, Optional

from demo_engine import build_demo_scenes, get_demo_diagnosis, get_demo_options, get_demo_prose
from llm_client import chat_completion, has_valid_api_key, stream_chat_completion
from principles import (
    CORE_PRINCIPLES_SUMMARY,
    PLATFORM_PROFILES,
    POLISH_TECHNIQUES,
    SIXTEEN_QUESTIONS,
)


def _parse_json_loose(raw: str) -> Dict[str, Any]:
    cleaned = (raw or "").strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned, re.IGNORECASE)
    if m:
        cleaned = m.group(1).strip()
    try:
        return json.loads(cleaned)
    except Exception:
        s, e = cleaned.find("{"), cleaned.rfind("}")
        if s >= 0 and e > s:
            return json.loads(cleaned[s : e + 1])
        raise ValueError("模型未返回合法 JSON，请重试或点击「换一批选项」")


def build_context_summary(session: Dict[str, Any]) -> str:
    plat = PLATFORM_PROFILES.get(session.get("platform") or "zhihu", PLATFORM_PROFILES["zhihu"])
    parts = [
        f"【目标平台】{plat['name']}（目标字数 {session.get('target_words') or plat['default_words']} 字，视角：{session.get('pov') or '第一人称「我」'}）",
        "【平台要求】\n" + "\n".join(f"- {x}" for x in plat["style_guide"]),
    ]
    if session.get("genre_hints"):
        parts.append(f"【题材/脑洞偏好】{session['genre_hints']}")

    choices = session.get("choices") or {}
    if choices.get("seed"):
        s = choices["seed"]
        parts.append(
            f"【第1步·故事核】《{s.get('title')}》\n- 一句话矛盾：{s.get('one_liner')}\n- 抓手：{s.get('hook_type')}\n- 情绪卖点：{s.get('reader_emotion')}\n- 冲突种子：{s.get('conflict_seed')}"
        )
    if choices.get("engine"):
        e = choices["engine"]
        fq = e.get("five_questions") or {}
        lk = e.get("likability") or {}
        tl = e.get("three_layers") or {}
        parts.append(
            f"【第2步·立项五问】{e.get('label')}\n"
            f"- 主角：{fq.get('protagonist')}\n- 目标：{fq.get('goal')}\n- 阻碍：{fq.get('obstacle')}\n- 代价：{fq.get('stakes')}\n- 为何现在：{fq.get('why_now')}\n"
            f"- 规定情境：{e.get('situation')}\n"
            f"- 讨喜三招：不公正({lk.get('injustice')}) / 救猫咪({lk.get('save_the_cat')}) / 本事({lk.get('competence')})\n"
            f"- 三层问题：事件({tl.get('event')}) | 情感({tl.get('emotion')}) | 精神({tl.get('theme')})"
        )
    if choices.get("spine"):
        sp = choices["spine"]
        abcd = sp.get("abcd") or {}
        beats = " → ".join(f"{b.get('beat')}[{b.get('content')}]" for b in sp.get("five_beats") or [])
        parts.append(
            f"【第3步·骨架】{sp.get('label')}\n- 五拍：{beats}\n"
            f"- ABCD：起={abcd.get('A')} | 承={abcd.get('B')} | 转一={abcd.get('C1')} | 转二={abcd.get('C2')} | 合={abcd.get('D')}\n"
            f"- 付费卡点：{sp.get('paywall_hint')}"
        )
    if choices.get("arc"):
        a = choices["arc"]
        rows = "；".join(f"{r.get('dim')}({r.get('start')}→{r.get('end')}，行动:{r.get('action')})" for r in a.get("table") or [])
        parts.append(
            f"【第4步·弧光】{a.get('label')}\n- 第一记：{a.get('first_strike')}\n- 第二记：{a.get('second_strike')}\n"
            f"- 对照：{rows}\n- 对手镜面：{a.get('opponent_mirror')}\n- B故事：{a.get('b_story')}"
        )
    if choices.get("climax"):
        c = choices["climax"]
        tl = c.get("three_layers_explosion") or {}
        fp = "；".join(f"「{p.get('prop')}」埋:{p.get('plant')}→收:{p.get('payoff')}" for p in c.get("foreshadow_props") or [])
        parts.append(
            f"【第5步·高潮倒推】{c.get('label')}（{c.get('tone')}）\n- 核心感受：{c.get('core_feeling')}\n"
            f"- 压力与代价：{c.get('pressure_and_cost')}\n- 主动选择：{c.get('active_choice')}\n"
            f"- 三层同爆：事件({tl.get('event')})|情感({tl.get('emotion')})|精神({tl.get('theme')})\n"
            f"- 伏笔清单：{fp}\n- 信息差：{c.get('info_gap')}\n- 终场画面：{c.get('ending_image')}"
        )
    return "\n\n".join(parts)


def generate_step_options(
    session: Dict[str, Any], step: str, instruction: str = "", scene_index: int = 0
) -> Dict[str, Any]:
    if not has_valid_api_key():
        return get_demo_options(session, step, scene_index)

    ctx = build_context_summary(session)
    note = f"\n【导演额外指令（最高优先级）】\n{instruction.strip()}\n" if instruction.strip() else ""
    target = int(session.get("target_words") or 12000)
    per = max(900, round(target / 9 / 100) * 100)

    if step == "seed":
        user_prompt = f"""{ctx}{note}
请按《老白故事课》灵感五来源+气泡扩散+钓鱼/对弈/困境三原型，给出 4 个差异极大、高抓力的万字原创短故事「故事核」。
严格返回 JSON：
{{"tip":"40字内建议","options":[{{"id":"seed-1","title":"标题","source_type":"来源·题材","hook_type":"抓手类型","one_liner":"一个___的人遇到___不得不___","reader_emotion":"情绪卖点","conflict_seed":"冲突种子"}}]}}"""
    elif step == "engine":
        user_prompt = f"""{ctx}{note}
请设计 3 套差异化的「立项发动机」方案（立项五问+规定情境+讨喜三招+中心问题三层）。
严格返回 JSON：
{{"tip":"40字内提示","options":[{{"id":"eng-1","label":"方案名","five_questions":{{"protagonist":"","goal":"","obstacle":"","stakes":"","why_now":""}},"situation":"","likability":{{"injustice":"","save_the_cat":"","competence":""}},"three_layers":{{"event":"","emotion":"","theme":""}}}}]}}"""
    elif step == "spine":
        user_prompt = f"""{ctx}{note}
请设计 3 种不同走势的「五拍脊柱 + 起承转合ABCD（两次成功转折）+ 9节点情绪曲线(-100~+100)」。
严格返回 JSON：
{{"tip":"40字内提示","options":[{{"id":"spine-1","label":"走势名","description":"","five_beats":[{{"beat":"1 平衡被打破","content":""}},{{"beat":"2 行动遇纠葛","content":""}},{{"beat":"3 危机到谷底","content":""}},{{"beat":"4 高潮直面解决","content":""}},{{"beat":"5 结局余味","content":""}}],"abcd":{{"A":"","B":"","C1":"","C2":"","D":""}},"paywall_hint":"","emotion_curve":[{{"stage":"开场","label":"短词","value":-10}},{{"stage":"激励","label":"短词","value":-45}},{{"stage":"试探","label":"短词","value":20}},{{"stage":"卡点","label":"短词","value":40}},{{"stage":"逼近","label":"短词","value":-55}},{{"stage":"谷底","label":"短词","value":-90}},{{"stage":"转机","label":"短词","value":-15}},{{"stage":"高潮","label":"短词","value":95}},{{"stage":"余味","label":"短词","value":60}}]}}]}}"""
    elif step == "arc":
        user_prompt = f"""{ctx}{note}
请设计 3 套「人物弧光与关系配置」（两记核心转折+行动对照表+对手镜面+B故事主体性）。
严格返回 JSON：
{{"tip":"40字内提示","options":[{{"id":"arc-1","label":"弧光名","first_strike":"","second_strike":"","table":[{{"dim":"信念","start":"","end":"","action":""}},{{"dim":"情感对象","start":"","end":"","action":""}},{{"dim":"底线/代价","start":"","end":"","action":""}}],"opponent_mirror":"","b_story":""}}]}}"""
    elif step == "climax":
        user_prompt = f"""{ctx}{note}
请用老白「高潮倒推法」设计 3 种调性不同的高潮（宣泄式/含蓄式/代价式），主角主动选择+三层同爆+至少3件伏笔道具+似而不同终场。
严格返回 JSON：
{{"tip":"40字内提示","options":[{{"id":"climax-1","label":"方案名","tone":"调性","core_feeling":"","pressure_and_cost":"","active_choice":"","three_layers_explosion":{{"event":"","emotion":"","theme":""}},"foreshadow_props":[{{"prop":"","plant":"","payoff":""}},{{"prop":"","plant":"","payoff":""}},{{"prop":"","plant":"","payoff":""}}],"info_gap":"","ending_image":""}}]}}"""
    elif step == "scenes":
        user_prompt = f"""{ctx}{note}
请落成刚好 9 场的「九场施工表」（总计约 {target} 字，每场约 {per} 字，第4场付费卡点、第8场高潮可多200-300字）。每场起点≠终点，带动作—反应4拍。
严格返回 JSON：
{{"tip":"40字内提示","options":[{{"id":"scenes-main","label":"推荐九场施工表","scenes":[{{"index":0,"title":"第 1 场：...","tag":"","target_words":{per},"characters":"","want":"","obstacle":"","info_action":"","start_value":"","end_value":"","hook":"","beats":[{{"stage":"起拍","action":""}},{{"stage":"承拍","action":""}},{{"stage":"转拍","action":""}},{{"stage":"收拍","action":""}}]}}]}}]}}"""
    elif step == "6_scene":
        scenes = ((session.get("choices") or {}).get("scenes") or {}).get("scenes") or build_demo_scenes(session)
        cur = scenes[scene_index] if 0 <= scene_index < len(scenes) else scenes[0]
        user_prompt = f"""{ctx}{note}
请为第 {scene_index + 1} 场「{cur.get('title')}」设计 3 种差异化新走法（加码压迫/潜台词暗战/意外转向），均保持起点≠终点且衔接上下场。
严格返回 JSON：
{{"tip":"30字内提示","options":[{{"id":"alt-1","label":"走法 A · 特点","index":{scene_index},"title":"第 {scene_index + 1} 场：新名","tag":"{cur.get('tag','')}","target_words":{cur.get('target_words', per)},"characters":"","want":"","obstacle":"","info_action":"","start_value":"","end_value":"","hook":"","beats":[{{"stage":"起拍","action":""}},{{"stage":"承拍","action":""}},{{"stage":"转拍","action":""}},{{"stage":"收拍","action":""}}]}}]}}"""
    else:
        raise ValueError(f"未知步骤：{step}")

    raw = chat_completion(
        [
            {
                "role": "system",
                "content": f"你是知乎盐选/番茄短故事金牌策划与导演，精通《老白故事课》。\n{CORE_PRINCIPLES_SUMMARY}\n只输出合法 JSON。",
            },
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.85,
        json_mode=True,
    )
    parsed = _parse_json_loose(raw)
    return {
        "is_demo": False,
        "tip": parsed.get("tip", ""),
        "options": parsed.get("options") or [],
    }


def stream_generate_scene(
    session: Dict[str, Any],
    scene_index: int,
    on_chunk: Callable[[str], None],
    *,
    instruction: str = "",
    should_stop: Optional[Callable[[], bool]] = None,
) -> str:
    if not has_valid_api_key():
        demo = get_demo_prose(session, scene_index)
        for i in range(0, len(demo), 18):
            if should_stop and should_stop():
                break
            on_chunk(demo[i : i + 18])
            time.sleep(0.012)
        return demo

    scenes = ((session.get("choices") or {}).get("scenes") or {}).get("scenes") or []
    scene = scenes[scene_index]
    drafts = session.get("scenes_draft") or []
    target_words = int(scene.get("target_words") or 1350)

    prev_summaries = "\n".join(
        f"第{i+1}场：{d.get('summary') or (d.get('content') or '')[:110]}"
        for i, d in enumerate(drafts[:scene_index])
        if isinstance(d, dict) and (d.get("summary") or d.get("content"))
    )
    prev_tail = (
        (drafts[scene_index - 1].get("content") or "")[-520:]
        if scene_index > 0 and scene_index - 1 < len(drafts) and isinstance(drafts[scene_index - 1], dict)
        else ""
    )
    beats_text = "\n".join(f"- {b.get('stage')}：{b.get('action')}" for b in scene.get("beats") or [])
    extra = f"\n【导演额外指令】\n{instruction.strip()}\n" if instruction.strip() else ""

    prompt = f"""{build_context_summary(session)}

【前情摘要】
{prev_summaries or "（第1场开篇：300字内必须抛强冲突或反常事件！）"}
{f"【上一场结尾原文】\n{prev_tail}\n" if prev_tail else ""}
【本次任务：第 {scene_index + 1}/{len(scenes)} 场 · {scene.get('title')}】
- 目标字数：{target_words - 100}～{target_words + 250} 汉字
- 人物：{scene.get('characters')}
- 想要：{scene.get('want')}
- 阻碍：{scene.get('obstacle')}
- 动作/伏笔：{scene.get('info_action')}
- 价值翻转：{scene.get('start_value')} → {scene.get('end_value')}
- 场尾钩子：{scene.get('hook')}
- 节拍单：\n{beats_text}{extra}

【写作铁律】
1. 只输出纯小说正文，禁止输出标题/元说明/“【起拍】”。
2. 手机竖屏短段落（每段 1–3 句），对话占比高，用动作和对话推戏。
3. 冰山潜台词（反问、答非所问、物件代情绪、停顿、动作打断台词），严禁直说病和口条病。
4. 严禁AI味套话（「空气中弥漫着」「嘴角勾起一抹」「眼神闪烁着复杂」「深吸一口气」「不可置信地瞪大」）。"""

    return stream_chat_completion(
        [
            {"role": "system", "content": f"你是百万阅读知乎/番茄短故事畅销作家，信奉《老白故事课》。视角：{session.get('pov','第一人称「我」')}。"},
            {"role": "user", "content": prompt},
        ],
        on_chunk,
        temperature=0.85,
        should_stop=should_stop,
    )


def summarize_scene(text: str, scene_meta: Dict[str, Any]) -> str:
    if not has_valid_api_key() or not text.strip():
        return f"{scene_meta.get('title', '本场')}：{text.replace(chr(10), ' ')[:100]}"
    try:
        return chat_completion(
            [
                {"role": "system", "content": "压缩为 100-140 字客观场记摘要，保留人名关系、伏笔道具状态、时间点与结尾悬念。"},
                {"role": "user", "content": f"场名：{scene_meta.get('title','')}\n正文：\n{text[:4500]}"},
            ],
            temperature=0.2,
            timeout=60,
        ).strip()
    except Exception:
        return text.replace("\n", " ")[:120]


def stream_polish_scene(
    session: Dict[str, Any],
    scene_index: int,
    on_chunk: Callable[[str], None],
    *,
    technique_id: str = "",
    instruction: str = "",
    should_stop: Optional[Callable[[], bool]] = None,
) -> str:
    drafts = session.get("scenes_draft") or []
    cur_text = drafts[scene_index].get("content", "") if scene_index < len(drafts) and isinstance(drafts[scene_index], dict) else ""
    if not cur_text.strip():
        raise RuntimeError("当前场次尚未生成正文")

    tech = next((t for t in POLISH_TECHNIQUES if t["id"] == technique_id), None)
    if not has_valid_api_key():
        demo = f"（演示模式润色预览 · {tech['label'] if tech else '按指令精修'}）\n\n{cur_text}\n\n（配置 API Key 后可真·逐句精修）"
        for i in range(0, len(demo), 20):
            if should_stop and should_stop():
                break
            on_chunk(demo[i : i + 20])
            time.sleep(0.01)
        return demo

    scenes = ((session.get("choices") or {}).get("scenes") or {}).get("scenes") or []
    scene = scenes[scene_index] if scene_index < len(scenes) else {}
    reqs = "\n".join(
        filter(
            None,
            [
                f"【改稿技法：{tech['label']}】{tech['prompt']}" if tech else "",
                f"【导演指令】{instruction.strip()}" if instruction.strip() else "",
            ],
        )
    )
    return stream_chat_completion(
        [
            {"role": "system", "content": f"你是金牌改稿编辑，只输出精修后的本场正文。保持人名、伏笔、翻转({scene.get('start_value')}→{scene.get('end_value')})和钩子({scene.get('hook')})完整，严禁AI套话。"},
            {"role": "user", "content": f"{reqs or '全面提升动作感与潜台词张力。'}\n\n【原文】\n{cur_text}"},
        ],
        on_chunk,
        temperature=0.7,
        should_stop=should_stop,
    )


def diagnose_draft(session: Dict[str, Any]) -> Dict[str, Any]:
    if not has_valid_api_key():
        return get_demo_diagnosis(session)

    scenes = ((session.get("choices") or {}).get("scenes") or {}).get("scenes") or []
    drafts = session.get("scenes_draft") or []
    digest = []
    for i, s in enumerate(scenes):
        txt = drafts[i].get("content", "") if i < len(drafts) and isinstance(drafts[i], dict) else ""
        snippet = f"{txt[:400]}\n…\n{txt[-400:]}" if len(txt) > 900 else (txt or "（未生成）")
        digest.append(f"=== 第{i+1}场 {s.get('title')}（{len(txt)}字）===\n{snippet}")

    raw = chat_completion(
        [
            {"role": "system", "content": "你是毒舌专业的故事诊断编辑，按《老白故事课》16问打分（0/1/2）。只输出合法 JSON。"},
            {
                "role": "user",
                "content": (
                    build_context_summary(session)
                    + "\n\n【全篇采样】\n"
                    + "\n\n".join(digest)
                    + "\n\n【16问】\n"
                    + "\n".join(f"{q['id']}. [{q['label']}] {q['check']}" for q in SIXTEEN_QUESTIONS)
                    + '\n\n返回 JSON：{"summary":"120字内总评","items":[{"id":1,"score":2,"note":"40字内建议"}]}'
                ),
            },
        ],
        temperature=0.3,
        json_mode=True,
    )
    parsed = _parse_json_loose(raw)
    smap = {int(it.get("id", 0)): it for it in parsed.get("items") or []}
    items = []
    for q in SIXTEEN_QUESTIONS:
        f = smap.get(q["id"])
        score = max(0, min(2, int(f.get("score", 1)))) if f else 1
        items.append({**q, "score": score, "note": (f or {}).get("note") or q["fix"]})
    return {
        "is_demo": False,
        "total_score": sum(x["score"] for x in items),
        "max_score": 32,
        "summary": parsed.get("summary") or "先动结构，再动人物，最后润色对白。",
        "items": items,
    }
