"""模型 API 调用：OpenAI 兼容（Chat Completions）+ Anthropic 原生（Messages）。"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Optional, Tuple

import requests

from app.core.config import ModelConfig
from app.core.i18n import _


class ApiError(Exception):
    """模型调用失败（HTTP、网络、解析等）。"""


class Cancelled(Exception):
    """请求被用户取消。"""


def _check_cancel(cancel_event) -> None:
    if cancel_event is not None and cancel_event.is_set():
        raise Cancelled()


def _vision_prompt() -> str:
    return _("prompt_vision")


def _thinking_prompt(transcription: str) -> str:
    return _("prompt_thinking", transcription=transcription)


def _image_data_url(image_path: str) -> str:
    b64 = base64.b64encode(Path(image_path).read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _post(url: str, headers: dict, body: dict, cancel_event, timeout: int) -> dict:
    _check_cancel(cancel_event)
    try:
        response = requests.post(url, json=body, headers=headers, timeout=(10, timeout))
    except requests.RequestException as exc:
        raise ApiError(_("api_network", err=exc.__class__.__name__)) from exc
    _check_cancel(cancel_event)
    if response.status_code != 200:
        raise ApiError(
            _("api_http", code=response.status_code, text=response.text[:200])
        )
    try:
        return response.json()
    except ValueError as exc:
        raise ApiError(_("api_json")) from exc


def _call_openai(
    config: ModelConfig,
    model: str,
    messages: list,
    cancel_event,
    timeout: int,
) -> Tuple[str, str]:
    url = config.base_url.rstrip("/") + "/chat/completions"
    body: dict = {"model": model, "messages": messages}
    if config.temperature is not None:
        body["temperature"] = config.temperature
    headers = {
        "Authorization": f"Bearer {config.api_key}",
        "Content-Type": "application/json",
    }
    data = _post(url, headers, body, cancel_event, timeout)
    try:
        message = data["choices"][0]["message"]
        content = message.get("content") or ""
        reasoning = message.get("reasoning_content") or message.get("reasoning") or ""
        return content, reasoning
    except (KeyError, IndexError, TypeError) as exc:
        raise ApiError(_("api_format")) from exc


def _call_anthropic(
    config: ModelConfig,
    model: str,
    prompt: str,
    image_path: Optional[str],
    cancel_event,
    timeout: int,
) -> str:
    url = config.base_url.rstrip("/") + "/v1/messages"
    content_blocks: list = []
    if image_path:
        b64 = base64.b64encode(Path(image_path).read_bytes()).decode("ascii")
        content_blocks.append(
            {
                "type": "image",
                "source": {"type": "base64", "media_type": "image/png", "data": b64},
            }
        )
    content_blocks.append({"type": "text", "text": prompt})
    body = {
        "model": model,
        "max_tokens": 8192,
        "messages": [{"role": "user", "content": content_blocks}],
    }
    headers = {
        "x-api-key": config.api_key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
    }
    data = _post(url, headers, body, cancel_event, timeout)
    texts = [block.get("text", "") for block in data.get("content", []) if block.get("type") == "text"]
    return "\n".join(texts)


def call_vision(
    config: ModelConfig,
    image_path: str,
    cancel_event=None,
    timeout: int = 120,
) -> str:
    """视觉模型：把截图转写为文字。"""
    try:
        if config.provider_type == "anthropic":
            return _call_anthropic(
                config, config.vision_model, _vision_prompt(), image_path, cancel_event, timeout
            )
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": _vision_prompt()},
                    {"type": "image_url", "image_url": {"url": _image_data_url(image_path)}},
                ],
            }
        ]
        content, _reasoning = _call_openai(
            config, config.vision_model, messages, cancel_event, timeout
        )
        return content
    except ApiError as exc:
        raise ApiError(_("api_vision_failed", err=exc)) from exc


def call_thinking(
    config: ModelConfig,
    transcription: str,
    cancel_event=None,
    timeout: int = 180,
) -> Tuple[str, str]:
    """思考模型：根据转写内容作答，返回 (答案, 推理过程)。"""
    prompt = _thinking_prompt(transcription)
    try:
        if config.provider_type == "anthropic":
            text = _call_anthropic(
                config, config.thinking_model, prompt, None, cancel_event, timeout
            )
            return text, ""
        content, reasoning = _call_openai(
            config,
            config.thinking_model,
            [{"role": "user", "content": prompt}],
            cancel_event,
            timeout,
        )
        return content, reasoning
    except ApiError as exc:
        raise ApiError(_("api_thinking_failed", err=exc)) from exc
