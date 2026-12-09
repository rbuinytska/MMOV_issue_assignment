# Súrnosť určená z textu v celočíselnom modeli prideľovania požiadaviek: dvojkriteriálne rozšírenie S-DABT

**Ekonomická univerzita v Bratislave, Fakulta hospodárskej informatiky**

Semestrálna práca z predmetu Modely a metódy operačného výskumu

Doktorandské štúdium, študijný program Data science v ekonómii

Autorka: Ing. Ruslana Buinytska

Bratislava 2026

## Abstrakt

Model S-DABT (Jahanshahi a Cevik, 2022) prideľuje hlásenia chýb riešiteľom celočíselným programom, ktorý určuje riešiteľa aj deň začiatku. Prioritu a závažnosť hlásení autori vylúčili ako subjektívne a poradie požiadaviek v modeli navrhli ako budúcu prácu. Práca na tieto obmedzenia nadväzuje: do denného programu S-DABT pridáva druhé kritérium, oneskorenie začiatku súrnych požiadaviek, pričom súrnosť určuje klasifikátor z textu. Kompromis medzi kritériami rieši každý deň metóda ε-obmedzení v riešiči HiGHS a dôsledky overuje diskrétna simulácia projektu CPython (15 riešiteľov, 0,81 požiadavky za deň), ktorá pri historickom spôsobe prideľovania reprodukuje rozdelenie času vybavenia v dátach. Pri počte miest podľa pravidla S-DABT (47) je pri pôvodnej S-DABT po termíne 55,4 % súrnych požiadaviek. Súrnosť z textu tento podiel zníži o 10,9 p. b. (klasifikátor bez trénovania) a o 16,9 p. b. (natrénovaný klasifikátor), dokonalé štítky o 39,3 p. b. Ostatné požiadavky sa zlepšia o 5 – 8 p. b. a cieľ S-DABT klesne o 1,4 – 1,7 %. Náhodné označenie rovnakého podielu požiadaviek však samo prinesie 6,9 p. b., lebo cieľ S-DABT neberie do úvahy deň začiatku. Informácia z textu tak zachová 13 %, resp. 31 % informačnej hodnoty dokonalých štítkov. Pri dvojnásobku miest je účinok zanedbateľný. Hodnota ukazovateľa odvodeného z textu teda závisí od presnosti klasifikátora, od zaťaženia systému a od toho, s čím sa porovnáva.

**Kľúčové slová:** celočíselné programovanie, viackriteriálne programovanie, metóda ε-obmedzení, prideľovanie hlásení (bug triage), diskrétna simulácia, klasifikácia textu, hodnota informácie

## 1 Úvod

Softvérové projekty dostávajú denne nové požiadavky: hlásenia chýb, návrhy nových funkcií a pripomienky k dokumentácii. Každú musí niekto prevziať. Niektoré sú súrne: hlásia pád programu, bezpečnostnú chybu alebo problém, ktorý blokuje vydanie novej verzie. Ak je riešiteľov a ich času málo, rozhodnutie, kto a kedy požiadavku začne, ovplyvňuje, koľko súrnych požiadaviek sa vyrieši neskoro.

Model S-DABT (Jahanshahi a Cevik, 2022) rieši prideľovanie celočíselným programom: každý deň určí, ktoré čakajúce požiadavky dostane ktorý riešiteľ a v ktorý deň ich začne. Cieľom je kombinácia vhodnosti riešiteľa a rýchlosti. Prioritu a závažnosť hlásení autori zámerne vylúčili, lebo sú podľa doterajšej literatúry nespoľahlivé a subjektívne (odd. 4.1 a 6.2). Ako budúcu prácu navrhujú zahrnúť poradie požiadaviek priamo do modelu (odd. 8) a uvádzajú, že iný klasifikátor textu môže viesť k iným výsledkom (odd. 6.3).

Súrnosť však nemusí pochádzať od človeka. Možno ju určiť z textu požiadavky klasifikátorom, ktorý je chybný, ale nezávislý od subjektívneho úsudku. Vtedy vzniká otázka, koľko taký nepresný ukazovateľ v optimalizačnom modeli prinesie. Práca si kladie dve výskumné otázky:

1. O koľko zníži súrnosť určená z textu, zapracovaná do celočíselného programu S-DABT, oneskorenie súrnych požiadaviek a koľko za to zaplatia ostatné?
2. Ako tento účinok závisí od presnosti klasifikátora a od nedostatku miest riešiteľov?

Denný program S-DABT rozširujeme o druhé kritérium a kompromisy medzi kritériami počítame metódou ε-obmedzení. Súrnosť do modelu vstupuje cez maticu zámen skutočného klasifikátora. Dôsledky overujeme diskrétnou simuláciou, v ktorej je skutočný čas riešenia známy, takže politiky možno porovnať na rovnakých požiadavkách. Účinok súrnosti z textu porovnávame nielen s pôvodnou S-DABT, ale aj s náhodným označením rovnakého podielu požiadaviek. Tak oddelíme hodnotu informácie od samotného zásahu do poradia. Práca súvisí s dizertačnou prácou autorky, ktorá skúma ukazovatele odvodené z textu v modeloch hromadnej obsluhy a simulácie.

