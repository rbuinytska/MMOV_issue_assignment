Nov 10, 2026 · @Ruslana

**Téma:** Optimálne prideľovanie požiadaviek riešiteľom podľa typu určeného z textu a ich kapacity

Do zákazníckej podpory prichádzajú požiadavky rôznych typov (chyba, otázka, požiadavka na novú funkciu). Typ chcem určiť z textu požiadavky pomocou jazykového modelu. Riešitelia zvládajú jednotlivé typy rôzne rýchlo a majú obmedzenú kapacitu.

Cieľom je rozdeliť požiadavky medzi riešiteľov tak, aby bol celkový čas spracovania čo najkratší a nikto nebol preťažený. Použijem model toku s minimálnymi nákladmi (lineárne programovanie), parametre odhadnem z reálnych údajov GitHub Issues.

Chcem zistiť:

1. o koľko by sa skrátil čas spracovania pri optimálnom rozdelení oproti skutočnosti,
2. kapacita ktorých riešiteľov je najcennejšia (duálne ceny),
3. ako chyby jazykového modelu ovplyvnia výsledok.
