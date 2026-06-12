"""
singles_collector.py
====================
Collects credits for the top 10 most-played singles per artist
across 100 major artists (~1000 singles total).

Sources:
  - Last.fm  artist.gettoptracks  → ranked songs + playcount + listeners
  - Genius   search + song detail → full credits via custom_performances

Success metric: lastfm_playcount (clean, reliable, per-song)

No MusicBrainz, no iTunes, no Wikipedia scraping.
Estimated runtime: ~20-30 minutes for 1000 singles.

Output: singles_credits.csv
"""

import re
import time
import sys
import requests
import pandas as pd
from pathlib import Path
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ==============================================================================
# CONFIGURATION
# ==============================================================================

LASTFM_API_KEY = "f1bc818da1441e0637b35f8b47d6148a"
GENIUS_TOKEN   = "LE5QFGpn8wj1BfkvhKgxiOod1bOpQvspj9xF3T4U-9tGWSJLO_PHwn6Qz8bYm6J9"

OUTPUT_FILE    = Path(__file__).parent / "singles_credits.csv"
TRACKS_PER_ARTIST = 30   # 10 hits + 10 mid + 10 deep cuts per artist
LASTFM_POOL       = 50   # fetch top 50 then stratify

# ==============================================================================
# 100 ARTISTS
# ==============================================================================