## 2 Prehľad literatúry

**Prideľovanie hlásení.** V softvérovom inžinierstve sa úloha nazýva bug triage. Anvik, Hiew a Murphy (2006) odporúčali vhodných vývojárov podľa histórie metódami strojového učenia. Kallis a kol. (2019) automaticky zaraďovali požiadavky na GitHube medzi chyby, vylepšenia a otázky. Herzig, Just a Zeller (2013) ukázali, že ani štítky pridelené ľuďmi nie sú spoľahlivé. Tieto prístupy predpovedajú riešiteľa alebo typ, ale neberú do úvahy kapacitu riešiteľov.

**Celočíselné modely prideľovania.** DABT (Jahanshahi a kol., 2021) prideľuje hlásenia celočíselným programom s cieľom vhodnosť a čas opravy a s obmedzeniami na závislosti medzi hláseniami. S-DABT (Jahanshahi a Cevik, 2022) doplnil miesta riešiteľov (počet súbežne riešených hlásení) a deň začiatku. Na štyroch projektoch mal najkratší priemerný čas opravy spomedzi porovnávaných metód, ale viac hlásení po termíne než DABT (odd. 5.1).

**Viackriteriálne programovanie.** Pri viacerých cieľoch hľadáme riešenia efektívne v Paretovom zmysle (Ehrgott, 2005). Metóda ε-obmedzení (Haimes, Lasdon a Wismer, 1971) optimalizuje jeden cieľ a ostatné drží pod zvolenou hranicou. Mavrotas (2009) odporúča hranice odvodiť z tabuľky výplat, ktorú treba počítať lexikograficky, aby sa vylúčili slabo efektívne riešenia. Na rozdiel od váženého súčtu nájde metóda ε-obmedzení aj riešenia, ktoré váženým súčtom celočíselného programu nemožno dosiahnuť (Ehrgott, 2005).

**Klasifikácia textu.** Yin, Hay a Roth (2019) chápu klasifikáciu bez trénovacích príkladov ako úlohu logického vyplývania. Laurer a kol. (2023) na tomto princípe natrénovali univerzálne klasifikátory na architektúre DeBERTaV3 (He, Gao a Chen, 2023). Natrénovaný klasifikátor v tejto práci je logistická regresia nad vážením TF-IDF (Pedregosa a kol., 2011).

## 3 Východisková práca a odklon od nej

Tabuľka 1 zhŕňa, čo preberáme z S-DABT a v čom sa líšime.

*Tabuľka 1: S-DABT a táto práca*

| S-DABT | Táto práca |
| --- | --- |
| denný celočíselný program: riešiteľ, miesto a deň začiatku; horizont *L* = Q3 času opravy (odd. 4.4) | rovnaký program s horizontom *L* |
| jedno kritérium: α · vhodnosť + (1 − α) · rýchlosť, α = 0,5 (odd. 5.1) | to isté kritérium a druhé: oneskorenie súrnych požiadaviek |
| priorita a závažnosť vylúčené (odd. 4.1, 6.2) | súrnosť z textu dvoma klasifikátormi, náhodné označenie ako dolná a dokonalé štítky ako horná hranica |
| poradie podľa dôležitosti až po riešení (odd. 8) | poradie súrnych priamo v programe |
| závislosti medzi hláseniami (odd. 4.4) | bez závislostí – dáta GitHub CPython väzby blokovania neobsahujú |
| prehrávanie histórie štyroch projektov Bugzilla, riešič Gurobi | diskrétna simulácia kalibrovaná na CPython, riešič HiGHS |

Postup preberáme z S-DABT (odd. 4.5): program sa rieši raz denne pre nové a doteraz nepridelené požiadavky, pridelenie sa zafixuje a rozvrh riešiteľov sa aktualizuje podľa odhadovaných časov. Preberáme aj očistenie dát (odd. 4.6): vylučujú sa požiadavky s časom riešenia nad Q3 + 1,5 · IQR.

## 4 Model

### 4.1 Denný program

V deň τ označme *Q* čakajúce nepridelené požiadavky, *S* ⊆ *Q* požiadavky, ktoré klasifikátor označil ako súrne, *D* riešiteľov a *t* ∈ {0, …, *L* − 1} deň začiatku od dnes. Parametre:

