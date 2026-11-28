"""Provider transport configuration, isolated from sewing-domain tools.

Model SDKs load lazily so offline use never needs a working model service.
The agent keeps its explicit bounded tool loop and provider-specific message formats.
"""
import os
import urllib.request


def ollama_available() -> bool:
    if os.getenv('RENDER'):
        return False
    try:
        req = urllib.request.Request('http://127.0.0.1:11434/api/tags', headers={'User-Agent': 'CaliperAgent'})
        with urllib.request.urlopen(req, timeout=1.5) as response:
            return response.status == 200
    except Exception:
        return False


def ollama_client():
    import ollama
    return ollama.Client(host='http://127.0.0.1:11434', timeout=20.0)


def gemini_client(api_key=None):
    from google import genai
    from google.genai import types
    key = api_key or os.getenv('GEMINI_API_KEY')
    options = types.HttpOptions(timeout=20000)
    return genai.Client(api_key=key, http_options=options) if key else genai.Client(http_options=options)
