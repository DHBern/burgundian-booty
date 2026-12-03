"""Roman and arabic amounts in the wording of the readings -> numbers.

parse("ij lib xiij ß iiij d") -> {"d": 640.0}    Basel pound money in pence (1 lib = 20 ß = 240 d)
parse("viij gulden")          -> {"gulden": 8.0}
Coins without a rate in the sources (blaphart, blancken, rappen, krützer ...) keep their own unit.
A last stroke crossed through means a half; the transcription writes ½, sometimes +.
"""
import re
ROM = {"i": 1, "j": 1, "v": 5, "x": 10, "l": 50, "c": 100, "d": 500, "m": 1000}


def roman(w):
    """value of a Roman numeral as the scribes write it (viiij, xcj, iijc = 3 x 100, vm viijc), or None"""
    w = w.lower().replace("ÿ", "ij").replace("y", "ij")
    if not w or not re.fullmatch(r"[ijvxlcm]+", w):
        return None
    if w == "xc":
        return 90
    m = re.fullmatch(r"([ijvxl]+)(m|c)", w)      # a superscript c or m multiplies: iijc, xlm
    if m:
        return roman(m[1]) * ROM[m[2]]
    m = re.fullmatch(r"([ijvxlc]*)(m)([ijvxlc]*)", w)
    if m:
        a, b = (roman(m[1]) if m[1] else 1), (roman(m[3]) if m[3] else 0)
        return None if a is None or b is None else a * 1000 + b
    m = re.fullmatch(r"([ijvx]{1,5})c([ijvxl]+)", w)   # iijcxvij
    if m and roman(m[1]) is not None and roman(m[1]) < 20 and not (m[1] == "x"):
        return roman(m[1]) * 100 + roman(m[2])
    t = p = 0
    for ch in reversed(w):
        v = ROM[ch]
        t += -v if v < p else v
        p = max(p, v)
    return t


UNIT = [("lib", r"libr?|lb|℔|p[fh]+un[dt]|pf|lip|pfd"), ("ß", r"ß|sch(?:illing)?|sol|s"), ("d", r"d|₰|dn|pfennig|pfenning|phenning|den"), ("gulden", r"gulden?|guldin|guld|gl|gld|fl|fr|rinsch|gulten|floren\w*"),
        ("dickplappart", r"d[iy]c?k(?:en?|er)?-?p?h?[pb]h?l[ao]p{0,2}h?[ae]?r?t\w*|dickplaph?art\w*"), ("plappart", r"(?:beren?|bern)?-?p?(?:ph?l|bl)[ao]p{1,2}h?[ae]?r?t\w*|b(?:ere?|er)n-?[pb]l\w*|\w*[bp]la?p?h?h?ar[dt]\w*|blahart|plaph?|pl|bl|blaph|blap"),
        ("blancken", r"[bp]la[un]{0,2}n?[ck]+h?en?|blang?ken|blachen|blaunchken"), ("rappen", r"rap{1,2}(?:en)?"), ("krützer", r"kr[uüv]i?t?z?er|crutzer|kriutzer|creutzer"),
        ("haller", r"hall?er\w*|heller"), ("kronen", r"[kc]ron\w*"), ("ort", r"ort"), ("wissd", r"w[iy][sß]+\s(?:d|den|pf|pfen\w*)|wissd|weisspfennig|wisspfennig"), ("groschen", r"gros\w*"), ("behemsch", r"be[hc]+em[is]*ch\w*"), ("dukaten", r"dug?gaten|ducaten|dukaten"), ("mark", r"marck|mark|march"), ("lot", r"lott?")]
NUM = r"(?:\d+|[ijvxlcmyÿ]+)"


ONES = {"ein": 1, "eins": 1, "einen": 1, "eim": 1, "einem": 1, "eyn": 1, "zwen": 2, "zwo": 2, "zwei": 2, "zwey": 2, "zwein": 2, "zwoey": 2, "drij": 3, "drye": 3, "dry": 3, "dru": 3, "drü": 3, "druu": 3, "vier": 4, "fier": 4, "funff": 5, "fünff": 5, "fuonff": 5, "sechs": 6, "sechß": 6,
        "syben": 7, "siben": 7, "acht": 8, "nun": 9, "nün": 9, "nuin": 9, "zehen": 10, "eilff": 11, "einliff": 11, "einilff": 11, "ailiff": 11, "aylff": 11, "zwoelff": 12, "zwelff": 12, "zwolff": 12, "drizehen": 13, "vierzehen": 14, "funffzehen": 15, "sechzehen": 16,
        "zwentzig": 20, "zwenzig": 20, "drissig": 30, "dryssig": 30, "viertzig": 40, "vierzig": 40, "funfftzig": 50, "funffzig": 50, "fünfftzig": 50, "sechtzig": 60, "sechzig": 60, "sibentzig": 70, "achtzig": 80, "achtzigk": 80, "nuntzig": 90, "anderhalb": 1.5, "anderhalben": 1.5, "dritthalb": 2.5, "dritthalben": 2.5}


def numerals(w):
    """a word -> its numeral parts: 'sechstusend' -> [6, 'T'], 'iijc' -> [300], 'hundert' -> ['H']; None when it is no numeral"""
    w = w.lower()
    if w in ("½", "+", "halb", "halben", "halber"):
        return [.5]
    if w in ONES:
        return [ONES[w]]
    m = re.fullmatch(r"(.*?)(tusend|tusent|tausend|tausent|thusent|hundert|hundertt|c\b|m\b)", w)
    if w in ("m", "c"):
        return [w]
    if m and m[2] not in ("c", "m"):
        pre = numerals(m[1]) if m[1] else []
        return None if pre is None else pre + ["T" if m[2][0] == "t" else "H"]
    half = [.5] if w.endswith(("½", "+")) else []
    w = w.rstrip("½+")
    v = int(w) if w.isdigit() else roman(w)
    return None if v is None else [v] + half


