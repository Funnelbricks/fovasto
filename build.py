"""Fovasto site generator (stdlib only). Edit content here, run `python build.py`, commit the HTML.
SITE_LIVE=1 python build.py  -> build for fovasto.nl (indexable, root paths)."""
import hashlib
import json
import os
import pathlib
import re
from html import escape as esc
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).parent
LIVE = os.environ.get("SITE_LIVE") == "1"
BASE = "https://fovasto.nl/" if LIVE else "https://funnelbricks.github.io/fovasto/"
P = "/" if LIVE else "/fovasto/"  # path prefix of every internal link

# Empty = left out everywhere (never a placeholder on the site). MAIL also switches the form on.
TEL, MAIL = "", ""
STREET, ZIP, CITY, KVK = "Klaverbaan 106", "2908 KD", "Capelle aan den IJssel", "96033045"
LAT, LON = 51.9630979, 4.5861864
ROUTE = "https://www.google.com/maps/dir/?api=1&destination=Klaverbaan+106%2C+2908+KD+Capelle+aan+den+IJssel"
YEAR = 2026

NAV = [("graveertechniek", "Graveertechniek"), ("bewegwijzering", "Bewegwijzering"), ("live-graveren", "Live graveren"),
       ("relatiegeschenken", "Relatiegeschenken"), ("voorbeelden", "Voorbeelden")]
MORE = [("media-events", "Media & events"), ("over-fovasto", "Over Fovasto"), ("contact", "Contact")]

# laser sweep box per product in % (printed by src/engrave.py): x0, x1, y0, y1
BOX = {
    "plank": (27.8, 71.2, 27.1, 70.6), "bord": (30.9, 70.2, 42.4, 58.8), "notitieboek": (35.1, 55.0, 33.6, 59.0),
    "glas": (35.2, 65.0, 37.1, 52.7), "fles": (32.5, 66.1, 41.4, 60.1), "wijnkist": (34.3, 62.7, 26.2, 61.3),
    "paneel": (31.6, 69.2, 21.0, 63.9), "onderzetter": (24.4, 75.7, 24.4, 75.7),
}
ALT = {
    "plank": "Walnotenhouten serveerplank met gegraveerde familienaam",
    "bord": "Deurbord van geborsteld metaal met de gegraveerde tekst Receptie en een pijl",
    "notitieboek": "Bruin kunstleren notitieboek met gegraveerd logo en naam",
    "glas": "Whiskyglas met mat gegraveerde initialen",
    "fles": "Zwarte metalen drinkfles met gegraveerd logo",
    "wijnkist": "Houten wijnkist met een persoonlijke gegraveerde boodschap",
    "paneel": "Zwart wandpaneel met gegraveerde bewegwijzering en pijlen",
    "onderzetter": "Ronde houten onderzetter met gegraveerd logo",
    "live-graveren-beurs": "Bezoekers op een beurs kijken toe bij het live graveren door Fovasto",
    "live-graveren-stand": "Een bezoeker krijgt een zojuist gegraveerde drinkfles overhandigd",
    "geschenkset": "Houten geschenkkist met gegraveerde fles, glas, onderzetters en sleutelhanger",
    "naamborden": "Naamborden, pictogrammen en bureaubordjes van hout, metaal en acrylaat",
    "evenement-zaal": "Evenementenzaal met podium, statafels en warme verlichting",
    "typeplaatjes": "Metalen typeplaatjes met gegraveerde tekst, QR-code en barcode",
    "laser-macro": "De laser brandt met blauwe vonken een lijn in een stalen plaat",
}


# ---------------------------------------------------------------- helpers
def size(name):
    """Width/height from the lossy webp header."""
    b = (ROOT / "img" / f"{name}.webp").read_bytes()[:40]
    if b[12:16] == b"VP8 ":
        return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
    assert b[12:16] == b"VP8X", name
    return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")


def url(slug):
    return P if slug == "" else f"{P}{slug}/"


def icon(n):
    return (ROOT / "icons" / f"{n}.svg").read_text(encoding="utf-8").replace("<svg ", '<svg class="i" aria-hidden="true" ', 1).strip()


# 60vw on phones on purpose: picks the 700px file at 2-3x density, about 1.7x sharp and a third of the weight
def img(name, sizes="(max-width:760px) 60vw, 50vw", eager=False, alt=None, cls=""):
    w, h = size(name)
    small = (ROOT / "img" / f"{name}-700.webp").exists()
    ss = f' srcset="{P}img/{name}-700.webp 700w, {P}img/{name}.webp {w}w" sizes="{sizes}"' if small else ""
    a = esc(ALT.get(name, "") if alt is None else alt)
    return (f'<img src="{P}img/{name}.webp"{ss} width="{w}" height="{h}" alt="{a}"'
            f'{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} {"fetchpriority=high" if eager else "loading=lazy"} decoding="async">')


def burn(name, sizes="(max-width:760px) 60vw, 50vw", eager=False):
    """Engraved photo (the real, indexable image) under a blank one that the laser wipes away."""
    a, b, c, d = BOX[name]
    return (f'<div class="burn p-{name}" style="--a:{a}%;--b:{b}%" data-y="{c},{d}">{img(name, sizes, eager)}'
            f'{img(name + "-blanco", sizes, eager, "", "blank")}<span class="beam" aria-hidden="true"></span></div>')


def btn(label, href, cls="", ic="arrow-right"):
    return f'<a class="btn {cls}" href="{href}">{label}<span>{icon(ic)}</span></a>'


def faq(items):
    return '<div class="faq">' + "".join(f"<details><summary>{q}{icon('plus')}</summary><p>{a}</p></details>" for q, a in items) + "</div>"


