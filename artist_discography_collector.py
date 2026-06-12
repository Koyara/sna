"""
artist_discography_collector.py
================================
Collects music credits for 5-10 albums per artist across 70+ famous artists.
Appends to artist_discography_credits.csv (resume-safe).

Sources: iTunes | Last.fm | Genius | Discogs | Wikipedia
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

LASTFM_API_KEY         = "f1bc818da1441e0637b35f8b47d6148a"
DISCOGS_TOKEN          = "WvgJWsilMCErYhhdPVDgDKaUjIAlRktAYcJKUneW"
GENIUS_TOKEN           = "LE5QFGpn8wj1BfkvhKgxiOod1bOpQvspj9xF3T4U-9tGWSJLO_PHwn6Qz8bYm6J9"

OUTPUT_FILE = "artist_discography_credits.csv"

# ==============================================================================
# 70+ ARTISTS — ALREADY COLLECTED (will be skipped by resume logic)
# + 500 NEW ALBUMS
# ==============================================================================

ALBUMS = [
    # ── Kanye West ────────────────────────────────────────────────────────────
    ("Kanye West", "The College Dropout",                   2004),
    ("Kanye West", "Late Registration",                     2005),
    ("Kanye West", "Graduation",                            2007),
    ("Kanye West", "808s and Heartbreak",                   2008),
    ("Kanye West", "My Beautiful Dark Twisted Fantasy",     2010),
    ("Kanye West", "Yeezus",                                2013),
    ("Kanye West", "The Life of Pablo",                     2016),
    # ── Eminem ───────────────────────────────────────────────────────────────
    ("Eminem",     "The Slim Shady LP",                     1999),
    ("Eminem",     "The Marshall Mathers LP",               2000),
    ("Eminem",     "The Eminem Show",                       2002),
    ("Eminem",     "Encore",                                2004),
    ("Eminem",     "Relapse",                               2009),
    ("Eminem",     "Recovery",                              2010),
    ("Eminem",     "The Marshall Mathers LP 2",             2013),
    # ── Beyonce ──────────────────────────────────────────────────────────────
    ("Beyonce",    "Dangerously in Love",                   2003),
    ("Beyonce",    "B'Day",                                 2006),
    ("Beyonce",    "I Am Sasha Fierce",                     2008),
    ("Beyonce",    "4",                                     2011),
    ("Beyonce",    "Lemonade",                              2016),
    ("Beyonce",    "Renaissance",                           2022),
    # ── Jay-Z ────────────────────────────────────────────────────────────────
    ("Jay-Z",      "The Blueprint",                         2001),
    ("Jay-Z",      "The Black Album",                       2003),
    ("Jay-Z",      "Kingdom Come",                          2006),
    ("Jay-Z",      "American Gangster",                     2007),
    ("Jay-Z",      "The Blueprint 3",                       2009),
    ("Jay-Z",      "Magna Carta Holy Grail",                2013),
    ("Jay-Z",      "4:44",                                  2017),
    # ── Radiohead ────────────────────────────────────────────────────────────
    ("Radiohead",  "The Bends",                             1995),
    ("Radiohead",  "OK Computer",                           1997),
    ("Radiohead",  "Kid A",                                 2000),
    ("Radiohead",  "Amnesiac",                              2001),
    ("Radiohead",  "Hail to the Thief",                     2003),
    ("Radiohead",  "In Rainbows",                           2007),
    ("Radiohead",  "The King of Limbs",                     2011),
    # ── Taylor Swift ─────────────────────────────────────────────────────────
    ("Taylor Swift", "Taylor Swift",                        2006),
    ("Taylor Swift", "Fearless",                            2008),
    ("Taylor Swift", "Speak Now",                           2010),
    ("Taylor Swift", "Red",                                 2012),
    ("Taylor Swift", "1989",                                2014),
    ("Taylor Swift", "Reputation",                          2017),
    ("Taylor Swift", "Folklore",                            2020),
    # ── Rihanna ──────────────────────────────────────────────────────────────
    ("Rihanna",    "Music of the Sun",                      2005),
    ("Rihanna",    "A Girl like Me",                        2006),
    ("Rihanna",    "Good Girl Gone Bad",                    2007),
    ("Rihanna",    "Rated R",                               2009),
    ("Rihanna",    "Loud",                                  2010),
    ("Rihanna",    "Talk That Talk",                        2011),
    ("Rihanna",    "Unapologetic",                          2012),
    # ── Coldplay ─────────────────────────────────────────────────────────────
    ("Coldplay",   "Parachutes",                            2000),
    ("Coldplay",   "A Rush of Blood to the Head",           2002),
    ("Coldplay",   "X&Y",                                   2005),
    ("Coldplay",   "Viva la Vida or Death and All His Friends", 2008),
    ("Coldplay",   "Mylo Xyloto",                           2011),
    ("Coldplay",   "Ghost Stories",                         2014),
    ("Coldplay",   "A Head Full of Dreams",                 2015),
    # ── Drake ────────────────────────────────────────────────────────────────
    ("Drake",      "Thank Me Later",                        2010),
    ("Drake",      "Take Care",                             2011),
    ("Drake",      "Nothing Was the Same",                  2013),
    ("Drake",      "If You're Reading This It's Too Late",  2015),
    ("Drake",      "Views",                                 2016),
    ("Drake",      "Scorpion",                              2018),
    ("Drake",      "Certified Lover Boy",                   2021),
    # ── Kendrick Lamar ───────────────────────────────────────────────────────
    ("Kendrick Lamar", "Section.80",                        2011),
    ("Kendrick Lamar", "good kid m.A.A.d city",             2012),
    ("Kendrick Lamar", "To Pimp a Butterfly",               2015),
    ("Kendrick Lamar", "DAMN.",                             2017),
    ("Kendrick Lamar", "Mr. Morale and The Big Steppers",   2022),

    # ==========================================================================
    # NEW — HIP-HOP / RAP
    # ==========================================================================

    # ── Nas ──────────────────────────────────────────────────────────────────
    ("Nas",        "Illmatic",                              1994),
    ("Nas",        "It Was Written",                        1996),
    ("Nas",        "I Am...",                               1999),
    ("Nas",        "Stillmatic",                            2001),
    ("Nas",        "God's Son",                             2002),
    ("Nas",        "Street's Disciple",                     2004),
    ("Nas",        "Hip Hop Is Dead",                       2006),
    ("Nas",        "Untitled",                              2008),

    # ── Lil Wayne ────────────────────────────────────────────────────────────
    ("Lil Wayne",  "Tha Block Is Hot",                      1999),
    ("Lil Wayne",  "Lights Out",                            2000),
    ("Lil Wayne",  "500 Degreez",                           2002),
    ("Lil Wayne",  "Tha Carter",                            2004),
    ("Lil Wayne",  "Tha Carter II",                         2005),
    ("Lil Wayne",  "Tha Carter III",                        2008),
    ("Lil Wayne",  "Rebirth",                               2010),
    ("Lil Wayne",  "Tha Carter IV",                         2011),
    ("Lil Wayne",  "Tha Carter V",                          2018),

    # ── Nicki Minaj ──────────────────────────────────────────────────────────
    ("Nicki Minaj", "Pink Friday",                          2010),
    ("Nicki Minaj", "Pink Friday Roman Reloaded",           2012),
    ("Nicki Minaj", "The Pinkprint",                        2014),
    ("Nicki Minaj", "Queen",                                2018),
    ("Nicki Minaj", "Pink Friday 2",                        2023),

    # ── J. Cole ──────────────────────────────────────────────────────────────
    ("J. Cole",    "Cole World The Sideline Story",         2011),
    ("J. Cole",    "Born Sinner",                           2013),
    ("J. Cole",    "2014 Forest Hills Drive",               2014),
    ("J. Cole",    "4 Your Eyez Only",                      2016),
    ("J. Cole",    "KOD",                                   2018),
    ("J. Cole",    "The Off-Season",                        2021),
    ("J. Cole",    "It's a Boy",                            2023),

    # ── Travis Scott ─────────────────────────────────────────────────────────
    ("Travis Scott", "Rodeo",                               2015),
    ("Travis Scott", "Birds in the Trap Sing McKnight",     2016),
    ("Travis Scott", "Astroworld",                          2018),
    ("Travis Scott", "Utopia",                              2023),

    # ── Post Malone ──────────────────────────────────────────────────────────
    ("Post Malone", "Stoney",                               2016),
    ("Post Malone", "Beerbongs and Bentleys",               2018),
    ("Post Malone", "Hollywood's Bleeding",                 2019),
    ("Post Malone", "Twelve Carat Toothache",               2022),
    ("Post Malone", "Austin",                               2023),

    # ── Future ───────────────────────────────────────────────────────────────
    ("Future",     "Pluto",                                 2012),
    ("Future",     "Honest",                                2014),
    ("Future",     "DS2",                                   2015),
    ("Future",     "EVOL",                                  2016),
    ("Future",     "Future",                                2017),
    ("Future",     "HNDRXX",                                2017),
    ("Future",     "The WIZRD",                             2019),

    # ── A$AP Rocky ───────────────────────────────────────────────────────────
    ("A$AP Rocky", "Long Live ASAP",                        2013),
    ("A$AP Rocky", "At Long Last ASAP",                     2015),
    ("A$AP Rocky", "Testing",                               2018),

    # ── Mac Miller ───────────────────────────────────────────────────────────
    ("Mac Miller", "Best Day Ever",                         2011),
    ("Mac Miller", "Blue Slide Park",                       2011),
    ("Mac Miller", "Watching Movies with the Sound Off",    2013),
    ("Mac Miller", "GO:OD AM",                              2015),
    ("Mac Miller", "The Divine Feminine",                   2016),
    ("Mac Miller", "Swimming",                              2018),
    ("Mac Miller", "Circles",                               2020),

    # ── Tyler the Creator ────────────────────────────────────────────────────
    ("Tyler the Creator", "Goblin",                         2011),
    ("Tyler the Creator", "Wolf",                           2013),
    ("Tyler the Creator", "Cherry Bomb",                    2015),
    ("Tyler the Creator", "Flower Boy",                     2017),
    ("Tyler the Creator", "Igor",                           2019),
    ("Tyler the Creator", "Call Me If You Get Lost",        2021),

    # ── Childish Gambino ─────────────────────────────────────────────────────
    ("Childish Gambino", "Camp",                            2011),
    ("Childish Gambino", "Because the Internet",            2013),
    ("Childish Gambino", "Kauai",                           2014),
    ("Childish Gambino", "Awaken My Love",                  2016),
    ("Childish Gambino", "3.15.20",                         2020),

    # ── Wiz Khalifa ──────────────────────────────────────────────────────────
    ("Wiz Khalifa", "Show and Prove",                       2006),
    ("Wiz Khalifa", "Deal or No Deal",                      2009),
    ("Wiz Khalifa", "Rolling Papers",                       2011),
    ("Wiz Khalifa", "O.N.I.F.C.",                           2012),
    ("Wiz Khalifa", "Blacc Hollywood",                      2014),
    ("Wiz Khalifa", "Khalifa",                              2016),

    # ── 50 Cent ──────────────────────────────────────────────────────────────
    ("50 Cent",    "Get Rich or Die Tryin",                 2003),
    ("50 Cent",    "The Massacre",                          2005),
    ("50 Cent",    "Curtis",                                2007),
    ("50 Cent",    "Before I Self Destruct",                2009),
    ("50 Cent",    "Street King Immortal",                  2023),

    # ── Lil Baby ─────────────────────────────────────────────────────────────
    ("Lil Baby",   "Harder Than Ever",                      2018),
    ("Lil Baby",   "My Turn",                               2020),
    ("Lil Baby",   "Voice of the Heroes",                   2021),
    ("Lil Baby",   "It's Only Me",                          2022),

    # ── Lil Uzi Vert ─────────────────────────────────────────────────────────
    ("Lil Uzi Vert", "Luv Is Rage",                         2015),
    ("Lil Uzi Vert", "Luv Is Rage 2",                       2017),
    ("Lil Uzi Vert", "Eternal Atake",                       2020),
    ("Lil Uzi Vert", "The Pink Tape",                       2023),

    # ── 21 Savage ────────────────────────────────────────────────────────────
    ("21 Savage",  "Issa Album",                            2017),
    ("21 Savage",  "I Am Greater Than I Was",               2018),
    ("21 Savage",  "Savage Mode II",                        2020),
    ("21 Savage",  "Her Loss",                              2022),

    # ── Juice WRLD ───────────────────────────────────────────────────────────
    ("Juice WRLD", "Goodbye and Good Riddance",             2018),
    ("Juice WRLD", "Death Race for Love",                   2019),
    ("Juice WRLD", "Legends Never Die",                     2020),

    # ── Young Thug ───────────────────────────────────────────────────────────
    ("Young Thug", "Barter 6",                              2015),
    ("Young Thug", "Jeffery",                               2016),
    ("Young Thug", "Beautiful Thugger Girls",               2017),
    ("Young Thug", "So Much Fun",                           2019),
    ("Young Thug", "Punk",                                  2021),

    # ── Meek Mill ────────────────────────────────────────────────────────────
    ("Meek Mill",  "Dreams and Nightmares",                 2012),
    ("Meek Mill",  "Dreams Worth More Than Money",          2015),
    ("Meek Mill",  "DC4",                                   2016),
    ("Meek Mill",  "Wins and Losses",                       2017),
    ("Meek Mill",  "Championships",                         2018),

    # ── Big Sean ─────────────────────────────────────────────────────────────
    ("Big Sean",   "Finally Famous",                        2011),
    ("Big Sean",   "Hall of Fame",                          2013),
    ("Big Sean",   "Dark Sky Paradise",                     2015),
    ("Big Sean",   "I Decided",                             2017),
    ("Big Sean",   "Detroit 2",                             2020),

    # ==========================================================================
    # NEW — POP
    # ==========================================================================

    # ── Ed Sheeran ───────────────────────────────────────────────────────────
    ("Ed Sheeran", "Plus",                                  2011),
    ("Ed Sheeran", "Multiply",                              2014),
    ("Ed Sheeran", "Divide",                                2017),
    ("Ed Sheeran", "No.6 Collaborations Project",           2019),
    ("Ed Sheeran", "Equals",                                2021),
    ("Ed Sheeran", "Subtract",                              2023),

    # ── Ariana Grande ────────────────────────────────────────────────────────
    ("Ariana Grande", "Yours Truly",                        2013),
    ("Ariana Grande", "My Everything",                      2014),
    ("Ariana Grande", "Dangerous Woman",                    2016),
    ("Ariana Grande", "Sweetener",                          2018),
    ("Ariana Grande", "Thank U Next",                       2019),
    ("Ariana Grande", "Positions",                          2020),

    # ── Lady Gaga ────────────────────────────────────────────────────────────
    ("Lady Gaga",  "The Fame",                              2008),
    ("Lady Gaga",  "The Fame Monster",                      2009),
    ("Lady Gaga",  "Born This Way",                         2011),
    ("Lady Gaga",  "ARTPOP",                                2013),
    ("Lady Gaga",  "Joanne",                                2016),
    ("Lady Gaga",  "Chromatica",                            2020),

    # ── Justin Bieber ────────────────────────────────────────────────────────
    ("Justin Bieber", "My World 2.0",                       2010),
    ("Justin Bieber", "Under the Mistletoe",                2011),
    ("Justin Bieber", "Believe",                            2012),
    ("Justin Bieber", "Purpose",                            2015),
    ("Justin Bieber", "Changes",                            2020),
    ("Justin Bieber", "Justice",                            2021),

    # ── The Weeknd ───────────────────────────────────────────────────────────
    ("The Weeknd", "Kiss Land",                             2013),
    ("The Weeknd", "Beauty Behind the Madness",             2015),
    ("The Weeknd", "Starboy",                               2016),
    ("The Weeknd", "After Hours",                           2020),
    ("The Weeknd", "Dawn FM",                               2022),

    # ── Katy Perry ───────────────────────────────────────────────────────────
    ("Katy Perry", "One of the Boys",                       2008),
    ("Katy Perry", "Teenage Dream",                         2010),
    ("Katy Perry", "Prism",                                 2013),
    ("Katy Perry", "Witness",                               2017),
    ("Katy Perry", "Smile",                                 2020),

    # ── Adele ────────────────────────────────────────────────────────────────
    ("Adele",      "19",                                    2008),
    ("Adele",      "21",                                    2011),
    ("Adele",      "25",                                    2015),
    ("Adele",      "30",                                    2021),

    # ── Billie Eilish ────────────────────────────────────────────────────────
    ("Billie Eilish", "When We All Fall Asleep Where Do We Go", 2019),
    ("Billie Eilish", "Happier Than Ever",                  2021),
    ("Billie Eilish", "Hit Me Hard and Soft",               2024),

    # ── Olivia Rodrigo ───────────────────────────────────────────────────────
    ("Olivia Rodrigo", "Sour",                              2021),
    ("Olivia Rodrigo", "Guts",                              2023),

    # ── Harry Styles ─────────────────────────────────────────────────────────
    ("Harry Styles", "Harry Styles",                        2017),
    ("Harry Styles", "Fine Line",                           2019),
    ("Harry Styles", "Harry's House",                       2022),

    # ── Dua Lipa ─────────────────────────────────────────────────────────────
    ("Dua Lipa",   "Dua Lipa",                              2017),
    ("Dua Lipa",   "Future Nostalgia",                      2020),
    ("Dua Lipa",   "Radical Optimism",                      2024),

    # ── Miley Cyrus ──────────────────────────────────────────────────────────
    ("Miley Cyrus", "Meet Miley Cyrus",                     2007),
    ("Miley Cyrus", "Breakout",                             2008),
    ("Miley Cyrus", "Can't Be Tamed",                       2010),
    ("Miley Cyrus", "Bangerz",                              2013),
    ("Miley Cyrus", "Miley Cyrus and Her Dead Petz",        2015),
    ("Miley Cyrus", "Younger Now",                          2017),
    ("Miley Cyrus", "Plastic Hearts",                       2020),
    ("Miley Cyrus", "Endless Summer Vacation",              2023),

    # ── Selena Gomez ─────────────────────────────────────────────────────────
    ("Selena Gomez", "Stars Dance",                         2013),
    ("Selena Gomez", "Revival",                             2015),
    ("Selena Gomez", "Rare",                                2020),

    # ── Sam Smith ────────────────────────────────────────────────────────────
    ("Sam Smith",  "In the Lonely Hour",                    2014),
    ("Sam Smith",  "The Thrill of It All",                  2017),
    ("Sam Smith",  "Love Goes",                             2020),
    ("Sam Smith",  "Gloria",                                2023),

    # ── Halsey ───────────────────────────────────────────────────────────────
    ("Halsey",     "Badlands",                              2015),
    ("Halsey",     "hopeless fountain kingdom",             2017),
    ("Halsey",     "Manic",                                 2020),
    ("Halsey",     "If I Can't Have Love I Want Power",     2021),

    # ── Shawn Mendes ─────────────────────────────────────────────────────────
    ("Shawn Mendes", "Handwritten",                         2015),
    ("Shawn Mendes", "Illuminate",                          2016),
    ("Shawn Mendes", "Shawn Mendes",                        2018),
    ("Shawn Mendes", "Wonder",                              2020),

    # ── Justin Timberlake ────────────────────────────────────────────────────
    ("Justin Timberlake", "Justified",                      2002),
    ("Justin Timberlake", "FutureSex LoveSounds",           2006),
    ("Justin Timberlake", "The 20/20 Experience",           2013),
    ("Justin Timberlake", "Man of the Woods",               2018),
    ("Justin Timberlake", "Everything I Thought It Was",    2024),

    # ── Maroon 5 ─────────────────────────────────────────────────────────────
    ("Maroon 5",   "Songs About Jane",                      2002),
    ("Maroon 5",   "It Won't Be Soon Before Long",          2007),
    ("Maroon 5",   "Hands All Over",                        2010),
    ("Maroon 5",   "Overexposed",                           2012),
    ("Maroon 5",   "V",                                     2014),
    ("Maroon 5",   "Red Pill Blues",                        2017),
    ("Maroon 5",   "Jordi",                                 2021),

    # ── Bruno Mars ───────────────────────────────────────────────────────────
    ("Bruno Mars", "Doo-Wops and Hooligans",                2010),
    ("Bruno Mars", "Unorthodox Jukebox",                    2012),
    ("Bruno Mars", "24K Magic",                             2016),

    # ==========================================================================
    # NEW — R&B / SOUL
    # ==========================================================================

    # ── Usher ────────────────────────────────────────────────────────────────
    ("Usher",      "My Way",                                1997),
    ("Usher",      "8701",                                  2001),
    ("Usher",      "Confessions",                           2004),
    ("Usher",      "Here I Stand",                          2008),
    ("Usher",      "Raymond v Raymond",                     2010),
    ("Usher",      "Looking 4 Myself",                      2012),
    ("Usher",      "Hard II Love",                          2016),
    ("Usher",      "Coming Home",                           2024),

    # ── Alicia Keys ──────────────────────────────────────────────────────────
    ("Alicia Keys", "Songs in A Minor",                     2001),
    ("Alicia Keys", "The Diary of Alicia Keys",             2003),
    ("Alicia Keys", "As I Am",                              2007),
    ("Alicia Keys", "The Element of Freedom",               2009),
    ("Alicia Keys", "Girl on Fire",                         2012),
    ("Alicia Keys", "In Common",                            2016),
    ("Alicia Keys", "ALICIA",                               2020),

    # ── John Legend ──────────────────────────────────────────────────────────
    ("John Legend", "Get Lifted",                           2004),
    ("John Legend", "Once Again",                           2006),
    ("John Legend", "Evolver",                              2008),
    ("John Legend", "Love in the Future",                   2013),
    ("John Legend", "Darkness and Light",                   2016),
    ("John Legend", "A Legendary Christmas",                2018),

    # ── Chris Brown ──────────────────────────────────────────────────────────
    ("Chris Brown", "Chris Brown",                          2005),
    ("Chris Brown", "Exclusive",                            2007),
    ("Chris Brown", "Graffiti",                             2009),
    ("Chris Brown", "F.A.M.E.",                             2011),
    ("Chris Brown", "Fortune",                              2012),
    ("Chris Brown", "X",                                    2014),
    ("Chris Brown", "Royalty",                              2015),
    ("Chris Brown", "Heartbreak on a Full Moon",            2017),

    # ── Mary J. Blige ────────────────────────────────────────────────────────
    ("Mary J. Blige", "What's the 411",                     1992),
    ("Mary J. Blige", "My Life",                            1994),
    ("Mary J. Blige", "Share My World",                     1997),
    ("Mary J. Blige", "Mary",                               1999),
    ("Mary J. Blige", "No More Drama",                      2001),
    ("Mary J. Blige", "Love and Life",                      2003),
    ("Mary J. Blige", "The Breakthrough",                   2005),
    ("Mary J. Blige", "Growing Pains",                      2007),

    # ── Ne-Yo ────────────────────────────────────────────────────────────────
    ("Ne-Yo",      "In My Own Words",                       2006),
    ("Ne-Yo",      "Because of You",                        2007),
    ("Ne-Yo",      "Year of the Gentleman",                 2008),
    ("Ne-Yo",      "Libra Scale",                           2010),
    ("Ne-Yo",      "R.E.D.",                                2012),

    # ── Frank Ocean ──────────────────────────────────────────────────────────
    ("Frank Ocean", "Channel Orange",                       2012),
    ("Frank Ocean", "Blonde",                               2016),

    # ── SZA ──────────────────────────────────────────────────────────────────
    ("SZA",        "Ctrl",                                  2017),
    ("SZA",        "SOS",                                   2022),

    # ── Miguel ───────────────────────────────────────────────────────────────
    ("Miguel",     "All I Want Is You",                     2010),
    ("Miguel",     "Kaleidoscope Dream",                    2012),
    ("Miguel",     "Wildheart",                             2015),
    ("Miguel",     "War and Leisure",                       2017),

    # ── Mariah Carey ─────────────────────────────────────────────────────────
    ("Mariah Carey", "Mariah Carey",                        1990),
    ("Mariah Carey", "Daydream",                            1995),
    ("Mariah Carey", "Butterfly",                           1997),
    ("Mariah Carey", "The Emancipation of Mimi",            2005),
    ("Mariah Carey", "E=MC2",                               2008),
    ("Mariah Carey", "Memoirs of an Imperfect Angel",       2009),

    # ==========================================================================
    # NEW — ROCK / ALTERNATIVE
    # ==========================================================================

    # ── Arctic Monkeys ───────────────────────────────────────────────────────
    ("Arctic Monkeys", "Whatever People Say I Am",          2006),
    ("Arctic Monkeys", "Favourite Worst Nightmare",         2007),
    ("Arctic Monkeys", "Humbug",                            2009),
    ("Arctic Monkeys", "Suck It and See",                   2011),
    ("Arctic Monkeys", "AM",                                2013),
    ("Arctic Monkeys", "Tranquility Base Hotel Casino",     2018),
    ("Arctic Monkeys", "The Car",                           2022),

    # ── Red Hot Chili Peppers ────────────────────────────────────────────────
    ("Red Hot Chili Peppers", "Blood Sugar Sex Magik",      1991),
    ("Red Hot Chili Peppers", "Californication",            1999),
    ("Red Hot Chili Peppers", "By the Way",                 2002),
    ("Red Hot Chili Peppers", "Stadium Arcadium",           2006),
    ("Red Hot Chili Peppers", "I'm With You",               2011),
    ("Red Hot Chili Peppers", "The Getaway",                2016),
    ("Red Hot Chili Peppers", "Unlimited Love",             2022),

    # ── Foo Fighters ─────────────────────────────────────────────────────────
    ("Foo Fighters", "Foo Fighters",                        1995),
    ("Foo Fighters", "The Colour and the Shape",            1997),
    ("Foo Fighters", "There Is Nothing Left to Lose",       1999),
    ("Foo Fighters", "One by One",                          2002),
    ("Foo Fighters", "In Your Honor",                       2005),
    ("Foo Fighters", "Echoes Silence Patience Grace",       2007),
    ("Foo Fighters", "Wasting Light",                       2011),
    ("Foo Fighters", "Concrete and Gold",                   2017),
    ("Foo Fighters", "Medicine at Midnight",                2021),

    # ── Green Day ────────────────────────────────────────────────────────────
    ("Green Day",  "Dookie",                                1994),
    ("Green Day",  "Insomniac",                             1995),
    ("Green Day",  "Nimrod",                                1997),
    ("Green Day",  "Warning",                               2000),
    ("Green Day",  "American Idiot",                        2004),
    ("Green Day",  "21st Century Breakdown",                2009),
    ("Green Day",  "Uno",                                   2012),
    ("Green Day",  "Revolution Radio",                      2016),

    # ── Linkin Park ──────────────────────────────────────────────────────────
    ("Linkin Park", "Hybrid Theory",                        2000),
    ("Linkin Park", "Meteora",                              2003),
    ("Linkin Park", "Minutes to Midnight",                  2007),
    ("Linkin Park", "A Thousand Suns",                      2010),
    ("Linkin Park", "Living Things",                        2012),
    ("Linkin Park", "The Hunting Party",                    2014),
    ("Linkin Park", "One More Light",                       2017),

    # ── Muse ─────────────────────────────────────────────────────────────────
    ("Muse",       "Showbiz",                               1999),
    ("Muse",       "Origin of Symmetry",                    2001),
    ("Muse",       "Absolution",                            2003),
    ("Muse",       "Black Holes and Revelations",           2006),
    ("Muse",       "The Resistance",                        2009),
    ("Muse",       "The 2nd Law",                           2012),
    ("Muse",       "Drones",                                2015),
    ("Muse",       "Simulation Theory",                     2018),
    ("Muse",       "Will of the People",                    2022),

    # ── The Killers ──────────────────────────────────────────────────────────
    ("The Killers", "Hot Fuss",                             2004),
    ("The Killers", "Sam's Town",                           2006),
    ("The Killers", "Day and Age",                          2008),
    ("The Killers", "Battle Born",                          2012),
    ("The Killers", "Wonderful Wonderful",                  2017),
    ("The Killers", "Imploding the Mirage",                 2020),
    ("The Killers", "Pressure Machine",                     2021),

    # ── Fall Out Boy ─────────────────────────────────────────────────────────
    ("Fall Out Boy", "From Under the Cork Tree",            2005),
    ("Fall Out Boy", "Infinity on High",                    2007),
    ("Fall Out Boy", "Folie a Deux",                        2008),
    ("Fall Out Boy", "Save Rock and Roll",                  2013),
    ("Fall Out Boy", "American Beauty American Psycho",     2015),
    ("Fall Out Boy", "Mania",                               2018),
    ("Fall Out Boy", "So Much (for) Stardust",              2023),

    # ── Twenty One Pilots ────────────────────────────────────────────────────
    ("Twenty One Pilots", "Regional at Best",               2011),
    ("Twenty One Pilots", "Vessel",                         2013),
    ("Twenty One Pilots", "Blurryface",                     2015),
    ("Twenty One Pilots", "Trench",                         2018),
    ("Twenty One Pilots", "Scaled and Icy",                 2021),
    ("Twenty One Pilots", "Clancy",                         2024),

    # ── Imagine Dragons ──────────────────────────────────────────────────────
    ("Imagine Dragons", "Night Visions",                    2012),
    ("Imagine Dragons", "Smoke and Mirrors",                2015),
    ("Imagine Dragons", "Evolve",                           2017),
    ("Imagine Dragons", "Origins",                          2018),
    ("Imagine Dragons", "Mercury Act 1",                    2021),

    # ── Paramore ─────────────────────────────────────────────────────────────
    ("Paramore",   "All We Know Is Falling",                2005),
    ("Paramore",   "Riot",                                  2007),
    ("Paramore",   "Brand New Eyes",                        2009),
    ("Paramore",   "Paramore",                              2013),
    ("Paramore",   "After Laughter",                        2017),
    ("Paramore",   "This Is Why",                           2023),

    # ── My Chemical Romance ──────────────────────────────────────────────────
    ("My Chemical Romance", "I Brought You My Bullets You Brought Me Your Love", 2002),
    ("My Chemical Romance", "Three Cheers for Sweet Revenge", 2004),
    ("My Chemical Romance", "The Black Parade",             2006),
    ("My Chemical Romance", "Danger Days The True Lives of the Fabulous Killjoys", 2010),

    # ── Panic at the Disco ───────────────────────────────────────────────────
    ("Panic at the Disco", "A Fever You Can't Sweat Out",   2005),
    ("Panic at the Disco", "Pretty Odd",                    2008),
    ("Panic at the Disco", "Vices and Virtues",             2011),
    ("Panic at the Disco", "Too Weird to Live Too Rare to Die", 2013),
    ("Panic at the Disco", "Death of a Bachelor",           2016),
    ("Panic at the Disco", "Pray for the Wicked",           2018),

    # ── Blink-182 ────────────────────────────────────────────────────────────
    ("Blink-182",  "Dude Ranch",                            1997),
    ("Blink-182",  "Enema of the State",                    1999),
    ("Blink-182",  "Take Off Your Pants and Jacket",        2001),
    ("Blink-182",  "Blink-182",                             2003),
    ("Blink-182",  "Neighborhoods",                         2011),
    ("Blink-182",  "California",                            2016),
    ("Blink-182",  "One More Time",                         2023),

    # ==========================================================================
    # NEW — ELECTRONIC / DANCE
    # ==========================================================================

    # ── Daft Punk ────────────────────────────────────────────────────────────
    ("Daft Punk",  "Homework",                              1997),
    ("Daft Punk",  "Discovery",                             2001),
    ("Daft Punk",  "Human After All",                       2005),
    ("Daft Punk",  "Random Access Memories",                2013),

    # ── Calvin Harris ────────────────────────────────────────────────────────
    ("Calvin Harris", "I Created Disco",                    2007),
    ("Calvin Harris", "Ready for the Weekend",              2009),
    ("Calvin Harris", "18 Months",                          2012),
    ("Calvin Harris", "Motion",                             2014),
    ("Calvin Harris", "Funk Wav Bounces Vol 1",             2017),
    ("Calvin Harris", "Funk Wav Bounces Vol 2",             2022),

    # ── The Chainsmokers ─────────────────────────────────────────────────────
    ("The Chainsmokers", "Memories Do Not Open",            2017),
    ("The Chainsmokers", "Sick Boy",                        2018),
    ("The Chainsmokers", "World War Joy",                   2019),

    # ── DJ Khaled ────────────────────────────────────────────────────────────
    ("DJ Khaled",  "Listennn the Album",                    2006),
    ("DJ Khaled",  "We the Best",                           2007),
    ("DJ Khaled",  "We Global",                             2008),
    ("DJ Khaled",  "Victory",                               2010),
    ("DJ Khaled",  "Suffering from Success",                2013),
    ("DJ Khaled",  "Major Key",                             2016),
    ("DJ Khaled",  "Grateful",                              2017),
    ("DJ Khaled",  "Father of Asahd",                       2019),
    ("DJ Khaled",  "Khaled Khaled",                         2021),

    # ==========================================================================
    # NEW — MORE ARTISTS
    # ==========================================================================

    # ── Nelly ────────────────────────────────────────────────────────────────
    ("Nelly",      "Country Grammar",                       2000),
    ("Nelly",      "Nellyville",                            2002),
    ("Nelly",      "Suit",                                  2004),
    ("Nelly",      "Brass Knuckles",                        2008),
    ("Nelly",      "M.O.",                                  2013),

    # ── Ludacris ─────────────────────────────────────────────────────────────
    ("Ludacris",   "Back for the First Time",               2000),
    ("Ludacris",   "Word of Mouf",                          2001),
    ("Ludacris",   "Chicken-n-Beer",                        2003),
    ("Ludacris",   "The Red Light District",                2004),
    ("Ludacris",   "Release Therapy",                       2006),
    ("Ludacris",   "Theater of the Mind",                   2008),

    # ── Snoop Dogg ───────────────────────────────────────────────────────────
    ("Snoop Dogg", "Doggystyle",                            1993),
    ("Snoop Dogg", "Tha Doggfather",                        1996),
    ("Snoop Dogg", "R&G Rhythm and Gangsta The Masterpiece", 2004),
    ("Snoop Dogg", "Tha Blue Carpet Treatment",             2006),
    ("Snoop Dogg", "Ego Trippin",                           2008),

    # ── T.I. ─────────────────────────────────────────────────────────────────
    ("T.I.",       "I'm Serious",                           2001),
    ("T.I.",       "Trap Muzik",                            2003),
    ("T.I.",       "Urban Legend",                          2004),
    ("T.I.",       "King",                                  2006),
    ("T.I.",       "T.I. vs T.I.P.",                        2007),
    ("T.I.",       "Paper Trail",                           2008),

    # ── Outkast ──────────────────────────────────────────────────────────────
    ("Outkast",    "Southernplayalisticadillacmuzik",        1994),
    ("Outkast",    "ATLiens",                               1996),
    ("Outkast",    "Aquemini",                              1998),
    ("Outkast",    "Stankonia",                             2000),
    ("Outkast",    "Speakerboxxx The Love Below",           2003),
    ("Outkast",    "Idlewild",                              2006),

    # ── Missy Elliott ────────────────────────────────────────────────────────
    ("Missy Elliott", "Supa Dupa Fly",                      1997),
    ("Missy Elliott", "Da Real World",                      1999),
    ("Missy Elliott", "Miss E So Addictive",                2001),
    ("Missy Elliott", "Under Construction",                 2002),
    ("Missy Elliott", "This Is Not a Test",                 2003),

    # ── Lauryn Hill ──────────────────────────────────────────────────────────
    ("Lauryn Hill", "The Miseducation of Lauryn Hill",      1998),

    # ── Chance the Rapper ────────────────────────────────────────────────────
    ("Chance the Rapper", "10 Day",                         2012),
    ("Chance the Rapper", "Acid Rap",                       2013),
    ("Chance the Rapper", "Coloring Book",                  2016),
    ("Chance the Rapper", "The Big Day",                    2019),

    # ── Logic ────────────────────────────────────────────────────────────────
    ("Logic",      "Under Pressure",                        2014),
    ("Logic",      "The Incredible True Story",             2015),
    ("Logic",      "Everybody",                             2017),
    ("Logic",      "YSIV",                                  2018),
    ("Logic",      "Confessions of a Dangerous Mind",       2019),

    # ── Polo G ───────────────────────────────────────────────────────────────
    ("Polo G",     "Die a Legend",                          2019),
    ("Polo G",     "The Goat",                              2020),
    ("Polo G",     "Hall of Fame",                          2021),

    # ── Gunna ────────────────────────────────────────────────────────────────
    ("Gunna",      "Drip or Drown 2",                       2019),
    ("Gunna",      "Wunna",                                 2020),
    ("Gunna",      "DS4Ever",                               2022),
    ("Gunna",      "a Gift and a Curse",                    2023),

    # ── Roddy Ricch ──────────────────────────────────────────────────────────
    ("Roddy Ricch", "Please Excuse Me for Being Antisocial", 2019),
    ("Roddy Ricch", "Live Life Fast",                       2021),

    # ── Jack Harlow ──────────────────────────────────────────────────────────
    ("Jack Harlow", "That's What They All Say",             2020),
    ("Jack Harlow", "Come Home the Kids Miss You",          2022),

    # ── Sia ──────────────────────────────────────────────────────────────────
    ("Sia",        "Some People Have Real Problems",        2008),
    ("Sia",        "We Are Born",                           2010),
    ("Sia",        "1000 Forms of Fear",                    2014),
    ("Sia",        "This Is Acting",                        2016),
    ("Sia",        "Everyday Is Christmas",                 2017),
    ("Sia",        "Music Songs from and Inspired by the Motion Picture", 2021),

    # ── P!nk ─────────────────────────────────────────────────────────────────
    ("P!nk",       "Can't Take Me Home",                    2000),
    ("P!nk",       "Missundaztood",                         2001),
    ("P!nk",       "Try This",                              2003),
    ("P!nk",       "I'm Not Dead",                          2006),
    ("P!nk",       "Funhouse",                              2008),
    ("P!nk",       "The Truth About Love",                  2012),
    ("P!nk",       "Beautiful Trauma",                      2017),

    # ── Avril Lavigne ────────────────────────────────────────────────────────
    ("Avril Lavigne", "Let Go",                             2002),
    ("Avril Lavigne", "Under My Skin",                      2004),
    ("Avril Lavigne", "The Best Damn Thing",                2007),
    ("Avril Lavigne", "Goodbye Lullaby",                    2011),
    ("Avril Lavigne", "Avril Lavigne",                      2013),

    # ── Nicki Minaj (additional) ──────────────────────────────────────────────
    # already covered above

    # ── Kelly Clarkson ───────────────────────────────────────────────────────
    ("Kelly Clarkson", "Thankful",                          2003),
    ("Kelly Clarkson", "Breakaway",                         2004),
    ("Kelly Clarkson", "My December",                       2007),
    ("Kelly Clarkson", "All I Ever Wanted",                 2009),
    ("Kelly Clarkson", "Stronger",                          2011),
    ("Kelly Clarkson", "Piece by Piece",                    2015),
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
        try:
            msg = resp.json()
        except Exception:
            msg = resp.text[:120]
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
    params = {"term": f"{artist} {album}", "entity": "album", "limit": 5}
    data = get_json(session, "https://itunes.apple.com/search", params=params)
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
    params = {
        "method": "track.getInfo", "api_key": LASTFM_API_KEY,
        "artist": artist, "track": title, "format": "json",
    }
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

# Maps Genius performance labels → our column names
GENIUS_ROLE_MAP = {
    "produced":          "producer",
    "co-produced":       "producer",
    "executive produced":"producer",
    "written":           "songwriter",
    "co-written":        "songwriter",
    "lyrics":            "songwriter",
    "composed":          "composer",
    "arranged":          "composer",
    "recorded":          "recording_engineer",
    "engineered":        "recording_engineer",
    "mixed":             "mixing_engineer",
    "mastered":          "mastering_engineer",
    "performed":         "performer",
    "featuring":         "performer",
    "vocals":            "performer",
    "additional vocals": "performer",
    "background vocals": "performer",
    "instruments":       "performer",
}

def _map_role(label: str) -> str:
    """Map a Genius performance label to one of our credit columns."""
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
    """
    Fetch Genius song detail and extract ALL credits from custom_performances.
    Also grabs writer_artists and producer_artists as fallback.
    Returns dict: column_name → [name, ...]
    """
    credits = {
        "producer":           [],
        "songwriter":         [],
        "composer":           [],
        "recording_engineer": [],
        "mixing_engineer":    [],
        "mastering_engineer": [],
        "performer":          [],
        "other":              [],
    }

    data = get_json(session, f"https://api.genius.com/songs/{song_id}",
                    headers=GENIUS_HEADERS, params={"text_format": "plain"})
    if not data:
        return credits

    song = data.get("response", {}).get("song", {})

    # Primary source: custom_performances (richest)
    for perf in song.get("custom_performances", []):
        label   = perf.get("label", "")
        artists = [a.get("name", "") for a in perf.get("artists", [])]
        col     = _map_role(label)
        credits[col].extend(artists)

    # Fallback / supplement: structured fields
    for w in song.get("writer_artists", []):
        credits["songwriter"].append(w.get("name", ""))
    for p in song.get("producer_artists", []):
        credits["producer"].append(p.get("name", ""))

    # Featured artists from relationships
    for feat in song.get("featured_artists", []):
        credits["performer"].append(feat.get("name", ""))

    return credits

# ==============================================================================
# DISCOGS — album-level backup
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
# WIKIPEDIA — sales + certifications
# ==============================================================================

WIKI_API     = "https://en.wikipedia.org/w/api.php"
WIKI_HEADERS = {"User-Agent": "MusicCreditsBot/1.0 (marko.kojic02@gmail.com)"}


def wiki_search_page(session, artist, album):
    data = get_json(session, WIKI_API, headers=WIKI_HEADERS, params={
        "action": "query", "list": "search",
        "srsearch": f"{album} {artist} album",
        "format": "json", "srlimit": 3,
    })
    if not data:
        return None
    results = data.get("query", {}).get("search", [])
    for r in results:
        if album.lower().split()[0] in r["title"].lower():
            return r["title"]
    return results[0]["title"] if results else None


def wiki_get_sales_and_certs(session, artist, album):
    result = {
        "wikipedia_sales_total": None,
        "cert_united_states":    None,
        "cert_united_kingdom":   None,
        "cert_australia":        None,
        "all_certifications":    None,
    }
    page_title = wiki_search_page(session, artist, album)
    if not page_title:
        print(f"    [Wikipedia] page not found")
        return result

    data = get_json(session, WIKI_API, headers=WIKI_HEADERS, params={
        "action": "parse", "page": page_title,
        "prop": "wikitext", "format": "json",
    })
    if not data:
        return result

    wikitext = data.get("parse", {}).get("wikitext", {}).get("*", "")

    # Worldwide sales total (largest salesamount in cert table)
    amounts = re.findall(r'salesamount=([0-9,]+)', wikitext)
    nums = [int(a.replace(",", "")) for a in amounts if a.replace(",", "").isdigit()]
    if nums:
        result["wikipedia_sales_total"] = max(nums)

    # Fallback: "X million copies worldwide"
    if not result["wikipedia_sales_total"]:
        m = re.search(
            r'([\d.]+)\s*million\s*(?:copies|albums|records)[^.]{0,60}'
            r'(?:worldwide|globally|internationally)', wikitext, re.IGNORECASE)
        if m:
            result["wikipedia_sales_total"] = int(float(m.group(1)) * 1_000_000)

    # Certifications
    cert_entries = re.findall(r'\{\{Certification Table Entry\|([^}]+)\}\}', wikitext)
    cert_list = []
    for entry in cert_entries:
        region = re.search(r'region=([^|}\n]+)', entry)
        award  = re.search(r'award=([^|}\n]+)', entry)
        number = re.search(r'number=([^|}\n]+)', entry)
        if not (region and award):
            continue
        region_str = region.group(1).strip()
        award_str  = award.group(1).strip()
        num_str    = number.group(1).strip() if number else ""
        cert_str   = f"{num_str}x {award_str}" if num_str else award_str
        cert_list.append(f"{region_str}: {cert_str}")
        rkey = region_str.lower().replace(" ", "_")
        col  = f"cert_{rkey}"
        if col in result:
            result[col] = cert_str

    result["all_certifications"] = " | ".join(cert_list) if cert_list else None

    sales_fmt = f"{result['wikipedia_sales_total']:,}" if result["wikipedia_sales_total"] else "—"
    print(f"    [Wikipedia] sales={sales_fmt}  "
          f"US={result['cert_united_states'] or '—'}  "
          f"UK={result['cert_united_kingdom'] or '—'}")
    return result

# ==============================================================================
# MERGE
# ==============================================================================

def merge_track(track, album_artist, album_title, album_year,
                genius, discogs, wiki):
    # Combine genius + discogs, genius takes priority
    producers  = genius.get("producer", [])           + discogs.get("producer", [])
    rec_eng    = genius.get("recording_engineer", []) + discogs.get("recording_engineer", [])
    mix_eng    = genius.get("mixing_engineer", [])    + discogs.get("mixing_engineer", [])
    mast_eng   = genius.get("mastering_engineer", []) + discogs.get("mastering_engineer", [])
    performers = track.get("artists", [])             + genius.get("performer", [])

    return {
        "album_artist":           album_artist,
        "album_title":            album_title,
        "album_year":             album_year,
        "wikipedia_sales_total":  wiki.get("wikipedia_sales_total"),
        "cert_united_states":     wiki.get("cert_united_states"),
        "cert_united_kingdom":    wiki.get("cert_united_kingdom"),
        "cert_australia":         wiki.get("cert_australia"),
        "all_certifications":     wiki.get("all_certifications"),
        "track_number":           track.get("track_number"),
        "title":                  track.get("title"),
        "lastfm_playcount":       track.get("playcount"),
        "duration_ms":            track.get("duration_ms"),
        "artist_performer":       join(performers),
        "songwriter_lyricist":    join(genius.get("songwriter", [])),
        "composer":               join(genius.get("composer", [])),
        "producer":               join(producers),
        "recording_engineer":     join(rec_eng),
        "mixing_engineer":        join(mix_eng),
        "mastering_engineer":     join(mast_eng),
        "itunes_track_id":        track.get("itunes_track_id"),
    }

# ==============================================================================
# COLLECT ONE ALBUM
# ==============================================================================

def collect_album(session, artist, album, year):
    # iTunes — track list
    collection_id = itunes_search_album(session, artist, album)
    if not collection_id:
        print(f"  [skip] Not found on iTunes.")
        return []
    tracks = itunes_get_tracks(session, collection_id)
    if not tracks:
        print(f"  [skip] No tracks returned.")
        return []
    print(f"  {len(tracks)} tracks found")

    # Discogs — album-level credits (one call per album)
    print(f"  [Discogs] Fetching credits …")
    discogs_id      = discogs_search_release(session, artist, album)
    discogs_credits = discogs_get_credits(session, discogs_id) if discogs_id else {}

    # Wikipedia — sales & certs (one call per album)
    print(f"  [Wikipedia] Fetching sales & certifications …")
    wiki_data = wiki_get_sales_and_certs(session, artist, album)
    time.sleep(0.5)

    rows = []
    for i, track in enumerate(tracks, 1):
        title = track["title"]
        print(f"  [{i}/{len(tracks)}] {title}")

        # Last.fm playcount
        track["playcount"] = lastfm_get_playcount(session, title, artist)

        # Genius — per-track full credits
        genius_id = genius_search_song(session, title, artist)
        if genius_id:
            genius_credits = genius_get_credits(session, genius_id)
            print(f"    [Genius] "
                  f"producers={genius_credits['producer'] or '—'} "
                  f"writers={genius_credits['songwriter'] or '—'}")
        else:
            genius_credits = {}
            print(f"    [Genius] not found")

        rows.append(merge_track(track, artist, album, year,
                                genius_credits, discogs_credits, wiki_data))
    return rows

# ==============================================================================
# MAIN
# ==============================================================================

def main():
    print("=" * 65)
    print("  Artist Discography Collector")
    print("  Sources: iTunes | Last.fm | Genius | Discogs | Wikipedia")
    print("=" * 65)

    out_path = Path(OUTPUT_FILE)
    collected_keys = set()
    if out_path.exists():
        try:
            existing = pd.read_csv(out_path, on_bad_lines="skip")
            if "album_artist" in existing.columns and "album_title" in existing.columns:
                collected_keys = set(zip(existing["album_artist"], existing["album_title"]))
                print(f"  Resuming — {len(collected_keys)} albums already collected.\n")
            else:
                print("  [warn] Incompatible existing CSV — starting fresh.\n")
                out_path.rename(out_path.with_suffix(".old.csv"))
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
