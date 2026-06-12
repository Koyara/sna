"""
contributor_collector.py
========================
Collects songs starting from the CONTRIBUTOR'S page on Genius.

Instead of "artist -> their songs", this script does:
  "producer -> all songs they produced" (across many artists)
  "songwriter -> all songs they wrote"
  "engineer -> all songs they engineered"

This ensures contributors are genuinely cross-artist, fixing the
circularity problem in the graph analysis.

Sources:
  - Genius  -> contributor's song list + full credits
  - Last.fm -> playcount per song

Output: contributor_credits.csv (same schema as singles_credits.csv)

Usage:
  python contributor_collector.py
"""

import re
import time
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import requests
import pandas as pd
from pathlib import Path
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from concurrent.futures import ThreadPoolExecutor, as_completed

# ==============================================================================
# CONFIGURATION
# ==============================================================================

LASTFM_API_KEY = "f1bc818da1441e0637b35f8b47d6148a"
GENIUS_TOKEN   = "LE5QFGpn8wj1BfkvhKgxiOod1bOpQvspj9xF3T4U-9tGWSJLO_PHwn6Qz8bYm6J9"
OUTPUT_FILE    = Path(__file__).parent / "contributor_credits.csv"
SINGLES_FILE   = Path(__file__).parent / "singles_credits.csv"
SONGS_PER_CONTRIBUTOR = 50

# Roles to collect and their column names in singles_credits.csv
ROLE_COLS_TO_COLLECT = {
    "producer":            "producer",
    "songwriter_lyricist": "songwriter",
    "mixing_engineer":     "mixing_engineer",
    "mastering_engineer":  "mastering_engineer",
}

# Only include contributors who appear on songs by at least this many
# different artists — ensures genuine cross-artist signal
MIN_ARTISTS = 3   # must appear on songs by at least this many different artists
MIN_SONGS   = 3   # must appear on at least this many songs total


def build_contributors(singles_path=SINGLES_FILE):
    """
    Derive the contributor list directly from singles_credits.csv.

    Only people who:
      - appear in at least MIN_SONGS songs
      - appear across at least MIN_ARTISTS different artists

    This guarantees every entry is present in the singles data
    (Track B flagging will always find real matches) and avoids
    collecting data for people who will never flag a single song.

    Sorted by number of distinct artists per role, descending.
    """
    from collections import defaultdict

    if not singles_path.exists():
        print(f"[error] {singles_path.name} not found.")
        return []

    df = pd.read_csv(singles_path, on_bad_lines="skip")
    contributors = []

    for col, role in ROLE_COLS_TO_COLLECT.items():
        if col not in df.columns:
            continue

        person_artists: dict = defaultdict(set)
        person_songs:   dict = defaultdict(int)

        for _, row in df.iterrows():
            cell   = row.get(col, "")
            artist = row.get("artist", "")
            if pd.isna(cell) or not str(cell).strip():
                continue
            for name in str(cell).split("|"):
                name = name.strip()
                if name:
                    person_artists[name].add(artist)
                    person_songs[name]   += 1

        qualified = sorted(
            [
                (name, role, person_songs[name], len(person_artists[name]))
                for name in person_songs
                if person_songs[name]   >= MIN_SONGS
                and len(person_artists[name]) >= MIN_ARTISTS
            ],
            key=lambda x: -x[3],   # sort by distinct-artist count
        )

        for name, role, n_songs, n_artists in qualified:
            contributors.append((name, role))

        print(f"  {role:<20s} {len(qualified):>3} contributors "
              f"(>= {MIN_SONGS} songs, >= {MIN_ARTISTS} artists)")

    return contributors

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
    resp = session.get(url, timeout=6, **kwargs)
    if resp.status_code == 429:
        wait = int(resp.headers.get("Retry-After", 5))
        print(f"    [rate limit] sleeping {wait}s …")
        time.sleep(wait)
        resp = session.get(url, timeout=6, **kwargs)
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
# GENIUS
# ==============================================================================

GENIUS_HEADERS  = {"Authorization": f"Bearer {GENIUS_TOKEN}"}
GENIUS_WEB_URL  = "https://genius.com/api/search/multi"
GENIUS_WEB_HDR  = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                                  "AppleWebKit/537.36 Chrome/120.0"}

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
    "performing":         "performer",
    "featuring":          "performer",
    "vocals":             "performer",
    "background vocals":  "performer",
    "instruments":        "performer",
}

