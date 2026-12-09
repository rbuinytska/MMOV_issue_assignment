# Model v7: rozšírenie S-DABT – viackriteriálne robustné prideľovanie so súrnosťou z textu, overené simuláciou

Pracovný návrh (26. 11. 2026; upravený po doplnení politík a režimu s nedostatkom miest). Východisková práca: Jahanshahi, Cevik (2022), S-DABT. Zdroje: `docs/literatura_v6.md`.

## 0 Výskumné otázky

1. O koľko zmení zohľadnenie neistoty odhadov čas vybavenia oproti pôvodnej S-DABT a za akých podmienok (rozptyl časov σ, záťaž, veľkosť histórie, počet miest)?
2. O koľko zníži váha súrnosti podiel súrnych požiadaviek po termíne a koľko z tohto účinku zostane, ak sa súrnosť určuje z textu (bez trénovania / natrénovaný klasifikátor)?
3. Ako vyzerá Paretova množina politík a kde v nej leží S-DABT?

## 1 Východisková práca a odklon

| S-DABT | Táto práca |
|---|---|
| denný celočíselný program (Gurobi): ktoré požiadavky sa pridelia a komu; miesta riešiteľov, závislosti, horizont *L* = Q3 času opravy (odd. 4.4) | rovnaké denné prideľovanie bez závislostí a bez horizontu; výber požiadaviek modelom (ako S-DABT) alebo v poradí príchodu |
| jedno kritérium: α · vhodnosť + (1 − α) · rýchlosť, α = 0,5 (odd. 5.1) | tri kritériá: očakávaný čas, čas v najhoršom prípade, súrnosť; Paretova množina cez parametre politiky |
| odhady času z histórie ako presné hodnoty | intervaly neistoty (bootstrap) |
| závažnosť a priorita vylúčené ako nespoľahlivé (odd. 4.1) | súrnosť určená z textu (bez trénovania / natrénovaný klasifikátor), cena jej chýb |
| prehrávanie histórie štyroch projektov | riadená diskrétna simulácia s poznanou pravdou a plánom experimentu |

## 2 Simulácia (deň = krok)

- **Riešitelia:** 15 (R01 – R15), každý s *k*<sub>d</sub> miestami pre súbežne riešené požiadavky: Q3 + 1,5 · IQR počtu súbežne otvorených požiadaviek, najmenej 1 (pravidlo S-DABT, odd. 4.2), spolu 132. Faktor kapacity násobí počet miest (zaokrúhlenie, najmenej 1 miesto).
- **Príchody:** Poissonov proces, intenzita pre každý typ a súrnosť z trénovacieho obdobia (spolu 0,954 za deň); faktor záťaže násobí intenzity.
- **Skutočný čas riešenia:** log-normálny, medián = „pravdivý“ medián dvojice riešiteľ – typ (zmrštený odhad z dát, aj pre dvojice bez hrany), smerodajná odchýlka logaritmu σ.
- **Čo vie plánovač:** odhady mediánov ĉ a horné hranice *U* (bootstrap, γ = 0,8) z konečnej simulovanej histórie (počty ako v dátach) – preto platí prekliatie optimalizátora, ale pravda je známa.
- **Typ a súrnosť:** plánovač ich vidí cez maticu zámen klasifikátora (dokonalé štítky / bez trénovania / natrénovaný), zistenú na dátach CPython.
- **Horizont:** 180 dní zahrievania, 730 dní príchodov, potom dobeh, kým sa nevyriešia všetky požiadavky; merajú sa požiadavky s príchodom v okne.

## 3 Politiky

Denná úloha je obdĺžniková úloha o priradení: pridelí sa min(čakajúce, voľné miesta) dvojíc požiadavka – miesto s najmenším súčtom nákladov. Rieši sa presne funkciou `scipy.optimize.linear_sum_assignment` (upravený algoritmus Jonkera a Volgenanta; Crouse 2016). Kontrola: 4 024 denných úloh zo simulácie vyriešených ako celočíselný program v HiGHS má rovnaké optimálne hodnoty (relatívny rozdiel ≤ 3 · 10⁻¹⁶; `results/v7_check_highs.csv`).

