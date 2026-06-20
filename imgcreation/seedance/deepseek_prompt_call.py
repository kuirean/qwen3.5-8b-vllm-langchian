#!/usr/bin/env python3
"""Call DeepSeek V4 Pro to generate image prompts from textpro.md."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = SCRIPT_DIR.parents[1]
DEFAULT_KEY_FILE = WORKSPACE_ROOT / "API" / "deepseek" / "api.txt"
DEFAULT_SKILL_FILE = SCRIPT_DIR / "textpro.md"
DEFAULT_OUTPUT_DIR = SCRIPT_DIR / "callword"

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_CHAT_PATH = "/chat/completions"
DEFAULT_MODEL = "deepseek-v4-pro"


def read_key_values(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values

    raw_key = ""
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" in line:
            key, value = line.split(":", 1)
            values[key.strip()] = value.strip()
        elif "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
        elif not raw_key:
            raw_key = line

    if raw_key and not values:
        values["DEEPSEEK_API_KEY"] = raw_key
    return values


def get_config(key_file: Path) -> dict[str, str]:
    file_values = read_key_values(key_file)

    def pick(*names: str, default: str = "") -> str:
        for name in names:
            if os.getenv(name):
                return os.environ[name].strip()
            if file_values.get(name):
                return file_values[name].strip()
        return default

    return {
        "api_key": pick("DEEPSEEK_API_KEY", "DeepSeekApiKey", "ApiKey", "APIKey"),
        "base_url": pick("DEEPSEEK_BASE_URL", default=DEFAULT_BASE_URL),
        "chat_path": pick("DEEPSEEK_CHAT_PATH", default=DEFAULT_CHAT_PATH),
        "model": pick("DEEPSEEK_MODEL", "Model", default=DEFAULT_MODEL),
    }


def build_messages(skill_text: str, user_description: str, script_text: str = "") -> list[dict[str, str]]:
    script_block = ""
    if script_text:
        script_block = f"""

--- deepseek_prompt_call.py 当前脚本开始 ---
{script_text}
--- deepseek_prompt_call.py 当前脚本结束 ---"""
    system_prompt = f"""你是即梦/Seedream 图片生成提示词工程师。
严格按照下面的 skill 规范，把用户的简单图片描述改写成可直接用于生图的提示词。
必须输出中文，保留用户核心意图，补齐构图、镜头、光影、色彩、材质、用途、比例和负面约束。
输出格式固定为：提示词、负面提示词、建议比例。不要解释过程。

--- skill 规范开始 ---
{skill_text}
--- skill 规范结束 ---{script_block}"""
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_description.strip()},
    ]


def request_chat(config: dict[str, str], payload: dict[str, Any]) -> dict[str, Any]:
    if not config["api_key"]:
        raise RuntimeError("缺少 DeepSeek API key，请检查 API/deepseek/api.txt 或 DEEPSEEK_API_KEY。")

    base_url = config["base_url"].rstrip("/")
    chat_path = config["chat_path"]
    if not chat_path.startswith("/"):
        chat_path = "/" + chat_path
    url = base_url + chat_path
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {config['api_key']}",
    }
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"DeepSeek API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"DeepSeek API 请求失败: {exc}") from exc


def extract_content(response: dict[str, Any]) -> str:
    choices = response.get("choices") or []
    if not choices:
        return json.dumps(response, ensure_ascii=False, indent=2)
    message = choices[0].get("message") or {}
    content = message.get("content")
    if isinstance(content, str):
        return content.strip()
    return json.dumps(content, ensure_ascii=False, indent=2).strip()


def make_keyword(text: str, max_chars: int = 16) -> str:
    compact = re.sub(r"\s+", "", text)
    compact = re.sub(r'[\\/:*?"<>|]+', "", compact)
    compact = re.sub(r"[^\w\u4e00-\u9fff-]+", "", compact)
    return (compact[:max_chars] or "prompt").strip("_-")


def save_output(output_dir: Path, user_description: str, content: str) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    keyword = make_keyword(user_description)
    output_path = output_dir / f"{timestamp}_{keyword}.md"
    output_path.write_text(
        f"# {keyword}\n\n"
        f"- 用户提问：{user_description.strip()}\n"
        f"- 关键词：{keyword}\n"
        f"- 生成时间：{timestamp}\n\n"
        "---\n\n"
        f"{content.strip()}\n",
        encoding="utf-8",
    )
    return output_path


def generate_prompt_file(
    user_description: str,
    *,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    key_file: Path = DEFAULT_KEY_FILE,
    skill_file: Path = DEFAULT_SKILL_FILE,
    model: str | None = None,
    temperature: float = 0.35,
    max_tokens: int = 1800,
    thinking: str = "enabled",
    reasoning_effort: str = "high",
) -> tuple[str, Path]:
    user_description = user_description.strip()
    if not user_description:
        raise ValueError("图片描述不能为空。")
    skill_text = skill_file.read_text(encoding="utf-8")
    script_text = Path(__file__).read_text(encoding="utf-8")
    config = get_config(key_file)
    if model:
        config["model"] = model.strip()
    payload: dict[str, Any] = {
        "model": config["model"],
        "messages": build_messages(skill_text, user_description, script_text),
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
        "thinking": {"type": thinking},
    }
    if thinking == "enabled":
        payload["reasoning_effort"] = reasoning_effort
    response = request_chat(config, payload)
    content = extract_content(response)
    output_path = save_output(output_dir, user_description, content)
    return content, output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="调用 DeepSeek V4 Pro 生成即梦图片提示词。")
    parser.add_argument("description", nargs="*", help="简单图片描述，例如：中式女侠原画")
    parser.add_argument("--input-file", type=Path, help="从文本文件读取图片描述。")
    parser.add_argument("--key-file", type=Path, default=DEFAULT_KEY_FILE, help="DeepSeek API key 文件。")
    parser.add_argument("--skill-file", type=Path, default=DEFAULT_SKILL_FILE, help="提示词规范文件。")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="输出目录。")
    parser.add_argument("--model", default=None, help="DeepSeek 模型名，默认 deepseek-v4-pro。")
    parser.add_argument("--temperature", type=float, default=0.35)
    parser.add_argument("--max-tokens", type=int, default=1800)
    parser.add_argument(
        "--thinking",
        choices=["enabled", "disabled"],
        default="enabled",
        help="DeepSeek V4 Pro thinking 模式，默认 enabled。",
    )
    parser.add_argument(
        "--reasoning-effort",
        choices=["low", "medium", "high"],
        default="high",
        help="thinking enabled 时的推理强度。",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.input_file:
        user_description = args.input_file.read_text(encoding="utf-8").strip()
    else:
        user_description = " ".join(args.description).strip()
    if not user_description:
        print("请提供图片描述，或使用 --input-file。", file=sys.stderr)
        return 2

    content, output_path = generate_prompt_file(
        user_description,
        output_dir=args.output_dir,
        key_file=args.key_file,
        skill_file=args.skill_file,
        model=args.model,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
        thinking=args.thinking,
        reasoning_effort=args.reasoning_effort,
    )
    print(content)
    print(f"\n已保存: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
