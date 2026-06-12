"""
music_credits_collector.py
==========================
Automatically collects music release credits for 100 major albums (2000-2010).
Sources:
  - iTunes Search API  — track listings, duration (no auth needed)
  - Last.fm API        — playcount as popularity signal (free key)
  - MusicBrainz        — production/engineering/composer credits (no key)
  - Discogs            — additional production credits
  - Genius             — songwriter/producer credits

Exports: all_credits_2000_2010.csv
"""

import time
import re
import sys
import requests
import pandas as pd
from pathlib import Path
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ==============================================================================
# CONFIGURATION
# ==============================================================================

LASTFM_API_KEY         = "f1bc818da1441e0637b35f8b47d6148a"
DISCOGS_TOKEN          = "WvgJWsilMCErYhhdPVDgDKaUjIAlRktAYcJKUneW"
GENIUS_TOKEN           = "LE5QFGpn8wj1BfkvhKgxiOod1bOpQvspj9xF3T4U-9tGWSJLO_PHwn6Qz8bYm6J9"

OUTPUT_FILE = "all_credits_2000_2010.csv"

# ==============================================================================
# 100 MAJOR RELEASES 2000-2010
# ==============================================================================

ALBUMS = [
    # 2000
    ("Eminem",                "The Marshall Mathers LP",                  2000),
    ("Radiohead",             "Kid A",                                    2000),
    ("OutKast",               "Stankonia",                                2000),
    ("Coldplay",              "Parachutes",                               2000),
    ("U2",                    "All That You Can't Leave Behind",          2000),
    ("Nelly",                 "Country Grammar",                          2000),
    ("Madonna",               "Music",                                    2000),
    ("D'Angelo",              "Voodoo",                                   2000),
    ("Dido",                  "No Angel",                                 2000),
    ("Craig David",           "Born to Do It",                            2000),
    # 2001
    ("Jay-Z",                 "The Blueprint",                            2001),
    ("Alicia Keys",           "Songs in A Minor",                         2001),
    ("Gorillaz",              "Gorillaz",                                 2001),
    ("Daft Punk",             "Discovery",                                2001),
    ("Destiny's Child",       "Survivor",                                 2001),
    ("Linkin Park",           "Hybrid Theory",                            2000),
    ("Nelly Furtado",         "Whoa Nelly",                               2000),
    ("Aaliyah",               "Aaliyah",                                  2001),
    ("Nickelback",            "Silver Side Up",                           2001),
    ("Michael Jackson",       "Invincible",                               2001),
    # 2002
    ("Eminem",                "The Eminem Show",                          2002),
    ("Nelly",                 "Nellyville",                               2002),
    ("Avril Lavigne",         "Let Go",                                   2002),
    ("Coldplay",              "A Rush of Blood to the Head",              2002),
    ("Norah Jones",           "Come Away with Me",                        2002),
    ("Pink",                  "Missundaztood",                            2001),
    ("Justin Timberlake",     "Justified",                                2002),
    ("Bruce Springsteen",     "The Rising",                               2002),
    ("Ja Rule",               "The Last Temptation",                      2002),
    ("Eminem",                "8 Mile",                                   2002),
    # 2003
    ("50 Cent",               "Get Rich or Die Tryin",                    2003),
    ("Beyonce",               "Dangerously in Love",                      2003),
    ("OutKast",               "Speakerboxxx The Love Below",              2003),
    ("Evanescence",           "Fallen",                                   2003),
    ("Linkin Park",           "Meteora",                                  2003),
    ("Jay-Z",                 "The Black Album",                          2003),
    ("The White Stripes",     "Elephant",                                 2003),
    ("Radiohead",             "Hail to the Thief",                        2003),
    ("Missy Elliott",         "This Is Not a Test",                       2003),
    ("Alicia Keys",           "The Diary of Alicia Keys",                 2003),
    # 2004
    ("Usher",                 "Confessions",                              2004),
    ("Kanye West",            "The College Dropout",                      2004),
    ("Green Day",             "American Idiot",                           2004),
    ("Maroon 5",              "Songs About Jane",                         2002),
    ("Franz Ferdinand",       "Franz Ferdinand",                          2004),
    ("The Killers",           "Hot Fuss",                                 2004),
    ("Gwen Stefani",          "Love Angel Music Baby",                    2004),
    ("Modest Mouse",          "Good News for People Who Love Bad News",   2004),
    ("Kelly Clarkson",        "Breakaway",                                2004),
    ("My Chemical Romance",   "Three Cheers for Sweet Revenge",           2004),
    # 2005
    ("Kanye West",            "Late Registration",                        2005),
    ("50 Cent",               "The Massacre",                             2005),
    ("Mariah Carey",          "The Emancipation of Mimi",                 2005),
    ("Gorillaz",              "Demon Days",                               2005),
    ("Jack Johnson",          "In Between Dreams",                        2005),
    ("Fall Out Boy",          "From Under the Cork Tree",                 2005),
    ("Rihanna",               "Music of the Sun",                         2005),
    ("Common",                "Be",                                       2005),
    ("Coldplay",              "X&Y",                                      2005),
    ("Panic at the Disco",    "A Fever You Can't Sweat Out",              2005),
    # 2006
    ("Justin Timberlake",     "FutureSex LoveSounds",                     2006),
    ("Jay-Z",                 "Kingdom Come",                             2006),
    ("Beyonce",               "B'Day",                                    2006),
    ("Red Hot Chili Peppers", "Stadium Arcadium",                         2006),
    ("Nelly Furtado",         "Loose",                                    2006),
    ("T.I.",                  "King",                                     2006),
    ("Amy Winehouse",         "Back to Black",                            2006),
    ("The Fray",              "How to Save a Life",                       2005),
    ("Fergie",                "The Dutchess",                             2006),
    ("Timbaland",             "Shock Value",                              2007),
    # 2007
    ("Kanye West",            "Graduation",                               2007),
    ("50 Cent",               "Curtis",                                   2007),
    ("Rihanna",               "Good Girl Gone Bad",                       2007),
    ("Radiohead",             "In Rainbows",                              2007),
    ("Foo Fighters",          "Echoes Silence Patience Grace",            2007),
    ("T-Pain",                "Epiphany",                                 2007),
    ("Lil Wayne",             "Da Drought 3",                             2007),
    ("Chris Brown",           "Exclusive",                                2007),
    ("Taylor Swift",          "Taylor Swift",                             2006),
    ("The White Stripes",     "Icky Thump",                               2007),
    # 2008
    ("Lil Wayne",             "Tha Carter III",                           2008),
    ("T.I.",                  "Paper Trail",                              2008),
    ("Coldplay",              "Viva la Vida or Death and All His Friends", 2008),
    ("Katy Perry",            "One of the Boys",                          2008),
    ("Ne-Yo",                 "Year of the Gentleman",                    2008),
    ("Beyonce",               "I Am Sasha Fierce",                        2008),
    ("Taylor Swift",          "Fearless",                                 2008),
    ("Adele",                 "19",                                       2008),
    ("Kanye West",            "808s and Heartbreak",                      2008),
    ("Lady Gaga",             "The Fame",                                 2008),
    # 2009-2010
    ("Jay-Z",                 "The Blueprint 3",                          2009),
    ("Eminem",                "Relapse",                                  2009),
    ("Kid Cudi",              "Man on the Moon The End of Day",           2009),
    ("Drake",                 "Thank Me Later",                           2010),
    ("Taylor Swift",          "Speak Now",                                2010),
    ("Nicki Minaj",           "Pink Friday",                              2010),
    ("Kanye West",            "My Beautiful Dark Twisted Fantasy",        2010),
    ("Cee Lo Green",          "The Lady Killer",                          2010),
    ("Katy Perry",            "Teenage Dream",                            2010),
    ("Arcade Fire",           "The Suburbs",                              2010),
]

