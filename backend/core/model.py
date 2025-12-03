import time
from typing import Dict, Any, Callable

from .config import MODEL_IMPL, MODEL_PATH, MODEL_THREADS

class ModelAdapter:
    def name(self)->str: raise NotImplementedError
    def generate(self, prompt: str, params: Dict[str,Any], on_token: Callable[[str],None]) -> Dict[str,Any]: raise NotImplementedError

class MockModel(ModelAdapter):
    def name(self)->str: return "mock"
    def generate(self, prompt: str, params: Dict[str,Any], on_token):
        start = time.time()
        words = [w for w in prompt.split() if w]
        words = list(reversed(words))[:max(1, int(params.get('max_tokens', 64)))]
        text = ""
        for w in words:
            time.sleep(0.04)
            on_token(w + " ")
            text += (w + " ")
        return {"text": text.strip(), "tokens": len(words), "timings_ms": int((time.time()-start)*1000)}

_impl = None
try:
    if MODEL_IMPL == "llama_cpp":
        from llama_cpp import Llama  # type: ignore
        class LlamaCppModel(ModelAdapter):
            def __init__(self, path: str, threads: int):
                self.llm = Llama(model_path=path, n_threads=threads, n_ctx=2048, verbose=False)
            def name(self)->str: return "llama_cpp"
            def generate(self, prompt: str, params: Dict[str,Any], on_token):
                start = time.time()
                max_t = int(params.get("max_tokens", 128))
                text = ""
                for chunk in self.llm(prompt, max_tokens=max_t, stream=True, temperature=float(params.get("temperature", 0.7))):
                    t = chunk.get("choices",[{}])[0].get("text","")
                    if t:
                        on_token(t)
                        text += t
                return {"text": text, "tokens": len(text.split()), "timings_ms": int((time.time()-start)*1000)}
        _impl = LlamaCppModel(MODEL_PATH, MODEL_THREADS)
    else:
        _impl = MockModel()
except Exception:
    _impl = MockModel()

def get_model()->ModelAdapter:
    return _impl or MockModel()