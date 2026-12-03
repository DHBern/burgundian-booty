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


UNIT = [("lib", r"libr?|lb|℔|pfund|pf|lip|pfd"), ("ß", r"ß|sch(?:illing)?|sol|s"), ("d", r"d|₰|dn|pfennig|pfenning|phenning|den"), ("gulden", r"gulden?|guldin|guld|gl|gld|fl|fr|rinsch|gulten"),
        ("plappart", r"(?:basel|bern|basler|strosburger|dicke?n?)?\s?-?(?:d[iy]cke?n?)?(?:pla|bla|plo|ber[ae]npla|bernbla|berenpla)p{1,2}h?[ae]?r?t?(?:en|er)?"), ("blancken", r"blan[ck]+en?|blang?ken"), ("rappen", r"rap{1,2}en"), ("krützer", r"kr[uüv]i?t?z?er|crutzer|kriutzer|creutzer"),
        ("haller", r"haller|heller|hallern"), ("kronen", r"kronen?|cronen?"), ("ort", r"ort"), ("wissd", r"wi[sß]+\s?d|wissd|weisspfennig|wisspfennig"), ("dukaten", r"dug?gaten|ducaten|dukaten"), ("mark", r"marck|mark|march"), ("lot", r"lott?")]
NUM = r"(?:\d+|[ijvxlcmyÿ]+)"


def number(words):
    """['ij', 'm', 'iijc', 'xx'] -> 2320; None when a word is no number"""
    t = 0
    for w in words:
        if w in ("½", "+", "halb", "halben", "halber"):
            t += .5; continue
        half = w.endswith(("½", "+")); w = w.rstrip("½+")
        if not w and half:
            t += .5; continue
        v = int(w) if w.isdigit() else roman(w)
        if v is None:
            return None
        if w in ("m", "c") and 0 < t < 1000 and t == int(t):
            t = t * v if w == "m" else t // 1000 * 1000 + (t % 1000) * 100 if t % 1000 < 20 else t + v
        elif w == "c" and t >= 1000 and 0 < t % 1000 < 20:
            t = t - t % 1000 + (t % 1000) * 100
        else:
            t += v
        if half:
            t += .5
    return t


WORDS = {"ein": 1, "eins": 1, "einen": 1, "eim": 1, "einem": 1, "zwen": 2, "zwo": 2, "zwei": 2, "zwein": 2, "zwoey": 2, "drij": 3, "drye": 3, "dry": 3, "dru": 3, "vier": 4, "funff": 5, "sechs": 6, "syben": 7, "siben": 7, "acht": 8, "nun": 9, "zehen": 10, "hundert": 100, "tusent": 1000,
         "funffhundert": 500, "tusend": 1000, "zwoelff": 12, "zwelff": 12, "viertzig": 40, "drissig": 30, "zwentzig": 20, "sechtzig": 60, "eilff": 11, "einliff": 11, "ailiffhundert": 1100}


def parse(s):
    """-> {unit: value} with lib, ß and d joined to pence under "d"; {} when nothing could be read"""
    s = re.sub(r"\[\[|\]\]|\(|\)|[.,:;·]", " ", (s or "").lower()).replace("-\n", "").replace("\n", " ")
    s = re.sub(r"\b(minus|minder|minre|min|on|one)\b", " minus ", s)
    s = re.sub(r"(\d)\s*½", r"\1½", s)
    s = re.sub(r"([ijvxlcm0-9½+])(ß|℔)", r"\1 \2", s); s = re.sub(r"\b([ijvxlcm]+)(lib|fl|gl)\b", r"\1 \2", s)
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
        elif w in WORDS:
            num.append(str(WORDS[w]))
            if len(num) > 1 and num[-1] in ("100", "1000"):
                num = [str(int(number(num[:-1]) * WORDS[w]))]
        elif re.fullmatch(NUM + r"[½+]?|½|\+|halb(en|er)?", w):
            num.append(w)
        elif w in ("und", "unnd", "an", "in", "gold", "golt", "muntz", "müntz", "basel", "basler", "o"):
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
         "vj blancken": {"blancken": 6}, "ein gulden": {"gulden": 1}, "jm lviij lib": {"d": 253920}, "j gulden j ort": {"gulden": 1.25}, "xx d": {"d": 20}, "ij m lib": {"d": 480000}, "c lxxviij gulden": {"gulden": 178}, "viij lib 1 ß viij d": {"d": 1940}, "lxxxviiij lib": {"d": 89 * 240}}
    bad = [(k, parse(k), v) for k, v in T.items() if parse(k) != v]
    print(len(T) - len(bad), "of", len(T), "right", bad)
