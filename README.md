# llm_chat

Small Python demos that talk to a **local LLM** through [Ollama](https://ollama.com/)’s HTTP API (no cloud keys).

- **`chat.py`** — Two models take turns debating a topic (each keeps its own history). Defaults to `llama3.2:3b` for both sides.
- **`game.py`** — A grid “agent” game: the model chooses moves (`up` / `down` / `left` / `right`) to reach an apple and avoid a trap. Defaults to `llama3.2`.

You need **Ollama running** on your machine (default URL: `http://localhost:11434`).

---

## Download models (Ollama)

Install Ollama from [ollama.com/download](https://ollama.com/download), then pull one or more models. Names must match what you set in the scripts.

```bash
ollama pull llama3.2
ollama pull llama3.2:3b
```

Other popular options (pick what fits your GPU/RAM):

| Model | Example pull command |
|--------|----------------------|
| Llama 3.2 | `ollama pull llama3.2` or `ollama pull llama3.2:3b` |
| Llama 3.1 | `ollama pull llama3.1` or `ollama pull llama3.1:8b` |
| Mistral | `ollama pull mistral` or `ollama pull mistral:7b` |
| Phi | `ollama pull phi3` or `ollama pull phi3:mini` |
| Gemma | `ollama pull gemma2` or `ollama pull gemma2:2b` |
| Qwen | `ollama pull qwen2.5` or `ollama pull qwen2.5:7b` |
| Code Llama | `ollama pull codellama` |

List what you already have: `ollama list`.  
Search the library: [ollama.com/library](https://ollama.com/library).

After pulling, if you use a different tag than the defaults, update `model_a` / `model_b` in `chat.py` and `MODEL` in `game.py` to match the name shown by `ollama list`.

---

## Install (Python)

Python 3 is required. Install the only direct dependency:

```bash
pip install requests
```

(Optional) use a virtual environment first:

```bash
python3 -m venv env
source env/bin/activate   # Linux/macOS
# env\Scripts\activate    # Windows
pip install requests
```

---

## How to run

1. Start Ollama (usually it runs as a background service after install).
2. Ensure the models you need are pulled (see above).
3. From this project directory:

```bash
python chat.py
```

```bash
python game.py
```

If you get connection errors, confirm Ollama is up and that `curl http://localhost:11434/api/tags` returns JSON.
