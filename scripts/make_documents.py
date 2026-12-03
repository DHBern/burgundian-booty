"""data/documents.json: which photographs form which document, set by hand from the photographs (3 December 2026).

Titles follow the headings in the documents and the archive's labels. Run once; documents.json is the file to edit.
"""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
P = {p["key"]: p for p in json.loads((ROOT / "data/photographs.json").read_text())}
keys = sorted(P)
docs = []


def img(*spans):
    out = []
    for s in spans:
        a, b = s if isinstance(s, tuple) else (s, s)
        step = 1 if b >= a else -1
        out += [f"g1-5-7_IMG_{n:04d}" for n in range(a, b + step, step)]
    return out


def px(pre, a, b=None):
    """photographs of a folder from the one whose name ends in a to the one ending in b"""
    ks = [k for k in keys if k.startswith(pre)]
    i = next(n for n, k in enumerate(ks) if a in k); j = i if b is None else next(n for n, k in enumerate(ks) if b in k)
    return ks[i:j + 1]


def doc(id, holding, kind, title, en, date, pages, note="", note_en="", date_en=None, **kw):
    docs.append({"id": id, "holding": holding, "kind": kind, "title": title, "title_en": en, "date": date, "date_en": date_en or date,
                 **({"note": note, "note_en": note_en} if note else {}), **kw, "pages": pages})


G, L, F = "g1-4-grandson", "g1-4-lorraine", "finanz-t1"
# ---- G 1.4
doc("g1-4_umschlag", "g1-4", "umschlag", "Umschlag und Titelblatt der Kundschaften", "Cover and title leaf of the testimonies", "1476–1477",
    ["g1-4-x_PXL_20260424_112223567", *px(G, "104435656")])
doc("g1-4_01", "g1-4", "original", "Kundschaften über das eroberte Gut von Grandson", "Testimonies on the booty of Grandson", "1476", px(G, "104717016", "105138614"))
doc("g1-4_02", "g1-4", "original", "Erkenntnis der Dreizehn über das Hehlen und weitere Kundschaften", "Ruling of the Thirteen on concealment, and further testimonies", "1476, 1. Mai", px(G, "105144632"), date_en="1 May 1476")
doc("g1-4_03", "g1-4", "original", "Zeugen über das zu Grandson eroberte Gut", "Witnesses on the goods taken at Grandson", "1476", px(G, "105216984", "105308994"))
doc("g1-4_04", "g1-4", "original", "Verhörte aus Muttenz", "Witnesses from Muttenz", "1476", px(G, "105319748", "105332844"))
doc("g1-4_05", "g1-4", "original", "Verhörte aus Münchenstein", "Witnesses from Münchenstein", "1476", px(G, "105343413", "105346981"))
doc("g1-4_06", "g1-4", "original", "Weitere Kundschaften zu Grandson", "Further testimonies on Grandson", "1476", px(G, "105515780", "105608520"))
doc("g1-4_07", "g1-4", "original", "Aussagen aus Kleinbasel über das Beutegut von Grandson", "Statements from Kleinbasel on the booty of Grandson", "1476", px(G, "105752051", "105918677") + px(G, "110031485"))
doc("g1-4_08", "g1-4", "original", "Auszüge aus den Zeugenaussagen", "Extracts from the testimonies", "1476", px(G, "105937543", "105950351"))
doc("g1-4_09", "g1-4", "original", "Eingelegte Zettel mit Namen", "Inserted slips with names", "1476", px(G, "110007190"))
LO = "1477"
doc("g1-4_10", "g1-4", "original", "Rechtfertigung des eroberten Guts in Lothringen, nach Zünften", "Inquiry into the goods taken in Lorraine, by guild", LO, px(L, "110058434", "110553070"))
doc("g1-4_11", "g1-4", "original", "Die Ämter des eroberten Guts zu Lothringen", "The offices for the goods taken in Lorraine", LO, px(L, "110603363", "110622840"),
    "Ein Zettel liegt auf dem Titelblatt; die zweite Aufnahme zeigt seine Rückseite, die von der Schlacht zu Grandson spricht.", "A slip lies on the title leaf; the second photograph shows its back, which speaks of the battle of Grandson.")
