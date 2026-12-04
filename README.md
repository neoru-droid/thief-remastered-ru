# Thief: The Dark Project Remastered - Русификатор

Обе кампании целиком на русском: классический **Thief Gold** и новая **«Тусклое зеркало»** (*The Tarnished Mirror*), плюс полностью переведённый музей **«Хранилище»**. Переведены весь текст игры, книги, записки, субтитры в роликах и все карты миссий, подобраны кириллические шрифты для меню и рукописные почерки для свитков и дневников.

## Скачать

**[Скачать русификатор v1.1 (ZIP, 81.88 МБ)](https://github.com/neoru-droid/thief-remastered-ru/releases/latest/download/ThiefRemastered-RU-v1.1.zip)** · [Все версии](https://github.com/neoru-droid/thief-remastered-ru/releases) · [Как установить](#установка) · [Руководство в Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3850479662) · [VirusTotal (0 / 64)](https://www.virustotal.com/gui/file/6985d16d02124bc449efb7318ffd917b1cd777a24e404a6a428308806d253533)

Проверено на актуальной версии в Steam (AppID `4200960`, сборка `27108750`, Windows и Steam Deck). Обновление v1.1 можно ставить прямо поверх v1.0 без переустановки игры.

![Thief: The Dark Project Remastered - русификатор](docs/screenshots/cover_wide.png)

## Что переведено

- Весь интерфейс, настройки, цели миссий, магазин, достижения, книги, записки и субтитры в игре для *Thief Gold* и *«Тусклого зеркала»*.
- Музей «Хранилище»: разделы, описания концепт-артов, дорелизных скриншотов, промоматериалов, заметок разработчиков и редких неиспользованных реплик персонажей.
- Субтитры ко всем брифингам и сюжетным роликам, включая вступительные цитаты Хранителей.
- Все карты миссий и указатели в шахтах Крэгсклефта перерисованы на русский, при входе в комнаты английские надписи не возвращаются.
- Подобраны кириллические шрифты для меню и компактных субтитров (размер субтитров легко поменять в Блокноте через `size=` в `res/intrface/TEXTFONT.FON`), а для свитков, писем и дневников - каллиграфическое перо и живой рукописный почерк, как в оригинале.

## Установка

### Windows

1. Скачайте и распакуйте `ThiefRemastered-RU-v1.1.zip` в любую временную папку.
2. Запустите `ThiefRemastered-RU-Install.bat` двойным кликом - установщик сам найдёт игру в Steam, сохранит резервную копию и поставит перевод.
3. Если игра открылась на английском, выберите **Русский** в `Options -> Game -> Language`.
4. Чтобы удалить перевод, запустите этот же файл снова и нажмите **Вернуть оригинал**.

### Steam Deck / Linux

1. Распакуйте архив в режиме рабочего стола (Desktop Mode).
2. Откройте терминал в папке с архивом и выполните:
   ```bash
   ./install-steamdeck.sh
   ```
3. Для удаления и возврата оригинала:
   ```bash
   ./install-steamdeck.sh --uninstall
   ```

`SHA-256` архива `ThiefRemastered-RU-v1.1.zip`: `6985d16d02124bc449efb7318ffd917b1cd777a24e404a6a428308806d253533`

## Скриншоты

![Сравнение шрифтов свитков и книг: было в v1.0 и стало в v1.1](docs/screenshots/v11_before_after_fonts.png)

![Сравнение музея Хранилище: было в v1.0 и стало в v1.1](docs/screenshots/v11_before_after_vault.png)

![Сравнение перерисованных карт и указателей Крэгсклефта: было и стало](docs/screenshots/v10_before_after.png)

![Главный экран музея Хранилище на русском](docs/screenshots/10_vault_root_ru.png)

![Раздел Персонажи в Хранилище: концепт-арт Трикстера](docs/screenshots/11_vault_characters_ru.png)

![Раздел неиспользованных реплик Гарретта в Хранилище](docs/screenshots/12_vault_voices_ru.png)

![Пергаментный свиток Заказ Жервезиуса каллиграфическим пером](docs/screenshots/08_ttm_contract_quill_ru.png)

![Письмо Список скупщика живым рукописным почерком](docs/screenshots/09_ttm_sammy_hand_ru.png)

![Главное меню Thief Gold на русском](docs/screenshots/01_main_menu_ru.png)

![Выбор кампаний с русским описанием «Тусклого зеркала»](docs/screenshots/02_campaigns_ttm_ru.png)

![Живой геймплей «Обучения у Хранителей» с русскими субтитрами](docs/screenshots/03_m1_gameplay_subtitles_ru.png)

![Карта Поместья лорда Баффорда на русском с живой подсветкой](docs/screenshots/04_bafford_map_ru.png)

![Карта «Доки Дейпорта» из «Тусклого зеркала» с русской подсветкой](docs/screenshots/05_ttm_dayport_map_ru.png)

![Магазин снаряжения в «Тусклом зеркале»](docs/screenshots/06_ttm_shop_ru.png)

![Русские субтитры к эпиграфу брифинга «Тусклого зеркала»](docs/screenshots/07_ttm_epigraph_srt_ru.png)

## История обновлений

### v1.1 (2026-12-05)

- Полностью переведён музей «Хранилище»: разделы, описания концепт-артов, архивных материалов, заметок разработчиков и редких неиспользованных реплик персонажей.
- Заменены шрифты в книгах, свитках, письмах и дневниках на каллиграфическое перо и живой рукописный почерк.
- Подправлены размеры и отступы на пергаментах, чтобы длинные страницы записок помещались целиком.
- Уменьшен размер внутриигровых субтитров по умолчанию, при желании его можно подстроить под себя в Блокноте через параметр `size=` в `res/intrface/TEXTFONT.FON`.

### v1.0 (2026-12-04)

- Первый релиз под сборку Steam `27108750`: полный перевод *Thief Gold* и *«Тусклого зеркала»*, роликов, шрифтов и карт.

> **Про термины:** слово *taffer* оставлено как **таффер** (привычный вариант для серии Thief), фракции названы привычно: **Хранители**, **Хаммериты**, **Язычники**, **Механисты**, а антагонист - **Трикстер**.

## Обратная связь и правки

Перевод сделан нейросетью и проверен в игре. Если заметите опечатку или косяк - напишите в [Issues](https://github.com/neoru-droid/thief-remastered-ru/issues), поправлю.
Таблицы перевода открыты в папке `translations/` под лицензией MIT, правки можно предложить через Pull Request прямо на GitHub.

## Другие бесплатные русификаторы

- [Rage in Peace](https://github.com/neoru-droid/rage-in-peace-ru)
- [Am I Nima](https://github.com/neoru-droid/am-i-nima-ru) · [Руководство в Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3847378430)
- [HARMA](https://github.com/neoru-droid/harma-ru) · [Руководство в Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3846639642)
- [Rekindled: Cozy Tavern Life](https://github.com/neoru-droid/rekindled-ru)
- [The Magus Circle](https://github.com/neoru-droid/the-magus-circle-ru)
- [Playrooms](https://github.com/neoru-droid/playrooms-ru) · [Руководство в Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3844623165)
- [Deleted Wiki: Clean Up the Lost Files](https://github.com/neoru-droid/deleted-wiki-ru) · [Руководство в Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3842897222)
- [Frontier Tale](https://github.com/neoru-droid/frontier-tale-ru) · [Руководство в Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3840837132)
- [Zombies Aren't Real](https://github.com/neoru-droid/zombies-arent-real-ru) · [Руководство в Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3840725363)
- [We March as One](https://github.com/neoru-droid/we-march-as-one-ru) · [Руководство в Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3840161059)

---

Материалы перевода распространяются под лицензией [MIT](LICENSE). Тексты лицензий шрифтов приложены в архиве. Оригинальные материалы игры принадлежат правообладателям.
