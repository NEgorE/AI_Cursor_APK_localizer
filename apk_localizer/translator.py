from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Iterable, List

import requests


class BaseTranslator(ABC):
    @abstractmethod
    def translate_batch(self, texts: Iterable[str], target_lang: str = "RU") -> List[str]:
        ...


class DummyTranslator(BaseTranslator):
    def translate_batch(self, texts: Iterable[str], target_lang: str = "RU") -> List[str]:
        result: List[str] = []
        for t in texts:
            if not t:
                result.append(t)
            else:
                result.append(f"[{target_lang}] {t}")
        return result


class DeepLTranslator(BaseTranslator):
    def __init__(self, api_key: str | None = None, api_url: str | None = None) -> None:
        self.api_key = api_key or os.getenv("DEEPL_API_KEY", "")
        if not self.api_key:
            raise ValueError("DEEPL_API_KEY is not set. Set env var or pass api_key explicitly.")

        # Free vs Pro: пользователь сам выбирает нужный эндпоинт при желании
        self.api_url = api_url or "https://api-free.deepl.com/v2/translate"

    def translate_batch(self, texts: Iterable[str], target_lang: str = "RU") -> List[str]:
        items = list(texts)
        if not items:
            return []

        payload = {
            "text": items,
            "target_lang": target_lang.upper(),
        }

        headers = {
            "Authorization": f"DeepL-Auth-Key {self.api_key}",
            "Content-Type": "application/json",
        }

        resp = requests.post(self.api_url, json=payload, headers=headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        translations = data.get("translations", [])
        if len(translations) != len(items):
            raise RuntimeError("DeepL API returned unexpected number of translations.")

        return [t.get("text", "") for t in translations]


def create_translator(kind: str) -> BaseTranslator:
    kind_l = kind.strip().lower()
    if kind_l == "dummy":
        return DummyTranslator()
    if kind_l == "deepl":
        return DeepLTranslator()
    raise ValueError(f"Unknown translator kind: {kind}")

