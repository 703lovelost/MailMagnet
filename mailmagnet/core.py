from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional
import re

from .keywords import predict_keywords
from .prompts import EMAIL_SYSTEM_PROMPT, EMAIL_USER_INSTRUCTION, FEW_SHOT_EMAIL_EXAMPLES
from .templates import HTML_TEMPLATE
from .utils import escape_html
from .generator import TextGenerator, GenerationConfig

@dataclass
class EmailParts:
    """Структура результата генерации письма."""
    subject: str
    body_paragraphs: List[str]
    cta_text: str
    cta_url: str

# Линии, похожие на инструкции и шаблоны, удаляем из финального текста,
# чтобы промпт не протекал в HTML.
_INSTRUCTION_PATTERNS = [
    r"^\s*Сгенерируйте письмо.*$",
    r"^\s*Ключевые слова:.*$",
    r"^\s*Обязательно включите.*$",
    r"^\s*Используйте CTA:.*$",
    r"^\s*Ссылка:.*$",
    r"^\s*Формат ответа:.*$",
    r"^\s*Тема:\s*<.*>$",
    r"^\s*Текст:\s*<.*>$",
    r"^\s*CTA:\s*<.*>$",
    r"^\s*URL:\s*<.*>$",
]

_INSTR_RE = re.compile("|".join(_INSTRUCTION_PATTERNS), flags=re.IGNORECASE | re.MULTILINE)

def _strip_instructions(text: str) -> str:
    """Удаляет строки, похожие на инструкции или описания формата ответа."""
    # Убираем заголовки промпта/примеров, если модель их повторила
    for hdr in (EMAIL_SYSTEM_PROMPT, FEW_SHOT_EMAIL_EXAMPLES):
        if text.startswith(hdr):
            text = text[len(hdr):].lstrip()
    kept: List[str] = []
    for line in text.splitlines():
        if _INSTR_RE.search(line):
            continue
        kept.append(line)
    cleaned = re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip()
    return cleaned

