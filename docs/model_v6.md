# Model v6: viackriteriálne prideľovanie požiadaviek s neistými parametrami

Pracovný návrh formulácie (25. 11. 2026). Zdroje: `docs/literatura_v6.md`.

## 1 Množiny a údaje

| Symbol | Význam | Odhad z dát |
|---|---|---|
| *I* | typy požiadaviek: chyba, nová funkcia, dokumentácia | štítok; v scenári s textom predpoveď klasifikátora |
| *R* = {N, S} | naliehavosť: bežná, súrna | štítky `release-blocker`, `deferred-blocker`, `type-crash`, `type-security`; v scenári s textom predpoveď klasifikátora |
| *J* | 15 riešiteľov R01 – R15 | trénovacie obdobie |
| *E* ⊆ *J* × *I* | hrany: dvojice s aspoň 5 požiadavkami | ako v5 (33 hrán) |
| *c*<sub>ij</sub> | medián času vybavenia (dni) | ako v5 |
| [*L*<sub>ij</sub>, *U*<sub>ij</sub>] | interval neistoty mediánu na úrovni γ | bootstrap, ako v5 |
| *a*<sub>ijr</sub> | skutočná záťaž za štvrťrok | trénovacie obdobie, váha 1/*k* |
| *b*<sub>ir</sub> | dopyt typu *i* a naliehavosti *r* za štvrťrok | súčet *a*<sub>ijr</sub> cez *j* |
| *u*<sub>j</sub> | kapacita riešiteľa | súčet *a*<sub>ijr</sub> cez *i*, *r* |

Čas vybavenia nezávisí od naliehavosti; súrne požiadavky sa líšia tým, že pre ne požadujeme spoľahlivý čas (kritérium *f*<sub>4</sub>). V trénovacom období je súrnych 77 z 951 riadkov (8,1 %).

## 2 Premenné

Plán zapisujeme ako zmenu skutočného stavu, rovnako ako robustný model v5:

- *p*<sub>ijr</sub> ≥ 0 – pridaná práca,
- 0 ≤ *m*<sub>ijr</sub> ≤ *a*<sub>ijr</sub> – odobratá práca,
- *x*<sub>ijr</sub> = *a*<sub>ijr</sub> + *p*<sub>ijr</sub> − *m*<sub>ijr</sub> – plán (požiadavky za štvrťrok).

Premenné existujú len pre hrany (*j*, *i*) ∈ *E*; spolu 33 × 2 × 2 = 132 premenných.

## 3 Ohraničenia

```latex
\sum_{j:(j,i)\in E} x_{ijr} = b_{ir} \quad \forall i\in I,\ r\in R
\qquad
\sum_{i,r} x_{ijr} \le u_j \quad \forall j\in J
\qquad
p_{ijr}\ge 0,\;\; 0\le m_{ijr}\le a_{ijr}
```

## 4 Kritériá

| Kritérium | Vzorec | Význam | Pôvod |
|---|---|---|---|
| *f*<sub>1</sub> očakávaný čas | Σ *c*<sub>ij</sub> *x*<sub>ijr</sub> | celkový čas vybavenia ocenený mediánmi | deterministický model v5 |
| *f*<sub>2</sub> riziko | Σ (*U*<sub>ij</sub> *p*<sub>ijr</sub> − *L*<sub>ij</sub> *m*<sub>ijr</sub>) | zmena času oproti skutočnosti v najhoršom prípade | robustný model v5 (Soyster 1973) |
| *f*<sub>3</sub> zmena organizácie | Σ *m*<sub>ijr</sub> | počet presunutých požiadaviek za štvrťrok | nahrádza parameter α z v5 |
| *f*<sub>4</sub> spoľahlivosť pre súrne požiadavky | Σ *U*<sub>ij</sub> *x*<sub>ijS</sub> | čas súrnych požiadaviek v najhoršom prípade | naliehavosť určená z textu |

Všetky kritériá minimalizujeme; všetky sú lineárne. Platí *f*<sub>1</sub> = Σ *c a* + Σ *c* (*p* − *m*), takže *f*<sub>1</sub> a *f*<sub>2</sub> merajú tú istú zmenu raz mediánmi a raz najhorším prípadom.

Očakávané konflikty:

- *f*<sub>1</sub> × *f*<sub>2</sub>: bunky s nízkym mediánom majú často široké intervaly (málo pozorovaní);
- *f*<sub>1</sub> × *f*<sub>3</sub>: každá úspora vyžaduje presun práce; *f*<sub>3</sub> = 0 je skutočný stav;
- *f*<sub>1</sub> × *f*<sub>4</sub>: súrne požiadavky smerujú k riešiteľom s úzkym intervalom, nie nutne s najnižším mediánom, a zaberajú im kapacitu.

Konflikty treba overiť tabuľkou výplat (krok 1 v časti 5).

## 5 Metóda riešenia

1. **Tabuľka výplat.** Každé kritérium minimalizujeme samostatne (lexikograficky, aby riešenie bolo eficientné) a zaznamenáme hodnoty ostatných. Dostaneme ideálny bod a rozpätie každého kritéria (Ehrgott 2005).
2. **Fronta Pareta metódou ε-ohraničení.** Minimalizujeme *f*<sub>1</sub> pri *f*<sub>2</sub> ≤ ε<sub>2</sub>, *f*<sub>3</sub> ≤ ε<sub>3</sub>, *f*<sub>4</sub> ≤ ε<sub>4</sub> na mriežke hodnôt ε z rozpätí tabuľky výplat (Haimes a kol. 1971). Slabo eficientné riešenia vylúčime rozšírenou verziou AUGMECON: k cieľu pridáme malý člen s premennými rezervy ohraničení (Mavrotas 2009). Každý bod mriežky je úloha LP.
3. **Kompromisný plán.** Z fronty vyberieme plán s najmenšou váženou čebyševovskou vzdialenosťou od ideálneho bodu, kritériá normalizujeme rozpätím z tabuľky výplat. Úloha zostáva lineárna (pomocná premenná pre maximum) a súvisí s cieľovým programovaním (Charnes, Cooper, Ferguson 1955).

## 6 Typ a naliehavosť z textu

Dopyt *b*<sub>ir</sub> vidí plánovač podľa predpovedaných tried. Typ určuje klasifikátor z v5. Naliehavosť určí rovnaký prístup bez trénovania s hypotézami typu „This GitHub issue is urgent (a crash, a security problem or a release blocker).“ Presnosť naliehavosti hodnotíme presnosťou (precision) a návratnosťou (recall) voči štítkom, lebo súrnych je len 8 %. Pred klasifikáciou treba z textu odstrániť šablóny a slová, ktoré prezrádzajú štítok (napr. „crash“, „security“ v nadpisoch šablón). Chyby oboch klasifikátorov prenášame do plánu maticami zámen ako v časti 9e notebooku v5.

## 7 Overenie

- **Delenie na polovice** (ako v5): plány z fronty zostavené na polovici A oceníme polovicou B; pri každom kritériu porovnáme sľúbenú a dosiahnutú hodnotu.
- **Rok 2025**: kompromisný plán s kapacitami z predchádzajúceho štvrťroka.
- **Diskrétna simulácia (DES)**: každý riešiteľ je rad s príchodmi požiadaviek podľa plánu; časy obsluhy sa generujú z log-normálneho rozdelenia okolo *c*<sub>ij</sub>. Simulácia meria čakanie a čas v systéme, najmä pre súrne požiadavky, čo lineárny model nezachytí. Postup nadväzuje na overovanie smerovania simuláciou (Wallace, Whitt 2005).

## 8 Otvorené otázky

- Konflikt *f*<sub>1</sub> × *f*<sub>4</sub> môže byť slabý (súrnych je málo); ak tabuľka výplat ukáže, že *f*<sub>4</sub> sa dá minimalizovať bez straty v *f*<sub>1</sub>, nahradíme ho ohraničením.
- Rozpočet neistoty (Bertsimas, Sim 2004) namiesto intervalov pre *f*<sub>2</sub>: menej opatrné riziko, stále LP (duálna formulácia); rozšírenie, ak zostane čas.
- Parametre DES (príchody, rozdelenie časov obsluhy) treba odhadnúť a overiť na dátach.