ARTISTS = [
    # ── Hip-Hop / Rap — established ──────────────────────────────────────────
    "Eminem",
    "Jay-Z",
    "Drake",
    "Kendrick Lamar",
    "Nas",
    "Lil Wayne",
    "Nicki Minaj",
    "J. Cole",
    "Travis Scott",
    "Post Malone",
    "Future",
    "A$AP Rocky",
    "Mac Miller",
    "Tyler the Creator",
    "Childish Gambino",
    "Wiz Khalifa",
    "Big Sean",
    "50 Cent",
    "Lil Baby",
    "Lil Uzi Vert",
    "21 Savage",
    "Juice WRLD",
    "Young Thug",
    "Meek Mill",
    "Ludacris",
    "Snoop Dogg",
    "T.I.",
    "Outkast",
    "Missy Elliott",
    "Chance the Rapper",
    "Logic",
    "Polo G",
    "Gunna",
    "Roddy Ricch",
    "Jack Harlow",
    "Lil Durk",
    "NBA YoungBoy",
    "Rod Wave",
    "Cardi B",
    "Megan Thee Stallion",
    "Doja Cat",
    "2Pac",
    "The Notorious B.I.G.",
    "Nelly",
    # ── Hip-Hop / Rap — classic era ───────────────────────────────────────────
    "Wu-Tang Clan",
    "Beastie Boys",
    "Run-DMC",
    "LL Cool J",
    "Ice Cube",
    "DMX",
    "Ja Rule",
    "Cam'ron",
    "Big Pun",
    "Big L",
    "Scarface",
    "Three 6 Mafia",
    "Lil Jon",
    "Ghostface Killah",
    "Raekwon",
    "Method Man",
    "Redman",
    # ── Hip-Hop / Rap — 2010s critical wave ──────────────────────────────────
    "Rick Ross",
    "Gucci Mane",
    "2 Chainz",
    "Kid Cudi",
    "Wale",
    "Pusha T",
    "ScHoolboy Q",
    "Anderson .Paak",
    "Vince Staples",
    "Joey Bada$$",
    "Freddie Gibbs",
    "Denzel Curry",
    "JID",
    "Cordae",
    "Aminé",
    "Lil Yachty",
    "Migos",
    "Run The Jewels",
    "Flatbush Zombies",
    # ── Hip-Hop / Rap — 2020s new wave ───────────────────────────────────────
    "Pop Smoke",
    "Lil Nas X",
    "DaBaby",
    "Trippie Redd",
    "Playboi Carti",
    "Moneybagg Yo",
    "Kevin Gates",
    "Saweetie",
    "GloRilla",
    "Latto",
    "Ice Spice",
    "Coi Leray",
    "Flo Milli",
    # ── R&B / New Jack Swing — underground to mainstream ────────────────────
    "PARTYNEXTDOOR",
    "NAV",
    "6LACK",
    "Bryson Tiller",
    "Tory Lanez",
    "August Alsina",
    "Trey Songz",
    "Jeremih",
    "Jacquees",
    # ── Pop — mainstream ─────────────────────────────────────────────────────
    "Taylor Swift",
    "Rihanna",
    "Beyonce",
    "Ed Sheeran",
    "Ariana Grande",
    "Lady Gaga",
    "Justin Bieber",
    "The Weeknd",
    "Katy Perry",
    "Adele",
    "Billie Eilish",
    "Olivia Rodrigo",
    "Harry Styles",
    "Dua Lipa",
    "Miley Cyrus",
    "Selena Gomez",
    "Sam Smith",
    "Halsey",
    "Shawn Mendes",
    "Justin Timberlake",
    "Maroon 5",
    "Bruno Mars",
    "P!nk",
    "Avril Lavigne",
    "Kelly Clarkson",
    "Sia",
    "Camila Cabello",
    "Lizzo",
    "Sabrina Carpenter",
    "Bad Bunny",
    # ── Pop — K-pop / Afrobeats ────────────────────────────────────────────────
    "BTS",
    "Blackpink",
    "Burna Boy",
    "Wizkid",
    # ── Pop — classic / icons ─────────────────────────────────────────────────
    "Michael Jackson",
    "Madonna",
    "Whitney Houston",
    "Janet Jackson",
    "Britney Spears",
    "Christina Aguilera",
    "NSYNC",
    "Backstreet Boys",
    "Spice Girls",
    "George Michael",
    "Elton John",
    "David Bowie",
    "Prince",
    "Robbie Williams",
    "Destiny's Child",
    "TLC",
    # ── Pop — 2010s–2020s international ──────────────────────────────────────
    "Charli XCX",
    "Troye Sivan",
    "Zara Larsson",
    "Ava Max",
    "Bebe Rexha",
    "Meghan Trainor",
    "Demi Lovato",
    "Zayn",
    "Niall Horan",
    "Jonas Brothers",
    "Rita Ora",
    "Ellie Goulding",
    "Jessie J",
    "Little Mix",
    "Lewis Capaldi",
    "James Arthur",
    "Leona Lewis",
    "Jason Derulo",
    "Charlie Puth",
    "Lauv",
    "Lorde",
    "Tove Lo",
    "Sigrid",
    "Clean Bandit",
    "George Ezra",
    "Tom Walker",
    "Bastille",
    "Anne-Marie",
    "Regard",
    "Topic",
    # ── R&B / Soul — classic ─────────────────────────────────────────────────
    "Usher",
    "Alicia Keys",
    "John Legend",
    "Chris Brown",
    "Mary J. Blige",
    "Ne-Yo",
    "Frank Ocean",
    "SZA",
    "Miguel",
    "Mariah Carey",
    "Summer Walker",
    "H.E.R.",
    "Khalid",
    "Daniel Caesar",
    "Giveon",
    "Brent Faiyaz",
    "Normani",
    "Erykah Badu",
    "Jill Scott",
    "D'Angelo",
    "Maxwell",
    "Sade",
    "Lauryn Hill",
    "India.Arie",
    "Musiq Soulchild",
    "Anthony Hamilton",
    "Brandy",
    "Monica",
    "Aaliyah",
    "Boyz II Men",
    "New Edition",
    "Bobby Brown",
    "Toni Braxton",
    "Babyface",
    "Tank",
    "Joe",
    # ── R&B — modern ─────────────────────────────────────────────────────────
    "Jazmine Sullivan",
    "Ari Lennox",
    "Lucky Daye",
    "Kehlani",
    "Jhene Aiko",
    "Victoria Monet",
    "Tinashe",
    "Snoh Aalegra",
    "Masego",
    "PJ Morton",
    # ── Rock / Alternative — 2000s–2010s ─────────────────────────────────────
    "Coldplay",
    "Radiohead",
    "Arctic Monkeys",
    "Red Hot Chili Peppers",
    "Foo Fighters",
    "Green Day",
    "Linkin Park",
    "Muse",
    "The Killers",
    "Fall Out Boy",
    "Twenty One Pilots",
    "Imagine Dragons",
    "Paramore",
    "My Chemical Romance",
    "Panic at the Disco",
    "Blink-182",
    "Kings of Leon",
    "Tame Impala",
    "The 1975",
    "The Strokes",
    "Jack White",
    "Bon Iver",
    "Vampire Weekend",
    "LCD Soundsystem",
    "Arcade Fire",
    "MGMT",
    "Glass Animals",
    "Alt-J",
    "Foals",
    "Wolf Alice",
    "The National",
    "Cage the Elephant",
    "The Black Keys",
    "Franz Ferdinand",
    "Interpol",
    "Mumford and Sons",
    "The Lumineers",
    "Of Monsters and Men",
    "Young the Giant",
    "Grouplove",
    "Walk the Moon",
    "Nothing But Thieves",
    "Bring Me the Horizon",
    # ── Electronic / Dance ────────────────────────────────────────────────────
    "Daft Punk",
    "Calvin Harris",
    "The Chainsmokers",
    "DJ Khaled",
    "Disclosure",
    "Flume",
    "Avicii",
    "Kygo",
    "Zedd",
    "Marshmello",
    "Major Lazer",
    "Diplo",
    "Skrillex",
    "Deadmau5",
    "Martin Garrix",
    "David Guetta",
    "Tiesto",
    "Armin van Buuren",
    "Duke Dumont",
    "Gorgon City",
    "Odesza",
    "Kaytranada",
    "Alesso",
    "Steve Aoki",
    # ── Latin / Reggaeton ─────────────────────────────────────────────────────
    "J Balvin",
    "Maluma",
    "Daddy Yankee",
    "Shakira",
    "Jennifer Lopez",
    "Ozuna",
    "Anuel AA",
    "Rauw Alejandro",
    "Karol G",
    "Becky G",
    "Anitta",
    "Enrique Iglesias",
    "Ricky Martin",
    "Myke Towers",
    "Jhay Cortez",
    # ── Country ───────────────────────────────────────────────────────────────
    "Morgan Wallen",
    "Luke Combs",
    "Carrie Underwood",
    "Kenny Chesney",
    "Chris Stapleton",
    "Kacey Musgraves",
    "Miranda Lambert",
    "Garth Brooks",
    "Shania Twain",
    "Tim McGraw",
    "Blake Shelton",
    "Dolly Parton",
    "Luke Bryan",
    "Thomas Rhett",
    "Sam Hunt",
    "Kane Brown",
    "Maren Morris",
    "Kelsea Ballerini",
    "Florida Georgia Line",
]

