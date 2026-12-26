# Grimoria — Cross-Domain Synthesis

## Cel
Warstwa łączy obserwacje z katalogu źródeł, transkrypcji, symboli, anotacji wizualnych, chronologii, porównań rękopisów i grafu wiedzy. Zakres: tekst, obraz, symbolika, alchemia, astrologia, botanika, matematyka, chronologia, kodykologia i proweniencja.

## Metoda
1. Każdy artefakt wskazuje rękopis, folio, domenę, źródło, URL i status dowodu.
2. Generator tworzy ograniczone, deterministyczne kandydatury połączeń między domenami na podstawie współwystępowania terminów.
3. Kandydatura nie jest twierdzeniem; wymaga ręcznej oceny kontekstu.
4. Ocena zachowuje supports/refutes/unresolved/not_comparable, uzasadnienie, recenzenta i źródła.
5. Eksport zachowuje ograniczenia epistemiczne.

## Aktualne metody i literatura
- Alassi (2026), *Mapping historical diaries into knowledge graphs: a multi-granular approach*, DOI 10.1007/s42803-026-00119-x: modelowanie regionów stron, segmentów tekstu, anotacji i stabilnych cytowań.
- *An evolving scenario in the study of illuminated manuscripts* (2026), DOI 10.1016/j.daach.2026.e00496: wielodyscyplinarne modele rękopisów, grafy wiedzy, IIIF i wizualizacja multimodalna.
- *Multimodal manuscript representation* (2025), DOI 10.1140/epjp/s13360-025-07133-y: integracja transkrypcji, facsimile i pomiarowych warstw obrazu.
- Thomas & Hintersteiner (2026), *Transferring AI-Based Iconclass Classification Across Image Traditions*, DOI 10.3390/histories6010017: multimodalny retrieval i hierarchiczne klasyfikowanie ilustracji, z ograniczeniami przy szczegółowej klasyfikacji.

Publikacje uzasadniają architekturę, nie potwierdzają konkretnych interpretacji Harley MS 2407.

## Zasady epistemiczne
- Podobieństwo leksykalne nie oznacza identyczności znaczenia.
- Opis katalogowy nie jest bezpośrednią obserwacją obrazu.
- Starsza data nie dowodzi wpływu ani transmisji.
- Statusy catalog_report, transcribed, human_observed, instrument_measured, secondary_literature i synthetic_example pozostają rozdzielone.
- Nie wyprowadzamy skuteczności nadprzyrodzonej ani praktycznych instrukcji z historycznych opisów.

## Ograniczenia
Generator korzysta z prostego podobieństwa tokenów, nie NLP semantycznego. Nie wykonuje OCR, rozpoznawania glifów, tłumaczenia ani pobierania nowych źródeł. Nie wnioskuje o autorstwie, transmisji, znaczeniu ezoterycznym ani skuteczności praktyk.

## Następny etap
Wprowadzić zweryfikowane artefakty Harley MS 2407 z katalogu British Library, ręcznie anotować f.2v, porównać tekst o Merkurym z notatkami alchemicznymi na innych foliach i zestawić wyniki z niezależnymi rękopisami.