Ak čaká viac požiadaviek, než je voľných miest, vyberá sa:
- **modelom** – úloha sama určí, ktoré požiadavky sa pridelia (ako celočíselný program S-DABT, odd. 4.5);
- **v poradí príchodu** (FIFO) – pri politike so súrnosťou najprv súrne.

Politiky:
- **P0 náhodne podľa histórie:** riešiteľ s pravdepodobnosťou úmernou historickému podielu na predpovedanom type, FIFO (náhrada skutočného prideľovania, s ktorým porovnáva S-DABT).
- **P1 S-DABT:** max Σ [α · *s*<sub>qd</sub> / max *s* + (1 − α) · min ĉ / ĉ<sub>qd</sub>] *x*<sub>qd</sub> (S-DABT, rovnica 2a); *s* = historický podiel riešiteľa na predpovedanom type. α ∈ {0,5; 0}, výber modelom alebo FIFO.
- **P2 navrhovaná:** min Σ [(1 − β) · ĉ<sub>qd</sub> + β · *U*<sub>qd</sub> + *w* · súrna<sub>q</sub> · *U*<sub>qd</sub>] *x*<sub>qd</sub> – vážený súčet troch kritérií z `model_v6.md`: očakávaný čas, čas v najhoršom prípade, najhorší prípad súrnych. FIFO, pri *w* > 0 súrne najprv; variant bez pravidla „súrne najprv“.
- Mriežka P2: β ∈ {0; 0,5; 1} × *w* ∈ {0; 2; 5} a 6 variantov bez „súrne najprv“; spolu 20 politík.

Rozklad účinkov:

| Porovnanie | Čo meria |
|---|---|
| P1 α = 0 − P1 α = 0,5 | vplyv vhodnosti (čas v simulácii od nej nezávisí) |
| P1 FIFO − P1 výber modelom | pravidlo výberu požiadaviek |
| P2 β = 0, *w* = 0 − P1 α = 0, FIFO | tvar kritéria: súčet časov namiesto súčtu pomerov rýchlosti |
| P2 β > 0, *w* = 0 − P2 β = 0, *w* = 0 | zohľadnenie neistoty (otázka 1) |
| P2 *w* > 0 bez „súrne najprv“ − P2 *w* = 0 | váha súrnosti pri voľbe riešiteľa (otázka 2) |
| P2 *w* > 0 − P2 *w* > 0 bez „súrne najprv“ | prednosť súrnych pri výbere (otázka 2) |

## 4 Viackriteriálne vyhodnotenie

Výsledky politiky: medián a 90. percentil času v systéme, podiel požiadaviek po termíne (39 dní), to isté pre súrne, čakanie na miesto, vyťaženie miest. Priemerný čas pri σ = 2,13 nie je spoľahlivý (ťažký chvost). Nedominované politiky v priestore (podiel po termíne, 90. percentil, podiel súrnych po termíne) tvoria Paretovu množinu, zvlášť pre každý scenár z priemerov replikácií. Kompromis sa vyberá vzdialenosťou od ideálneho bodu.

## 5 Plán experimentu

- **Základný blok:** σ ∈ {1,0; 2,13} × štítky ∈ {dokonalé; bez trénovania; natrénovaný} × záťaž ∈ {×1; ×2} × história ∈ {×1; ×4} = 24 scenárov, miesta podľa S-DABT.
- **Blok s nedostatkom miest:** kapacita 0,35 (47 miest), σ = 2,13, záťaž ×1, štítky × história = 6 scenárov.
- 20 replikácií so spoločnými náhodnými číslami (rovnaké požiadavky a odhady plánovača pre všetky politiky), párové rozdiely s 95 % intervalom spoľahlivosti; pri širokom intervale 50 replikácií. Spolu 30 × 20 × 20 = 12 000 behov.

