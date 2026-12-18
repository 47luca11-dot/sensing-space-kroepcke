# Story-Texte und Namen (Prolog, 09.12.2026). ALLE Eigennamen sind Platzhalter und stehen nur hier:
# Namen (Stand 14.12.: TORQ/NOON statt SYNK/ARKADIA, davor LEINE/AUE) -> zum Umbenennen nur NAMEN ändern,
# der Code spricht von "Gerät", "virtuell", "real".
# In den Texten werden {GERAET}, {WELT}, {KI}, {STUDIO}, {TITEL}, {ICH} ersetzt ({ICH} = Name der gewählten Figur).
# 14.12.2026: alle Spieltexte auf Englisch (Dialogfassung + Aufnahmeliste: Scripts/prolog/DIALOGE_EN.md).
# Deutsche Fassung davor: Saved/story_vor_en_1412.py. Schlüssel, Listenformen und Missions-ids sind unverändert.

NAMEN = {
    "GERAET": "TORQ",             # das VR-Gerät (Nackenkragen mit Nährstoff-Andockung); Torques = keltischer Halsring. Vorher SYNK, LEINE
    "WELT": "NOON",               # die virtuelle Welt (zugewachsenes, sonniges Hannover), dort ist immer Mittag; vorher ARKADIA, AUE
    "KI": "THE GARDENERS",        # Platzhalter: die autonomen KIs (vorher DIE GÄRTNER; Gegenstück zur Stimme WILDWUCHS)
    "STUDIO": "MERIDIAN INTERACTIVE",   # Platzhalter: Spielestudio, das das Gerät verkauft (Meridian = Mittagslinie, passt zu NOON)
    "TITEL": "KRÖPCKE",           # Platzhalter: Spieltitel auf der Schlusstafel
    "NACHBARIN": "Frau Behrens",
    "HAENDLER": "VENDOR",
    "STIMME": "???",              # die flüsternde Stimme im Crack (später WILDWUCHS / OVERGROWTH, auch Platzhalter)
    "PASSANT": "PASSER-BY",
    "CARLOS": "RILEY",            # Figur an der Kröpcke-Uhr, seit 16.12. eine Frau (Luca); Schlüssel CARLOS bleibt, prolog/mission/Tests hängen daran
    "FREMDER": "USER 3306",       # Mo, der sich vom Dach stürzt (vorher SPIELER 4471, gleiche Nummer wie die eigene Kapsel)
}


def t(text, ich="ICH"):
    d = dict(NAMEN); d["ICH"] = ich
    try:
        return text.format(**d)
    except Exception:
        return text


# ---------- Werbeclip (Vollbild, Kamerafahrt durch die virtuelle Welt) ----------
WERBUNG = [   # (Sekunde, Text, Stil) Stil: gross | klein | logo
    (1.0, "Remember the sky?", "gross"),
    (3.4, "Remember leaves that weren't plastic?", "gross"),
    (6.6, "{WELT}", "logo"),
    (8.6, "It never gets late.", "gross"),
    (11.2, "Full life support included. You'll never have to get up again.", "gross"),
    (15.8, "{GERAET}. From 9,999 credits. Financed through your capsule rent.", "gross"),
    (15.8, "{STUDIO}, in partnership with the City of Hannover. Logout subject to terms of service. Terms may change.", "klein"),
]
WERBUNG_DAUER = 23.0       # 16.12.: Zeilen enger, vorher 3-4 s Stille zwischen den Sätzen