- *c*<sub>qd</sub> = ⌈ĉ<sub>d,k(q)</sub>⌉ – odhadovaný čas riešenia požiadavky *q* riešiteľom *d* v dňoch, kde *k*(*q*) je typ predpovedaný z textu;
- *a*<sub>dt</sub> – počet miest riešiteľa *d*, ktoré sú podľa odhadov voľné v deň *t*;
- *v*<sub>qd</sub> = α · *s*<sub>qd</sub> / max<sub>d′</sub> *s*<sub>qd′</sub> + (1 − α) · min<sub>d′</sub> *c*<sub>qd′</sub> / *c*<sub>qd</sub> – hodnota priradenia podľa S-DABT, kde *s*<sub>qd</sub> je historický podiel riešiteľa na danom type a α = 0,5.

Premenná *x*<sub>qdt</sub> ∈ {0, 1} vyjadruje, že požiadavka *q* začne u riešiteľa *d* v deň *t*. Definujeme ju len pre *t* + *c*<sub>qd</sub> ≤ *L*, teda riešenie sa musí skončiť v horizonte. Kritériá sú:

*f*<sub>1</sub>(*x*) = Σ<sub>q,d,t</sub> *v*<sub>qd</sub> *x*<sub>qdt</sub> → max,

*f*<sub>2</sub>(*x*) = Σ<sub>q∈S</sub> [Σ<sub>d,t</sub> *t* · *x*<sub>qdt</sub> + *L* · (1 − Σ<sub>d,t</sub> *x*<sub>qdt</sub>)] → min.

Prvé kritérium je cieľ S-DABT. Druhé je súčet oneskorení začiatku súrnych požiadaviek; nepridelená súrna požiadavka sa počíta ako *L* dní. Obmedzenia:

Σ<sub>d,t</sub> *x*<sub>qdt</sub> ≤ 1 pre každé *q* ∈ *Q*,

Σ<sub>q</sub> Σ<sub>t′: t′ ≤ t ≤ t′+c<sub>qd</sub>−1</sub> *x*<sub>qdt′</sub> ≤ *a*<sub>dt</sub> pre každé *d* ∈ *D*, *t* < *L*.

Prvé obmedzenie pridelí požiadavku najviac raz. Druhé zaručí, že riešiteľ v žiadnom dni nerieši viac požiadaviek, než má voľných miest. S-DABT má premenné pre každé miesto zvlášť. Keďže miesta jedného riešiteľa sú rovnocenné a ich voľná kapacita s časom neklesá, každý plán, ktorý spĺňa súhrnné obmedzenie, sa dá rozdeliť do konkrétnych miest. Na 60 náhodných úlohách mali obe formulácie rovnaké optimálne hodnoty (najväčší rozdiel 9 · 10⁻¹⁶).

### 4.2 Metóda ε-obmedzení

Každý deň s aspoň jednou súrnou požiadavkou najprv zostavíme tabuľku výplat lexikograficky (Mavrotas, 2009): *f*<sub>1</sub>* = max *f*<sub>1</sub> a pri ňom najmenšie *f*<sub>2</sub><sup>max</sup>; *f*<sub>2</sub>* = min *f*<sub>2</sub>. Potom riešime

max *f*<sub>1</sub>(*x*) − δ Σ *t* · *x*<sub>qdt</sub> pri *f*<sub>2</sub>(*x*) ≤ min(*f*<sub>2</sub><sup>max</sup>; *f*<sub>2</sub>* + *E* · |*S*|).

Parameter *E* udáva, o koľko dní na jednu súrnu požiadavku smú súrne požiadavky spolu začať neskôr než pri najskoršom možnom začiatku. *E* = 0 dáva súrnym najvyššiu prednosť, *E* = ∞ je pôvodný cieľ S-DABT. Malé δ = 10⁻⁵ pri rovnakej hodnote *f*<sub>1</sub> uprednostní skorší začiatok, lebo cieľ S-DABT deň začiatku neobsahuje.

Zvyčajná relatívna hranica *f*<sub>2</sub>* + λ (*f*<sub>2</sub><sup>max</sup> − *f*<sub>2</sub>*) tu kompromisy nerozlišuje. Súrnych požiadaviek je denne málo, *f*<sub>2</sub> je celé číslo a jeho denný rozsah býva 1 – 2 dni, takže každé λ < 1 vynúti najlepšiu možnosť pre súrne. V simulácii dávali λ ∈ {0; 0,25; 0,5; 0,75; 0,9; 0,95; 0,99; 0,999} prakticky rovnaký výsledok a celý prechod nastal až pri λ = 1. Preto hranicu udávame v dňoch.

Programy rieši HiGHS (Huangfu a Hall, 2018) cez rozhranie SciPy (Virtanen a kol., 2020) s relatívnou toleranciou optimality 10⁻⁹.

## 5 Simulácia a kalibrácia

### 5.1 Dáta

Parametre odhadujeme z verejného súboru open-github-issues (Open Index, 2026), časť python/cpython. Používame vyriešené požiadavky vytvorené od 1. 5. 2022 s riešiteľom a práve jedným štítkom typu (`type-bug`, `type-feature`, `docs`). Trénovacie obdobie je 1. 5. 2022 – 31. 12. 2024 (976 dní) a model zahŕňa 15 riešiteľov s najväčším počtom požiadaviek, označených R01 – R15. Ich parametre nehodnotia schopnosti konkrétnych ľudí, lebo dni do uzavretia zahŕňajú aj čakanie a nečinnosť.