doc("g1-4_12", "g1-4", "original", "Muttenz und Münchenstein: Aussagen zu Lothringen", "Muttenz and Münchenstein: statements on Lorraine", LO, px(L, "110633126", "110706799"))
doc("g1-4_13", "g1-4", "original", "Zettel des Caspar von Arx", "Note by Caspar von Arx", "1476/77", px(L, "110720233", "110742204"))
doc("g1-4_14", "g1-4", "original", "Der Zünfte Angeben: Namenlisten", "Returns of the guilds: lists of names", LO, px(L, "110805043", "110937337"))
doc("g1-4_15", "g1-4", "original", "Angaben des Anthoni Waltenheim", "Statement by Anthoni Waltenheim", "1476/77", px(L, "110950981"))
doc("g1-4_16", "g1-4", "original", "Angaben der Brotbecken", "Returns of the bakers", "1476/77", px(L, "111004112", "111014984"))
doc("g1-4_17", "g1-4", "original", "Aussagen der drei Gesellschaften in Kleinbasel", "Statements of the three societies of Kleinbasel", LO, px(L, "111020549", "111138628"))
doc("g1-4_18", "g1-4", "original", "Aussagen der Hauptleute, Söldner, Reisigen und Wachtmeister", "Statements of captains, mercenaries, horsemen and watch masters", LO, px(L, "111151669", "111321764"))
for n, (a, b, de, en) in enumerate([("111346626", "111422230", "Weinleute", "wine merchants"), ("111439888", "111457549", None, None),
        ("111509456", "111625582", "Metzger", "butchers"), ("111641044", "111659118", "Weber", "weavers"), ("111712305", "111721698", "Schneider", "tailors"),
        ("111732193", "111740047", "Scherer, Maler und Sattler", "barbers, painters and saddlers"), ("111749190", "111757659", "Krämer: Liste der Reisigen", "grocers: list of horsemen"),
        ("111810231", "111819978", "Schmied zum Blumen", "the smith «zum Blumen»"), ("111832750", "111832750", "Schmiede", "smiths"), ("111843967", "111851804", "Gartner", "gardeners"),
        ("111900085", "111907912", "Schuhmacher und Gerber", "shoemakers and tanners"), ("111924796", "111956394", "Zimmerleute und Maurer", "carpenters and masons")], 19):
    t = (f"Angaben der Zünfte: {de}", f"Returns of the guilds: {en}") if de else ("Namenliste mit Kreuzen und Zeugen", "List of names with crosses and witnesses")
    doc(f"g1-4_{n}", "g1-4", "original", t[0], t[1], "1476/77", px(L, a, b))
# ---- G 1.5 – 1.7
doc("g1-5", "g1-5", "original", "Beutenrodel von Lausanne und Murten", "Booty roll of Lausanne and Murten", "1476", img((24, 26)),
    "Nur Umschlag, Vorsatzblatt und die erste Seite sind aufgenommen. Der Rodel ist gedruckt bei G. F. Ochsenbein, Die Urkunden der Belagerung und Schlacht von Murten, Freiburg 1876, S. 552–564.",
    "Only the cover, the flyleaf and the first page were photographed. The roll is printed in G. F. Ochsenbein, Die Urkunden der Belagerung und Schlacht von Murten, Freiburg 1876, pp. 552–564.",
    link="https://archive.org/details/dieurkundenderbe00ochs", link_label="Internet Archive")
doc("g1-6", "g1-6", "original", "Berechnung der burgundischen und anderer Kriegskosten", "Account of the costs of the Burgundian and other wars", "1473–1492", img((27, 34)),
    "Auszug aus den Jahrrechnungen. Der Umschlag nennt 1475–1478, die Posten reichen weiter.", "Extract from the annual accounts. The cover says 1475–1478; the entries go beyond that.")
