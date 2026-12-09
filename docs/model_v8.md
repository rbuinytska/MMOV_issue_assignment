# Model v8: S-DABT so súrnosťou z textu – dvojkriteriálny celočíselný program

Konečný stav (29. 11. 2026). Východisková práca: Jahanshahi, Cevik (2022), S-DABT; overenie textu `docs/sdabt_overenie.md`.

## Výskumné otázky

1. O koľko zníži súrnosť určená z textu, zapracovaná do celočíselného programu S-DABT, oneskorenie súrnych požiadaviek a koľko za to zaplatia ostatné?
2. Ako tento účinok závisí od presnosti klasifikátora a od nedostatku miest riešiteľov?

## Odklon od S-DABT

| S-DABT | Táto práca | Prečo |
|---|---|---|
| priorita a závažnosť vylúčené ako subjektívne (odd. 4.1, 6.2) | súrnosť určená z textu klasifikátorom | odpoveď na obmedzenie, ktoré uvádzajú autori |
| poradie požiadaviek až po riešení (odd. 8) | poradie súrnych v samotnom programe (druhé kritérium) | budúca práca navrhnutá autormi (odd. 8) |
| jedno kritérium, α = 0,5 | dve kritériá, kompromisy metódou ε-obmedzení | viackriteriálne programovanie (Haimes a kol. 1971; Mavrotas 2009) |
| klasifikátor SVM; iný môže dať iný výsledok (odd. 6.3) | náhodné označenie / bez trénovania / natrénovaný / dokonalé štítky | hodnota informácie oproti zásahu rovnakého rozsahu bez informácie |
| závislosti medzi požiadavkami (2f – 2h) | bez závislostí | dáta GitHub CPython väzby blokovania neobsahujú |
| prehrávanie histórie | diskrétna simulácia s poznanou pravdou | dôsledky rozhodnutí pri známej skutočnosti |

## Denný program (deň τ)

Množiny: *Q* – čakajúce požiadavky, *S* ⊆ *Q* – požiadavky označené ako súrne, *D* – riešitelia, *t* ∈ {0, …, *L* − 1} – deň začiatku od dnes. *L* = 18 dní (⌈Q3⌉ času do uzavretia po očistení, ako v S-DABT).

Parametre:
- *c*<sub>qd</sub> = ⌈ĉ<sub>d, typ q</sub>⌉ – odhadovaný čas riešenia v dňoch (typ predpovedaný z textu),
- *a*<sub>dt</sub> – počet miest riešiteľa *d* voľných v deň *t* podľa odhadov plánovača (miesto je voľné od konca poslednej požiadavky, ktorú má pridelenú; s časom neklesá),
- *v*<sub>qd</sub> = α · *s*<sub>qd</sub> / max<sub>d</sub> *s*<sub>qd</sub> + (1 − α) · min<sub>d</sub> *c*<sub>qd</sub> / *c*<sub>qd</sub> – hodnota priradenia podľa S-DABT (2a), α = 0,5.

Premenná *x*<sub>qdt</sub> ∈ {0, 1}: požiadavka *q* začne u riešiteľa *d* v deň *t*; definovaná len pre *t* + *c*<sub>qd</sub> ≤ *L* (2d).

Kritériá:
- *f*<sub>1</sub> = Σ *v*<sub>qd</sub> *x*<sub>qdt</sub> → max (S-DABT),
- *f*<sub>2</sub> = Σ<sub>q ∈ S</sub> [Σ<sub>d,t</sub> *t* · *x*<sub>qdt</sub> + *L* · (1 − Σ<sub>d,t</sub> *x*<sub>qdt</sub>)] → min (súčet oneskorení začiatku súrnych; nepridelená súrna sa počíta ako *L* dní).

Obmedzenia:
- Σ<sub>d,t</sub> *x*<sub>qdt</sub> ≤ 1 pre každé *q* (2b),
- Σ<sub>q</sub> Σ<sub>t′ ≤ t ≤ t′ + c<sub>qd</sub> − 1</sub> *x*<sub>qdt′</sub> ≤ *a*<sub>dt</sub> pre každé *d*, *t* (2c a 2e spolu).

Posledné obmedzenie nahrádza premenné pre jednotlivé miesta: miesta jedného riešiteľa sú rovnaké a voľná kapacita s časom neklesá, preto sa každý plán, ktorý ho spĺňa, dá rozdeliť do konkrétnych miest (kontroluje sa výpočtom proti formulácii s miestami).