Podľa S-DABT vylučujeme požiadavky s časom do uzavretia nad Q3 + 1,5 · IQR = 95,7 dňa (14,8 % požiadaviek). Za súrnu považujeme požiadavku so štítkom `release-blocker`, `deferred-blocker`, `type-crash` alebo `type-security`.

*Tabuľka 2: Parametre simulácie*

| Parameter | Hodnota | Zdroj |
| --- | --- | --- |
| príchody | Poissonov proces, 0,812 za deň (súrne 0,062) | trénovacie obdobie po očistení |
| miesta riešiteľov | 1 – 8, spolu 47 | Q3 + 1,5 · IQR súbežne otvorených požiadaviek (S-DABT, odd. 4.2) |
| skutočný čas | empirické rozdelenie dní dvojice riešiteľ – typ (30 dvojíc s aspoň 5 pozorovaniami, 776 z 805 záznamov); ostatné dvojice: medián dvojice krát empirické rezíduum logaritmu | očistené trénovacie dáta |
| medián dvojice riešiteľ – typ | 1,3 – 14,8 dňa | medián dvojice zmrštený k mediánu typu (váha 10 pozorovaní) |
| horizont a termín *L* | 18 dní | ⌈Q3⌉ času do uzavretia po očistení (S-DABT, odd. 4.4) |
| odhady plánovača | mediány zo simulovanej histórie s počtami ako v dátach, zmrštené k mediánu typu | prekliatie optimalizátora (Smith a Winkler, 2006) |

**Overenie simulácie.** Politika, ktorá vyberá riešiteľa náhodne v pomere k historickým počtom daného typu a požiadavku zaradí na jeho najskôr voľné miesto, napodobňuje historické prideľovanie. Pri 47 miestach dáva priemerný čas vybavenia 14,7 dňa (v dátach 14,1), medián 5,2 dňa (4,2), 90. percentil 44,2 dňa (42,8) a 26,6 % požiadaviek po termíne (24,5 %). Pôvodne sme skutočný čas generovali z logaritmicko-normálneho rozdelenia s jedným rozptylom pre všetky dvojice. To reprodukovalo mediány, no priemer len 11,3 dňa a 19,5 % po termíne, lebo rozptyl sa medzi dvojicami výrazne líši. Preto používame empirické rozdelenia dvojíc.

### 5.2 Klasifikátory súrnosti

Súrnosť určujú dva klasifikátory. Klasifikátor bez trénovania (`MoritzLaurer/deberta-v3-base-zeroshot-v2.0`; Laurer a kol., 2023) posudzuje hypotézu, že požiadavka hlási pád, bezpečnostnú chybu alebo problém blokujúci vydanie. Natrénovaný klasifikátor je logistická regresia nad TF-IDF slov a dvojíc slov, natrénovaná na všetkých požiadavkách CPython z trénovacieho obdobia a hodnotená predpoveďami mimo trénovacej časti. Za súrne sa označí 7 % požiadaviek s najvyšším skóre, čo zodpovedá podielu súrnych v dátach.

*Tabuľka 3: Matice zámen klasifikátorov súrnosti (15 riešiteľov, trénovacie obdobie)*

| Klasifikátor | ROC-AUC | P(označená súrna \| súrna) | P(označená súrna \| bežná) |
| --- | --- | --- | --- |
| náhodné označenie | 0,5 | 0,075 | 0,075 |
| bez trénovania | 0,678 | 0,23 | 0,061 |
| natrénovaný | 0,823 | 0,39 | 0,049 |
| dokonalé štítky | 1 | 1 | 0 |

Oba klasifikátory označia približne 7,5 % požiadaviek. Náhodné označenie s rovnakým podielom neobsahuje o súrnosti žiadnu informáciu; ukazuje, koľko prinesie samotné uprednostnenie časti požiadaviek. Na očistených dátach (793 požiadaviek, 61 súrnych) sú matice blízke: 0,21 a 0,059 pri klasifikátore bez trénovania, 0,34 a 0,048 pri natrénovanom. Typ požiadavky predpovedá vo všetkých scenároch klasifikátor bez trénovania (presnosť 80,1 % oproti 68,3 % pri predpovedi najčastejšieho typu), aby sa účinok súrnosti nemiešal s účinkom typu.

### 5.3 Priebeh simulácie

Simulácia postupuje po dňoch. Požiadavky prichádzajú, plánovač vyrieši denný program pre nové a nepridelené požiadavky a každé pridelenie zafixuje: požiadavka sa zaradí do radu čakajúcich na zvolenom mieste riešiteľa. Keď sa miesto uvoľní, riešiteľ hneď začne ďalšiu požiadavku z radu. Skutočný čas riešenia plánovač nepozná; požiadavka, ktorá trvá dlhšie, než sa odhadlo, sa podľa neho skončí na druhý deň. Požiadavka je po termíne, ak od príchodu po vyriešenie uplynie viac než *L* = 18 dní.