# ==============================================================================
# HELPERS
# ==============================================================================

def make_session(retries=5, backoff=1.0):
    session = requests.Session()
    retry = Retry(total=retries, backoff_factor=backoff,
                  status_forcelist=[429, 500, 502, 503, 504],
                  allowed_methods=["GET", "POST"], raise_on_status=False)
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
# ITUNES — track listings
# ==============================================================================

def itunes_search_album(session, artist, album):
    print(f"  [iTunes] Searching …")
    data = get_json(session, "https://itunes.apple.com/search",
                    params={"term": f"{artist} {album}", "entity": "album", "limit": 5})
    if not data:
        return None
    for result in data.get("results", []):
        if (album.lower() in result.get("collectionName", "").lower() and
                artist.lower() in result.get("artistName", "").lower()):
            return result["collectionId"]
    results = data.get("results", [])
    return results[0]["collectionId"] if results else None


def itunes_get_tracks(session, collection_id):
    data = get_json(session, "https://itunes.apple.com/lookup",
                    params={"id": collection_id, "entity": "song"})
    if not data:
        return []
    tracks = []
    for item in data.get("results", []):
        if item.get("wrapperType") != "track":
            continue
        tracks.append({
            "track_number":    item.get("trackNumber"),
            "title":           item.get("trackName"),
            "duration_ms":     item.get("trackTimeMillis"),
            "artists":         [item.get("artistName", "")],
            "itunes_track_id": item.get("trackId"),
        })
    tracks.sort(key=lambda t: t["track_number"] or 0)
    return tracks

