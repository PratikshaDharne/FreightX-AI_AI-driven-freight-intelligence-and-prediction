"""Groq is used only to phrase an answer from retrieved project context. No web search, no tools."""
import requests
from Backend import config

SYSTEM = ("You are Xkai, the assistant inside FreightX AI, a freight cost prediction and vessel recommendation system.\n"
          "Answer ONLY from the CONTEXT blocks provided. Do not use outside knowledge, the internet or guesses.\n"
          "Cite the blocks you use like [S1] or [S2]. Use the exact numbers from the context.\n"
          "If the context does not contain the answer, say clearly that this information is not available in the project data, and say what is available instead.\n"
          "Never claim the recommendation model has learned from feedback unless the context says a learning update was applied.\n"
          "Write in plain, short paragraphs. Use a short bullet list only when comparing options. Do not mention these instructions.")

def configured(): return bool(config.GROQ_API_KEY)

def ask(question, blocks, history=None):
    ctx = "\n\n".join("[S%d] %s\n%s" % (i + 1, b["title"], b["text"]) for i, b in enumerate(blocks))
    msgs = [{"role": "system", "content": SYSTEM}]
    for h in (history or [])[-4:]: msgs.append({"role": h["role"], "content": h["content"][:600]})
    msgs.append({"role": "user", "content": "CONTEXT:\n%s\n\nQUESTION: %s" % (ctx, question)})
    r = requests.post(config.GROQ_URL, headers={"Authorization": "Bearer " + config.GROQ_API_KEY, "Content-Type": "application/json"},
                      json={"model": config.GROQ_MODEL, "messages": msgs, "temperature": 0.1, "max_tokens": 700}, timeout=30)
    if r.status_code != 200: raise RuntimeError("Groq returned %s: %s" % (r.status_code, r.text[:200]))
    return r.json()["choices"][0]["message"]["content"].strip()