Každý beh má 180 dní zahrievania a 730 dní príchodov. Replikácie používajú spoločné náhodné čísla (Law, 2015): pri rovnakej násade majú všetky politiky rovnaké požiadavky, rovnaké skutočné štítky a rovnaké skutočné časy riešenia. Rozdiely politík preto meriame párovo.

### 5.4 Plán experimentu

Faktory sú počet miest {94; 62; 47}, zdroj súrnosti {žiadny, teda pôvodná S-DABT; náhodné označenie; klasifikátor bez trénovania; natrénovaný klasifikátor; dokonalé štítky} a parameter *E* ∈ {0; 0,5; 1; 2; 4; 8; ∞}. Počet 47 zodpovedá pravidlu S-DABT, 62 a 94 sú 1,25-násobok a dvojnásobok. Pri pôvodnej S-DABT je pri nich po termíne 20 %, 30 % a 57 % požiadaviek, teda od dostatku miest po preťaženie. Pridávame tri porovnania: jednoduché pravidlo, ktoré označené požiadavky pridelí na miesto s najskorším plánovaným začiatkom a ostatné pridelí pôvodná S-DABT; druhé kritérium nad všetkými požiadavkami (*S* = *Q*); historickú politiku z odd. 5.1. Každá kombinácia má 30 replikácií; spolu 2 880 behov. Uvádzame priemerné párové rozdiely oproti pôvodnej S-DABT s 95 % intervalom spoľahlivosti.

## 6 Výsledky

### 6.1 Pôvodná S-DABT podľa počtu miest

Pri 94 miestach je pôvodná S-DABT lepšia než historická politika (po termíne 20,3 % oproti 24,3 %). Pri 47 miestach je výrazne horšia: po termíne je 57,0 % požiadaviek oproti 26,6 % pri historickej politike a priemerný čas vybavenia je 39,6 dňa. Miesta pritom nie sú vyťažené (18 %). Rady vznikajú u riešiteľov, ktorých S-DABT uprednostňuje pre vhodnosť a krátky medián času, hoci ich časy majú dlhý chvost.

### 6.2 Účinok súrnosti a jeho cena

*Tabuľka 4: Rozdiel oproti pôvodnej S-DABT pri E = 0 (priemer ± polovica 95 % intervalu spoľahlivosti)*

| Miesta | Súrnosť | Súrne po termíne (p. b.) | Čakanie súrnych (dni) | Ostatné po termíne (p. b.) | Cieľ S-DABT (%) |
| --- | --- | --- | --- | --- | --- |
| 62 | náhodné označenie | −1,6 ± 2,1 | −1,2 ± 0,8 | −2,4 ± 1,1 | −0,5 |
| 62 | bez trénovania | −1,7 ± 2,5 | −1,7 ± 1,0 | −1,8 ± 0,8 | −0,5 |
| 62 | natrénovaný | −3,7 ± 3,0 | −2,4 ± 1,3 | −1,8 ± 0,8 | −0,6 |
| 62 | dokonalé štítky | −10,1 ± 3,4 | −5,4 ± 1,5 | −0,8 ± 0,8 | −0,6 |
| 47 | náhodné označenie | −6,9 ± 3,1 | −8,0 ± 4,2 | −6,8 ± 1,9 | −1,5 |
| 47 | bez trénovania | −10,9 ± 3,7 | −10,0 ± 3,8 | −7,6 ± 2,2 | −1,4 |
| 47 | natrénovaný | −16,9 ± 4,5 | −14,2 ± 4,9 | −6,3 ± 2,1 | −1,5 |
| 47 | dokonalé štítky | −39,3 ± 6,9 | −29,9 ± 7,2 | −5,4 ± 2,3 | −1,7 |

Pri pôvodnej S-DABT je po termíne 18,0 %, 24,5 % a 55,4 % súrnych požiadaviek (94, 62 a 47 miest). Pri 94 miestach mení súrnosť podiel súrnych po termíne najviac o 0,8 p. b. S ubúdajúcimi miestami účinok rastie: pri 47 miestach znížia dokonalé štítky podiel súrnych po termíne z 55,4 % na 16,1 %, natrénovaný klasifikátor na 38,5 % a klasifikátor bez trénovania na 44,5 %. Ostatné požiadavky sa nezhoršia, pri 47 miestach sa zlepšia o 5 – 8 p. b. Cenu nesie len cieľ S-DABT, ktorý klesne najviac o 1,7 %.