def _map_role(label):
    l = label.lower().strip().rstrip(" by")
    for key, col in GENIUS_ROLE_MAP.items():
        if key in l:
            return col
    return "other"


def genius_search_artist(session, name):
    """
    Find a contributor's Genius artist ID.  Three-pass strategy:

    Pass 0 — Genius web multi-search (genius.com/api/search/multi).
             Returns explicit artist-type results — best for engineers
             who have a Genius page but are never primary artists.
             Also collects song IDs to use in Pass 2.
    Pass 1 — Official API search, check primary_artist.
             Fastest path for producers / songwriters / rappers.
    Pass 2 — Fetch full details of the top search results and scan
             custom_performances.  Engineers appear here under labels
             like 'Mixed by', 'Mastered by', 'Remixed by', etc.
    """
    name_low  = name.lower()
    web_songs = []   # song IDs from the web search, reused in Pass 2

    # ── Pass 0: web multi-search ──────────────────────────────────
    try:
        r = session.get(GENIUS_WEB_URL,
                        params={"q": name, "per_page": 5},
                        headers=GENIUS_WEB_HDR, timeout=8)
        if r.ok:
            sections = r.json().get("response", {}).get("sections", [])
            for sec in sections:
                for hit in sec.get("hits", []):
                    htype  = hit.get("type")
                    result = hit.get("result", {})
                    if htype == "artist" and name_low in result.get("name", "").lower():
                        return result["id"]
                    if htype == "song":
                        sid = result.get("id")
                        if sid:
                            web_songs.append(sid)
    except Exception:
        pass

    # ── Pass 1: official API → primary_artist ─────────────────────
    data = get_json(session, "https://api.genius.com/search",
                    headers=GENIUS_HEADERS, params={"q": name})
    hits = data.get("response", {}).get("hits", []) if data else []
    for hit in hits:
        primary = hit.get("result", {}).get("primary_artist", {})
        if name_low in primary.get("name", "").lower():
            return primary["id"]

    # ── Pass 2: fetch song details → custom_performances ──────────
    # Combine web search song IDs with official search IDs (deduped)
    api_songs = [h.get("result", {}).get("id") for h in hits[:6]]
    all_song_ids = list(dict.fromkeys(web_songs + [s for s in api_songs if s]))
    for song_id in all_song_ids[:8]:
        sd = get_json(session, f"https://api.genius.com/songs/{song_id}",
                      headers=GENIUS_HEADERS, params={"text_format": "plain"})
        if not sd:
            continue
        song = sd.get("response", {}).get("song", {})
        for perf in song.get("custom_performances", []):
            for artist in perf.get("artists", []):
                if name_low in artist.get("name", "").lower():
                    return artist["id"]

    return None


def genius_get_artist_songs(session, artist_id, per_page=50):
    """
    Get songs associated with a Genius artist ID.
    Fetches up to 2 pages (100 songs) — enough to find 30 matches.
    Returns list of song IDs.
    """
    song_ids = []
    for page in range(1, 3):   # 2 pages max = 100 songs
        data = get_json(session,
                        f"https://api.genius.com/artists/{artist_id}/songs",
                        headers=GENIUS_HEADERS,
                        params={"sort": "popularity",
                                "per_page": per_page,
                                "page": page})
        if not data:
            break
        songs = data.get("response", {}).get("songs", [])
        if not songs:
            break
        song_ids.extend([s["id"] for s in songs])
        if len(songs) < per_page:
            break
        # No sleep — these calls are fast
    return song_ids


def genius_get_song_credits(session, song_id):
    """Get full credits for a song from Genius."""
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
        return None, credits

    song = data.get("response", {}).get("song", {})

    for perf in song.get("custom_performances", []):
        label   = perf.get("label", "")
        artists = [a.get("name", "") for a in perf.get("artists", [])]
        col     = _map_role(label)
        if col in credits:
            credits[col].extend(artists)

    for w in song.get("writer_artists", []):
        credits["songwriter"].append(w.get("name", ""))
    for p in song.get("producer_artists", []):
        credits["producer"].append(p.get("name", ""))
    for f in song.get("featured_artists", []):
        credits["performer"].append(f.get("name", ""))

    meta = {
        "title":        song.get("title", ""),
        "artist":       song.get("primary_artist", {}).get("name", ""),
        "release_date": song.get("release_date_for_display"),
        "genius_url":   song.get("url"),
    }
    return meta, credits

