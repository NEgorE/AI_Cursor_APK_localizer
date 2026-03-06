## AI_Cursor_APK_localizer

Инструмент для автоматической локализации Android APK на русский язык.

### Возможности

- **Декомпиляция APK** с помощью `apktool`.
- **Извлечение строк из `res/values/strings.xml`**.
- **Перевод строк на русский**:
  - через простую тестовую заглушку (без внешних сервисов);
  - или через **DeepL API** (нужен свой API‑ключ).
- **Создание `res/values-ru/strings.xml`** и сборка нового APK (`*_ru.apk`).
 - **(Опционально) подпись APK** через `apksigner`.

### Требования

- **Windows** (у вас уже есть).
- **Python 3.10+**.
- Установленный **apktool** в `PATH`.
- Для перевода через DeepL:
  - зарегистрируйтесь в DeepL;
  - получите API‑ключ (Free или Pro).

### Установка

```bash
cd AI_Cursor_APK_localizer
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Установите `apktool` (скачайте `apktool.jar` и `apktool.bat` по инструкции с сайта разработчика).

**Путь к apktool** — один из вариантов:

- **Добавить папку с apktool в PATH** (постоянно):  
  Панель управления → Система → Дополнительные параметры системы → Переменные среды → в «Переменные среды пользователя» или «Системные» выберите `Path` → Изменить → Создать → укажите папку, где лежат `apktool.bat` и `apktool.jar` (например `C:\Android\apktool`) → ОК.

- **Указать путь только для текущего сеанса CMD** (перед запуском скрипта):
```cmd
set APKTOOL_EXE=C:\Android\apktool\apktool.bat
```
  Подставьте свой путь к `apktool.bat`.

### Использование

#### 1. Простейший режим (заглушка-переводчик)

Этот режим не использует внешние сервисы, а просто помечает строки как «[RU] ...» для проверки пайплайна.

```bash
python -m apk_localizer.main --apk path\to\app.apk --output-dir out --translator dummy
```

В результате будет создан файл `out\app_ru.apk`.

#### 2. Реальный перевод через DeepL API

1. Установите переменную окружения с ключом:

```bash
set DEEPL_API_KEY=ВАШ_КЛЮЧ
```

2. Запустите перевод:

```bash
python -m apk_localizer.main --apk path\to\app.apk --output-dir out --translator deepl
```

По умолчанию язык назначения — **русский (`RU`)**. Новый APK появится в указанной папке:

- исходный: `path\to\app.apk`
- локализованный: `out\app_ru.apk`

#### 3. Автоматическая подпись APK

Можно сразу получать **подписанный** APK (через `apksigner`):

1. Убедитесь, что `apksigner` доступен в `PATH` (часть Android SDK build-tools) или задайте:

```bash
set APKSIGNER_EXE=C:\Android\build-tools\xx.y.zz\apksigner.bat
```

2. Укажите параметры keystore либо через **переменные окружения**:

```bash
set APK_SIGN_KEYSTORE=C:\path\to\your.keystore
set APK_SIGN_KS_PASS=пароль_к_keystore
set APK_SIGN_KEY_ALIAS=alias
set APK_SIGN_KEY_PASS=пароль_к_ключу
```

3. Запустите локализацию с подписью:

```bash
python -m apk_localizer.main ^
  --apk path\to\app.apk ^
  --output-dir out ^
  --translator dummy ^
  --sign
```

Путь к keystore и пароли можно также передать прямо в командной строке:

```bash
python -m apk_localizer.main ^
  --apk path\to\app.apk ^
  --output-dir out ^
  --translator dummy ^
  --sign ^
  --keystore C:\path\to\your.keystore ^
  --ks-pass пароль_к_keystore ^
  --key-alias alias ^
  --key-pass пароль_к_ключу
```

### Ограничения и замечания

- Переводятся только строки из `res/values/strings.xml`. При необходимости можно будет расширить на другие файлы (`plurals.xml`, `arrays.xml` и т.д.).
- APK **не подписывается**. Чтобы установить на устройство, подпишите его сами (`apksigner`, `jarsigner` и т.п.).
- Машинный перевод может требовать ручной правки, особенно для сложных фраз.

### План дальнейшего развития

- Добавить поддержку других ресурсов (`plurals`, `string-array`).
- Защита плейсхолдеров (`%s`, `%1$s`) от порчи при переводе.
- Графический интерфейс для удобства работы.
