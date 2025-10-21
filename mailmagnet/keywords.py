from __future__ import annotations
from typing import List, Dict
import re

"""Извлечение/прогноз ключевых слов по теме рассылки (YAKE → эвристика)."""
try:
    import yake  # опционально
    _YAKE_OK = True
except Exception:
    _YAKE_OK = False

_SEED_MAP: Dict[str, List[str]] = {
    "скидки": ["распродажа", "купон", "-20%", "промокод", "выгода", "акция", "экономия", "до конца недели"],
    "новинки": ["новая коллекция", "поступление", "релиз", "свежо", "анонс"],
    "доставка": ["бесплатная доставка", "курьер", "сроки", "отслеживание", "удобно"],
    "обучение": ["курс", "вебинар", "запись", "сертификат", "программа"],
    "праздники": ["подарки", "идеи", "праздничная подборка", "упаковка", "поздравления"],
    "событие": ["регистрация", "билеты", "расписание", "спикеры", "онлайн"],
    "подписка": ["бонус", "премиум", "расширенный доступ", "пробный период"],
}

def predict_keywords(topic: str, max_kw: int = 8) -> List[str]:
    """
    Возвращает до max_kw ключевых слов для темы topic.
    Сначала пытается YAKE (если установлен), иначе — словарь ассоциаций + токенизация.
    """
    t = topic.strip().lower()

    if _YAKE_OK:
        kw_extractor = yake.KeywordExtractor(lan="ru", n=1, top=max_kw)
        kws = [k for k, _ in kw_extractor.extract_keywords(topic)]
        if len(kws) < max_kw:
            kws += _SEED_MAP.get(t, [])[: (max_kw - len(kws))]
        seen, uniq = set(), []
        for k in kws:
            k = k.strip()
            if k and k not in seen:
                uniq.append(k); seen.add(k)
        return uniq[:max_kw]

    base = _SEED_MAP.get(t, [])
    parts = re.split(r"[\s,/|]+", t)
    parts = [p for p in parts if p]
    out = list(dict.fromkeys(parts + base))
    return (out or [t])[:max_kw]
