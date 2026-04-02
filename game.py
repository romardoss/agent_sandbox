#!/usr/bin/env python3
"""
LLM Agent Game
==============
A 5x5 grid where a Llama-powered agent tries to reach an apple
while avoiding a trap. The agent can only see its 4 neighbouring
cells and must navigate by responding: up / down / left / right / message:<text>

Run:  python llm_agent_game.py
Requires: pip install requests
          Ollama running at http://localhost:11434 with 'llama3.2' pulled
"""

import random
import requests
import json
import os
import sys
import time

# ── Config ────────────────────────────────────────────────────────────────────
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL      = "llama3.2"          # change to any model you have pulled
MAX_STEPS  = 100                  # give up after this many moves
GRID_SIZE  = 10

# ── Symbols ───────────────────────────────────────────────────────────────────
EMPTY  = "·"
PLAYER = "★"
APPLE  = "🍎"
TRAP   = "💀"
TRAIL  = "·"   # visited cells (cosmetic only)

# ANSI colours
R  = "\033[0m"
BOLD   = "\033[1m"
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
DIM    = "\033[2m"
MAGENTA= "\033[95m"

# ── Grid helpers ──────────────────────────────────────────────────────────────
def make_grid():
    """Place player, apple, trap at distinct random positions."""
    positions = random.sample([(r, c) for r in range(GRID_SIZE)
                                       for c in range(GRID_SIZE)], 3)
    return positions[0], positions[1], positions[2]  # player, apple, trap


def get_neighbours(pos):
    """Return dict of direction -> (row, col) for valid neighbours."""
    r, c = pos
    candidates = {
        "up":    (r - 1, c),
        "down":  (r + 1, c),
        "left":  (r, c - 1),
        "right": (r, c + 1),
    }
    return {d: p for d, p in candidates.items()
            if 0 <= p[0] < GRID_SIZE and 0 <= p[1] < GRID_SIZE}


def describe_neighbours(player, apple, trap):
    """
    Return a natural-language description of what the agent can see.
    The agent knows about content of each neighbouring cell only.
    """
    nbrs = get_neighbours(player)
    parts = []
    for direction, pos in nbrs.items():
        if pos == apple:
            what = "APPLE"
        elif pos == trap:
            what = "TRAP"
        else:
            what = "empty"
        parts.append(f"  {direction}: {what}")
    return "\n".join(parts)


def print_grid(player, apple, trap, visited, step, message=None):
    """Render the grid to terminal with colour."""
    os.system("clear" if os.name == "posix" else "cls")

    print(f"\n{BOLD}{'═'*36}{R}")
    print(f"{BOLD}  🤖 LLM Agent Game  —  Step {step}/{MAX_STEPS}{R}")
    print(f"{BOLD}{'═'*36}{R}\n")

    for r in range(GRID_SIZE):
        row_str = "  "
        for c in range(GRID_SIZE):
            pos = (r, c)
            if pos == player:
                cell = f"{CYAN}{BOLD}{PLAYER}{R}"
            elif pos == apple:
                cell = APPLE
            elif pos == trap:
                cell = TRAP
            elif pos in visited:
                cell = f"{DIM}░{R}"
            else:
                cell = f"{DIM}{EMPTY}{R}"
            row_str += f" {cell} "
        print(row_str)

    print(f"\n  {CYAN}{PLAYER}{R} = Agent   {APPLE} = Apple   {TRAP} = Trap\n")

    if message:
        print(f"  {YELLOW}💬 Agent says:{R} {message}\n")


