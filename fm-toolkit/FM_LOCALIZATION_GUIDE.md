# Инструменты адаптации фан-миссий (FM Toolkit) для Thief Remastered

Набор открытых скриптов (Python 3.8+, только стандартная библиотека) для переноса старых русских фан-миссий и переводов фан-кампаний в **Thief: The Dark Project Remastered (KEX Engine)**.

> Обычным игрокам Python не нужен: тот же адаптер фан-миссий уже встроен прямо в установщик русификатора (`v1.5+`, кнопка **«Адаптировать ФМ»** на Windows и флаг `--adapt-fms` на Steam Deck).

## 1. Почему старые фан-миссии показывают кракозябры в ремастере

1. **Кодировка текста:** старые `.str` и `.sub` обычно сохранены в `Windows-1251` (`CP1251`), а ремастер ждёт `UTF-8` без BOM и строку `// encoding: utf-8` в начале `.str`.
2. **Вшитые шрифты `.fon`:** многие старые русские FM несут внутри бинарные 8-битные `.fon` (CP1251). Они перекрывают векторные `VFONT`-шрифты ремастера и ломают отображение кириллицы в книгах и меню.
3. **Регистр путей (Steam Deck / Linux):** если в архиве два файла различаются только регистром (`Map.pcx` и `map.pcx`), на Linux часть ресурсов не подхватывается.

## 2. Быстрый старт

### Проверить готовность архива или папки FM (`fm_audit.py`)

```bash
python3 fm-toolkit/fm_audit.py path/to/MyMission.zip
```

Скрипт покажет все `.str`/`.sub` не в UTF-8, пропущенные или старые заголовки `// encoding:`, конфликтующие бинарные `.fon` и дубли имён по регистру.

### Адаптировать все фан-миссии в `fms/` с бэкапом (`fm_adapter.py`)

```bash
# Предпросмотр без изменений
python3 fm-toolkit/fm_adapter.py adapt --fms-dir "path/to/Thief/fms" --dry-run

# Адаптация (оригиналы сохраняются в fms/_backup_neoru/)
python3 fm-toolkit/fm_adapter.py adapt --fms-dir "path/to/Thief/fms"

# Полный откат к оригинальным файлам
python3 fm-toolkit/fm_adapter.py restore --fms-dir "path/to/Thief/fms"
```

### Собрать секцию `[subtitles]` из озвучки (`snd_to_subtitles.py`)

Полезно для кампаний, у которых есть озвучка в `snd/`, но нет готовых субтитров внутриигровых реплик (например, при переносе *T2X: Shadows of the Metal Age*):

```bash
# 1. Выгрузить список всех аудиофайлов (.wav/.ogg/.mp3) из папки или архива snd/
python3 fm-toolkit/snd_to_subtitles.py extract --snd-dir path/to/snd.zip --out subs.json

# 2. (Опционально) расшифровать речь локально через faster-whisper (pip install faster-whisper)
python3 fm-toolkit/snd_to_subtitles.py transcribe --template subs.json --snd-dir path/to/snd --out subs.json --lang en

# 3. После заполнения поля "ru" собрать готовую секцию [subtitles] для ремастера
python3 fm-toolkit/snd_to_subtitles.py build --input subs.json --out subtitles_ru.txt --field ru
```

На выходе получится валидный файл `UTF-8` со строками вида `$ИМЯ_ФАЙЛА = "текст"` и экранированными кавычками, готовый к добавлению в `loc_russian.txt` или `.sub`.