# ==============================================================================
# LAST.FM
# ==============================================================================

def lastfm_get_playcount(session, title, artist):
    data = get_json(session, "https://ws.audioscrobbler.com/2.0/", params={
        "method": "track.getInfo", "api_key": LASTFM_API_KEY,
        "artist": artist, "track": title, "format": "json",
    })
    if not data:
        return None
    try:
        return int(data["track"]["playcount"])
    except (KeyError, TypeError, ValueError):
        return None

# ==============================================================================
# MUSICBRAINZ — fallback for mixing / mastering engineers
# ==============================================================================

MB_BASE    = "https://musicbrainz.org/ws/2"
MB_HEADERS = {"User-Agent": "SNA-Academic-Research/1.0 (academic; non-commercial)"}

def mb_get_json(session, url, **kwargs):
    """Separate wrapper for MusicBrainz — longer timeout, respects 1 req/sec."""
    try:
        resp = session.get(url, timeout=15, headers=MB_HEADERS, **kwargs)
    except Exception as e:
        print(f"    [MB warn] {e}")
        return None
    if resp.status_code == 503:
        print(f"    [MB] 503 — sleeping 10 s …")
        time.sleep(10)
        try:
            resp = session.get(url, timeout=15, headers=MB_HEADERS, **kwargs)
        except Exception:
            return None
    if not resp.ok:
        return None
    try:
        return resp.json()
    except Exception:
        return None


MB_TASK_KEYWORDS = {
    "mixing_engineer":    {"mixing", "mixing engineer", "mix"},
    "mastering_engineer": {"mastering", "mastering engineer", "master"},
    "recording_engineer": {"recording", "recording engineer", "record"},
}


def mb_find_artist_id(session, name):
    """Find a person's MusicBrainz artist MBID by exact name."""
    time.sleep(1.2)
    data = mb_get_json(session, f"{MB_BASE}/artist",
                       params={"query": f'name:"{name}"', "fmt": "json", "limit": 5})
    if not data:
        return None
    name_low = name.lower()
    for a in data.get("artists", []):
        if name_low in a.get("name", "").lower():
            return a["id"]
    return None


def mb_get_recording_relations(session, mbid, role):
    """
    Fetch all recording relationships for a MusicBrainz artist MBID and
    return the subset where the task attribute matches the expected role.
    Returns list of {rec_mbid, title} dicts.
    """
    time.sleep(1.2)
    data = mb_get_json(session, f"{MB_BASE}/artist/{mbid}",
                       params={"inc": "recording-rels", "fmt": "json"})
    if not data:
        return []
    valid_tasks = MB_TASK_KEYWORDS.get(role, set())
    results = []
    for rel in data.get("relations", []):
        task = rel.get("attribute-values", {}).get("task", "").lower()
        if any(kw in task for kw in valid_tasks):
            rec = rel.get("recording", {})
            if rec.get("id") and rec.get("title"):
                results.append({"rec_mbid": rec["id"], "title": rec["title"]})
    return results


def mb_get_recording_artist(session, rec_mbid):
    """Return the primary artist name for a recording MBID."""
    time.sleep(1.2)
    data = mb_get_json(session, f"{MB_BASE}/recording/{rec_mbid}",
                       params={"inc": "artist-credits", "fmt": "json"})
    if not data:
        return None
    for ac in data.get("artist-credit", []):
        if isinstance(ac, dict) and ac.get("artist"):
            return ac["artist"].get("name", "")
    return None