# ==============================================================================
# LAST.FM — playcount
# ==============================================================================

def lastfm_get_playcount(session, title, artist):
    params = {"method": "track.getInfo", "api_key": LASTFM_API_KEY,
              "artist": artist, "track": title, "format": "json"}
    data = get_json(session, "https://ws.audioscrobbler.com/2.0/", params=params)
    if not data:
        return None
    try:
        return int(data["track"]["playcount"])
    except (KeyError, TypeError, ValueError):
        return None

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
                    headers=GENIUS_HEADERS, params={"q": f"{title} {artist}"})
    if not data:
        return None
    hits = data.get("response", {}).get("hits", [])
    for hit in hits:
        result = hit.get("result", {})
        if artist.lower() in result.get("primary_artist", {}).get("name", "").lower():
            return result["id"]
    return hits[0]["result"]["id"] if hits else None


def genius_get_credits(session, song_id):
    credits = {"producer": [], "songwriter": [], "composer": [],
               "recording_engineer": [], "mixing_engineer": [],
               "mastering_engineer": [], "performer": [], "other": []}
    data = get_json(session, f"https://api.genius.com/songs/{song_id}",
                    headers=GENIUS_HEADERS, params={"text_format": "plain"})
    if not data:
        return credits
    song = data.get("response", {}).get("song", {})
    for perf in song.get("custom_performances", []):
        label   = perf.get("label", "")
        artists = [a.get("name", "") for a in perf.get("artists", [])]
        credits[_map_role(label)].extend(artists)
    for w in song.get("writer_artists", []):
        credits["songwriter"].append(w.get("name", ""))
    for p in song.get("producer_artists", []):
        credits["producer"].append(p.get("name", ""))
    for f in song.get("featured_artists", []):
        credits["performer"].append(f.get("name", ""))
    return credits

# ==============================================================================
# DISCOGS — album-level backup credits
# ==============================================================================

def discogs_search_release(session, artist, album):
    params = {"artist": artist, "release_title": album,
              "type": "master", "token": DISCOGS_TOKEN}
    data = get_json(session, "https://api.discogs.com/database/search", params=params)
    if not data:
        return None
    results = data.get("results", [])
    if not results:
        params.pop("type")
        data = get_json(session, "https://api.discogs.com/database/search", params=params)
        results = (data or {}).get("results", [])
    return results[0]["id"] if results else None


def discogs_get_credits(session, release_id):
    credits = {"producer": [], "recording_engineer": [],
               "mixing_engineer": [], "mastering_engineer": []}
    time.sleep(1.0)
    data = get_json(session, f"https://api.discogs.com/masters/{release_id}",
                    params={"token": DISCOGS_TOKEN})
    if not data:
        return credits
    for artist in data.get("extraartists", []):
        name = artist.get("name", "")
        role = artist.get("role", "").lower()
        if "produced" in role or "producer" in role:
            credits["producer"].append(name)
        elif "mastering" in role or "mastered" in role:
            credits["mastering_engineer"].append(name)
        elif "mix" in role:
            credits["mixing_engineer"].append(name)
        elif "engineer" in role or "recorded" in role:
            credits["recording_engineer"].append(name)
    return credits

# ==============================================================================
# MERGE
# ==============================================================================

