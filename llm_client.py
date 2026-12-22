"""通用 OpenAI 兼容 Chat Completions 客户端（原生支持 Google Gemini / DeepSeek / Kimi / 通义千问 / GLM 等）。"""

import json
from typing import Callable, Dict, List, Optional
import requests
from storage import get_config


def normalize_base_url(url: str) -> str:
    return (url or "").strip().rstrip("/")


def has_valid_api_key(config_override: Optional[Dict] = None) -> bool:
    cfg = config_override if config_override is not None else get_config()
    key = (cfg.get("api_key") or "").strip()
    url = (cfg.get("base_url") or "").strip()
    return len(key) > 5 and bool(url)


def chat_completion(
    messages: List[Dict[str, str]],
    *,
    temperature: Optional[float] = None,
    json_mode: bool = False,
    config_override: Optional[Dict] = None,
    timeout: int = 120,
) -> str:
    cfg = dict(get_config())
    if config_override:
        cfg.update(config_override)
    if not has_valid_api_key(cfg):
        raise RuntimeError("NO_API_KEY")

    endpoint = f"{normalize_base_url(cfg['base_url'])}/chat/completions"
    payload: Dict = {
        "model": cfg.get("model") or "gemini-2.5-flash",
        "messages": messages,
        "temperature": temperature if temperature is not None else float(cfg.get("temperature", 0.8)),
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    resp = requests.post(
        endpoint,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {cfg['api_key'].strip()}",
        },
        json=payload,
        timeout=timeout,
    )
    if not resp.ok:
        raise RuntimeError(f"模型接口返回错误 ({resp.status_code}): {resp.text[:260]}")

    data = resp.json()
    choices = data.get("choices") or []
    content = (choices[0].get("message") or {}).get("content") if choices else None
    if not content:
        raise RuntimeError("模型返回内容为空")
    return content


def stream_chat_completion(
    messages: List[Dict[str, str]],
    on_chunk: Callable[[str], None],
    *,
    temperature: Optional[float] = None,
    should_stop: Optional[Callable[[], bool]] = None,
    timeout: int = 180,
) -> str:
    cfg = get_config()
    if not has_valid_api_key(cfg):
        raise RuntimeError("NO_API_KEY")

    endpoint = f"{normalize_base_url(cfg['base_url'])}/chat/completions"
    payload = {
        "model": cfg.get("model") or "gemini-2.5-flash",
        "messages": messages,
        "temperature": temperature if temperature is not None else float(cfg.get("temperature", 0.85)),
        "stream": True,
    }

    full_text = []
    with requests.post(
        endpoint,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {cfg['api_key'].strip()}",
        },
        json=payload,
        stream=True,
        timeout=timeout,
    ) as resp:
        if not resp.ok:
            raise RuntimeError(f"流式接口返回错误 ({resp.status_code}): {resp.text[:260]}")

        for raw_line in resp.iter_lines(decode_unicode=True):
            if should_stop and should_stop():
                break
            if not raw_line:
                continue
            line = raw_line.strip()
            if not line.startswith("data:"):
                continue
            data_str = line[5:].strip()
            if data_str == "[DONE]":
                break
            try:
                parsed = json.loads(data_str)
                delta = ((parsed.get("choices") or [{}])[0].get("delta") or {}).get("content")
                if delta:
                    full_text.append(delta)
                    on_chunk(delta)
            except Exception:
                continue

    return "".join(full_text)


def test_connection(custom_config: Dict) -> str:
    return chat_completion(
        [
            {"role": "system", "content": "你是一个连接测试助手。"},
            {"role": "user", "content": "请只回复“连接成功”四个字。"},
        ],
        temperature=0.1,
        config_override=custom_config,
        timeout=30,
    ).strip()
