# MMORPG-lab: лабораторные 1-5

Python 3.10+ (проверено на 3.13). Сторонних библиотек нет.

## Запуск

Из корня проекта (там, где лежат `main.py` и папка `gamelab`):

```
python main.py              # интерактивная игра
python main.py demo         # демо-сценарии ЛР2, ЛР3, ЛР4 и ЛР5
python main.py demo4        # только демо-сценарии ЛР4 (логирование)
python main.py demo5        # только демо-сценарии ЛР5 (сохранение)
python -m gamelab.tests     # тесты ЛР1-2
python -m gamelab.tests_lab3  # тесты ЛР3
python -m gamelab.tests_lab4  # тесты ЛР4
python -m gamelab.tests_lab5  # тесты ЛР5
```

В игре журнал по умолчанию пишется в `game.log` (текстовый формат), в консоль
выводятся ответы на команды. Командами `set_logger` / `set_format` журнал
переключается на лету (см. ЛР4 ниже).

## Команды (грамматика)

```
create unit <тип> at <x>,<y>          создать юнита базы
move unit <id> to <x>,<y>             переместить своего юнита
attack unit <id> target <id>          атаковать чужого юнита
collect unit <id> from <id сундука>   собрать золото (юнит на сундуке или рядом)
heal unit <id> from <id источника>    вылечить у источника энергии (на нём или рядом)
build <barracks|mine> at <x>,<y>      построить здание (только на равнине)
research <attack_upgrade|armor_upgrade>
distribute <сумма> to <id здания>     выделить золото зданию
produce <тип> in <id казармы>         произвести юнита рядом с казармой
stats [units|buildings|resources|research|objects]
spawn enemy <тип> at <x>,<y>          поставить вражеского юнита
terrain <plains|forest|swamp|mountains> at <x>,<y>   сменить ландшафт клетки (ЛР4)
set_logger <console|file <имя>|null>  куда писать журнал (ЛР4)
set_format <text|json|csv>            формат журнала (ЛР4)
stats log                             текущий логгер и формат (ЛР4)
save <файл>                           сохранить игру (ЛР5)
load <файл>                           загрузить игру, текущая заменяется (ЛР5)
map | turn | help | exit
```

Типы юнитов: `swordsman, spearman, light, heavy, cataphract, horse_archer`
(шесть юнитов из ЛР1, новых нет). Координаты пишутся без пробела: `5,3`.

## Контракт

- **ID.** У юнита, здания и нейтрального объекта есть свой `id` (счётчик в классе).
  `clone()` и `deepcopy` поля дают копии **новые** id, поэтому дубликатов нет.
  При новой игре счётчики сбрасываются (`reset_ids`).
- **Владение.** Юниты, созданные базой (`create`/`produce`), — ваши: база на них
  подписана (Observer). Враги создаются той же фабрикой, но база на них не подписана.
  Командовать можно только своими юнитами, атаковать только чужих.
  При старте игры на карте два врага (id 1 и 2), новых ставит `spawn enemy`.
- **Урон.** Одна формула: `max(0, атака - броня цели) - бонус ландшафта`, не меньше 0.
  Броня учитывается один раз (в `Attack.calculate_damage`).
- **Позиция.** Юниты хранятся только в `GameField`. База и здания хранят свои
  координаты сами. В клетке может быть одно из: база, здание, юнит.
  Нейтральный объект может лежать под юнитом, но не под зданием.
- **Ландшафт.** Множитель скорости равнины = 1. Непроходимость — отдельный ответ
  `is_passable`, а не множитель 0. Строить можно только на равнине.
- **Ресурсы.** Один учёт в `Base`: свободное золото + запасы зданий
  (`distribute` перекладывает из свободного в запас здания).
  `produce` платит сначала из запаса казармы, остаток — из свободного.
- **Исследования.** Каждое один раз. Улучшение сразу прибавляется существующим юнитам
  базы и всем новым при создании. `stats` ничего не меняет.
- **Ошибки.** Сначала все проверки, потом изменения. Неизвестная команда, неверные
  аргументы, нет id, вне поля, нет ресурсов, занятая клетка — состояние не меняется.
  История команд и undo не делались (необязательно).

## Паттерны ЛР3

