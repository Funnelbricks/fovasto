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

ALT = {
    "typeplaatjes": "Metalen plaatjes met gegraveerd logo, tekst, QR-code en barcode",
    "wijnkist": "Houten wijnkist met gegraveerde tekst op het deksel",
    "wijnglazen": "Twee wijnglazen met gegraveerde initialen en datum",
    "onderzetters": "Sets kunstleren onderzetters met gegraveerde afbeelding",
    "hotelborden": "Wegwijzers, naambordjes en deurhangers voor een hotel",
    "veiligheidsborden": "Gekleurde veiligheidsborden in een technische ruimte",
    "trofeeen": "Awards van glas en metaal met gegraveerde tekst",
    "geschenkset": "Houten geschenkkist met gegraveerde fles, glas, onderzetters en sleutelhanger",
    "naamborden": "Naamborden, pictogrammen en bureaubordjes van hout, metaal en acrylaat",
    "evenement-zaal": "Evenementenzaal met podium en statafels",
    "live-graveren": "Medewerker van Fovasto graveert producten met een lasermachine op een beurs",
}
CUTOUT = {"typeplaatjes", "wijnkist", "onderzetters", "trofeeen"}  # white background: shown whole on the grey tile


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
def img(name, sizes="(max-width:760px) 60vw, 50vw", eager=False, alt=None):
    w, h = size(name)
    a = esc(ALT[name] if alt is None else alt)
    return (f'<img src="{P}img/{name}.webp" srcset="{P}img/{name}-700.webp 700w, {P}img/{name}.webp {w}w" sizes="{sizes}" width="{w}" height="{h}" alt="{a}"'
            f' {"fetchpriority=high" if eager else "loading=lazy"} decoding="async">')


def shot(name, sizes="(max-width:760px) 60vw, 50vw", eager=False):
    return f'<div class="shot{" whole" if name in CUTOUT else ""}">{img(name, sizes, eager)}</div>'


def btn(label, href, cls=""):
    return f'<a class="btn {cls}" href="{href}">{label}</a>'


def faq(items):
    return '<div class="faq">' + "".join(f"<details><summary>{q}{icon('plus')}</summary><p>{a}</p></details>" for q, a in items) + "</div>"


def studio():
    mats = [("metaal", "Metaal"), ("hout", "Hout"), ("leer", "Kunstleer"), ("glas", "Glas")]
    fonts = [("strak", "Strak"), ("breed", "Breed"), ("sierlijk", "Sierlijk")]
    radio = lambda n, xs: "".join(f'<label class="opt o-{v}"><input type="radio" name="{n}" value="{v}"{" checked" if i == 0 else ""}><span>{t}</span></label>' for i, (v, t) in enumerate(xs))
    return f"""<section class="wrap sec" id="graveer"><div class="head"><h2>Bekijk je tekst als gravure</h2><p>Typ een naam en kies een materiaal. Zo krijg je een eerste indruk.</p></div>
<div class="studio"><div class="plate m-metaal l-strak engrave" data-plate><output for="st" data-text>Jouw naam</output><i class="beam" aria-hidden="true"></i></div>
<form class="bench" action="{url('contact')}" method="get">
<div class="f"><label for="st">Jouw tekst</label><input id="st" name="tekst" maxlength="22" value="Jouw naam" autocomplete="off" spellcheck="false"></div>
<fieldset><legend>Materiaal</legend><div class="opts">{radio("materiaal", mats)}</div></fieldset>
<fieldset><legend>Letter</legend><div class="opts three">{radio("letter", fonts)}</div></fieldset>
<button class="btn">Offerte aanvragen</button></form></div></section>"""


STEPS = [("Je aanvraag", "Vertel wat je wilt laten graveren en stuur je tekst of logo mee."),
         ("Het ontwerp", "We denken mee over materiaal, ontwerp en afwerking."),
         ("De uitvoering", "We graveren je opdracht nauwkeurig, met aandacht voor de afwerking.")]


def items(h, xs, tag="ul"):
    li = "".join(f"<li><h3>{a}</h3><p>{b}</p></li>" for a, b in xs)
    return f'<section class="wrap sec"><div class="head"><h2>{h}</h2></div><{tag} class="cols">{li}</{tag}></section>'


def steps():
    return items("Onze werkwijze", STEPS, "ol")


def crumb(slug):
    return f'<nav class="crumb" aria-label="Kruimelpad"><a href="{P}">Home</a> / <span aria-current="page">{esc(dict(NAV + MORE)[slug])}</span></nav>'


