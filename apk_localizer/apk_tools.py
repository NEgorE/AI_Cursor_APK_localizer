from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Tuple
from xml.etree import ElementTree as ET
import re


def _apktool_command() -> str:
    """
    Возвращает команду для запуска apktool.

    Приоритет:
    1. Переменная окружения APKTOOL_EXE (полный путь к apktool.bat / .exe / .jar).
    2. Просто 'apktool' (ожидается, что в PATH есть apktool.bat).
    """
    env_cmd = os.getenv("APKTOOL_EXE")
    if env_cmd:
        return env_cmd
    return "apktool"


def _apksigner_command() -> str:
    """
    Возвращает команду для запуска apksigner.

    Приоритет:
    1. Переменная окружения APKSIGNER_EXE (полный путь к apksigner.bat / .exe).
    2. Просто 'apksigner' (ожидается, что в PATH есть apksigner).
    """
    env_cmd = os.getenv("APKSIGNER_EXE")
    if env_cmd:
        return env_cmd
    return "apksigner"


def run_apktool_decode(apk_path: Path, out_dir: Path) -> None:
    cmd = [_apktool_command(), "d", "-f", "-o", str(out_dir), str(apk_path)]
    try:
        subprocess.run(cmd, check=True)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            "Не удалось запустить apktool. "
            "Убедитесь, что apktool находится в PATH или задайте переменную окружения "
            "APKTOOL_EXE с полным путём к apktool.bat / apktool.exe / java -jar apktool.jar."
        ) from exc


def run_apktool_build(project_dir: Path, out_apk: Path) -> None:
    # Пытаемся сразу собрать в нужный файл через -o.
    cmd = [_apktool_command(), "b", str(project_dir), "-o", str(out_apk)]
    try:
        subprocess.run(cmd, check=True)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            "Не удалось запустить apktool при сборке. "
            "Убедитесь, что apktool находится в PATH или задайте переменную окружения "
            "APKTOOL_EXE с полным путём к apktool.bat / apktool.exe / java -jar apktool.jar."
        ) from exc

    # Основной вариант: apktool уважает -o и кладёт файл туда.
    if out_apk.exists():
        return

    # Запасной вариант: ищем APK в каталоге dist и переносим.
    dist_dir = project_dir / "dist"
    if dist_dir.exists():
        built_apks = list(dist_dir.glob("*.apk"))
        if built_apks:
            shutil.move(str(built_apks[0]), str(out_apk))
            return

    raise FileNotFoundError(
        f"После сборки не найден APK: {out_apk} и в каталоге {dist_dir} нет APK."
    )


def sign_apk(
    apk_path: Path,
    keystore: str,
    ks_pass: str,
    key_alias: str,
    key_pass: str | None = None,
) -> None:
    """
    Подписывает APK с помощью apksigner.
    """
    cmd = [
        _apksigner_command(),
        "sign",
        "--ks",
        keystore,
        "--ks-pass",
        f"pass:{ks_pass}",
        "--ks-key-alias",
        key_alias,
    ]
    if key_pass:
        cmd.extend(["--key-pass", f"pass:{key_pass}"])
    cmd.append(str(apk_path))

    try:
        subprocess.run(cmd, check=True)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            "Не удалось запустить apksigner. "
            "Убедитесь, что apksigner находится в PATH (Android build-tools) "
            "или задайте переменную окружения APKSIGNER_EXE с полным путём к apksigner.bat / apksigner.exe."
        ) from exc


def load_strings_xml(project_dir: Path) -> Tuple[Path, ET.ElementTree]:
    values_dir = project_dir / "res" / "values"
    xml_path = values_dir / "strings.xml"
    if not xml_path.exists():
        raise FileNotFoundError(f"Не найден файл {xml_path}")
    tree = ET.parse(xml_path)
    return xml_path, tree


def make_values_ru_dir(project_dir: Path) -> Path:
    values_ru = project_dir / "res" / "values-ru"
    values_ru.mkdir(parents=True, exist_ok=True)
    return values_ru


def fix_manifest_namespaces(project_dir: Path) -> None:
    """
    Пытается автоматически исправить ошибку "unbound prefix" в AndroidManifest.xml,
    добавляя отсутствующие объявления xmlns:... для используемых префиксов.

    Подход эвристический, но часто помогает собрать APK, который apktool декомпилирует
    с некорректным манифестом.
    """
    manifest_path = project_dir / "AndroidManifest.xml"
    if not manifest_path.exists():
        return

    text = manifest_path.read_text(encoding="utf-8", errors="ignore")

    # Ищем root-тег <manifest ...>
    m = re.search(r"<manifest\b[^>]*>", text, flags=re.DOTALL)
    if not m:
        return

    manifest_tag = m.group(0)

    # Уже объявленные префиксы
    declared = set(re.findall(r"xmlns:(\w+)=", manifest_tag))

    # Используемые префиксы в атрибутах по всему файлу.
    # Важно: исключаем зарезервированные xml/xmlns.
    used = set(re.findall(r"\b(\w+):\w+=\"[^\"]*\"", text))
    used.discard("xmlns")
    used.discard("xml")

    # Стандартный android-префикс
    if "android" not in declared:
        manifest_tag = manifest_tag[:-1] + ' xmlns:android="http://schemas.android.com/apk/res/android">'
        declared.add("android")

    # Для всех прочих префиксов, которые используются, но не объявлены,
    # добавляем декларацию с generic URI res-auto.
    missing = [p for p in used if p not in declared]
    if not missing:
        # Нечего добавлять
        new_manifest_tag = manifest_tag
    else:
        insert_pos = len(manifest_tag) - 1  # перед '>'
        additions = "".join(
            f' xmlns:{p}="http://schemas.android.com/apk/res-auto"' for p in missing
        )
        new_manifest_tag = manifest_tag[:insert_pos] + additions + manifest_tag[insert_pos:]

    if new_manifest_tag != manifest_tag:
        text = text[: m.start()] + new_manifest_tag + text[m.end() :]
        manifest_path.write_text(text, encoding="utf-8")