| Паттерн | Где | Роль |
|---|---|---|
| Facade | `game_facade.py`, `GameFacade` | единый вход: `process_input` и методы `create_unit`, `move_unit`, `attack`, `collect_resource`, `heal`, `build_building`, `research`, `distribute_resources`, `produce_unit`, `get_stats`; сам ничего не считает |
| Mediator | `game_mediator.py`, `GameMediator` | координирует поле, базу, здания, юнитов и объекты: проверки клетки, поиск по id, порядок действий |
| Command | `commands.py` | каждое действие — объект с параметрами и признаком `changes_map`, `execute()` вызывает фасад; выполняет команду фасад |
| Chain of Responsibility | `handlers.py` | каждый обработчик узнаёт своё слово, разбирает аргументы и возвращает команду, иначе передаёт строку дальше |

Путь ввода: строка → цепочка обработчиков (разбирает и возвращает команду) →
фасад выполняет команду → метод фасада → посредник → база/поле/юниты.
У каждой команды есть признак `changes_map`: в игре после таких команд фасад сам
добавляет к ответу свежую карту, поэтому `main` только читает ввод и печатает ответ.
Паттерны ЛР1-2 (фабрики, итератор, Observer, Proxy, Strategy) участвуют в этих вызовах:
юниты создаются фабриками, поиск по id идёт итератором поля, ландшафт спрашивается
через `TerrainProxy`, сбор и лечение — операторы `unit + chest`, `unit / source`
со стратегиями, гибель юнита обрабатывает база-наблюдатель.

## Что адаптировано

| Было | Что адаптировано | Зачем | Какой прежний сценарий сохранён |
|---|---|---|---|
| `GameController` (ЛР2) | переименован в `GameMediator`, добавлены здания, производство, поиск по id, проверки клетки; старое имя оставлено как псевдоним в `game_controller.py` | роль посредника ЛР3 | все сценарии ЛР2 (`scenarios.py`) работают без изменений |
| `move_unit` возвращал False или бросал `IndexError` за краем | внутри новый `move()` с понятной причиной отказа; `move_unit` по-прежнему True/False | текст ошибки для игрока | сценарий 2 ЛР2 |
| `Unit` без id | добавлен `id`, у копии новый id; `upgrade()` для исследований | команды работают с id | сценарий 5 ЛР2 (копирование) |
| `NeutralObject` без id | добавлен `id` | `collect`/`heal` по id | сценарий 3 ЛР2 |
| `Base` | добавлены здания, запасы зданий, исследования, `produce_unit`; создание юнитов теперь общее (`_create`) | действия базы ЛР3 через один учёт ресурсов | сценарии 1 и 4 ЛР2 |
| `Terrain`, `TerrainProxy` | непроходимость больше не даёт множитель 0; добавлен `can_build()` | требование ТЗ к множителю, места для зданий | сценарий 2 ЛР2 |
| `factories.py` | общий словарь `get_factory(kind)` и `unit_type_of(kind)` | база и посредник берут фабрики из одного места | создание через фабрику ЛР1 |
| `Armor` | добавлен `increase()` | исследование брони | — |

## ЛР4: подсистема логирования

Язык: **Python 3.10+** (проверено на 3.13), только стандартная библиотека
(`abc`, `dataclasses`, `json`, `csv`, `datetime`). Стандартный модуль `logging`
больше не используется: весь журнал идёт через свою подсистему.

### Архитектура

```
gamelab/game_logging/
  log_event.py      LogEvent (frozen dataclass: timestamp ISO, level, source, message),
                    LogEvent.get_current_timestamp(), уровни INFO/WARNING/ERROR/ALERT
  formatters.py     ILogFormatter (ABC) <- TextFormatter, JsonFormatter, CsvFormatter;
                    create_formatter("text"|"json"|"csv")            [Адаптер]
  loggers.py        ILogger (ABC: log, set_formatter, close, with) <- BaseLogger
                    <- ConsoleLogger, FileLogger, NullLogger; create_logger(...)
  logging_proxy.py  LoggingProxy(ILogger): _current_logger, _formatter,
                    set_logger, set_formatter, set_logger_from_string,
                    set_formatter_from_string                        [Прокси]
  log_reader.py     parse_log_line / read_log_file - десериализация журнала
  errors.py         LogConfigError, LogWriteError
gamelab/combat_system.py   CombatSystem.calculate_damage - бой и запись COMBAT
gamelab/object_ref.py      parse_ref - явное чтение строкового вида объектов
```

