"""registers/place_names.json: the tagger's place names -> one name with coordinates.

    GEONAMES=... python scripts/geocode_places.py

ALIAS and FIX are by hand. Everything else is looked up by name in GeoNames (GEONAMES=folder:folder with the country
files of geonames.org), settlements and territories within 900 km of Basel, the large and the near first.
Names the tagger marked «?» get coordinates only through ALIAS.
"""
import collections, json, math, os, re, unicodedata
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
ALIAS = {"Biel/Bienne": "Biel", "Hüningen": "Hüningen", "Huningue": "Hüningen", "senhein": "Cernay (Sennheim)", "Senhein": "Cernay (Sennheim)", "Senheim": "Cernay (Sennheim)", "Cernay": "Cernay (Sennheim)", "Sennen": "Cernay (Sennheim)",
         "Falkenstein": "Falkenstein (Balsthal)", "Falkenstein (SO)": "Falkenstein (Balsthal)", "Blâmont": "Vaumarcus", "Ffamerguo": "Vaumarcus", "Varmergken": "Vaumarcus", "Lienstat": "Lunéville", "Lienstatt": "Lunéville", "Lionstat": "Lunéville", "Sept": "Seppois", "Sep": "Seppois",
         "Maismünster": "Masevaux", "Tatenriet": "Delle", "Soultz": "Soultz (Haut-Rhin)", "Sultz": "Soultz (Haut-Rhin)", "Meßkirch": "Messkirch", "Biberach an der Riss": "Biberach", "Esslingen am Neckar": "Esslingen", "Krozingen": "Bad Krozingen", "Saulgau": "Bad Saulgau", "Schussenried": "Bad Schussenried",
         "’s-Hertogenbosch": "'s-Hertogenbosch", "Amt Farnsburg": "Farnsburg", "Herrschaft Farnsburg": "Farnsburg", "Farnsburg (Amt)": "Farnsburg", "Farsperg": "Farnsburg", "varsperg": "Farnsburg", "Vasperg": "Farnsburg", "Volkensperg": "Folgensbourg", "Grange": "Granges (Grange)", "Granges": "Granges (Grange)",
         "Neuenburg": "Neuenburg (nicht bestimmt)", "Nuwenburg": "Neuenburg (nicht bestimmt)", "nuwenburg": "Neuenburg (nicht bestimmt)", "Hegenheim": "Hégenheim", "is": "Ins", "Iss": "Ins", "Lander": "Le Landeron", "Lender": "Le Landeron", "Axely": "Axely", "Landow": "Landau", "Landau": "Landau", "Wißkilch": "Wisskilch",
         "Châtenois": "Châtenois (Kestenholz)", "Bergart": "Bergart (wohl Baccarat)", "Bergarten": "Bergart (wohl Baccarat)", "Bergartten": "Bergart (wohl Baccarat)", "Baccarat": "Bergart (wohl Baccarat)", "bergt": "Bergart (wohl Baccarat)", "Bergheim (Elsass)": "Bergheim (Elsass)", "Lauingen": "Lauingen", "Melin": "Möhlin", "Höfe": "Höfe",
         "Friburg": "Freiburg (nicht bestimmt)", "Furstenberg": "Fürstenberg", "Sant Ruprecht": "Sankt Ruprecht", "Sant Jakop": "St. Jakob an der Birs", "Brück": "Brugg", "Bruck": "Brugg", "Siritz": "Sierentz", "Wallden": "Waldenburg", "Güntzburg": "Günzburg", "Enntzburg": "Günzburg", "Gyvelay": "Gyvelay", "Ginelay": "Gyvelay", "Sennheim": "Cernay (Sennheim)",
         "Muespach": "Muespach", "Loufen Berg": "Laufenburg", "Wissenburg": "Weissenburg", "Saint-Blaise": "Saint-Blaise", "Sant Plessy": "Saint-Blaise", "Lantsperg": "Lantsperg", "Wallenberg": "Waldenburg", "Öttingen": "Oettingen", "Schlierbach": "Schlierbach", "Gramont": "Granges (Grange)", "Pondevay": "Pont-de-Roide?"}
