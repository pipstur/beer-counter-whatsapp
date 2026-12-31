"""Serbian copy and tuning knobs for the yearly Wrapped recap."""

# Rough per-beer estimates for the "in perspective" slides (0.5 l can)
LITERS_PER_BEER = 0.5
RSD_PER_BEER = 200
RSD_PER_EUR = 117
KCAL_PER_BEER = 215
KCAL_PER_BUREK = 850
CAN_HEIGHT_M = 0.168
BATHTUB_LITERS = 150
KOPAONIK_M = 2017
# (name in the "X times ..." sentence, height in meters), ascending
LANDMARKS = [
    ("košarkaški koš", 3.05),
    ("zgrada od deset spratova", 30),
    ("Hram Svetog Save", 82),
    ("Beograđanka", 101),
    ("Avalski toranj", 205),
    ("Kopaonik", KOPAONIK_M),
]

MONTHS_SR = [
    "Januar",
    "Februar",
    "Mart",
    "April",
    "Maj",
    "Jun",
    "Jul",
    "Avgust",
    "Septembar",
    "Oktobar",
    "Novembar",
    "Decembar",
]
MONTHS_GEN = [
    "januara",
    "februara",
    "marta",
    "aprila",
    "maja",
    "juna",
    "jula",
    "avgusta",
    "septembra",
    "oktobra",
    "novembra",
    "decembra",
]

# fixed-date holidays as (month, day); Orthodox Easter and Good Friday are added per year
HOLIDAYS = {
    (1, 1): "Nova godina 🎆",
    (1, 7): "Božić 🎄",
    (1, 14): "Srpska nova godina 🥂",
    (2, 14): "Dan zaljubljenih 💘",
    (2, 15): "Sretenje 🇷🇸",
    (3, 8): "Dan žena 🌷",
    (5, 1): "Prvi maj 🍖",
    (6, 28): "Vidovdan ⚔️",
    (10, 31): "Noć veštica 🎃",
    (12, 31): "Doček 🎉",
}
EASTER_NAME = "Vaskrs 🥚"
GOOD_FRIDAY_NAME = "Veliki petak ✝️"

# a user needs this many beers before their habits say anything
MIN_BEERS_FOR_TYPE = 15
# a trait must be at least this extreme (percentile among regulars) to define someone
MIN_TRAIT_PCT = 0.75
# only the very top of the volume ranking counts as a legend
LEGEND_TOP_SHARE = 0.03
GHOST_MAX_ENTRIES = 2
NEWBIE_DAYS = 60
MIA_IDLE_DAYS = 120
# an hour counts as "social" when at least this many people posted in it
SOCIAL_CROWD = 3
# short spans would make anyone look perfectly regular
COVERAGE_MIN_SPAN_DAYS = 45
# hours with more posters than this are group-wide parties, not duos
SYNC_MAX_CROWD = 40
DUO_MIN_SHARED = 15
BUDDY_MIN_SHARED = 3
FORECAST_WINDOW_DAYS = 90
MILESTONES = [1, 10, 50, 100, 250, 500, 1000, 2000, 5000]
# senders without a WhatsApp name (see data/utils/data_utils.py) are left out of the recap
HIDDEN_USERS = ["unknown"]

# persona key -> (trait column, minimum raw value for the trait to count).
# Order is the tie-break priority. A minimum of None means "top LEGEND_TOP_SHARE".
PERSONA_TRAITS = {
    "legend": ("total", None),
    "night": ("night", 0.35),
    "morning": ("morning", 0.06),
    "day": ("day", 0.25),
    "weekend": ("weekend", 0.65),
    "weekday": ("weekday", 0.55),
    "regular": ("coverage", 0.3),
    "tornado": ("per_day", 4.5),
    "crate": ("per_entry", 2.5),
    "yoyo": ("volatility", 0.9),
    "social": ("social", 0.5),
}

# DNA radar axes: label -> trait column
RADAR_AXES = {
    "Noć": "night",
    "Vikend": "weekend",
    "Intenzitet": "per_day",
    "Redovnost": "coverage",
    "Društvo": "social",
    "Količina": "total",
}