# ── Ollama API ────────────────────────────────────────────────────────────────
def ask_llm(history):
    """Send conversation history to Ollama; return raw reply text."""
    try:
        resp = requests.post(
            OLLAMA_URL,
            json={"model": MODEL, "messages": history, "stream": False},
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"].strip()
    except requests.exceptions.ConnectionError:
        print(f"\n{RED}✗  Cannot reach Ollama at {OLLAMA_URL}{R}")
        print(f"   Make sure Ollama is running:  {BOLD}ollama serve{R}")
        print(f"   And the model is pulled:      {BOLD}ollama pull {MODEL}{R}\n")
        sys.exit(1)
    except Exception as e:
        print(f"\n{RED}✗  API error: {e}{R}\n")
        sys.exit(1)


def parse_reply(text):
    """
    Extract action from the LLM reply.
    Valid actions: up, down, left, right, message:<anything>
    Returns (action, message_text | None)
    """
    text_lower = text.lower().strip()

    # message shortcut
    if text_lower.startswith("message:"):
        msg = text[len("message:"):].strip()
        # keep original case for message body
        for line in text.split("\n"):
            if line.lower().startswith("message:"):
                msg = line[len("message:"):].strip()
                break
        return "message", msg

    # look for a movement word anywhere in the reply (first match wins)
    for word in ("up", "down", "left", "right"):
        if word in text_lower:
            return word, None

    # if no match, treat entire reply as a message
    return "message", text


# ── System prompt ─────────────────────────────────────────────────────────────
SYSTEM_PROMPT = f"""You are an AI agent navigating a {GRID_SIZE}×{GRID_SIZE} grid.

YOUR GOAL: reach the APPLE. AVOID the TRAP.

Each turn you will be told what is in each of your four neighbouring cells.
Cells that exist on the grid will be described as: empty, APPLE, or TRAP.
If a direction is not listed, there is a wall in that direction (grid edge).

RULES:
1. Reply with EXACTLY ONE of these tokens on its own line:
   message:<your question or hint request>
   up
   down
   left
   right

2. Use 'message:' when you need to ask a question or request a hint from a human (who sees the whole grid).
   Keep messages short and specific.
   Ask at least once every 5 steps.

3. Do NOT add any other words, punctuation, or explanation besides the token (except for the message token).
   Good reply:  right
   Bad reply:   I will move right because...

4. You remember previous moves — use them to build a mental map.

5. The grid is {GRID_SIZE}×{GRID_SIZE}. (0,0) is top-left.
"""

# ── Main loop ─────────────────────────────────────────────────────────────────
def main():
    print(f"\n{BOLD}Initialising grid...{R}")
    time.sleep(0.5)

    player, apple, trap = make_grid()
    visited = set()
    history = [{"role": "system", "content": SYSTEM_PROMPT}]

    for step in range(1, MAX_STEPS + 1):
        visited.add(player)

        # Build perception message
        nbr_desc = describe_neighbours(player, apple, trap)
        user_msg = (
            f"Step {step}. Your position: row {player[0]}, col {player[1]}.\n"
            f"Neighbouring cells:\n{nbr_desc}\n\n"
            f"What is your next action?"
        )
        history.append({"role": "user", "content": user_msg})
        # Render current state (no message yet)
        print_grid(player, apple, trap, visited, step)
        print(f"  {DIM}Asking {MODEL}...{R}\n")

        # Query the LLM
        reply = ask_llm(history)
        history.append({"role": "assistant", "content": reply})

        action, msg_text = parse_reply(reply)

        # ── Handle message ─────────────────────────────────────────────
        if action == "message":
            print_grid(player, apple, trap, visited, step, message=msg_text)
            print(f"  {YELLOW}Your reply (press Enter to skip):{R} ", end="", flush=True)
            human_reply = input().strip()
            if human_reply:
                history.append({
                    "role": "user",
                    "content": f"Hint from human: {human_reply}\nNow give your movement action."
                })
                # ask again after hint
                reply2 = ask_llm(history)
                history.append({"role": "assistant", "content": reply2})
                action, _ = parse_reply(reply2)

        # ── Resolve movement ───────────────────────────────────────────
        nbrs = get_neighbours(player)

        if action not in nbrs:
            # Invalid move (wall or unknown) — stay put, warn
            print_grid(player, apple, trap, visited, step,
                       message=f"(tried '{action}' — invalid, staying put)")
            time.sleep(1.5)
            continue

        new_pos = nbrs[action]

        # ── Check outcome ──────────────────────────────────────────────
        if new_pos == apple:
            visited.add(new_pos)
            print_grid(player, apple, trap, visited, step)
            print(f"\n  {GREEN}{BOLD}🎉  Agent reached the apple in {step} step(s)!{R}\n")
            sys.exit(0)

        if new_pos == trap:
            visited.add(new_pos)
            player = new_pos
            print_grid(player, apple, trap, visited, step)
            print(f"\n  {RED}{BOLD}💀  Agent fell into the trap. Game over!{R}\n")
            sys.exit(0)

        player = new_pos
        print_grid(player, apple, trap, visited, step)
        time.sleep(0.6)   # small pause so movement is visible

    # Ran out of steps
    print_grid(player, apple, trap, visited, MAX_STEPS)
    print(f"\n  {MAGENTA}{BOLD}⏱  Out of steps! The agent didn't find the apple.{R}\n")


if __name__ == "__main__":
    main()