Jednoduché pravidlo s najskorším začiatkom pre označené požiadavky dáva pri *E* = 0 rovnaké výsledky ako program s ε-obmedzením: rozdiely sú vo všetkých scenároch do 2 p. b. a nevýznamné. Pri najvyššej prednosti súrnych teda celočíselný program nič nepridáva. Jeho prínos je v kompromisoch pri *E* > 0.

![Obr. 1](../results/figures/obr1_kompromis.png)

*Obr. 1: Kompromis medzi cieľom S-DABT a podielom súrnych požiadaviek po termíne pri 62 a 47 miestach. Body na čiare zodpovedajú E = 0; 0,5; 1; 2; 4; 8 dní a hranici bez obmedzenia (krížik, pôvodná S-DABT). Pri 94 miestach ležia všetky body do 0,0002 od hodnoty pôvodnej S-DABT.*

Pri 47 miestach a dokonalých štítkoch rastie podiel súrnych po termíne s uvoľňovaním hranice zo 16,1 % (*E* = 0) cez 23,5 % (*E* = 2) a 41,0 % (*E* = 8) na 55,4 % bez obmedzenia, zatiaľ čo cieľ S-DABT stúpa z 0,905 na 0,921 (obr. 1). Hranica *E* = 2 zachová 81 % zníženia dosiahnutého pri *E* = 0 za 70 % jeho ceny. Pri klasifikátoroch je krivka plochšia a niektoré body sú dominované, no len o rozdiely menšie než náhodné kolísanie.

Ak druhé kritérium zahŕňa všetky požiadavky, pri 47 miestach klesne podiel po termíne pri súrnych o 39,5 ± 6,8 p. b. a pri ostatných o 37,3 ± 5,5 p. b., no cieľ S-DABT klesne o 8,5 % (obr. 2). Pri 62 miestach je to −10,0 a −10,7 p. b. za 4,1 %.

### 6.3 Presnosť klasifikátora a nedostatok miest

Účinok súrnosti z textu má dve zložky: samotné uprednostnenie časti požiadaviek, ktoré prinesie aj náhodné označenie, a informáciu o tom, ktoré požiadavky sú naozaj súrne. Tabuľka 5 uvádza informačnú zložku a jej podiel na informačnej zložke dokonalých štítkov.

*Tabuľka 5: Informačná zložka účinku pri E = 0: zníženie podielu súrnych po termíne oproti náhodnému označeniu (p. b.) a podiel z rovnakej zložky dokonalých štítkov (95 % interval bootstrap)*

| Miesta | Dokonalé štítky | Natrénovaný | Bez trénovania |
| --- | --- | --- | --- |
| 94 | −0,7 | −0,2 ± 0,3; 32 % [0; 74] | −0,2 ± 0,2; 21 % [0; 50] |
| 62 | −8,4 | −2,0 ± 1,8; 24 % [7; 39] | −0,1 ± 1,2; 1 % [−14; 12] |
| 47 | −32,4 | −10,1 ± 3,3; 31 % [23; 39] | −4,1 ± 2,2; 13 % [6; 18] |

![Obr. 2](../results/figures/obr2_miesta.png)

*Obr. 2: Podiel súrnych (vľavo) a ostatných (vpravo) požiadaviek po termíne podľa počtu miest pri pôvodnej S-DABT a pri E = 0. Pri súrnych sa čiara dokonalých štítkov prekrýva s druhým kritériom nad všetkými požiadavkami.*

Natrénovaný klasifikátor zachová približne tretinu informačnej hodnoty dokonalých štítkov, klasifikátor bez trénovania pri 47 miestach približne osminu a pri 62 miestach nič. Pri 47 miestach tvorí náhodná zložka 41 % účinku natrénovaného klasifikátora (6,9 zo 16,9 p. b.) a 63 % účinku klasifikátora bez trénovania. Pri dostatku miest je absolútny účinok taký malý, že podiel nemožno spoľahlivo odhadnúť.

## 7 Diskusia

**Prečo pomáha aj náhodné označenie.** Cieľ S-DABT neobsahuje deň začiatku. Model preto naplánuje požiadavku aj o niekoľko dní neskôr k vhodnejšiemu alebo rýchlejšiemu riešiteľovi, hoci iný riešiteľ má miesto voľné hneď. Pri časoch s dlhým chvostom sa tak u uprednostňovaných riešiteľov tvoria rady, kým ostatné miesta zostávajú voľné. Každé kritérium, ktoré núti časť požiadaviek začať skôr, tieto rady rozptýli. Preto pomáha náhodné označenie, zlepšujú sa aj ostatné požiadavky a druhé kritérium nad všetkými požiadavkami zníži podiel po termíne pri 47 miestach z 57 % približne na 20 %. Je to v súlade s tým, že S-DABT mal viac hlásení po termíne než DABT (Jahanshahi a Cevik, 2022, odd. 5.1).

