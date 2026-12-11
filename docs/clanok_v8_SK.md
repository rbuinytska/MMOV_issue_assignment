# Súrnosť určená z textu v celočíselnom modeli prideľovania požiadaviek: dvojkriteriálne rozšírenie S-DABT

**Ekonomická univerzita v Bratislave, Fakulta hospodárskej informatiky**

Semestrálna práca z predmetu Modely a metódy operačného výskumu

Doktorandské štúdium, študijný program Data science v ekonómii

Autorka: Ing. Ruslana Buinytska

Bratislava 2026

## Abstrakt

Model S-DABT (Jahanshahi a Cevik, 2022) prideľuje hlásenia chýb riešiteľom celočíselným programom, ktorý určuje riešiteľa aj deň začiatku. Prioritu a závažnosť hlásení autori vylúčili ako subjektívne a poradie požiadaviek v modeli navrhli ako budúcu prácu. Práca na tieto obmedzenia nadväzuje: do denného programu S-DABT pridáva druhé kritérium, oneskorenie začiatku súrnych požiadaviek, pričom súrnosť určuje klasifikátor z textu. Kompromis medzi kritériami rieši každý deň metóda ε-obmedzení v riešiči HiGHS. Dôsledky overuje diskrétna udalostná simulácia projektu CPython (15 riešiteľov, 0,81 požiadavky za deň), ktorá pri historickom spôsobe prideľovania reprodukuje rozdelenie času vybavenia v trénovacích dátach a približne aj na nevidených dátach z roku 2025. Pri počte miest podľa pravidla S-DABT (47) je pri pôvodnej S-DABT po termíne 25,7 % súrnych požiadaviek. Súrnosť z textu tento podiel zníži o 3,4 p. b. (klasifikátor bez trénovania) a o 5,8 p. b. (natrénovaný klasifikátor), dokonalé štítky o 13,7 p. b. Ostatné požiadavky sa nezhoršia a cieľ S-DABT sa zmení najviac o 0,1 %. Náhodné označenie rovnakého podielu požiadaviek nemá významný účinok, takže účinok klasifikátorov pochádza z informácie v texte: natrénovaný klasifikátor zachová 38 % a klasifikátor bez trénovania 19 % informačnej hodnoty dokonalých štítkov. S nedostatkom miest účinok rastie. Ak plánovač odhaduje časy mediánmi namiesto priemerov ako v S-DABT, je systém pri 47 miestach preťažený a 41 – 63 % účinku klasifikátorov prinesie aj náhodné označenie. Hodnotu ukazovateľa z textu preto treba merať voči zásahu rovnakého rozsahu bez informácie.

**Kľúčové slová:** celočíselné programovanie, viackriteriálne programovanie, metóda ε-obmedzení, prideľovanie hlásení (bug triage), diskrétna udalostná simulácia, klasifikácia textu, textovo odvodené indikátory, hodnota informácie

## 1 Úvod

Softvérové projekty dostávajú denne nové požiadavky: hlásenia chýb, návrhy nových funkcií a pripomienky k dokumentácii. Z hľadiska operačného výskumu ide o dynamickú úlohu prideľovania zdrojov a rozvrhovania rôznorodých požiadaviek medzi paralelných riešiteľov s obmedzenou kapacitou a stochastickými časmi obsluhy s dlhým chvostom, príbuznú smerovaniu požiadaviek podľa zručností v systémoch obsluhy (Gans, Koole a Mandelbaum, 2003). Niektoré požiadavky sú pritom súrne: hlásia pád programu, bezpečnostnú chybu alebo problém, ktorý blokuje vydanie novej verzie. Keď sú kapacity riešiteľov obmedzené, každodenné rozhodnutie o tom, kto a kedy požiadavku začne, bezprostredne ovplyvňuje podiel súrnych požiadaviek vyriešených po termíne.

Východiskový model S-DABT (Jahanshahi a Cevik, 2022) rieši prideľovanie ako denný 0-1 celočíselný program s kĺzavým horizontom *L*: každý deň určí, ktoré čakajúce požiadavky dostane ktorý riešiteľ, na ktoré miesto a v ktorý deň ich začne. Hoci tento prístup skracuje priemerný čas opravy v porovnaní s metódami bez rozvrhu, v jeho formulácii zostávajú dve štrukturálne obmedzenia, na ktoré upozorňujú aj samotní autori. Po prvé, cieľ S-DABT spája vhodnosť riešiteľa a očakávanú rýchlosť, no nepenalizuje neskorší deň začiatku v rámci horizontu *L*, čo viedlo k väčšiemu počtu hlásení po termíne než pri modeli DABT (odd. 5.1). Po druhé, prioritu a závažnosť hlásení autori zámerne vylúčili ako subjektívne a nespoľahlivé ľudské hodnotenia (odd. 4.1 a 6.2), zatiaľ čo priame zahrnutie poradia požiadaviek do modelu (odd. 8) a posúdenie iných klasifikátorov textu (odd. 6.3) navrhli ako budúcu prácu.

Súrnosť však nemusí pochádzať od človeka, ale možno ju určiť automaticky pri príchode z textu požiadavky klasifikátorom. Takýto ukazovateľ odstraňuje ľudskú subjektivitu, ale vnáša chybu klasifikácie: falošne pozitívne označenia zbytočne posúvajú bežné požiadavky a falošne negatívne nechávajú skutočne súrne požiadavky čakať. V modeloch operačného výskumu pritom vloženie zašumeného odhadu či indikátora do optimalizačného modelu automaticky nezaručuje lepšie rozhodnutie (porov. Smith a Winkler, 2006) a samotné klasifikačné metriky neukazujú, ako sa chyby klasifikátora prejavia pri obmedzenej kapacite miest a náhodných časoch obsluhy.

**Cieľom práce** je navrhnúť dvojkriteriálne rozšírenie denného celočíselného optimalizačného modelu S-DABT o minimalizáciu oneskorenia začiatku súrnych požiadaviek identifikovaných z textu a pomocou kalibrovanej diskrétnej udalostnej simulácie kvantifikovať operačnú hodnotu tohto nepresného textového indikátora v závislosti od presnosti klasifikátora a nedostatku kapacít riešiteľov. Práca si kladie dve výskumné otázky:

1. O koľko zníži súrnosť určená z textu, zapracovaná do celočíselného programu S-DABT, oneskorenie súrnych požiadaviek a koľko za to zaplatia ostatné?
2. Ako tento účinok závisí od presnosti klasifikátora a od nedostatku miest riešiteľov?

Metodicky práca spája nástroje matematického programovania z predmetu *Modely a metódy operačného výskumu* so zameraním dizertačnej práce autorky (*Hybridné simulačné modelovanie stochastických procesov v oblasti operačného výskumu s využitím textovo odvodených indikátorov*). Navrhovaný hybridný postup vedie od neštruktúrovaného textu požiadavky cez klasifikátory typu a súrnosti do denného dvojkriteriálneho celočíselného programu riešeného metódou ε-obmedzení v riešiči HiGHS, pričom prevádzkové dôsledky pri známom skutočnom čase riešenia overuje diskrétna udalostná simulácia so spoločnými náhodnými číslami. Účinok súrnosti z textu porovnávame nielen s pôvodnou S-DABT, ale aj s náhodným označením rovnakého podielu požiadaviek (7,5 %) a s jednoduchou konštruktívnou heuristikou, čím oddeľujeme hodnotu informácie z textu od samotného zásahu do poradia. Simuláciu kalibrujeme na rokoch 2022 – 2024 a overujeme aj na nevidených dátach z roku 2025.

## 2 Prehľad literatúry

**Strojové učenie a predikcia priority pri triedení požiadaviek.** V softvérovom inžinierstve sa úloha nazýva *bug triage*. Anvik, Hiew a Murphy (2006) odporúčali vhodných vývojárov podľa histórie metódami strojového učenia. Kallis a kol. (2019) automaticky zaraďovali požiadavky na GitHube medzi chyby, vylepšenia a otázky. Herzig, Just a Zeller (2013) ukázali, že ani štítky pridelené ľuďmi nie sú spoľahlivé. Na automatickú predikciu priority hlásení chýb z textu a viacerých sprievodných faktorov sa zameriava práca Tiana, Loa, Xiu a Suna (2015). Tieto prístupy však hodnotia modely len predikčnými metrikami bez zohľadnenia kapacity riešiteľov, časového rozvrhu alebo tvorby radu čakajúcich požiadaviek.

**Matematické programovanie a prideľovanie riešiteľov.** Z pohľadu operačného výskumu zodpovedá triedenie požiadaviek dynamickému smerovaniu podľa zručností (*skill-based routing*; Gans, Koole a Mandelbaum, 2003) a diskrétnemu rozvrhovaniu v 0-1 celočíselnom lineárnom programovaní (Wolsey, 2020). Karim a kol. (2016) formulovali prideľovanie vývojárov k chybám ako dvojkriteriálnu úlohu (čas dokončenia a náklady), riešili ju však evolučnými metaheuristikami (GA a NSGA-II) pre statickú dávku hlásení, pričom dynamické príchody ponechali ako budúcu prácu a textovú súrnosť nezahrnuli. Presné celočíselné modely s kapacitami a kĺzavým horizontom priniesli DABT (Jahanshahi a kol., 2021) a S-DABT (Jahanshahi a Cevik, 2022), ktorý doplnil súbežné miesta riešiteľov a deň začiatku. S-DABT mal na štyroch projektoch najkratší priemerný čas opravy spomedzi porovnávaných metód, ale viac hlásení po termíne než DABT (odd. 5.1), pričom riešil jediný vážený cieľ bez explicitného oneskorenia začiatku a vylúčil prioritu.

**Viackriteriálna optimalizácia a porovnávanie metód.** Pri viacerých konfliktných cieľoch hľadáme riešenia efektívne v Paretovom zmysle (Ehrgott, 2005). Na diskrétnej prípustnej množine celočíselného programu je obraz riešení nekonvexný, takže vážený súčet kritérií nedokáže nájsť všetky nepodporované efektívne riešenia (Ehrgott, 2005). Metóda ε-obmedzení (Haimes, Lasdon a Wismer, 1971) optimalizuje jeden cieľ a ostatné drží pod zvolenou hranicou, čím zachytí aj takéto body. Mavrotas (2009) odporúča hranice odvodiť z lexikografickej tabuľky výplat, aby sa vylúčili slabo efektívne riešenia. Pri výpočtovom porovnávaní optimalizačných postupov Beiranvand, Hare a Lucet (2017) zdôrazňujú porovnanie na rovnakých inštanciách, zaradenie jednoduchej referenčnej metódy a ablačné oddelenie príspevku jednotlivých zložiek.

**Klasifikácia textu a hybridné prepojenie optimalizácie so simuláciou.** Yin, Hay a Roth (2019) chápu klasifikáciu bez trénovacích príkladov ako úlohu logického vyplývania v prirodzenom jazyku. Laurer a kol. (2023) na tomto princípe natrénovali univerzálne klasifikátory na architektúre DeBERTaV3 (He, Gao a Chen, 2023), kým natrénovaný klasifikátor v tejto práci tvorí logistická regresia nad príznakmi TF-IDF (Pedregosa a kol., 2011). Hybridné spájanie optimalizácie smerovania s overením v diskrétnej udalostnej simulácii ukazujú Wallace a Whitt (2005). Vplyv nepresných vstupných odhadov na optimalizačný plán opisuje prekliatie optimalizátora (Smith a Winkler, 2006) a dôveryhodnosť simulačných záverov vyžaduje validáciu na historických aj nevidených dátach (Sargent, 2010) a párové porovnanie so spoločnými náhodnými číslami (Law, 2015).

**Výskumná medzera a prínos práce.** Prehľad literatúry odhaľuje trojitú medzeru na rozhraní operačného výskumu a spracovania textu. Po prvé, presné denné celočíselné modely prideľovania požiadaviek (S-DABT) neobsahujú explicitné kritérium oneskorenia začiatku súrnych požiadaviek ani presnú dvojkriteriálnu analýzu metódou ε-obmedzení, zatiaľ čo existujúce viackriteriálne štúdie riešia statické inštancie metaheuristikami. Po druhé, práce zamerané na klasifikáciu priority z textu končia pri predikčných metrikách a nemerajú operačnú hodnotu nedokonalého textového ukazovateľa po zohľadnení kapacitných obmedzení ani ju neoddeľujú od mechanického uprednostnenia rovnakej časti požiadaviek. Po tretie, prehrávanie historických dát v S-DABT nedokáže určiť skutočný čas opravy pri inom než historickom riešiteľovi. Práca túto medzeru uzatvára presným dvojkriteriálnym rozšírením S-DABT, jeho vyhodnotením v kalibrovanej diskrétnej udalostnej simulácii projektu CPython a ablačným meraním hodnoty informácie textových klasifikátorov.

