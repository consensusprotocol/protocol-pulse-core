"""pathc/local_model.py: path C's local model (the director, and the judge where one is used): gemma3:27b on the
shared GPU0 Ollama (127.0.0.1:11434), $0 a call.

It is used only after the owner and lease checks pass, and it never touches production's files:
- the GPU0 lease (gpu0.lease, wait_s=0): a held lease is LeaseBusy, never a wait in line;
- story_semantics.LocalLLM.start(): the listener is the GPU0-only Ollama (CUDA_VISIBLE_DEVICES=0), and the model's
  digest is read;
- gpu0.swap_to("ollama:gemma3:27b"): no foreign GPU0 user (gpu0.foreign), and room for the model;
- after the first answer, the runner must sit on GPU0 only (LocalLLM.gpu_placement);
- gpu0.release_all() on the way out unloads the model.
Ingestion is not disturbed: it runs its models on GPU1 and on Heimdall, never on this listener.
Replies are cached under CACHE (path C's output folder), keyed by sha256(model, digest, num_ctx, max_tokens, seed,
prompt). story_semantics.LocalLLM.chat_json is NOT used: its cache is production's data store."""
import contextlib
import hashlib
import json
import os
import urllib.request

import gpu0
import story_semantics as SS

CACHE = "/home/ultron/pp_pathc_out/llm_cache"
MODEL = SS.LLM_MODEL
HOST = SS.LLM_HOST
CTX = SS.LLM_CTX
OWNER = "pp-pathc director (local model, GPU0)"


class LocalModel:
    family = "local:gemma3"

    def __init__(self, cache_dir=CACHE, model=MODEL, host=HOST, log=print):
        self.cache_dir, self.model, self.host, self.log = cache_dir, model, host, log
        self.llm = None
        self.calls = self.hits = 0
        self.evidence = []

    @contextlib.contextmanager
    def session(self):
        os.environ["CUDA_VISIBLE_DEVICES"] = "0"            # story_semantics._gpu_guard; no in-process load is made
        os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        with gpu0.lease(OWNER, wait_s=0):
            self.llm = SS.LocalLLM(self.model, self.host).start()
            self.evidence.append({"listener_pid": self.llm.serve_pid, "serve_env": self.llm.serve_env,
                                  "digest": self.llm.digest})
            self.evidence.append({"swap_to": gpu0.swap_to("ollama:" + self.model)})
            try:
                yield self
            finally:
                try:
                    self.evidence.append({"release_all": gpu0.release_all()})
                finally:
                    self.llm = None

    def _key(self, prompt, max_tokens, seed):
        digest = getattr(self.llm, "digest", None) if self.llm else None
        return hashlib.sha256(json.dumps([self.model, digest, CTX, max_tokens, seed, prompt]).encode()).hexdigest()

    def ask(self, prompt, max_tokens, seed=7):
        return self.ask_messages([{"role": "user", "content": prompt}], max_tokens, seed)

    def ask_messages(self, messages, max_tokens, seed=7):
        """One answer to a conversation (STEP 7's corrective round: the first form and the software's feedback). The
        cache key is the whole conversation; a one-message conversation keys exactly as ask() always did."""
        if self.llm is None:
            raise RuntimeError("the local model is asked only inside session() (lease and owner checks)")
        prompt = messages[0]["content"] if len(messages) == 1 else json.dumps(messages, sort_keys=True)
        key = self._key(prompt, max_tokens, seed)
        path = os.path.join(self.cache_dir, key[:2], key + ".json")
        if os.path.exists(path):
            self.hits += 1
            with open(path, encoding="utf-8") as f:
                return json.load(f)["reply"]
        body = json.dumps({"model": self.model, "stream": False, "format": "json",
                           "messages": messages,
                           "options": {"temperature": 0, "seed": seed, "num_ctx": CTX, "num_predict": max_tokens}})
        req = urllib.request.Request(f"http://{self.host}/api/chat", data=body.encode(),
                                     headers={"Content-Type": "application/json"})
        resp = json.loads(urllib.request.urlopen(req, timeout=900).read())
        self.calls += 1
        if self.calls == 1:
            placement = self.llm.gpu_placement()
            self.evidence.append({"placement": placement})
            if placement and placement != ["0"]:
                raise RuntimeError(f"the local model's runner is not on GPU0 only: {placement}")
        reply = resp["message"]["content"]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"model": self.model, "digest": self.llm.digest, "seed": seed, "max_tokens": max_tokens,
                       "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "reply": reply,
                       "eval_count": resp.get("eval_count"), "prompt_eval_count": resp.get("prompt_eval_count"),
                       "total_duration_ns": resp.get("total_duration")}, f)
        os.replace(path + ".tmp", path)
        return reply