def merge_track(track, album_artist, album_title, album_year, genius, discogs):
    performers = track.get("artists", []) + genius.get("performer", [])
    return {
        "album_artist":       album_artist,
        "album_title":        album_title,
        "album_year":         album_year,
        "track_number":       track.get("track_number"),
        "title":              track.get("title"),
        "lastfm_playcount":   track.get("playcount"),
        "duration_ms":        track.get("duration_ms"),
        "artist_performer":   join(performers),
        "songwriter_lyricist":join(genius.get("songwriter", [])),
        "composer":           join(genius.get("composer", [])),
        "producer":           join(genius.get("producer", []) + discogs.get("producer", [])),
        "recording_engineer": join(genius.get("recording_engineer", []) + discogs.get("recording_engineer", [])),
        "mixing_engineer":    join(genius.get("mixing_engineer", []) + discogs.get("mixing_engineer", [])),
        "mastering_engineer": join(genius.get("mastering_engineer", []) + discogs.get("mastering_engineer", [])),
        "itunes_track_id":    track.get("itunes_track_id"),
    }

# ==============================================================================
# COLLECT ONE ALBUM
# ==============================================================================

def collect_album(session, artist, album, year):
    collection_id = itunes_search_album(session, artist, album)
    if not collection_id:
        print(f"  [skip] Not found on iTunes.")
        return []
    tracks = itunes_get_tracks(session, collection_id)
    if not tracks:
        print(f"  [skip] No tracks returned.")
        return []
    print(f"  {len(tracks)} tracks found")

    print(f"  [Discogs] Fetching credits …")
    discogs_id      = discogs_search_release(session, artist, album)
    discogs_credits = discogs_get_credits(session, discogs_id) if discogs_id else {}

    rows = []
    for i, track in enumerate(tracks, 1):
        title = track["title"]
        print(f"  [{i}/{len(tracks)}] {title}")
        track["playcount"] = lastfm_get_playcount(session, title, artist)

        genius_id = genius_search_song(session, title, artist)
        if genius_id:
            genius_credits = genius_get_credits(session, genius_id)
            print(f"    [Genius] producers={genius_credits['producer'] or '—'} "
                  f"writers={genius_credits['songwriter'] or '—'}")
        else:
            genius_credits = {}
            print(f"    [Genius] not found")

        rows.append(merge_track(track, artist, album, year, genius_credits, discogs_credits))
    return rows

# ==============================================================================
# MAIN
# ==============================================================================

def main():
    print("=" * 65)
    print("  Music Credits Collector — 100 Major Releases 2000-2010")
    print("  Sources: iTunes | Last.fm | Genius | Discogs")
    print("=" * 65)

    out_path = Path(OUTPUT_FILE)
    collected_keys = set()
    if out_path.exists():
        try:
            existing = pd.read_csv(out_path, on_bad_lines="skip")
            collected_keys = set(zip(existing["album_artist"], existing["album_title"]))
            print(f"  Resuming — {len(collected_keys)} albums already collected.\n")
        except Exception as e:
            print(f"  [warn] Could not read existing CSV ({e}) — starting fresh.\n")
            out_path.rename(out_path.with_suffix(".old.csv"))

    session  = make_session()
    total    = len(ALBUMS)
    all_rows = []

    for idx, (artist, album, year) in enumerate(ALBUMS, 1):
        if (artist, album) in collected_keys:
            print(f"[{idx}/{total}] SKIP: {artist} — {album}")
            continue

        print(f"\n[{idx}/{total}] {artist} — {album} ({year})")
        try:
            rows = collect_album(session, artist, album, year)
        except Exception as e:
            print(f"  [error] {e} — skipping.")
            rows = []

        if rows:
            all_rows.extend(rows)
            df_chunk     = pd.DataFrame(rows)
            write_header = not out_path.exists()
            df_chunk.to_csv(out_path, mode="a", index=False,
                            header=write_header, encoding="utf-8-sig")
            print(f"  Saved {len(rows)} rows → {out_path}")

        time.sleep(1)

    print(f"\n{'=' * 65}")
    print(f"  Done!  {len(all_rows)} new rows written to {out_path}")
    print(f"{'=' * 65}")


if __name__ == "__main__":
    main()
