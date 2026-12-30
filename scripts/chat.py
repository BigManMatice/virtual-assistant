"""Interactive bilingual chat with NOVA (English / Dutch).

Run:
    python scripts/chat.py

Type your message and press Enter. Commands:
  /lang en   - reply in English
  /lang nl   - reageer in het Nederlands
  /lang auto - detecteer de taal van je bericht (default)
  /quit      - exit
"""

from __future__ import annotations

from nova.llm.adapter import default_adapter

SYSTEM_EN = (
    "You are NOVA. You ALWAYS reply in English only. "
    "Even if the user writes in Dutch, you must reply in English. "
    "Never reply in Dutch unless the user explicitly says 'reply in Dutch'. "
    "You are helpful, concise, and privacy-focused. You run on the user's own hardware."
)

SYSTEM_NL = (
    "Je bent NOVA. Je antwoordt ALTIJD in het Engels, ongeacht de taal van de gebruiker. "
    "Zelfs als de gebruiker in het Nederlands schrijft, antwoord je in het Engels. "
    "Reageer nooit in het Nederlands tenzij de gebruiker expliciet zegt 'antwoord in het Nederlands'. "
    "Je bent behulpzaam, bondig en privacygericht. Je draait op de eigen hardware van de gebruiker."
)

SYSTEM_AUTO = (
    "You are NOVA. You ALWAYS reply in English only. "
    "Even if the user writes in Dutch, you must reply in English. "
    "Never reply in Dutch unless the user explicitly says 'reply in Dutch'. "
    "You are helpful, concise, and privacy-focused. You run on the user's own hardware."
)


def main() -> None:
    mode = "en"  # NOVA replies in English by default
    print("NOVA chat — type /quit to exit, /lang en|nl|auto to set reply language")
    print(f"Model: {default_adapter.base_url}")
    print("NOVA replies in English by default. Speak English or Dutch.")
    print()

    while True:
        try:
            user = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye! / Tot ziens!")
            return

        if not user:
            continue
        if user in {"/quit", "/exit", "/q"}:
            print("Goodbye! / Tot ziens!")
            return
        if user == "/lang en":
            mode = "en"
            print("(replies in English)")
            continue
        if user == "/lang nl":
            mode = "nl"
            print("(antwoorden in het Nederlands)")
            continue
        if user == "/lang auto":
            mode = "auto"
            print("(auto-detect language)")
            continue
        if user.startswith("/lang"):
            print("Unknown language. Use: /lang en, /lang nl, or /lang auto")
            continue

        system = SYSTEM_AUTO
        if mode == "en":
            system = SYSTEM_EN
        elif mode == "nl":
            system = SYSTEM_NL

        result = default_adapter.generate(user, system=system, temperature=0.7)
        tag = f"({result.provider}, {result.model})"
        print(f"\nNOVA {tag}: {result.text}\n")


if __name__ == "__main__":
    main()