def studio(h="Zie jouw naam in staal"):
    mats = [("metaal", "Metaal"), ("hout", "Hout"), ("leer", "Kunstleer"), ("glas", "Glas")]
    fonts = [("strak", "Strak"), ("breed", "Breed"), ("sierlijk", "Sierlijk")]
    radio = lambda n, xs: "".join(f'<label class="opt o-{v}"><input type="radio" name="{n}" value="{v}"{" checked" if i == 0 else ""}><span>{t}</span></label>' for i, (v, t) in enumerate(xs))
    return f"""<section class="wrap sec" id="graveer">
<div class="head"><h2 class="cut">{h}</h2><p>Typ een naam, kies een materiaal en kijk hoe de laser hem erin zet. Je kunt ook zelf over de plaat tekenen.</p></div>
<div class="studio">
<div class="plate" data-studio><canvas data-hout="{P}img/t-hout.webp" data-leer="{P}img/t-leer.webp" role="img" aria-label="Voorbeeld van jouw tekst, gegraveerd in het gekozen materiaal"></canvas><div class="lhead"><img src="{P}img/laser.webp" width="576" height="1024" alt="" loading="lazy"></div></div>
<form class="bench" action="{url('contact')}" method="get">
<div class="f"><label for="st">Jouw tekst</label><input id="st" name="tekst" maxlength="22" value="Jouw naam" autocomplete="off" spellcheck="false"></div>
<fieldset><legend>Materiaal</legend><div class="opts">{radio("materiaal", mats)}</div></fieldset>
<fieldset><legend>Letter</legend><div class="opts">{radio("letter", fonts)}</div></fieldset>
<button type="button" class="btn ghost" data-again>Graveer opnieuw<span>{icon("lightning")}</span></button>
<button class="btn">Vraag dit aan<span>{icon("arrow-right")}</span></button>
</form></div>
<p class="note">Dit is een voorbeeld op je scherm. Het echte ontwerp stemmen we met je af.</p></section>"""


STEPS = [("Vertel wat je zoekt", "Een geschenk, een naambord of een evenement. Stuur je tekst, logo of idee mee."),
         ("Samen naar het ontwerp", "We denken mee over aanpak, materiaal, presentatie en afwerking."),
         ("De laser doet zijn werk", "Nauwkeurig gegraveerd, met aandacht voor het eindresultaat.")]


def steps(h="Zo komt jouw gravure tot stand"):
    li = "".join(f"<li><h3>{a}</h3><p>{b}</p></li>" for a, b in STEPS)
    return f'<section class="wrap sec"><div class="head"><h2 class="cut">{h}</h2></div><ol class="groove">{li}</ol></section>'


def phead(slug, h1, lede, visual, cta=("Vraag een offerte aan", "contact")):
    title = dict(NAV + MORE).get(slug, h1)
    return f"""<section class="panel phead"><div class="ptxt"><nav class="crumb" aria-label="Kruimelpad"><a href="{P}">Home</a> / <span aria-current="page">{esc(title)}</span></nav>
<h1 class="cut now">{h1}</h1><p>{lede}</p>{btn(cta[0], url(cta[1]) if "#" not in cta[1] else cta[1])}</div><div class="pvis">{visual}</div></section>"""


def cards(items):
    """(photo, title, text): product tiles in the label-bar look."""
    return '<div class="tiles">' + "".join(
        f'<article class="tile"><h3>{t}</h3>{burn(n, "(max-width:760px) 60vw, 33vw") if n in BOX else img(n, "(max-width:760px) 60vw, 33vw")}<p>{x}</p></article>' for n, t, x in items) + "</div>"


def split(name, h, body, flip=False):
    vis = burn(name) if name in BOX else img(name)
    return f'<section class="wrap sec split{" flip" if flip else ""}"><div class="svis">{vis}</div><div class="stxt"><h2 class="cut">{h}</h2>{body}</div></section>'


def chips(xs):
    return '<ul class="chips">' + "".join(f"<li>{x}</li>" for x in xs) + "</ul>"


def faqsec(items):
    return f'<section class="wrap sec faqs"><h2 class="cut">Veelgestelde vragen</h2>{faq(items)}</section>'


OCCASIONS = ["Beurzen en vakbeurzen", "Bedrijfsevenementen", "Productlanceringen", "Klantevenementen", "Relatie- en medewerkersdagen"]

# ---------------------------------------------------------------- pages
F_HOME = [
    ("Op welke materialen graveert Fovasto?", "Op hout, glas, metaal en kunstleer. Twijfel je of jouw product geschikt is? Beschrijf het in het contactformulier, dan denken we mee."),
    ("Kan ik mijn eigen logo of tekst laten graveren?", "Ja. We graveren een logo, een naam of een persoonlijke tekst. Je kunt je tekst hierboven alvast uitproberen."),
    ("Graveren jullie ook op locatie?", f'Ja. Bij <a href="{url("live-graveren")}">live graveren</a> personaliseren we producten op jouw beurs, bedrijfsfeest of evenement terwijl bezoekers toekijken.'),
    ("Maken jullie ook naamborden en deurbordjes?", f'Ja. Bedrijfsnaamborden, deurbordjes en complete <a href="{url("bewegwijzering")}">bewegwijzering</a> maken we op maat.'),
    ("Hoe vraag ik een offerte aan?", f'Via de <a href="{url("contact")}">contactpagina</a>. Vermeld wat je wilt laten graveren, op welk materiaal en in welk aantal.'),
]


def bento_card(slug, cls, title, name):
    vis = burn(name) if name in BOX else img(name)
    return f'<a class="bcard {cls}" href="{url(slug)}"><h3>{title}<span>{icon("arrow-up-right")}</span></h3>{vis}</a>'