def collect_engineer_mb(session, name, expected_role, already_collected):
    """
    Collect songs for an engineer not found on Genius.
    Strategy:
      1. Find MBID on MusicBrainz.
      2. Fetch recording-rels and filter by mixing / mastering task.
      3. For each recording, fetch the primary artist from MB.
      4. Look up Last.fm playcount.
    Rate-limited: ~1.2 s per MB request.
    """
    print(f"  [MusicBrainz] Looking up '{name}' …")
    mbid = mb_find_artist_id(session, name)
    if not mbid:
        print(f"  [skip] Not found on MusicBrainz either.")
        return []

    print(f"  MBID {mbid} — fetching recording relations …")
    rel_recs = mb_get_recording_relations(session, mbid, expected_role)
    if not rel_recs:
        print(f"  [skip] No {expected_role} credits found on MusicBrainz.")
        return []
    print(f"  {len(rel_recs)} matching recordings — resolving artists …")

    rows = []
    for rec in rel_recs:
        if len(rows) >= SONGS_PER_CONTRIBUTOR:
            break
        title    = rec["title"]
        rec_mbid = rec["rec_mbid"]

        artist = mb_get_recording_artist(session, rec_mbid)
        if not artist:
            continue
        if (artist, title) in already_collected:
            continue

        playcount = lastfm_get_playcount(session, title, artist)
        if not playcount:
            continue

        rows.append({
            "artist":              artist,
            "title":               title,
            "lastfm_rank":         None,
            "popularity_tier":     None,
            "lastfm_playcount":    playcount,
            "lastfm_listeners":    None,
            "release_date":        None,
            "producer":            "",
            "songwriter_lyricist": "",
            "composer":            "",
            "recording_engineer":  "",
            "mixing_engineer":     name if expected_role == "mixing_engineer"    else "",
            "mastering_engineer":  name if expected_role == "mastering_engineer" else "",
            "artist_performer":    artist,
            "genius_url":          None,
            "source_contributor":  name,
            "source_role":         expected_role,
        })
        print(f"  + {artist} — {title}  ({playcount:,} plays)")

    return rows[:SONGS_PER_CONTRIBUTOR]

# ==============================================================================
# COLLECT ONE CONTRIBUTOR
# ==============================================================================

def fetch_song_full(session, song_id, name, expected_role, already_collected):
    """
    Fetch one song's credits + Last.fm playcount in one shot.
    Returns a row dict or None if should be skipped.
    """
    meta, credits = genius_get_song_credits(session, song_id)
    if not meta or not meta["title"] or not meta["artist"]:
        return None

    title  = meta["title"]
    artist = meta["artist"]

    if (artist, title) in already_collected:
        return None

    # Verify contributor is credited in the expected role
    credited_names = [n.lower() for n in credits.get(expected_role, [])]
    if not any(part in " ".join(credited_names)
               for part in name.lower().split()[:2]):
        return None

    playcount = lastfm_get_playcount(session, title, artist)

    return {
        "artist":              artist,
        "title":               title,
        "lastfm_rank":         None,
        "popularity_tier":     None,
        "lastfm_playcount":    playcount,
        "lastfm_listeners":    None,
        "release_date":        meta.get("release_date"),
        "producer":            join(credits["producer"]),
        "songwriter_lyricist": join(credits["songwriter"]),
        "composer":            join(credits["composer"]),
        "recording_engineer":  join(credits["recording_engineer"]),
        "mixing_engineer":     join(credits["mixing_engineer"]),
        "mastering_engineer":  join(credits["mastering_engineer"]),
        "artist_performer":    join([artist] + credits["performer"]),
        "genius_url":          meta.get("genius_url"),
        "source_contributor":  name,
        "source_role":         expected_role,
    }


ENGINEER_ROLES = {"mixing_engineer", "mastering_engineer", "recording_engineer"}


def collect_contributor(session, name, expected_role, already_collected):
    """
    Find a contributor's songs.
    - Producers / songwriters: Genius artist page (fast, parallel).
    - Engineers: Genius first, then MusicBrainz creditname fallback.
      Engineers rarely have Genius artist pages, so MB is the main path.
    """
    artist_id = genius_search_artist(session, name)
    if not artist_id:
        if expected_role in ENGINEER_ROLES:
            return collect_engineer_mb(session, name, expected_role,
                                       already_collected)
        print(f"  [skip] Not found on Genius.")
        return []

    song_ids = genius_get_artist_songs(session, artist_id, per_page=50)
    print(f"  Found {len(song_ids)} songs on Genius — fetching in parallel …")

    rows = []
    BATCH = 10   # submit 10 at a time, stop as soon as we have enough

    for i in range(0, len(song_ids), BATCH):
        if len(rows) >= SONGS_PER_CONTRIBUTOR:
            break
        batch = song_ids[i:i + BATCH]
        with ThreadPoolExecutor(max_workers=BATCH) as pool:
            futures = {
                pool.submit(fetch_song_full, session, sid,
                            name, expected_role, already_collected): sid
                for sid in batch
            }
            for future in as_completed(futures):
                try:
                    row = future.result()
                except Exception:
                    continue
                if row:
                    rows.append(row)
                    pc = row["lastfm_playcount"]
                    print(f"  + {row['artist']} — {row['title']}  "
                          f"({pc:,} plays)" if pc else
                          f"  + {row['artist']} — {row['title']}  (no playcount)")
        # Stop fetching more batches once we have enough
        if len(rows) >= SONGS_PER_CONTRIBUTOR:
            break

    return rows[:SONGS_PER_CONTRIBUTOR]