## 3 Východisková práca a odklon od nej

Tabuľka 1 zhŕňa, čo preberáme z S-DABT a v čom sa líšime.

*Tabuľka 1: S-DABT a táto práca*

| S-DABT | Táto práca |
| --- | --- |
| denný celočíselný program: riešiteľ, miesto a deň začiatku; horizont *L* = Q3 času opravy (odd. 4.4) | rovnaký program s horizontom *L* |
| jedno kritérium: α · vhodnosť + (1 − α) · rýchlosť, α = 0,5 (odd. 5.1) | to isté kritérium a druhé: oneskorenie súrnych požiadaviek |
| čas opravy: priemer riešiteľa v kategórii, chýbajúce hodnoty kolaboratívnym filtrovaním (odd. 4.1) | priemer dvojice riešiteľ – typ, zmrštený k priemeru typu; mediány ako analýza citlivosti |
| priorita a závažnosť vylúčené (odd. 4.1, 6.2) | súrnosť z textu dvoma klasifikátormi, náhodné označenie ako dolná a dokonalé štítky ako horná hranica |
| poradie podľa dôležitosti až po riešení (odd. 8) | poradie súrnych priamo v programe |
| závislosti medzi hláseniami (odd. 4.4) | bez závislostí – dáta GitHub CPython väzby blokovania neobsahujú |
| prehrávanie histórie štyroch projektov Bugzilla, riešič Gurobi | diskrétna simulácia kalibrovaná na CPython, riešič HiGHS |

Postup preberáme z S-DABT (odd. 4.5): program sa rieši raz denne pre nové a doteraz nepridelené požiadavky, pridelenie sa zafixuje a rozvrh riešiteľov sa aktualizuje podľa odhadovaných časov. Preberáme aj očistenie dát (odd. 4.6): vylučujú sa požiadavky s časom riešenia nad Q3 + 1,5 · IQR.

## 4 Model

### 4.1 Denný program

V deň τ označme *Q* čakajúce nepridelené požiadavky, *S* ⊆ *Q* požiadavky, ktoré klasifikátor označil ako súrne, *D* riešiteľov a *t* ∈ {0, …, *L* − 1} deň začiatku od dnes. Parametre:

- *c*<sub>qd</sub> = ⌈ĉ<sub>d,k(q)</sub>⌉ – odhadovaný (priemerný) čas riešenia požiadavky *q* riešiteľom *d* v dňoch, kde *k*(*q*) je typ predpovedaný z textu;
- *a*<sub>dt</sub> – počet miest riešiteľa *d*, ktoré sú podľa odhadov voľné v deň *t*;
- *v*<sub>qd</sub> = α · *s*<sub>qd</sub> / max<sub>d′</sub> *s*<sub>qd′</sub> + (1 − α) · min<sub>d′</sub> *c*<sub>qd′</sub> / *c*<sub>qd</sub> – hodnota priradenia podľa S-DABT, kde *s*<sub>qd</sub> je historický podiel riešiteľa na danom type a α = 0,5.

Premenná *x*<sub>qdt</sub> ∈ {0, 1} vyjadruje, že požiadavka *q* začne u riešiteľa *d* v deň *t*. Definujeme ju len pre *t* + *c*<sub>qd</sub> ≤ *L*, teda riešenie sa musí skončiť v horizonte. Kritériá sú:

*f*<sub>1</sub>(*x*) = Σ<sub>q,d,t</sub> *v*<sub>qd</sub> *x*<sub>qdt</sub> → max,

*f*<sub>2</sub>(*x*) = Σ<sub>q∈S</sub> [Σ<sub>d,t</sub> *t* · *x*<sub>qdt</sub> + *L* · (1 − Σ<sub>d,t</sub> *x*<sub>qdt</sub>)] → min.

Prvé kritérium je cieľ S-DABT. Druhé je súčet oneskorení začiatku súrnych požiadaviek; nepridelená súrna požiadavka sa počíta ako *L* dní. Obmedzenia:

Σ<sub>d,t</sub> *x*<sub>qdt</sub> ≤ 1 pre každé *q* ∈ *Q*,

Σ<sub>q</sub> Σ<sub>t′: t′ ≤ t ≤ t′+c<sub>qd</sub>−1</sub> *x*<sub>qdt′</sub> ≤ *a*<sub>dt</sub> pre každé *d* ∈ *D*, *t* < *L*.

Prvé obmedzenie pridelí požiadavku najviac raz. Druhé zaručí, že riešiteľ v žiadnom dni nerieši viac požiadaviek, než má voľných miest. S-DABT má premenné pre každé miesto zvlášť. Keďže miesta jedného riešiteľa sú rovnocenné a ich voľná kapacita s časom neklesá, agregácia na súhrnnú voľnú kapacitu *a*<sub>dt</sub> odstraňuje symetriu identických miest v celočíselnom programe (Wolsey, 2020) a každý plán, ktorý spĺňa súhrnné obmedzenie, sa dá rozdeliť do konkrétnych miest. Na 60 náhodných úlohách mali obe formulácie rovnaké optimálne hodnoty (najväčší rozdiel 9 · 10⁻¹⁶).

### 4.2 Metóda ε-obmedzení

Každý deň s aspoň jednou súrnou požiadavkou najprv zostavíme tabuľku výplat lexikograficky (Mavrotas, 2009): *f*<sub>1</sub>* = max *f*<sub>1</sub> a pri ňom najmenšie *f*<sub>2</sub><sup>max</sup>; *f*<sub>2</sub>* = min *f*<sub>2</sub>. Potom riešime

max *f*<sub>1</sub>(*x*) − δ Σ *t* · *x*<sub>qdt</sub> pri *f*<sub>2</sub>(*x*) ≤ min(*f*<sub>2</sub><sup>max</sup>; *f*<sub>2</sub>* + *E* · |*S*|).

