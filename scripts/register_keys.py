"""The folded key of a person's name, shared by register.py and build_economy.py."""
import re
import unicodedata

FORE = {}
for canon, vs in {"hans": "hanns johann johannes johans johanns hansen henslin hennslin henßlin hensli hennsly henni henny hans", "heinrich": "heini heiny heintz heinz heintzman heitz heitze henrich heini heinrich heinslin",
                  "konrad": "conrat cunrat cuonrat cuni cuny kunrat künrat conrad kuonrat konrad cuntz", "klaus": "claus clauws clewi clewy klewy clewin niklaus nicolaus nicklaus klaus cleuwin clenslin",
                  "ulrich": "uolrich uli uly ully ueli ulrich ülin", "lienhard": "leonhard lienhart lienhardt lienhard leonhart", "bernhard": "bernhart bernard bernhardt bernhard", "peter": "petter petr peter",
                  "rudolf": "rudi rudy ruedi ruodolf rudolff rudolf ruody", "werner": "wernlin wernli wernher werlin werner wernly", "friedrich": "fridrich fridlin friderich friedrich fridli fridly fritz", "jakob": "jacob jocop jakob jacop jocob",
                  "bartholomäus": "bartholome bartlome bartholomäus barthlome bartholomeus", "burkhard": "burckhart burkart burckart burkhart burkhard burcky burky", "anton": "anthoni anthony anthoeng anthonig antony anton anthon anthöni",
                  "andreas": "andres endres enderlin andris andreas", "kaspar": "caspar casper kaspar", "michael": "michel michael", "matthias": "mathis matis mattis mathias matthis matthias", "thomas": "thoman thomas tomann",
                  "jost": "jos jost josz joss yos", "jörg": "georg jerg gerg gorg jorg görg jörg", "margareta": "margreth margret margarethe margareta gred", "stephan": "steffan stephan stefan steffen", "paul": "paule paulus pauli paul",
                  "diebold": "diebolt tiebolt thiebolt theobald tiebold diebold diepolt", "valentin": "veltin velti valentin velten", "ludwig": "ludi ludy ludwig", "hartmann": "hartman hartmann", "oswald": "oswalt osswald oswald",
                  "erhard": "erhart erhardt erhard", "hermann": "herman hermann", "wilhelm": "wilhelm wilhalm", "christian": "cristen christen cristan christan christian", "gilg": "gilgen gilg aegidius", "lorenz": "lorentz laurenz lorenz",
                  "simon": "symon simon", "sebastian": "bastian bastion sebastian", "balthasar": "balthasser baltisar balthassar balthasar baltasar", "dietrich": "dietherich dietrich dieterich", "hildebrand": "hiltprand hiltbrand hildebrand"}.items():
    for v in vs.split():
        FORE[v] = canon


def strip(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower().replace("ß", "ss")) if not unicodedata.combining(c))


def fold(s):
    s = strip(s); s = re.sub(r"[^a-z ]", "", s)
    for a, b in (("ae", "e"), ("oe", "o"), ("ue", "u"), ("uo", "u"), ("y", "i"), ("j", "i"), ("ck", "k"), ("th", "t"), ("dt", "t"), ("tz", "z"), ("ph", "f"), ("pf", "f"), ("v", "f"), ("w", "u"), ("c", "k"), ("ei", "i"), ("ai", "i"), ("ie", "i"), ("d", "t"), ("b", "p"), ("g", "k")):
        s = s.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", s)


TITLE = re.compile(r"^(junker|juncker|herr|her|meister|frau|dr\.?|ritter|graf)\s+", re.I)


def person_key(n):
    """(forename, surname) folded, or None for a bare forename or byname"""
    w = TITLE.sub("", n.replace("?", "").strip()).split()
    i = 0; fore = []
    while i < len(w) and (strip(w[i]) in FORE or (i == 0 and len(w) > 1)):
        fore.append(FORE.get(strip(w[i]), strip(w[i]))); i += 1
        if i >= 2 and fore != ["hans", "heinrich"] and fore[:1] != ["hans"]:
            break
    rest = " ".join(w[i:])
    if not fore or not rest:
        return None
    return " ".join(fore) + "|" + re.sub(r"(er|el)?in$", lambda m: m[0], fold(rest))
