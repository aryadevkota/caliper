"""Native Gradio Hugging Face Space for aryadevkota/Caliper (supports ZeroGPU and CPU Basic).
Exposes api_name='chat' (/gradio_api/call/chat) for the Caliper web app on Render.
"""

import json
import os
import threading
from typing import Optional

import gradio as gr
from huggingface_hub import hf_hub_download, list_repo_files
from llama_cpp import Llama

try:
    import spaces
    gpu_decorator = spaces.GPU
except Exception:
    gpu_decorator = lambda fn: fn

MODEL_REPO = os.environ.get("HF_MODEL_REPO", "aryadevkota/Caliper")
MODEL_FILE = os.environ.get("HF_MODEL_FILE", "")

_llm: Optional[Llama] = None
_llm_lock = threading.Lock()


def _find_gguf(repo: str, explicit: str) -> str:
    if explicit:
        return hf_hub_download(repo_id=repo, filename=explicit)
    files = list_repo_files(repo)
    ggufs = [f for f in files if f.lower().endswith(".gguf")]
    preferred = next((f for f in ggufs if "q4_k_m" in f.lower()), ggufs[0])
    return hf_hub_download(repo_id=repo, filename=preferred)


def get_llm() -> Llama:
    global _llm
    if _llm is None:
        with _llm_lock:
            if _llm is None:
                _llm = Llama(
                    model_path=_find_gguf(MODEL_REPO, MODEL_FILE),
                    n_ctx=2048,
                    n_threads=int(os.environ.get("LLAMA_THREADS", "2")),
                    chat_format="chatml",
                )
    return _llm


@gpu_decorator
def chat(payload_or_prompt: str) -> str:
    """Accepts either a JSON list of ChatML messages or a plain user prompt string."""
    raw = (payload_or_prompt or "").strip()
    if not raw:
        return "Tell me a bit about the sewing project or fabric you're working on!"

    messages = None
    if raw.startswith("["):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list) and all(isinstance(m, dict) and "role" in m and "content" in m for m in parsed):
                messages = parsed
        except Exception:
            messages = None

    if messages is None:
        messages = [
            {"role": "system", "content": "You are Caliper, a warm, patient, and approachable sewing atelier companion."},
            {"role": "user", "content": raw},
        ]

    llm = get_llm()
    with _llm_lock:
        out = llm.create_chat_completion(
            messages=messages,
            temperature=0.25,
            max_tokens=512,
        )
    return out["choices"][0]["message"]["content"]


with gr.Blocks(title="Caliper Model API") as demo:
    gr.Markdown(f"### Caliper Sewing Companion Model (`{MODEL_REPO}`)")
    inp = gr.Textbox(label="Message or JSON messages", placeholder="How do I make a calico skirt?")
    btn = gr.Button("Send")
    out = gr.Textbox(label="Reply")
    btn.click(fn=chat, inputs=inp, outputs=out, api_name="chat")

if __name__ == "__main__":
    demo.launch()