def phead(slug, h1, lede, name, cta="Offerte aanvragen"):
    return f'<section class="wrap phead"><div>{crumb(slug)}<h1>{h1}</h1><p>{lede}</p>{btn(cta, url("contact"))}</div>{shot(name, eager=True)}</section>'


def cards(h, xs):
    """(photo, title, text, slug or ""): one card style for the whole site."""
    def card(n, t, x, slug):
        body = f'{shot(n, "(max-width:760px) 60vw, 33vw")}<h3>{t}</h3><p>{x}</p>'
        return f'<li><a class="card" href="{url(slug)}">{body}</a></li>' if slug else f'<li class="card">{body}</li>'
    return f'<section class="wrap sec"><div class="head"><h2>{h}</h2></div><ul class="cards n{len(xs)}">{"".join(card(*x) for x in xs)}</ul></section>'


def split(name, h, body):
    return f'<section class="wrap sec split">{shot(name)}<div><h2>{h}</h2>{body}</div></section>'


def chips(xs):
    return '<ul class="chips">' + "".join(f"<li>{x}</li>" for x in xs) + "</ul>"


def faqsec(xs):
    return f'<section class="wrap sec faqs"><h2>Veelgestelde vragen</h2>{faq(xs)}</section>'


OCCASIONS = ["Beurzen en vakbeurzen", "Bedrijfsevenementen", "Productlanceringen", "Klantevenementen", "Relatie- en medewerkersdagen"]

# ---------------------------------------------------------------- pages
F_HOME = [
    ("Op welke materialen graveert Fovasto?", "Op hout, glas, metaal en kunstleer. Twijfel je of jouw product geschikt is? Beschrijf het in het contactformulier, dan denken we mee."),
    ("Kan ik mijn eigen logo of tekst laten graveren?", "Ja. We graveren een logo, een naam of een persoonlijke tekst. Je kunt je tekst op deze pagina alvast uitproberen."),
    ("Graveren jullie ook op locatie?", f'Ja. Bij <a href="{url("live-graveren")}">live graveren</a> personaliseren we producten op jouw beurs, bedrijfsfeest of evenement terwijl bezoekers toekijken.'),
    ("Maken jullie ook naamborden en deurbordjes?", f'Ja. Bedrijfsnaamborden, deurbordjes en complete <a href="{url("bewegwijzering")}">bewegwijzering</a> maken we op maat.'),
    ("Hoe vraag ik een offerte aan?", f'Via de <a href="{url("contact")}">contactpagina</a>. Vermeld wat je wilt laten graveren, op welk materiaal en in welk aantal.'),
]

HOME = f"""<section class="wrap phead home"><div><h1>Lasergraveren, naamborden en relatiegeschenken op maat</h1><p>Fovasto graveert je logo, naam of tekst in hout, glas, metaal en kunstleer. Ook live op je evenement.</p>
<div class="btns">{btn("Offerte aanvragen", url("contact"))}{btn("Bekijk voorbeelden", url("voorbeelden"), "ghost")}</div></div>
<div class="shot whole engrave">{img("typeplaatjes", eager=True)}<div class="blank">{img("typeplaatjes-blanco", eager=True, alt="")}</div><i class="beam" aria-hidden="true"></i></div></section>
{cards("Wat we doen", [("wijnkist", "Graveertechniek", "Je logo, naam of tekst in hout, glas, metaal of kunstleer.", "graveertechniek"), ("hotelborden", "Bewegwijzering", "Wegwijzers, bedrijfsnaamborden en deurbordjes op maat.", "bewegwijzering"), ("live-graveren", "Live graveren", "Producten personaliseren op je beurs of evenement.", "live-graveren"), ("onderzetters", "Relatiegeschenken", "Gegraveerde geschenken met logo of naam.", "relatiegeschenken")])}
{studio()}
{steps()}
{faqsec(F_HOME)}"""