PERSONAS = {
    "legend": {
        "name": "Legenda",
        "emoji": "🐐",
        "colors": ["#FFD23F", "#FF6B35"],
        "ink": "#2B0A00",
        "tagline": "Nije čovek. Institucija.",
        "desc": "Kad neko kaže „ekipa pije”, misli na tebe. Tvoj broj piva ima svoj "
        "poštanski broj, a jetra zaslužuje orden za hrabrost.",
        "prophecy": "2027: postavljanje biste u tvoju čast. Od čepova.",
    },
    "night": {
        "name": "Noćna ptica",
        "emoji": "🦉",
        "colors": ["#2E1A6B", "#7B2FF7"],
        "ink": "#F1EAFF",
        "tagline": "Sunce? Ne poznajem.",
        "desc": "Tvoj dan počinje kad se gase svetla. Između ponoći i četiri ujutru ti "
        "si zakon, a doručak ti je poslednje pivo.",
        "prophecy": "2027: zavese za zamračivanje kao najbolja investicija godine.",
    },
    "morning": {
        "name": "Ranoranilac",
        "emoji": "🌅",
        "colors": ["#FF9A3C", "#FFD56B"],
        "ink": "#3A1500",
        "tagline": "Ko rano rani, pivo hvata.",
        "desc": "Dok drugi kuvaju kafu, ti otvaraš prvo. Pivo pre podne je tvoj lični "
        "pogled na zdrav doručak.",
        "prophecy": "2027: kafa će te zvati da pita gde je pogrešila.",
    },
    "day": {
        "name": "Roštilj majstor",
        "emoji": "🍖",
        "colors": ["#E4572E", "#F3A712"],
        "ink": "#2A0800",
        "tagline": "Ručak bez piva je samo užina.",
        "desc": "Najjači si od podneva do šest: roštilj, bašta, terasa, sunce. Pivo ti je "
        "prilog uz sve.",
        "prophecy": "2027: sezona roštilja počinje u februaru. Tvoja odluka.",
    },
    "weekend": {
        "name": "Vikend ratnik",
        "emoji": "🏖️",
        "colors": ["#00B4D8", "#90E0EF"],
        "ink": "#00222B",
        "tagline": "Od ponedeljka do četvrtka svetac.",
        "desc": "Radnim danima primer uzornog ponašanja, a u petak u šest počinje "
        "transformacija. Vikend traje do ponedeljka ujutru.",
        "prophecy": "2027: 52 vikenda. Plan je da se iskoristi svaki.",
    },
    "weekday": {
        "name": "Radnička klasa",
        "emoji": "💼",
        "colors": ["#3A86FF", "#8338EC"],
        "ink": "#F0EEFF",
        "tagline": "Ponedeljak? Pa šta.",
        "desc": "Za tebe je svaki dan petak. Utorak uveče, sreda posle posla — pivo ne "
        "gleda kalendar, a ni ti.",
        "prophecy": "2027: kolege će konačno shvatiti zašto ti je sreda omiljeni dan.",
    },
    "regular": {
        "name": "Penzioner",
        "emoji": "🧓",
        "colors": ["#6A994E", "#A7C957"],
        "ink": "#102000",
        "tagline": "Pivce dnevno, lekar preporučio.",
        "desc": "Redovno kao penzija. Bez preterivanja, ali i bez preskakanja: tvoj "
        "kalendar izgleda kao da ga je pravio švajcarski sat.",
        "prophecy": "2027: rezervisano mesto na klupi ispred prodavnice. Sa natpisom.",
    },
    "tornado": {
        "name": "Tornado",
        "emoji": "🌪️",
        "colors": ["#D00000", "#FF7B00"],
        "ink": "#FFF1E0",
        "tagline": "Retko, ali kad krene...",
        "desc": "Ne pojavljuješ se često, ali kad se pojaviš, ostaje pustoš. Tvoj prosek "
        "po danu je nekome cela nedelja.",
        "prophecy": "2027: meteorolozi izdaju upozorenje pre svakog tvog izlaska.",
    },
    "crate": {
        "name": "Gajbaš",
        "emoji": "📦",
        "colors": ["#8D5524", "#E0AC69"],
        "ink": "#1E0D00",
        "tagline": "Ne slikaš pivo. Slikaš inventar.",
        "desc": "Zašto slikati jedno pivo kad može cela gajba? Tvoje slike izgledaju kao "
        "popis robe u magacinu.",
        "prophecy": "2027: lokalni market ti pravi karticu lojalnosti sa tvojim licem.",
    },
    "yoyo": {
        "name": "Jo-jo",
        "emoji": "🎢",
        "colors": ["#FF006E", "#FB5607"],
        "ink": "#FFF0F5",
        "tagline": "Mesec suša, mesec potop.",
        "desc": "Tvoj grafik izgleda kao EKG posle treće ture. Ili ništa, ili sve — "
        "sredine nema.",
        "prophecy": "2027: bar jedan „ovaj mesec ne pijem”. I bar jedan koji to nadoknadi.",
    },
    "social": {
        "name": "Društvenjak",
        "emoji": "🍻",
        "colors": ["#F72585", "#FFB703"],
        "ink": "#2B0016",
        "tagline": "Sam? Nikad.",
        "desc": "Kad ti piješ, pije cela ekipa. Tvoje pivo uvek ima društvo, a grupa "
        "oživi čim se pojaviš.",
        "prophecy": "2027: bar deset izlazaka samo zbog tvog „ajde na jedno”.",
    },
    "zen": {
        "name": "Zen pivopija",
        "emoji": "🧘",
        "colors": ["#2EC4B6", "#CBF3F0"],
        "ink": "#002B27",
        "tagline": "Ni previše, ni premalo.",
        "desc": "Savršen balans. Bez jurenja rekorda, bez praćenja trendova, samo "
        "uživanje. Aristotel bi bio ponosan.",
        "prophecy": "2027: isti tempo. Zašto menjati nešto što radi?",
    },
    "ghost": {
        "name": "Duh",
        "emoji": "👻",
        "colors": ["#ADB5BD", "#E9ECEF"],
        "ink": "#1A1D20",
        "tagline": "Bio jednom jedan...",
        "desc": "Jedno pojavljivanje, jedno pivo, i — nestanak. Kažu da te i dalje viđaju "
        "u grupi kad padne mrak.",
        "prophecy": "2027: ovo je tvoja godina. Ili nije. Ko zna.",
    },
    "newbie": {
        "name": "Novajlija",
        "emoji": "🐣",
        "colors": ["#FFE66D", "#FF6B6B"],
        "ink": "#2B0A0A",
        "tagline": "Novo lice, a već se vidi potencijal.",
        "desc": "Novo lice u ekipi, a tempo obećava. Dobrodošlica! Sad počinje pravi trening.",
        "prophecy": "2027: prva puna godina sa nama. Spremi jetru.",
    },
    "mia": {
        "name": "Misterija",
        "emoji": "🫥",
        "colors": ["#495057", "#868E96"],
        "ink": "#F8F9FA",
        "tagline": "Gde si, bre?",
        "desc": "Bilo te je, pa te nije bilo. Ekipa je razmišljala o poternici, ali smo "
        "odlučili da te čekamo.",
        "prophecy": "2027: veliki povratak. Ekipa već hladi pivo.",
    },
    "tourist": {
        "name": "Turista",
        "emoji": "🧳",
        "colors": ["#4CC9F0", "#4361EE"],
        "ink": "#00142B",
        "tagline": "Svratiš, probaš, oceniš.",
        "desc": "Navratiš povremeno, popiješ koje i ideš dalje. Ocena boravka: četiri "
        "od pet zvezdica.",
        "prophecy": "2027: možda duži boravak? Imamo mesta.",
    },
}