Parameter *E* udáva, o koľko dní na jednu súrnu požiadavku smú súrne požiadavky spolu začať neskôr než pri najskoršom možnom začiatku. Voľba *E* = 0 vynúti *f*<sub>2</sub>(*x*) = *f*<sub>2</sub>* (najvyššiu prednosť súrnych), zvyšovanie *E* uvoľňuje hranicu až po *f*<sub>2</sub><sup>max</sup> a vynechanie obmedzenia na *f*<sub>2</sub> (*E* = ∞) vracia pôvodný cieľ S-DABT. Malé δ = 10⁻⁵ pri rovnakej hodnote *f*<sub>1</sub> uprednostní skorší začiatok, lebo cieľ S-DABT deň začiatku neobsahuje.

Zvyčajná relatívna hranica *f*<sub>2</sub>* + λ (*f*<sub>2</sub><sup>max</sup> − *f*<sub>2</sub>*) tu kompromisy nerozlišuje. Súrnych požiadaviek je denne málo, *f*<sub>2</sub> je celé číslo a jeho denný rozsah býva 1 – 2 dni, takže každé λ < 1 vynúti najlepšiu možnosť pre súrne. V simulácii dávali λ ∈ {0; 0,25; 0,5; 0,75; 0,9; 0,95; 0,99; 0,999} prakticky rovnaký výsledok a celý prechod nastal až pri λ = 1. Preto hranicu udávame v dňoch.

Programy rieši HiGHS (Huangfu a Hall, 2018) cez rozhranie SciPy (Virtanen a kol., 2020) s relatívnou toleranciou optimality 10⁻⁹ a s limitom 60 s na jednu úlohu ako poistkou; v experimentoch sa limit neuplatnil.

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
| odhady plánovača | priemery zo simulovanej histórie s počtami ako v dátach, zmrštené k priemeru typu (váha 10 pozorovaní) | priemer ako v S-DABT (odd. 4.1); zmrštenie pre prekliatie optimalizátora (Smith a Winkler, 2006) |

**Overenie simulácie.** V súlade so zásadami validácie simulačných modelov (Sargent, 2010) najprv overujeme reprodukciu trénovacieho obdobia. Politika, ktorá vyberá riešiteľa náhodne v pomere k historickým počtom daného typu a požiadavku zaradí na jeho najskôr voľné miesto, napodobňuje historické prideľovanie. Pri 47 miestach dáva priemerný čas vybavenia 14,4 dňa (v dátach 14,1), medián 5,2 dňa (4,2), 90. percentil 43,4 dňa (42,8) a 26,2 % požiadaviek po termíne (24,5 %). Pôvodne sme skutočný čas generovali z logaritmicko-normálneho rozdelenia s jedným rozptylom pre všetky dvojice. To reprodukovalo mediány, no priemer len 11,3 dňa a 19,5 % po termíne, lebo rozptyl sa medzi dvojicami výrazne líši. Preto používame empirické rozdelenia dvojíc.

**Overenie na roku 2025.** Ako nezávislé overenie mimo vzorky (Sargent, 2010) testujeme model na roku 2025, pričom všetky parametre pochádzajú z rokov 2022 – 2024. V roku 2025 vyriešili tí istí riešitelia po očistení 178 požiadaviek a príchody boli pomalšie (0,488 za deň, 0,6-násobok trénovacieho obdobia). Historická politika pri tomto toku dáva priemerný čas vybavenia 13,9 dňa, medián 4,9 dňa, 90. percentil 42,1 dňa a 25,1 % požiadaviek po termíne. V dátach 2025 je to 17,1 dňa [13,7; 20,5], 5,0 dňa [3,8; 7,6], 57,5 dňa [42,4; 69,3] a 30,3 % [23,6; 37,1] (95 % intervaly bootstrap). Priemer, medián aj podiel po termíne ležia v intervaloch, 90. percentil tesne pod dolnou hranicou. Model teda mierne podhodnocuje dlhé časy roku 2025, keď sa požiadavky riešili dlhšie pri menšom toku.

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

Diskrétna udalostná simulácia postupuje po dňoch. Požiadavky prichádzajú, plánovač vyrieši denný program pre nové a nepridelené požiadavky a každé pridelenie zafixuje: požiadavka sa zaradí do radu čakajúcich na zvolenom mieste riešiteľa. Keď sa miesto uvoľní, riešiteľ hneď začne ďalšiu požiadavku z radu. Skutočný čas riešenia plánovač nepozná; požiadavka, ktorá trvá dlhšie, než sa odhadlo, sa podľa neho skončí na druhý deň. Požiadavka je po termíne, ak od príchodu po vyriešenie uplynie viac než *L* = 18 dní. Požiadavka, ktorej odhadovaný čas presahuje horizont u všetkých riešiteľov, nemá v programe premennú a čakala by donekonečna; pridelí sa preto riešiteľovi s najkratším odhadom na jeho najskôr voľné miesto. Stalo sa to v jednej z 90 simulovaných histórií plánovača (73 miest, približne 11 % požiadaviek behu); bez tejto replikácie sa výsledky pri 73 miestach líšia najviac o 0,3 p. b.

Každý beh má 180 dní zahrievania a 730 dní príchodov. Replikácie používajú spoločné náhodné čísla (Law, 2015): pri rovnakej násade majú všetky politiky rovnaké požiadavky, rovnaké skutočné štítky a rovnaké skutočné časy riešenia. Rozdiely politík preto meriame párovo.

### 5.4 Plán experimentu