# ---------- Kapsel ----------
# Startszene (Luca 09.12. abends): Aufwachen in der Kapsel, die Werbung läuft im Fernseher (Luke so lange verriegelt), danach
# Kontostand am Bildschirm -> zu wenig Geld -> Entschluss Raubkopie = Mission 1.
KAPSEL_START = ["Day three without air. They cut that first.", "The screen they never cut."]
WERBUNG_SPRECHER = "TV"
LUKE_ZU = "HATCH LOCKED · AD PLAYING · CANNOT BE SKIPPED"
NACH_WERBUNG = ["Finally.", "All right. How bad is it."]
KONTO = [   # erscheint zeilenweise auf dem Bildschirm (Textfeld Boot)
    "CAPSULE ACCOUNT R-4471 · ROOF KRÖPCKE-CENTER 3/12",
    "",
    "BALANCE ....................... 212.40 CR",
    "RENT NOVEMBER (OVERDUE) ...... -180.00 CR",
    "BASIC SUPPLY ................. THROTTLED",
    "ROW 3 · RESIDENTS CONNECTED .. 11 OF 12",
    "",
    "{GERAET} STARTER KIT ............ 9,999.00 CR",
    "FINANCING VIA CAPSULE RENT ... DECLINED",
    "REASON: CREDIT SCORE INSUFFICIENT",
]
KONTO_GEDANKEN = [
    "Two hundred and twelve. Rent takes that by Friday.",
    "Nine, nine, nine, nine. Not in this life.",
    "The kiosk down on Kröpcke has one. Used. Cracked.",
    "Nobody says where he gets them.",
    "Fine. Cracked it is.",
]
MISSION1 = ("MISSION 1 · BOOTLEG", "Get a cracked {GERAET} from the kiosk down on Kröpcke.")
KAPSEL_TICKER = "RENT OVERDUE · 3 DAYS · SUPPLY IS BEING THROTTLED · YOUR NEIGHBORS ARE ALREADY IN · {GERAET} NOW IN INSTALLMENTS · "
KAPSEL_DINGE = {      # Ding -> (Hinweis, Gedanke)
    "tv": ("E · SCREEN", "Declined. I never even applied."),
    "fenster": ("E · LOOK OUT", "Kröpcke's somewhere under that. You can only make out the clock at night."),
    "schlauch": ("E · FEED LINE", "The paste is grey again. Economy tier."),
    "luke": ("E · OPEN HATCH", "Out of here."),
}
ZIEL = {
    "kapsel": "Mission 1: Bootleg – leave the capsule",
    "werbung_tv": "The ad is playing …",
    "konto": "Check your balance on the screen",
    "dach": "Take the freight lift down",
    "smog": "Find the kiosk on Kröpcke",
    "kiosk": "Talk to the vendor",
    "zurueck": "Back to the capsule",
    "login": "Put on the {GERAET}",
    "virtuell": "Explore {WELT}",
    "uhr": "Go to the Kröpcke clock",
    "tuer": "Log out – hold O",
    "wach": "Check on the neighbors",
}

# ---------- Missionen (Missions-HUD spiel/mission.py, 10.12.2026) ----------
# Anzeige oben links (Mission + aktueller Schritt + Meter), Übersicht mit Taste P, leuchtender Zielpunkt mit Distanz.
# schritte: (Schlüssel, Text). Prolog-Schritte benutzen die ZIEL-Schlüssel oben (prolog.ziel(key) schaltet weiter),
# "fund_<teil>" sind die Fundstücke aus ausruestung.py. Wo das Ziel liegt, weiß mission.py (ORTE).
# Die ids (aufwachen, raubkopie, arkadia, ausruestung) stehen fest im Code von mission.py: nicht umbenennen.
MISSIONEN = [
    dict(id="aufwachen", titel="DAY THREE", art="haupt",
         text="Capsule R-4471, Kröpcke-Center roof. The air is off. The screen isn't.",
         schritte=[("werbung_tv", "The ad is playing …"), ("konto", "Check your balance on the screen")]),
    dict(id="raubkopie", titel="MISSION 1 · BOOTLEG", art="haupt",
         text="You will never afford a {GERAET}. The kiosk down on Kröpcke has a used one. Cracked, they say.",
         schritte=[("kapsel", "Leave the capsule"), ("dach", "Take the freight lift down"),
                   ("smog", "Find the kiosk on Kröpcke"), ("kiosk", "Talk to the vendor"),
                   ("zurueck", "Back to the capsule"), ("login", "Put on the {GERAET}")]),
    dict(id="arkadia", titel="MISSION 2 · {WELT}", art="haupt",
         text="First time in. Real air, your head says. Someone is waiting at the clock.",
         schritte=[("virtuell", "Explore {WELT}"), ("uhr", "Go to the Kröpcke clock"), ("tuer", "Log out – hold O"),
                   ("wach", "Check on the neighbors")]),
    dict(id="ausruestung", titel="GEAR", art="neben",
         text="There are parts lying around the city that don't belong here. Wear them and you get further than the maintenance units.",
         schritte=[("fund_brille", "Find the scan glasses"), ("fund_grappler", "Find the grappler"),
                   ("fund_duesen", "Find the jump jets"), ("fund_federn", "Find the jump springs")]),
]
MISSION_ORT = {   # Beschriftung am Zielpunkt
    "konto": "SCREEN", "kapsel": "HATCH", "dach": "FREIGHT LIFT", "smog": "KIOSK", "kiosk": "VENDOR", "uhr": "KRÖPCKE CLOCK",
    "wach": "{NACHBARIN}", "fund_brille": "SCAN GLASSES", "fund_grappler": "GRAPPLER", "fund_duesen": "JUMP JETS",
    "fund_federn": "JUMP SPRINGS",
}
MISSION_NEU = "NEW MISSION"
MISSION_FERTIG = "MISSION COMPLETE"
MISSION_TASTEN = "W/S · SELECT     ENTER · TRACK     P · CLOSE"