# ==============================================================================
# HELPERS
# ==============================================================================

def make_session(retries=5, backoff=1.0):
    session = requests.Session()
    retry = Retry(
        total=retries, backoff_factor=backoff,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"], raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def get_json(session, url, **kwargs):
    resp = session.get(url, timeout=15, **kwargs)
    if resp.status_code == 429:
        wait = int(resp.headers.get("Retry-After", 10))
        print(f"    [rate limit] sleeping {wait}s …")
        time.sleep(wait)
        resp = session.get(url, timeout=15, **kwargs)
    if not resp.ok:
        try:    msg = resp.json()
        except: msg = resp.text[:120]
        print(f"    [warn] HTTP {resp.status_code}: {msg}")
        return None
    return resp.json()


def dedup_list(items):
    seen, out = set(), []
    for item in items:
        key = item.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(item.strip())
    return out


def join(items):
    return " | ".join(dedup_list(items))

# ==============================================================================
# LAST.FM — top tracks per artist
# ==============================================================================

def lastfm_get_top_tracks(session, artist, limit=200):
    """
    Fetch top `limit` tracks for an artist, then return a stratified
    sample of 30:
      - ranks  1-10           (hits)
      - middle third          (mid-tier)
      - bottom 10             (deep cuts / low performers)

    This ensures real variance in playcount for meaningful correlation analysis.
    """
    data = get_json(session, "https://ws.audioscrobbler.com/2.0/", params={
        "method":  "artist.gettoptracks",
        "artist":  artist,
        "api_key": LASTFM_API_KEY,
        "format":  "json",
        "limit":   limit,
    })
    if not data:
        return []

    all_tracks = []
    for i, t in enumerate(data.get("toptracks", {}).get("track", []), 1):
        try:
            playcount = int(t.get("playcount", 0))
            listeners = int(t.get("listeners", 0))
        except (ValueError, TypeError):
            playcount, listeners = 0, 0
        all_tracks.append({
            "rank":      i,
            "tier":      "hit"  if i <= 5 else "mid" if i <= 25 else "deep",
            "title":     t.get("name", ""),
            "playcount": playcount,
            "listeners": listeners,
        })

    n = len(all_tracks)

    if n == 0:
        return []

    if n <= TRACKS_PER_ARTIST:
        # Not enough tracks to stratify — just take everything we have
        third = max(n // 3, 1)
        for t in all_tracks:
            t["tier"] = "hit" if t["rank"] <= third else "mid" if t["rank"] <= 2 * third else "deep"
        return all_tracks

    # Split into thirds and take up to 10 from each
    take  = TRACKS_PER_ARTIST // 3
    third = n // 3
    hits  = all_tracks[:take]                            # top tracks
    mid   = all_tracks[third : third + take]             # middle section
    deep  = all_tracks[max(n - take, third + take):]     # bottom tracks

    for t in hits: t["tier"] = "hit"
    for t in mid:  t["tier"] = "mid"
    for t in deep: t["tier"] = "deep"

    selected = hits + mid + deep
    return selected

# ==============================================================================
# GENIUS — full credits via custom_performances
# ==============================================================================

GENIUS_HEADERS = {"Authorization": f"Bearer {GENIUS_TOKEN}"}

GENIUS_ROLE_MAP = {
    "produced":           "producer",
    "co-produced":        "producer",
    "executive produced": "producer",
    "written":            "songwriter",
    "co-written":         "songwriter",
    "lyrics":             "songwriter",
    "composed":           "composer",
    "arranged":           "composer",
    "recorded":           "recording_engineer",
    "engineered":         "recording_engineer",
    "mixed":              "mixing_engineer",
    "mastered":           "mastering_engineer",
    "performed":          "performer",
    "featuring":          "performer",
    "vocals":             "performer",
    "additional vocals":  "performer",
    "background vocals":  "performer",
    "instruments":        "performer",
}

def _map_role(label):
    l = label.lower().strip().rstrip(" by")
    for key, col in GENIUS_ROLE_MAP.items():
        if key in l:
            return col
    return "other"


def genius_search_song(session, title, artist):
    data = get_json(session, "https://api.genius.com/search",
                    headers=GENIUS_HEADERS,
                    params={"q": f"{title} {artist}"})
    if not data:
        return None
    hits = data.get("response", {}).get("hits", [])
    for hit in hits:
        result = hit.get("result", {})
        if artist.lower() in result.get("primary_artist", {}).get("name", "").lower():
            return result["id"]
    return hits[0]["result"]["id"] if hits else None


def genius_get_credits(session, song_id):
    credits = {
        "producer":           [],
        "songwriter":         [],
        "composer":           [],
        "recording_engineer": [],
        "mixing_engineer":    [],
        "mastering_engineer": [],
        "performer":          [],
    }
    data = get_json(session, f"https://api.genius.com/songs/{song_id}",
                    headers=GENIUS_HEADERS,
                    params={"text_format": "plain"})
    if not data:
        return credits, None, None

    song = data.get("response", {}).get("song", {})

    # custom_performances — richest source
    for perf in song.get("custom_performances", []):
        label   = perf.get("label", "")
        artists = [a.get("name", "") for a in perf.get("artists", [])]
        col     = _map_role(label)
        if col in credits:
            credits[col].extend(artists)

    # Fallback structured fields
    for w in song.get("writer_artists", []):
        credits["songwriter"].append(w.get("name", ""))
    for p in song.get("producer_artists", []):
        credits["producer"].append(p.get("name", ""))
    for f in song.get("featured_artists", []):
        credits["performer"].append(f.get("name", ""))

    release_date = song.get("release_date_for_display", None)
    genius_url   = song.get("url", None)

    return credits, release_date, genius_url

# ==============================================================================
# COLLECT ONE ARTIST
# ==============================================================================

def collect_artist(session, artist, already_collected):
    """
    Returns list of row dicts for this artist's top singles.
    Skips any (artist, title) pairs already in already_collected.
    """
    print(f"  [Last.fm] Fetching top tracks …")
    tracks = lastfm_get_top_tracks(session, artist, limit=200)
    if not tracks:
        print(f"  [skip] No tracks found on Last.fm.")
        return []

    # If every track we'd collect is already saved — skip artist entirely
    new_tracks = [t for t in tracks if (artist, t["title"]) not in already_collected]
    if not new_tracks:
        print(f"  [skip] All tracks already collected.")
        return []

    rows = []
    collected = 0

    for track in tracks:
        title = track["title"]

        # Skip if already collected
        if (artist, title) in already_collected:
            collected += 1
            continue

        print(f"  [{track['rank']:>2}] {title}  "
              f"({track['playcount']:,} plays)")

        # Genius credits
        genius_id = genius_search_song(session, title, artist)
        if genius_id:
            credits, release_date, genius_url = genius_get_credits(session, genius_id)
            print(f"       [Genius] "
                  f"prod={credits['producer'] or '—'}  "
                  f"writer={credits['songwriter'] or '—'}")
        else:
            credits       = {k: [] for k in ["producer", "songwriter", "composer",
                                              "recording_engineer", "mixing_engineer",
                                              "mastering_engineer", "performer"]}
            release_date  = None
            genius_url    = None
            print(f"       [Genius] not found")

        rows.append({
            "artist":             artist,
            "title":              title,
            "lastfm_rank":        track["rank"],
            "popularity_tier":    track["tier"],   # hit / mid / deep
            "lastfm_playcount":   track["playcount"],
            "lastfm_listeners":   track["listeners"],
            "release_date":       release_date,
            "producer":           join(credits["producer"]),
            "songwriter_lyricist":join(credits["songwriter"]),
            "composer":           join(credits["composer"]),
            "recording_engineer": join(credits["recording_engineer"]),
            "mixing_engineer":    join(credits["mixing_engineer"]),
            "mastering_engineer": join(credits["mastering_engineer"]),
            "artist_performer":   join([artist] + credits["performer"]),
            "genius_url":         genius_url,
        })
        collected += 1

    return rows

# ==============================================================================
# MAIN
# ==============================================================================

def main():
    print("=" * 65)
    print("  Singles Credits Collector")
    print(f"  {len(ARTISTS)} artists × {TRACKS_PER_ARTIST} singles = "
          f"~{len(ARTISTS) * TRACKS_PER_ARTIST} singles")
    print("  Stratified: 5 hits + 5 mid-tier + 5 deep cuts per artist")
    print("  Sources: Last.fm (playcount) + Genius (credits)")
    print("=" * 65)

    out_path = OUTPUT_FILE
    already_collected = set()

    if out_path.exists():
        try:
            existing = pd.read_csv(out_path, on_bad_lines="skip")
            already_collected = set(zip(existing["artist"], existing["title"]))
            artists_done = existing["artist"].nunique()
            print(f"\n  Resuming — {len(already_collected)} singles already collected "
                  f"({artists_done} artists done).\n")
        except Exception as e:
            print(f"  [warn] Could not read existing file ({e}) — starting fresh.\n")

    session   = make_session()
    total     = len(ARTISTS)
    all_rows  = []

    for idx, artist in enumerate(ARTISTS, 1):
        print(f"\n[{idx:>3}/{total}] {artist}")

        try:
            rows = collect_artist(session, artist, already_collected)
        except Exception as e:
            print(f"  [error] {e} — skipping.")
            rows = []

        if rows:
            all_rows.extend(rows)
            df_chunk     = pd.DataFrame(rows)
            write_header = not out_path.exists()
            df_chunk.to_csv(out_path, mode="a", index=False,
                            header=write_header, encoding="utf-8-sig")
            print(f"  Saved {len(rows)} singles → {out_path.name}")

        time.sleep(0.5)   # polite pause between artists

    print(f"\n{'=' * 65}")
    print(f"  Done!  {len(all_rows)} new singles written to {out_path.name}")
    print(f"{'=' * 65}\n")


if __name__ == "__main__":
    main()