ALIAS.pop("Pondevay")
ALIAS.update({"Schöntal (Langenbruck)": "Schöntal", "Klus": "Klus (Balsthal)", "Klus bei Balsthal": "Klus (Balsthal)", "Neuenstadt": "La Neuveville", "Selz": "Seltz", "Frankfurt": "Frankfurt am Main", "Urach": "Bad Urach", "Schlettstatt": "Sélestat", "St-Blaise": "Saint-Blaise", "St. Morand": "Saint-Morand",
              "Biberach an der Riß": "Biberach", "Bergheim": "Bergheim (Elsass)", "Iffenthal": "Ifenthal", "Schaffmatt": "Schafmatt", "Krug": "Krug", "Munster": "Munster (Elsass)", "Münster": "Munster (Elsass)", "munster": "Munster (Elsass)"})
DROP = {"Strit", "Malatz gassen", "idrion", "zu roß", "Naberen", "Drigen enden", "Schaffmat", "nidend zimmis", "uinserenge", "Allsen", "Kleinbasel", "Gold", "Wesser"}
Q = {"Biel": "Q1034", "Grandson": "Q68956", "Lothringen": "Q1137", "Burgund": "Q1173", "Waadt": "Q12771", "Uri": "Q12404", "Schwyz": "Q12433", "Zug": "Q68144", "Baden": "Q63896"}
FIX = {  # lat, lon by hand: castles, vanished or ambiguous places
       "Farnsburg": (47.4958, 7.8689), "Homburg": (47.3990, 7.8620), "Falkenstein (Balsthal)": (47.3085, 7.6960), "Klus (Balsthal)": (47.3075, 7.6925), "Bergart (wohl Baccarat)": (48.4497, 6.7403), "Châtenois (Kestenholz)": (48.2722, 7.4011), "Cernay (Sennheim)": (47.8086, 7.1756),
       "Seppois": (47.5400, 7.1770), "Blamont": (47.3850, 6.8480), "Héricourt": (47.5775, 6.7617), "St. Jakob an der Birs": (47.5420, 7.6200), "Schöntal": (47.3590, 7.7240), "Bergheim (Elsass)": (48.2050, 7.3620), "Waadt": (46.60, 6.60), "Burgund": (47.10, 5.60), "Lothringen": (48.60, 6.20), "Unterwalden": (46.88, 8.27),
       "Eidgenossenschaft": (46.95, 8.10), "Höfe": (47.20, 8.78), "March": (47.17, 8.90), "Hüningen": (47.5917, 7.5833), "Saint-Blaise": (47.0147, 6.9886), "Kilchberg (BL)": (47.4330, 7.8970), "Neuenburg am Rhein": (47.8147, 7.5611), "Hauenstein": (47.3760, 7.8660), "Ins": (47.0060, 7.1060), "Thierstein": (47.4130, 7.6150), "Folgensbourg": (47.5536, 7.4433),
       "Simmental": (46.60, 7.45), "Emmental": (46.95, 7.75), "Gäu": (47.31, 7.75), "Fricktal": (47.50, 8.00), "Entlebuch": (46.9930, 8.0640), "Landau": (49.1990, 8.1160), "Riehen": (47.5789, 7.6469), "Reinach": (47.4950, 7.5930), "Sissach": (47.4639, 7.8094), "Seltz": (48.8950, 8.1070), "Magden": (47.5290, 7.8110), "Wil": (47.4615, 9.0455), "Orbe": (46.7247, 6.5320),
       "Frick": (47.5070, 8.0230), "Eich": (47.1510, 8.1670), "Laufen": (47.4220, 7.4990), "Muri": (47.2740, 8.3380), "Wohlen": (47.3520, 8.2780), "Langnau": (47.2310, 7.9890), "Erlach": (47.0460, 7.0970), "Steinen": (47.6440, 7.7400), "Rain": (48.6900, 10.9160), "Grenchen": (47.1921, 7.3959), "Augst": (47.5340, 7.7160), "Österreich": (48.2, 15.6), "Flandern": (51.05, 3.72),
       "Württemberg": (48.65, 9.2), "Saint-Morand": (47.6180, 7.2500), "St. Pantaleon": (47.4540, 7.6650), "Untersee": (46.6855, 7.8463), "Biberach": (48.0980, 9.7900), "Sankt Ruprecht": None, "St. Urban": (47.2297, 7.8410), "Mariastein": (47.4756, 7.4917), "Munster (Elsass)": (48.0403, 7.1392), "Schafmatt": (47.4320, 7.9560), "Esch": None, "Kals": None, "Krug": None, "Liechtenstein": None, "Mely": None, "Neuweiler": None, "Niedernburg": None, "Rheinwald": None, "Rinwald": None, "Wesen": None, "Mundelheim": None, "Landsberg": None, "Burgheim": None, "Burkheim": None, "Werdenberg": None, "Deutschland": None, "Rhein": None, "Bielersee": (47.083, 7.17), "Wallis": (46.2, 7.6), "Thurgau": (47.58, 9.07), "Uri": (46.88, 8.64), "Schwyz": (47.0207, 8.6541), "Neuenburg (nicht bestimmt)": None, "Freiburg (nicht bestimmt)": None, "Benken": (47.6510, 8.6530), "Mulhouse": (47.7494, 7.3397), "Kembs": (47.6870, 7.5020), "Biel": (47.1368, 7.2468), "Olsberg": (47.5210, 7.7830)}
