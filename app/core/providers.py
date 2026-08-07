"""内置服务商预设。

模型名会随厂商更新，这里只作为初始默认值，使用者可在设置界面中自由修改。
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ProviderPreset:
    id: str
    label: str
    provider_type: str  # "openai"（OpenAI 兼容）或 "anthropic"（Claude 原生）
    base_url: str
    default_vision_model: str
    default_thinking_model: str
    needs_key: bool = True
    note: str = ""


CUSTOM_PRESET = ProviderPreset(
    id="custom",
    label="自定义（OpenAI 兼容）",
    provider_type="openai",
    base_url="",
    default_vision_model="",
    default_thinking_model="",
    needs_key=False,
    note="填写任意 OpenAI 兼容服务的 Base URL 与模型名。",
)


PROVIDERS: list[ProviderPreset] = [
    ProviderPreset(
        id="openai",
        label="OpenAI",
        provider_type="openai",
        base_url="https://api.openai.com/v1",
        default_vision_model="gpt-5.4",
        default_thinking_model="gpt-5.4",
        note="GPT-5.4 支持视觉与推理，可同时用于两个环节，也可分别指定。",
    ),
    ProviderPreset(
        id="anthropic",
        label="Anthropic (Claude)",
        provider_type="anthropic",
        base_url="https://api.anthropic.com",
        default_vision_model="claude-opus-5",
        default_thinking_model="claude-opus-5",
        note="Claude 使用原生接口（非 OpenAI 兼容），模型名请以官方为准。",
    ),
    ProviderPreset(
        id="deepseek",
        label="DeepSeek",
        provider_type="openai",
        base_url="https://api.deepseek.com/v1",
        default_vision_model="deepseek-v4-flash",
        default_thinking_model="deepseek-v4-pro",
        note="DeepSeek v4 系列；旧别名 deepseek-chat / deepseek-reasoner 已于 2026-07 弃用。",
    ),
    ProviderPreset(
        id="moonshot",
        label="Moonshot Kimi",
        provider_type="openai",
        base_url="https://api.moonshot.cn/v1",
        default_vision_model="kimi-k3",
        default_thinking_model="kimi-k3",
        note="Kimi K3 原生支持视觉。",
    ),
    ProviderPreset(
        id="zhipu",
        label="智谱 GLM",
        provider_type="openai",
        base_url="https://open.bigmodel.cn/api/paas/v4",
        default_vision_model="glm-4.6v",
        default_thinking_model="glm-4.6",
        note="glm-4.6v 为视觉模型；文本模型按需修改。",
    ),
    ProviderPreset(
        id="qwen",
        label="阿里通义千问",
        provider_type="openai",
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        default_vision_model="qwen-vl-max",
        default_thinking_model="qwen-max",
        note="视觉可用 qwen-vl-max / qwen-vl-ocr。",
    ),
    ProviderPreset(
        id="ernie",
        label="百度千帆 ERNIE",
        provider_type="openai",
        base_url="https://qianfan.baidubce.com/v2",
        default_vision_model="ernie-4.5-vl",
        default_thinking_model="ernie-4.5",
        note="千帆 v2 兼容 OpenAI 接口，模型名以控制台为准。",
    ),
    ProviderPreset(
        id="doubao",
        label="字节火山方舟 Doubao",
        provider_type="openai",
        base_url="https://ark.cn-beijing.volces.com/api/v3",
        default_vision_model="doubao-seed-1-6",
        default_thinking_model="doubao-seed-1-6",
        note="需在方舟控制台开通对应模型并获取 API Key。",
    ),
    ProviderPreset(
        id="groq",
        label="Groq",
        provider_type="openai",
        base_url="https://api.groq.com/openai/v1",
        default_vision_model="llama-4-scout-17b-16e-instruct",
        default_thinking_model="llama-4-maverick-17b-128e-instruct",
        note="Llama 4 系列支持视觉。",
    ),
    ProviderPreset(
        id="siliconflow",
        label="SiliconFlow 硅基流动",
        provider_type="openai",
        base_url="https://api.siliconflow.cn/v1",
        default_vision_model="Qwen/Qwen2.5-VL-72B-Instruct",
        default_thinking_model="deepseek-ai/DeepSeek-R1",
        note="模型名需带组织前缀，以平台模型列表为准。",
    ),
    ProviderPreset(
        id="ollama",
        label="Ollama（本地）",
        provider_type="openai",
        base_url="http://localhost:11434/v1",
        default_vision_model="llama3.2-vision",
        default_thinking_model="qwen3",
        needs_key=False,
        note="本地模型，无需 API Key，需先启动 Ollama。",
    ),
]


def get_preset(preset_id: str) -> ProviderPreset | None:
    for preset in PROVIDERS:
        if preset.id == preset_id:
            return preset
    return None