Faktory sú počet miest {73; 47; 27}, zdroj súrnosti {žiadny, teda pôvodná S-DABT; náhodné označenie; klasifikátor bez trénovania; natrénovaný klasifikátor; dokonalé štítky} a parameter *E* ∈ {0; 0,5; 1; 2; 4; 8; ∞}. Počet 47 zodpovedá pravidlu S-DABT; 73 a 27 miest vznikne, keď počet miest každého riešiteľa vynásobíme číslom 1,5, resp. 0,65 a zaokrúhlime (najmenej jedno miesto). Pri pôvodnej S-DABT je pri nich po termíne 21,5 %, 28,6 % a 34,5 % požiadaviek. Pridávame tri porovnania: jednoduché pravidlo, ktoré označené požiadavky pridelí na miesto s najskorším plánovaným začiatkom a ostatné pridelí pôvodná S-DABT; druhé kritérium nad všetkými požiadavkami (*S* = *Q*); historickú politiku z odd. 5.1. Každá kombinácia má 30 replikácií; celkovo ide o 3 úrovne miest × 32 variantov politík × 30 replikácií = 2 880 behov. V súlade s odporúčaniami pre porovnávanie optimalizačných metód (Beiranvand, Hare a Lucet, 2017) uvádzame priemerné párové rozdiely oproti pôvodnej S-DABT s 95 % intervalom spoľahlivosti, pričom ablačné a konštruktívne porovnanie oddeľuje vplyv optimalizácie a informácie. Analýzy citlivosti menia odhady plánovača (mediány), rozdelenie časov (logaritmicko-normálne) a presnosť klasifikátora.

## 6 Výsledky

### 6.1 Pôvodná S-DABT podľa počtu miest

Pri 73 a 27 miestach je pôvodná S-DABT lepšia než historická politika (po termíne 21,5 % oproti 24,7 % a 34,5 % oproti 38,6 %). Pri 47 miestach sú si blízke (28,6 % a 26,2 %), no súrne požiadavky sú pri S-DABT po termíne v 25,7 % prípadov a pri historickej politike v 20,0 %. Miesta sú pri 47 miestach vyťažené len na 17 %, a predsa požiadavka pri S-DABT čaká na začiatok priemerne 6,2 dňa oproti 1,2 dňa pri historickej politike. Cieľ S-DABT totiž neobsahuje deň začiatku, takže model naplánuje požiadavku aj o niekoľko dní neskôr k riešiteľovi s vyššou hodnotou priradenia.

### 6.2 Účinok súrnosti a jeho cena

*Tabuľka 4: Rozdiel oproti pôvodnej S-DABT pri E = 0 (priemer ± polovica 95 % intervalu spoľahlivosti)*

| Miesta | Súrnosť | Súrne po termíne (p. b.) | Čakanie súrnych (dni) | Ostatné po termíne (p. b.) | Cieľ S-DABT (%) |
| --- | --- | --- | --- | --- | --- |
| 47 | náhodné označenie | −1,0 ± 1,9 | −0,9 ± 1,1 | −0,6 ± 0,5 | 0,0 |
| 47 | bez trénovania | −3,4 ± 1,8 | −1,6 ± 1,0 | −0,4 ± 0,5 | 0,0 |
| 47 | natrénovaný | −5,8 ± 1,7 | −2,5 ± 0,9 | −0,1 ± 0,6 | −0,1 |
| 47 | dokonalé štítky | −13,7 ± 2,1 | −6,5 ± 1,2 | +0,1 ± 0,5 | −0,1 |
| 27 | náhodné označenie | −0,3 ± 2,7 | −0,6 ± 1,0 | −0,4 ± 0,7 | +0,1 |
| 27 | bez trénovania | −2,7 ± 2,6 | −2,1 ± 1,1 | −0,9 ± 0,7 | 0,0 |
| 27 | natrénovaný | −7,0 ± 3,3 | −3,9 ± 1,3 | 0,0 ± 0,7 | +0,1 |
| 27 | dokonalé štítky | −18,2 ± 2,8 | −9,9 ± 1,3 | +0,2 ± 0,8 | 0,0 |

Pri pôvodnej S-DABT je po termíne 20,2 %, 25,7 % a 31,0 % súrnych požiadaviek (73, 47 a 27 miest) a súrne požiadavky čakajú na začiatok priemerne 1,5; 6,5 a 9,9 dňa. Pri 47 miestach znížia dokonalé štítky podiel súrnych po termíne na 11,9 %, natrénovaný klasifikátor na 19,8 % a klasifikátor bez trénovania na 22,2 %; pri 27 miestach na 12,8 %, 24,0 % a 28,3 %. Pri 73 miestach je účinok malý: dokonalé štítky −3,2 ± 1,5 p. b., natrénovaný klasifikátor −1,4 ± 1,1 p. b. Ostatné požiadavky sa nezmenia (rozdiely do 1 p. b.) a cieľ S-DABT sa zmení najviac o 0,1 %. Súrne požiadavky totiž dostanú miesta, ktoré by pôvodná S-DABT v najbližších dňoch nechala voľné.

Pri dokonalých štítkoch je podiel súrnych po termíne pri 73 miestach vyšší (17,0 %) než pri 47 miestach. Súrne požiadavky tam takmer nečakajú (0,07 dňa), no viac miest dovolí S-DABT prideliť viac požiadaviek riešiteľom s vyššou hodnotou priradenia, ktorých skutočné časy sú dlhšie (priemerný čas riešenia 10,2 oproti 9,6 dňa).

Jednoduché pravidlo s najskorším začiatkom pre označené požiadavky dáva pri *E* = 0 rovnaké výsledky ako program s ε-obmedzením: rozdiely sú do 1,4 p. b. pri súrnych a do 0,7 p. b. pri ostatných požiadavkách. Pri najvyššej prednosti súrnych teda celočíselný program nič nepridáva.

![Obr. 1](../results/figures/obr1_kompromis.png)

*Obr. 1: Podiel súrnych požiadaviek po termíne podľa hranice E pri 47 a 27 miestach. Bez hranice je to pôvodná S-DABT (krížik). Cieľ S-DABT sa medzi bodmi líši menej než o 0,5 %.*

Pri 47 miestach a dokonalých štítkoch rastie podiel súrnych po termíne s uvoľňovaním hranice z 11,9 % (*E* = 0) cez 15,8 % (*E* = 2) a 20,6 % (*E* = 8) na 25,7 % bez obmedzenia (obr. 1). Cieľ S-DABT sa pritom pohybuje medzi 0,7329 a 0,7340 na požiadavku, teda v rozsahu náhodného kolísania. Kompromis medzi kritériami tu prakticky neexistuje a najlepšou voľbou je *E* = 0. Pri klasifikátoroch je krivka plochšia.

