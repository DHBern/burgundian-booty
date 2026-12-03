# Basel und die Burgunderbeute

Akten des Staatsarchivs Basel-Stadt zu den Burgunderkriegen, maschinell gelesen, mit Bildern und Suche:
<https://dhbern.github.io/stabs-burgunderbeute/>

Politisches G 1.4 bis 1.7 (Verhöre über Beute, Rechnungen und Rödel der Züge, 1475–1477) und Finanz T 1 (Verkauf von Kleinodien an die Fugger, 1502–1507). 76 Dokumente auf 573 Aufnahmen aus dem Lesesaal.

**Keine Edition.** Die Lesungen sind unkorrigiert, Überschriften und Regesten hat ein Sprachmodell entworfen. Der Viewer ist aus dem der [Thuner Missiven](https://github.com/DHBern/thun-missiven-data) abgeleitet.

## Modelltest

Zwölf Modelle lasen dieselben 14 Aufnahmen. Vier davon sind Originale, deren Text auch die Abschrift von Hand in G 1.7 wiedergibt. Zeichenfehler gegen diese Abschrift, Schreibkonventionen ausgeglichen (`scripts/score.py`):

| Modell | Fehler |
|---|---:|
| Claude Opus 5.5, ganze Seite und zwei vergrösserte Hälften (gewählt) | 4,2 % |
| Claude Opus 5.5, nur ganze Seite | 4,9 % |
| Claude Fable 5.2 | 8,2 % |
| Gemini 4 Carbon | 8,5 % |
| Gemini 4 Argon | 8,9 % |
| Qwen3.5-4B Kurrent-Seiten (bestes offenes Modell) | 27,8 % |
| olmOCR2-7B Kurrent-Seiten | 37,9 % |
| kraken Medieval German v2 | 43,1 % |
| Qwen3.8-27B | 47,3 % |
| TrOCR medieval | 57,4 % |
| kraken Cursive Inzigkofen | 62,1 % |

Gemini 3.8 Flash verlor zwei der vier Aufnahmen an Googles Filter, Qwen3-VL-30B lief auf vier der 14 Aufnahmen in Wiederholungen.

Auf 42 Originalaufnahmen mit vollständiger Abschrift weicht Claude Opus im Median 7,0 % von der Abschrift ab, Qwen3.5-4B 33,6 %, kraken 36,9 %.

Vorbehalte: Die Abschrift gleicht die Schreibung teils an («Solothurn» statt «Solotorn»), die Werte der besten Modelle liegen darum eher zu hoch. Den Text der Abschrift hat selbst Claude Opus gelesen, das kann dieses Modell leicht begünstigen. `docs/test/referenz_nachgezogen` ist am Original nachgezogen, ebenfalls mit Claude Opus, und taugt darum nicht zum Vergleich der Modelle. kraken und TrOCR lösen Abkürzungen nicht auf und schneiden auch deshalb schlechter ab.

## Aufbau

| Pfad | Inhalt |
|---|---|
| `images/`, `thumbs/` | Aufnahmen, gedreht, 2400 px, ohne EXIF- und Ortsangaben |
| `data/documents.json` | welche Aufnahmen ein Dokument bilden, Titel, Daten (von Hand; `scripts/make_documents.py`) |
| `data/photographs.json` | Dateiname, Drehung und Art jeder Aufnahme |
| `data/sections.json` | Original ↔ Abschnitt der Abschrift (`scripts/sections.py`) |
| `readings/*.jsonl` | eine Zeile pro Aufnahme und Leser; `lines.jsonl` die Zeilen im Bild (`scripts/kraken_lines.py`) |
| `regests/drafts.jsonl` | Überschrift und Regest pro Dokument (`scripts/regest.py`) |
| `prompts/stabs_page_v1.md` | Anweisung an die Modelle |
| `docs/test/` | Lesungen und Referenzen des Modelltests |
| `site/` | der Viewer; `scripts/build_site.py` baut `site/data/` |

```bash
uv run -p 3.12 --with rapidfuzz==3.10.1 python scripts/build_site.py
python3 -m http.server -d site 8000
```

Eine Aufnahme ist weggelassen: `IMG_0019` zeigt eine Abbildung aus einem Buch, nicht die Akten.

Nachweis: Staatsarchiv Basel-Stadt. Texte und Daten: CC BY-SA 4.0 (`LICENSE`).
