# Optimálne prideľovanie požiadaviek riešiteľom podľa typu určeného z textu a ich kapacity s ohľadom na neistotu parametrov

Semestrálny projekt z predmetu Modely a metódy operačného výskumu · Nov 16, 2026 · @Ruslana

## Abstrakt

Práca skúma, či možno požiadavky (issues) v softvérovom projekte prideľovať riešiteľom tak, aby sa skrátil celkový čas ich vybavenia, a čo sa stane, keď vstupy modelu nie sú presné. Na dátach projektu CPython (2 025 vyriešených požiadaviek z obdobia od mája 2022, 15 najaktívnejších riešiteľov, tri typy požiadaviek) zostavujeme dopravnú úlohu lineárneho programovania. Deterministický model sľubuje úsporu 29,4 % času. Overenie na požiadavkách, ktoré model nevidel, však túto úsporu nepotvrdzuje: plán zostavený na jednej polovici dát dosahuje na druhej polovici typicky −47 %. Príčinou je veľký rozptyl časov vybavenia, malé počty pozorovaní a samovýber riešiteľov. Preto navrhujeme robustný model, ktorý presúva prácu len vtedy, keď sa výhoda udrží aj v najhoršom prípade vnútri intervalov neistoty. Pri úrovni opatrnosti 80 % a viac robustný model na všetkých dátach neodporúča žiadny presun a na nevidených dátach je jeho typický (mediánový) výsledok nulový; priemer −14,5 % sťahujú nadol zriedkavé zlé delenia, stále však výrazne menej než pri deterministickom modeli (−62,3 %). V simulovanom svete, kde úspora 29,4 % naozaj existuje, z nej pritom nájde 11,8 %. Typ požiadavky určujeme z textu klasifikáciou bez trénovania s presnosťou 80,1 % (základná úroveň 68,3 %). Chyby klasifikátora stoja deterministický model približne 40 – 45 % dosiahnuteľnej úspory a robustný model približne tretinu, najmä pre zámenu nových funkcií za chyby.

**Kľúčové slová:** dopravná úloha, priraďovací problém, lineárne programovanie, robustná optimalizácia, neistota parametrov, klasifikácia textu bez trénovania, GitHub issues

## 1 Úvod

Softvérové projekty dostávajú denne desiatky požiadaviek: hlásenia chýb, návrhy nových funkcií a pripomienky k dokumentácii. Každú požiadavku musí niekto prevziať a vyriešiť. Riešitelia sa líšia skúsenosťami, a preto sa ponúka otázka operačného výskumu: možno prácu rozdeliť tak, aby celkový čas vybavenia klesol?

Na prvý pohľad ide o klasickú dopravnú úlohu. Typy požiadaviek tvoria dopyt, riešitelia ponuku s obmedzenou kapacitou a cenou je čas, ktorý riešiteľ na daný typ potrebuje. V praxi však narážame na dve neistoty. Prvá sa týka časov vybavenia: odhadujeme ich z histórie, často len z niekoľkých požiadaviek. Druhá sa týka typu požiadavky: ak ho má určiť model z textu, bude sa mýliť.

Práca si kladie tri výskumné otázky:

1. Akú úsporu času sľubuje deterministický model prideľovania a potvrdí sa táto úspora na dátach, ktoré model nevidel?
2. Ochráni robustný model rozhodovateľa pred falošnou úsporou a nájde úsporu, ak naozaj existuje?
3. S akou presnosťou možno typ požiadavky určiť z textu bez trénovania a koľko úspory stoja chyby klasifikátora?

Prínos práce je v spojení troch krokov na reálnych dátach: deterministická dopravná úloha, jej dôsledné overenie mimo vzorky a robustná formulácia, ktorá neistotu parametrov zahŕňa priamo do rozhodnutia. Hlavným zistením nie je veľkosť úspory, ale to, že optimalizačný model s nepresnými vstupmi systémovo sľubuje viac, než dokáže splniť, a že robustný model tento problém rieši. Práca súvisí s témou dizertačnej práce autorky, ktorá sa zaoberá využitím ukazovateľov odvodených z textu v modeloch operačného výskumu.

Kapitola 2 zhŕňa literatúru. Kapitola 3 opisuje dáta a parametre modelu. Kapitola 4 uvádza metodiku, kapitola 5 výsledky. Kapitola 6 diskutuje výsledky a obmedzenia, kapitola 7 prácu uzatvára.

## 2 Prehľad literatúry

**Dopravná úloha a priraďovací problém.** Dopravnú úlohu formuloval Hitchcock (1941) ako rozdelenie tovaru od dodávateľov k odberateľom s minimálnymi nákladmi. Priraďovací problém je jej špeciálnym prípadom a Kuhn (1955) preň navrhol maďarskú metódu. Obe úlohy patria k základným modelom lineárneho programovania (Hillier a Lieberman, 2021). Dôležitou vlastnosťou dopravnej úlohy je, že pri celočíselných ponúkach a dopytoch má celočíselné optimálne riešenie, takže netreba celočíselné programovanie.

**Prideľovanie hlásení riešiteľom.** V softvérovom inžinierstve sa úloha nazýva triage. Anvik, Hiew a Murphy (2006) navrhli prístup strojového učenia, ktorý pre nové hlásenie odporúča vhodných vývojárov podľa histórie. Kallis a kol. (2019) predstavili nástroj Ticket Tagger, ktorý požiadavky na GitHube automaticky zaraďuje medzi chyby, vylepšenia a otázky. Herzig, Just a Zeller (2013) ukázali, že ani štítky pridelené ľuďmi nie sú spoľahlivé: približne tretina hlásení označených ako chyba chybou nebola. Táto literatúra sa sústreďuje na predikciu riešiteľa alebo typu. Kapacitu riešiteľov a optimalizáciu celkového času rieši zriedka.

**Neistota parametrov.** Smith a Winkler (2006) opísali prekliatie optimalizátora: kto vyberá alternatívu s najlepším odhadom, vyberá často tú, ktorej odhad je náhodou príliš optimistický, a skutočný výsledok ho sklame. Robustná optimalizácia na to odpovedá tým, že hľadá riešenie dobré pre všetky hodnoty parametrov z množiny neistoty. Soyster (1973) uvažoval najhorší prípad pre každý koeficient zvlášť, čo vedie k veľmi opatrným riešeniam. Bertsimas a Sim (2004) zaviedli rozpočet neistoty, ktorý obmedzuje počet koeficientov odchýlených naraz, a tým reguluje cenu robustnosti. Ucelený výklad podávajú Ben-Tal, El Ghaoui a Nemirovski (2009). Intervaly neistoty v tejto práci odhadujeme metódou bootstrap (Efron a Tibshirani, 1993). Zmršťovanie odhadov k spoločnému priemeru vychádza zo Steinovho odhadu (Efron a Morris, 1977).

