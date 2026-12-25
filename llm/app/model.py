"""로컬 LLM을 한 번 올려 두고 질문에 답하는 부분."""

import threading
import time
from dataclasses import dataclass

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


class InputTooLongError(Exception):
    pass


@dataclass
class Answer:
    text: str
    input_tokens: int
    output_tokens: int
    elapsed_ms: int


class LocalLLM:
    def __init__(self, model_id: str, device: str, max_input_tokens: int):
        self.model_id = model_id
        self.max_input_tokens = max_input_tokens
        # 로컬 캐시에 있는 모델만 쓴다 (인터넷에서 받지 않음).
        self.tokenizer = AutoTokenizer.from_pretrained(model_id, local_files_only=True)
        # GPU 메모리가 빠듯해서 일부가 CPU로 밀려나지 않게 GPU 하나에 전부 올린다.
        self.model = AutoModelForCausalLM.from_pretrained(
            model_id,
            local_files_only=True,
            device_map=device,
            dtype=torch.float16,
        )
        self.model.eval()
        # GPU는 하나라서 생성은 한 번에 하나씩만 한다.
        self._lock = threading.Lock()

    def ask(
        self,
        question: str,
        system: str | None,
        max_new_tokens: int,
        temperature: float,
    ) -> Answer:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": question})

        inputs = self.tokenizer.apply_chat_template(
            messages,
            add_generation_prompt=True,
            return_tensors="pt",
            return_dict=True,
        ).to(self.model.device)
        input_len = inputs["input_ids"].shape[1]
        if input_len > self.max_input_tokens:
            raise InputTooLongError(
                f"입력이 {input_len} 토큰이라 최대 {self.max_input_tokens} 토큰을 넘었습니다."
            )

        # temperature 0이면 항상 같은 답이 나오게 샘플링을 끈다.
        if temperature > 0:
            sampling = {"do_sample": True, "temperature": temperature}
        else:
            sampling = {"do_sample": False, "temperature": None, "top_p": None, "top_k": None}

        with self._lock:
            start = time.perf_counter()
            try:
                with torch.inference_mode():
                    output = self.model.generate(
                        **inputs, max_new_tokens=max_new_tokens, **sampling
                    )
            finally:
                # 실패해도 다음 요청을 위해 남은 메모리를 정리한다.
                del inputs
                torch.cuda.empty_cache()
            elapsed_ms = int((time.perf_counter() - start) * 1000)

        new_tokens = output[0][input_len:]
        return Answer(
            text=self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip(),
            input_tokens=input_len,
            output_tokens=len(new_tokens),
            elapsed_ms=elapsed_ms,
        )