O = [("grandson-butt", "Vom Beutegut, zu Grandson erobert: Lieferung bei der Küche", "On the booty taken at Grandson: supplies from the kitchen", "1476", [(35, 39)]),
     ("grandson-knechte", "Knechte und Gesellen aus Liestal und der Herrschaft Farnsburg vor Grandson", "Men from Liestal and the lordship of Farnsburg at Grandson", "1476", [46, 45, 44, 47, 48]),
     ("grandson-muenchenstein", "Münchenstein: die Seinen vor Grandson", "Münchenstein: its men at Grandson", "1476", [64, 63]),
     ("grandson-karrer", "Karrer und Zehrung: Ausgaben auf dem Zug nach Grandson", "Carters and board: expenses on the march to Grandson", "1476", [42, 43, 40, 41]),
     ("grandson-grieb", "Rechnung des Hans Heinrich Grieb über den Zug nach Grandson", "Account of Hans Heinrich Grieb for the Grandson campaign", "1476", [(49, 62)]),
     ("grandson-fuhrleute", "Ausgaben an Fuhrleute und andere für den Zug zu den Eidgenossen", "Payments to carters and others for the march to the Confederates", "1476", [(65, 74)]),
     ("blamont-angeben", "Angeben der Unsern: Mannschaft des Zugs nach Blamont", "Roll of Basel's men on the Blamont campaign", "1475, August", [(75, 81)]),
     ("blamont-rechnung", "Empfangen und Ausgeben auf dem Zug nach Blamont", "Receipts and expenses of the Blamont campaign", "1475", [(82, 86)]),
     ("waadt-zehrung", "Zehrung auf dem Zug in die Waadt", "Board on the march to the Vaud", "1475", [(87, 88)])]
for id, de, en, date, sp in O:
    doc(f"g1-7_{id}", "g1-7", "original", de, en, date, img(*sp), **({"date_en": "August 1475"} if "August" in date else {}))
A = [("neuss", "Neusser Zug", "Campaign of Neuss", "1475, April", "April 1475", [(142, 167)]),
     ("pontarlier", "Zug nach Pontarlier", "Campaign of Pontarlier", "1475, April", "April 1475", [(168, 175)]),
     ("waadt", "Frühjahrszug in die Waadt", "Spring campaign in the Vaud", "1475", "1475", [(176, 216)]),
     ("blamont", "Zug auf Blamont", "Campaign of Blamont", "1475, Juli–August", "July–August 1475", [(217, 265)]),
     ("herbst", "Herbstfeldzug in die Waadt und Zug nach Lothringen", "Autumn campaign in the Vaud and march to Lorraine", "1475, Oktober–November", "October–November 1475", [(365, 371)]),
     ("grandson", "Schlacht bei Grandson", "Battle of Grandson", "1476", "1476", [(89, 136)]),
     ("murten", "Schlacht bei Murten", "Battle of Murten", "1476", "1476", [(137, 141), (269, 299)]),
     ("roedel", "Rödel, von Murten und Grandson herrührend", "Rolls stemming from Murten and Grandson", "1476", "1476", [(307, 310)]),
     ("diebolt", "Diebolts Rechnung über den Zug nach Lothringen", "Diebolt's account of the Lorraine campaign", "1476/77", "1476/77", [(300, 306)]),
     ("pferde", "Bestimmung der Pferde zum dritten Zug nach Lothringen", "Assignment of horses for the third Lorraine campaign", "1476", "1476", [(311, 312)]),
     ("alt", "Hans Alts Rechnung über den Zug nach Lothringen", "Hans Alt's account of the Lorraine campaign", "1476/77", "1476/77", [(313, 324)]),
     ("zschan", "Zschans Rechnung", "Zschan's account", "1475 oder 1476/77", "1475 or 1476/77", [(325, 330)]),
     ("wein", "Rechnung über Weinfässer", "Account of wine casks", "undatiert", "undated", [(331, 333)]),
     ("stallmiete", "Peter Briefers Stallmiete zu Bern und weitere Zettel", "Peter Briefer's stabling at Bern and other slips", "1476", "1476", [(334, 338)]),
     ("banner", "Zettel über Hauptbanner, Arztlohn und anderes; Beilage zum Frühjahrszug in die Waadt", "Slips on the main banner, surgeons' pay and other matters; enclosure to the spring campaign in the Vaud", "1475–1476", "1475–1476", [(339, 342)]),
     ("osterlaemmer", "Quittung des Peter Rot und Liste der Osterlämmer", "Receipt of Peter Rot and list of Easter lambs", "1473", "1473", [(343, 348)]),
     ("fronfasten", "Fronfastengeld", "Ember-day payments", "undatiert", "undated", [(349, 352)]),
     ("stosskorb", "Rechnung des Hans Stosskorb", "Account of Hans Stosskorb", "1475", "1475", [(353, 364)]),
     ("landshut", "Reise nach Landshut", "Journey to Landshut", "1475?", "1475?", [(372, 375)]),
     ("knechte", "Register der Knechte von den Eidgenossen", "Register of men from the Confederation", "1476?", "1476?", [(376, 393)]),
     ("nancy", "Zug nach Lothringen (Nancy)", "March to Lorraine (Nancy)", "1476, Dezember – 1477, Januar", "December 1476 – January 1477", [(394, 430)])]
