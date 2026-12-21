CACHE_TTL_SEC = 600
WEEKDAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WEEKDAY_SR = {
    "Monday": "Ponedeljak",
    "Tuesday": "Utorak",
    "Wednesday": "Sreda",
    "Thursday": "Četvrtak",
    "Friday": "Petak",
    "Saturday": "Subota",
    "Sunday": "Nedelja",
}
ACHIEVEMENT_INFO = {
    "Noćna ptica 🦉": {
        "description": "Najviše popijenih piva između 23:00 i 04:00.",
    },
    "Ranoranilac 🌅": {
        "description": "Najviše popijenih piva između 04:00 i 11:00.",
    },
    "Vikendaš 🏖️": {
        "description": "Najviše piva petkom uveče i tokom vikenda.",
    },
    "Sprinter ⚡": {
        "description": "Najviše piva u jednoj sesiji (razmak ≤ 3h).",
    },
    "Maratonac 🏃": {
        "description": "Najduži niz dana sa bar jednim pivom.",
        "unit": "dana zaredom",
    },
    "Povratak kralja 👑": {
        "description": "Najveći povratak nakon ≥7 dana pauze (u 3 dana).",
    },
}

AGG_FREQ_MAP = {
    "Hour": "h",
    "Day": "D",
    "Week": "W",
}
AGG_LABELS_SR = {"Hour": "Sat", "Day": "Dan", "Week": "Sedmica"}
# hourly buckets over longer ranges turn into thousands of points
MAX_HOURLY_RANGE_DAYS = 14
MAX_BEERS_PER_ENTRY = 10
CARRY_THRESHOLD_PCT = 4