# badge key -> display info; "secret" badges are only shown once unlocked
BADGES = {
    "first": {"emoji": "🍺", "name": "Prvo pivo", "desc": "Bar jedno pivo u godini."},
    "club100": {"emoji": "💯", "name": "Klub 100", "desc": "100+ piva."},
    "club500": {"emoji": "🏅", "name": "Klub 500", "desc": "500+ piva."},
    "club1000": {"emoji": "👑", "name": "Klub 1000", "desc": "1000+ piva."},
    "founder": {"emoji": "🗿", "name": "Osnivač", "desc": "Tu od prve nedelje brojanja."},
    "streak7": {"emoji": "🔥", "name": "Nedelja u komadu", "desc": "7 dana zaredom."},
    "night": {"emoji": "🌙", "name": "Noćna smena", "desc": "Pivo između 3 i 6 ujutru."},
    "breakfast": {"emoji": "🍳", "name": "Doručak šampiona", "desc": "Pivo pre 11h."},
    "crate": {"emoji": "📦", "name": "Gajba na slici", "desc": "10+ piva na jednoj slici."},
    "sprint": {"emoji": "⚡", "name": "Sprinter", "desc": "10+ piva u jednoj sesiji."},
    "comeback": {"emoji": "🔁", "name": "Povratnik", "desc": "Povratak posle 30+ dana pauze."},
    "monday": {"emoji": "😤", "name": "Ponedeljak heroj", "desc": "20+ piva ponedeljkom."},
    "everymonth": {"emoji": "📅", "name": "Svaki mesec", "desc": "Aktivnost u 10+ meseci."},
    "king": {"emoji": "🏆", "name": "Kralj meseca", "desc": "Prvo mesto u nekom mesecu."},
    "carry": {"emoji": "⚖️", "name": "Carry", "desc": "Nošenje ekipe cele sedmice."},
    "holiday": {"emoji": "🎉", "name": "Praznično", "desc": "Pivo na praznik."},
    "mia": {
        "emoji": "🫥",
        "name": "Nestanak u akciji",
        "desc": "120+ dana bez piva na kraju godine.",
        "secret": True,
    },
}

# extra group awards on top of compute_achievements: title -> (emoji, description, unit)
EXTRA_AWARDS = {
    "Otvarač": ("🍾", "Najčešće otvara pivski dan.", "dana"),
    "Gasi svetlo": ("💡", "Najčešće poslednje pivo dana.", "dana"),
    "Ponedeljak heroj": ("😤", "Najviše piva ponedeljkom.", "piva"),
    "Ručak sa pivom": ("🍖", "Najviše piva od 12 do 18h.", "piva"),
    "Najverniji": ("📅", "Najviše dana sa bar jednim pivom.", "dana"),
    "Carry kralj": ("⚖️", "Najviše sedmica nošenja ekipe.", "sedmica"),
}