def assign_tiers(df):
    """
    Assign popularity_tier (hit/mid/deep) based on playcount rank
    within each source_contributor group.
    """
    def tier_for_group(group):
        group = group.sort_values("lastfm_playcount", ascending=False).reset_index(drop=True)
        n = len(group)
        third = max(n // 3, 1)
        group["popularity_tier"] = "deep"
        group.loc[:third-1, "popularity_tier"] = "hit"
        group.loc[third:2*third-1, "popularity_tier"] = "mid"
        return group

    if "source_contributor" in df.columns and df["lastfm_playcount"].notna().any():
        df = df.groupby("source_contributor", group_keys=False).apply(tier_for_group)
    return df

# ==============================================================================
# MAIN
# ==============================================================================

def main():
    print("=" * 65)
    print("  Contributor Credits Collector")
    print(f"  Deriving contributor list from {SINGLES_FILE.name} ...")
    print("=" * 65)

    contributors = build_contributors()
    if not contributors:
        print("[error] No contributors found — is singles_credits.csv present?")
        return

    print(f"\n  {len(contributors)} contributors x ~{SONGS_PER_CONTRIBUTOR} songs")
    print(f"  Target: ~{len(contributors) * SONGS_PER_CONTRIBUTOR} songs\n")

    # ── Read existing output ONCE at startup ─────────────────────────────────
    already_collected      = set()   # (artist, title) pairs — skip exact duplicates
    completed_contributors = set()   # names with >= SONGS_PER_CONTRIBUTOR songs — skip entirely

    if OUTPUT_FILE.exists():
        try:
            existing = pd.read_csv(OUTPUT_FILE, on_bad_lines="skip")
            already_collected = set(zip(existing["artist"], existing["title"]))
            if "source_contributor" in existing.columns:
                counts = existing["source_contributor"].value_counts()
                completed_contributors = set(
                    counts[counts >= SONGS_PER_CONTRIBUTOR].index
                )
            n_done = len(completed_contributors)
            n_partial = existing["source_contributor"].nunique() - n_done \
                        if "source_contributor" in existing.columns else 0
            print(f"  Resuming — {len(already_collected):,} songs already in file.")
            print(f"  {n_done} contributors fully done (>= {SONGS_PER_CONTRIBUTOR} songs) — will skip.")
            if n_partial:
                print(f"  {n_partial} contributors partially collected — will top up.\n")
            else:
                print()
        except Exception as e:
            print(f"  [warn] Could not read existing file ({e}) — starting fresh.\n")

    session   = make_session()
    total     = len(contributors)
    all_rows  = []

    for idx, (name, role) in enumerate(contributors, 1):
        # Skip contributors who are already fully collected
        if name in completed_contributors:
            print(f"[{idx:>3}/{total}] SKIP (done): {name}  [{role}]")
            continue

        print(f"\n[{idx:>3}/{total}] {name}  [{role}]")

        try:
            rows = collect_contributor(session, name, role, already_collected)
        except Exception as e:
            print(f"  [error] {e} — skipping.")
            rows = []

        if rows:
            all_rows.extend(rows)
            for r in rows:
                already_collected.add((r["artist"], r["title"]))

            df_chunk     = pd.DataFrame(rows)
            write_header = not OUTPUT_FILE.exists()
            df_chunk.to_csv(OUTPUT_FILE, mode="a", index=False,
                            header=write_header, encoding="utf-8-sig")
            print(f"  Saved {len(rows)} songs -> {OUTPUT_FILE.name}")

            # Mark done in-memory so we don't re-process on next run either
            if len(rows) >= SONGS_PER_CONTRIBUTOR:
                completed_contributors.add(name)

    # ── Assign tiers to the full file once everything is collected ────────────
    if OUTPUT_FILE.exists():
        print("\nAssigning popularity tiers …")
        df = pd.read_csv(OUTPUT_FILE, on_bad_lines="skip")
        df = assign_tiers(df)
        df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
        print(f"Done. {len(df):,} total songs in {OUTPUT_FILE.name}")

    print(f"\n{'=' * 65}")
    print(f"  Done!  {len(all_rows):,} new songs written.")
    print(f"{'=' * 65}\n")


if __name__ == "__main__":
    main()