F_GRAV = [
    ("Wat kan ik laten graveren?", "Denk aan persoonlijke cadeaus, onderzetters, relatiegeschenken en naambordjes. Voor maatwerk kijken we samen naar het product en het materiaal."),
    ("Wat moet ik aanleveren?", "Je tekst of logo, het materiaal of product dat je in gedachten hebt en het gewenste aantal. Een logo als vectorbestand (SVG, AI, EPS of PDF) geeft de scherpste lijnen."),
    ("Slijt een lasergravure?", "Een gravure ligt in het materiaal zelf en niet erop, zoals inkt of een sticker. Daardoor kan de afbeelding niet loslaten."),
]
GRAV = phead("graveertechniek", "Lasergraveren op hout, glas, metaal en kunstleer", "Met je logo, naam of persoonlijke tekst. Van een enkel cadeau tot een serie voor je bedrijf.", "wijnkist") + f"""
{cards("Materialen", [("wijnkist", "Hout", "De laser verkleurt de bovenlaag. De nerf blijft zichtbaar, dus elk stuk is anders.", ""), ("wijnglazen", "Glas", "Een mat, wit beeld. Mooi voor initialen en een datum.", ""), ("typeplaatjes", "Metaal", "Scherp en goed leesbaar. Geschikt voor logo's, nummers en codes.", ""), ("onderzetters", "Kunstleer", "Een donkere tint in het oppervlak. Voor onderzetters en notitieboeken.", "")])}
{studio()}
{faqsec(F_GRAV)}"""

