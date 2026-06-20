"""Image generation workflow: DeepSeek prompt engineering -> Jimeng image API."""

from __future__ import annotations

import re
import shutil
from difflib import SequenceMatcher
from pathlib import Path

from imgcreation.seedance.deepseek_prompt_call import DEFAULT_OUTPUT_DIR as PROMPT_DIR
from imgcreation.seedance.deepseek_prompt_call import generate_prompt_file, make_keyword
from imgcreation.seedance.jimeng_image_call import DEFAULT_OUTPUT_DIR as IMAGE_DIR
from imgcreation.seedance.jimeng_image_call import generate_image


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
BASEMENT_DIR = WORKSPACE_ROOT / "basement"
ASSET_DIR = BASEMENT_DIR / "assets"


IMAGE_INTENT_RE = re.compile(
    r"(生成|画|绘制|出图|生图|文生图|图片|图像|海报|插画|原画|壁纸|头像|游戏素材|游戏UI|游戏场景)"
)


def is_image_generation_request(text: str) -> bool:
    return bool(IMAGE_INTENT_RE.search(text or ""))


def extract_prompt_text(prompt_md: str) -> str:
    match = re.search(r"提示词[:：]\s*(.*?)(?:\n\s*负面提示词[:：]|\n\s*建议比例[:：]|\Z)", prompt_md, re.S)
    if match:
        return match.group(1).strip()
    return prompt_md.strip()


def find_reusable_prompt(user_query: str, min_score: float = 0.72) -> tuple[Path, str] | None:
    PROMPT_DIR.mkdir(parents=True, exist_ok=True)
    query_keyword = make_keyword(user_query)
    best: tuple[float, Path, str] | None = None
    for path in PROMPT_DIR.glob("*.md"):
        try:
            content = path.read_text(encoding="utf-8")
        except OSError:
            continue
        haystack = path.stem + "\n" + content[:500]
        score = max(
            SequenceMatcher(None, user_query, haystack).ratio(),
            SequenceMatcher(None, query_keyword, path.stem).ratio(),
        )
        if best is None or score > best[0]:
            best = (score, path, content)
    if best and best[0] >= min_score:
        return best[1], best[2]
    return None


def generate_image_from_user_query(user_query: str) -> dict:
    user_query = user_query.strip()
    if not user_query:
        raise ValueError("用户问题不能为空。")

    reused = find_reusable_prompt(user_query)
    reused_prompt = False
    if reused:
        prompt_path, prompt_md = reused
        reused_prompt = True
    else:
        prompt_md, prompt_path = generate_prompt_file(user_query, output_dir=PROMPT_DIR)

    drawing_prompt = extract_prompt_text(prompt_md)
    final_prompt = f"{user_query}\n\n{drawing_prompt}".strip()
    image_paths = generate_image(final_prompt, user_query, output_dir=IMAGE_DIR)
    return {
        "prompt_path": prompt_path,
        "prompt_md": prompt_md,
        "drawing_prompt": drawing_prompt,
        "image_paths": image_paths,
        "reused_prompt": reused_prompt,
    }


def ensure_asset_dirs() -> None:
    for path in [BASEMENT_DIR, ASSET_DIR, IMAGE_DIR, PROMPT_DIR]:
        path.mkdir(parents=True, exist_ok=True)


def list_assets() -> list[str]:
    ensure_asset_dirs()
    files = []
    for path in BASEMENT_DIR.rglob("*"):
        if path.is_file():
            files.append(str(path.relative_to(BASEMENT_DIR)))
    return sorted(files)


def save_uploaded_assets(files: list | None) -> list[str]:
    ensure_asset_dirs()
    saved: list[str] = []
    for file_obj in files or []:
        src = Path(file_obj if isinstance(file_obj, str) else getattr(file_obj, "name", ""))
        if not src.exists() or not src.is_file():
            continue
        dest = ASSET_DIR / src.name
        if dest.exists():
            stem, suffix = dest.stem, dest.suffix
            index = 1
            while dest.exists():
                dest = ASSET_DIR / f"{stem}_{index}{suffix}"
                index += 1
        shutil.copy2(src, dest)
        saved.append(str(dest.relative_to(BASEMENT_DIR)))
    return saved


def asset_abs_path(relative_path: str) -> Path:
    ensure_asset_dirs()
    full = (BASEMENT_DIR / relative_path).resolve()
    if not str(full).lower().startswith(str(BASEMENT_DIR.resolve()).lower()):
        raise ValueError("资源路径越界。")
    return full


def delete_asset(relative_path: str) -> list[str]:
    if relative_path:
        path = asset_abs_path(relative_path)
        if path.exists() and path.is_file():
            path.unlink()
    return list_assets()
