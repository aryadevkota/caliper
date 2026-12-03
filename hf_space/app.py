"""Native Gradio Hugging Face Space for aryadevkota/Caliper (ZeroGPU A10G + CPU fallback).
Exposes api_name='chat' (/gradio_api/call/chat) for the Caliper web app on Render.
"""

import json
import os
import sys
import threading
from typing import Dict, List, Optional, Tuple

import gradio as gr
import torch
from huggingface_hub import list_repo_files
from transformers import AutoModelForCausalLM, AutoTokenizer

try:
    import spaces

    def gpu_decorator(fn):
        return spaces.GPU(duration=30)(fn)
except Exception:
    def gpu_decorator(fn):
        return fn

MODEL_REPO = os.environ.get("HF_MODEL_REPO", "aryadevkota/Caliper")
MODEL_FILE = os.environ.get("HF_MODEL_FILE", "")
BASE_TOKENIZER_REPO = os.environ.get("HF_BASE_TOKENIZER", "Qwen/Qwen2.5-1.5B-Instruct")
DEFAULT_SYSTEM_PROMPT = "You are Caliper, a warm, patient, and approachable sewing atelier companion."

_USE_CUDA = ("spaces" in sys.modules) or torch.cuda.is_available()
_DTYPE = torch.bfloat16 if _USE_CUDA else torch.float32

_model_lock = threading.Lock()
_tokenizer = None
_model = None


def _select_model_source(repo: str, explicit_file: str) -> Optional[str]:
    """Return GGUF filename if repo holds GGUF weights without HF safetensors, else None."""
    if explicit_file:
        return explicit_file
    files = list_repo_files(repo)
    has_hf_weights = "config.json" in files and any(f.endswith(".safetensors") for f in files)
    if has_hf_weights:
        return None
    ggufs = [f for f in files if f.lower().endswith(".gguf")]
    if not ggufs:
        return None
    for preferred_quant in ("q5_k_m", "q4_k_m"):
        match = next((f for f in ggufs if preferred_quant in f.lower()), None)
        if match:
            return match
    return ggufs[0]


def _load_model_and_tokenizer() -> Tuple[AutoTokenizer, AutoModelForCausalLM]:
    """Load tokenizer + model at module scope so ZeroGPU snapshots weights for fast GPU attachment."""
    gguf_file = _select_model_source(MODEL_REPO, MODEL_FILE)
    if gguf_file:
        try:
            tok = AutoTokenizer.from_pretrained(MODEL_REPO, gguf_file=gguf_file)
        except Exception:
            tok = AutoTokenizer.from_pretrained(BASE_TOKENIZER_REPO)
        mdl = AutoModelForCausalLM.from_pretrained(
            MODEL_REPO,
            gguf_file=gguf_file,
            torch_dtype=_DTYPE,
            low_cpu_mem_usage=True,
        )
    else:
        tok = AutoTokenizer.from_pretrained(MODEL_REPO)
        mdl = AutoModelForCausalLM.from_pretrained(
            MODEL_REPO,
            torch_dtype=_DTYPE,
            low_cpu_mem_usage=True,
        )

    if tok.pad_token_id is None and tok.eos_token_id is not None:
        tok.pad_token_id = tok.eos_token_id

    if _USE_CUDA:
        mdl = mdl.to("cuda")
    mdl.eval()
    return tok, mdl


def get_model_bundle() -> Tuple[AutoTokenizer, AutoModelForCausalLM]:
    global _tokenizer, _model
    if _tokenizer is None or _model is None:
        with _model_lock:
            if _tokenizer is None or _model is None:
                _tokenizer, _model = _load_model_and_tokenizer()
    return _tokenizer, _model


# Preload at startup so ZeroGPU snapshots weights before serving requests
get_model_bundle()


def _parse_messages(payload_or_prompt: str) -> List[Dict[str, str]]:
    raw = (payload_or_prompt or "").strip()
    if raw.startswith("["):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list) and all(
                isinstance(m, dict) and "role" in m and "content" in m for m in parsed
            ):
                return [{"role": str(m["role"]), "content": str(m["content"])} for m in parsed]
        except Exception:
            pass
    return [
        {"role": "system", "content": DEFAULT_SYSTEM_PROMPT},
        {"role": "user", "content": raw},
    ]


@gpu_decorator
def chat(payload_or_prompt: str) -> str:
    """Accepts either a JSON list of ChatML messages or a plain user prompt string."""
    raw = (payload_or_prompt or "").strip()
    if not raw:
        return "Tell me a bit about the sewing project or fabric you're working on!"

    tok, mdl = get_model_bundle()
    messages = _parse_messages(raw)

    if hasattr(tok, "apply_chat_template") and tok.chat_template:
        prompt_text = tok.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
    else:
        prompt_text = "\n".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>" for m in messages)
        prompt_text += "\n<|im_start|>assistant\n"

    inputs = tok(prompt_text, return_tensors="pt", truncation=True, max_length=2048)
    target_device = "cuda" if torch.cuda.is_available() else mdl.device
    inputs = {k: v.to(target_device) for k, v in inputs.items()}

    with torch.inference_mode():
        output_ids = mdl.generate(
            **inputs,
            max_new_tokens=512,
            do_sample=True,
            temperature=0.25,
            top_p=0.9,
            repetition_penalty=1.12,
            pad_token_id=tok.pad_token_id or tok.eos_token_id,
        )

    prompt_len = inputs["input_ids"].shape[-1]
    generated_ids = output_ids[0][prompt_len:]
    return tok.decode(generated_ids, skip_special_tokens=True).strip()


with gr.Blocks(title="Caliper Model API") as demo:
    gr.Markdown(f"### Caliper Sewing Companion Model (`{MODEL_REPO}`)")
    inp = gr.Textbox(label="Message or JSON messages", placeholder="How do I make a calico skirt?")
    btn = gr.Button("Send")
    out = gr.Textbox(label="Reply")
    btn.click(fn=chat, inputs=inp, outputs=out, api_name="chat")

if __name__ == "__main__":
    demo.launch()