ORIG = {143, 177, 302, 305, 308, 311, 313, 328, 332, 335, 339, 343, 346, 350, 365, 374, 386}
for id, de, en, date, den, sp in A:
    ks = img(*sp); n = sum(int(k[-4:]) in ORIG for k in ks)
    doc(f"g1-7_abschrift-{id}", "g1-7", "abschrift", "Abschrift: " + de, "Transcription: " + en, date, ks, date_en=den,
        **({"note": "Zwischen den Blättern liegen Originale; wo sie aufliegen, sind sie mit aufgenommen.", "note_en": "Originals lie between the sheets; where they lie on top, they are in the photographs."} if n else {}))
doc("g1-7_umschlag", "g1-7", "umschlag", "Umschlag und Einlagen von Teil 1", "Cover and inserts of part 1", "", img((266, 268)))
# ---- Finanz T 1
Q = [("01", "Verzeichnis der Kleinodien", "List of the jewels", "1502", ["105125"], "Nennt das «Federli» mit fünf Balassen, vier Diamanten und Perlen.", "Names the «Federli» (little feather) with five balas rubies, four diamonds and pearls."),
     ("02", "Register des Empfangens und Wiederausgebens der heimlichen Sache", "Register of receipts and payments of the secret matter", "1504–1507", ["105212", "105834"], "", ""),
     ("03", "Quittung der Basler Anwälte für die Fugger", "Receipt of Basel's agents for the Fugger", "1504, 23. September", ["111020"], "", ""),
     ("04", "Ulrich, Jörg und Jakob Fugger an Michel Meyer, Hans Hiltprand und Johannes Gerster", "Ulrich, Jörg and Jakob Fugger to Michel Meyer, Hans Hiltprand and Johannes Gerster", "1504, 13. Dezember", ["110004", "110020"], "", ""),
     ("05", "Jakob Fugger an die drei Basler Anwälte", "Jakob Fugger to the three agents of Basel", "1505, 16. August", ["110108", "110123"], "", ""),
     ("06", "Die drei Basler Anwälte an Jakob Fugger", "The three agents of Basel to Jakob Fugger", "1506, 21. März", ["110542", "110557"], "", ""),
     ("07", "Jakob Fugger an die drei Basler Anwälte", "Jakob Fugger to the three agents of Basel", "1506, Juni", ["110841", "110853"], "Die Bleistiftnotiz des Archivs nennt den 8. Juni, die Lesung den 18. Juni.", "The archive's pencil note says 8 June, the reading 18 June."),
     ("08", "Jakob Fugger an die drei Basler Anwälte", "Jakob Fugger to the three agents of Basel", "1506, 7. September", ["110909", "110921"], "", ""),
     ("09", "Jakob Fugger an die drei Basler Anwälte", "Jakob Fugger to the three agents of Basel", "1506, 28. September", ["110934", "110947"], "", ""),
     ("10", "Quittung der drei Basler Anwälte für Ulrich und Jakob Fugger", "Receipt of the three agents of Basel for Ulrich and Jakob Fugger", "1506, 19. Oktober", ["111032"], "", ""),
     ("11", "Hans Koler bestätigt den Empfang der Ware für die Fugger", "Hans Koler confirms receipt of the goods for the Fugger", "1506, 19. Oktober", ["111120"], "", ""),
     ("12", "Jakob Fugger an die drei Basler Anwälte: Glas statt Edelsteine", "Jakob Fugger to the three agents of Basel: glass for gems", "1506, 26. November", ["111258"], "", "")]
