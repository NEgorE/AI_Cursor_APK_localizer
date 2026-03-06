from __future__ import annotations

import argparse
import os
import sys

from .apk_tools import process_apk
from .translator import create_translator


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Перевод строк APK на русский язык (создаёт values-ru/strings.xml и новый APK)."
    )
    parser.add_argument(
        "--apk",
        required=True,
        help="Путь к исходному APK файлу.",
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        help="Каталог, куда сохранить новый APK.",
    )
    parser.add_argument(
        "--translator",
        choices=["dummy", "deepl"],
        default="dummy",
        help="Тип переводчика: dummy (заглушка) или deepl (через DeepL API). По умолчанию dummy.",
    )
    parser.add_argument(
        "--target-lang",
        default="RU",
        help="Код целевого языка (по умолчанию RU).",
    )
    parser.add_argument(
        "--no-translate",
        action="store_true",
        help="Не менять строки (просто пересобрать APK с фиксом манифеста/ресурсов).",
    )
    parser.add_argument(
        "--sign",
        action="store_true",
        help="Подписать итоговый APK с помощью apksigner.",
    )
    parser.add_argument(
        "--keystore",
        help="Путь к keystore (.jks / .keystore) для подписи APK. "
        "Если не указано, используется переменная окружения APK_SIGN_KEYSTORE.",
    )
    parser.add_argument(
        "--ks-pass",
        help="Пароль к keystore. Можно также задать в переменной окружения APK_SIGN_KS_PASS.",
    )
    parser.add_argument(
        "--key-alias",
        help="Алиас ключа в keystore. Можно также задать в переменной окружения APK_SIGN_KEY_ALIAS.",
    )
    parser.add_argument(
        "--key-pass",
        help="Пароль к ключу (если отличается от ks-pass). "
        "Можно также задать в переменной окружения APK_SIGN_KEY_PASS.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    translator = None if args.no_translate else create_translator(args.translator)

    # Настройки подписи (если включена)
    sign = bool(args.sign)
    keystore = args.keystore or os.getenv("APK_SIGN_KEYSTORE")
    ks_pass = args.ks_pass or os.getenv("APK_SIGN_KS_PASS")
    key_alias = args.key_alias or os.getenv("APK_SIGN_KEY_ALIAS")
    key_pass = args.key_pass or os.getenv("APK_SIGN_KEY_PASS")

    try:
        result_apk = process_apk(
            apk_path=args.apk,
            output_dir=args.output_dir,
            translator=translator,
            target_lang=args.target_lang,
            sign=sign,
            keystore=keystore,
            ks_pass=ks_pass,
            key_alias=key_alias,
            key_pass=key_pass,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1

    print(f"Готово. Новый APK: {result_apk}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