Ak druhé kritérium zahŕňa všetky požiadavky, pri 47 miestach klesne podiel po termíne pri súrnych o 13,0 ± 1,9 p. b. a pri ostatných o 11,4 ± 1,1 p. b., no cieľ S-DABT klesne o 2,8 % (obr. 2). Pri 27 miestach je to −17,5 a −16,7 p. b. za 4,4 %, pri 73 miestach −3,6 a −3,1 p. b. za 1,0 %.

### 6.3 Presnosť klasifikátora a nedostatok miest

Účinok súrnosti z textu má dve zložky: samotné uprednostnenie časti požiadaviek, ktoré prinesie aj náhodné označenie, a informáciu o tom, ktoré požiadavky sú naozaj súrne. Tabuľka 5 uvádza informačnú zložku a jej podiel na informačnej zložke dokonalých štítkov.

*Tabuľka 5: Informačná zložka účinku pri E = 0: zníženie podielu súrnych po termíne oproti náhodnému označeniu (p. b.) a podiel z rovnakej zložky dokonalých štítkov (95 % interval bootstrap)*

| Miesta | Dokonalé štítky | Natrénovaný | Bez trénovania |
| --- | --- | --- | --- |
| 73 | −3,2 | −1,4 ± 0,9; 45 % [27; 64] | −0,6 ± 0,5; 17 % [6; 33] |
| 47 | −12,7 | −4,8 ± 1,9; 38 % [25; 48] | −2,4 ± 1,6; 19 % [7; 30] |
| 27 | −17,9 | −6,7 ± 2,9; 37 % [25; 48] | −2,4 ± 2,3; 13 % [1; 23] |

![Obr. 2](../results/figures/obr2_miesta.png)

*Obr. 2: Podiel súrnych (vľavo) a ostatných (vpravo) požiadaviek po termíne podľa počtu miest pri pôvodnej S-DABT a pri E = 0. Pri súrnych sa čiara dokonalých štítkov takmer prekrýva s druhým kritériom nad všetkými požiadavkami, pri ostatných sa prekrývajú všetky čiary okrem druhého kritéria nad všetkými požiadavkami.*

Náhodné označenie samo nemá významný účinok (+0,0 ± 1,0; −1,0 ± 1,9 a −0,3 ± 2,7 p. b. pri 73, 47 a 27 miestach), takže takmer celý účinok klasifikátorov pochádza z informácie v texte. Natrénovaný klasifikátor zachová 37 – 45 % informačnej hodnoty dokonalých štítkov, klasifikátor bez trénovania 13 – 19 %. Absolútny účinok rastie s nedostatkom miest, podiel informácie sa s počtom miest výrazne nemení.

Účinok iného klasifikátora možno odhadnúť z jeho matice zámen. Pri 7,5 % označených požiadaviek a *E* = 0 rastie zníženie podielu súrnych po termíne s P(označená súrna | súrna) približne lineárne: pri 47 miestach −1,7; −3,3; −7,0 a −9,1 p. b. pre hodnoty 0,1; 0,25; 0,5 a 0,75, pri 27 miestach −0,7; −3,8; −7,9 a −13,3 p. b. Ostatné požiadavky sa pri žiadnej hodnote nezmenia o viac než 1 p. b.

## 7 Diskusia

**Prečo súrnosť takmer nič nestojí.** Cieľ S-DABT neobsahuje deň začiatku. Pri 47 miestach preto požiadavka pri S-DABT čaká na začiatok priemerne 6,2 dňa, hoci miesta sú vyťažené len na 17 %. Druhé kritérium nájde súrnej požiadavke skoršie voľné miesto u riešiteľa s takmer rovnakou hodnotou priradenia. Podiel súrnych po termíne tak klesne bez straty na cieli S-DABT a bez zhoršenia ostatných. Rovnaký mechanizmus vysvetľuje, prečo druhé kritérium nad všetkými požiadavkami zníži podiel po termíne pri 47 miestach z 28,6 % na 17,1 % za 2,8 % cieľa. Je to v súlade s tým, že S-DABT mal viac hlásení po termíne než DABT (Jahanshahi a Cevik, 2022, odd. 5.1).

**Na odhade plánovača záleží.** S-DABT odhaduje čas opravy priemerom (odd. 4.1). Ak plánovač použije mediány, ktoré pri časoch s dlhým chvostom podhodnocujú priemer, plánuje k uprednostňovaným riešiteľom príliš veľa požiadaviek. Pri 47 miestach je potom po termíne 57,0 % požiadaviek (pri priemeroch 28,6 %) a požiadavky čakajú na začiatok priemerne 28,8 dňa. Náhodné označenie vtedy zníži podiel súrnych po termíne o 6,9 p. b., klasifikátor bez trénovania o 10,9 p. b., natrénovaný o 16,9 p. b. a dokonalé štítky o 39,3 p. b. Objaví sa aj kompromis: pri dokonalých štítkoch zachová hranica *E* = 2 81 % zníženia dosiahnutého pri *E* = 0 za 70 % jeho ceny (1,7 % cieľa). Informačný podiel je 13 % pri klasifikátore bez trénovania a 31 % pri natrénovanom, teda podobný ako pri priemeroch.

**Hodnota ukazovateľa z textu.** Pri mediánoch by porovnanie s pôvodnou S-DABT pripísalo klasifikátoru aj účinok samotného uprednostnenia: 41 % účinku natrénovaného klasifikátora a 63 % účinku klasifikátora bez trénovania. Pri priemeroch je táto zložka nevýznamná. Veľkosť zložky samotného uprednostnenia teda závisí od detailov modelu, ktoré s textom nesúvisia. Pre hybridné simulačné modely s textovo odvodenými indikátormi (tému dizertačnej práce autorky) z toho vyplýva metodické pravidlo: hodnotu ukazovateľa odvodeného z textu treba merať voči zásahu rovnakého rozsahu bez informácie, nielen voči modelu bez zásahu. Podiel informácie je stabilnejší než absolútny účinok, ktorý rastie s nedostatkom miest.

**Celočíselný program a jednoduché pravidlo.** Pri *E* = 0 dosiahne rovnaký výsledok konštruktívne pravidlo, ktoré označenú požiadavku pridelí na najskôr voľné miesto. Z hľadiska viackriteriálnej optimalizácie je však prínos formulácie s ε-obmedzeniami zreteľný: pri priemeroch dokáže odhaliť, že v dôsledku skrytej časovej rezervy v pôvodnom cieli S-DABT prakticky neexistuje kompromis medzi kritériami, kým pri mediánoch vygeneruje plynulú Paretovu krivku, pričom hranica v dňoch na súrnu požiadavku na rozdiel od relatívnej hranice podľa tabuľky výplat nezlyháva pri malom celočíselnom rozsahu *f*<sub>2</sub>.