## 6 Zdôvodnenie volieb

| Voľba | Hodnota | Prečo |
|---|---|---|
| riešitelia | 15 najaktívnejších (R01 – R15) | filter v5; pri ďalších je priveľa dvojíc bez údajov |
| miesta | Q3 + 1,5 · IQR súbežne otvorených, spolu 132 | pravidlo S-DABT (odd. 4.2) |
| príchody | Poisson, 0,954 za deň podľa typu a súrnosti | trénovacie obdobie CPython (976 dní) |
| čas riešenia | log-normálny, medián dvojice zmrštený k mediánu typu (*k* = 10) | v5, odd. 7c; vyrovná dvojice s malým počtom pozorovaní |
| σ | 2,13; 1,0 | 2,13 z dát; 1,0 ukáže, či výhoda zohľadnenia neistoty zaniká pri menšom rozptyle |
| záťaž | ×1; ×2 | ×1 skutočný tok; ×2 zvýši vyťaženie miest z 0,22 na 0,50 (σ = 2,13) |
| história | ×1; ×4 | ×1 ako v dátach; ×4 dá užšie intervaly – ukáže, či cena neistoty klesá s počtom pozorovaní |
| štítky | dokonalé; bez trénovania; natrénovaný | dokonalé = horná hranica hodnoty informácie; matice zámen z v5 a v6 |
| kapacita | 1; 0,35 | pri 1 takmer nikto nečaká; pri 0,5 tiež nie; pri 0,25 je systém preťažený (vyťaženie 0,97, čakanie rastie na stovky dní); pri 0,35 vyťaženie 0,8 – 0,9 a čaká tretina až polovica požiadaviek |
| γ, *B* | 0,8; 200 | v5: od γ = 0,8 robustný plán na nevidených dátach nestráca; *B* ako v5 a v6 |
| termín | 39 dní | Q3 času do uzavretia v trénovacom období, rovnako ako horizont *L* v S-DABT (Q3 času opravy) |
| α | 0,5; 0 | 0,5 predvolená hodnota S-DABT (odd. 5.1); pri 0 rozhoduje len rýchlosť, čo je férové porovnanie, lebo vhodnosť čas v simulácii neovplyvňuje |
| β, *w* | {0; 0,5; 1} × {0; 2; 5} | krajné hodnoty a stred averzie k riziku; stredná a silná váha súrnosti |
| zahrievanie, okno | 180 dní; 730 dní | 180 dní ≈ 3 × priemerný čas v systéme (62,7 dňa); dva roky príchodov ≈ 50 súrnych požiadaviek v jednom behu |
| replikácie | 20 (50) | párové porovnanie so spoločnými náhodnými číslami zužuje intervaly |
| riešič | upravený Jonker – Volgenant | presný a rýchly pre úlohu o priradení; overený v HiGHS |

## 7 Obmedzenia vopred

- Bez závislostí medzi požiadavkami a bez horizontu *L* (S-DABT ich má); pridelí sa aj požiadavka, ktorej odhadovaný čas presahuje *L*.
- Čas riešenia nezávisí od záťaže; súrna požiadavka sa rieši rovnako dlho ako bežná toho istého typu.
- Dni do uzavretia obsahujú aj čakanie a nečinnosť, preto odhad miest podľa S-DABT kapacitu skôr nadhodnocuje – dôvod bloku s nedostatkom miest.
- Pri kapacite 0,35 čakanie počas okna rastie (dlhé požiadavky obsadzujú miesta mesiace až roky), systém sa neustáli; výsledky platia pre dvojročný horizont a politiky sa porovnávajú na rovnakých požiadavkách.
- Parametre z CPython (15 riešiteľov) – výsledky platia pre podobný systém.
