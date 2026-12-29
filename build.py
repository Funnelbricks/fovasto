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

NAV = [("media-events", "Evenementen"), ("live-graveren", "Live graveren"), ("zakelijk-graveren", "Voor bedrijven"),
       ("voorbeelden", "Voorbeelden"), ("over-fovasto", "Over ons")]
MORE = [("graveertechniek", "Lasergraveren"), ("bewegwijzering", "Bewegwijzering"), ("relatiegeschenken", "Relatiegeschenken"), ("contact", "Contact")]

ALT = {
    "hero-fovasto": "Gegraveerd deurbord, houten onderzetters en een notitieboek met het logo van Fovasto",
    "gravure-staal": "Close-up van tekst die met een laser in geborsteld metaal is gegraveerd",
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
    "ev-congres": "Volle congreszaal met een spreker op het podium en schermen aan beide kanten",
    "ev-presentatie": "Presentatie op een groot scherm voor een zaal vol publiek",
    "ev-opbouw": "Zaal die is ingericht voor een bedrijfsevenement, met ronde tafels en projectieschermen",
    "ev-gala": "Feestzaal met gedekte ronde tafels en kroonluchters",
    "ev-relatiedag": "Gasten proosten met elkaar tijdens een evenement onder sfeerverlichting",
    "ev-bedrijfsfeest": "Collega's aan lange tafels tijdens een bedrijfsfeest",
    "ev-podium": "Paneldiscussie op een rond podium met publiek eromheen",
    "ev-microfoon": "Microfoon op een standaard voor een zaal met gasten",
    "ev-publiek": "Publiek in een donkere zaal tijdens een presentatie",
    "live-stand": "Medewerker van Fovasto geeft een bezoeker op een beurs een gegraveerde drinkfles, met de lasermachine op de achtergrond",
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


# hand-drawn ring around one word; drawn once when it scrolls into view
RING = '<svg viewBox="0 0 200 60" preserveAspectRatio="none" aria-hidden="true"><path pathLength="1" d="M152 9C96 1 22 7 9 29c-9 17 52 27 112 24 52-3 77-14 72-29-4-13-40-18-82-16"/></svg>'


def hl(word):
    return f'<em class="hl">{word}{RING}</em>'


def faq(items):
    return '<div class="faq">' + "".join(f"<details><summary>{q}{icon('plus')}</summary><p>{a}</p></details>" for q, a in items) + "</div>"


MATS = [("metaal", "Metaal"), ("hout", "Hout"), ("leer", "Kunstleer"), ("glas", "Glas")]


def swatch(k, label, i=0):
    return f'<div class="swatch m-{k}" style="--i:{i}"><span class="cutin" data-text aria-hidden="true">Jouw<br>naam</span></div><span>{label}</span>'


def sample():
    """The material card: one text, engraved in all four materials at once."""
    fonts = [("strak", "Strak"), ("sierlijk", "Sierlijk"), ("breed", "Breed")]
    return f"""<form class="sample" action="{url('contact')}" method="get" data-sample>
<ul class="swatches">{"".join(f'<li>{swatch(k, t, i)}</li>' for i, (k, t) in enumerate(MATS))}<li class="beam" aria-hidden="true"></li></ul>
<div class="bench"><div class="f"><label for="st">Probeer je eigen tekst</label><input id="st" name="tekst" maxlength="22" placeholder="Bijvoorbeeld Familie Jansen" autocomplete="off" spellcheck="false"></div>
<div class="f"><label for="lt">Lettertype</label><select id="lt" name="letter">{"".join(f'<option value="{v}">{t}</option>' for v, t in fonts)}</select></div>
<button class="btn">Offerte met deze tekst</button></div></form>"""


def sample_sec():
    return f'<section class="sec panel blue samp"><h2>Bekijk je tekst in vier materialen</h2><p class="lede">Typ een naam of korte tekst en zie hoe die eruitziet in metaal, hout, kunstleer en glas.</p>{sample()}</section>'


STEPS = [("paper-plane-tilt", "Je stuurt je aanvraag", "Vertel wat je wilt laten graveren of wat je evenement nodig heeft, en hoeveel stuks."),
         ("pencil-ruler", "Wij maken een voorstel", "We denken mee over materiaal, ontwerp en uitvoering en sturen je een offerte."),
         ("seal-check", "Wij voeren het uit", "We graveren je opdracht of staan op de dag zelf klaar, en controleren de afwerking.")]


def items(h, xs, lede=""):
    """Dark panel: heading left, the points as rows on the right."""
    li = "".join(f"<li><h3>{a}</h3><p>{b}</p></li>" for a, b in xs)
    return f'<section class="sec panel ink pts"><div><h2>{h}</h2>{f"<p class=lede>{lede}</p>" if lede else ""}</div><ul>{li}</ul></section>'


def steps():
    li = "".join(f'<li><span class="tile">{icon(i)}</span><h3>{a}</h3><p>{b}</p></li>' for i, a, b in STEPS)
    return f'<section class="sec panel grey"><h2>Zo werkt het</h2><ol class="how">{li}</ol></section>'


STATS = [("1", "Aanspreekpunt"), ("3", "Disciplines"), ("4", "Materialen")]


def hero(h1, lede, name, extra="", pos="", video=None, stats=False):
    """Photo or video panel; the h1 lines ('|' separated) sit in white tabs cut into its lower left corner."""
    tabs = "".join(f"<span>{line} </span>" for line in h1.split("|"))
    style = f' style="object-position:{pos}"' if pos else ""
    media = img(name, "(max-width:760px) 100vw, 98vw", True).replace("<img ", f"<img{style} ", 1)
    if video:  # decorative loop over the poster photo; the button satisfies WCAG 2.2.2 (pause moving content)
        media += (f'<video muted loop playsinline preload="metadata" aria-hidden="true" data-auto>'
                 f'<source src="{P}video/{video}-640.mp4" type="video/mp4" media="(max-width:760px)"><source src="{P}video/{video}.mp4" type="video/mp4"></video>'
                 f'<button class="vbtn" type="button" aria-label="Video pauzeren" hidden>{icon("pause")}{icon("play")}</button>')
    st = '<ul class="stats">' + "".join(f"<li><b>{n}</b>{t}</li>" for n, t in STATS) + "</ul>" if stats else ""
    return (f'<section class="hero">{media}<h1 class="tabs">{tabs}</h1></section>'
            f'<div class="wrap hfoot"><p class="lede">{lede}</p><div class="btns">{btn("Offerte aanvragen", url("contact"))}{extra}</div>{st}</div>')


SERVICES = ["Opbouw", "Eventtechniek", "Inzet op locatie", "Live graveren", "Relatiegeschenken", "Bewegwijzering", "Lasergraveren"]


def strip():
    """Running line of services; the second copy only makes the loop seamless."""
    row = "".join(f"<li>{x}</li>" for x in SERVICES)
    return f'<div class="strip"><ul>{row}</ul><ul aria-hidden="true">{row}</ul></div>'


TYPES = [("live-stand", "Beurzen en vakbeurzen", "Live graveren trekt bezoekers naar je stand. Wij regelen de laser, de begeleiding en de opbouw."),
         ("ev-congres", "Bedrijfsevenementen", "Van congres tot jaarafsluiting: opbouw, eventtechniek en praktische hulp op de dag zelf."),
         ("ev-podium", "Productlanceringen", "Een strak podium en techniek die werkt, met een product dat gasten met hun naam mee naar huis nemen."),
         ("ev-relatiedag", "Klantevenementen", "Laat je klanten merken dat ze welkom zijn, met een persoonlijk gegraveerd cadeau."),
         ("ev-bedrijfsfeest", "Relatie- en medewerkersdagen", "Een dag waar je team en relaties nog over praten, met een herinnering die blijft.")]


def etypes(h=None):
    li = "".join(f'<li class="card">{shot(n, "(max-width:760px) 90vw, 33vw")}<h3>{t}</h3><p>{x}</p></li>' for n, t, x in TYPES)
    more = f'<li class="card more"><h3>Iets anders in gedachten?</h3><p>Vertel ons wat je wilt bereiken. We denken mee over de beste aanpak.</p>{btn("Bespreek je evenement", url("contact"), "light")}</li>'
    return f'<section class="wrap sec"><h2>{h or "Voor elk soort " + hl("evenement")}</h2><ul class="cards n3">{li}{more}</ul></section>'


SELF = ["Een partij voor de opbouw, een andere voor de techniek", "Relatiegeschenken los bestellen en laten bedrukken", "Zelf alle planningen op elkaar afstemmen", "Op de dag zelf alles aansturen"]
WITH = ["Opbouw, eventtechniek en inzet op locatie uit één hand", "Live graveren op je stand en cadeaus met je logo", "Direct contact en korte lijnen", "We denken mee van voorbereiding tot uitvoering"]


def compare():
    li = lambda xs, i: "".join(f"<li>{icon(i)}{x}</li>" for x in xs)
    return f"""<section class="sec panel grey cmp"><h2>Minder losse eindjes.<br><span>Eén aanspreekpunt.</span></h2>
<div class="vs"><div><h3>Zelf regelen</h3><p>Je zoekt, boekt en stuurt alle partijen zelf aan, van de voorbereiding tot de dag zelf.</p><ul>{li(SELF, "minus")}</ul></div>
<div class="us"><h3>Met Fovasto</h3><p>Techniek en events onder één naam. Wij nemen het uit handen, inclusief het cadeau dat je gasten meenemen.</p><ul>{li(WITH, "check")}</ul></div></div></section>"""


def materials():
    """Swatch, real product and facts per material; the ids are linked from elsewhere."""
    rows = [("hout", "Hout", "wijnkist", "De laser brandt de bovenlaag donker. De nerf loopt door de letters heen en daardoor is geen stuk hetzelfde.", "Wijnkisten, geschenkkisten, naamborden"),
            ("glas", "Glas", "wijnglazen", "Op glas wordt de gravure mat wit. Je ziet hem het best als er licht op valt.", "Wijnglazen, drinkglazen, awards"),
            ("metaal", "Metaal", "typeplaatjes", "Fijne lijnen, kleine letters en QR-codes blijven scherp leesbaar.", "Typeplaatjes, drinkflessen, deurbordjes"),
            ("leer", "Kunstleer", "onderzetters", "De laser maakt het oppervlak donkerder. De gravure voelt licht verdiept aan.", "Onderzetters, notitieboeken, sleutelhangers")]
    li = "".join(f'<li id="{k}"><div class="swatch m-{k}"><span class="cutin" aria-hidden="true">Fovasto</span></div>{shot(n, "(max-width:760px) 60vw, 30vw")}<div><h3>{t}</h3><p>{x}</p><p class="uses">{u}</p></div></li>' for k, t, n, x, u in rows)
    return f'<section class="wrap sec"><h2>Zo ziet het eruit per materiaal</h2><ul class="mats">{li}</ul></section>'


def cards(h, xs, more=None):
    """(photo, title, text, slug or "", tags): one card style for the whole site."""
    def card(n, t, x, slug, tags=()):
        tg = f'<ul class="tags">{"".join(f"<li>{g}</li>" for g in tags)}</ul>' if tags else ""
        body = f'{shot(n, "(max-width:760px) 90vw, 25vw")}<h3>{t}</h3><p>{x}</p>{tg}'
        return f'<li><a class="card" href="{url(slug)}">{body}</a></li>' if slug else f'<li class="card">{body}</li>'
    head = f'<div class="shead"><h2>{h}</h2>{btn(*more, "dark")}</div>' if more else f"<h2>{h}</h2>"
    return f'<section class="wrap sec">{head}<ul class="cards n{len(xs)}">{"".join(card(*x) for x in xs)}</ul></section>'


def split(name, h, body):
    """Bordered card: photo left, text right."""
    return f'<section class="wrap sec"><div class="intro">{shot(name, "(max-width:760px) 90vw, 45vw")}<div><h2>{h}</h2>{body}</div></div></section>'


def chips(xs):
    return '<ul class="chips">' + "".join(f"<li>{x}</li>" for x in xs) + "</ul>"


def faqsec(xs):
    return (f'<section class="wrap sec faqs"><h2>Je vragen, {hl("beantwoord")}</h2>'
            f'<p>Staat je vraag er niet tussen? <a class="link" href="{url("contact")}">Stel hem gerust</a>.</p>{faq(xs)}</section>')


OCCASIONS = ["Beurzen en vakbeurzen", "Bedrijfsevenementen", "Productlanceringen", "Klantevenementen", "Relatie- en medewerkersdagen"]
EV = [("Live graveren op je stand", f'Bezoekers zien hoe hun naam in een fles of notitieboek verschijnt en nemen hem meteen mee. <a class="link" href="{url("live-graveren")}">Meer over live graveren</a>'),
      ("Opbouw", "Hulp bij het opbouwen van je evenement, je stand of je presentatie."),
      ("Eventtechniek", "Technische ondersteuning bij evenementen, presentaties en producties."),
      ("Inzet op locatie", "Praktische hulp op de dag zelf, zodat alles soepel verloopt.")]


def events(more=True):
    """What Fovasto arranges at an event: one accordion, one photo, the occasions."""
    acc = "".join(f'<details name="ev"{" open" if i == 0 else ""}><summary>{icon("plus")}{t}</summary><p>{x}</p></details>' for i, (t, x) in enumerate(EV))
    cta = btn("Meer over evenementen", url("media-events"), "light") if more else ""
    return f"""<section class="sec panel ink ev"><h2>Wat we {hl("regelen")} op je evenement</h2>
<p class="lede">Van voorbereiding tot uitvoering. We denken mee over wat nodig is en hoe het op de dag zelf soepel verloopt.</p>
<div class="evgrid"><div><div class="acc">{acc}</div>{cta}</div>{shot("ev-opbouw", "(max-width:760px) 90vw, 55vw")}</div></section>"""


BIZ = [("wijnglazen", "Relatiegeschenken", "Glazen, wijnkisten en onderzetters met jullie logo of de naam van de ontvanger.", "relatiegeschenken", ("Glas", "Hout", "Kunstleer")),
       ("naamborden", "Naamborden en bewegwijzering", "Deurbordjes, wegwijzers en bedrijfsnaamborden in jullie huisstijl.", "bewegwijzering", ("Hout", "Metaal", "Acrylaat")),
       ("typeplaatjes", "Typeplaatjes", "Metalen plaatjes met tekst, nummers, QR-code of barcode.", "bewegwijzering", ("Metaal",)),
       ("geschenkset", "Logo op producten", "Drinkflessen, sleutelhangers en notitieboeken met jullie logo, ook in series.", "graveertechniek", ("Metaal", "Hout", "Kunstleer"))]
SUBJ = ["Lasergraveren", "Bewegwijzering en naamborden", "Live graveren op locatie", "Relatiegeschenken", "Evenementen", "Iets anders"]


def cform():
    return f"""<form class="cform" data-form data-mail="{MAIL}" data-thanks="{url("bedankt-voor-uw-aanvraag")}" novalidate>
<div class="two"><div class="f"><label for="naam">Naam</label><input id="naam" name="naam" required autocomplete="name" aria-describedby="e-naam"><p class="err" id="e-naam"></p></div>
<div class="f"><label for="email">E-mail</label><input id="email" name="email" type="email" required autocomplete="email" aria-describedby="e-email"><p class="err" id="e-email"></p></div></div>
<div class="two"><div class="f"><label for="tel">Telefoon (niet verplicht)</label><input id="tel" name="telefoon" type="tel" autocomplete="tel"></div>
<div class="f"><label for="ond">Onderwerp</label><select id="ond" name="onderwerp">{"".join(f"<option>{s}</option>" for s in SUBJ)}</select></div></div>
<div class="f"><label for="bericht">Je bericht</label><textarea id="bericht" name="bericht" rows="5" required aria-describedby="e-bericht"></textarea><p class="err" id="e-bericht"></p></div>
<div class="hp" aria-hidden="true"><label for="fax">Fax</label><input id="fax" name="_honey" tabindex="-1" autocomplete="off"></div>
<p class="small">We gebruiken je gegevens alleen om je aanvraag te beantwoorden. Lees de <a class="link" href="{url("privacy")}">privacyverklaring</a>.</p>
<button class="btn">Aanvraag versturen</button><p class="status" role="status"></p></form>"""


# ---------------------------------------------------------------- pages
F_HOME = [
    ("Wat regelen jullie op een evenement?", f'Opbouw, eventtechniek, praktische inzet op locatie en <a href="{url("live-graveren")}">live graveren</a>. Van voorbereiding tot uitvoering.'),
    ("Op welke materialen kunnen jullie graveren?", f'Op hout, glas, metaal en kunstleer. Bij <a href="{url("graveertechniek")}">lasergraveren</a> zie je hoe elk materiaal reageert.'),
    ("Kunnen jullie ons logo gebruiken?", "Ja. Met een vectorbestand (SVG, AI, EPS of PDF) worden de lijnen het scherpst."),
    ("Kan ik ook één stuk laten maken?", "Ja. Een enkel cadeau is net zo welkom als een serie voor je bedrijf."),
]

HOME = hero("Je hele evenement geregeld.|Tot en met het cadeau dat blijft.", "Opbouw, eventtechniek, inzet op locatie en live graveren, van één team. En voor je bedrijf: relatiegeschenken, naamborden en bewegwijzering met jullie logo.",
            "live-stand", btn("Bekijk voorbeelden", url("voorbeelden"), "ghost"), video="events", stats=True) + f"""
{strip()}
{events()}
{etypes()}
{compare()}
{cards("Graveren voor bedrijven", BIZ, ("Alles voor bedrijven", url("zakelijk-graveren")))}
{sample_sec()}
<section class="sec panel grey start">{shot("live-graveren", "(max-width:760px) 90vw, 40vw")}<div><h2>Laten we {hl("beginnen")}</h2>
<p class="lede">Vertel wat je wilt laten graveren of wat je evenement nodig heeft. We denken mee en sturen je een voorstel.</p>{cform()}</div></section>
{faqsec(F_HOME)}"""

F_GRAV = [
    ("Wat moet ik aanleveren?", "Je tekst of logo, het product of materiaal en het aantal. Een vectorbestand (SVG, AI, EPS of PDF) geeft de scherpste lijnen."),
    ("Kan een gravure slijten?", "De laser verandert het materiaal zelf. Er ligt dus geen inkt of folie op die los kan laten."),
]
GRAV = hero("Lasergraveren op hout,|glas, metaal en kunstleer", "Een laser brandt je logo, naam of tekst in het materiaal. We doen dat voor één cadeau en voor hele series.", "gravure-staal", video="laser") + f"""
{materials()}
{sample_sec()}
{steps()}
{faqsec(F_GRAV)}"""

F_BEW = [
    ("Welke borden maakt Fovasto?", "Bewegwijzering, bedrijfsnaamborden, deurbordjes en typeplaatjes, allemaal op maat."),
    ("Kunnen de borden in onze huisstijl?", "Ja. Lever je logo en huisstijl aan, dan stemmen we het ontwerp en het materiaal daarop af."),
    ("Wat heb je nodig voor een offerte?", "Het aantal borden, de teksten, de gewenste maten en of ze binnen of buiten komen te hangen."),
]
BEW = hero("Bewegwijzering|en naamborden op maat", "Van één deurbordje tot alle borden in een gebouw. We maken ze in de stijl van je bedrijf.", "naamborden") + f"""
{cards("Borden die we maken", [("hotelborden", "Bewegwijzering", "Wegwijzers, kamernummers en deurhangers die bij elkaar horen.", ""), ("veiligheidsborden", "Veiligheidsborden", "Waarschuwingen en instructies voor technische ruimtes en werkplaatsen.", ""), ("typeplaatjes", "Typeplaatjes", "Metalen plaatjes met tekst, nummers, QR-code of barcode.", "")])}
{steps()}
{faqsec(F_BEW)}"""

F_LIVE = [
    ("Voor welke evenementen is live graveren geschikt?", "Voor beurzen en vakbeurzen, bedrijfsevenementen, productlanceringen, klantevenementen en relatie- of medewerkersdagen."),
    ("Wat krijgen bezoekers mee?", "Een product dat ter plekke is voorzien van hun naam, initialen of een persoonlijke boodschap. Welke producten dat zijn, bepalen we samen."),
    ("Wat verzorgt Fovasto op locatie?", "Het graveerproces met professionele apparatuur, persoonlijke begeleiding en aandacht voor presentatie en veiligheid."),
]
WHY = [("Mensen blijven staan", "Een laser die aan het werk is, trekt bekijks. Dat geeft drukte bij je stand."),
       ("Je hebt tijd voor een gesprek", "Een gravure duurt even. In die tijd praat jij met je bezoeker."),
       ("Het cadeau wordt gebruikt", "Een fles met je eigen naam erop laat je niet liggen."),
       ("Wij regelen de techniek", "De apparatuur, de begeleiding en de veiligheid zijn voor ons.")]
LIVEP = hero("Live graveren|op je beurs of evenement", "Bezoekers zien hoe hun naam in een fles of notitieboek verschijnt en nemen hem meteen mee.", "live-graveren") + f"""
{items(f"Wat het je {hl('oplevert')}", WHY, "Live graveren geeft je stand een reden om te blijven staan, en je bezoeker iets om mee naar huis te nemen.")}
{split("ev-publiek", "Waar we voor komen", chips(OCCASIONS) + f'<p><a class="link" href="{url("media-events")}">Wat we nog meer regelen op je evenement</a></p>')}
{steps()}
{faqsec(F_LIVE)}"""

F_REL = [
    ("Kan elk geschenk een eigen naam krijgen?", "Ja, personaliseren met namen of initialen is mogelijk. Lever de namen aan in een lijst, dan nemen we die mee in de offerte."),
    ("Welke geschenken zijn geschikt?", "Producten van hout, glas, metaal en kunstleer. Bijvoorbeeld drinkflessen, glazen, notitieboeken, onderzetters en wijnkisten."),
    ("Ook voor een persoonlijk cadeau?", "Zeker. Een enkel cadeau voor een verjaardag, jubileum of bruiloft is net zo welkom als een zakelijke opdracht."),
]
REL = hero("Relatiegeschenken|met jullie logo of naam", "Een geschenk met een naam erop gaat niet de la in. Kies een product, wij graveren jullie logo of de naam van de ontvanger.", "geschenkset") + f"""
{cards("Geschenken die zich goed laten graveren", [("wijnkist", "Wijnkisten", "Een houten kist met je eigen tekst of ontwerp op het deksel.", "", ("Hout",)), ("wijnglazen", "Glazen", "Met initialen, een datum of een korte wens.", "", ("Glas",)), ("onderzetters", "Onderzetters", "Een set van kunstleer met je logo, in een houder.", "", ("Kunstleer",))])}
{steps()}
{faqsec(F_REL)}"""

F_EV = [
    ("Wat kan Fovasto regelen op een evenement?", "Opbouw, eventtechniek, praktische inzet op locatie en live graveren. We denken mee van voorbereiding tot uitvoering."),
    ("Kunnen we het combineren met live graveren?", "Ja. Dan nemen je gasten een product mee waarop ter plekke hun naam is gegraveerd."),
    ("Wat heb je nodig voor een offerte?", "De datum, de locatie, wat voor evenement het is en waar je hulp bij zoekt. Weet je het nog niet precies, dan denken we mee."),
]
EVENTS = hero("Evenementen,|van opbouw tot live graveren", "Opbouw, eventtechniek, praktische inzet op locatie en live graveren. Van voorbereiding tot uitvoering.", "ev-congres", video="events", stats=True) + f"""
{strip()}
{etypes("Waar we voor komen")}
{events(False)}
{compare()}
{split("live-graveren", "Te combineren met live graveren", f"<p>Laat gasten een product meenemen waarop ter plekke hun naam is gegraveerd. Een laser die aan het werk is, trekt bekijks.</p><p><a class=link href={url('live-graveren')}>Meer over live graveren</a></p>")}
{steps()}
{faqsec(F_EV)}"""

F_ZAK = [
    ("Kunnen jullie ons logo graveren?", "Ja. Met een vectorbestand (SVG, AI, EPS of PDF) worden de lijnen het scherpst."),
    ("Kan elk stuk een eigen naam krijgen?", "Ja. Lever de namen aan in een lijst, dan nemen we die mee in de offerte."),
    ("Komen jullie ook naar ons evenement?", f'Ja. Bij <a href="{url("live-graveren")}">live graveren</a> nemen we de laser mee naar je beurs, bedrijfsfeest of evenement.'),
]
LEVER = [("Je logo", "Een vectorbestand (SVG, AI, EPS of PDF) geeft de scherpste lijnen."),
         ("Aantallen en namen", "Moet elk stuk een eigen naam krijgen? Lever de namen aan in een lijst."),
         ("Je huisstijl", "Voor borden stemmen we het ontwerp en het materiaal af op je huisstijl.")]
ZAK = hero("Zakelijk graveren|met jullie logo of naam", "Relatiegeschenken, naamborden, bewegwijzering en typeplaatjes. Voor één stuk of een hele serie.", "hero-fovasto") + f"""
{cards("Wat we voor bedrijven maken", BIZ)}
{items(f"Wat je {hl('aanlevert')}", LEVER, "Hoe completer je aanvraag, hoe sneller je een voorstel hebt. Weet je iets nog niet, dan denken we mee.")}
{steps()}
{faqsec(F_ZAK)}"""

GAL = [("typeplaatjes", "Typeplaatjes", "Metaal"), ("wijnkist", "Wijnkist", "Hout"), ("wijnglazen", "Wijnglazen", "Glas"), ("hotelborden", "Bewegwijzering", "Voor hotel en kantoor"), ("onderzetters", "Onderzetters", "Kunstleer"),
       ("naamborden", "Naamborden", "Hout, metaal en acrylaat"), ("geschenkset", "Geschenkset", "Diverse materialen"), ("veiligheidsborden", "Veiligheidsborden", "Voor techniek en industrie"), ("trofeeen", "Awards", "Glas en metaal")]
VOORB = f"""<section class="wrap first"><h1>Voorbeelden van ons {hl("graveerwerk")}</h1><p class="lede">Producten en borden, met het materiaal erbij. Staat jouw idee er niet tussen? Vraag het gerust.</p>
<ul class="cards n3">{"".join(f'<li class="card">{shot(n, "(max-width:760px) 90vw, 33vw", i < 3)}<h2>{t}</h2><ul class="tags"><li>{m}</li></ul></li>' for i, (n, t, m) in enumerate(GAL))}</ul></section>"""

VAL = [("Stoer", "Ons werk is strak en industrieel, met staal en hout als basis."), ("Precies", "We letten op het materiaal, de lijn en de afwerking."), ("Professioneel", "Je hebt direct contact met ons, met korte lijnen.")]
OVER = hero("Over Fovasto", "Techniek en events onder één naam. Een graveerbedrijf uit Capelle aan den IJssel dat ook met de laser op locatie komt.", "wijnglazen", pos="50% 62%") + f"""
{items(f"Stoer, precies en {hl('professioneel')}", VAL, "Van een persoonlijk geschenk tot een evenement: we denken mee over aanpak, materiaal, presentatie en afwerking.")}
{split("geschenkset", "Wat we doen", f"<p>Lasergraveren, bewegwijzering, het personaliseren van producten en ondersteuning bij evenementen. We denken mee over het materiaal, de presentatie en de afwerking.</p><p><a class=link href={url('voorbeelden')}>Bekijk voorbeelden</a></p>")}"""

F_CON = [
    ("Wat zet ik in mijn aanvraag?", "Wat je wilt laten graveren, het materiaal, het aantal, de tekst of het logo en wanneer je het nodig hebt. Voor een evenement: de datum, de locatie en waar je hulp bij zoekt."),
    ("Ik weet nog niet welk materiaal ik wil. Kan ik toch aanvragen?", f'Ja. Vertel waar het voor is, dan stellen we iets voor. Bij <a href="{url("graveertechniek")}">lasergraveren</a> zie je hoe elk materiaal reageert.'),
    ("Kan ik langskomen?", "Neem eerst contact op, dan spreken we samen een moment af."),
]
direct = (f'<li>{icon("phone")}<div><b>Telefoon</b><a href="tel:{TEL.replace(" ", "")}">{TEL}</a></div></li>' if TEL else "") + (f'<li>{icon("envelope-simple")}<div><b>E-mail</b><a href="mailto:{MAIL}">{MAIL}</a></div></li>' if MAIL else "")
CONTACT = f"""<section class="sec panel grey start contactp">{shot("live-graveren", "(max-width:760px) 90vw, 40vw", True)}<div><h1>Vraag een {hl("offerte")} aan</h1><p class="lede">Schrijf op wat je wilt laten graveren of wat je evenement nodig heeft. Weet je het nog niet precies, dan denken we mee.</p>
<ul class="info">{direct}<li>{icon("map-pin")}<div><b>Adres</b><address>{STREET}<br>{ZIP} {CITY}</address><a class="link" href="{ROUTE}" target="_blank" rel="noopener">Plan je route</a></div></li><li>{icon("buildings")}<div><b>KvK-nummer</b>{KVK}</div></li></ul>
{cform()}</div></section>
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
    "": ("Graveren voor bedrijven en evenementen | Fovasto", "Graveerwerk voor bedrijven: relatiegeschenken, naamborden en bewegwijzering. Op je evenement regelen we opbouw, eventtechniek en live graveren.", HOME, F_HOME, None, True),
    "graveertechniek": ("Lasergraveren op hout, glas, metaal en kunstleer | Fovasto", "Laat je logo, naam of tekst lasergraveren op hout, glas, metaal of kunstleer. Bekijk per materiaal het resultaat en vraag een offerte aan.", GRAV, F_GRAV, "Lasergraveren", True),
    "bewegwijzering": ("Bewegwijzering en naamborden op maat | Fovasto", "Bewegwijzering, bedrijfsnaamborden en deurbordjes op maat, gegraveerd met aandacht voor uitstraling en afwerking. Vraag een offerte aan bij Fovasto.", BEW, F_BEW, "Bewegwijzering en naamborden", True),
    "live-graveren": ("Live graveren op beurs of evenement | Fovasto", "Live lasergraveren op je beurs, bedrijfsfeest of productlancering. Bezoekers zien hun naam verschijnen en nemen het product direct mee.", LIVEP, F_LIVE, "Live graveren op locatie", True),
    "relatiegeschenken": ("Relatiegeschenken graveren met logo of naam | Fovasto", "Gegraveerde relatiegeschenken met logo en naam: glazen, notitieboeken, drinkflessen, onderzetters en complete geschenksets. Ook voor een enkel cadeau.", REL, F_REL, "Gegraveerde relatiegeschenken", True),
    "media-events": ("Evenementen: opbouw, eventtechniek, live graveren | Fovasto", "Fovasto regelt opbouw, eventtechniek, praktische inzet op locatie en live graveren voor je beurs of bedrijfsevenement. Van voorbereiding tot uitvoering.", EVENTS, F_EV, "Ondersteuning voor evenementen", True),
    "zakelijk-graveren": ("Graveren voor bedrijven met logo of naam | Fovasto", "Relatiegeschenken, naamborden, bewegwijzering en typeplaatjes met jullie logo, gegraveerd met de laser. Voor één stuk of een hele serie.", ZAK, F_ZAK, "Zakelijk lasergraveren", True),
    "voorbeelden": ("Voorbeelden van lasergravures | Fovasto", "Bekijk voorbeelden van lasergravures in hout, glas, metaal en kunstleer. Van typeplaatje en wijnkist tot naambord en award.", VOORB, None, None, True),
    "over-fovasto": ("Over Fovasto, lasergraveren in Capelle aan den IJssel", "Fovasto staat voor vakmanschap, precisie en een hoogwaardige afwerking. Lees hoe we werken aan graveerwerk, borden, evenementen en live graveren.", OVER, None, None, True),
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
           "knowsAbout": ["Lasergraveren", "Bewegwijzering", "Live graveren", "Relatiegeschenken", "Evenementen"]}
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
    closing = "" if slug in ("", "contact", "privacy", "404", "bedankt-voor-uw-aanvraag") else f'<div class="fcta"><h2>Vertel ons wat je nodig hebt</h2>{btn("Offerte aanvragen", url("contact"), "light")}</div>'
    solid = "" if 'class="hero"' in body else ' class="solid"'  # pages without a photo hero get the white nav from the start
    canon = f'<link rel="canonical" href="{absu(slug)}">' if slug != "404" else ""
    html = f"""<!doctype html>
<html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="only light">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><meta name="robots" content="{robots}">{canon}
<meta property="og:type" content="website"><meta property="og:locale" content="nl_NL"><meta property="og:site_name" content="Fovasto"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{absu(slug)}"><meta property="og:image" content="{BASE}img/og.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{P}img/icon-32.png" sizes="32x32"><link rel="icon" href="{P}img/icon-192.png" sizes="192x192"><link rel="apple-touch-icon" href="{P}img/icon-180.png"><meta name="theme-color" content="#07090d">
<link rel="preload" href="{P}fonts/general-sans.woff2" as="font" type="font/woff2" crossorigin>
<style>{css}</style>
<script>document.documentElement.classList.add("js")</script><script type="application/ld+json">{ld(slug, title, desc, faqs, service)}</script></head>
<body{solid}><a class="skip" href="#inhoud">Naar de inhoud</a>
<header class="nav"><div class="bar">{logo()}<nav aria-label="Hoofdmenu">{links}</nav></div><a class="btn navcta" href="{url("contact")}"{" aria-current=page" if slug == "contact" else ""}>Offerte aanvragen</a>
<details class="menu"><summary aria-label="Menu">{icon("list")}{icon("x")}</summary><nav aria-label="Mobiel menu">{links}{more}</nav></details></header>
<main id="inhoud">{body}</main>
<div class="foot" role="contentinfo">{closing}
<div class="fcols"><div>{logo("logo flogo")}<p>Techniek en events onder één naam. Graveerwerk voor bedrijven en ondersteuning op je evenement.</p></div>
<nav aria-label="Diensten"><p>Diensten</p>{"".join(f'<a href="{url(s)}">{esc(t)}</a>' for s, t in NAV[:3] + MORE[:3])}</nav>
<nav aria-label="Pagina's"><p>Fovasto</p><a href="{P}">Home</a><a href="{url("voorbeelden")}">Voorbeelden</a><a href="{url("over-fovasto")}">Over ons</a><a href="{url("contact")}">Contact</a></nav>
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