class MailMagnet:
    """
    Основной класс пайплайна MailMagnet:
    1) прогноз ключевых слов,
    2) генерация текста письма в дружеском стиле с обязательным CTA,
    3) рендер в HTML.
    """
    SUPPORTED_MODELS = [
        "distilgpt2",
        "gpt2",
        "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
        "sberbank-ai/rugpt3small_based_on_gpt2",
    ]

    def __init__(self, model_id: str = "distilgpt2", gen_cfg: Optional[GenerationConfig] = None):
        """
        Args:
            model_id: идентификатор локальной модели (из SUPPORTED_MODELS или кастомный).
            gen_cfg: параметры генерации (если None — используются значения по умолчанию).
        """
        if model_id not in self.SUPPORTED_MODELS:
            print(f"[MailMagnet] Внимание: модель '{model_id}' не в списке проверенных. Пытаемся загрузить...")
        self.gen_cfg = gen_cfg or GenerationConfig(model_id=model_id)
        self.generator = TextGenerator(self.gen_cfg)

    def generate_email_html(self, topic: str, cta_text: str, cta_url: str, max_kw: int = 8) -> str:
        """
        Генерирует готовый HTML письма.
        Args:
            topic: тема рассылки (например, "скидки").
            cta_text: текст кнопки CTA.
            cta_url: ссылка CTA.
            max_kw: максимум ключевых слов, прогнозируемых по теме.
        """
        kws = predict_keywords(topic, max_kw=max_kw)
        parts = self._generate_email_parts(topic=topic, keywords=kws, cta_text=cta_text, cta_url=cta_url)
        return self._render_html(parts)

    def generate_email_markdown(self, topic: str, cta_text: str, cta_url: str, max_kw: int = 8) -> str:
        """
        Генерирует Markdown-версию письма.
        См. параметры в generate_email_html.
        """
        kws = predict_keywords(topic, max_kw=max_kw)
        parts = self._generate_email_parts(topic=topic, keywords=kws, cta_text=cta_text, cta_url=cta_url)
        return self._render_markdown(parts)

    def _build_prompt(self, topic: str, keywords: List[str], cta_text: str, cta_url: str) -> str:
        """Собирает инструкцию для модели с few-shot примерами и списком ключевых слов."""
        kw_str = ", ".join(keywords[:8]) if keywords else topic
        user = EMAIL_USER_INSTRUCTION.format(topic=topic, keywords=kw_str)
        return (
            EMAIL_SYSTEM_PROMPT
            + "\n" + FEW_SHOT_EMAIL_EXAMPLES
            + "\n" + user
            + f"\nИспользуйте CTA: '{cta_text}'. Ссылка: {cta_url}.\n"
        )

    def _postprocess(self, raw: str) -> EmailParts:
        """
        Парсит ответ модели в структуру полей письма и очищает вывод
        от возможных следов промпта/инструкций.
        """
        # 1) Базовая очистка от инструкций
        text = _strip_instructions(raw.strip())

        # 2) Попытка вытащить явные поля
        subject = ""
        cta_text = ""
        cta_url = ""

        subj_m = re.search(r"(?im)^\s*Тема\s*:\s*(.+)$", text)
        if subj_m:
            subject = subj_m.group(1).strip()

        cta_m = re.search(r"(?im)^\s*CTA\s*:\s*(.+)$", text)
        if cta_m:
            cta_text = cta_m.group(1).strip()

        url_m = re.search(r"(?im)^\s*URL\s*:\s*(\S+)\s*$", text)
        if url_m:
            cta_url = url_m.group(1).strip()

        body_m = re.search(r"(?is)Текст\s*:\s*(.+?)(?:\nCTA:|\nURL:|\Z)", text)
        body = body_m.group(1).strip() if body_m else text

        # 3) Дополнительная очистка тела от строк-инструкций (если модель смешала поля и проза)
        body = _strip_instructions(body)

        # 4) Фоллбеки
        if not subject:
            subject = body.splitlines()[0][:70] if body else "Специальное предложение"
        if not cta_text:
            cta_text = "Узнать подробнее"
        if not cta_url:
            cta_url = "https://example.com"

        # 5) Параграфы
        paras = [p.strip() for p in re.split(r"\n\s*\n|\r\n\r\n|\n-\s*\n", body) if p.strip()]

        return EmailParts(subject=subject, body_paragraphs=paras[:], cta_text=cta_text, cta_url=cta_url)

    def _generate_email_parts(self, topic: str, keywords: List[str], cta_text: str, cta_url: str) -> EmailParts:
        """Генерирует черновик письма и приводит его к EmailParts с фоллбэками CTA/URL."""
        prompt = self._build_prompt(topic=topic, keywords=keywords, cta_text=cta_text, cta_url=cta_url)
        gen = self.generator.generate(prompt)
        parts = self._postprocess(gen)
        if parts.cta_text == "Узнать подробнее":
            parts.cta_text = cta_text
        if parts.cta_url == "https://example.com":
            parts.cta_url = cta_url
        return parts

    def _render_html(self, parts: EmailParts) -> str:
        """Формирует финальный HTML из структурированных полей (без «утечки» промпта)."""
        paragraphs_html = "\n".join(f"<p>{escape_html(p)}</p>" for p in parts.body_paragraphs)
        return HTML_TEMPLATE.format(
            subject=escape_html(parts.subject),
            paragraphs=paragraphs_html,
            cta_text=escape_html(parts.cta_text),
            cta_url=escape_html(parts.cta_url),
        )

    def _render_markdown(self, parts: EmailParts) -> str:
        """Формирует Markdown-версию письма."""
        paras_md = "\n\n".join(parts.body_paragraphs)
        return f"# {parts.subject}\n\n{paras_md}\n\n[**{parts.cta_text}**]({parts.cta_url})\n"
