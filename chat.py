# dialogue_bridge.py
import requests, json, time

OLLAMA = "http://localhost:11434/api/chat"

def chat(model, messages):
    r = requests.post(OLLAMA, json={
        "model": model,
        "messages": messages,
        "stream": False
    })
    return r.json()["message"]["content"]

def run_dialogue(topic, turns=6):
    model_a = "llama3.2:3b"
    model_b = "llama3.2:3b"

    # Each model keeps its own conversation history
    history_a = [{"role": "system", "content": f"You are debating: {topic}. Take a position and defend it concisely."}]
    history_b = [{"role": "system", "content": f"You are debating: {topic}. Challenge what the other side says."}]

    print(f"\n=== Dialogue: {topic} ===\n")

    for i in range(turns):
        # Model A speaks
        reply_a = chat(model_a, history_a)
        print(f"[{model_a}]: {reply_a}\n")
        history_a.append({"role": "assistant", "content": reply_a})
        history_b.append({"role": "user",      "content": reply_a})
        time.sleep(0.5)

        # Model B responds
        reply_b = chat(model_b, history_b)
        print(f"[{model_b}]: {reply_b}\n")
        history_b.append({"role": "assistant", "content": reply_b})
        history_a.append({"role": "user",      "content": reply_b})
        time.sleep(0.5)

if __name__ == "__main__":
    run_dialogue("Does mountaineering healthier than running?", 3)