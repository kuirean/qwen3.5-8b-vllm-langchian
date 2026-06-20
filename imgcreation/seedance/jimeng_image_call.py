#!/usr/bin/env python3
"""Call Volcengine Jimeng/Seedream text-to-image API and save images locally."""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = SCRIPT_DIR.parents[1]
DEFAULT_KEY_FILE = WORKSPACE_ROOT / "API" / "huoshan" / "ApiKey.txt"
DEFAULT_AKSK_FILE = WORKSPACE_ROOT / "API" / "huoshan" / "AccessKey.txt"
DEFAULT_OUTPUT_DIR = WORKSPACE_ROOT / "basement" / "img" / "updown"

DEFAULT_ENDPOINT = "https://visual.volcengineapi.com?Action=CVSync2AsyncSubmitTask&Version=2022-08-31"
DEFAULT_RESULT_ENDPOINT = "https://visual.volcengineapi.com?Action=CVSync2AsyncGetResult&Version=2022-08-31"
DEFAULT_REGION = "cn-north-1"
DEFAULT_SERVICE = "cv"
DEFAULT_MODEL = "jimeng_t2i_v31"


def is_ark_openai_endpoint(endpoint: str) -> bool:
    parsed = urllib.parse.urlparse(endpoint)
    return "ark." in parsed.netloc or "/api/v3/images/generations" in parsed.path


