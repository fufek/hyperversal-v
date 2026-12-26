# Kontrolowany benchmark relacji Grimorii

## Cel

Sprawdzić cztery zachowania silnika przed generowaniem problemów badawczych:

1. agreement — ta sama jawna teza, zakres i polaryzacja;
2. contradiction — ta sama jawna teza i zakres, przeciwna polaryzacja;
3. scope_mismatch — ta sama jawna teza, różne zakresy;
4. abstention — podobny temat lub słownictwo bez jawnego wspólnego identyfikatora tezy.

## Status danych

`data/grimoria/benchmarks/relation_review_cases.json` jest ręcznie przygotowanym, kontrolowanym zestawem testowym. Twierdzenia i źródła `FIXTURE-SOURCE-*` są syntetyczne. Nie są materiałem historycznym, nie wolno ich importować do pamięci Grimorii ani cytować jako dowodów.

Rzeczywiste rekordy rejestru są wskazane wyłącznie jako kotwice tematyczne. Nie otrzymują assertion keys na podstawie podobieństwa opisu. Ręczna ocena w `data/grimoria/manual_relation_review.json` przypisała zero wspólnych kluczy dla trzech obecnych klastrów, ponieważ zawierają różne typy twierdzeń i dowodów.

## Kryteria zaliczenia

- zgodność tylko dla jawnie identycznego `assertion_key`, `scope_key` i polaryzacji;
- sprzeczność tylko dla jawnie identycznego `assertion_key` i `scope_key` oraz przeciwnej polaryzacji;
- różny zakres nie może zostać nazwany sprzecznością;
- brak `assertion_key` musi skutkować brakiem semantycznej relacji, nawet gdy wpisy dzielą rękopis i słowa kluczowe;
- wynik relacji nie rozstrzyga prawdziwości twierdzeń, niezależności źródeł ani kierunku transmisji.

## Warunek dalszego etapu

Dopiero po przejściu testów na tym benchmarku można ręcznie normalizować pojedyncze rzeczywiste twierdzenia. Każdy taki wpis wymaga jawnego uzasadnienia identyfikatora tezy, zakresu, polaryzacji, źródła i ograniczeń. Nie wolno automatycznie kopiować kluczy między wpisami należącymi tylko do tego samego klastra tematycznego.

Na tym etapie nie generujemy pytań badawczych.
