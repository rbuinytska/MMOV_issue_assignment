# Литература для версии 6 (многокритериальная модель) — 25.11.2026

Библиографические данные проверены по издательским записям / dblp / RePEc (25.11.2026). Полные тексты я не читала — перед цитированием конкретных утверждений открыть статью.

## 1. Многокритериальная оптимизация (метод)

| Источник | Зачем нам |
|---|---|
| EHRGOTT, M. 2005. *Multicriteria Optimization*. 2. vyd. Berlin: Springer. ISBN 978-3-540-21398-7. DOI 10.1007/3-540-27659-9. | Учебник: эффективность по Парето, взвешенная сумма, ε-ограничения, многокритериальное ЛП. Основная ссылка для определений. |
| HAIMES, Y. Y., LASDON, L. S., WISMER, D. A. 1971. On a bicriterion formulation of the problems of integrated system identification and system optimization. *IEEE Transactions on Systems, Man, and Cybernetics*, SMC-1(3), 296–297. DOI 10.1109/TSMC.1971.4308298. | Исходная работа метода ε-ограничений (одна цель оптимизируется, остальные — ограничения). |
| MAVROTAS, G. 2009. Effective implementation of the ε-constraint method in Multi-Objective Mathematical Programming problems. *Applied Mathematics and Computation*, 213(2), 455–465. DOI 10.1016/j.amc.2009.03.037. | AUGMECON: как строить фронт Парето ε-ограничениями без слабо эффективных решений. Практический рецепт для нашего расчёта. |
| CHARNES, A., COOPER, W. W., FERGUSON, R. O. 1955. Optimal estimation of executive compensation by linear programming. *Management Science*, 1(2), 138–151. DOI 10.1287/mnsc.1.2.138. | Происхождение целевого программирования (goal programming) — выбор компромиссного плана. |

## 2. Похожая задача в литературе (что уже сделано)

| Источник | Зачем нам |
|---|---|
| GANS, N., KOOLE, G., MANDELBAUM, A. 2003. Telephone call centers: Tutorial, review, and research prospects. *Manufacturing & Service Operations Management*, 5(2), 79–141. DOI 10.1287/msom.5.2.79.16071. | Обзор: маршрутизация по навыкам (skill-based routing) — наша задача в терминах ОИ; связь с очередями (диссертация). |
| WALLACE, R. B., WHITT, W. 2005. A staffing algorithm for call centers with skill-based routing. *Manufacturing & Service Operations Management*, 7(4), 276–294. DOI 10.1287/msom.1050.0086. | Маршрутизация + штат по классам с проверкой **симуляцией** — образец «оптимизация + DES», как в диссертации. |
| KARIM, M. R., RUHE, G., RAHMAN, M. M., GAROUSI, V., ZIMMERMANN, T. 2016. An empirical investigation of single-objective and multiobjective evolutionary algorithms for developer's assignment to bugs. *Journal of Software: Evolution and Process*, 28(12), 1025–1060. DOI 10.1002/smr.1777. | Назначение разработчиков к ошибкам как **двухкритериальная** задача (время и стоимость, NSGA-II) — ближайший аналог; у нас вместо эволюционного алгоритма точный метод (ЛП + ε-ограничения). |
| DREYTON, D., ARAÚJO, A. A., DANTAS, A., SARAIVA, R., SOUZA, J. 2016. A multi-objective approach to prioritize and recommend bugs in open source repositories. In: *SSBSE 2016*, LNCS 9962. Springer, s. 143–158. DOI 10.1007/978-3-319-47106-8_10. | Многокритериальный выбор ошибок с учётом **важности / срочности** — обоснование критерия f₃. |
| ZHAO, Y. a kol. 2025. Triage in software engineering: A systematic review of research and practice. arXiv:2511.08607. | Свежий обзор triage (234 работы): показать, что оптимизация с ёмкостью и неопределённостью — редкость (наш вклад). |

## 3. Уже есть в тексте и остаются

BERTSIMAS, D., SIM, M. 2004 (бюджет неопределённости, критерий риска); SOYSTER 1973; SMITH, WINKLER 2006 (проклятие оптимизатора); ANVIK a kol. 2006; KALLIS a kol. 2019; HERZIG a kol. 2013; YIN a kol. 2019; LAURER a kol. 2023.

## Что из этого следует для модели

- В литературе triage многокритериальные модели есть (Karim 2016, Dreyton 2016), но решаются **эвристиками** (NSGA-II) и без неопределённости параметров. Наша ниша: **точное многокритериальное ЛП (ε-ограничения) + неопределённость (робастность, ошибки классификатора) + показатели из текста (тип, срочность) + проверка симуляцией** (Wallace & Whitt — образец).
- Критерии: f₁ время; f₂ риск (худший случай, Soyster / Bertsimas–Sim); f₃ время срочных обращений (срочность из текста; эталон — метки, см. журнал 25.11.); f₄ максимальная перегрузка.

## 4. Кандидат на «исходную работу» (26.11.2026; учитель: взять существующую работу и от неё отойти, можно на симулированных данных)

| Источник | Что в нём |
|---|---|
| JAHANSHAHI, H., CEVIK, M. 2022. S-DABT: Schedule and dependency-aware bug triage in open-source bug tracking systems. *Information and Software Technology*, 151, 107025. DOI 10.1016/j.infsof.2022.107025. arXiv:2204.05972 (открытый доступ). | Целочисленное программирование (бинарные x: обращение × исполнитель × слот × день), **одна** взвешенная цель α·пригодность + (1−α)·скорость (α = 0,5), ограничения ёмкости-слотов, горизонта и зависимостей. Параметры из **текста**: пригодность — SVM на TF-IDF, время — LDA-темы + средние по исполнителю. **Симуляция** по дням (воспроизведение истории Bugzilla), 4 проекта, сравнение с фактом и 4 методами. Нет неопределённости (точечные оценки), нет многокритериальности, **приоритет / срочность исключены сознательно** (Assumption 3). |
| JAHANSHAHI, H., CHHABRA, K., CEVIK, M., BAŞAR, A. 2021. DABT: A dependency-aware bug triaging method. In: *EASE 2021*. ACM. DOI 10.1145/3463274.3463342. arXiv:2104.12744. | Предшественник: бинарное IP без слотов, та же цель, ёмкость в днях. |

Пробелы S-DABT = наши отходы: (1) одна цель с ручным α → фронт Парето; (2) точечные оценки → робастность; (3) срочность исключена → срочность из текста как критерий + цена ошибок; (4) воспроизведение истории → управляемая симуляция с факторами (шум, качество классификатора, нагрузка). Сводка модели сделана по HTML-версии arXiv до раздела 5.1 дословно; разделы 5.2–8 — по краткому пересказу, перед цитированием проверить.