**Hodnota ukazovateľa z textu.** Porovnanie s pôvodnou S-DABT nadhodnocuje prínos klasifikátora, lebo do neho započíta aj účinok samotného uprednostnenia. Pri klasifikátore bez trénovania je to väčšina účinku. Pre dizertačnú tému z toho vyplýva metodické pravidlo: hodnotu ukazovateľa odvodeného z textu treba merať voči zásahu rovnakého rozsahu bez informácie, nielen voči modelu bez zásahu. Hodnota navyše závisí od zaťaženia: rovnaký klasifikátor má v preťaženom systéme veľkú a pri dostatku miest zanedbateľnú hodnotu.

**Celočíselný program a jednoduché pravidlo.** Pri *E* = 0 dosiahne rovnaký výsledok pravidlo, ktoré označenú požiadavku pridelí na najskôr voľné miesto. Program s ε-obmedzením má zmysel vtedy, keď rozhodovateľ chce kompromis: hranica v dňoch na súrnu požiadavku má priamy význam a dáva plynulú krivku, kým relatívna hranica podľa tabuľky výplat sa správa ako lexikografické poradie.

**Citlivosť na rozdelenie časov.** Pri logaritmicko-normálnom rozdelení s jedným rozptylom, ktoré nereprodukuje priemer z dát, bola pôvodná S-DABT pri 47 miestach po termíne len pri 15 % požiadaviek a súrnosť z textu tam nemala významný účinok. Pri nižších počtoch miest (41 a 27) boli účinky podobné ako tu pri 47 a 62 miestach. Kvalitatívne závery sú teda rovnaké, no to, ktorý počet miest znamená preťaženie, závisí od chvosta rozdelenia časov. Preto je overenie simulácie na historickom prideľovaní nevyhnutné.

**Obmedzenia.** Model nemá závislosti medzi požiadavkami, ktoré S-DABT obsahuje. Pridelenie sa po zafixovaní nemení, hoci v praxi možno požiadavku presunúť. Súrna požiadavka sa rieši rovnako dlho ako bežná toho istého typu. Empirické rozdelenia dvojíc vychádzajú z malých vzoriek (od 5 pozorovaní). Matice zámen sú odhadnuté v trénovacom období; na roku 2025 (15 riešiteľov, len 14 súrnych požiadaviek) mali klasifikátory nižšiu ROC-AUC (0,65 a 0,73), takže účinok natrénovaného klasifikátora môže byť nadhodnotený. Aj skutočné štítky súrnosti môžu byť chybné (Herzig, Just a Zeller, 2013). Výsledky platia pre systém podobný 15 hlavným riešiteľom CPython.

**Ďalší výskum.** Súrnosť možno do modelu zaviesť aj ako pravdepodobnosť z klasifikátora namiesto ostrého štítku, začlenenie dňa začiatku do cieľa porovnať s rozptýlením záťaže a pridať termíny vydaní, ktoré S-DABT navrhuje ako budúcu prácu (odd. 8). V dizertačnej práci sa rovnaká otázka prenesie do modelov hromadnej obsluhy.

## 8 Záver

Práca rozšírila celočíselný model S-DABT o druhé kritérium, oneskorenie súrnych požiadaviek, pričom súrnosť určuje klasifikátor z textu. Kompromis medzi kritériami sa každý deň počíta metódou ε-obmedzení a dôsledky sa overujú simuláciou, ktorá reprodukuje historické časy vybavenia v projekte CPython.

**Prvá otázka.** Pri počte miest podľa S-DABT súrnosť z textu zníži podiel súrnych požiadaviek po termíne z 55,4 % o 10,9 p. b. (klasifikátor bez trénovania) a o 16,9 p. b. (natrénovaný klasifikátor), dokonalé štítky o 39,3 p. b. Ostatné požiadavky sa zlepšia o 5 – 8 p. b., cieľ S-DABT klesne najviac o 1,7 %. Časť účinku (6,9 p. b.) prinesie aj náhodné označenie, lebo cieľ S-DABT ignoruje deň začiatku.

**Druhá otázka.** Účinok rastie s nedostatkom miest; pri dvojnásobku miest je zanedbateľný. Natrénovaný klasifikátor zachová približne tretinu informačnej hodnoty dokonalých štítkov, klasifikátor bez trénovania najviac osminu.

## Literatúra