def read_key_values(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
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
    return values


def pick_config(key_file: Path) -> dict[str, str]:
    file_values = read_key_values(key_file)
    if key_file == DEFAULT_KEY_FILE:
        file_values.update({k: v for k, v in read_key_values(DEFAULT_AKSK_FILE).items() if k not in file_values})

    def pick(*names: str, default: str = "") -> str:
        for name in names:
            if os.getenv(name):
                return os.environ[name].strip()
            if file_values.get(name):
                return file_values[name].strip()
        return default

    return {
        "api_key": pick("VOLCENGINE_ARK_API_KEY", "ARK_API_KEY", "JIMENG_API_KEY", "API Key", "ApiKey", "APIKey"),
        "ak": pick("VOLCENGINE_ACCESS_KEY_ID", "AccessKeyId", "AK"),
        "sk": pick("VOLCENGINE_SECRET_ACCESS_KEY", "SecretAccessKey", "SK"),
        "endpoint": pick("JIMENG_IMAGE_ENDPOINT", default=DEFAULT_ENDPOINT),
        "result_endpoint": pick("JIMENG_RESULT_ENDPOINT", default=DEFAULT_RESULT_ENDPOINT),
        "model": pick("JIMENG_IMAGE_MODEL", default=DEFAULT_MODEL),
        "region": pick("VOLCENGINE_REGION", default=DEFAULT_REGION),
        "service": pick("VOLCENGINE_SERVICE", default=DEFAULT_SERVICE),
    }


def make_keyword(text: str, max_chars: int = 16) -> str:
    compact = re.sub(r"\s+", "", text)
    compact = re.sub(r'[\\/:*?"<>|]+', "", compact)
    compact = re.sub(r"[^\w\u4e00-\u9fff-]+", "", compact)
    return (compact[:max_chars] or "image").strip("_-")


def build_payload(model: str, prompt: str, size: str, n: int, response_format: str) -> dict[str, Any]:
    width, height = parse_size(size)
    if model.startswith("jimeng_"):
        return {
            "req_key": model,
            "prompt": prompt,
            "seed": -1,
            "width": width,
            "height": height,
            "req_json": json.dumps(
                {
                    "logo_info": {"add_logo": False},
                    "return_url": response_format != "b64_json",
                },
                ensure_ascii=False,
            ),
        }
    return {
        "model": model,
        "prompt": prompt,
        "size": size,
        "n": n,
        "response_format": response_format,
    }


def parse_size(size: str) -> tuple[int, int]:
    match = re.match(r"^\s*(\d+)\s*[xX*]\s*(\d+)\s*$", size or "")
    if not match:
        return 1024, 1024
    return int(match.group(1)), int(match.group(2))


def sign_v4_headers(config: dict[str, str], method: str, url: str, body: bytes) -> dict[str, str]:
    parsed = urllib.parse.urlparse(url)
    now = dt.datetime.utcnow()
    x_date = now.strftime("%Y%m%dT%H%M%SZ")
    short_date = now.strftime("%Y%m%d")
    credential_scope = f"{short_date}/{config['region']}/{config['service']}/request"
    payload_hash = hashlib.sha256(body).hexdigest()
    canonical_uri = parsed.path or "/"
    canonical_query = parsed.query
    canonical_headers = (
        f"content-type:application/json\n"
        f"host:{parsed.netloc}\n"
        f"x-content-sha256:{payload_hash}\n"
        f"x-date:{x_date}\n"
    )
    signed_headers = "content-type;host;x-content-sha256;x-date"
    canonical_request = "\n".join(
        [method, canonical_uri, canonical_query, canonical_headers, signed_headers, payload_hash]
    )
    string_to_sign = "\n".join(
        [
            "HMAC-SHA256",
            x_date,
            credential_scope,
            hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
        ]
    )
    k_date = hmac.new(config["sk"].encode("utf-8"), short_date.encode("utf-8"), hashlib.sha256).digest()
    k_region = hmac.new(k_date, config["region"].encode("utf-8"), hashlib.sha256).digest()
    k_service = hmac.new(k_region, config["service"].encode("utf-8"), hashlib.sha256).digest()
    k_signing = hmac.new(k_service, b"request", hashlib.sha256).digest()
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
    authorization = (
        "HMAC-SHA256 "
        f"Credential={config['ak']}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    return {
        "Content-Type": "application/json",
        "Host": parsed.netloc,
        "X-Date": x_date,
        "X-Content-Sha256": payload_hash,
        "Authorization": authorization,
    }


def api_key_header_variants(api_key: str) -> list[tuple[str, dict[str, str]]]:
    scheme = os.getenv("JIMENG_AUTH_SCHEME", "auto").strip().lower()
    variants = {
        "bearer": {"Authorization": f"Bearer {api_key}"},
        "bearer_semicolon": {"Authorization": f"Bearer; {api_key}"},
        "bearer_semicolon_compact": {"Authorization": f"Bearer;{api_key}"},
        "x_api_key": {"X-Api-Key": api_key},
        "x_api_key_upper": {"X-API-Key": api_key},
        "raw_authorization": {"Authorization": api_key},
    }
    if scheme and scheme != "auto":
        return [(scheme, variants.get(scheme, variants["bearer"]))]
    return [
        ("bearer", variants["bearer"]),
        ("bearer_semicolon", variants["bearer_semicolon"]),
        ("bearer_semicolon_compact", variants["bearer_semicolon_compact"]),
        ("x_api_key", variants["x_api_key"]),
        ("x_api_key_upper", variants["x_api_key_upper"]),
        ("raw_authorization", variants["raw_authorization"]),
    ]


def post_json(url: str, body: bytes, headers: dict[str, str]) -> dict[str, Any]:
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.loads(response.read().decode("utf-8"))


def request_image(config: dict[str, str], payload: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if is_visual_async_endpoint(config["endpoint"]):
        if not (config["ak"] and config["sk"]):
            raise RuntimeError("火山 visual 即梦接口需要 API/huoshan/AccessKey.txt 中的 AccessKeyId 和 SecretAccessKey。")
        submit_headers = sign_v4_headers(config, "POST", config["endpoint"], body)
        try:
            submit_response = post_json(config["endpoint"], body, submit_headers)
            task_id = extract_task_id(submit_response)
            return poll_visual_result(config, payload["req_key"], task_id)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"即梦提交任务 API HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"即梦提交任务 API 请求失败: {exc}") from exc

    if config["api_key"]:
        last_401 = ""
        for scheme_name, auth_headers in api_key_header_variants(config["api_key"]):
            headers = {"Content-Type": "application/json", **auth_headers}
            try:
                return post_json(config["endpoint"], body, headers)
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")
                if exc.code == 401:
                    last_401 = f"{scheme_name}: {detail}"
                    continue
                raise RuntimeError(f"即梦生图 API HTTP {exc.code}: {detail}") from exc
            except urllib.error.URLError as exc:
                raise RuntimeError(f"即梦生图 API 请求失败: {exc}") from exc
        raise RuntimeError(
            "即梦生图 API 鉴权失败：已尝试 API Key 的多种鉴权头格式仍返回 401。"
            "请确认 API/huoshan/ApiKey.txt 中是火山方舟/即梦当前接口可用的 API Key，"
            "且该 Key 已开通对应图片生成模型权限。最后一次响应："
            f"{last_401}"
        )
    elif is_ark_openai_endpoint(config["endpoint"]):
        raise RuntimeError(
            "当前 JIMENG_IMAGE_ENDPOINT 是火山方舟 OpenAI-compatible 图片接口，"
            "需要配置方舟 API Key（ARK_API_KEY 或 VOLCENGINE_ARK_API_KEY）。"
            "默认会读取 API/huoshan/ApiKey.txt；AccessKeyId/SecretAccessKey 不能直接用于该接口。"
        )
    elif config["ak"] and config["sk"]:
        headers = sign_v4_headers(config, "POST", config["endpoint"], body)
    else:
        raise RuntimeError("缺少火山 API 凭证，请配置 ARK_API_KEY，或为非 Ark endpoint 配置 AK/SK。")

    try:
        return post_json(config["endpoint"], body, headers)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"即梦生图 API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"即梦生图 API 请求失败: {exc}") from exc


def is_visual_async_endpoint(endpoint: str) -> bool:
    parsed = urllib.parse.urlparse(endpoint)
    return "visual.volcengineapi.com" in parsed.netloc and "CVSync2AsyncSubmitTask" in parsed.query


def extract_task_id(response: dict[str, Any]) -> str:
    if response.get("code") not in (None, 10000):
        raise RuntimeError(f"即梦提交任务失败: {json.dumps(response, ensure_ascii=False)}")
    data = response.get("data") or {}
    task_id = data.get("task_id") or response.get("task_id")
    if not task_id:
        raise RuntimeError(f"即梦提交任务未返回 task_id: {json.dumps(response, ensure_ascii=False)}")
    return str(task_id)


def poll_visual_result(config: dict[str, str], req_key: str, task_id: str) -> dict[str, Any]:
    req_json = json.dumps({"logo_info": {"add_logo": False}, "return_url": True}, ensure_ascii=False)
    payload = {"req_key": req_key, "task_id": task_id, "req_json": req_json}
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    for _ in range(int(os.getenv("JIMENG_POLL_ATTEMPTS", "30"))):
        headers = sign_v4_headers(config, "POST", config["result_endpoint"], body)
        try:
            response = post_json(config["result_endpoint"], body, headers)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"即梦查询任务 API HTTP {exc.code}: {detail}") from exc
        if response.get("code") not in (None, 10000):
            raise RuntimeError(f"即梦查询任务失败: {json.dumps(response, ensure_ascii=False)}")
        data = response.get("data") or {}
        status = data.get("status")
        if status in ("done", "succeeded", "success", 3) or data.get("image_urls") or data.get("binary_data_base64"):
            return {"data": [data]}
        if status in ("failed", "fail", 4):
            raise RuntimeError(f"即梦任务失败: {json.dumps(response, ensure_ascii=False)}")
        time.sleep(float(os.getenv("JIMENG_POLL_INTERVAL", "2")))
    raise RuntimeError(f"即梦任务超时，task_id={task_id}")


def save_images(response: dict[str, Any], output_dir: Path, keyword: str) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    saved: list[Path] = []
    data = response.get("data") or response.get("images") or []
    if isinstance(data, dict):
        data = [data]

    for index, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            continue
        b64 = item.get("b64_json") or item.get("base64") or item.get("image") or item.get("binary_data_base64")
        url = item.get("url")
        urls = item.get("image_urls") or []
        if urls and not url:
            for url_index, image_url in enumerate(urls, start=1):
                output_path = output_dir / f"{timestamp}_{keyword}_{index}_{url_index}.png"
                with urllib.request.urlopen(image_url, timeout=120) as response_stream:
                    output_path.write_bytes(response_stream.read())
                saved.append(output_path)
            continue
        suffix = ".png"
        output_path = output_dir / f"{timestamp}_{keyword}_{index}{suffix}"
        if b64:
            if "," in b64 and b64.strip().startswith("data:"):
                b64 = b64.split(",", 1)[1]
            output_path.write_bytes(base64.b64decode(b64))
            saved.append(output_path)
        elif url:
            with urllib.request.urlopen(url, timeout=120) as response_stream:
                output_path.write_bytes(response_stream.read())
            saved.append(output_path)

    if not saved:
        debug_path = output_dir / f"{timestamp}_{keyword}_response.json"
        debug_path.write_text(json.dumps(response, ensure_ascii=False, indent=2), encoding="utf-8")
        raise RuntimeError(f"响应中没有可保存的图片，原始响应已保存: {debug_path}")
    return saved


def generate_image(
    prompt: str,
    user_query: str = "",
    *,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    key_file: Path = DEFAULT_KEY_FILE,
    size: str | None = None,
    n: int = 1,
) -> list[Path]:
    config = pick_config(key_file)
    payload = build_payload(
        config["model"],
        prompt,
        size or os.getenv("JIMENG_IMAGE_SIZE", "1024x1024"),
        n,
        os.getenv("JIMENG_RESPONSE_FORMAT", "b64_json"),
    )
    response = request_image(config, payload)
    return save_images(response, output_dir, make_keyword(user_query or prompt))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="调用火山即梦/Seedream 文生图 API。")
    parser.add_argument("prompt", nargs="*", help="绘图提示词")
    parser.add_argument("--prompt-file", type=Path, help="从文件读取提示词")
    parser.add_argument("--key-file", type=Path, default=DEFAULT_KEY_FILE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--size", default=None)
    parser.add_argument("--n", type=int, default=1)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    prompt = args.prompt_file.read_text(encoding="utf-8") if args.prompt_file else " ".join(args.prompt)
    prompt = prompt.strip()
    if not prompt:
        print("请提供绘图提示词。", file=sys.stderr)
        return 2
    saved = generate_image(prompt, prompt, output_dir=args.output_dir, key_file=args.key_file, size=args.size, n=args.n)
    for path in saved:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