**Klasifikácia textu bez trénovania.** Yin, Hay a Roth (2019) navrhli chápať klasifikáciu bez trénovacích príkladov (zero-shot) ako úlohu logického vyplývania: model posúdi, či z textu vyplýva hypotéza „tento text je o …“. Laurer a kol. (2023) na tomto princípe natrénovali univerzálne klasifikátory založené na architektúre DeBERTaV3 (He, Gao a Chen, 2023). Jeden z nich používame v tejto práci.

## 3 Dáta

### 3.1 Zdroj a výber požiadaviek

Používame verejný súbor [open-index/open-github-issues](https://huggingface.co/datasets/open-index/open-github-issues) z platformy Hugging Face, časť pre repozitár python/cpython. Súbor obsahuje 76 346 požiadaviek (bez pull requestov), najnovšia je z 2. 6. 2026. Pri každej požiadavke poznáme názov, text, štítky, riešiteľov, autora, čas vytvorenia, čas uzavretia a dôvod uzavretia.

Pracujeme len s požiadavkami vytvorenými od 1. 5. 2022, keď projekt prešiel na GitHub. Typ požiadavky určuje štítok: `type-bug` (chyba), `type-feature` (nová funkcia) alebo `docs` (dokumentácia).

| Krok výberu | Počet požiadaviek |
| --- | --- |
| S riešiteľom, vytvorené od 1. 5. 2022 | 3 341 |
| Z toho práve s jedným štítkom typu | 2 613 (78,2 %) |
| Z toho uzavreté | 2 252 |
| Vylúčené: uzavreté ako „neplánuje sa“ (209) alebo duplicita (18) | 227 |
| Ponechané (vyriešené) | 2 025 |

Požiadavky uzavreté ako duplicita alebo „neplánuje sa“ vylučujeme, lebo neboli vyriešené, iba zatvorené. Požiadavka s *k* riešiteľmi sa každému započíta váhou 1/*k*. Vzniká tak 2 152 riadkov „požiadavka × riešiteľ“. Čas vybavenia je počet dní od vytvorenia požiadavky po jej uzavretie.

### 3.2 Obdobia a riešitelia

Dáta delíme na trénovacie obdobie (1. 5. 2022 – 31. 12. 2024, 10,69 štvrťroka) a overovacie obdobie (rok 2025). Do modelu vstupuje 15 riešiteľov s najväčším počtom požiadaviek v trénovacom období. Vyberáme ich len z trénovacieho obdobia, lebo plánovač na konci roka 2024 nemôže vedieť, kto bude aktívny neskôr. Títo riešitelia pokrývajú 60,4 % riadkov trénovacieho obdobia: 951 riadkov v trénovacom a 196 v overovacom období. Riešiteľov označujeme R01 – R15 podľa počtu požiadaviek v trénovacom období. Ich parametre nehodnotia schopnosti konkrétnych ľudí: dni do uzavretia zahŕňajú čakanie a výber požiadaviek (časť 3.3).

### 3.3 Samovýber

Riešitelia si často prideľujú požiadavky, ktoré sami vytvorili, a uzatvárajú ich niekoľkonásobne rýchlejšie než cudzie.

| Typ | Podiel požiadaviek, kde autor = riešiteľ | Medián dní, vlastné | Medián dní, cudzie |
| --- | --- | --- | --- |
| Chyba | 42,6 % | 2,2 | 10,6 |
| Nová funkcia | 74,3 % | 13,7 | 61,8 |
| Dokumentácia | 38,6 % | 4,0 | 9,8 |

Medián riešiteľa preto neodráža len jeho rýchlosť, ale aj to, aké požiadavky si vybral. Na toto skreslenie sa vraciame v kapitolách 5 a 6. Obrázok 1 ukazuje, že rozdiel medzi vlastnými a cudzími požiadavkami je menší než rozptyl vnútri každej skupiny: 5. a 95. percentil sa líšia približne o tri rády.

![Obr. 1](../results/figures/obr1_rozptyl_casov.png)

*Obr. 1: Čas vybavenia podľa typu požiadavky, vlastné a cudzie požiadavky (trénovacie obdobie, logaritmická os).*

### 3.4 Parametre modelu

Pre každú dvojicu riešiteľ – typ počítame medián času vybavenia *c*. Dvojicu považujeme za prípustnú (hranu), ak má riešiteľ v trénovacom období aspoň 5 požiadaviek daného typu. Vzniká 33 hrán zo 45 možných. Dopyt *b* je priemerný počet požiadaviek typu za štvrťrok a kapacita *u* priemerný počet požiadaviek riešiteľa za štvrťrok. Oboje počítame len na hranách, aby boli skutočný stav a plán porovnateľné.

| Riešiteľ | Počet: chyby | Počet: funkcie | Počet: dok. | Medián dní: chyby | Medián dní: funkcie | Medián dní: dok. | Kapacita za štvrťrok |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | 192 | 39 | 16 | 1,9 | 10,9 | 3,3 | 22,8 |
| R02 | 63 | 10 | 2 | 23,9 | 26,9 | – | 6,3 |
| R03 | 54 | 15 | 6 | 39,5 | 31,2 | 27,5 | 6,3 |
| R04 | 36 | 22 | 2 | 4,7 | 8,4 | – | 5,1 |
| R05 | 51 | 4 | 3 | 12,8 | – | – | 4,1 |
| R06 | 23 | 18 | 15 | 2,9 | 17,2 | 4,0 | 5,2 |
| R07 | 40 | 2 | 13 | 6,4 | – | 24,7 | 4,9 |
| R08 | 38 | 10 | 6 | 5,2 | 98,0 | 6,3 | 4,8 |
| R09 | 30 | 12 | 3 | 6,9 | 20,6 | – | 3,8 |
| R10 | 33 | 11 | 0 | 4,3 | 11,9 | – | 3,7 |
| R11 | 12 | 6 | 25 | 2,3 | 5,7 | 10,0 | 3,9 |
| R12 | 32 | 4 | 3 | 1,1 | – | – | 1,9 |
| R13 | 17 | 20 | 1 | 1,8 | 20,1 | – | 3,5 |
| R14 | 30 | 2 | 1 | 6,4 | – | – | 2,6 |
| R15 | 16 | 8 | 5 | 28,3 | 32,7 | 16,0 | 2,6 |

Pomlčka znamená, že dvojica nie je hranou. Dopyt na hranách je 58,3 chyby, 15,4 novej funkcie a 8,0 požiadavky na dokumentáciu za štvrťrok. Mediány typov sú 5,7 dňa (chyby), 17,2 dňa (funkcie) a 6,1 dňa (dokumentácia). Mimo hrán zostáva 2,8 % požiadaviek, ktoré však predstavujú 16,3 % času: v malých bunkách sú mediány z jednej až štyroch požiadaviek veľmi vysoké. Jeden riešiteľ (R01) má 26 % všetkých riadkov.

## 4 Metodika

### 4.1 Deterministický model

Nech *i* označuje typ požiadavky, *j* riešiteľa a *E* množinu hrán. Premenná *x* udáva, koľko požiadaviek typu *i* za štvrťrok dostane riešiteľ *j*. Minimalizujeme celkový čas vybavenia:

```latex
\min \sum_{(i,j)\in E} c_{ij}\,x_{ij}
\quad\text{pri}\quad
\sum_{j} x_{ij} = b_i \;\;\forall i,\qquad
\sum_{i} x_{ij} \le u_j \;\;\forall j,\qquad
x_{ij} \ge \alpha\,a_{ij}
```

Prvá podmienka zaručuje vybavenie všetkých požiadaviek každého typu. Druhá hovorí, že nikto nedostane viac požiadaviek, než mal doteraz. Tretia je voliteľná: pri α > 0 si každý riešiteľ ponechá aspoň podiel α svojej skutočnej práce *a*, čím vznikajú realistickejšie plány. Model je dopravná úloha lineárneho programovania. Dopyt aj kapacita sú priemery za štvrťrok, a preto neceločíselné; plán *x* teda udáva priemerné počty požiadaviek a necelé hodnoty sú v poriadku. Riešime ho funkciou `linprog` knižnice SciPy (Virtanen a kol., 2020) s riešičom HiGHS (Huangfu a Hall, 2018).

Úsporu meriame voči skutočnému stavu.

Je to podiel, o ktorý je celkový čas optimálneho plánu nižší než celkový čas skutočného rozdelenia, pričom oba sú ocenené rovnakými mediánmi.

„Skutočný čas“ teda nie je súčet skutočných dní, ale skutočná záťaž násobená mediánmi. Plán aj skutočnosť sú tak ocenené rovnako a na tej istej množine hrán.

### 4.2 Duálne ceny a citlivosť

Duálna cena kapacitnej podmienky ukazuje, o koľko dní klesne celkový čas, ak riešiteľ prevezme o jednu požiadavku za štvrťrok viac. Duálna cena dopytu ukazuje, koľko dní pridá jedna ďalšia požiadavka typu. Keďže súčet kapacít sa rovná súčtu dopytov, riešenie je degenerované a duálne ceny sú relatívne. Citlivosť na kapacitu skúmame násobením všetkých kapacít koeficientom 1,05 až 1,50.

### 4.3 Overenie spoľahlivosti úspory

Mediány *c* sú odhady z malých vzoriek a optimalizácia vyberá tie najnižšie. Hrozí preto prekliatie optimalizátora. Používame dve kontroly.

**Bootstrap.** V 300 opakovaniach náhodne prevzorkujeme požiadavky v každej bunke, prepočítame mediány a zostavíme plán. Očakávaná úspora je ocenená tými istými prevzorkovanými mediánmi, realizovaná pôvodnými. Ich rozdiel nazývame optimizmus.

**Delenie na polovice.** V 200 opakovaniach náhodne rozdelíme požiadavky každej bunky na polovicu A a polovicu B. Z polovice A odhadneme časy a zostavíme plán. Polovica B, ktorú plán nevidel, slúži ako skúška: plán aj skutočný stav oceníme jej mediánmi. Sľúbená úspora je tá, ktorú plán očakáva podľa vlastných časov, dosiahnutá je ocenená polovicou B. Uvádzame priemer aj medián cez delenia, lebo priemer sťahujú nadol zriedkavé veľmi zlé delenia.

### 4.4 Zmršťovanie odhadov

Aby odhad z malého počtu požiadaviek nebol braný rovnako vážne ako odhad z veľkého, priťahujeme medián riešiteľa k mediánu typu.

Nový odhad je vážený priemer oboch hodnôt, počítaný v logaritmoch: vlastný medián riešiteľa má váhu rovnú počtu jeho požiadaviek *n*, medián typu má váhu *k*. Riešiteľ s 5 požiadavkami sa pri *k* = 10 posunie k mediánu typu výrazne, riešiteľ so 190 požiadavkami takmer vôbec.

Pri *k* = 0 dostávame pôvodný model. Parameter *k* volíme z dát pri delení na polovice: vyberáme hodnotu z mriežky 0, 2, 5, 10, 20, 50 s najmenšou chybou predikcie. Chyba predikcie udáva, ako ďaleko sú odhady z polovice A od mediánov polovice B (priemerný absolútny rozdiel logaritmov, vážený počtom požiadaviek).

### 4.5 Robustný model

Pre každú hranu odhadneme interval neistoty mediánu \[*L*, *U*\]: z 200 bootstrapových prevzorkovaní bunky berieme kvantily (1 − γ)/2 a (1 + γ)/2. Parameter γ je úroveň opatrnosti; pri γ = 0 sa interval zmenší na bod. Plán zapisujeme ako zmenu skutočného stavu: *p* je pridaná a *m* odobratá práca, takže *x* = *a* + *p* − *m*. Minimalizujeme zmenu času v najhoršom prípade:

```latex
\min \sum_{(i,j)\in E} \left( U_{ij}\,p_{ij} - L_{ij}\,m_{ij} \right)
\quad\text{pri}\quad
\sum_{j} (p_{ij} - m_{ij}) = 0 \;\;\forall i,\qquad
\sum_{i} (p_{ij} - m_{ij}) \le 0 \;\;\forall j,\qquad
p_{ij} \ge 0,\;\; 0 \le m_{ij} \le a_{ij}
```

Pridanú prácu oceňujeme horným okrajom intervalu (riešiteľ môže byť pomalší), odobratú dolným (riešiteľ mohol byť rýchlejší, takže získame menej). Práca sa preto presunie len vtedy, keď sa výhoda udrží aj v najhoršom prípade. Ak ležia skutočné časy v intervaloch, počet ušetrených dní nie je menší, než udáva optimálna hodnota účelovej funkcie. Túto hodnotu vydelenú skutočným časom nazývame garantovaná úspora. Úloha zostáva lineárnym programom a pri γ = 0 je zhodná s deterministickým modelom, čo slúži ako kontrola výpočtu. Ide o intervalovú neistotu v duchu Soystera (1973): každý koeficient sa môže odchýliť nezávisle, takže model je zámerne opatrný.

### 4.6 Simulácia so známou pravdou

Opatrný model by bol bezcenný, keby neodporúčal presun nikdy. Preto ho skúšame aj vo svete, kde úspora určite existuje. Za skutočné časy vyhlásime mediány z tabuľky v časti 3.4 a pre každú bunku vygenerujeme toľko požiadaviek, koľko ich má v dátach. Časy sú logaritmicko-normálne s mediánom rovným skutočnému času a so smerodajnou odchýlkou logaritmu σ = 2,13, odhadnutou z rozptylu vnútri buniek v reálnych dátach. Zo simulovaných požiadaviek zostavíme plán a oceníme ho skutočnými časmi. Postup opakujeme 100-krát.

### 4.7 Určenie typu z textu

Typ požiadavky určujeme modelom `MoritzLaurer/deberta-v3-base-zeroshot-v2.0` (Laurer a kol., 2023) bez akéhokoľvek trénovania na našich dátach. Model pre každý text posúdi tri hypotézy v tvare „This GitHub issue is {a bug report | a feature request | a documentation issue}.“ a vyberie najpravdepodobnejšiu. Vstupom je názov požiadavky a prvých 1 500 znakov očisteného textu.

Čistenie je nevyhnutné, lebo šablóny požiadaviek na GitHube vkladajú do textu nadpisy ako „Bug report“, ktoré by modelu prezradili odpoveď. Odstraňujeme blok vložený robotom (`gh-linked-prs`), komentáre HTML, nadpisy šablón mimo blokov kódu a ustálené frázy šablón. Presnosť porovnávame so základnou úrovňou „vždy najčastejší typ“.

### 4.8 Cena chýb klasifikátora

Matica zámen udáva, aký podiel požiadaviek skutočného typu klasifikátor označil ako ktorý typ. Plánovač vidí dopyt podľa predpovedaných typov a požiadavky predpovedaného typu rozdeľuje riešiteľom v podieloch podľa plánu.

Skutočný čas zamenenej požiadavky však závisí od jej skutočného typu. Požiadavka, ktorá je v skutočnosti novou funkciou, trvá riešiteľovi toľko, koľko mu trvajú nové funkcie, aj keď ju dostal ako chybu. Skutočný celkový čas je súčtom týchto časov cez všetky požiadavky.

Výpočet robíme vo svete so známou pravdou z časti 4.6. Tam, kde riešiteľ nemá pre typ hranu, použijeme medián typu. Porovnávame tri spôsoby označovania (dokonalé štítky, náš klasifikátor, horší klasifikátor s polovicou náhodných štítkov) a štyroch plánovačov: ponechať skutočný stav, plánovač so znalosťou skutočných časov, deterministický model a robustný model s γ = 0,8.

## 5 Výsledky

### 5.1 Deterministický model

Deterministický model sľubuje úsporu 29,4 %: skutočné rozdelenie zodpovedá 972 dňom za štvrťrok, optimálne 686 dňom. Dosahuje to presunom 40 % práce. Plán je silná špecializácia: väčšina riešiteľov dostáva len chyby, nové funkcie sa sústreďujú u štyroch riešiteľov (R02, R04, R11, R03) a dokumentácia u dvoch (R03, R15).

Na porovnávacej základni záleží. Keby sme skutočný stav počítali cez všetky bunky a optimum len cez hrany, vyšla by zdánlivá úspora 38,9 %. Rozdiel spôsobujú malé bunky s vysokými mediánmi, ktoré model vôbec nepresúva.

**Duálne ceny.** Jedna požiadavka kapacity navyše u väčšiny riešiteľov ušetrí 21 až 26 dní za štvrťrok; nižšiu hodnotu majú R05 (14,7), R15 (11,5) a R02 (4,3), referenčným bodom s cenou 0 je R03. Jedna požiadavka dopytu navyše stojí 31,2 dňa pri novej funkcii, 27,6 dňa pri dokumentácii a 27,5 dňa pri chybe.

**Citlivosť na kapacitu.** Úspora je na voľnú kapacitu veľmi citlivá, lebo dovoľuje najrýchlejším riešiteľom prevziať viac práce.

| Kapacita × | Optimálny čas (dni za štvrťrok) | Úspora |
| --- | --- | --- |
| 1,00 | 686 | 29,4 % |
| 1,05 | 608 | 37,4 % |
| 1,10 | 535 | 44,9 % |
| 1,20 | 433 | 55,4 % |
| 1,50 | 315 | 67,6 % |

**Realistické plány.** Ak si každý ponechá podiel α skutočnej práce, úspora je presne (1 − α) × 29,4 %, teda 14,7 % pri α = 0,5 a 7,4 % pri α = 0,75. Vyplýva to z linearity úlohy: plán s α je zmesou skutočného stavu a optima.

### 5.2 Spoľahlivosť úspory

Sľúbená úspora sa mimo vzorky nepotvrdzuje.

| Kontrola | Sľúbená úspora | Dosiahnutá úspora |
| --- | --- | --- |
| Bootstrap (300 opakovaní) | 53,4 % | 21,0 % (5 – 95 %: 8,9 až 28,7 %) |
| Delenie na polovice (200 delení) | 52,0 % | priemer −57,0 %, medián −43,4 % (5 – 95 %: −153 až 15 %) |

Pri bootstrape je optimizmus 32,4 percentuálneho bodu, teda viac než samotná úspora 29,4 %; po jeho odpočítaní zostáva −3,0 %. Delenie na polovice je prísnejšie, lebo polovica B sa na tvorbe plánu vôbec nepodieľa. Záporné hodnoty netreba čítať ako „plán zhorší stav o 43 %“, ale ako dôkaz, že dáta úsporu nepotvrdzujú: mediány z dvoch až troch požiadaviek v malých bunkách sú veľmi nestále a plán sústreďuje prácu práve do nich.

Dve ďalšie kontroly ukazujú na príčiny. Bez požiadaviek, kde je autor zároveň riešiteľom, zostáva 492 riadkov a 21 hrán a sľúbená úspora klesá na 21,4 %. Ak kapacitu vyjadríme v dňoch namiesto počtu požiadaviek, model sľubuje 68,4 %, ale jednému riešiteľovi pridá 6,6-násobok požiadaviek. To je nerealistické a ukazuje, že dni do uzavretia nie sú dni práce.

### 5.3 Zmršťovanie odhadov

Zmršťovanie odhady spresňuje, ale úsporu nevracia.

| *k* | Chyba predikcie | Sľúbená úspora | Dosiahnutá, priemer | Dosiahnutá, medián |
| --- | --- | --- | --- | --- |
| 0 | 0,809 | 52,0 % | −57,0 % | −43,4 % |
| 2 | 0,760 | 42,9 % | −53,9 % | −39,4 % |
| 5 | 0,727 | 36,6 % | −50,1 % | −35,7 % |
| 10 | 0,712 | 30,1 % | −45,2 % | −30,8 % |
| 20 | 0,719 | 22,4 % | −41,5 % | −23,5 % |
| 50 | 0,763 | 12,7 % | −39,7 % | −22,4 % |

Najmenšiu chybu predikcie má *k* = 10, o 12 % nižšiu než pôvodný model. Chyba 0,71 v logaritmoch znamená, že čas riešiteľa odhadujeme v priemere s presnosťou na dvojnásobok. Najviac sa posunuli malé bunky: R08 pri nových funkciách z 98,0 na 41,0 dňa (10 požiadaviek), R03 pri dokumentácii z 27,5 na 10,7 dňa (6 požiadaviek). Optimálny plán sa takmer nezmenil, zmena sa týka len dvoch riešiteľov, a sľubuje 28,8 %. Na nevidených požiadavkách zostáva výsledok záporný pre každé *k*.

### 5.4 Robustný model

Pri úrovni opatrnosti 80 % a viac robustný model neodporúča žiadny presun práce: žiadna výhoda jedného riešiteľa nad druhým sa neudrží v najhoršom prípade.

| γ | Sľúbená úspora | Garantovaná úspora | Presunutá práca |
| --- | --- | --- | --- |
| 0 | 29,4 % | 29,4 % | 40,0 % |
| 0,5 | 12,9 % | 6,0 % | 13,4 % |
| 0,8 | 0 % | 0 % | 0 % |
| 0,9 | 0 % | 0 % | 0 % |
| 0,95 | 0 % | 0 % | 0 % |

Pri γ = 0 model vracia presne výsledok deterministického modelu, čo potvrdzuje správnosť výpočtu.

**Skúška na nevidených požiadavkách.** Čím je model opatrnejší, tým menej stráca. Od γ = 0,8 je typický (mediánový) výsledok nula a model nie je horší než deterministický v 90 % delení. Priemer je však aj pri γ = 0,8 záporný (−14,5 %): v časti delení plán z polovice A presunie trochu práce (v priemere 4,9 %) a na polovici B stratí. Robustný model teda stratu výrazne zmenšuje, ale úplne ju nevylučuje.

| γ | Sľúbená | Dosiahnutá, priemer | Dosiahnutá, medián | Presunutá práca | Nie horší než γ = 0 |
| --- | --- | --- | --- | --- | --- |
| 0 | 52,7 % | −62,3 % | −47,2 % | 38,0 % | – |
| 0,5 | 30,1 % | −36,2 % | −19,4 % | 17,0 % | 76 % delení |
| 0,8 | 10,3 % | −14,5 % | 0,0 % | 4,9 % | 90 % delení |
| 0,9 | 3,9 % | −6,6 % | 0,0 % | 1,7 % | 91 % delení |
| 0,95 | 1,7 % | −3,3 % | 0,0 % | 0,7 % | 91 % delení |

Hodnoty pre γ = 0 sa mierne líšia od riadku *k* = 0 v časti 5.3, lebo ide o iné náhodné delenia.

**Svet so známou pravdou.** Ak úspora 29,4 % naozaj existuje, robustný model z nej časť nájde a v 95 % simulácií nekončí v strate.

| γ | Nájdená skutočná úspora | Rozpätie 5 – 95 % | Presunutá práca |
| --- | --- | --- | --- |
| 0 | 23,2 % | 13 až 29 % | 37,4 % |
| 0,5 | 18,1 % | 11 až 24 % | 21,9 % |
| 0,8 | 11,8 % | 4 až 19 % | 10,8 % |
| 0,9 | 7,5 % | 0 až 16 % | 5,1 % |
| 0,95 | 5,0 % | 0 až 12 % | 2,9 % |

Rozdiel medzi oboma tabuľkami je kľúčový. V simulovanom svete model pri γ = 0,8 presúva 10,8 % práce, v reálnych dátach nepresúva nič. Rozdiely medzi riešiteľmi v reálnych dátach sú teda slabšie podložené, než by boli, keby mediány vyjadrovali skutočné rýchlosti. Cenou robustnosti je, že pri γ = 0,8 model nájde len 11,8 % z 23,2 %, ktoré by získal deterministický model. Obrázok 2 zhŕňa obe skúšky: s rastúcim γ sa sľúbená úspora približuje k dosiahnutej, rozpätie strát na nevidených dátach sa zužuje a vo svete so známou pravdou zostáva úspora kladná.

![Obr. 2](../results/figures/obr2_robustny_model.png)

*Obr. 2: Robustný model podľa úrovne opatrnosti γ: sľúbená úspora, úspora dosiahnutá na nevidených požiadavkách a úspora nájdená vo svete so známou pravdou.*

### 5.5 Určenie typu z textu

Klasifikátor určí typ správne v 80,1 % prípadov; základná úroveň „vždy chyba“ dáva 68,3 %. Hodnotených je 1 186 požiadaviek vybraných riešiteľov (810 chýb, 255 nových funkcií, 121 požiadaviek na dokumentáciu) vytvorených od mája 2022 do júna 2026: 931 z trénovacieho obdobia, 196 z roku 2025 a 59 z roku 2026. Keďže klasifikátor sa na týchto dátach netrénuje, môžeme ho hodnotiť na všetkých.

Čistenie textu bolo potrebné: pred ním obsahovalo nadpis „Bug report“ 67 % chýb, „Feature or enhancement“ 57 % nových funkcií a blok robota 66 až 91 % textov. Po čistení sa blok robota nevyskytuje a „Bug report“ zostáva v 4 % chýb. Slovo „Documentation“ zostáva v 31 % požiadaviek na dokumentáciu, tu však ide o obsah textu, nie o šablónu.

| Skutočný typ | Označené ako chyba | Označené ako funkcia | Označené ako dokumentácia | Presnosť (precision) | Návratnosť (recall) |
| --- | --- | --- | --- | --- | --- |
| Chyba (810) | 744 | 21 | 45 | 0,85 | 0,92 |
| Nová funkcia (255) | 119 | 108 | 28 | 0,79 | 0,42 |
| Dokumentácia (121) | 16 | 7 | 98 | 0,57 | 0,81 |

Slabým miestom sú nové funkcie: takmer polovicu z nich model označí ako chybu. Príklady sú „Deprecate asyncio policy system“ alebo „Remove deprecated and unused TarInfo.tarfile attribute“. V projekte CPython totiž štítok `type-feature` zahŕňa aj odstraňovanie zastaraných častí a úpravy testov, čo nezodpovedá bežnému významu „žiadosť o novú funkciu“.

Istota modelu dobre vypovedá o správnosti. Pri istote nad 0,9 je správnych 91,1 % z 730 požiadaviek, pri istote 0,7 až 0,9 je to 69,0 % (248), pri 0,5 až 0,7 je to 57,1 % (168) a pod 0,5 len 45,0 % (40). V trénovacom období je presnosť 82,2 % (931 požiadaviek), v roku 2025 je 75,5 % (196). Pod istotou 0,7 je model horší než základná úroveň „vždy chyba“, v pásme 0,7 – 0,9 je na jej úrovni a výrazne lepší je len nad 0,9 (obr. 3).

![Obr. 3](../results/figures/obr3_istota_klasifikatora.png)

*Obr. 3: Presnosť klasifikátora podľa jeho istoty.*

### 5.6 Cena chýb klasifikátora

S naším klasifikátorom sa stráca približne 40 až 45 % dosiahnuteľnej úspory pri plánovači so znalosťou skutočných časov (13,1 z 29,4 p. b.) aj pri deterministickom modeli (9,5 z 22,4 p. b.); robustný model stráca približne tretinu (4,0 z 11,6 p. b.). Matica zámen v trénovacom období: chyby sú označené správne v 92,3 %, dokumentácia v 82,2 %, nové funkcie len v 45,3 %, pričom 44,7 % z nich je označených ako chyba.

| Plánovač | Dokonalé štítky | Náš klasifikátor | Horší klasifikátor |
| --- | --- | --- | --- |
| Ponechať skutočný stav | 0,0 % | 1,4 % | 4,8 % |
| Pozná skutočné časy | 29,4 % | 16,3 % | 8,7 % |
| Deterministický model | 22,4 % | 12,9 % | 7,9 % |
| Robustný model (γ = 0,8) | 11,6 % | 7,7 % | 5,4 % |

Hodnoty sú priemerné skutočné úspory v 100 simulovaných svetoch. Plánovač so znalosťou skutočných časov stráca 13,1 percentuálneho bodu, deterministický model 9,5 a robustný model 4,0. Robustný model stráca najmenej, lebo presúva menej práce, a preto menej závisí od správnosti štítkov. Hlavnou príčinou strát sú nové funkcie: sú najdlhším typom a klasifikátor ich zamieňa najčastejšie, takže končia u riešiteľov vybraných pre chyby.

Prvý riadok nie je pri nepresných štítkoch nulový. Je to dôsledok zjednodušenia: zamenená požiadavka sa dostane k riešiteľovi bez hrany pre daný typ a jej čas sa oceňuje mediánom typu, ktorý je o niečo priaznivejší než skutočná záťaž. Stĺpce s klasifikátormi sú preto mierne nadhodnotené a spoľahlivejšie je porovnanie s prvým riadkom toho istého stĺpca.

### 5.7 Overenie na roku 2025

Na roku 2025 sme overili deterministický model a jednoznačnú úsporu sme nenašli.

| Variant | Výsledok |
| --- | --- |
| Prenos hotového plánu na dopyt roka 2025 | úspora 11,2 %, ale piati riešitelia dostanú viac než 1,5-násobok svojej záťaže v roku 2025 |
| Nová optimalizácia so skutočnými kapacitami 2025, ocenená časmi 2025 | −14,1 % (606 oproti 531 dňom) |
| To isté, ocenené časmi 2022 – 2024 | +12,4 % (593 oproti 677 dňom) |
| Kapacity z predchádzajúceho štvrťroka, ocenené časmi 2025 | −1,4 % za celý rok |

Rozpätie −14 až +12 % má vysvetlenie. Ocenenie časmi roka 2025 plán znevýhodňuje, lebo bunky so skutočnou prácou majú kratšie mediány roka 2025, kým bunky, do ktorých plán prácu presúva, majú často dlhšie mediány z rokov 2022 – 2024. Ocenenie staršími časmi plán naopak zvýhodňuje. V roku 2025 je navyše ešte otvorených 13,3 % požiadaviek z prvého a 21,0 % z druhého polroka (v trénovacom období 9,1 %), takže najdlhšie požiadavky vo výpočte chýbajú.

## 6 Diskusia

### 6.1 Prečo deterministický model sľubuje viac, než splní

Výsledky majú štyri príčiny, ktoré sa navzájom zosilňujú.

- **Veľký rozptyl.** Smerodajná odchýlka logaritmu času vnútri bunky je 2,13. Požiadavky toho istého typu u toho istého riešiteľa sa teda bežne uzavrú osemkrát rýchlejšie alebo osemkrát pomalšie než typicky. Medián z 5 až 20 požiadaviek je pri takom rozptyle veľmi nepresný. Ukazuje to aj jednoduchá kontrola: ak medián počítame s váhou 1/*k* pre požiadavky s *k* riešiteľmi (rovnako ako záťaž), sľúbená úspora vzrastie z 29,4 % na 49 %, hoci sa zmenia len mediány niekoľkých malých buniek kvôli jednej až trom spoločným požiadavkám.
- **Prekliatie optimalizátora.** Lineárny program presunie prácu do buniek s najnižšími mediánmi. Medzi nimi sú práve tie, ktoré vyšli nízke náhodou (Smith a Winkler, 2006).
- **Samovýber.** Vlastné požiadavky uzatvárajú riešitelia štyri- až päťkrát rýchlejšie než cudzie. Nízky medián preto často neznamená rýchleho riešiteľa, ale riešiteľa, ktorý si píše úlohy sám.
- **Kalendárny čas.** Dni od vytvorenia po uzavretie zahŕňajú čakanie, nielen prácu. Dáta neobsahujú okamih pridelenia riešiteľovi.

Chyba teda nie je v modeli, ale vo vstupoch. Dopravná úloha je formulovaná správne a jej duálne ceny aj citlivosť majú jasnú interpretáciu; odpoveď je však len taká dobrá ako odhady časov.

### 6.2 Čo prináša robustný model

Robustný model mení otázku z „aké rozdelenie je najlepšie podľa odhadov“ na „aký presun sa oplatí, aj keď sa odhady mýlia“. Na našich dátach odpovedá, že pri požadovanej opatrnosti 80 % žiadny. Simulácia ukazuje, že to nie je slepota modelu: pri skutočných rozdieloch by presunul 10,8 % práce a získal 11,8 %. Odporúčanie „nepresúvať“ je teda informácia o dátach, nie vlastnosť metódy.

Parameter γ umožňuje rozhodovateľovi vybrať si mieru rizika. Pri γ = 0,5 model sľubuje 12,9 % a presúva 13,4 % práce, no na nevidených dátach stále typicky stráca. Rozumná voľba pre tieto dáta je preto γ ≥ 0,8.

### 6.3 Typ z textu

Presnosť 80,1 % bez akéhokoľvek trénovania je použiteľný výsledok, no pre prideľovanie nestačí rovnomerne: chyby sa koncentrujú v najdlhšom type. Dve zistenia sú prakticky využiteľné. Po prvé, istota modelu rozlišuje správne a nesprávne odpovede. Automaticky možno smerovať len požiadavky s istotou nad 0,9 (62 % požiadaviek, správnosť 91,1 %) a zvyšok ponechať človeku. Po druhé, časť „chýb“ klasifikátora je nesúlad medzi názvom triedy a tým, ako projekt štítok používa. Aj štítky od ľudí sú nepresné (Herzig, Just a Zeller, 2013), takže 80,1 % vyjadruje zhodu s ľudským označením, nie s nespochybniteľnou pravdou.

### 6.4 Odporúčania pre prax

1. Rozhodnutia o presune práce nezakladať na mediánoch dní do uzavretia bez overenia mimo vzorky.
2. Zbierať lepšiu mieru času spracovania: okamih pridelenia a okamih začatia práce, nie len vytvorenie a uzavretie.
3. Pri optimalizácii s odhadnutými parametrami použiť robustnú formuláciu a vykazovať popri sľúbenej aj garantovanú úsporu.
4. Typ z textu používať automaticky len pri vysokej istote modelu.

### 6.5 Obmedzenia

- Čas vybavenia je kalendárny čas vrátane čakania a je ovplyvnený samovýberom.
- Požiadavky, ktoré boli v čase záznamu dát ešte otvorené, vo výpočte chýbajú: 9,1 % v trénovacom období a 13 až 21 % v roku 2025. Mediány sú preto podhodnotené.
- Model pokrýva 15 riešiteľov, teda 60,4 % riadkov trénovacieho obdobia; jeden z nich má 26 % riadkov.
- Kapacita je vyjadrená počtom požiadaviek a čas vybavenia nezávisí od zaťaženia riešiteľa.
- Intervaly neistoty sú pre každú bunku nezávislé. Úroveň γ sa vzťahuje na jednu bunku, nie na celý plán, a garantovaná úspora pri nízkom γ je slabá záruka.
- Skúška delením na polovice je pri takom rozptyle sama nestála a oceňuje plán mediánmi z malého počtu požiadaviek. Jej záporné hodnoty treba čítať ako „úspora sa nepotvrdila“, nie ako presný odhad straty.
- Overenie na roku 2025 sme urobili len pre deterministický model a jeho výsledok závisí od spôsobu ocenenia.
- Cena chýb klasifikátora je počítaná v simulovanom svete a s mediánom typu pre bunky bez dát.

### 6.6 Ďalší výskum

Prirodzeným pokračovaním je rozpočet neistoty podľa Bertsimasa a Sima (2004), ktorý by dovolil odchýliť sa len obmedzenému počtu koeficientov naraz a znížil cenu robustnosti. Plánovač by mohol pracovať aj s maticou zámen klasifikátora a dopyt podľa predpovedaných typov opraviť. Cenzúrované požiadavky možno zahrnúť metódami analýzy prežívania. Viac pozorovaní na riešiteľa by priniesli staršie požiadavky projektu spred roka 2022. V dizertačnej práci autorky sa rovnaká otázka, teda ako nepresné ukazovatele odvodené z textu ovplyvňujú rozhodnutia, prenesie do modelov hromadnej obsluhy a simulácie.

## 7 Záver

Práca odpovedá na tri výskumné otázky.

**Prvá otázka.** Deterministický model prideľovania sľubuje na dátach projektu CPython úsporu 29,4 % času vybavenia. Táto úspora sa nepotvrdila: po oprave o optimizmus bootstrapom zostáva približne nula a plán zostavený na polovici požiadaviek dosahuje na druhej polovici typicky −43 až −47 %. Príčinou je veľký rozptyl časov, malé počty pozorovaní, samovýber riešiteľov a to, že dni do uzavretia nemerajú prácu.

**Druhá otázka.** Robustný model rozhodovateľa pred falošnou úsporou chráni. Pri úrovni opatrnosti 80 % a viac neodporúča žiadny presun a na nevidených požiadavkách je jeho typický výsledok nulový (priemer −14,5 % oproti −62,3 % pri deterministickom modeli). Zároveň nie je slepý: vo svete so skutočnou úsporou 29,4 % z nej nájde 11,8 %.

**Tretia otázka.** Typ požiadavky možno z textu určiť bez trénovania s presnosťou 80,1 % oproti základnej úrovni 68,3 %. Chyby klasifikátora stoja deterministický model približne 40 až 45 % dosiahnuteľnej úspory, najmä preto, že takmer polovicu nových funkcií označí ako chyby. Robustný model je na tieto chyby menej citlivý a stráca približne tretinu.

Spoločným zistením je, že hodnota optimalizačného modelu závisí od presnosti jeho vstupov, a to časov aj typov určených z textu. Model, ktorý neistotu vstupov zahŕňa priamo do rozhodnutia, dáva skromnejšie, ale overiteľné odporúčania.

## Literatúra

- ANVIK, J., HIEW, L., MURPHY, G. C. 2006. Who should fix this bug? In: *Proceedings of the 28th International Conference on Software Engineering (ICSE 2006)*. New York: ACM, s. 361–370.
- BEN-TAL, A., EL GHAOUI, L., NEMIROVSKI, A. 2009. *Robust Optimization*. Princeton: Princeton University Press.
- BERTSIMAS, D., SIM, M. 2004. [The price of robustness](https://econpapers.repec.org/RePEc:inm:oropre:v:52:y:2004:i:1:p:35-53). *Operations Research*, 52(1), 35–53.
- EFRON, B., MORRIS, C. 1977. Stein's paradox in statistics. *Scientific American*, 236(5), 119–127.
- EFRON, B., TIBSHIRANI, R. J. 1993. *An Introduction to the Bootstrap*. New York: Chapman & Hall.
- HE, P., GAO, J., CHEN, W. 2023. DeBERTaV3: Improving DeBERTa using ELECTRA-style pre-training with gradient-disentangled embedding sharing. In: *International Conference on Learning Representations (ICLR 2023)*. arXiv:2111.09543.
- HERZIG, K., JUST, S., ZELLER, A. 2013. [It's not a bug, it's a feature: How misclassification impacts bug prediction](https://2013.icse-conferences.org/content/its-not-bug-its-feature-how-misclassification-impacts-bug-prediction.html). In: *Proceedings of the 35th International Conference on Software Engineering (ICSE 2013)*. IEEE.
- HILLIER, F. S., LIEBERMAN, G. J. 2021. *Introduction to Operations Research*. 11. vyd. New York: McGraw-Hill.
- HITCHCOCK, F. L. 1941. The distribution of a product from several sources to numerous localities. *Journal of Mathematics and Physics*, 20, 224–230.
- HUANGFU, Q., HALL, J. A. J. 2018. Parallelizing the dual revised simplex method. *Mathematical Programming Computation*, 10(1), 119–142.
- KALLIS, R., DI SORBO, A., CANFORA, G., PANICHELLA, S. 2019. [Ticket Tagger: Machine learning driven issue classification](https://bibtex.github.io/ICSME-2019-KallisSCP.html). In: *IEEE International Conference on Software Maintenance and Evolution (ICSME 2019)*. IEEE.
- KUHN, H. W. 1955. The Hungarian method for the assignment problem. *Naval Research Logistics Quarterly*, 2(1–2), 83–97.
- LAURER, M., VAN ATTEVELDT, W., CASAS, A., WELBERS, K. 2023. [Building efficient universal classifiers with natural language inference](https://arxiv.org/abs/2312.17543). arXiv:2312.17543.
- OPEN INDEX. 2026. [open-github-issues](https://huggingface.co/datasets/open-index/open-github-issues) \[súbor dát\]. Hugging Face. Časť python/cpython, stav k júnu 2026.
- SMITH, J. E., WINKLER, R. L. 2006. [The optimizer's curse: Skepticism and postdecision surprise in decision analysis](https://ideas.repec.org/a/inm/ormnsc/v52y2006i3p311-322.html). *Management Science*, 52(3), 311–322.
- SOYSTER, A. L. 1973. Convex programming with set-inclusive constraints and applications to inexact linear programming. *Operations Research*, 21(5), 1154–1157.
- VIRTANEN, P. a kol. 2020. SciPy 1.0: Fundamental algorithms for scientific computing in Python. *Nature Methods*, 17, 261–272.
- YIN, W., HAY, J., ROTH, D. 2019. Benchmarking zero-shot text classification: Datasets, evaluation and entailment approach. In: *Proceedings of EMNLP-IJCNLP 2019*. Association for Computational Linguistics.

## Príloha: výpočet a súbory s výsledkami

Celý výpočet je v jednom zápisníku `MMOV_issue_assignment_v5.ipynb` (Python, Google Colab; knižnice pandas, NumPy, SciPy, scikit-learn, transformers). Náhodné kroky majú pevné násady, takže výsledky sú opakovateľné. Kontrolný súčet MD5 súboru dát je `7352961d5a907a83eab3e49396c4f13c`. Uvedené čísla pochádzajú z výpočtu v Google Colab (klasifikácia na GPU). Opakovaný výpočet na inom počítači (Python 3.9, pandas 2.3, SciPy 1.13, transformers 4.57, klasifikácia na CPU) dal rovnaké výsledky deterministického modelu, zmršťovania, robustného modelu na všetkých dátach, skúšky delením a overenia na roku 2025. Simulačné výsledky sa líšili najviac o 0,9 p. b. (napr. bootstrap 21,5 % namiesto 21,0 %, svet so známou pravdou pri γ = 0,8 11,9 % namiesto 11,8 %) a presnosť klasifikátora o 0,1 p. b., pravdepodobne pre inú verziu riešiča a výpočet na CPU. Závery sa nemenia. Pseudonymy R01 – R15 zodpovedajú v zápisníku používateľským menám v poradí podľa počtu požiadaviek v trénovacom období.

| Časť zápisníka | Obsah | Kapitola práce | Súbory s výsledkami |
| --- | --- | --- | --- |
| 1 – 2 | Načítanie, filtrovanie, výber riešiteľov a období | 3.1 – 3.3 | – |
| 3 | Parametre modelu | 3.4 | `param_c_days.csv`, `param_b_demand.csv`, `param_u_capacity.csv`, `param_counts.csv` |
| 4 | Deterministický model | 5.1 | `result_optimal_assignment.csv` |
| 5 | Duálne ceny | 5.1 | `result_dual_capacity.csv`, `result_dual_demand.csv` |
| 6 | Citlivosť na kapacitu, realistické plány | 5.1 | `result_sensitivity_capacity.csv`, `result_realism.csv` |
| 7a – 7b | Bootstrap, samovýber, kapacita v dňoch | 5.2 | `result_robustness.csv` |
| 7c | Zmršťovanie odhadov, delenie na polovice | 5.3 | `result_shrinkage.csv`, `param_c_days_shrunk.csv` |
| 7d | Robustný model, skúška, svet so známou pravdou | 5.4 | `result_robust_full.csv`, `result_robust_exam.csv`, `result_robust_simulation.csv` |
| 8 | Overenie na roku 2025 | 5.7 | `result_validation_2025.csv`, `result_validation_2025_reoptimized.csv`, `result_validation_2025_lagged.csv` |
| 9a – 9d | Čistenie textu, klasifikácia, presnosť | 5.5 | `nlp_predictions.csv`, `nlp_evaluation.csv`, `nlp_confusion_matrix.csv` |
| 9e | Cena chýb klasifikátora | 5.6 | `result_nlp_cost.csv`, `result_nlp_cost_loss.csv` |
| 10 | Súhrn kľúčových čísel | – | `results_summary_v5.json` |
| `tools/make_figures.py` | Obrázky 1 – 3 (obr. 1 z dát, obr. 2 a 3 z hodnôt v tabuľkách práce) | 3.3, 5.4, 5.5 | `results/figures/obr1–3.png`, `.pdf` |