MATS = [("Hout", "plank", "Warm en donker", "De laser verkleurt de bovenlaag van het hout. De nerf loopt zichtbaar door in de gravure, dus elk stuk is anders."),
        ("Glas", "glas", "Mat en subtiel", "Op glas ontstaat een mat, wit beeld dat oplicht zodra er licht op valt. Mooi voor initialen en een datum."),
        ("Metaal", "fles", "Strak en scherp", "Bij gecoat metaal haalt de laser de toplaag weg en komt het blanke metaal tevoorschijn. Ideaal voor logo's."),
        ("Kunstleer", "notitieboek", "Zacht en stijlvol", "In kunstleer krijgt de gravure een diepere tint. Geschikt voor notitieboeken, onderzetters en etuis.")]

HOME = f"""<section class="panel hero" data-hero><canvas aria-hidden="true"></canvas><div class="lhead"><img src="{P}img/laser.webp" width="576" height="1024" alt="" fetchpriority="high"></div>
<h1><span class="ghost">Lasergraveren is</span> <span class="giant"><span data-engrave>VOOR</span><span data-engrave>GOED</span></span></h1>
<div class="hfoot"><p>Fovasto graveert namen, logo's en borden in hout, glas, metaal en kunstleer. Ook live op jouw evenement.</p>
<p class="hint">{icon("lightning")}<span class="m">Beweeg je muis en graveer zelf in het staal</span><span class="t">Veeg over het staal en graveer zelf</span></p>
<div class="hbtn">{btn("Vraag een offerte aan", url("contact"), "white")}</div></div></section>
<section class="wrap sec"><div class="head big"><h2 class="cut">Van naambord tot relatiegeschenk</h2><p>Lasergraveren, bewegwijzering en live graveren onder één naam. Op maat gemaakt, met oog voor materiaal en afwerking.</p></div>
<div class="bento">{bento_card("graveertechniek", "b-tall", "Lasergraveren", "plank")}{bento_card("bewegwijzering", "b-wide", "Bewegwijzering en naamborden", "bord")}{bento_card("relatiegeschenken", "", "Relatiegeschenken", "notitieboek")}{bento_card("live-graveren", "", "Live graveren", "live-graveren-stand")}</div></section>
{studio()}
<section class="wrap sec"><div class="head"><h2 class="cut">Elk materiaal reageert anders op de laser</h2></div><div class="mats" data-tabs>
<div class="mtabs" role="tablist" aria-label="Materialen">{"".join(f'<button role="tab" id="mt{i}" aria-controls="mp{i}" aria-selected="{"true" if i == 0 else "false"}"{"" if i == 0 else " tabindex=-1"}>{m[0]}</button>' for i, m in enumerate(MATS))}</div>
<div class="mpanes">{"".join(f'<div class="mpane" role="tabpanel" id="mp{i}" aria-labelledby="mt{i}"{"" if i == 0 else " inert"}><div class="mvis">{burn(m[1])}</div><div class="mtxt"><h3>{m[2]}</h3><p>{m[3]}</p></div></div>' for i, m in enumerate(MATS))}</div></div></section>
<section class="panel live">{img("live-graveren-beurs", "100vw")}<div class="lcard"><h2>Laat bezoekers toekijken terwijl hun naam verschijnt</h2><p>Wij komen met de laser naar jouw beurs, bedrijfsfeest of evenement en personaliseren producten ter plekke.</p>{chips(OCCASIONS)}{btn("Bekijk live graveren", url("live-graveren"))}</div></section>
{steps()}
{faqsec(F_HOME)}"""

F_GRAV = [
    ("Wat kan ik laten graveren?", "Denk aan persoonlijke cadeaus, onderzetters, relatiegeschenken en naambordjes. Voor maatwerk kijken we samen naar het product en het materiaal."),
    ("Wat moet ik aanleveren?", "Je tekst of logo, het materiaal of product dat je in gedachten hebt en het gewenste aantal. Een logo als vectorbestand (SVG, AI, EPS of PDF) geeft de scherpste lijnen."),
    ("Slijt een lasergravure?", "Een gravure ligt in het materiaal zelf en niet erop, zoals inkt of een sticker. Daardoor kan de afbeelding niet loslaten."),
]
GRAV = phead("graveertechniek", "Lasergraveren op hout, glas, metaal en kunstleer", "Met jouw logo, naam of persoonlijke tekst. Van een enkel cadeau tot een serie relatiegeschenken.", burn("plank", eager=True)) + f"""
<section class="wrap sec"><div class="head"><h2 class="cut">Vier materialen, vier karakters</h2></div>{'<div class="rows">' + "".join(f'<article class="row"><div class="rvis">{burn(m[1], "(max-width:760px) 60vw, 25vw")}</div><h3>{m[0]}</h3><p>{m[3]}</p></article>' for m in MATS) + "</div>"}</section>
{studio("Probeer het zelf uit")}
{split("typeplaatjes", "Ook voor techniek en industrie", "<p>Lasergraveren is meer dan decoratie. Op metalen plaatjes zet de laser tekst, nummers, QR-codes en barcodes die scherp leesbaar zijn.</p>" + chips(["Typeplaatjes", "Stellingnummers", "QR-codes", "Naambordjes"]))}
{faqsec(F_GRAV)}"""