**Citlivosť na rozdelenie časov.** Logaritmicko-normálne rozdelenie s jedným rozptylom reprodukuje mediány, no nie priemer z dát. Pri ňom je pôvodná S-DABT pri 47 miestach po termíne len pri 12,9 % požiadaviek a dokonalé štítky znížia podiel súrnych po termíne o 1,9 p. b. Pri 27 miestach sú účinky podobné ako v hlavnom experimente: dokonalé štítky −15,1, natrénovaný klasifikátor −6,9 a klasifikátor bez trénovania −4,0 p. b., náhodné označenie −3,1 p. b. Kvalitatívne závery sú teda rovnaké, no to, pri akom počte miest sa súrnosť oplatí, závisí od chvosta rozdelenia časov. Preto je overenie simulácie na historickom prideľovaní nevyhnutné.

**Obmedzenia.** Model nemá závislosti medzi požiadavkami, ktoré S-DABT obsahuje. Pridelenie sa po zafixovaní nemení, hoci v praxi možno požiadavku presunúť. Súrna požiadavka sa rieši rovnako dlho ako bežná toho istého typu. Empirické rozdelenia dvojíc vychádzajú z malých vzoriek (od 5 pozorovaní) a na roku 2025 model mierne podhodnocuje dlhé časy. Matice zámen sú odhadnuté v trénovacom období; na roku 2025 (len 14 súrnych požiadaviek) mali klasifikátory nižšiu ROC-AUC (0,65 a 0,73). Ak by natrénovaný klasifikátor zachytil len štvrtinu súrnych požiadaviek namiesto 39 %, jeho účinok pri 47 miestach by podľa odd. 6.3 klesol z 5,8 približne na 3,3 p. b. Aj skutočné štítky súrnosti môžu byť chybné (Herzig, Just a Zeller, 2013). Výsledky platia pre systém podobný 15 hlavným riešiteľom CPython.

**Ďalší výskum.** Súrnosť možno do modelu zaviesť aj ako pravdepodobnosť z klasifikátora namiesto ostrého štítku, začlenenie dňa začiatku do cieľa porovnať s rozptýlením záťaže a pridať termíny vydaní, ktoré S-DABT navrhuje ako budúcu prácu (odd. 8). V dizertačnej práci sa rovnaká otázka prenesie do modelov hromadnej obsluhy.

## 8 Záver

Práca naplnila svoj cieľ rozšírením celočíselného modelu S-DABT o druhé kritérium, oneskorenie začiatku súrnych požiadaviek, pričom súrnosť určuje klasifikátor z textu. Kompromis medzi kritériami sa každý deň počíta presnou metódou ε-obmedzení a dôsledky sa overujú diskrétnou udalostnou simuláciou, ktorá reprodukuje historické časy vybavenia v projekte CPython v trénovacom období a približne aj na nevidených dátach roku 2025. Prepojením dvojkriteriálneho celočíselného programovania s textovými klasifikátormi a simulačnou evaluáciou práca prepája metódy operačného výskumu s dizertačným výskumom hybridného modelovania.

**Prvá otázka.** Pri počte miest podľa S-DABT súrnosť z textu zníži podiel súrnych požiadaviek po termíne z 25,7 % o 3,4 p. b. (klasifikátor bez trénovania) a o 5,8 p. b. (natrénovaný klasifikátor), dokonalé štítky o 13,7 p. b. Ostatné požiadavky ani cieľ S-DABT sa významne nezmenia, lebo súrne požiadavky využijú miesta, ktoré by S-DABT nechala voľné.

**Druhá otázka.** Účinok rastie s nedostatkom miest a približne lineárne s podielom zachytených súrnych požiadaviek. Natrénovaný klasifikátor zachová 37 – 45 % informačnej hodnoty dokonalých štítkov, klasifikátor bez trénovania 13 – 19 %. Ak plánovač odhaduje časy mediánmi, veľkú časť účinku prinesie aj náhodné označenie, preto treba hodnotu ukazovateľa z textu merať voči zásahu rovnakého rozsahu bez informácie.

## Literatúra