KM = lambda a, b: 111.2 * math.hypot(a[0] - b[0], (a[1] - b[1]) * math.cos(math.radians(47.6)))
BS = (47.5596, 7.5886)
names = collections.Counter()
for l in (ROOT / "entities/claude-opus-5-5.jsonl").read_text(encoding="utf-8").splitlines():
    for e in json.loads(l)["entities"]:
        if e["type"] == "place":
            names[e["n"]] += 1
if (ROOT / "economy/claude-opus-5-5.jsonl").exists():
    for l in (ROOT / "economy/claude-opus-5-5.jsonl").read_text(encoding="utf-8").splitlines():
        x = json.loads(l)
        for f, g in (("geld", "ort"), ("beute", "ort"), ("leute", "her")):
            for r in x[f]:
                if r.get(g):
                    names[str(r[g]).strip()] += 0
base = lambda n: n.rstrip("?").strip()
sure = {base(n) for n in names if not n.endswith("?")}
out, want = {}, set()
for n in names:
    b = base(n)
    if b in DROP:
        out[n] = {"drop": True}; continue
    c = ALIAS.get(b, b); out[n] = {"name": c}
    if b in ALIAS or b in sure or c in FIX:
        want.add(c)
look = {w for w in want if w not in FIX}
GN = os.environ.get("GEONAMES", "").split(":")      # folders with the country files of geonames.org (CC BY 4.0)
key = lambda t: "".join(ch for ch in unicodedata.normalize("NFKD", t.lower().replace("ß", "ss")) if not unicodedata.combining(ch)).replace("-", " ")
BY = {}
for w in look:
    BY.setdefault(key(re.sub(r"\s*\(.*", "", w)), []).append(w)
C = {w: [] for w in look}
for folder in GN:
    for f in sorted(Path(folder).glob("??.txt")) if folder else []:
        for l in f.open(encoding="utf-8"):
            r = l.split("\t")
            if r[6] not in ("P", "A") and r[7] not in ("CSTL", "RUIN"):
                continue
            p = (float(r[4]), float(r[5])); d = KM(p, BS)
            if d > 900:
                continue
            main = {key(r[1]), key(r[2])}
            for k in main | {key(x) for x in r[3].split(",") if x}:
                for w in BY.get(k, ()):
                    cls = 3 if r[7] in ("PPLC", "PPLA", "PPLA2", "PPLA3", "PPLA4") else 2 if r[6] == "P" else 1
                    C[w].append((r[0], p[0], p[1], math.log10(int(r[14] or 0) + 30) + (.8 if k in main else 0) + .25 * cls, round(d), r[8], r[1]))
score = lambda c: -(c[3] - 1.6 * math.log10(1 + c[4] / 40))      # large or near
GEO = {}
for w in want:
    if w in FIX:
        if FIX[w]:
            GEO[w] = {"lat": FIX[w][0], "lon": FIX[w][1]}
    elif C.get(w):
        cs = sorted(set(C[w]), key=score)
        if cs:
            GEO[w] = {"lat": round(cs[0][1], 4), "lon": round(cs[0][2], 4), "gn": cs[0][0]}
for n, c in out.items():
    if c.get("name") in GEO:
        c.update(GEO[c["name"]])
(ROOT / "registers/place_names.json").write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
print(len(names), "names,", len(want), "to place,", len(GEO), "placed; not placed:", sorted(w for w in want if w not in GEO))
far = {w: (g[6], g[5], g[4]) for w in look if C[w] for g in [sorted(set(C[w]), key=score)[0]] if g[4] > 130}
print("far from Basel:", far)
print("close calls:", {w: [(x[6], x[5], x[4], round(-score(x), 1)) for x in sorted(set(C[w]), key=score)[:3]] for w in sorted(look) if len(C[w]) > 1 and (lambda q: score(q[1]) - score(q[0]) < .5 and KM(q[0][1:3], q[1][1:3]) > 12)(sorted(set(C[w]), key=score))})