F_BEW = [
    ("Welke borden maakt Fovasto?", "Bewegwijzering, bedrijfsnaamborden en deurbordjes. Alles wordt op maat gemaakt."),
    ("Kunnen de borden in onze huisstijl?", "Ja. Lever je logo en huisstijl aan, dan stemmen we het ontwerp en het materiaal daarop af."),
    ("Wat heb je nodig voor een offerte?", "Het aantal borden, de teksten, de gewenste maten en of ze binnen of buiten komen te hangen. Een foto van de plek helpt."),
]
BEW = phead("bewegwijzering", "Bewegwijzering en naamborden op maat", "Stijlvolle borden die bezoekers de weg wijzen en je bedrijf laten zien zoals het is.", burn("paneel", eager=True)) + f"""
<section class="wrap sec"><div class="head"><h2 class="cut">Eén lijn van voordeur tot vergaderzaal</h2></div>
{cards([("bord", "Deurbordjes", "Voor receptie, kantoor en vergaderzaal. Strak gegraveerd en goed leesbaar."), ("paneel", "Wandpanelen", "Alle ruimtes op één bord, met pijlen die meteen duidelijk zijn."), ("naamborden", "Naamborden en pictogrammen", "Van bureaubordje tot bedrijfsnaambord, in materiaal dat bij je interieur past.")])}</section>
{steps("Van plattegrond naar bord")}
{faqsec(F_BEW)}"""

F_LIVE = [
    ("Voor welke evenementen is live graveren geschikt?", "Voor beurzen en vakbeurzen, bedrijfsevenementen, productlanceringen, klantevenementen en relatie- of medewerkersdagen."),
    ("Wat krijgen bezoekers mee?", "Een product dat ter plekke is voorzien van hun naam, initialen of een persoonlijke boodschap. Welke producten dat zijn, bepalen we samen."),
    ("Wat verzorgt Fovasto op locatie?", "Het graveerproces met professionele apparatuur, persoonlijke begeleiding en aandacht voor presentatie en veiligheid."),
]
WHY = [("Meer bezoekers naar je stand", "Een live demonstratie trekt de aandacht en wekt nieuwsgierigheid."),
       ("Tijd voor een goed gesprek", "Tijdens het graveren ontstaat vanzelf een contactmoment."),
       ("Een blijvende herinnering", "Een geschenk met een naam erop blijft ook na het evenement zichtbaar."),
       ("Alles verzorgd", "Apparatuur, begeleiding, presentatie en veiligheid regelen wij.")]
LIVEP = phead("live-graveren", "Live graveren op jouw evenement", "Bezoekers zien hoe hun naam in een product wordt gebrand en nemen het direct mee.", img("live-graveren-beurs", eager=True), ("Bespreek je evenement", "contact")) + f"""
<section class="wrap sec why"><h2 class="cut">Van een gewone stand naar een belevenis die bijblijft</h2><ul>{"".join(f"<li><h3>{a}</h3><p>{b}</p></li>" for a, b in WHY)}</ul></section>
<section class="panel macro">{img("laser-macro", "100vw")}<div><h2>Fovasto maakt van wachten een waardevol contactmoment</h2></div></section>
{split("fles", "Hun naam, op dat moment", "<p>Een drinkfles, een notitieboek of een sleutelhanger. Naast jouw logo komt de naam van de bezoeker er live bij.</p>" + chips(OCCASIONS), True)}
{faqsec(F_LIVE)}"""

F_REL = [
    ("Kan elk geschenk een eigen naam krijgen?", "Ja, personaliseren met namen of initialen is mogelijk. Lever de namen aan in een lijst, dan nemen we die mee in de offerte."),
    ("Welke geschenken zijn geschikt?", "Producten van hout, glas, metaal en kunstleer. Bijvoorbeeld drinkflessen, glazen, notitieboeken, onderzetters en wijnkisten."),
    ("Ook voor een persoonlijk cadeau?", "Zeker. Een enkel cadeau voor een verjaardag, jubileum of bruiloft is net zo welkom als een zakelijke opdracht."),
]
REL = phead("relatiegeschenken", "Relatiegeschenken met een naam erop", "Gegraveerde geschenken die mensen houden, voor relaties, collega's en iedereen die je wilt bedanken.", burn("wijnkist", eager=True)) + f"""
<section class="wrap sec"><div class="head"><h2 class="cut">Geschenken die op tafel blijven staan</h2></div>
{cards([("glas", "Glazen", "Initialen, een datum of een korte wens in mat glas."), ("notitieboek", "Notitieboeken", "Jouw logo met daaronder de naam van de ontvanger."), ("onderzetter", "Onderzetters", "Klein geschenk van hout of kunstleer, elke dag in gebruik.")])}</section>
{split("geschenkset", "Of een complete set in een kist", "<p>Combineer meerdere producten met één en dezelfde gravure. Fles, glas, onderzetters en pen in een houten kist met jouw logo op het deksel.</p><p>We denken mee over de samenstelling, de presentatie en de afwerking.</p>")}
{studio("Zet hun naam er alvast in")}
{faqsec(F_REL)}"""

EVENTS = phead("media-events", "Ondersteuning voor media en events", "Praktische hulp bij evenementen, presentaties en producties, van voorbereiding tot uitvoering.", img("evenement-zaal", eager=True), ("Bespreek je evenement", "contact")) + f"""
<section class="wrap sec why"><h2 class="cut">Handen en techniek op locatie</h2><ul><li><h3>Opbouw</h3><p>Hulp bij het opbouwen, zodat alles staat als de deuren opengaan.</p></li><li><h3>Eventtechniek</h3><p>Technische ondersteuning bij evenementen, presentaties en producties.</p></li><li><h3>Inzet op de dag zelf</h3><p>Praktische inzet op locatie. We denken mee over wat nodig is en hoe het soepel verloopt.</p></li></ul></section>
{split("live-graveren-stand", "Combineer het met live graveren", f"<p>Geef je gasten iets mee dat ze bewaren. Onze laser graveert ter plekke hun naam in een product.</p><p><a class=link href={url('live-graveren')}>Lees meer over live graveren</a></p>")}"""