- ANVIK, J., HIEW, L., MURPHY, G. C. 2006. Who should fix this bug? In: *Proceedings of the 28th International Conference on Software Engineering (ICSE 2006)*. New York: ACM, s. 361–370. DOI 10.1145/1134285.1134336.
- BEIRANVAND, V., HARE, W., LUCET, Y. 2017. Best practices for comparing optimization algorithms. *Optimization and Engineering*, 18(4), 815–848. DOI 10.1007/s11081-017-9366-1.
- EHRGOTT, M. 2005. *Multicriteria Optimization*. 2. vyd. Berlin: Springer. DOI 10.1007/3-540-27659-9.
- GANS, N., KOOLE, G., MANDELBAUM, A. 2003. Telephone call centers: Tutorial, review, and research prospects. *Manufacturing & Service Operations Management*, 5(2), 79–141. DOI 10.1287/msom.5.2.79.16071.
- HAIMES, Y. Y., LASDON, L. S., WISMER, D. A. 1971. On a bicriterion formulation of the problems of integrated system identification and system optimization. *IEEE Transactions on Systems, Man, and Cybernetics*, SMC-1(3), 296–297. DOI 10.1109/TSMC.1971.4308298.
- HE, P., GAO, J., CHEN, W. 2023. DeBERTaV3: Improving DeBERTa using ELECTRA-style pre-training with gradient-disentangled embedding sharing. In: *International Conference on Learning Representations (ICLR 2023)*. arXiv:2111.09543.
- HERZIG, K., JUST, S., ZELLER, A. 2013. It's not a bug, it's a feature: How misclassification impacts bug prediction. In: *Proceedings of the 35th International Conference on Software Engineering (ICSE 2013)*. IEEE, s. 392–401. DOI 10.1109/ICSE.2013.6606585.
- HUANGFU, Q., HALL, J. A. J. 2018. Parallelizing the dual revised simplex method. *Mathematical Programming Computation*, 10(1), 119–142. DOI 10.1007/s12532-017-0130-5.
- JAHANSHAHI, H., CEVIK, M. 2022. S-DABT: Schedule and dependency-aware bug triage in open-source bug tracking systems. *Information and Software Technology*, 151, 107025. DOI 10.1016/j.infsof.2022.107025.
- JAHANSHAHI, H., CHHABRA, K., CEVIK, M., BAŞAR, A. 2021. DABT: A dependency-aware bug triaging method. In: *Evaluation and Assessment in Software Engineering (EASE 2021)*. ACM, s. 221–230. DOI 10.1145/3463274.3463342.
- KALLIS, R., DI SORBO, A., CANFORA, G., PANICHELLA, S. 2019. Ticket Tagger: Machine learning driven issue classification. In: *IEEE International Conference on Software Maintenance and Evolution (ICSME 2019)*. IEEE, s. 406–409. DOI 10.1109/ICSME.2019.00070.
- KARIM, M. R., RUHE, G., RAHMAN, M. M., GAROUSI, V., ZIMMERMANN, T. 2016. An empirical investigation of single-objective and multiobjective evolutionary algorithms for developer's assignment to bugs. *Journal of Software: Evolution and Process*, 28(12), 1025–1060. DOI 10.1002/smr.1777.
- LAURER, M., VAN ATTEVELDT, W., CASAS, A., WELBERS, K. 2023. Building efficient universal classifiers with natural language inference. arXiv:2312.17543.
- LAW, A. M. 2015. *Simulation Modeling and Analysis*. 5. vyd. New York: McGraw-Hill.
- MAVROTAS, G. 2009. Effective implementation of the ε-constraint method in Multi-Objective Mathematical Programming problems. *Applied Mathematics and Computation*, 213(2), 455–465. DOI 10.1016/j.amc.2009.03.037.
- OPEN INDEX. 2026. open-github-issues \[súbor dát\]. Hugging Face. Časť python/cpython, stav k júnu 2026.
- PEDREGOSA, F. a kol. 2011. Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830.
- SARGENT, R. G. 2010. Verification and Validation of Simulation Models. In: *Proceedings of the 2010 Winter Simulation Conference*. IEEE, s. 166–183. DOI 10.1109/WSC.2010.5679166.
- SMITH, J. E., WINKLER, R. L. 2006. The optimizer's curse: Skepticism and postdecision surprise in decision analysis. *Management Science*, 52(3), 311–322. DOI 10.1287/mnsc.1050.0451.
- TIAN, Y., LO, D., XIA, X., SUN, C. 2015. Automated prediction of bug report priority using multi-factor analysis. *Empirical Software Engineering*, 20(5), 1354–1383. DOI 10.1007/s10664-014-9331-y.
- VIRTANEN, P. a kol. 2020. SciPy 1.0: Fundamental algorithms for scientific computing in Python. *Nature Methods*, 17(3), 261–272. DOI 10.1038/s41592-019-0686-2.
- WALLACE, R. B., WHITT, W. 2005. A staffing algorithm for call centers with skill-based routing. *Manufacturing & Service Operations Management*, 7(4), 276–294. DOI 10.1287/msom.1050.0086.
- WOLSEY, L. A. 2020. *Integer Programming*. 2. vyd. Hoboken: Wiley.
- YIN, W., HAY, J., ROTH, D. 2019. Benchmarking zero-shot text classification: Datasets, evaluation and entailment approach. In: *Proceedings of EMNLP-IJCNLP 2019*. Association for Computational Linguistics, s. 3912–3921. DOI 10.18653/v1/D19-1404.

## Príloha: výpočet a súbory

| Skript | Obsah | Výstup |
| --- | --- | --- |
| `analysis_v8/calibrate8.py` | kalibrácia po očistení podľa S-DABT | `results/v8_calibration.json` |
| `analysis_v8/residuals8.py` | empirické rozdelenia dvojíc a rezíduá | `results/v8_cell_days.json`, `v8_log_residuals.csv` |
| `analysis_v8/daily_ip.py` | denný program a metóda ε-obmedzení; kontrola proti formulácii s miestami | – |
| `analysis_v8/sim8.py` | diskrétna udalostná simulácia (politiky ip, greedy, history) | – |
| `analysis_v8/validate2025.py` | overenie na roku 2025 | `results/v8_validation_2025.csv`, `.txt` |
| `analysis_v8/main8.py 30 mean` | hlavný experiment (priemery ako v S-DABT) | `results/v8_main_runs.csv` |
| `analysis_v8/main8.py 30 median` | citlivosť na odhady plánovača (mediány) | `results/v8_main_median_runs.csv` |
| `analysis_v8/analyze_main8.py [median]` | overenie, párové rozdiely, kompromisy, informačná zložka | `results/v8_main[_median]_*.csv`, `_output.txt` |
| `analysis_v8/sens_final8.py` | citlivosť na presnosť klasifikátora | `results/v8_sens_final_runs.csv`, `_output.txt` |
| `analysis_v8/sens_lognormal8.py` | citlivosť na rozdelenie časov | `results/v8_sens_lognormal_runs.csv`, `_output.txt` |
| `tools/make_figures_main8.py` | obrázky 1 a 2 | `results/figures/obr1_kompromis`, `obr2_miesta` |
| `tools/build_docx_v8.py` | zostavenie dokumentu Word a PDF z Markdownu | `docs/clanok_v8_SK.docx`, `.pdf` |
| `analysis_v8/experiment8.py`, `analyze8.py`, `checks8.py`, `service_sens8.py` | predchádzajúce verzie: relatívne λ, logaritmicko-normálne rozdelenie s mediánmi | `results/v8_runs.csv`, `v8_checks*.csv`, `v8_service_sens_*` |
| `analysis_v6/step4_urgency_nlp.py`, `step6_urgency_trained.py` | klasifikátory súrnosti a ich matice zámen | `results/v6_urgency_*.csv` |

Python 3.9, NumPy 2.0, pandas 2.3, SciPy 1.13 (HiGHS), scikit-learn, transformers. Kontrolný súčet MD5 súboru dát: `7352961d5a907a83eab3e49396c4f13c`.
