# MMOV — Optimálne prideľovanie požiadaviek riešiteľom podľa typu určeného z textu a ich kapacity

Semestrálna práca z predmetu *Modely a metódy operačného výskumu* (PhD, 2026), Ing. Ruslana Buinytska.

**Aktuálna verzia (v8, 8. 12. 2026):** rozšírenie celočíselného modelu S-DABT (Jahanshahi a Cevik, 2022) o druhé kritérium – oneskorenie súrnych požiadaviek, pričom súrnosť určuje klasifikátor z textu. Kompromis sa počíta denne metódou ε-obmedzení (HiGHS), dôsledky overuje diskrétna simulácia kalibrovaná na CPython. Text práce: `docs/clanok_v8_SK.md`, model: `docs/model_v8.md`, overenie S-DABT: `docs/sdabt_overenie.md`.

Postup v8 (Python 3.9, `.venv`):

```
python analysis_v8/calibrate8.py            # kalibrácia po očistení podľa S-DABT -> results/v8_calibration.json
python analysis_v8/daily_ip.py              # kontrola denného programu proti formulácii s miestami
python analysis_v8/experiment8.py 30 base   # experiment (E = 0 a bez obmedzenia, λ-mriežka), ~9 min
python analysis_v8/experiment8.py 30 extra  # λ blízko 1
python analysis_v8/experiment8.py 30 eps    # hranica E = 0,5 – 8 dní na súrnu požiadavku
python analysis_v8/analyze8.py              # výsledky -> results/v8_*.csv
python tools/make_figures_v8.py             # obrázky -> results/figures/obr4_*, obr5_*
# konečná verzia (29. 11. 2026): overená kalibrácia s empirickými rozdeleniami dvojíc
python analysis_v8/residuals8.py            # empirické rozdelenia dvojíc -> results/v8_cell_days.json, v8_log_residuals.csv
python analysis_v8/checks8.py 30            # kontroly: historická politika, jednoduché pravidlo, kvalita klasifikátora (~10 min)
python analysis_v8/service_sens8.py 30      # citlivosť na rozdelenie časov (~5 min)
# odovzdaná verzia (8. 12. 2026): plánovač s priemermi ako v S-DABT (odd. 4.1)
python analysis_v8/validate2025.py 30       # overenie na nevidených dátach 2025 -> results/v8_validation_2025.{csv,txt}
python analysis_v8/main8.py 30 mean         # hlavný experiment, 2 880 behov; obnoviteľný (results/v8_main_parts/)
python analysis_v8/main8.py 30 median       # citlivosť: plánovač s mediánmi -> results/v8_main_median_runs.csv
python analysis_v8/analyze_main8.py         # výsledky -> results/v8_main_*.csv, v8_main_output.txt ([median] pre citlivosť)
python analysis_v8/sens_final8.py 30        # citlivosť na presnosť klasifikátora -> results/v8_sens_final_*
python analysis_v8/sens_lognormal8.py 30    # citlivosť na rozdelenie časov -> results/v8_sens_lognormal_*
python tools/make_figures_main8.py          # obrázky -> results/figures/obr1_kompromis, obr2_miesta
python tools/build_docx_v8.py              # Word a PDF článku -> docs/clanok_v8_SK.docx, .pdf
```

Ak `.venv/bin/python` nefunguje (odkaz na Python z Xcode), spúšťať `PYTHONPATH=.venv/lib/python3.9/site-packages /usr/bin/python3 …`.

Klasifikátory súrnosti a ich matice zámen: `analysis_v6/step4_urgency_nlp.py`, `step6_urgency_trained.py`. Staršie verzie (v5 dopravná úloha, v6 viackriteriálne LP, v7 simulácia s dennou úlohou o priradení) zostávajú v `notebooks/`, `analysis_v6/`, `analysis_v7/` a sú opísané v denníku.

Pôvodná verzia (v5): model dopravnej úlohy (LP) prideľuje požiadavky projektu CPython (GitHub Issues) riešiteľom podľa typu (chyba / nová funkcia / dokumentácia) a kapacity; robustná verzia zohľadňuje neistotu odhadov časov; typ požiadavky sa určuje z textu klasifikáciou bez trénovania (zero-shot).

## Ako začať (Claude Code)

1. Skopírovať z Google Drive (`MyDrive/MMOV_issue_assignment/`):
   - `MMOV_issue_assignment_v5.ipynb` → `notebooks/`
   - `data/data/issues/python/cpython/0.parquet` → `data/data/issues/python/cpython/`
   - `nlp_predictions*.csv`, `result_*.csv`, `param_*.csv`, `results_summary_v*.json` → koreň projektu (sem ich zapisuje notebook)
2. `pip install -r requirements.txt`
3. `python tools/download_data.py --check` (overí md5 dát)
4. `python tools/run_notebook.py notebooks/MMOV_issue_assignment_v5.ipynb`

Podrobnosti pre Claude: `CLAUDE.md`. Denník práce: `docs/dennik_prace.md`. Text práce v5: `docs/clanok_SK.md`, v8: `docs/clanok_v8_SK.md`.

Dáta: [open-index/open-github-issues](https://huggingface.co/datasets/open-index/open-github-issues) (ODC-BY).
