# Oferta pilotażowa — przegląd statyczny repozytorium Python

**Status: szkic do zatwierdzenia. Nie jest opublikowaną ofertą ani zobowiązaniem do przyjęcia zlecenia.**

## Co otrzymasz

Przegląd wskazanego, konkretnego commita repozytorium Python i raport z:
- błędów składni wykrytych przez parser Pythona;
- wybranych wzorców wymagających sprawdzenia, m.in. `eval/exec`,
  `os.system`, `subprocess` z `shell=True` i pustych bloków `except`;
- ciągów przypominających klucze lub tokeny — bez ujawniania ich wartości;
- ścieżek plików, numerów linii, SHA-256 i opisu metody.

Raport jest oparty na dokładnym SHA commita, dzięki czemu można ustalić,
jaki kod został sprawdzony. Kod klienta nie jest uruchamiany przez analizator.

## Zakres pilotażu

- jedno repozytorium Git;
- do 100 śledzonych plików Python;
- jeden wskazany commit;
- raport JSON oraz krótki opis najważniejszych ustaleń;
- weryfikacja wyników i fałszywych alarmów przed przekazaniem.

## Czego ta usługa nie obejmuje

To nie jest test penetracyjny, pełny audyt bezpieczeństwa, certyfikacja,
opinia prawna ani gwarancja braku podatności. Reguły statyczne mogą pomijać
problemy i wskazywać fałszywe alarmy. Zakres dodatkowy wymaga osobnego uzgodnienia.

## Rozliczenie

Cena, termin, dostęp do repozytorium i zasady retencji danych są ustalane
przed rozpoczęciem pracy. Brak opłat z góry po stronie wykonawcy; rozliczenie
może odbyć się przez platformę obsługującą fakturowanie po potwierdzeniu,
że wybrana forma jest odpowiednia dla obu stron.

## Zanim oferta zostanie opublikowana

- [ ] CI worker runtime jest zielone na aktualnym commicie.
- [ ] Przeprowadzono pełny próbny przebieg na niesensytywnym repozytorium.
- [ ] Raport został ręcznie sprawdzony i oceniono fałszywe alarmy.
- [ ] Zmierzono rzeczywisty czas wykonania i przygotowania podsumowania.
- [ ] Właściciel zatwierdził cenę, termin, warunki i publikację oferty.