M = {"September": "September", "Dezember": "December", "August": "August", "März": "March", "Juni": "June", "Oktober": "October", "November": "November"}
for id, de, en, date, ks, note, nen in Q:
    den = date
    if "," in date:
        y, r = date.split(", "); x = r.split(); den = f"{x[0].rstrip('.')} {M[x[1]]} {y}" if len(x) == 2 else f"{M[x[0]]} {y}"
    pages = px(F, ks[0], ks[1]) if len(ks) == 2 else px(F, ks[0])
    doc(f"finanz-t1_{id}", "finanz-t1", "original", de, en, date, pages, note, nen, date_en=den)

holdings = [
 {"id": "g1-4", "shelf": "StABS, Politisches G 1.4", "title": "Kundschaften wegen des eroberten Guts von Grandson und Lothringen", "title_en": "Testimonies on the goods taken at Grandson and in Lorraine",
  "note": "Zeugen sagen unter Eid aus, was sie genommen, gekauft oder bei anderen gesehen haben.", "note_en": "Witnesses state under oath what they took, bought or saw with others."},
 {"id": "finanz-t1", "shelf": "StABS, Finanz T 1", "title": "Verkauf von Kleinodien an die Fugger", "title_en": "Sale of jewels to the Fugger",
  "note": "Register, Briefe und Quittungen der «heimlichen Sache», 1502 bis 1507.", "note_en": "Register, letters and receipts of the «secret matter», 1502 to 1507."},
 {"id": "g1-5", "shelf": "StABS, Politisches G 1.5", "title": "Beuten zu Lausanne und Murten", "title_en": "Booty of Lausanne and Murten", "note": "", "note_en": ""},
 {"id": "g1-6", "shelf": "StABS, Politisches G 1.6", "title": "Kriegskosten", "title_en": "Costs of war", "note": "", "note_en": ""},
 {"id": "g1-7", "shelf": "StABS, Politisches G 1.7", "title": "Burgunderkriege: Rechnungen und Rödel", "title_en": "Burgundian Wars: accounts and rolls",
  "note": "Originale von 1475 bis 1477 und eine Abschrift von Hand auf Karopapier aus dem 20. Jahrhundert. Wo eine Seite des Originals einem Abschnitt der Abschrift entspricht, sind beide verknüpft.",
  "note_en": "Originals of 1475 to 1477 and a transcription by hand on squared paper from the 20th century. Where a page of the original corresponds to a section of the transcription, the two are linked."}]
for p in P.values():
    p["kind"] = "a" if p["key"].startswith("g1-5-7") and int(p["key"][-4:]) >= 89 and int(p["key"][-4:]) not in ORIG else "o"
(ROOT / "data/photographs.json").write_text(json.dumps(list(P.values()), ensure_ascii=False, indent=0))
(ROOT / "data/documents.json").write_text(json.dumps({"holdings": holdings, "documents": docs}, ensure_ascii=False, indent=1))
used = [k for d in docs for k in d["pages"]]
print(len(docs), "documents,", len(used), "photographs; missing", sorted(set(P) - set(used)), "double", sorted({k for k in used if used.count(k) > 1}))