def number(words):
    """['ij', 'm', 'iijc', 'xx'] -> 2320, ['xl', 'iiij', 'hundert'] -> 440; None when a word is no numeral"""
    tot = cur = last = 0
    for w in words:
        for x in numerals(w) or [None]:
            if x is None:
                return None
            if x == "H" or (x == "c" and 0 < last < 20 and last == int(last)):
                cur += (last or 1) * 100 - last; last = (last or 1) * 100
            elif x == "T" or x == "m":
                tot += (cur or 1) * 1000; cur = last = 0
            elif x == "c":
                cur += 100; last = 100
            else:
                cur += x; last = x
    return tot + cur


def parse(s):
    """-> {unit: value} with lib, ß and d joined to pence under "d"; {} when nothing could be read"""
    s = re.sub(r"\[\[|\]\]|\(|\)|[.,:;·]", " ", (s or "").lower()).replace("-\n", "").replace("\n", " ")
    s = re.sub(r"\b(minus|minder|minre|min|on|one)\b", " minus ", s)
    s = re.sub(r"(\d)\s*½", r"\1½", s)
    s = re.sub(r"\b([ijvxlcm0-9]+[½+]?)(ß|℔)", r"\1 \2", s); s = re.sub(r"\b([ijvxlcm]+)(lib|fl|gl)\b", r"\1 \2", s)
    s = re.sub(r"\b1(?=[cm]\b)", "i", s)
    haller = bool(re.search(r"\b(lib|ß|d)\s+(in\s+)?(haller|heller)", s))
    if haller:
        s = re.sub(r"\b(haller|heller)\w*", " ", s)
    s = re.sub(r"\bsant\s+andres", " ", s)
    toks, out, num, sign = s.split(), {}, [], 1
    i = 0
    while i < len(toks):
        w = toks[i]; unit = None
        two = " ".join(toks[i:i + 2])
        for u, rx in UNIT:
            if u == "wissd" and re.fullmatch(rx, two):
                unit = u; i += 1; break
            if re.fullmatch(rx, w) and not (w in ("d", "s") and not num):
                unit = u; break
        if unit:
            n = number(num) if num else None
            if n is None and not num and unit in ("ort",):
                n = 1
            if n is not None:
                out[unit] = out.get(unit, 0) + sign * n
            num, sign = [], 1
        elif w == "minus":
            sign = -1
            if num:
                return {}
        elif numerals(w) is not None:
            num.append(w)
        elif w in ("berner", "bassell", "basell", "bern", "beren", "bernn", "strosburger", "strossburger", "baslermuntz", "dick", "dicken", "gut", "guter", "postulatus", "god", "clein", "und", "unnd", "an", "in", "gold", "golt", "muntz", "müntz", "basel", "basler", "o"):
            pass
        else:
            num = []
        i += 1
    if out.get("ort"):                                # a quarter of a gulden
        out["gulden"] = out.get("gulden", 0) + out.pop("ort") / 4
    if any(u in out for u in ("lib", "ß", "d")):
        v = out.pop("lib", 0) * 240 + out.pop("ß", 0) * 12 + out.pop("d", 0)
        out["haller" if haller else "d"] = v          # pounds in Haller money are not Basel pounds
    return out


if __name__ == "__main__":
    T = {"ij lib xiij ß iiij d": {"d": 640}, "viij gulden": {"gulden": 8}, "xiiij lib viiij ß": {"d": 3468}, "jcxxij lib": {"d": 29280}, "iijcxvij lib": {"d": 76080}, "vc lib": {"d": 120000}, "xviij½ ß": {"d": 222},
         "xlm ijc gulden": {"gulden": 40200}, "xvm viijc v gulden": {"gulden": 15805}, "xxxixm vjc xxiij guldin": {"gulden": 39623}, "ix lib": {"d": 2160}, "x ß minus ij d": {"d": 118}, "iiijc lxix lib": {"d": 112560},
         "vj blancken": {"blancken": 6}, "ein gulden": {"gulden": 1}, "jm lviij lib": {"d": 253920}, "j gulden j ort": {"gulden": 1.25}, "xx d": {"d": 20}, "ij m lib": {"d": 480000}, "c lxxviij gulden": {"gulden": 178}, "viij lib 1 ß viij d": {"d": 1940}, "viii Bern blaphart": {"plappart": 8}, "x wiß d": {"wissd": 10}, "xxii. Bern blaphart": {"plappart": 22}, "ii Bernbl": {"plappart": 2}, "ij phunt": {"d": 480}, "xv½ ß": {"d": 186}, "Sechstusend unnd Sechs gulden in gold": {"gulden": 6006}, "zwey hundert zwentzig unnd funff gulden": {"gulden": 225}, "Einilff hundert gulden in gold": {"gulden": 1100}, "zwey tusend druhundert gulden": {"gulden": 2300}, "xl und iiii hundert gulden": {"gulden": 440}, "iijc und xc guldin": {"gulden": 390}, "Sechstusent gulden in dicken plapphartten": {"gulden": 6000}, "viertzig tusent unnd zweyhundert gulden": {"gulden": 40200}, "ix c lxij lib": {"d": 962*240}, "xiiijm c lxxvij lib": {"d": 14177*240}, "lxxxviiij lib": {"d": 89 * 240}}
    bad = [(k, parse(k), v) for k, v in T.items() if parse(k) != v]
    print(len(T) - len(bad), "of", len(T), "right", bad)
