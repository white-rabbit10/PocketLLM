import os, json, time, hashlib, re
from typing import Optional, Dict, Any
from .config import CACHE_DIR, CACHE_MAX_BYTES
import Levenshtein
FUZZY_THRESHOLD = 0.90 

class DiskCache:
    def __init__(self, dir=CACHE_DIR, max_bytes=CACHE_MAX_BYTES):
        self.dir = dir
        self.max_bytes = max_bytes
        os.makedirs(dir, exist_ok=True)
        self.meta_path = os.path.join(dir, "meta.json")
        self.index: Dict[str, Dict[str, Any]] = {}
        self.total = 0
        self._load()

    def _load(self):
        try:
            with open(self.meta_path, "r", encoding="utf-8") as f:
                arr = json.load(f)
            for m in arr:
                self.index[m["key"]] = m
                self.total += m["size"]
        except Exception:
            pass

    def _persist(self):
        with open(self.meta_path, "w", encoding="utf-8") as f:
            json.dump(list(self.index.values()), f, indent=2)

    def inspect(self, prefix: Optional[str]=None):
        items = [m for m in self.index.values() if not prefix or m["key"].startswith(prefix)]
        return {"items": items, "totalBytes": self.total, "maxBytes": self.max_bytes}

    def get(self, key: str):
        m = self.index.get(key)
        if not m: return None
        try:
            with open(os.path.join(self.dir, m["payload"]), "r", encoding="utf-8") as f:
                text = f.read()
            m["lastAccess"] = int(time.time()*1000)
            m["hits"] = m.get("hits",0)+1
            self._persist()
            return {"text": text, "meta": m}
        except Exception:
            self.index.pop(key, None)
            self._persist()
            return None

    def put(self, key: str, text: str, latency_ms: int):
        fname = f"{key}.txt"
        p = os.path.join(self.dir, fname)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        size = len(text.encode("utf-8"))
        meta = {"key": key, "payload": fname, "size": size, "createdAt": int(time.time()*1000),
                "lastAccess": int(time.time()*1000), "hits": 0, "latencyMs": latency_ms}
        self.index[key] = meta
        self.total += size
        self._evict_if_needed()
        self._persist()

    def evict(self, key: Optional[str]=None, prefix: Optional[str]=None):
        keys = [k for k in list(self.index.keys()) if (key and k==key) or (prefix and k.startswith(prefix))]
        for k in keys:
            m = self.index.pop(k)
            try: os.remove(os.path.join(self.dir, m["payload"]))
            except: pass
            self.total -= m["size"]
        self._persist()
        return len(keys)

    def flush_all(self):
        for m in self.index.values():
            try: os.remove(os.path.join(self.dir, m["payload"]))
            except: pass
        self.index.clear()
        self.total = 0
        self._persist()

    def _evict_if_needed(self):
        if self.total <= self.max_bytes: return
        arr = sorted(self.index.values(), key=lambda m: m["lastAccess"])  # LRU
        while self.total > self.max_bytes and arr:
            m = arr.pop(0)
            self.index.pop(m["key"], None)
            try: os.remove(os.path.join(self.dir, m["payload"]))
            except: pass
            self.total -= m["size"]
    def fuzzy_get(self, prompt: str, params: dict, model: str):
        """Return nearest-matching cached result if similarity ≥ threshold."""
        from core.cache import cache_key
        norm_prompt = prompt.strip().lower()
        best_key, best_score = None, 0.0
        for meta in self.index.values():
            # retrieve small preview to compare
            try:
                with open(os.path.join(self.dir, meta["payload"]), "r", encoding="utf-8") as f:
                    sample = f.read(2000).lower()  # compare first ~ 2 KB
                score = Levenshtein.ratio(norm_prompt, sample)
                if score > best_score:
                    best_score, best_key = score, meta["key"]
            except Exception:
                continue
        if best_score >= FUZZY_THRESHOLD and best_key:
            print(f"[cache] fuzzy hit ({best_score:.2f}) → {best_key}")
            return self.get(best_key)
        return None

cache = DiskCache()

# def cache_key(prompt: str, params: dict, model: str):
#     obj = {"p": prompt, "params": params or {}, "model": model}
#     return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:32]

def cache_key(prompt: str, params: dict, model: str):
    prompt_norm = re.sub(r'\s+', ' ', prompt.strip().lower()).rstrip('.!? ')
    clean_params = {k: v for k, v in sorted(params.items()) if v not in [None, "", 0, 0.7]}
    obj = {"p": prompt_norm, "params": clean_params, "model": model}
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:32]