F_BEW = [
    ("Welke borden maakt Fovasto?", "Bewegwijzering, bedrijfsnaamborden en deurbordjes. Alles wordt op maat gemaakt."),
    ("Kunnen de borden in onze huisstijl?", "Ja. Lever je logo en huisstijl aan, dan stemmen we het ontwerp en het materiaal daarop af."),
    ("Wat heb je nodig voor een offerte?", "Het aantal borden, de teksten, de gewenste maten en of ze binnen of buiten komen te hangen. Een foto van de plek helpt."),
]
BEW = phead("bewegwijzering", "Bewegwijzering en naamborden op maat", "Duidelijke borden voor kantoor, hotel, winkel of werkplaats, afgestemd op je huisstijl.", "naamborden") + f"""
{cards("Soorten borden", [("hotelborden", "Bewegwijzering", "Wegwijzers, naambordjes en deurhangers in één stijl.", ""), ("veiligheidsborden", "Veiligheidsborden", "Waarschuwingen en instructies die direct opvallen.", ""), ("typeplaatjes", "Typeplaatjes", "Metalen plaatjes met tekst, nummers, QR-code of barcode.", "")])}
{steps()}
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
LIVEP = phead("live-graveren", "Live graveren op je beurs of evenement", "We personaliseren producten ter plekke. Bezoekers kijken toe en nemen het resultaat direct mee.", "live-graveren") + f"""
{items("Waarom live graveren", WHY)}
{split("evenement-zaal", "Voor welke evenementen", chips(OCCASIONS))}
{faqsec(F_LIVE)}"""

F_REL = [
    ("Kan elk geschenk een eigen naam krijgen?", "Ja, personaliseren met namen of initialen is mogelijk. Lever de namen aan in een lijst, dan nemen we die mee in de offerte."),
    ("Welke geschenken zijn geschikt?", "Producten van hout, glas, metaal en kunstleer. Bijvoorbeeld drinkflessen, glazen, notitieboeken, onderzetters en wijnkisten."),
    ("Ook voor een persoonlijk cadeau?", "Zeker. Een enkel cadeau voor een verjaardag, jubileum of bruiloft is net zo welkom als een zakelijke opdracht."),
]
REL = phead("relatiegeschenken", "Relatiegeschenken met logo of naam", "Gegraveerde geschenken voor relaties, collega's en persoonlijke gelegenheden.", "geschenkset") + f"""
{cards("Ideeën voor geschenken", [("wijnkist", "Wijnkisten", "Een houten kist met je eigen tekst of ontwerp op het deksel.", ""), ("wijnglazen", "Glazen", "Met initialen, een datum of een korte wens.", ""), ("onderzetters", "Onderzetters", "Praktisch geschenk van kunstleer met je logo.", "")])}
{steps()}
{faqsec(F_REL)}"""

EVENTS = phead("media-events", "Ondersteuning voor media en events", "Praktische hulp bij evenementen, presentaties en producties, van voorbereiding tot uitvoering.", "evenement-zaal") + f"""
{items("Wat we doen", [("Opbouw", "Hulp bij het opbouwen van je evenement of presentatie."), ("Eventtechniek", "Technische ondersteuning bij evenementen en producties."), ("Inzet op locatie", "Praktische hulp op de dag zelf.")])}
{split("live-graveren", "Te combineren met live graveren", f"<p>Laat gasten een product meenemen waarop ter plekke hun naam is gegraveerd.</p><p><a class=link href={url('live-graveren')}>Meer over live graveren</a></p>")}"""

GAL = [("typeplaatjes", "Typeplaatjes", "Metaal"), ("wijnkist", "Wijnkist", "Hout"), ("wijnglazen", "Wijnglazen", "Glas"), ("hotelborden", "Bewegwijzering", "Voor hotel en kantoor"), ("onderzetters", "Onderzetters", "Kunstleer"),
       ("naamborden", "Naamborden", "Hout, metaal en acrylaat"), ("geschenkset", "Geschenkset", "Diverse materialen"), ("veiligheidsborden", "Veiligheidsborden", "Voor techniek en industrie"), ("trofeeen", "Awards", "Glas en metaal")]
VOORB = f"""<section class="wrap first">{crumb("voorbeelden")}<h1>Voorbeelden</h1><p class="lede">Een indruk van producten en materialen die we kunnen graveren.</p>
<ul class="cards n3">{"".join(f'<li class="card">{shot(n, "(max-width:760px) 60vw, 33vw", i < 3)}<h2>{t}</h2><p>{m}</p></li>' for i, (n, t, m) in enumerate(GAL))}</ul></section>"""

VAL = [("Karakter", "Strak, industrieel en herkenbaar."), ("Precisie", "Oog voor materiaal en afwerking."), ("Flexibel", "Maatwerk, opdrachten en ondersteuning op locatie."), ("Persoonlijk", "Direct contact en korte lijnen.")]
OVER = phead("over-fovasto", "Over Fovasto", "Fovasto uit Capelle aan den IJssel staat voor vakmanschap, precisie en een hoogwaardige afwerking.", "naamborden") + f"""
{items("Waar we voor staan", VAL)}
{split("geschenkset", "Van een geschenk tot een evenement", f"<p>We zijn gespecialiseerd in lasergraveren, bewegwijzering en het personaliseren van producten. Bij elke opdracht denken we mee over aanpak, materiaal, presentatie en afwerking.</p><p><a class=link href={url('voorbeelden')}>Bekijk voorbeelden</a></p>")}"""

F_CON = [
    ("Wat zet ik in mijn aanvraag?", "Wat je wilt laten graveren, het materiaal, het aantal, de tekst of het logo en wanneer je het nodig hebt."),
    ("Ik weet nog niet welk materiaal ik wil. Is dat erg?", f'Nee. Vertel waar het voor is, dan denken we mee. Op de pagina <a href="{url("graveertechniek")}">graveertechniek</a> zie je hoe elk materiaal reageert.'),
    ("Kan ik langskomen?", "Neem eerst contact op, dan spreken we samen een moment af."),
]
SUBJ = ["Lasergraveren", "Bewegwijzering en naamborden", "Live graveren op locatie", "Relatiegeschenken", "Media en events", "Iets anders"]
direct = (f'<li>{icon("phone")}<div><b>Telefoon</b><a href="tel:{TEL.replace(" ", "")}">{TEL}</a></div></li>' if TEL else "") + (f'<li>{icon("envelope-simple")}<div><b>E-mail</b><a href="mailto:{MAIL}">{MAIL}</a></div></li>' if MAIL else "")
CONTACT = f"""<section class="wrap contact"><div>{crumb("contact")}<h1>Contact en offerte</h1><p class="lede">Vertel wat je wilt laten graveren. We denken mee over materiaal, ontwerp en afwerking.</p>
<ul class="info">{direct}<li>{icon("map-pin")}<div><b>Adres</b><address>{STREET}<br>{ZIP} {CITY}</address><a class="link" href="{ROUTE}" target="_blank" rel="noopener">Plan je route</a></div></li><li>{icon("buildings")}<div><b>KvK-nummer</b>{KVK}</div></li></ul></div>
<form class="cform" data-form data-mail="{MAIL}" data-thanks="{url("bedankt-voor-uw-aanvraag")}" novalidate>
<div class="two"><div class="f"><label for="naam">Naam</label><input id="naam" name="naam" required autocomplete="name" aria-describedby="e-naam"><p class="err" id="e-naam"></p></div>
<div class="f"><label for="email">E-mail</label><input id="email" name="email" type="email" required autocomplete="email" aria-describedby="e-email"><p class="err" id="e-email"></p></div></div>
<div class="two"><div class="f"><label for="tel">Telefoon (niet verplicht)</label><input id="tel" name="telefoon" type="tel" autocomplete="tel"></div>
<div class="f"><label for="ond">Onderwerp</label><select id="ond" name="onderwerp">{"".join(f"<option>{s}</option>" for s in SUBJ)}</select></div></div>
<div class="f"><label for="bericht">Je bericht</label><textarea id="bericht" name="bericht" rows="5" required aria-describedby="e-bericht"></textarea><p class="err" id="e-bericht"></p></div>
<div class="hp" aria-hidden="true"><label for="fax">Fax</label><input id="fax" name="_honey" tabindex="-1" autocomplete="off"></div>
<p class="small">We gebruiken je gegevens alleen om je aanvraag te beantwoorden. Lees de <a class="link" href="{url("privacy")}">privacyverklaring</a>.</p>
<button class="btn">Aanvraag versturen</button><p class="status" role="status"></p></form></section>
<section class="wrap"><div class="map"><img src="{P}img/kaart.svg" width="1600" height="1000" alt="Plattegrond van de straten rond {STREET} in {CITY}" loading="lazy"><span class="pin" aria-hidden="true">{icon("map-pin")}</span><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">&copy; OpenStreetMap-bijdragers</a></div></section>
{faqsec(F_CON)}"""

THANKS = f"""<section class="wrap solo"><h1>Bedankt voor je aanvraag</h1><p class="lede">Je aanvraag is verzonden. We nemen zo spoedig mogelijk contact met je op.</p>{btn("Naar de homepage", P)}</section>"""
E404 = f"""<section class="wrap solo"><h1>Pagina niet gevonden</h1><p class="lede">De pagina bestaat niet of is verplaatst.</p>{btn("Naar de homepage", P)}</section>"""

via = " Het formulier wordt technisch verwerkt door FormSubmit, dat je bericht als e-mail aan ons doorstuurt." if MAIL else ""
PRIV = f"""<section class="wrap first legal"><h1>Privacyverklaring</h1><p>Laatst bijgewerkt: 28 december {YEAR}</p>
<h2>Wie zijn wij</h2><p>Fovasto, {STREET}, {ZIP} {CITY}, KvK {KVK}, is verantwoordelijk voor de verwerking van persoonsgegevens via deze website.</p>
<h2>Welke gegevens we verwerken</h2><p>Als je het contactformulier invult, verwerken we je naam, e-mailadres, eventueel je telefoonnummer en de inhoud van je bericht.{via}</p>
<h2>Waarom</h2><p>We gebruiken deze gegevens om je aanvraag te beantwoorden en eventueel een offerte op te stellen. De grondslag is het uitvoeren van stappen op jouw verzoek voor een mogelijke overeenkomst.</p>
<h2>Bewaren en delen</h2><p>We bewaren je gegevens niet langer dan nodig is voor je aanvraag of opdracht, tenzij de wet een langere termijn voorschrijft. We verkopen je gegevens niet.</p>
<h2>Cookies</h2><p>Deze website plaatst geen cookies en gebruikt geen volgsoftware. Lettertypen, beelden en de plattegrond staan op de website zelf. De knop Plan je route opent Google Maps; daar geldt het privacybeleid van Google.</p>
<h2>Hosting</h2><p>De hostingpartij kan technische gegevens zoals je IP-adres vastleggen om de website veilig en bereikbaar te houden.</p>
<h2>Jouw rechten</h2><p>Je kunt vragen om inzage, correctie of verwijdering van je gegevens, bezwaar maken of je gegevens laten overdragen. Neem daarvoor <a href="{url("contact")}">contact</a> met ons op. Je kunt ook een klacht indienen bij de Autoriteit Persoonsgegevens.</p></section>"""

# slug: (title <= 60, description <= 158, body, faq, service name, og image, indexable)
PAGES = {
    "": ("Lasergraveren, live graveren en bewegwijzering | Fovasto", "Lasergraveren op hout, glas, metaal en kunstleer. Naamborden, relatiegeschenken en live graveren op evenementen. Vraag een offerte aan.", HOME, F_HOME, None, True),
    "graveertechniek": ("Lasergraveren op hout, glas, metaal en kunstleer | Fovasto", "Laat je logo, naam of tekst lasergraveren op hout, glas, metaal of kunstleer. Bekijk per materiaal het resultaat en vraag een offerte aan.", GRAV, F_GRAV, "Lasergraveren", True),
    "bewegwijzering": ("Bewegwijzering en naamborden op maat | Fovasto", "Bewegwijzering, bedrijfsnaamborden en deurbordjes op maat, gegraveerd met aandacht voor uitstraling en afwerking. Vraag een offerte aan bij Fovasto.", BEW, F_BEW, "Bewegwijzering en naamborden", True),
    "live-graveren": ("Live graveren op beurs of evenement | Fovasto", "Live lasergraveren op je beurs, bedrijfsfeest of productlancering. Bezoekers zien hun naam verschijnen en nemen het product direct mee.", LIVEP, F_LIVE, "Live graveren op locatie", True),
    "relatiegeschenken": ("Relatiegeschenken graveren met logo of naam | Fovasto", "Gegraveerde relatiegeschenken met logo en naam: glazen, notitieboeken, drinkflessen, onderzetters en complete geschenksets. Ook voor een enkel cadeau.", REL, F_REL, "Gegraveerde relatiegeschenken", True),
    "media-events": ("Ondersteuning voor media en events | Fovasto", "Ondersteuning bij evenementen, presentaties en producties: opbouw, eventtechniek en praktische inzet op locatie. Te combineren met live graveren.", EVENTS, None, "Ondersteuning voor media en events", True),
    "voorbeelden": ("Voorbeelden van lasergravures | Fovasto", "Bekijk voorbeelden van lasergravures in hout, glas, metaal en kunstleer. Van typeplaatje en wijnkist tot naambord en award.", VOORB, None, None, True),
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
    closing = "" if slug in ("contact", "privacy", "404", "bedankt-voor-uw-aanvraag") else f'<div class="fcta"><h2>Iets laten graveren?</h2>{btn("Offerte aanvragen", url("contact"))}</div>'
    canon = f'<link rel="canonical" href="{absu(slug)}">' if slug != "404" else ""
    html = f"""<!doctype html>