def fix_aapt2_incompatible_zero_flags(project_dir: Path) -> None:
    """
    Пытается автоматически чинить частые ошибки aapt2 вида:
    - android:gravity="0x0" / android:layout_gravity="0x0"
    - rowEdgeFlags="0x0"

    В таких случаях aapt2 ожидает флаги/enum, а 0x0 после декомпиляции apktool
    иногда становится недопустимым литералом. Безопасная эвристика: удалить
    атрибут целиком (эквивалент "не задано").
    """
    res_dir = project_dir / "res"
    if not res_dir.exists():
        return

    # Удаляем только конкретные атрибуты с точным значением 0x0.
    # Поддерживаем одинарные/двойные кавычки и возможный namespace-префикс.
    patterns = [
        re.compile(r"""\s+android:gravity\s*=\s*(['"])0x0\1""", flags=re.IGNORECASE),
        re.compile(r"""\s+android:layout_gravity\s*=\s*(['"])0x0\1""", flags=re.IGNORECASE),
        re.compile(r"""\s+(?:\w+:)?rowEdgeFlags\s*=\s*(['"])0x0\1""", flags=re.IGNORECASE),
    ]

    for xml_path in res_dir.rglob("*.xml"):
        try:
            text = xml_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        new_text = text
        for pat in patterns:
            new_text = pat.sub("", new_text)

        if new_text != text:
            xml_path.write_text(new_text, encoding="utf-8")


def localize_strings_xml(project_dir: Path, translator, target_lang: str = "RU") -> None:
    # Режим без перевода: просто выходим.
    if translator is None:
        return

    _, tree = load_strings_xml(project_dir)
    root = tree.getroot()

    # Собираем строки для перевода
    items = []
    nodes = []
    for child in root:
        if child.tag == "string" and (child.text is not None):
            text = child.text.strip()
            if text:
                items.append(text)
                nodes.append(child)

    if not items:
        return

    translated = translator.translate_batch(items, target_lang=target_lang)

    for node, new_text in zip(nodes, translated):
        node.text = new_text

    values_ru = make_values_ru_dir(project_dir)
    out_xml = values_ru / "strings.xml"
    tree.write(out_xml, encoding="utf-8", xml_declaration=True)


def process_apk(
    apk_path: str,
    output_dir: str,
    translator,
    target_lang: str = "RU",
    *,
    sign: bool = False,
    keystore: str | None = None,
    ks_pass: str | None = None,
    key_alias: str | None = None,
    key_pass: str | None = None,
) -> str:
    apk = Path(apk_path).resolve()
    if not apk.exists():
        raise FileNotFoundError(f"APK not found: {apk}")

    out_dir = Path(output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    # Постоянная рабочая папка для отладки apktool/apksigner.
    work_root = out_dir / "_work"
    if work_root.exists():
        shutil.rmtree(work_root, ignore_errors=True)
    work_root.mkdir(parents=True, exist_ok=True)

    tmp_dir = work_root / "apk_decoded"
    run_apktool_decode(apk, tmp_dir)

    # Сначала пробуем поправить манифест (ошибка unbound prefix и т.п.).
    fix_manifest_namespaces(tmp_dir)
    # Затем — частые ошибки линковки ресурсов aapt2 после декомпиляции.
    fix_aapt2_incompatible_zero_flags(tmp_dir)

    localize_strings_xml(tmp_dir, translator, target_lang=target_lang)

    # Имя выходного APK
    new_name = apk.stem + f"_{target_lang.lower()}" + apk.suffix
    out_apk = out_dir / new_name
    run_apktool_build(tmp_dir, out_apk)

    final_apk = out_apk

    if sign:
        if not (keystore and ks_pass and key_alias):
            raise ValueError(
                "Для подписи APK нужно указать --keystore, --ks-pass и --key-alias "
                "или соответствующие переменные окружения."
            )
        sign_apk(
            final_apk,
            keystore=keystore,
            ks_pass=ks_pass,
            key_alias=key_alias,
            key_pass=key_pass,
        )

    return str(final_apk)