GAL = [("plank", "Serveerplank", "Hout"), ("fles", "Drinkfles", "Gecoat metaal"), ("bord", "Deurbord", "Geborsteld metaal"), ("glas", "Whiskyglas", "Glas"), ("wijnkist", "Wijnkist", "Hout"),
       ("onderzetter", "Onderzetter", "Hout"), ("notitieboek", "Notitieboek", "Kunstleer"), ("paneel", "Wandpaneel", "Zwart metaal"), ("geschenkset", "Geschenkset", "Diverse materialen"), ("naamborden", "Naamborden", "Hout, metaal en acrylaat"), ("typeplaatjes", "Typeplaatjes", "Metaal")]
VOORB = f"""<section class="wrap sec first"><nav class="crumb" aria-label="Kruimelpad"><a href="{P}">Home</a> / <span aria-current="page">Voorbeelden</span></nav><div class="head big"><h1 class="cut now">Voorbeelden van lasergravures</h1><p>Zo kan het eruitzien. Ga met je muis over een product of tik erop, dan graveert de laser het opnieuw.</p></div>
<div class="gal">{"".join(f'<figure class="g-{n}">{burn(n, "(max-width:760px) 60vw, 33vw", i < 2) if n in BOX else img(n, "(max-width:760px) 60vw, 50vw")}<figcaption><b>{t}</b>{m}</figcaption></figure>' for i, (n, t, m) in enumerate(GAL))}</div>
<p class="note">Dit zijn sfeerbeelden en voorbeeldontwerpen van wat er mogelijk is.</p></section>
{studio("Nu die van jou")}"""

VAL = [("Karakter", "Strak, industrieel en herkenbaar."), ("Precisie", "Oog voor materiaal en afwerking."), ("Flexibel", "Maatwerk, opdrachten en ondersteuning op locatie."), ("Persoonlijk", "Direct contact en korte lijnen.")]
OVER = phead("over-fovasto", "Techniek met karakter", "Fovasto uit Capelle aan den IJssel staat voor vakmanschap, precisie en een hoogwaardige afwerking.", img("laser-macro", eager=True), ("Neem contact op", "contact")) + f"""
<section class="wrap sec why"><h2 class="cut">Stoer, precies en professioneel</h2><ul>{"".join(f"<li><h3>{a}</h3><p>{b}</p></li>" for a, b in VAL)}</ul></section>
{split("naamborden", "Van een geschenk tot een evenement", f"<p>We zijn gespecialiseerd in lasergraveren, stijlvolle bewegwijzering en het personaliseren van producten. Bij elke opdracht denken we mee over aanpak, materiaal, presentatie en afwerking.</p><p>Met live graveren nemen we het vak mee naar jouw beurs of bedrijfsfeest.</p><p><a class=link href={url('voorbeelden')}>Bekijk de voorbeelden</a></p>", True)}
{steps("Strak geregeld")}"""

F_CON = [
    ("Wat zet ik in mijn aanvraag?", "Wat je wilt laten graveren, het materiaal, het aantal, de tekst of het logo en wanneer je het nodig hebt."),
    ("Ik weet nog niet welk materiaal ik wil. Is dat erg?", f'Nee. Vertel waar het voor is, dan denken we mee. Op de pagina <a href="{url("graveertechniek")}">graveertechniek</a> zie je hoe elk materiaal reageert.'),
    ("Kan ik langskomen?", "Neem eerst contact op, dan spreken we samen een moment af."),
]
SUBJ = ["Lasergraveren", "Bewegwijzering en naamborden", "Live graveren op locatie", "Relatiegeschenken", "Media en events", "Iets anders"]
direct = (f'<li>{icon("phone")}<div><b>Telefoon</b><a href="tel:{TEL.replace(" ", "")}">{TEL}</a></div></li>' if TEL else "") + (f'<li>{icon("envelope-simple")}<div><b>E-mail</b><a href="mailto:{MAIL}">{MAIL}</a></div></li>' if MAIL else "")
CONTACT = f"""<section class="panel contact"><div class="ctxt"><nav class="crumb" aria-label="Kruimelpad"><a href="{P}">Home</a> / <span aria-current="page">Contact</span></nav>
<h1 class="cut now">Vertel ons wat we mogen graveren</h1><p>Vraag een offerte aan of leg je idee voor. We denken mee over materiaal, ontwerp en afwerking.</p>
<ul class="info">{direct}<li>{icon("map-pin")}<div><b>Adres</b><address>{STREET}<br>{ZIP} {CITY}</address><a href="{ROUTE}" target="_blank" rel="noopener">Plan je route</a></div></li><li>{icon("buildings")}<div><b>KvK-nummer</b>{KVK}</div></li></ul></div>
<form class="cform" data-form data-mail="{MAIL}" data-thanks="{url("bedankt-voor-uw-aanvraag")}" novalidate>
<div class="plate nameplate" data-name><canvas aria-hidden="true"></canvas></div>
<div class="two"><div class="f"><label for="naam">Naam</label><input id="naam" name="naam" required autocomplete="name" aria-describedby="e-naam"><p class="err" id="e-naam"></p></div>
<div class="f"><label for="email">E-mail</label><input id="email" name="email" type="email" required autocomplete="email" aria-describedby="e-email"><p class="err" id="e-email"></p></div></div>
<div class="two"><div class="f"><label for="tel">Telefoon (niet verplicht)</label><input id="tel" name="telefoon" type="tel" autocomplete="tel"></div>
<div class="f"><label for="ond">Waar gaat het over?</label><select id="ond" name="onderwerp">{"".join(f"<option>{s}</option>" for s in SUBJ)}</select></div></div>
<div class="f"><label for="bericht">Je bericht</label><textarea id="bericht" name="bericht" rows="5" required aria-describedby="e-bericht"></textarea><p class="err" id="e-bericht"></p></div>
<div class="hp" aria-hidden="true"><label for="fax">Fax</label><input id="fax" name="_honey" tabindex="-1" autocomplete="off"></div>
<p class="small">We gebruiken je gegevens alleen om je aanvraag te beantwoorden. Lees de <a href="{url("privacy")}">privacyverklaring</a>.</p>
<button class="btn">Verstuur aanvraag<span>{icon("paper-plane-tilt")}</span></button><p class="status" role="status"></p></form></section>
<section class="panel map" data-map><img src="{P}img/kaart.svg" width="1600" height="1000" alt="Gegraveerde plattegrond van de straten rond Klaverbaan 106 in Capelle aan den IJssel" loading="lazy"><span class="pin" aria-hidden="true">{icon("map-pin")}</span>
<div class="mcard"><h2>Hier vind je ons</h2><p>{STREET}, {ZIP} {CITY}</p>{btn("Plan je route", ROUTE, "", "arrow-up-right")}</div><a class="osm" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">&copy; OpenStreetMap-bijdragers</a></section>
{steps("Na je aanvraag")}
{faqsec(F_CON)}"""