- ANVIK, J., HIEW, L., MURPHY, G. C. 2006. Who should fix this bug? In: *Proceedings of the 28th International Conference on Software Engineering (ICSE 2006)*. New York: ACM, s. 361–370. DOI 10.1145/1134285.1134336.
- EHRGOTT, M. 2005. *Multicriteria Optimization*. 2. vyd. Berlin: Springer. DOI 10.1007/3-540-27659-9.
- HAIMES, Y. Y., LASDON, L. S., WISMER, D. A. 1971. On a bicriterion formulation of the problems of integrated system identification and system optimization. *IEEE Transactions on Systems, Man, and Cybernetics*, SMC-1(3), 296–297. DOI 10.1109/TSMC.1971.4308298.
- HE, P., GAO, J., CHEN, W. 2023. DeBERTaV3: Improving DeBERTa using ELECTRA-style pre-training with gradient-disentangled embedding sharing. In: *International Conference on Learning Representations (ICLR 2023)*. arXiv:2111.09543.
- HERZIG, K., JUST, S., ZELLER, A. 2013. It's not a bug, it's a feature: How misclassification impacts bug prediction. In: *Proceedings of the 35th International Conference on Software Engineering (ICSE 2013)*. IEEE, s. 392–401. DOI 10.1109/ICSE.2013.6606585.
- HUANGFU, Q., HALL, J. A. J. 2018. Parallelizing the dual revised simplex method. *Mathematical Programming Computation*, 10(1), 119–142. DOI 10.1007/s12532-017-0130-5.
- JAHANSHAHI, H., CEVIK, M. 2022. S-DABT: Schedule and dependency-aware bug triage in open-source bug tracking systems. *Information and Software Technology*, 151, 107025. DOI 10.1016/j.infsof.2022.107025.
- JAHANSHAHI, H., CHHABRA, K., CEVIK, M., BAŞAR, A. 2021. DABT: A dependency-aware bug triaging method. In: *Evaluation and Assessment in Software Engineering (EASE 2021)*. ACM, s. 221–230. DOI 10.1145/3463274.3463342.
- KALLIS, R., DI SORBO, A., CANFORA, G., PANICHELLA, S. 2019. Ticket Tagger: Machine learning driven issue classification. In: *IEEE International Conference on Software Maintenance and Evolution (ICSME 2019)*. IEEE, s. 406–409. DOI 10.1109/ICSME.2019.00070.
- LAURER, M., VAN ATTEVELDT, W., CASAS, A., WELBERS, K. 2023. Building efficient universal classifiers with natural language inference. arXiv:2312.17543.
- LAW, A. M. 2015. *Simulation Modeling and Analysis*. 5. vyd. New York: McGraw-Hill.
- MAVROTAS, G. 2009. Effective implementation of the ε-constraint method in Multi-Objective Mathematical Programming problems. *Applied Mathematics and Computation*, 213(2), 455–465. DOI 10.1016/j.amc.2009.03.037.
- OPEN INDEX. 2026. open-github-issues \[súbor dát\]. Hugging Face. Časť python/cpython, stav k júnu 2026.
- PEDREGOSA, F. a kol. 2011. Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830.
- SMITH, J. E., WINKLER, R. L. 2006. The optimizer's curse: Skepticism and postdecision surprise in decision analysis. *Management Science*, 52(3), 311–322. DOI 10.1287/mnsc.1050.0451.
- VIRTANEN, P. a kol. 2020. SciPy 1.0: Fundamental algorithms for scientific computing in Python. *Nature Methods*, 17(3), 261–272. DOI 10.1038/s41592-019-0686-2.
- YIN, W., HAY, J., ROTH, D. 2019. Benchmarking zero-shot text classification: Datasets, evaluation and entailment approach. In: *Proceedings of EMNLP-IJCNLP 2019*. Association for Computational Linguistics, s. 3912–3921. DOI 10.18653/v1/D19-1404.

## Príloha: výpočet a súbory

| Skript | Obsah | Výstup |
| --- | --- | --- |
| `analysis_v8/calibrate8.py` | kalibrácia po očistení podľa S-DABT | `results/v8_calibration.json` |
| `analysis_v8/residuals8.py` | empirické rozdelenia dvojíc a rezíduá | `results/v8_cell_days.json`, `v8_log_residuals.csv` |
| `analysis_v8/daily_ip.py` | denný program a metóda ε-obmedzení; kontrola proti formulácii s miestami | – |
| `analysis_v8/sim8.py` | diskrétna simulácia (politiky ip, greedy, history) | – |
| `analysis_v8/main8.py` | hlavný experiment | `results/v8_main_runs.csv` |
| `analysis_v8/analyze_main8.py` | overenie, párové rozdiely, kompromisy, informačná zložka | `results/v8_main_*.csv`, `v8_main_output.txt` |
| `tools/make_figures_main8.py` | obrázky 1 a 2 | `results/figures/obr1_kompromis`, `obr2_miesta` |
| `analysis_v8/experiment8.py`, `analyze8.py`, `checks8.py`, `service_sens8.py` | logaritmicko-normálna verzia, relatívne λ, citlivosť | `results/v8_runs.csv`, `v8_checks*.csv`, `v8_service_sens_*` |
| `analysis_v6/step4_urgency_nlp.py`, `step6_urgency_trained.py` | klasifikátory súrnosti a ich matice zámen | `results/v6_urgency_*.csv` |

Python 3.9, NumPy 2.0, pandas 2.3, SciPy 1.13 (HiGHS), scikit-learn, transformers. Kontrolný súčet MD5 súboru dát: `7352961d5a907a83eab3e49396c4f13c`.
