"""Spoken English for any glosses, with no language-model key.

Grammar signs decide the shape of the sentence. Every other gloss is a word, so a café
order, a stadium and a clinic use the same patterns. English in the other direction
becomes the same glosses, which is what a sign can show.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# lemma -> S state, R result (past), D direction, E event, A action, Q request
_VERBS: dict[str, str] = {
    "want": "Q", "need": "Q", "like": "S", "love": "S", "hate": "S", "have": "S",
    "know": "S", "understand": "S", "see": "S", "hear": "S", "feel": "S", "think": "S",
    "believe": "S", "mean": "S", "remember": "S", "cost": "S", "forget": "R",
    "go": "D", "come": "D", "walk": "D", "run": "D", "drive": "D", "travel": "D",
    "return": "D", "move": "D", "arrive": "R", "leave": "R", "stay": "A", "live": "A",
    "play": "A", "watch": "A", "look": "A", "listen": "A", "work": "A", "eat": "A",
    "drink": "A", "sit": "A", "stand": "A", "wait": "A", "help": "A", "talk": "A",
    "speak": "A", "try": "A", "use": "A", "read": "A", "write": "A", "call": "A",
    "take": "A", "make": "A", "do": "A", "cook": "A", "order": "A", "bring": "A",
    "learn": "A", "teach": "A", "study": "A", "practice": "A", "change": "A",
    "hold": "A", "keep": "A", "show": "A", "visit": "A", "sleep": "A", "wake": "A",
    "turn": "A", "continue": "A", "let": "A", "put": "A",
    "say": "R", "tell": "R", "ask": "R", "give": "R", "get": "R", "meet": "R",
    "find": "R", "buy": "R", "pay": "R", "score": "R", "win": "R", "lose": "R",
    "miss": "R", "catch": "R", "send": "R", "happen": "R", "break": "R", "spend": "R",
    "build": "R", "choose": "R", "sell": "R", "become": "R",
    "start": "E", "begin": "E", "stop": "E", "end": "E", "finish": "E",
    "open": "E", "close": "E", "hurt": "S",
}
_IRREGULAR_PAST = {
    "go": "went", "come": "came", "have": "had", "see": "saw", "buy": "bought",
    "pay": "paid", "win": "won", "lose": "lost", "feel": "felt", "get": "got",
    "make": "made", "tell": "told", "say": "said", "give": "gave", "take": "took",
    "find": "found", "meet": "met", "leave": "left", "eat": "ate", "drink": "drank",
    "run": "ran", "sit": "sat", "stand": "stood", "speak": "spoke", "know": "knew",
    "think": "thought", "understand": "understood", "bring": "brought", "catch": "caught",
    "teach": "taught", "send": "sent", "spend": "spent", "build": "built", "drive": "drove",
    "hurt": "hurt", "cost": "cost", "put": "put", "let": "let", "hit": "hit", "read": "read",
    "become": "became", "begin": "began", "break": "broke", "choose": "chose",
    "forget": "forgot", "hear": "heard", "keep": "kept", "mean": "meant", "sell": "sold",
    "sleep": "slept", "wake": "woke", "write": "wrote", "be": "was",
}
_SURFACE = {
    "went": ("go", "past"), "gone": ("go", "past"), "came": ("come", "past"),
    "saw": ("see", "past"), "seen": ("see", "past"), "bought": ("buy", "past"),
    "paid": ("pay", "past"), "won": ("win", "past"), "lost": ("lose", "past"),
    "felt": ("feel", "past"), "got": ("get", "past"), "made": ("make", "past"),
    "told": ("tell", "past"), "said": ("say", "past"), "gave": ("give", "past"),
    "took": ("take", "past"), "found": ("find", "past"), "met": ("meet", "past"),
    "left": ("leave", "past"), "ate": ("eat", "past"), "drank": ("drink", "past"),
    "ran": ("run", "past"), "sat": ("sit", "past"), "stood": ("stand", "past"),
    "spoke": ("speak", "past"), "knew": ("know", "past"), "thought": ("think", "past"),
    "understood": ("understand", "past"), "brought": ("bring", "past"),
    "caught": ("catch", "past"), "taught": ("teach", "past"), "sent": ("send", "past"),
    "spent": ("spend", "past"), "built": ("build", "past"), "drove": ("drive", "past"),
    "forgot": ("forget", "past"), "heard": ("hear", "past"), "kept": ("keep", "past"),
    "meant": ("mean", "past"), "sold": ("sell", "past"), "slept": ("sleep", "past"),
    "woke": ("wake", "past"), "wrote": ("write", "past"), "became": ("become", "past"),
    "began": ("begin", "past"), "broke": ("break", "past"), "chose": ("choose", "past"),
    "going": ("go", "prog"), "coming": ("come", "prog"), "doing": ("do", "prog"),
    "having": ("have", "prog"), "being": ("be", "prog"), "goes": ("go", None),
    "does": ("do", None), "has": ("have", None),
}

_ADJECTIVES = {
    "good", "bad", "ready", "sick", "late", "early", "tired", "hungry", "thirsty",
    "happy", "sad", "angry", "sorry", "busy", "fine", "hot", "cold", "warm", "big",
    "small", "new", "old", "full", "empty", "free", "closed", "open", "expensive",
    "cheap", "nice", "great", "terrible", "fast", "slow", "hard", "easy", "right",
    "wrong", "same", "different", "better", "best", "available", "delicious", "ok",
    "okay", "scared", "bored", "nervous", "hurt", "finished", "done",
}
_PERSON_ADJ = {
    "sick", "tired", "hungry", "thirsty", "happy", "sad", "angry", "sorry", "busy",
    "scared", "bored", "nervous", "fine", "hurt",
}
_BODY = {
    "head", "stomach", "back", "arm", "leg", "hand", "foot", "eye", "ear", "tooth",
    "neck", "chest", "heart", "throat", "knee", "shoulder", "finger",
}
_ROLES = {
    "doctor", "nurse", "student", "teacher", "friend", "player", "driver", "cook",
    "waiter", "customer", "manager",
}
_MASS = {
    "water", "milk", "money", "time", "help", "information", "bread", "rice", "food",
    "work", "traffic", "music", "advice", "sugar", "juice", "soup", "coffee", "tea",
    "beer", "wine", "football", "soccer", "tennis", "basketball", "hockey", "pain",
}
_BARE = {"football", "soccer", "tennis", "basketball", "hockey", "chess", "music"}
_DRINK_A = {"coffee", "tea", "juice", "beer", "wine", "latte", "espresso", "cappuccino"}
_DRINK_SOME = {"water", "milk", "soup"}
_DEFINITE = {"match", "game", "movie", "train", "bus", "team", "score"}
_PLACE = {
    "pharmacy", "stadium", "hospital", "doctor", "shop", "store", "station", "airport",
    "park", "school", "office", "home", "work", "city", "street", "cafe", "café",
    "bank", "hotel", "museum", "kitchen", "bathroom", "toilet",
}
_BARE_PLACE = {"home", "here", "there"}
_INDEF = {"something", "someone", "anything", "nothing", "everything", "somebody", "anybody"}
_WHAT_THE = {"score", "time", "problem", "news", "plan", "price", "result"}

_PRON = {"ME": "I", "I": "I", "YOU": "you", "WE": "we", "THEY": "they", "HE": "he", "SHE": "she", "IT": "it"}
_OBJ = {"I": "me", "you": "you", "we": "us", "they": "them", "he": "him", "she": "her", "it": "it"}
_POSS = {"I": "my", "you": "your", "we": "our", "they": "their", "he": "his", "she": "her", "it": "its"}
_BE = {
    "I": "I'm", "you": "You're", "we": "We're", "they": "They're", "he": "He's", "she": "She's", "it": "It's",
}
_BE_NOT = {
    "I": "I'm not", "you": "You're not", "we": "We're not", "they": "They're not",
    "he": "He's not", "she": "She's not", "it": "It's not",
}
_WILL = {"I": "I'll", "you": "You'll", "we": "We'll", "they": "They'll", "he": "He'll", "she": "She'll", "it": "It'll"}
_WOULD = {"I": "I'd", "you": "You'd", "we": "We'd", "they": "They'd", "he": "He'd", "she": "She'd", "it": "It'd"}
_NUM = {
    "ZERO": "zero", "ONE": "one", "TWO": "two", "THREE": "three", "FOUR": "four", "FIVE": "five",
    "SIX": "six", "SEVEN": "seven", "EIGHT": "eight", "NINE": "nine", "TEN": "ten",
    "TWENTY": "twenty", "THIRTY": "thirty", "HUNDRED": "hundred",
}
_PREP = {"TO": "to", "FROM": "from", "IN": "in", "ON": "on", "AT": "at", "WITH": "with", "FOR": "for", "ABOUT": "about", "OF": "of"}
_WH = {"WHAT": "What", "WHERE": "Where", "WHEN": "When", "WHO": "Who", "WHY": "Why", "HOW": "How", "WHICH": "Which"}
_ADV = {"NOW": "now", "TODAY": "today", "YESTERDAY": "yesterday", "TOMORROW": "tomorrow", "LATER": "later", "SOON": "soon", "AGAIN": "again"}
_CONJ = {"AND": "and", "OR": "or", "BUT": "but"}
_INTENS = {"VERY": "very", "REALLY": "really", "SO": "so", "TOO": "too"}

_WORDS = {
    "hi": "HELLO", "hello": "HELLO", "hey": "HELLO", "thanks": "THANK-YOU", "thank": "THANK-YOU",
    "please": "PLEASE", "yes": "YES", "yeah": "YES", "yep": "YES", "no": "NO", "not": "NO",
    "i": "ME", "me": "ME", "my": "ME", "you": "YOU", "your": "YOU", "we": "WE", "our": "WE",
    "us": "WE", "they": "THEY", "them": "THEY", "their": "THEY", "he": "HE", "him": "HE",
    "his": "HE", "she": "SHE", "her": "SHE", "it": "IT", "its": "IT",
    "want": "WANT", "need": "NEED", "like": "LIKE", "love": "LOVE", "hate": "HATE",
    "name": "NAME", "what": "WHAT", "where": "WHERE", "when": "WHEN", "who": "WHO",
    "why": "WHY", "how": "HOW", "which": "WHICH", "ready": "READY", "wait": "WAIT",
    "bye": "BYE", "goodbye": "BYE", "sorry": "SORRY", "and": "AND", "or": "OR", "but": "BUT",
    "to": "TO", "from": "FROM", "in": "IN", "on": "ON", "at": "AT", "with": "WITH",
    "for": "FOR", "about": "ABOUT", "of": "OF", "else": "ELSE", "can": "CAN", "must": "MUST",
    "should": "SHOULD", "will": "WILL", "would": "WOULD",
    **{n.lower(): n for n in _NUM},
    **{a: a.upper() for a in _ADV.values()},
    **{a: a.upper() for a in _ADJECTIVES if a not in {"ok", "okay"}},
    "okay": "OK", "ok": "OK",
}
_SKIP = {
    "a", "an", "the", "am", "is", "are", "be", "do", "does", "just", "well", "oh", "um", "uh",
    "sure", "okay", "ok", "that", "this", "of",
}
_CONTRACTION = {
    "i'm": [("i", False, False)], "i'd": [("i", False, False), ("would", False, False)],
    "i'll": [("i", False, False), ("will", False, False)], "i've": [("i", False, False), ("have", False, False)],
    "you're": [("you", False, False)], "you'd": [("you", False, False), ("would", False, False)],
    "you'll": [("you", False, False), ("will", False, False)], "we're": [("we", False, False)],
    "we'll": [("we", False, False), ("will", False, False)], "they're": [("they", False, False)],
    "they'll": [("they", False, False), ("will", False, False)], "he's": [("he", False, False)],
    "she's": [("she", False, False)], "it's": [("it", False, False)],
    "what's": [("what", False, False)], "where's": [("where", False, False)],
    "when's": [("when", False, False)], "how's": [("how", False, False)], "who's": [("who", False, False)],
    "don't": [("not", True, False)], "dont": [("not", True, False)], "doesn't": [("not", True, False)],
    "didn't": [("not", True, True)], "can't": [("can", True, False)], "cannot": [("can", True, False)],
    "won't": [("will", True, True)], "isn't": [("not", True, False)], "aren't": [("not", True, False)],
    "wasn't": [("not", True, True)], "weren't": [("not", True, True)],
}


@dataclass
class Tok:
    kind: str
    text: str
    intens: str = ""


@dataclass
class NP:
    mods: list[str] = field(default_factory=list)
    nouns: list[str] = field(default_factory=list)
    number: str | None = None
    post: str = ""
    conj: str | None = None
    pronoun: str | None = None

    @property
    def head(self) -> str:
        return self.nouns[-1] if self.nouns else ""

    @property
    def plural(self) -> bool:
        return self.number not in (None, "one", "zero")


@dataclass
class Subj:
    text: str
    who: str
    pronoun: bool
    plural: bool


def compose_glosses(glosses: list[str]) -> str:
    """One spoken utterance. Empty in, empty out."""
    items = [g.strip().upper().replace(" ", "-") for g in glosses if g and g.strip()]
    if not items:
        return ""
    hello = "HELLO" in items
    thanks = "THANK-YOU" in items
    bye = "BYE" in items
    yes = "YES" in items
    please = "PLEASE" in items
    core = [g for g in items if g not in {"HELLO", "THANK-YOU", "BYE", "YES", "PLEASE"}]
    sorry = "SORRY" in core and any(g != "SORRY" for g in core)
    if sorry:
        core = [g for g in core if g != "SORRY"]
    sentence = _clause(core, please) if core else ""
    if sentence == "No." and thanks:
        sentence = "No, thank you."
        thanks = False
    parts: list[str] = []
    if hello:
        parts.append("Hi!")
    if sorry:
        parts.append("Sorry.")
    if yes:
        parts.append("Yes.")
    if sentence:
        parts.append(sentence)
    if thanks:
        parts.append("Thank you.")
    if bye:
        parts.append("Bye.")
    return " ".join(parts)


def to_glosses(text: str) -> list[str]:
    """English sentence to glosses. Unknown words stay as one gloss each."""
    raw = re.findall(r"[A-Za-z']+", text)
    pieces: list[tuple[str, bool, bool]] = []
    for word in raw:
        pieces.extend(_CONTRACTION.get(word.lower(), [(word.lower(), False, False)]))
    merged: list[tuple[str, bool, bool] | str] = []
    i = 0
    while i < len(pieces):
        word = pieces[i][0]
        nxt = pieces[i + 1][0] if i + 1 < len(pieces) else ""
        if word == "thank" and nxt == "you":
            merged.append("THANK-YOU")
            i += 2
            continue
        if word == "how" and nxt == "much":
            merged.append("HOW-MUCH")
            i += 2
            continue
        merged.append(pieces[i])
        i += 1

    out: list[str] = []
    past = False
    i = 0
    while i < len(merged):
        item = merged[i]
        if isinstance(item, str):
            out.append(item)
            i += 1
            continue
        word, neg, was_past = item
        if was_past:
            past = True
        if neg and (not out or out[-1] != "NO"):
            out.append("NO")
        if word in {"not", "no"}:
            i += 1
            continue
        nxt = _next_word(merged, i + 1)
        if word in {"was", "were"}:
            past = True
            i += 1
            continue
        if word == "would" and nxt == "like":
            i += 1
            continue
        if word == "did" and nxt and _stem(nxt):
            past = True
            i += 1
            continue
        if word == "to" and nxt and _stem(nxt):
            i += 1
            continue
        if word == "going" and nxt == "to":
            after = _next_word(merged, i + 2)
            if after and _stem(after):
                out.append("WILL")
                i += 2
                continue
        if word in _SKIP or word in {"am", "is", "are", "be", "do", "does"}:
            i += 1
            continue
        gloss, tense = _as_gloss(word, nxt, _prev_word(merged, i))
        if word == "like" and i > 0 and _prev_word(merged, i) == "would":
            gloss = "WANT"
        if tense == "past":
            past = True
        if past and _is_verb_gloss(gloss):
            out.append("FINISH")
            past = False
        out.append(gloss)
        i += 1
    return out


def _clause(glosses: list[str], please: bool) -> str:
    meta, tokens = _scan(glosses)
    if not tokens and not meta["wh"]:
        if meta["neg"]:
            return "No."
        return ""
    sentence = _dispatch(meta, tokens)
    if not sentence:
        return ""
    if meta["adverbs"]:
        sentence = sentence.rstrip(".?")
        sentence = f"{sentence} {' '.join(meta['adverbs'])}"
        sentence += "?" if meta["wh"] or meta["front"] else "."
    if please and "please" not in sentence.lower():
        sentence = sentence.rstrip(".?") + ", please" + ("?" if sentence.endswith("?") else ".")
    return _cap(sentence)


def _scan(glosses: list[str]) -> tuple[dict, list[Tok]]:
    meta: dict = {"neg": False, "never": False, "wh": None, "modal": None, "front": False, "past": False, "future": False, "adverbs": []}
    raw: list[str] = []
    for i, gloss in enumerate(glosses):
        nxt = glosses[i + 1] if i + 1 < len(glosses) else ""
        if gloss in {"NO", "NOT"}:
            meta["neg"] = True
            continue
        if gloss == "NEVER":
            meta["neg"] = True
            meta["never"] = True
            continue
        if gloss in {"FINISH", "PAST"} and any(g.lower() in _VERBS for g in glosses[i + 1:]):
            meta["past"] = True
            continue
        if gloss in {"WILL", "FUTURE"} and any(_verbish(g) for g in glosses[i + 1:]):
            meta["future"] = True
            if not raw:
                meta["front"] = True
            continue
        if gloss == "WOULD" and any(_verbish(g) for g in glosses[i + 1:]):
            meta["modal"] = "would"
            if not raw:
                meta["front"] = True
            continue
        if gloss in {"CAN", "MUST", "SHOULD"}:
            meta["modal"] = gloss.lower()
            if not any(r in _PRON for r in raw):
                meta["front"] = True
            continue
        if gloss == "HOW-MUCH":
            meta["wh"] = "HOW-MUCH"
            continue
        if gloss in _WH:
            meta["wh"] = gloss
            continue
        if gloss in _ADV:
            meta["adverbs"].append(_ADV[gloss])
            if gloss == "YESTERDAY":
                meta["past"] = True
            elif gloss in {"TOMORROW", "LATER", "SOON"} and not meta["past"]:
                meta["future"] = True
            continue
        if gloss == "PAIN":
            raw.append("HURT")
            continue
        raw.append(gloss)
    tokens = [_token(g, raw[i + 1] if i + 1 < len(raw) else "") for i, g in enumerate(raw)]
    folded: list[Tok] = []
    for i, tok in enumerate(tokens):
        if tok.kind == "intens" and i + 1 < len(tokens) and tokens[i + 1].kind == "adj":
            tokens[i + 1].intens = tok.text
            continue
        folded.append(tok)
    return meta, folded


def _verbish(gloss: str) -> bool:
    return gloss.lower() in _VERBS or gloss in {"OPEN", "CLOSE", "HURT", "NAME", "WAIT"}


def _token(gloss: str, nxt: str) -> Tok:
    if gloss in _PRON:
        return Tok("pron", _PRON[gloss])
    if gloss in _NUM:
        return Tok("num", _NUM[gloss])
    if gloss in _PREP:
        return Tok("prep", _PREP[gloss])
    if gloss in _CONJ:
        return Tok("conj", _CONJ[gloss])
    if gloss in _INTENS:
        return Tok("intens", _INTENS[gloss])
    if gloss == "ELSE":
        return Tok("post", "else")
    if gloss == "NAME":
        return Tok("name", "name")
    low = gloss.lower().replace("-", " ")
    verb = low in _VERBS
    adj = low in _ADJECTIVES or gloss in {"OPEN", "CLOSE"}
    if verb and adj or gloss in {"OPEN", "CLOSE", "HURT"}:
        kind = "verb" if nxt and nxt not in _PREP and nxt not in _CONJ and nxt not in _PRON and (
            nxt in _NUM or nxt.lower().replace("-", " ") not in _ADJECTIVES
        ) and nxt not in {"READY", "GOOD", "SICK"} else "adj"
        if gloss == "HURT" and not nxt:
            kind = "adj"
        text = {"CLOSE": "closed", "OPEN": "open", "HURT": "hurt"}.get(gloss, low) if kind == "adj" else low
        return Tok(kind, text)
    if adj and not verb:
        return Tok("adj", "okay" if low == "ok" else low)
    if verb:
        return Tok("verb", low)
    return Tok("noun", low)


def _dispatch(meta: dict, tokens: list[Tok]) -> str:
    if any(t.kind == "name" for t in tokens):
        named = _name_sentence(meta, tokens)
        if named:
            return named
    preps, rest = _pull_preps_clean(tokens)
    verbs = [t for t in rest if t.kind == "verb"]
    adjs = [t for t in rest if t.kind == "adj"]
    prons = [t.text for t in rest if t.kind == "pron"]
    hurt = _hurt_sentence(meta, rest, prons)
    if hurt:
        return hurt
    if not verbs and adjs:
        return _adjective_sentence(meta, rest, adjs, preps)
    if verbs:
        return _verb_sentence(meta, rest, verbs, preps)
    if preps and (prons or any(t.kind == "noun" for t in rest)):
        return _prep_sentence(meta, prons, preps)
    return _noun_sentence(meta, rest, preps)


def _name_sentence(meta: dict, tokens: list[Tok]) -> str:
    who = "my" if "I" in [t.text for t in tokens if t.kind == "pron"] and "you" not in [t.text for t in tokens if t.kind == "pron"] else "your"
    if any(t.text == "I" for t in tokens if t.kind == "pron") and not any(t.text == "you" for t in tokens if t.kind == "pron"):
        who = "my"
    elif any(t.text == "you" for t in tokens if t.kind == "pron"):
        who = "your"
    names = [t.text.title() for t in tokens if t.kind == "noun"]
    if meta["wh"] == "WHAT" or not names:
        if names and meta["wh"] != "WHAT":
            return f"My name is {' '.join(names)}." if who == "my" else f"Your name is {' '.join(names)}."
        return f"What's {who} name?"
    owner = "My" if who == "my" else "Your"
    return f"{owner} name is {' '.join(names)}."


def _pull_preps_clean(tokens: list[Tok]) -> tuple[list[tuple[str, NP]], list[Tok]]:
    preps: list[tuple[str, NP]] = []
    rest: list[Tok] = []
    i = 0
    while i < len(tokens):
        if tokens[i].kind == "prep":
            prep = tokens[i].text
            np, i = _read_np(tokens, i + 1)
            preps.append((prep, np))
            continue
        rest.append(tokens[i])
        i += 1
    return preps, rest


def _hurt_sentence(meta: dict, tokens: list[Tok], prons: list[str]) -> str:
    if not any(t.text == "hurt" for t in tokens):
        return ""
    body = next((t.text for t in tokens if t.kind == "noun" and t.text in _BODY), "")
    you = "you" in prons and "I" not in prons
    if body:
        owner = "Your" if you else "My"
        return f"{owner} {body} doesn't hurt." if meta["neg"] else f"{owner} {body} hurts."
    if prons:
        who = "you" if you else prons[0]
        return _copula_only(meta, Subj(who, who, True, who in {"you", "we", "they"}), "hurt", "")
    return "It doesn't hurt." if meta["neg"] else "It hurts."


def _adjective_sentence(meta: dict, tokens: list[Tok], adjs: list[Tok], preps: list[tuple[str, NP]]) -> str:
    adj = adjs[-1]
    before = tokens[: tokens.index(adj)]
    after = [t for t in tokens[tokens.index(adj) + 1:] if t.kind == "noun"]
    prons = [t.text for t in before if t.kind == "pron"]
    nps = _nps([t for t in before if t.kind in {"num", "adj", "noun", "conj", "post"}])
    if any(t.text == "hurt" for t in adjs):
        body = next((np.head for np in nps if np.head in _BODY), "")
        if body or not prons:
            owner = "your" if "you" in prons and "I" not in prons else "my"
            if not body:
                return _copula_only(meta, Subj(_BE.get(prons[0], "I") if prons else "I", prons[0] if prons else "I", True, False), "hurt", "")
            hurt = f"{_cap(owner)} {body} doesn't hurt." if meta["neg"] else f"{_cap(owner)} {body} hurts."
            return hurt
    if not prons and not nps:
        if adj.text in _PERSON_ADJ:
            subj = Subj("I", "I", True, False)
        elif adj.text == "ready":
            return "It isn't ready." if meta["neg"] else "It's ready."
        else:
            word = _intens(adj)
            return f"That isn't {word}." if meta["neg"] else f"That's {word}."
    elif prons and nps:
        who = prons[0]
        np = nps[0]
        np_text = _np_text(np, "bare")
        subj = Subj(f"{_POSS[who]} {np_text}", "they" if np.plural else "it", False, np.plural)
    elif prons:
        who = "you" if "you" in prons and "I" not in prons else prons[0]
        subj = Subj(who, who, True, who in {"you", "we", "they"})
    else:
        np = nps[0]
        subj = Subj(_np_text(np, "subject"), "they" if np.plural else "it", False, np.plural)
    word = _intens(adj)
    tail = _prep_tail(preps)
    if meta["wh"]:
        wh = _WH.get(meta["wh"], "How")
        if subj.pronoun:
            be = {"I": "am I", "you": "are you", "we": "are we", "they": "are they", "he": "is he", "she": "is she", "it": "is it"}[subj.who]
            return f"{wh} {be} {word}?"
        be = "are" if subj.plural else "is"
        return f"{wh} {be} {subj.text} {word}?"
    end = ", " + " ".join(w.text.title() for w in after) if after else ""
    core = _copula_only(meta, subj, word, tail)
    if end:
        core = core.rstrip(".") + end + "."
    return core


def _verb_sentence(meta: dict, tokens: list[Tok], verbs: list[Tok], preps: list[tuple[str, NP]]) -> str:
    verb = verbs[0]
    complement = verbs[1] if len(verbs) > 1 and verb.text in {"want", "need", "like", "love", "hate", "try"} else None
    main_at = tokens.index(verb)
    before = tokens[:main_at]
    after = tokens[main_at + 1:]
    if complement:
        comp_at = after.index(complement) if complement in after else 0
        between = after[:comp_at]
        after = after[comp_at + 1:]
    else:
        between = []
    prons_before = [t.text for t in before if t.kind == "pron"]
    prons_after = [t.text for t in after if t.kind == "pron"]
    nouns_before = _nps([t for t in before if t.kind in {"num", "adj", "noun", "conj", "post"}])
    nouns_mid = _nps([t for t in between if t.kind in {"num", "adj", "noun", "conj", "post"}])
    nouns_after = _nps([t for t in after if t.kind in {"num", "adj", "noun", "conj", "post"}])
    adjs_after = [t for t in after if t.kind == "adj"]
    tag = _VERBS.get(verb.text, "A")
    objects = nouns_before + nouns_mid + nouns_after
    obj_prons = prons_after
    if len(prons_before) >= 2:
        subject_who = prons_before[0]
        obj_prons = prons_before[1:] + obj_prons
        objects = nouns_before + objects
        nouns_before = []
    elif prons_before:
        subject_who = prons_before[0]
        objects = nouns_before + nouns_mid + nouns_after
        nouns_before = []
    elif tag == "E" and nouns_before and not nouns_after and not nouns_mid:
        head = nouns_before[0]
        subj = Subj(_np_text(head, "subject"), "they" if head.plural else "it", False, head.plural)
        subject_who = ""
        objects = []
    else:
        subject_who = "I"
        subj = Subj("I", "I", True, False)
        objects = nouns_before + nouns_mid + nouns_after
    if subject_who:
        subj = Subj(subject_who, subject_who, True, subject_who in {"you", "we", "they"})
    if verb.text in {"open", "close"} and not objects and not obj_prons and not subj.pronoun:
        word = "open" if verb.text == "open" else "closed"
        return _copula_only(meta, subj, word, _prep_tail(preps))
    if verb.text == "finish" and not objects and not complement:
        if subj.pronoun:
            return _copula_only(meta, subj, "done", "")
        return _copula_only(meta, subj, "", "").rstrip(".") + " is over." if False else _over(subj)
    if verb.text == "wait" and (not prons_before or subject_who == "you") and not objects and not obj_prons:
        return "Please wait a moment."
    if verb.text == "hurt" and subj.pronoun and not objects:
        return _copula_only(meta, subj, "hurt", "")
    tense = _tense(meta, tag)
    wh = meta["wh"]
    if wh == "WHAT" and verb.text == "score" and not objects and not obj_prons:
        return "What's the score?"
    if wh == "WHAT" and verb.text == "want" and not objects and not complement and not obj_prons:
        who = "I" if subj.who == "I" and prons_before else "you"
        return "What would I like?" if who == "I" else "What would you like?"
    if wh == "WHAT" and verb.text == "happen":
        return "What's happening?" if tense == "progressive" else "What happened?"
    if wh == "HOW" and verb.text == "feel" and subj.pronoun:
        return _how_feel(subj, meta["neg"])
    feel_adj = adjs_after[0].text if verb.text in {"feel", "look"} and adjs_after else ""
    obj_text = _join_objects(objects, obj_prons, tag, tense, meta, verb.text)
    if complement:
        comp_tag = _VERBS.get(complement.text, "A")
        comp_nps = _nps([t for t in after if t.kind in {"num", "adj", "noun", "conj", "post"}])
        comp_np = _join_objects(comp_nps, [], comp_tag, "present", meta, complement.text)
        if comp_tag == "D":
            movement = _direction_phrase(comp_np, preps)
            tail = f" to {complement.text} {movement}".strip()
        else:
            tail = f"to {complement.text}" + (f" {comp_np}" if comp_np else "")
        core = _finite(subj, verb.text, "present", meta, "").rstrip(".") + " " + tail + "."
        return core
    dir_phrase = ""
    if tag == "D":
        dir_phrase = _direction_phrase(obj_text, preps)
        obj_text = ""
    extra_prep = _prep_tail(preps) if tag != "D" or not dir_phrase else ""
    predicate = " ".join(p for p in (obj_text, dir_phrase, extra_prep, feel_adj) if p)
    if meta["wh"] or meta["front"]:
        return _ask_verb(meta, subj, verb.text, tense, predicate)
    sentence = _finite(subj, verb.text, tense, meta, predicate)
    if (
        verb.text in {"want", "need"}
        and tense == "present"
        and not meta["neg"]
        and not complement
        and predicate
        and "please" not in sentence.lower()
    ):
        sentence = sentence.rstrip(".") + ", please."
    return sentence


def _over(subj: Subj) -> str:
    if subj.text in {"the match", "the game"}:
        return f"{_cap(subj.text)} is over."
    if subj.pronoun:
        return _copula_only({"neg": False, "never": False}, subj, "done", "")
    return f"{_cap(subj.text)} is over."


def _noun_sentence(meta: dict, tokens: list[Tok], preps: list[tuple[str, NP]]) -> str:
    prons = [t.text for t in tokens if t.kind == "pron"]
    nps = _nps([t for t in tokens if t.kind in {"num", "adj", "noun", "conj", "post"}])
    if meta["wh"]:
        return _wh_simple(meta, prons, nps)
    if not nps and prons:
        who = prons[0]
        if meta["neg"]:
            return "No."
        return f"It's {_OBJ[who]}."
    if len(prons) == 1 and len(nps) == 1 and nps[0].head in _ROLES and not nps[0].plural:
        subj = Subj(prons[0], prons[0], True, prons[0] in {"you", "we", "they"})
        return _copula_only(meta, subj, "", "") .rstrip(".") + f" {_article(nps[0].head)} {nps[0].head}."
    if prons == ["it"] and nps:
        return f"It's {_np_text(nps[0], 'object')}."
    if len(prons) == 1 and nps:
        poss = _POSS[prons[0]]
        return f"It's {poss} {_np_text(nps[0], 'bare')}."
    if not nps:
        return "No." if meta["neg"] else ""
    if len(nps) == 1 and (nps[0].head in _INDEF or nps[0].plural):
        text = _np_text(nps[0], "bare" if nps[0].head in _INDEF else "number")
        return _cap(text) + "."
    text = _np_text(nps[0], "object")
    return f"It's {text}."


def _prep_sentence(meta: dict, prons: list[str], preps: list[tuple[str, NP]]) -> str:
    who = prons[0] if prons else "I"
    if "you" in prons and "I" not in prons:
        who = "you"
    subj = Subj(who, who, True, who in {"you", "we", "they"})
    return _copula_only(meta, subj, "", _prep_tail(preps))


def _wh_simple(meta: dict, prons: list[str], nps: list[NP]) -> str:
    wh = meta["wh"]
    if wh == "HOW-MUCH":
        thing = _np_text(nps[0], "wh") if nps else "that"
        verb = "are" if nps and nps[0].plural else "is"
        return f"How much {verb} {thing}?"
    if wh == "HOW" and prons and not nps:
        who = "you" if "you" in prons else prons[0]
        be = {"I": "am I", "you": "are you", "we": "are we", "they": "are they", "he": "is he", "she": "is she", "it": "is it"}[who]
        return f"How {be}?"
    if wh == "WHAT" and prons and not nps:
        who = "you" if "you" in prons else prons[0]
        return f"What about {_OBJ[who]}?"
    if wh == "WHO" and prons and not nps:
        who = "you" if "you" in prons else prons[0]
        be = {"I": "am I", "you": "are you", "we": "are we", "they": "are they", "he": "is he", "she": "is she", "it": "is it"}[who]
        return f"Who {be}?"
    if wh == "WHAT" and nps and nps[0].head in _WHAT_THE:
        return f"What's {_np_text(nps[0], 'wh')}?"
    if not nps and prons:
        who = prons[0]
        return f"{_WH.get(wh, 'Where')} are {who}?" if who in {"you", "we", "they"} else f"{_WH.get(wh, 'Where')}'s {who}?"
    if nps:
        np = nps[0]
        shown = _np_text(np, "wh")
        if wh == "WHAT":
            return f"What about {shown}?"
        if np.plural:
            return f"{_WH[wh]} are {shown}?"
        if wh in _WH:
            return f"{_WH[wh]}'s {shown}?"
    return "What?"


def _copula_only(meta: dict, subj: Subj, adj: str, tail: str) -> str:
    never = " never" if meta["never"] else ""
    if subj.pronoun:
        head = (_BE_NOT if meta["neg"] and not meta["never"] else _BE)[subj.who]
        if meta["never"]:
            head = _BE[subj.who] + " never"
        body = " ".join(p for p in (adj, tail) if p)
        return f"{head}{(' ' + body) if body else ''}."
    be = "aren't" if subj.plural and meta["neg"] else "isn't" if meta["neg"] else "are" if subj.plural else "is"
    if meta["never"]:
        be = ("are" if subj.plural else "is") + " never"
    body = " ".join(p for p in (adj, tail) if p)
    return f"{_cap(subj.text)} {be}{(' ' + body) if body else ''}."


def _finite(subj: Subj, verb: str, tense: str, meta: dict, predicate: str) -> str:
    pred = f" {predicate}" if predicate else ""
    neg = meta["neg"] and not meta["never"]
    never = meta["never"]
    modal = meta["modal"]
    if verb == "want" and tense == "present" and not neg and not never and not modal and predicate and " to " not in f" {predicate}":
        head = _WOULD[subj.who] if subj.pronoun else f"{_cap(subj.text)} would"
        return f"{head} like{pred}."
    if modal == "would" and subj.pronoun:
        head = "wouldn't" if neg else _WOULD[subj.who]
        if neg:
            return f"{_cap(subj.who)} {head} {verb}{pred}."
        return f"{head} {verb}{pred}."
    if modal in {"can", "must", "should"}:
        word = modal if not neg else {"can": "can't", "must": "mustn't", "should": "shouldn't"}[modal]
        who = subj.text if not subj.pronoun else subj.who
        return f"{_cap(who)} {word} {verb}{pred}."
    if tense == "future":
        if subj.pronoun and not neg and not never:
            return f"{_WILL[subj.who]} {verb}{pred}."
        who = subj.who if subj.pronoun else subj.text
        aux = "won't" if neg else "will"
        if never:
            aux = "will never"
        return f"{_cap(who)} {aux} {verb}{pred}."
    if tense == "past":
        who = subj.who if subj.pronoun else subj.text
        if neg or never:
            extra = "never " if never else ""
            return f"{_cap(who)} didn't {extra}{verb}{pred}."
        return f"{_cap(who)} {_past(verb)}{pred}."
    if tense == "progressive":
        ing = _ing(verb)
        if subj.pronoun:
            head = _BE_NOT[subj.who] if neg else _BE[subj.who]
            if never:
                head = _BE[subj.who] + " never"
            return f"{head} {ing}{pred}."
        be = "aren't" if neg and subj.plural else "isn't" if neg else "are" if subj.plural else "is"
        if never:
            be = ("are" if subj.plural else "is") + " never"
        return f"{_cap(subj.text)} {be} {ing}{pred}."
    who = subj.who if subj.pronoun else subj.text
    third = not subj.plural and (not subj.pronoun or subj.who in {"he", "she", "it"})
    if neg or never:
        aux = "doesn't" if third else "don't"
        if never:
            aux = ("does" if third else "do") + " never"
        return f"{_cap(who)} {aux} {verb}{pred}."
    shown = _third(verb) if third else verb
    return f"{_cap(who)} {shown}{pred}."


def _ask_verb(meta: dict, subj: Subj, verb: str, tense: str, predicate: str) -> str:
    wh = _WH.get(meta["wh"] or "", "")
    pred = f" {predicate}" if predicate else ""
    neg = meta["neg"] and not meta["never"]
    who = subj.who if subj.pronoun else subj.text
    front = f"{wh} " if wh else ""
    if meta["modal"] in {"can", "must", "should"}:
        word = meta["modal"] if not neg else {"can": "can't", "must": "mustn't", "should": "shouldn't"}[meta["modal"]]
        return f"{front}{_cap(word) if not wh else word} {who} {verb}{pred}?".replace("  ", " ")
    if meta["modal"] == "would" or (verb == "want" and meta["front"]):
        return f"{front}Would {who} like{pred}?" if verb == "want" else f"{front}Would {who} {verb}{pred}?"
    if tense == "future" or meta["front"] and meta["future"]:
        aux = "won't" if neg else "will"
        return f"{front}{_cap(aux) if not wh else aux} {who} {verb}{pred}?"
    if tense == "past":
        aux = "didn't" if neg else "did"
        return f"{_cap(front + aux)} {who} {verb}{pred}?"
    if tense == "progressive":
        aux = _prog_aux(subj, neg, question=True)
        if subj.pronoun:
            return f"{front}{aux} {_ing(verb)}{pred}?"
        return f"{front}{aux} {who} {_ing(verb)}{pred}?"
    third = not subj.plural and (not subj.pronoun or subj.who in {"he", "she", "it"})
    aux = "doesn't" if neg and third else "don't" if neg else "does" if third else "do"
    return f"{front}{_cap(aux) if not wh else aux} {who} {verb}{pred}?"


def _prog_aux(subj: Subj, neg: bool, question: bool) -> str:
    if subj.pronoun:
        table = {
            "I": "aren't I" if neg else "am I",
            "you": "aren't you" if neg else "are you",
            "we": "aren't we" if neg else "are we",
            "they": "aren't they" if neg else "are they",
            "he": "isn't he" if neg else "is he",
            "she": "isn't she" if neg else "is she",
            "it": "isn't it" if neg else "is it",
        }
        return table[subj.who]
    if neg:
        return "aren't" if subj.plural else "isn't"
    return "are" if subj.plural else "is"


def _how_feel(subj: Subj, neg: bool) -> str:
    if subj.who == "I":
        return "How am I feeling?" if not neg else "How am I not feeling?"
    if subj.who == "you":
        return "How are you feeling?"
    return f"How is {subj.who} feeling?"


def _tense(meta: dict, tag: str) -> str:
    if meta["past"]:
        return "past"
    if meta["future"]:
        return "future"
    if "now" in meta["adverbs"]:
        return "progressive"
    if tag == "R":
        return "past"
    if tag in {"S", "Q"}:
        return "present"
    return "progressive"


def _join_objects(nps: list[NP], prons: list[str], tag: str, tense: str, meta: dict, verb: str) -> str:
    parts: list[str] = []
    request = verb in {"want", "need"} and tense == "present" and not meta["neg"]
    for np in nps:
        role = "request" if request else "like" if verb in {"like", "love", "hate", "play"} else "object"
        parts.append(_np_text(np, role))
    for who in prons:
        parts.append(_OBJ[who])
    if not parts:
        return ""
    if len(parts) == 2 and nps and nps[-1].conj:
        return f"{parts[0]} {nps[-1].conj} {parts[1]}"
    return " ".join(parts) if not any(np.conj for np in nps) else _conj(nps, parts)


def _conj(nps: list[NP], parts: list[str]) -> str:
    out = parts[0]
    for np, part in zip(nps[1:], parts[1:]):
        out += f" {np.conj or 'and'} {part}"
    return out


def _direction_phrase(obj: str, preps: list[tuple[str, NP]]) -> str:
    if preps:
        return _prep_tail(preps).strip()
    if not obj:
        return ""
    if obj in _BARE_PLACE or obj.split()[-1] in _BARE_PLACE:
        return obj
    head = obj.split()[-1]
    if head in _PLACE or head in _ROLES:
        noun = " ".join(obj.split()[1:]) if obj.startswith(("a ", "an ", "the ")) else obj
        return f"to the {noun}"
    shown = obj if obj.startswith(("the ", "a ", "an ")) else f"the {obj}"
    return f"to {shown}"


def _prep_tail(preps: list[tuple[str, NP]]) -> str:
    bits = []
    for prep, np in preps:
        if prep == "from" and np.head and np.head not in _PLACE and np.head not in _ROLES:
            shown = np.head.title()
        elif prep == "from" and np.head in _PLACE | _ROLES:
            shown = f"the {np.head}"
        else:
            shown = _np_text(np, "wh" if prep in {"to", "at", "in", "on"} else "object")
        bits.append(f"{prep} {shown}")
    return " ".join(bits)


def _nps(tokens: list[Tok]) -> list[NP]:
    nps: list[NP] = []
    conj: str | None = None
    i = 0
    while i < len(tokens):
        if tokens[i].kind == "conj":
            conj = tokens[i].text
            i += 1
            continue
        np, i = _read_np(tokens, i)
        if np.nouns or np.number:
            np.conj = conj
            nps.append(np)
            conj = None
    return nps


def _read_np(tokens: list[Tok], i: int) -> tuple[NP, int]:
    np = NP()
    if i < len(tokens) and tokens[i].kind == "num":
        np.number = tokens[i].text
        i += 1
    while i < len(tokens) and tokens[i].kind == "adj":
        np.mods.append(_intens(tokens[i]))
        i += 1
    while i < len(tokens) and tokens[i].kind == "noun":
        np.nouns.append(tokens[i].text)
        i += 1
    if i < len(tokens) and tokens[i].kind == "post":
        np.post = tokens[i].text
        i += 1
    if np.nouns and i < len(tokens) and tokens[i].kind == "num" and not np.number:
        np.number = tokens[i].text
        i += 1
    return np, i


def _np_text(np: NP, role: str) -> str:
    if np.pronoun:
        return _OBJ[np.pronoun]
    if not np.nouns and np.number:
        return np.number
    head = np.head
    mods = " ".join(np.mods)
    front = " ".join(np.nouns[:-1])
    word = head
    post = f" {np.post}" if np.post else ""
    if np.plural:
        word = _plural(head)
        det = np.number or ""
    elif head in _BARE_PLACE or head in _INDEF:
        det = ""
    elif role == "number":
        det = np.number or ""
    elif role in {"subject", "wh"}:
        det = "the"
    elif role == "request" and head in _DRINK_A:
        det = _article(head)
    elif role == "request" and head in _DRINK_SOME:
        det = "some"
    elif role == "like" and (head in _MASS or head in _BARE):
        det = ""
    elif role == "bare":
        det = ""
    elif head in _MASS or head in _BARE:
        det = ""
    elif head in _DEFINITE or role == "wh" or (role == "object" and head in _PLACE):
        det = "the"
    elif role == "request":
        det = _article(word)
    else:
        det = _article(word)
    bits = [b for b in (det, mods, front, word) if b]
    return (" ".join(bits) + post).strip()


def _intens(adj: Tok) -> str:
    return f"{adj.intens} {adj.text}".strip()


def _article(word: str) -> str:
    if word in {"hour", "honest", "honour", "honor"}:
        return "an"
    if word in {"university", "union", "user", "european"}:
        return "a"
    return "an" if word[:1].lower() in "aeiou" else "a"


def _plural(word: str) -> str:
    if word.endswith(("s", "x", "z", "ch", "sh")):
        return word + "es"
    if word.endswith("y") and len(word) > 1 and word[-2] not in "aeiou":
        return word[:-1] + "ies"
    return word + "s"


def _past(verb: str) -> str:
    if verb in _IRREGULAR_PAST:
        return _IRREGULAR_PAST[verb]
    if verb.endswith("e"):
        return verb + "d"
    if verb.endswith("y") and verb[-2] not in "aeiou":
        return verb[:-1] + "ied"
    if len(verb) <= 4 and verb[-1] not in "aeiouwxy" and verb[-2] in "aeiou" and verb[-3] not in "aeiou":
        return verb + verb[-1] + "ed"
    return verb + "ed"


def _ing(verb: str) -> str:
    if verb.endswith("ie"):
        return verb[:-2] + "ying"
    if verb.endswith("e") and not verb.endswith("ee"):
        return verb[:-1] + "ing"
    if len(verb) >= 3 and verb[-1] not in "aeiouwxy" and verb[-2] in "aeiou" and verb[-3] not in "aeiou":
        return verb + verb[-1] + "ing"
    return verb + "ing"


def _third(verb: str) -> str:
    if verb == "have":
        return "has"
    if verb == "go":
        return "goes"
    if verb == "do":
        return "does"
    if verb.endswith(("s", "x", "ch", "sh", "o")):
        return verb + "es"
    if verb.endswith("y") and verb[-2] not in "aeiou":
        return verb[:-1] + "ies"
    return verb + "s"


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:] if text else text


def _as_gloss(word: str, nxt: str, prev: str) -> tuple[str, str | None]:
    if word in {"closed", "open"} and prev in {"is", "are", "was", "were", "am"}:
        return ("CLOSED" if word == "closed" else "OPEN"), None
    if word in {"closed"} and nxt in {"", "please", "and", "or"}:
        return "CLOSED", None
    stemmed = _stem(word)
    if stemmed and word not in _ADJECTIVES:
        lemma, tense = stemmed
        return lemma.upper(), tense
    if word in _WORDS:
        return _WORDS[word], None
    return _strip_plural(word).upper(), None


def _stem(word: str) -> tuple[str, str | None] | None:
    if word in _SURFACE:
        return _SURFACE[word]
    if word in _VERBS:
        return word, None
    if word.endswith("ing") and len(word) > 4:
        for lemma in (word[:-3], word[:-3] + "e", word[:-4] if word[-4:-3] == word[-5:-4] else ""):
            if lemma in _VERBS:
                return lemma, "prog"
        if len(word) > 5:
            return word[:-3], "prog"
    if word.endswith("ied") and len(word) > 4:
        return word[:-3] + "y", "past"
    if word.endswith("ed") and len(word) > 3:
        for lemma in (word[:-2], word[:-1], word[:-3] if len(word) > 4 and word[-3] == word[-4] else ""):
            if lemma in _VERBS:
                return lemma, "past"
        return (word[:-1] if word[:-1].endswith("e") else word[:-2]), "past"
    if word.endswith("s") and word[:-1] in _VERBS:
        return word[:-1], None
    return None


def _strip_plural(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ches", "shes", "sses", "xes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _is_verb_gloss(gloss: str) -> bool:
    return gloss.lower() in _VERBS


def _next_word(items: list, start: int) -> str:
    for item in items[start:]:
        if isinstance(item, tuple) and item[0] not in {"the", "a", "an"}:
            return item[0]
    return ""


def _prev_word(items: list, index: int) -> str:
    for item in reversed(items[:index]):
        if isinstance(item, tuple):
            return item[0]
    return ""