<html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="only light">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><meta name="robots" content="{robots}">{canon}
<meta property="og:type" content="website"><meta property="og:locale" content="nl_NL"><meta property="og:site_name" content="Fovasto"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{absu(slug)}"><meta property="og:image" content="{BASE}img/og.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{P}img/icon-32.png" sizes="32x32"><link rel="icon" href="{P}img/icon-192.png" sizes="192x192"><link rel="apple-touch-icon" href="{P}img/icon-180.png"><meta name="theme-color" content="#07090d">
<link rel="preload" href="{P}fonts/general-sans.woff2" as="font" type="font/woff2" crossorigin>
<style>{css}</style>
<script type="application/ld+json">{ld(slug, title, desc, faqs, service)}</script></head>
<body><a class="skip" href="#inhoud">Naar de inhoud</a>
<header class="nav"><div class="bar">{logo()}<nav aria-label="Hoofdmenu">{links}</nav></div><a class="btn navcta" href="{url("contact")}"{" aria-current=page" if slug == "contact" else ""}>Contact</a>
<details class="menu"><summary aria-label="Menu">{icon("list")}{icon("x")}</summary><nav aria-label="Mobiel menu">{links}{more}</nav></details></header>
<main id="inhoud">{body}</main>
<div class="foot" role="contentinfo">{closing}
<div class="fcols"><div>{logo("logo flogo")}<p>Lasergraveren, bewegwijzering en live graveren op locatie.</p></div>
<nav aria-label="Diensten"><p>Diensten</p>{"".join(f'<a href="{url(s)}">{esc(t)}</a>' for s, t in NAV[:4] + MORE[:1])}</nav>
<nav aria-label="Pagina's"><p>Fovasto</p><a href="{P}">Home</a><a href="{url("voorbeelden")}">Voorbeelden</a><a href="{url("over-fovasto")}">Over Fovasto</a><a href="{url("contact")}">Contact</a></nav>
<div><p>Adres</p><address>{STREET}<br>{ZIP} {CITY}</address>{f'<a href="tel:{TEL.replace(" ", "")}">{TEL}</a>' if TEL else ""}{f'<a href="mailto:{MAIL}">{MAIL}</a>' if MAIL else ""}</div></div>
<div class="fbot"><span>&copy; {YEAR} Fovasto</span><span>KvK {KVK}</span><a href="{url("privacy")}">Privacyverklaring</a><a class="fb" href="https://funnelbricks.com" target="_blank" rel="noopener">Powered by <img src="{P}img/funnelbricks.svg" width="16" height="16" alt="">Funnelbricks</a></div></div>
<script src="{P}js/site.js?v={ver}" defer></script></body></html>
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
    css = re.sub(r"\s*\n\s*", "", re.sub(r"/\*.*?\*/", "", css, flags=re.S)).replace("url(fonts/", f"url({P}fonts/").replace("url(img/", f"url({P}img/")
    ver = hashlib.sha1((ROOT / "js" / "site.js").read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8]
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
