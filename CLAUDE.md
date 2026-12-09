# CLAUDE.md — проект MMOV (semestrálna práca, PhD)

## Кто и что
- Автор: Ing. Ruslana Buinytska, PhD-студентка (Data science v ekonómii, FHI EUBA, Bratislava).
- Предмет: **Modely a metódy operačného výskumu** (PhD, 2026). Нужна небольшая, но стоящая работа (не журнал), связанная с диссертацией.
- Диссертация: *Hybridné simulačné modelovanie stochastických procesov v oblasti operačného výskumu s využitím textovo odvodených indikátorov* — показатели из текста (тон, срочность, тип) → модели очередей и DES.
- Тема работы: **Optimálne prideľovanie požiadaviek riešiteľom podľa typu určeného z textu a ich kapacity s ohľadom na neistotu parametrov**.

## Как со мной работать (обязательно)
- Общение — **по-русски**, простыми словами. Текст работы и документы для преподавателя — **по-словацки**. Код, комментарии в коде и вывод — **по-английски**.
- **Перед любым кодом сначала объяснить, зачем он нужен и что делает**, потом писать / запускать.
- Работать **маленькими шагами**, по одному, а не много сразу.
- Вести **журнал работы** `docs/dennik_prace.md`: после каждого шага — что сделал код, результаты (числа), ошибки, когда и почему возвращались назад. Дописывать в конец, старое не удалять.
- Не выдумывать параметры; если без допущения нельзя — сказать об этом прямо и показать чувствительность.
- Не завышать результаты: всегда сравнивать на одной основе и проверять на невиденных данных.
- В тексте работы реальных людей не оценивать («в модели его мощность ценится меньше», а не «он медленный»).

## Где что лежит
| Путь | Что |
|---|---|
| `docs/dennik_prace.md` | полный журнал работы с 11.11.2026, все цифры всех версий |
| `docs/clanok_v8_SK.md` | **текст работы v8 (словацкий)**, копия Claude Doc https://claude.ai/artifact/TGd6w4vSrPvKAdnVKzURLh (узел f5ea9047-98be) |
| `docs/model_v8.md` | описание модели v8, калибровка, проверка, результаты |
| `analysis_v8/` | код v8: `daily_ip.py` (ЦП + ε), `sim8.py` (DES), `main8.py`, `analyze_main8.py`, `validate2025.py`, `sens_final8.py`, `sens_lognormal8.py` |
| `docs/clanok_SK.md` | старый текст v5 (история) |
| `docs/navrh_temy_pre_ucitela.md` | короткое предложение темы для преподавателя |
| `docs/Modely_a_metody_OV_prezentacia.pptx` | презентация предмета (60 слайдов); связи работы со слайдами — в журнале |
| `notebooks/` | сюда кладётся **рабочий ноутбук v5** из Google Drive (`MMOV_issue_assignment_v5.ipynb`) |
| `notebooks/archive/` | старая частичная версия v1 (только для истории) |
| `data/` | данные (не в git): `data/data/issues/python/cpython/0.parquet` |
| `results/` | CSV/JSON результатов, сюда копируются файлы с Drive и пишутся новые |
| `tools/` | `download_data.py`, `colab_to_local.py`, `run_notebook.py` |

## Данные
- Hugging Face `open-index/open-github-issues` (ODC-BY), проект python/cpython, снимок 6. 6. 2026.
- Анализ v2–v5 сделан на файле с **md5 7352961d5a907a83eab3e49396c4f13c**. `python tools/download_data.py --check` проверяет md5. Если md5 другой — цифры не совпадут; лучше скопировать файл с Drive.
- Основные фильтры v5: обращения (не PR) с 1. 5. 2022, закрытые как `completed`, с исполнителем и ровно одной меткой типа (`type-bug`, `type-feature`, `docs`); обращение с k исполнителями → 1/k у каждого; топ-15 исполнителей по обучающему периоду; обучение [2022-05-01, 2025-01-01), проверка 2025; ребро при ≥ 5 обращениях; горизонт — квартал.

## Как запустить ноутбук Colab локально
1. `python -m venv .venv && source .venv/bin/activate` (Windows: `.venv\Scripts\activate`), затем `pip install -r requirements.txt`.
2. Данные: скопировать с Drive в `data/data/issues/python/cpython/0.parquet` **или** `python tools/download_data.py`.
3. Кэш NLP: скопировать с Drive файлы `nlp_predictions*.csv` в корень проекта (там, где их ищет ноутбук — PROJECT_DIR), чтобы не пересчитывать классификацию без GPU (на CPU это долго).
4. `python tools/run_notebook.py notebooks/MMOV_issue_assignment_v5.ipynb` → создаёт `notebooks/MMOV_issue_assignment_v5_local.ipynb` (пути Drive заменены на эту папку, `google.colab` и `!pip` закомментированы) и выполненную копию в `notebooks/executed/`.
5. Сверить итог с `results_summary_v5.json` (или таблицами в журнале). Если ноутбук использует что-то ещё из `google.colab` (например `userdata`) — поправить в `_local` копии.

Важно: ноутбук пишет файлы в PROJECT_DIR (= корень проекта). Это поведение Colab-версии; переносить в `results/` можно позже отдельным маленьким шагом.

## Текущее состояние (8.12.2026)
- **Версия v8 готова к сдаче.** S-DABT (дневная ЦП) + второй критерий — задержка начала срочных обращений, срочность из текста; ε-ограничения каждый день (HiGHS); DES CPython, 15 исполнителей. Планировщик оценивает время **средними, как S-DABT (разд. 4.1)**; медианы — проверка чувствительности.
- Проверка модели: обучение 2022–2024 (14,4 / 5,2 / 43,4 / 26,2 % против данных 14,1 / 4,2 / 42,8 / 24,5 %) и невиденный 2025 (в интервалах, кроме P90 чуть ниже).
- Главные цифры (47 мест, E = 0): S-DABT 25,7 % срочных просрочено; случайные метки −1,0 (незначимо), zero-shot −3,4, обученный −5,8, идеальные −13,7 п. п.; остальные и цель S-DABT не меняются; доля информации обученный 37–45 %, zero-shot 13–19 %. С медианами S-DABT перегружена и случайные метки дают 41–63 % эффекта → методическое правило: сравнивать с вмешательством того же объёма без информации.
- Текст `docs/clanok_v8_SK.md` и Claude Doc (rev 87) совпадают; рисунки `results/figures/obr1_kompromis`, `obr2_miesta`.
- Запуск без рабочего `.venv/bin/python`: `PYTHONPATH=.venv/lib/python3.9/site-packages /usr/bin/python3 …`; долгие прогоны — `nohup caffeinate -i`, `main8.py` возобновляемый.

## Что осталось / возможные следующие шаги
1. Презентация (не сделана).
2. По желанию: перевод Claude Doc в Word/PDF для сдачи.
