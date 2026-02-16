from typing import List, Dict

# Safe context size for Mistral 7B on RTX 3060
MAX_CONTEXT_TOKENS = 1800


def build_context(
    tokenizer,
    system_prompt: str,
    messages: List[Dict[str, str]],
) -> str:
    """
    Build a prompt that fits within MAX_CONTEXT_TOKENS.
    Oldest messages are dropped first.
    """

    def format_messages(msgs):
        text = ""
        for m in msgs:
            role = m["role"].capitalize()
            text += f"{role}: {m['content']}\n"
        return text

    trimmed = messages[:]

    while True:
        conversation_text = format_messages(trimmed)
        prompt = f"{system_prompt}\n\n{conversation_text}Assistant:\n"

        token_count = len(tokenizer(prompt).input_ids)

        if token_count <= MAX_CONTEXT_TOKENS:
            return prompt

        # ✅ remove only the oldest message, do not assume pairs
        if len(trimmed) > 1:
            trimmed = trimmed[1:]
        else:
            # Emergency fallback
            return f"{system_prompt}\n\nAssistant:\n"