THANKS = f"""<section class="panel solo"><h1 class="cut now">Bedankt voor je aanvraag</h1><p>Je aanvraag is verzonden. We nemen zo spoedig mogelijk contact met je op.</p>{btn("Bekijk de voorbeelden", url("voorbeelden"))}</section>"""
E404 = f"""<section class="panel solo"><h1 class="cut now">Deze pagina is nog niet gegraveerd</h1><p>De pagina bestaat niet of is verplaatst.</p>{btn("Naar de homepage", P)}</section>"""

via = " Het formulier wordt technisch verwerkt door FormSubmit, dat je bericht als e-mail aan ons doorstuurt." if MAIL else ""
PRIV = f"""<section class="wrap sec first legal"><h1>Privacyverklaring</h1><p>Laatst bijgewerkt: 28 december {YEAR}</p>
<h2>Wie zijn wij</h2><p>Fovasto, {STREET}, {ZIP} {CITY}, KvK {KVK}, is verantwoordelijk voor de verwerking van persoonsgegevens via deze website.</p>
<h2>Welke gegevens we verwerken</h2><p>Als je het contactformulier invult, verwerken we je naam, e-mailadres, eventueel je telefoonnummer en de inhoud van je bericht.{via}</p>
<h2>Waarom</h2><p>We gebruiken deze gegevens om je aanvraag te beantwoorden en eventueel een offerte op te stellen. De grondslag is het uitvoeren van stappen op jouw verzoek voor een mogelijke overeenkomst.</p>
<h2>Bewaren en delen</h2><p>We bewaren je gegevens niet langer dan nodig is voor je aanvraag of opdracht, tenzij de wet een langere termijn voorschrijft. We verkopen je gegevens niet.</p>
<h2>Cookies</h2><p>Deze website plaatst geen cookies en gebruikt geen volgsoftware. Lettertypen, beelden en de plattegrond staan op de website zelf. De knop Plan je route opent Google Maps; daar geldt het privacybeleid van Google.</p>
<h2>Hosting</h2><p>De hostingpartij kan technische gegevens zoals je IP-adres vastleggen om de website veilig en bereikbaar te houden.</p>
<h2>Jouw rechten</h2><p>Je kunt vragen om inzage, correctie of verwijdering van je gegevens, bezwaar maken of je gegevens laten overdragen. Neem daarvoor <a href="{url("contact")}">contact</a> met ons op. Je kunt ook een klacht indienen bij de Autoriteit Persoonsgegevens.</p></section>"""

