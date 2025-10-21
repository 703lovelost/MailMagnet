from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoModelForSeq2SeqLM
import torch

"""Обёртка над Transformers для лёгких локальных моделей."""

@dataclass
class GenerationConfig:
    """Параметры генерации для локальной модели."""
    model_id: str = "distilgpt2"
    max_new_tokens: int = 220
    temperature: float = 0.85
    top_p: float = 0.95
    repetition_penalty: float = 1.05
    device: Optional[str] = None  # "cuda" | "cpu" | None (auto)

class TextGenerator:
    """Простой генератор текста для CausalLM/Seq2Seq моделей."""
    def __init__(self, cfg: GenerationConfig):
        """Инициализация и загрузка модели/токенайзера."""
        self.cfg = cfg
        self.model_id = cfg.model_id
        self.device = cfg.device or ("cuda" if torch.cuda.is_available() else "cpu")
        self._load()

    def _is_seq2seq(self) -> bool:
        """Проверка модели на отношение к seq2seq архитектуре."""
        return any(x in self.model_id.lower() for x in ["t5", "mt5", "t-5"])

    def _load(self):
        """Загрузка модели в CPU/GPU."""
        if self._is_seq2seq():
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_id)
            self.model = AutoModelForSeq2SeqLM.from_pretrained(self.model_id)
        else:
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_id)
            self.model = AutoModelForCausalLM.from_pretrained(self.model_id)
        self.model.to(self.device)

    def generate(self, prompt: str) -> str:
        """Генерирует ответ модели по заданному промпту и возвращает чистый текст."""
        tok = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        with torch.no_grad():
            if self._is_seq2seq():
                out_ids = self.model.generate(
                    **tok,
                    max_new_tokens=self.cfg.max_new_tokens,
                    do_sample=True,
                    temperature=self.cfg.temperature,
                    top_p=self.cfg.top_p,
                    repetition_penalty=self.cfg.repetition_penalty,
                    eos_token_id=self.tokenizer.eos_token_id,
                )
            else:
                out_ids = self.model.generate(
                    **tok,
                    max_new_tokens=self.cfg.max_new_tokens,
                    do_sample=True,
                    temperature=self.cfg.temperature,
                    top_p=self.cfg.top_p,
                    repetition_penalty=self.cfg.repetition_penalty,
                    eos_token_id=self.tokenizer.eos_token_id,
                    pad_token_id=self.tokenizer.eos_token_id,
                )
        return self.tokenizer.decode(out_ids[0], skip_special_tokens=True).strip()
