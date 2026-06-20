"""
OpenAI-compatible inference server using transformers + FastAPI
替代 vLLM，在 Windows 上提供兼容的 /v1/chat/completions 接口
启动: python inference_server.py

注意：需要 PyTorch >= 2.7.0 以支持 RTX 5070 (Blackwell sm_120)
      如果使用 PyTorch 2.5.x，模型可加载但推理会报 CUDA kernel 错误
"""

import os
import sys
import time
import torch
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from contextlib import asynccontextmanager

# ============================================================
# Monkey-patches for compatibility
# ============================================================
# PyTorch 2.5.x 缺少 float8_e8m0fnu，transformers 5.x 需要它
if not hasattr(torch, 'float8_e8m0fnu'):
    torch.float8_e8m0fnu = type('dtype', (), {
        'is_floating_point': True,
        'itemsize': 1,
    })()

# transformers 5.x 的 _initialize_missing_keys 会因 tied embeddings 报错
from transformers.modeling_utils import PreTrainedModel
_original_init_missing = PreTrainedModel._initialize_missing_keys
PreTrainedModel._initialize_missing_keys = lambda self, is_quantized: None

from transformers import AutoModelForCausalLM, AutoTokenizer

# 恢复原始方法
PreTrainedModel._initialize_missing_keys = _original_init_missing

# ============================================================
# 配置
# ============================================================
MODEL_PATH = os.getenv("MODEL_PATH", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "Qwen3___5-4B"
))
PORT = int(os.getenv("PORT", "8000"))
HOST = os.getenv("HOST", "0.0.0.0")
MAX_MODEL_LEN = int(os.getenv("MAX_MODEL_LEN", "16384"))

model = None
tokenizer = None
device = "cuda" if torch.cuda.is_available() else "cpu"


@asynccontextmanager
async def lifespan(app: FastAPI):
    global model, tokenizer
    print(f"[INFO] 加载模型: {MODEL_PATH}")
    print(f"[INFO] 设备: {device}")
    if device == "cuda":
        print(f"[INFO] GPU: {torch.cuda.get_device_name(0)}")
        mem = torch.cuda.get_device_properties(0).total_memory
        print(f"[INFO] VRAM 总量: {mem/1024**3:.1f}GB")
    t0 = time.time()

    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, trust_remote_code=True)
    print(f"[INFO] Tokenizer 加载完成")

    # 临时禁用 _initialize_missing_keys 避免 tied embeddings 报错
    PreTrainedModel._initialize_missing_keys = lambda self, is_quantized: None

    model = AutoModelForCausalLM.from_pretrained(
        MODEL_PATH,
        torch_dtype=torch.bfloat16 if device == "cuda" else torch.float32,
        device_map="auto" if device == "cuda" else None,
        trust_remote_code=True,
    )

    PreTrainedModel._initialize_missing_keys = _original_init_missing

    # 修复 lm_head 权重
    if hasattr(model, 'lm_head') and hasattr(model.model, 'embed_tokens'):
        if model.lm_head.weight.data_ptr() != model.model.embed_tokens.weight.data_ptr():
            model.lm_head.weight.data.copy_(model.model.embed_tokens.weight.data)
            print("[INFO] 已修复 lm_head 权重")

    if device == "cpu":
        model = model.to(device)

    print(f"[INFO] 模型加载完成，耗时 {time.time() - t0:.1f}s")
    if device == "cuda":
        print(f"[INFO] 显存占用: {torch.cuda.memory_allocated()/1024**3:.1f}GB")
    print(f"[INFO] 服务启动: http://{HOST}:{PORT}")
    yield

    del model; del tokenizer
    if device == "cuda":
        torch.cuda.empty_cache()


app = FastAPI(title="Qwen3.5-4B Inference Server", lifespan=lifespan)


class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    model: str = "Qwen3.5-4B"
    messages: List[Message]
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4096, ge=1, le=32768)
    top_p: float = Field(default=0.9, ge=0.0, le=1.0)
    stream: bool = False

class ChatChoice(BaseModel):
    index: int = 0
    message: Message
    finish_reason: str = "stop"

class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

class ChatResponse(BaseModel):
    id: str = "chatcmpl-local"
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[ChatChoice]
    usage: Usage

class ModelInfo(BaseModel):
    id: str
    object: str = "model"
    created: int

class ModelList(BaseModel):
    object: str = "list"
    data: List[ModelInfo]


@app.get("/health")
async def health():
    return {"status": "ok", "model": os.path.basename(MODEL_PATH)}

@app.get("/v1/models")
async def list_models():
    return ModelList(data=[ModelInfo(id="Qwen3.5-4B", created=int(time.time()))])

@app.post("/v1/chat/completions", response_model=ChatResponse)
async def chat_completions(req: ChatRequest):
    global model, tokenizer

    messages = [{"role": m.role, "content": m.content} for m in req.messages]
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)

    inputs = tokenizer(text, return_tensors="pt")
    if device == "cuda":
        inputs = {k: v.cuda() for k, v in inputs.items()}

    prompt_tokens = inputs["input_ids"].shape[1]
    max_new = min(req.max_tokens, MAX_MODEL_LEN - prompt_tokens - 1)
    if max_new <= 0:
        raise HTTPException(status_code=400, detail="输入文本过长")

    with torch.no_grad():
        outputs = model.generate(
            **inputs, max_new_tokens=max_new,
            temperature=req.temperature if req.temperature > 0 else 1.0,
            top_p=req.top_p, do_sample=req.temperature > 0,
            pad_token_id=tokenizer.eos_token_id,
        )

    generated_ids = outputs[0][prompt_tokens:]
    response_text = tokenizer.decode(generated_ids, skip_special_tokens=True)

    return ChatResponse(
        id=f"chatcmpl-{int(time.time()*1000)}", created=int(time.time()),
        model=req.model,
        choices=[ChatChoice(message=Message(role="assistant", content=response_text))],
        usage=Usage(prompt_tokens=prompt_tokens, completion_tokens=len(generated_ids),
                     total_tokens=prompt_tokens + len(generated_ids)),
    )


if __name__ == "__main__":
    print("=" * 50)
    print("  Qwen3.5-4B 推理服务器 (transformers)")
    print(f"  模型: {MODEL_PATH}")
    print(f"  端口: {PORT}")
    print("=" * 50)
    uvicorn.run(app, host=HOST, port=PORT, log_level="info")