## Metóda ε-obmedzení každý deň

1. Tabuľka výplat lexikograficky: *f*<sub>1</sub>* = max *f*<sub>1</sub>, pri ňom *f*<sub>2</sub><sup>max</sup> = min *f*<sub>2</sub>; *f*<sub>2</sub>* = min *f*<sub>2</sub>.
2. Hranica ε = min(*f*<sub>2</sub><sup>max</sup>; *f*<sub>2</sub>* + *E* · |*S*|): súrne požiadavky smú začať spolu najviac o *E* dní na požiadavku neskôr, než je najskorší možný začiatok. *E* ∈ {0; 0,5; 1; 2; 4; 8; ∞}; *E* = ∞ je S-DABT so súrnosťou len pri zhode.
3. max *f*<sub>1</sub> − δ · Σ *t* · *x*<sub>qdt</sub> pri *f*<sub>2</sub> ≤ ε; malé δ = 10⁻⁵ uprednostní skorší začiatok pri rovnakej hodnote (S-DABT deň začiatku v cieli nemá).

Relatívna hranica ε = *f*<sub>2</sub>* + λ (*f*<sub>2</sub><sup>max</sup> − *f*<sub>2</sub>*) kompromisy nerozlišuje: súrnych je denne málo, *f*<sub>2</sub> je celé číslo a jeho denný rozsah býva 1 – 2 dni, takže každé λ < 1 vynúti najlepšiu možnosť pre súrne (overené pre λ ∈ {0,25; …; 0,999}). Bez súrnych požiadaviek stačí jedno riešenie. Rieši HiGHS (`scipy.optimize.milp`).

Postup ako S-DABT (odd. 4.5, kroky 3 – 5): program sa každý deň rieši len pre nové a doteraz nepridelené požiadavky, pridelenie sa zafixuje (požiadavka sa zaradí do radu čakajúcich na mieste riešiteľa). Keď sa miesto uvoľní, riešiteľ hneď začne ďalšiu požiadavku z radu. Plánovač pozná len odhady; požiadavka, ktorá trvá dlhšie, než sa odhadlo, sa podľa neho skončí zajtra.

## Simulácia a kalibrácia

Kalibrácia len z trénovacieho obdobia CPython (1. 5. 2022 – 31. 12. 2024) po očistení podľa S-DABT (odd. 4.6, kritérium 5): vylúčené požiadavky s časom do uzavretia nad Q3 + 1,5 · IQR = 95,7 dňa (14,8 %). `results/v8_calibration.json`: 0,812 požiadavky za deň (súrne 0,062), 47 miest (Q3 + 1,5 · IQR súbežne otvorených, 1 – 8 na riešiteľa), *L* = 18 dní.

- **Skutočný čas:** empirické rozdelenie očistených dní dvojice riešiteľ – typ (30 dvojíc s ≥ 5 záznamami, 776 z 805); ostatné dvojice: zmrštený medián dvojice × empirické rezíduum logaritmu (`analysis_v8/residuals8.py`, `sim8.Scen(service="cell")`). Spoločné náhodné čísla cez kvantil rovnomerného čísla *u*.
- **Odhady plánovača:** priemery zo simulovanej histórie s počtami ako v dátach, zmrštené (v logaritmoch) k priemeru typu (váha 10) – priemer ako v S-DABT, odd. 4.1 (`Scen(estimate="mean")`). Citlivosť: mediány (`main8.py 30 median`).
- **Požiadavka mimo horizontu:** ak odhad presahuje *L* u všetkých riešiteľov, požiadavka nemá v programe premennú; pridelí sa riešiteľovi s najkratším odhadom na jeho najskôr voľné miesto (`overflow`). Stalo sa to v 1 z 90 histórií plánovača (73 miest, replikácia 25, ≈ 11 % požiadaviek behu); bez nej sa výsledky pri 73 miestach líšia najviac o 0,3 p. b.
- **Typ** predpovedá vo všetkých scenároch klasifikátor bez trénovania; mení sa len zdroj súrnosti.

**Overenie** historickou politikou (riešiteľ náhodne v pomere k historickým počtom typu, najskôr voľné miesto; `policy="history"`), 47 miest:

| Súbor | Priemer (dni) | Medián | 90. percentil | Po termíne |
|---|---|---|---|---|
| dáta 2022 – 2024 (kalibrácia) | 14,1 | 4,2 | 42,8 | 24,5 % |
| simulácia | 14,4 | 5,2 | 43,4 | 26,2 % |
| dáta 2025 (nepoužité na kalibráciu, 178 požiadaviek) | 17,1 [13,7; 20,5] | 5,0 | 57,5 | 30,3 % [23,6; 37,1] |
| simulácia s počtom príchodov roku 2025 (0,6-násobok) | 13,9 [12,1; 17,1] | 4,9 | 42,1 | 25,1 % [20,5; 29,5] |

Priemer, medián a podiel po termíne ležia v 95 % intervaloch dát roku 2025, 90. percentil tesne pod nimi (interval 42,4 – 69,3); simulácia mierne podhodnocuje: v roku 2025 sa požiadavky riešili dlhšie napriek o 40 % menšiemu počtu (`analysis_v8/validate2025.py`). Logaritmicko-normálny čas s jedným σ (pôvodná verzia) reprodukoval mediány, ale nie priemer (11,3 dňa, 19,5 % po termíne).

## Experiment

Faktory: miesta {73; 47; 27} = miesta každého riešiteľa × {1,5; 1; 0,65}, zaokrúhlené, najmenej 1 (pôvodná S-DABT má po termíne 21,5 %, 28,6 % a 34,5 %) × súrnosť {žiadna (pôvodná S-DABT); náhodné označenie 7,5 % požiadaviek; bez trénovania; natrénovaný; dokonalé štítky} × *E* ∈ {0; 0,5; 1; 2; 4; 8; ∞}. Porovnania: jednoduché pravidlo (označené na najskorší plánovaný začiatok, ostatné pôvodná S-DABT; `policy="greedy"`), druhé kritérium nad všetkými požiadavkami (*S* = *Q*), historická politika. 30 replikácií so spoločnými náhodnými číslami, párové rozdiely s 95 % intervalom spoľahlivosti, 2 880 behov (`analysis_v8/main8.py`, `analyze_main8.py`, `tools/make_figures_main8.py`).

Informačná zložka = text − náhodné označenie; jej podiel = (náhodné − text) / (náhodné − dokonalé), interval bootstrap cez replikácie.

**Hlavné výsledky (E = 0, 47 miest, rozdiel oproti pôvodnej S-DABT s 25,7 % súrnych po termíne):** náhodné označenie −1,0 ± 1,9 p. b. (nevýznamné), bez trénovania −3,4 ± 1,8, natrénovaný −5,8 ± 1,7, dokonalé štítky −13,7 ± 2,1; ostatné požiadavky do 1 p. b., cieľ S-DABT najviac −0,1 %. Informačný podiel: natrénovaný 37 – 45 %, bez trénovania 13 – 19 % (73 / 47 / 27 miest). Jednoduché pravidlo = ε pri E = 0. Uvoľnenie E zvyšuje podiel súrnych po termíne bez zisku na cieli (kompromis prakticky neexistuje). Druhé kritérium nad všetkými: −13,0 / −11,4 p. b. za 2,8 % cieľa.

Citlivosť: plánovač s mediánmi (`main8.py 30 median`, `results/v8_main_median_*`: S-DABT preťažená, 57 % po termíne pri 47 miestach; náhodné −6,9, klasifikátory −10,9 a −16,9, dokonalé −39,3 p. b.; informačný podiel 13 % a 31 %), logaritmicko-normálny čas s priemermi (`sens_lognormal8.py`: pri 47 miestach S-DABT len 12,9 % po termíne, účinky malé; pri 27 miestach podobné hlavnému experimentu), mriežka citlivosti klasifikátora pri 7,5 % označených (`sens_final8.py`: pri 47 miestach −1,7 / −3,3 / −7,0 / −9,1 p. b. pre P(označená | súrna) = 0,1 / 0,25 / 0,5 / 0,75). Staršie verzie: `experiment8.py`, `analyze8.py`, `checks8.py`.

## Obmedzenia

- Bez závislostí medzi požiadavkami; súrna požiadavka sa rieši rovnako dlho ako bežná toho istého typu.
- Pridelenie sa po zafixovaní nemení (ako S-DABT, odd. 4.5).
- Empirické rozdelenia dvojíc z malých vzoriek (≥ 5 záznamov); systém sa v čase mení (rok 2025 pomalší).
- Matice zámen z trénovacieho obdobia; na roku 2025 (14 súrnych) nižšia ROC-AUC (0,65 a 0,73).
- Výsledky platia pre podobný systém ako 15 hlavných riešiteľov CPython.