# slug: (title <= 60, description <= 158, body, faq, service name, og image, indexable)
PAGES = {
    "": ("Lasergraveren, live graveren en bewegwijzering | Fovasto", "Lasergraveren op hout, glas, metaal en kunstleer. Naamborden, relatiegeschenken en live graveren op evenementen. Probeer je eigen naam op de site.", HOME, F_HOME, None, True),
    "graveertechniek": ("Lasergraveren op hout, glas, metaal en kunstleer | Fovasto", "Laat je logo, naam of tekst lasergraveren op hout, glas, metaal of kunstleer. Bekijk per materiaal het resultaat en vraag een offerte aan.", GRAV, F_GRAV, "Lasergraveren", True),
    "bewegwijzering": ("Bewegwijzering en naamborden op maat | Fovasto", "Bewegwijzering, bedrijfsnaamborden en deurbordjes op maat, gegraveerd met aandacht voor uitstraling en afwerking. Vraag een offerte aan bij Fovasto.", BEW, F_BEW, "Bewegwijzering en naamborden", True),
    "live-graveren": ("Live graveren op beurs of evenement | Fovasto", "Live lasergraveren op je beurs, bedrijfsfeest of productlancering. Bezoekers zien hun naam verschijnen en nemen het product direct mee.", LIVEP, F_LIVE, "Live graveren op locatie", True),
    "relatiegeschenken": ("Relatiegeschenken graveren met logo of naam | Fovasto", "Gegraveerde relatiegeschenken met logo en naam: glazen, notitieboeken, drinkflessen, onderzetters en complete geschenksets. Ook voor een enkel cadeau.", REL, F_REL, "Gegraveerde relatiegeschenken", True),
    "media-events": ("Ondersteuning voor media en events | Fovasto", "Ondersteuning bij evenementen, presentaties en producties: opbouw, eventtechniek en praktische inzet op locatie. Te combineren met live graveren.", EVENTS, None, "Ondersteuning voor media en events", True),
    "voorbeelden": ("Voorbeelden van lasergravures | Fovasto", "Bekijk voorbeelden van lasergravures in hout, glas, metaal en kunstleer. Van deurbord en wijnkist tot drinkfles. Graveer daarna je eigen naam op het scherm.", VOORB, None, None, True),
    "over-fovasto": ("Over Fovasto, lasergraveren in Capelle aan den IJssel", "Fovasto staat voor vakmanschap, precisie en een hoogwaardige afwerking. Lees hoe we werken aan graveerwerk, borden en live graveren op locatie.", OVER, None, None, True),
    "contact": ("Contact en offerte voor graveerwerk | Fovasto", "Vraag een offerte aan voor lasergraveren, naamborden, relatiegeschenken of live graveren. Fovasto, Klaverbaan 106 in Capelle aan den IJssel.", CONTACT, F_CON, None, True),
    "bedankt-voor-uw-aanvraag": ("Bedankt voor je aanvraag | Fovasto", "Je aanvraag bij Fovasto is verzonden.", THANKS, None, None, False),
    "privacy": ("Privacyverklaring | Fovasto", "Lees hoe Fovasto omgaat met de gegevens die je via het contactformulier stuurt.", PRIV, None, None, True),
    "404": ("Pagina niet gevonden | Fovasto", "Deze pagina bestaat niet.", E404, None, None, False),
}


# ---------------------------------------------------------------- shell
def absu(slug):
    return BASE + (f"{slug}/" if slug else "")


def ld(slug, title, desc, faqs, service):
    org = {"@type": "LocalBusiness", "@id": BASE + "#fovasto", "name": "Fovasto", "url": BASE, "logo": BASE + "img/icon-512.png", "image": BASE + "img/og.jpg",
           "description": PAGES[""][1], "address": {"@type": "PostalAddress", "streetAddress": STREET, "postalCode": ZIP, "addressLocality": CITY, "addressCountry": "NL"},
           "geo": {"@type": "GeoCoordinates", "latitude": LAT, "longitude": LON}, "identifier": {"@type": "PropertyValue", "propertyID": "KvK", "value": KVK},
           "knowsAbout": ["Lasergraveren", "Bewegwijzering", "Live graveren", "Relatiegeschenken"]}
    if TEL:
        org["telephone"] = TEL
    if MAIL:
        org["email"] = MAIL
    kind = {"contact": "ContactPage", "over-fovasto": "AboutPage", "voorbeelden": "CollectionPage"}.get(slug, "WebPage")
    g = [org, {"@type": "WebSite", "@id": BASE + "#site", "url": BASE, "name": "Fovasto", "inLanguage": "nl-NL", "publisher": {"@id": BASE + "#fovasto"}},
         {"@type": kind, "@id": absu(slug), "url": absu(slug), "name": title, "description": desc, "inLanguage": "nl-NL", "isPartOf": {"@id": BASE + "#site"}, "about": {"@id": BASE + "#fovasto"}}]
    if slug:
        g.append({"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": BASE}, {"@type": "ListItem", "position": 2, "name": dict(NAV + MORE).get(slug, title.split(" | ")[0]), "item": absu(slug)}]})
    if service:
        g.append({"@type": "Service", "name": service, "description": desc, "url": absu(slug), "provider": {"@id": BASE + "#fovasto"}, "areaServed": {"@type": "Country", "name": "Nederland"}})
    if faqs:
        g.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub("<[^>]+>", "", a)}} for q, a in faqs]})
    return json.dumps({"@context": "https://schema.org", "@graph": g}, ensure_ascii=False).replace("</", "<\\/")


def logo(cls="logo"):
    w, h = size("logo-mark")
    a, b = size("logo-woord")
    return f'<a class="{cls}" href="{P}" aria-label="Fovasto, naar home"><img src="{P}img/logo-mark.webp" width="{w}" height="{h}" alt=""><img src="{P}img/logo-woord.webp" width="{a}" height="{b}" alt=""></a>'