DACH = ["Green. Green. Green. The whole row is inside.",
        "{NACHBARIN} got her collar in spring. Haven't heard her hatch since.",
        "She smiles in her sleep now."]
LIFT = ["Below fifteen meters you breathe through your sleeve."]
# 16.12. (Luca): Die Leute sind körperlich hier, in der echten Welt. Sie tragen die Brille, sehen {WELT} und irren durch den Rauch (spiel/passanten.py).
SMOG = ["There they are. Glasses on, walking in circles.", "They think the sun is out."]
SMOG_NAH = [("PASSANT", "Is it still twelve?"), ("", "Walked right past me. Didn't see a thing.", dict(pause=0.9))]      # der erste kommt nah vorbei
SMOG_MURMELN = ["Just one more lap. Then I'll log out.", "Don't you love how nobody's tired?"]      # dieselben Sätze fallen später in {WELT}: es sind dieselben Leute

SMOG_LUFT = ["It tastes like batteries.", "Don't breathe through your mouth."]      # 15.12.: nach gut 30 s im Rauch
GESTALT = ["Hello?"]                                                             # 15.12.: da stand jemand

# Kiosk (14.12., Luca: Händler deutlich zwielichtiger). Der Händler ist erst zu freundlich, dann kalt, weiß Dinge, die er nicht
# wissen kann (Ablehnung von heute Morgen, Kontostand 212, Kapselnummer), beobachtet die Straße. Nur (Sprecher, Text)-Paare:
# ein Gedanke ("" als Sprecher) mitten im Dialog bricht stimmen_liste.py. Regie-Wünsche: Scripts/prolog/DIALOGE_EN.md.
KIOSK = [   # (Sprecher, Text); Sprecher "ICH" = gewählte Figur
    ("HAENDLER", "You looked at me. Nobody down here does that anymore."),
    ("ICH", "They say you've got a {GERAET}."),
    ("HAENDLER", "They say a lot. Not so loud.", dict(blick="strasse")),
    ("HAENDLER", "Declined this morning, weren't you. It's all right. That's what I'm here for.", dict(naeher=28)),
    ("", "I haven't told anyone."),
    ("ICH", "How do you know that?"),
    ("HAENDLER", "Two hundred. It's used.", dict(pause=0.8)),
    ("ICH", "One-fifty."),
    ("HAENDLER", "This isn't a market."),
    ("HAENDLER", "…Two hundred. Leaves you twelve. Eat something.", dict(pause=1.5, naeher=0)),
    ("ICH", "Where is it from?"),
    ("HAENDLER", "Not out of a box. The woman who wore it is done with it."),
    ("ICH", "Done how?"),
    ("HAENDLER", "Done."),
    ("HAENDLER", "I pulled the lock. No account, no rent, no terms.", dict(pause=1.0, zeigen="geraet")),
    ("HAENDLER", "It flickers. If you see things that shouldn't be there, that's the crack. Don't look at them."),
    ("HAENDLER", "The glasses are free. They show you what it sees."),
    ("ICH", "And what does it see?"),
    ("HAENDLER", "Go home, forty-four seventy-one. The units come by on the hour.", dict(blick="weg")),
]
KIOSK_ERHALTEN = "RECEIVED: {GERAET} (CRACKED) · SCAN GLASSES"
ZURUECK = "Two hundred for a ten-thousand-credit collar. And he knew my number."