```mermaid
classDiagram
    class ILogger { <<abstract>> +log(LogEvent) +set_formatter(ILogFormatter) +close() }
    class ILogFormatter { <<abstract>> +format(LogEvent) str }
    ILogger <|-- BaseLogger
    BaseLogger <|-- ConsoleLogger
    BaseLogger <|-- FileLogger
    BaseLogger <|-- NullLogger
    ILogger <|-- LoggingProxy
    LoggingProxy o-- ILogger : _current_logger
    LoggingProxy o-- ILogFormatter : _formatter
    ILogFormatter <|-- TextFormatter
    ILogFormatter <|-- JsonFormatter
    ILogFormatter <|-- CsvFormatter
    BaseLogger ..> LogEvent
    GameFacade --> LoggingProxy : _logger
    GameMediator --> LoggingProxy
    GameField --> LoggingProxy
    Base --> LoggingProxy
    CombatSystem --> LoggingProxy
    Unit --> LoggingProxy
    NeutralObject --> LoggingProxy
    TerrainProxy --> LoggingProxy
```

Путь события: игровой объект вызывает `logger.info(source, message)` →
создаётся `LogEvent` → `LoggingProxy.log` один раз форматирует его текущим
адаптером → строка уходит текущему получателю (`write`). Если получатель тоже
прокси, строка проходит через него без повторного форматирования, поэтому на
одно событие всегда одна запись.

**Один прокси на игру.** `create_game(logger=...)` → `GameMediator(logger=...)`
отдаёт тот же `LoggingProxy` полю, базе и `CombatSystem`; поле передаёт его
каждому юниту (`add_unit`), нейтральному объекту (`place_neutral_object`) и
ландшафту клетки (`TerrainProxy`). `GameFacade.logger` - тот же объект.
Без явного логгера (старые сценарии и тесты) это `LoggingProxy` с `NullLogger`.

**Файлы.** `FileLogger` открывает файл (`encoding="utf-8"`) в конструкторе и
закрывает в `close()`; это контекстный менеджер (`__enter__/__exit__`), так что
`with` закрывает файл и при исключении. Прокси закрывает старый логгер при
переключении, `main.py` держит журнал игры в `with`. `__del__` не используется.
Если файл не открывается (`set_logger file нет/такой/папки.log`) - ошибка
команды, прежний логгер остаётся. Если запись упала - прокси пишет причину в
stderr, закрывает сломанный логгер и переходит в null-режим, игра продолжается.

### Категории событий

| Категория | source | Где пишется |
|---|---|---|
| Действия пользователя | `USER` | `GameFacade.process_input`: каждая команда (INFO) до выполнения, отказ - WARNING. Команды `set_logger`/`set_format` в журнал не пишутся |
| Действия юнитов | `UNIT:<тип>` | `Unit.move`, `Unit.attack_unit`, `Unit.take_damage` (гибель - WARNING), `Unit.restore_health` (лечение), `Unit.apply_buff`/`tick` (статус), `unit + chest` (сбор ресурсов) |
| События базы | `BASE` | создание юнита (`create_unit`/`produce_unit` через Observer), `add_building`, `research`, ресурсы, потеря юнита, урон и разрушение базы |
| Боевые события | `COMBAT` | `CombatSystem.calculate_damage`: урон INFO, уничтожение ALERT |
| Окружение | `ENV` | `NeutralObject.interact` (сундук, ловушка, алтарь, источник), `TerrainProxy.change_type` (команда `terrain`) |
| Ход | `GAME` | `GameMediator.next_turn` |

Имена методов прежние (snake_case): `create_unit`, `add_building`, `research`
вместо createUnit/buildBuilding/startResearch, `attack_unit` вместо attack.

### Форматы

```
text: [2026-12-14 21:51:51] [INFO] [USER] move unit 2 to 5,5
json: {"timestamp":"2026-12-14T21:51:51","level":"INFO","source":"USER","message":"move unit 2 to 5,5"}
csv:  2026-12-14 21:51:51;INFO;USER;move unit 2 to 5,5
```