def page(slug, css, ver):
    title, desc, body, faqs, service, index = PAGES[slug]
    links = "".join(f'<a href="{url(s)}"{" aria-current=page" if s == slug else ""}>{esc(t)}</a>' for s, t in NAV)
    more = "".join(f'<a href="{url(s)}"{" aria-current=page" if s == slug else ""}>{esc(t)}</a>' for s, t in MORE)
    robots = "index, follow, max-image-preview:large" if LIVE and index else "noindex, follow"
    closing = "" if slug in ("contact", "privacy", "404", "bedankt-voor-uw-aanvraag") else f'<div class="fcta"><h2>Wat mogen we voor jou graveren?</h2>{btn("Vraag een offerte aan", url("contact"), "white")}</div>'
    canon = f'<link rel="canonical" href="{absu(slug)}">' if slug != "404" else ""
    html = f"""<!doctype html>
<html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="only light">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><meta name="robots" content="{robots}">{canon}
<meta property="og:type" content="website"><meta property="og:locale" content="nl_NL"><meta property="og:site_name" content="Fovasto"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{absu(slug)}"><meta property="og:image" content="{BASE}img/og.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{P}img/icon-32.png" sizes="32x32"><link rel="icon" href="{P}img/icon-192.png" sizes="192x192"><link rel="apple-touch-icon" href="{P}img/icon-180.png"><meta name="theme-color" content="#07090d">
<link rel="preload" href="{P}fonts/general-sans.woff2" as="font" type="font/woff2" crossorigin>{f'<link rel="preload" href="{P}fonts/panchang.woff2" as="font" type="font/woff2" crossorigin>' if slug == "" else ""}
<script>document.documentElement.classList.add('js')</script><style>{css}</style>
<script type="application/ld+json">{ld(slug, title, desc, faqs, service)}</script></head>
<body><a class="skip" href="#inhoud">Naar de inhoud</a>
<header class="nav"><div class="bar">{logo()}<nav aria-label="Hoofdmenu">{links}</nav></div><a class="btn navcta" href="{url("contact")}"{" aria-current=page" if slug == "contact" else ""}>Contact</a>
<details class="menu"><summary aria-label="Menu">{icon("list")}{icon("x")}</summary><nav aria-label="Mobiel menu">{links}{more}</nav></details></header>
<main id="inhoud">{body}</main>
<div class="panel foot" role="contentinfo"><div class="fplate" data-foot><canvas aria-hidden="true"></canvas>{closing}</div>
<div class="fcols"><div>{logo("logo flogo")}<p>Lasergraveren, bewegwijzering en live graveren op locatie.</p></div>
<nav aria-label="Diensten"><p>Diensten</p>{"".join(f'<a href="{url(s)}">{esc(t)}</a>' for s, t in NAV[:4] + MORE[:1])}</nav>
<nav aria-label="Pagina's"><p>Fovasto</p><a href="{P}">Home</a><a href="{url("voorbeelden")}">Voorbeelden</a><a href="{url("over-fovasto")}">Over Fovasto</a><a href="{url("contact")}">Contact</a></nav>
<div><p>Adres</p><address>{STREET}<br>{ZIP} {CITY}</address>{f'<a href="tel:{TEL.replace(" ", "")}">{TEL}</a>' if TEL else ""}{f'<a href="mailto:{MAIL}">{MAIL}</a>' if MAIL else ""}</div></div>
<div class="fbot"><span>&copy; {YEAR} Fovasto</span><span>KvK {KVK}</span><a href="{url("privacy")}">Privacyverklaring</a><a class="fb" href="https://funnelbricks.com" target="_blank" rel="noopener">Powered by <img src="{P}img/funnelbricks.svg" width="16" height="16" alt="">Funnelbricks</a></div></div>
<script src="{P}js/laser.js?v={ver}" defer></script><script src="{P}js/site.js?v={ver}" defer></script></body></html>
"""
    return html


# ---------------------------------------------------------------- checks: the build fails on any of these
class Audit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.h, self.ids, self.links, self.bad = [], [], [], []

    def handle_starttag(self, t, attrs):
        a = dict(attrs)
        if re.fullmatch("h[1-6]", t):
            self.h.append(int(t[1]))
        if a.get("id"):
            self.ids.append(a["id"])
        if t == "a":
            self.links.append(a.get("href", ""))
        if t == "img":
            if "alt" not in a or not a.get("width"):
                self.bad.append(f"img {a.get('src')}")
            self.links.append(a["src"])


def check(slug, html):
    title, desc = PAGES[slug][:2]
    a = Audit()
    a.feed(html)
    assert len(title) <= 60 and len(desc) <= 158, (slug, len(title), len(desc))
    assert a.h.count(1) == 1 and a.h[0] == 1, (slug, "h1", a.h)
    assert all(y - x <= 1 for x, y in zip(a.h, a.h[1:])), (slug, "heading jump", a.h)
    assert len(a.ids) == len(set(a.ids)), (slug, "duplicate id")
    assert not a.bad, (slug, a.bad)
    assert not re.search("[\u2013\u2014]", html), (slug, "dash")
    assert "vrijblijvend" not in html.lower(), slug
    for h in a.links:
        if h.startswith(P) and not h.startswith("//"):
            t = h[len(P):].split("#")[0]
            ok = t.rstrip("/") in PAGES if t.endswith("/") or not t else (ROOT / t).exists()
            assert ok, (slug, "broken", h)
        else:
            assert h.startswith(("https://", "#", "tel:", "mailto:")), (slug, "odd link", h)


if __name__ == "__main__":
    css = (ROOT / "css" / "site.css").read_text(encoding="utf-8")
    css = re.sub(r"\s*\n\s*", "", re.sub(r"/\*.*?\*/", "", css, flags=re.S)).replace("url(fonts/", f"url({P}fonts/")
    ver = hashlib.sha1(b"".join((ROOT / "js" / f).read_bytes().replace(b"\r\n", b"\n") for f in ("laser.js", "site.js"))).hexdigest()[:8]
    assert len({p[0] for p in PAGES.values()}) == len({p[1] for p in PAGES.values()}) == len(PAGES), "titles/descriptions must be unique"
    for slug in PAGES:
        html = page(slug, css, ver)
        check(slug, html)
        out = ROOT / "404.html" if slug == "404" else ROOT / slug / "index.html"
        out.parent.mkdir(exist_ok=True)
        out.write_text(html, encoding="utf-8", newline="\n")
    locs = "".join(f"<url><loc>{absu(s)}</loc></url>" for s, p in PAGES.items() if p[5])
    (ROOT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{locs}</urlset>\n', encoding="utf-8", newline="\n")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8", newline="\n")
    print(f"{len(PAGES)} pages ok, {'LIVE' if LIVE else 'preview'}, home {len((ROOT / 'index.html').read_bytes()) // 1024} KB, form {'on' if MAIL else 'NOT CONNECTED (MAIL is empty)'}")
