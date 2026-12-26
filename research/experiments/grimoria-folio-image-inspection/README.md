# Grimoria — rzeczywisty podgląd folio 2v

Ten eksperyment rozwija udany test DNS/manifestu z PR #118 o pobranie obrazu strony wskazanej przez rzeczywisty manifest IIIF.

## Co sprawdza workflow

1. Ustawia Quad9 wyłącznie na efemerycznym runnerze GitHub Actions.
2. Pobiera manifest British Library przez HTTPS.
3. Parsuje canvasy IIIF Presentation 2 lub 3 i wymaga dokładnie jednego wpisu `f.2v`.
4. Odczytuje identyfikator usługi IIIF Image API z tego konkretnego canvasa.
5. Pobiera przeskalowany podgląd całej strony i sprawdza sygnaturę JPEG.
6. Zapisuje manifest, raport metadanych i obraz jako artefakt Actions (14 dni).

## Granice wnioskowania

Sukces oznacza, że pobrano rzeczywisty obraz strony wskazanej przez manifest i sprawdzono podstawową integralność pliku. Nie oznacza automatycznego rozpoznania symboli, odczytania rękopisu, potwierdzenia identyfikacji historycznej treści ani oceny praw do ponownego wykorzystania obrazu. Te kroki wymagają osobnej inspekcji wizualnej i źródłowej.

Workflow nie zapisuje obrazów ani manifestów do repozytorium i nie zmienia `main`.
