import torch
import re
from transformers import AutoTokenizer, AutoModelForCausalLM, TextIteratorStreamer
from threading import Thread

MODEL_NAME = "mistralai/Mistral-7B-Instruct-v0.2"

SENTENCE_END_REGEX = re.compile(r"[.!?]")


class LLMEngine:
    def __init__(self):
        print("Loading model fully onto GPU...")

        # ✅ graceful, explicit failure
        assert torch.cuda.is_available(), "CUDA is required but not available."

        self.tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

        self.model = AutoModelForCausalLM.from_pretrained(
            MODEL_NAME,
            torch_dtype=torch.float16
        ).to("cuda")

        self.model.eval()

        # Warm-up run
        with torch.no_grad():
            warmup_inputs = self.tokenizer("Hello", return_tensors="pt").to("cuda")
            _ = self.model(**warmup_inputs)

        print("Model fully loaded and warmed up on GPU.")

    def stream_generate(self, prompt: str):
        inputs = self.tokenizer(prompt, return_tensors="pt").to("cuda")

        streamer = TextIteratorStreamer(
            self.tokenizer,
            skip_prompt=True,
            skip_special_tokens=True
        )

        generation_kwargs = dict(
            **inputs,
            streamer=streamer,
            max_new_tokens=120,
            temperature=0.4,
            do_sample=True,
            pad_token_id=self.tokenizer.eos_token_id,
        )

        thread = Thread(target=self.model.generate, kwargs=generation_kwargs)
        thread.start()

        buffer = ""
        sentence_count = 0

        try:
            for token in streamer:
                buffer += token

                # Prevent role leakage
                if "User:" in buffer or "Assistant:" in buffer:
                    break

                # Prevent lists / steps
                if re.search(r"\n\s*(\d+\.|-|\*)", buffer):
                    break

                sentence_count = len(SENTENCE_END_REGEX.findall(buffer))

                yield token

                if sentence_count >= 3:
                    break

        finally:
            # Drain queue to avoid buildup
            try:
                for _ in streamer:
                    pass
            except Exception:
                pass

            # Do not block request
            if thread.is_alive():
                thread.join(timeout=0)


# global instance
engine = LLMEngine()