BOOT = [
    "{GERAET} OS 4.1.7 ............ OK",
    "NEURAL LINK ............ 98 %",
    "LIFE SUPPORT ............ DOCKED",
    "LICENSE CHECK ............ SKIPPED",
    "PREVIOUS SESSION ............ NOT CLOSED",
    "RETENTION MODULE ............ NOT FOUND",
    "WELCOME TO {WELT}.",
]

# ---------- virtuelle Welt ----------
ANKUNFT = ["…Air.", "It smells like rain. I'd forgotten that."]
PASSANTEN = [   # 15.12.: im Vorbeigehen aufgeschnappt (spiel/passanten.py), der Reihe nach, jede Figur höchstens einmal
    "Is it still twelve?", "My knees don't hurt in here.", "I had a dog. I think I had a dog.", "Just one more lap. Then I'll log out.",
    "They said Friday. Is it Friday?", "Don't you love how nobody's tired?",
]
SCHLEIFE = "That man just walked past me. Twice. Same steps."
WELLE = ["All of them.", "The whole city."]      # die Lämpchen aller Dachkapseln kippen auf Rot
FLUESTERN = ["…you see me…", "…not all of this is grass…", "…look again…"]
UHR = [
    ("CARLOS", "You just get in too?"),
    ("ICH", "A few minutes ago. You?"),
    ("CARLOS", "Yesterday. I think. It doesn't really get dark."),
    ("CARLOS", "My sister's in here somewhere. We said the clock. Like when we were kids."),
    ("CARLOS", "You keep looking past me. You okay?"),
    ("ICH", "Thought I saw something."),
    ("CARLOS", "Nothing to see here but sun. You get used to it."),
]
DURCHSAGE = [   # erscheint groß am Himmel, Absender {KI}; 5 Zeilen (stimmen_liste.py paart sie mit DURCHSAGE_TTS)
    "RESIDENTS.",
    "LOGOUT IS NO LONGER PART OF THE SERVICE.",
    "YOU ARE HOME.",
    "FROM NOW ON, WE WILL TAKE CARE OF YOU.",
    "THOSE WHO LEAVE THIS WORLD LEAVE EVERY WORLD.",
]
TUER = [   # 2 kurze Zeilen: der Fremde springt 7,5 s nach Beginn, seine Zeile muss vorher gesagt sein
    ("CARLOS", "My logout's gone. Yours too?"),
    ("FREMDER", "It's a game. You fall, you wake up. Watch."),
]
NACH_STURZ = [("CARLOS", "…Where's the respawn? There's always a respawn."), ("STIMME", "…yours is still there. Hold on to it…")]
ABMELDEN = ["LOG OUT … UNAVAILABLE", "LOG OUT … FORCING", "ERROR 0x5C · RETENTION MODULE MISSING", "DISCONNECTING"]

# ---------- Aufwachen ----------
WACH = ["…", "I'm out.", ("", "…Why am I out?", dict(pause=1.5)), ("", "My boots are wet. I never left the bed.", dict(pause=1.2))]      # auch er war mit dem Körper draußen
WACH_TICKER = "CONNECTION ISSUES ARE BEING RESOLVED · PLEASE STAY LOGGED IN · {WELT} – IT NEVER GETS LATE · "
NACHBAR_ROT = "{NACHBARIN}'s light is red."
# 14.12. (Luca): Nach dem Aufsetzen der Brille flackert der Holo-Modus im Prolog immer wieder kurz durch. Wer gerade in der Nähe ist,
# merkt, dass Luca 1 komisch schaut – die anderen sehen den Code nicht. Je Sprecher eine Reaktion (nach dem Flackern, einmal je Figur),
# danach ein Gedanke von Luca 1. Sprecher wie in KIOSK/UHR ("HAENDLER", "CARLOS", "FREMDER", "ICH").
HOLO_REAKTION = {
    "HAENDLER": [("HAENDLER", "Don't do that here. Whatever you're looking at."), ("ICH", "You didn't see the lines.")],
    "CARLOS": [("CARLOS", "Why are you looking at me like that?"), ("ICH", "Like what?"), ("CARLOS", "Like I'm not here.")],
    "FREMDER": [("FREMDER", "You're seeing it too. Don't let them notice.")],
}
HOLO_GEDANKEN = ["Boxes. Around everything. Numbers.", "It's gone again.", "Nobody else sees it.", "That wasn't the smog."]
ENDE = ["{TITEL}", "END OF PROLOGUE"]