JSON собирается `json.dumps` (кавычки, `\`, переводы строк экранированы),
CSV - `csv.writer` с `;`, где `;` и переводы строк в полях заменены пробелами.
`parse_log_line`/`read_log_file` читают все три формата обратно в `LogEvent`.

### Строковое представление

`__str__`: юнит `Swordsman (ID=3)`, объект `Chest (ID=2)`, здание
`Barracks (ID=1)`, база `Base at (1,1) hp 500/500, units 1/10, gold 880`.
Именно этот вид стоит в сообщениях журнала. Обратное чтение - отдельная
функция `parse_ref(text)` и `GameMediator.find_by_ref(text)`.

### Ссылки и копии

Python передаёт ссылки: прокси один на всю игру, присваивание `alias = proxy`
не создаёт копию (тест `test_assignment_is_a_reference`). `LogEvent` неизменяем
(frozen dataclass), поэтому его можно отдавать по ссылке. При `deepcopy` юнита
и поля состояние (здоровье, ландшафт, юниты) копируется независимо, а логгер
остаётся общей ссылкой (проверено в `tests_lab4.TestStringsAndCopies`).

### Демо-сценарии (`python main.py demo4`)

1. Консоль, текст: `set_logger console`, `set_format text`, `create`, `move`, `attack`.
2. Файл, JSON: `set_logger file game_log.json`, `set_format json`, `build barracks at 3,3`,
   `research attack_upgrade`; файл выводится и читается обратно `read_log_file`.
3. Гибель юнита (ALERT), `set_logger null`, `create unit spearman ...` (юнит создан,
   записи нет), `set_logger console`, `stats resources`.
4. Смена формата на лету: `set_format csv` → `collect` → `set_format text` → `collect` →
   `set_format json` → `turn`.
5. `terrain swamp at 7,7` (ENV), ошибки команд, неизвестный формат, файл в
   несуществующей папке, ошибка записи в закрытый файл.

### Проверка требований

| № | Требование (вес) | Где проверить |
|---|---|---|
| 1 | 5 категорий событий (10) | демо 1-5; `TestGameIntegration` |
| 2, 4 | Безопасная работа с файлами (10+10) | `FileLogger`, `main.py`; `test_file_logger_closes_on_exception`, `test_switch_from_file_closes_file`, `test_write_error_disables_logging_without_crash` |
| 3 | Запись в консоль (10) | `ConsoleLogger`; демо 1, `test_console_logger` |
| 5 | Строковое представление (10) | `__str__` у Unit/Base/NeutralObject/Building, `parse_ref`; `test_str_of_key_classes`, `test_parse_ref_reads_back_str` |
| 6 | Адаптер, 3 формата (25) | `formatters.py`; `TestFormatters` |
| 7 | Прокси, console/file/null (25) | `logging_proxy.py`; `TestLoggingProxy`, демо 2-4 |

### Что адаптировано в ЛР4

| Было | Что изменено | Прежний сценарий |
|---|---|---|
| стандартный `logging` в `base`, `game_mediator`, `neutral_objects`, `terrain_proxy`, `game_facade`, `main` | запись через внедрённый `LoggingProxy` | все сценарии ЛР2-3 и их тесты работают |
| `TerrainProxy` писал каждое обращение к кэшу | кэш и проверка бонуса защиты прежние, лог-шум убран (есть счётчик `cache_hits`); добавлен `change_type` | сценарий 2 ЛР2 |
| `GameField.move_unit` вызывал `unit.move_to` | вызывает новый `Unit.move` (перемещение с записью); `move_to` - тихая расстановка | — |
| `GameMediator.attack` вызывал `attack_unit` | вызывает `CombatSystem.calculate_damage`, формула урона та же | сценарий 2 ЛР2, 2 ЛР3 |
| База писала урон юнита | урон пишет сам юнит, база не дублирует | — |
| `GameField(width, height, max_units)` | необязательный `logger`, по умолчанию null | тесты ЛР1-2 |

## ЛР5: сохранение и загрузка

Пакет `gamelab/save_system/`:

| Файл | Класс | Роль |
|---|---|---|
| `save_data.py` | `UnitData`, `BuildingData`, `BaseData`, `MapData`, `NeutralObjectData`, `GameProgressData` | неизменяемые структуры данных (frozen dataclass) с `to_dict()` и `from_dict()`; `from_dict` проверяет наличие полей, типы и допустимые значения |
| `game_memento.py` | `GameMemento` | **Снимок**: только данные, без ссылок на живые объекты; `to_json()`, `from_json()`, `checksum` |
| `game_engine.py` | `GameEngine` | **Создатель** (Originator): `create_memento()` и `restore(memento)` |
| `game_saver.py` | `GameSaver` | `save(engine, filename)`: снимок → файл |
| `game_loader.py` | `GameLoader` | `load(filename)`: проверка файла → снимок |
| `file_validator.py` | `FileValidator` | `validate_signature`, `validate_version`, `validate_checksum`, `validate(filename) -> bool` |
| `errors.py` | `SaveFileError` | ошибка сохранения/загрузки (наследник `GameError`) |

Паттерн «Снимок»: `GameEngine` - создатель, `GameMemento` - снимок,
`GameFacade` - опекун (держит движок, вызывает `save_game` / `load_game`).
Фасад берёт текущий мир у движка (`self._engine.mediator`), поэтому после `load`
все команды сразу работают с загруженным миром.

### Что сохраняется

| Категория | Поля |
|---|---|
| Юниты | id, тип, владелец (player/enemy), x, y, здоровье и максимум, броня, атака, дальность, скорость, баффы (характеристика, прибавка, ходы), приказ (`idle`), очки действий (= скорость), состояние (`active`/`buffed`) |
| База | позиция, здоровье и максимум, уровень защиты, лимит и текущее число юнитов, золото, здания (id, тип, позиция, уровень, готовность, запас золота), история погибших |
| Карта | ширина, высота, лимит поля, код ландшафта каждой клетки (0 равнина, 1 лес, 2 болото, 3 горы) |
| Нейтральные объекты | id, тип, позиция, использован или нет, заряды (1/0 у одноразовых, -1 у многоразовых), параметры (золото сундука, урон ловушки, ходы алтаря) |
| Прогресс | номер хода, выполненные исследования, текущее исследование и процент, очередь производства, миссии, следующие id юнитов/объектов/зданий |

Ресурс в игре один (золото), поэтому дерево, металл и энергия не сохраняются.
Исследование и производство в игре мгновенные, поэтому текущее исследование
всегда `none` (100%), а очередь производства и миссии пустые.

Не сохраняются: логгер (LoggingProxy), открытые файлы и подписки. После загрузки
мир получает текущий логгер игры, а база заново подписывается на своих юнитов
ровно один раз (`Base.adopt_unit`).

### Формат файла

```
GAME_SAVE_V1          сигнатура
VERSION 1             версия формата
CRC32 7c5139a1        CRC32 тела (zlib.crc32 по байтам UTF-8), 8 hex-цифр
{ ... JSON ... }      тело: json.dumps(..., sort_keys=True, ensure_ascii=False)
```

### Порядок загрузки (ничего не меняется до полной проверки)

1. `FileValidator`: сигнатура → версия → CRC32 тела. Ошибка - загрузка отменяется.
2. `GameMemento.from_json`: JSON, разделы, типы и диапазоны полей.
3. `GameEngine.restore`: строится **новый** мир (поле, база, здания, юниты, объекты).
   Если что-то не подходит (два юнита в одной клетке, неизвестный тип, координаты
   вне поля), новый мир выбрасывается, счётчики id возвращаются, старая игра остаётся.
4. Только после успеха текущий мир заменяется одним присваиванием.

### Работа с файлами

Запись: `with open(temp, "w", encoding="utf-8")` во временный файл, затем
`os.replace` - старое сохранение заменяется только полностью записанным новым.
Чтение: `with open(filename, encoding="utf-8")`. Файл закрывается и при ошибке
(проверено в `tests_lab5.MementoTests.test_file_closed_on_write_error`).
`__del__` не используется.

### Логирование

Через LoggingProxy из ЛР4: источник `SAVE` (успех или ошибка записи),
`LOAD` (успех - INFO, отмена - ERROR с причиной).

### Демо-сценарии (`python main.py demo5`)

1. Сохранение: создание юнита, ход, казарма, исследование, запас, враг, `save saves/game1.sav`.
2. Загрузка: изменения в игре, `load saves/game1.sav`, `stats` - всё как при сохранении.
3. Повреждённый файл: изменён один байт → ошибка CRC32; неверная сигнатура,
   версия 2, нет файла, `load` без имени. Состояние после отказа не меняется.
4. Сохранение посреди игры: `save mid.sav`, две атаки, `load mid.sav` - здоровье цели вернулось.
5. Связи: снимок не меняется при изменении игры, база снова получает гибель
   восстановленного юнита, id продолжаются.

## Файлы

`gamelab/`: `unit_type.py`, `unit_type_info.py`, `attributes.py`, `unit.py`,
`infantry.py`, `archers.py`, `cavalry.py`, `factories.py`, `game_field.py`,
`game_field_iterator.py` (ЛР1); `terrain.py`, `terrain_proxy.py`, `observer.py`,
`strategies.py`, `neutral_objects.py`, `base.py`, `scenarios.py`, `tests.py` (ЛР2);
`errors.py`, `building.py`, `game_mediator.py`, `game_controller.py`, `commands.py`,
`handlers.py`, `game_facade.py`, `scenarios_lab3.py`, `tests_lab3.py` (ЛР3);
`game_logging/` (пакет), `combat_system.py`, `object_ref.py`, `scenarios_lab4.py`,
`tests_lab4.py` (ЛР4); `save_system/` (пакет), `scenarios_lab5.py`, `tests_lab5.py` (ЛР5);
в корне `main.py` - точка входа и главный цикл игры.
