const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, AlignmentType, HeadingLevel, BorderStyle, WidthType,
  ShadingType, VerticalAlign, PageNumber, PageBreak, LevelFormat,
  ExternalHyperlink, TableOfContents
} = require("docx");
const fs = require("fs");

// ── Colours ────────────────────────────────────────────────────────────────
const BLUE      = "1F497D";
const LIGHTBLUE = "D5E8F0";
const MIDBLUE   = "BDD7EE";
const DARKGREY  = "404040";
const LIGHTGREY = "F2F2F2";
const RED       = "C00000";
const GREEN     = "375623";

// ── Helpers ────────────────────────────────────────────────────────────────
const border  = { style: BorderStyle.SINGLE, size: 1, color: "CCCCCC" };
const borders = { top: border, bottom: border, left: border, right: border };
const noBorder = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: noBorder, bottom: noBorder, left: noBorder, right: noBorder };

function h1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    spacing: { before: 360, after: 120 },
    children: [new TextRun({ text, bold: true, size: 32, color: BLUE, font: "Arial" })]
  });
}

function h2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 240, after: 80 },
    children: [new TextRun({ text, bold: true, size: 26, color: BLUE, font: "Arial" })]
  });
}

function h3(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_3,
    spacing: { before: 180, after: 60 },
    children: [new TextRun({ text, bold: true, size: 24, color: DARKGREY, font: "Arial" })]
  });
}

function p(text, opts = {}) {
  return new Paragraph({
    spacing: { before: 80, after: 80, line: 276 },
    alignment: opts.center ? AlignmentType.CENTER : AlignmentType.JUSTIFIED,
    children: [new TextRun({
      text,
      size: 22,
      font: "Arial",
      color: opts.color || DARKGREY,
      bold: opts.bold || false,
      italics: opts.italic || false,
    })]
  });
}

function mixed(runs) {
  return new Paragraph({
    spacing: { before: 80, after: 80, line: 276 },
    alignment: AlignmentType.JUSTIFIED,
    children: runs.map(r => new TextRun({
      text: r.text,
      size: 22,
      font: "Arial",
      color: r.color || DARKGREY,
      bold: r.bold || false,
      italics: r.italic || false,
    }))
  });
}

function bullet(text, sub = false) {
  return new Paragraph({
    numbering: { reference: sub ? "sub-bullets" : "bullets", level: 0 },
    spacing: { before: 40, after: 40 },
    children: [new TextRun({ text, size: 22, font: "Arial", color: DARKGREY })]
  });
}

function pageBreak() {
  return new Paragraph({ children: [new PageBreak()] });
}

function divider() {
  return new Paragraph({
    spacing: { before: 120, after: 120 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: BLUE, space: 1 } },
    children: [new TextRun("")]
  });
}

function headerCell(text, width, shade = LIGHTBLUE) {
  return new TableCell({
    borders,
    width: { size: width, type: WidthType.DXA },
    shading: { fill: shade, type: ShadingType.CLEAR },
    margins: { top: 80, bottom: 80, left: 120, right: 120 },
    children: [new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text, bold: true, size: 20, font: "Arial", color: BLUE })]
    })]
  });
}

function dataCell(text, width, shade = "FFFFFF", bold = false, color = DARKGREY) {
  return new TableCell({
    borders,
    width: { size: width, type: WidthType.DXA },
    shading: { fill: shade, type: ShadingType.CLEAR },
    margins: { top: 60, bottom: 60, left: 120, right: 120 },
    children: [new Paragraph({
      children: [new TextRun({ text, size: 20, font: "Arial", bold, color })]
    })]
  });
}

function callout(text, color = LIGHTBLUE, borderColor = BLUE) {
  return new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: [9360],
    rows: [new TableRow({ children: [new TableCell({
      borders: {
        top:    { style: BorderStyle.SINGLE, size: 6, color: borderColor },
        bottom: { style: BorderStyle.SINGLE, size: 6, color: borderColor },
        left:   { style: BorderStyle.SINGLE, size: 18, color: borderColor },
        right:  { style: BorderStyle.SINGLE, size: 6, color: borderColor },
      },
      width: { size: 9360, type: WidthType.DXA },
      shading: { fill: color, type: ShadingType.CLEAR },
      margins: { top: 120, bottom: 120, left: 180, right: 180 },
      children: [new Paragraph({
        spacing: { line: 276 },
        children: [new TextRun({ text, size: 22, font: "Arial", color: DARKGREY, italics: true })]
      })]
    })]})],
  });
}

// ── Document ───────────────────────────────────────────────────────────────
const doc = new Document({
  numbering: {
    config: [
      {
        reference: "bullets",
        levels: [{
          level: 0, format: LevelFormat.BULLET, text: "•",
          alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 720, hanging: 360 } } }
        }]
      },
      {
        reference: "sub-bullets",
        levels: [{
          level: 0, format: LevelFormat.BULLET, text: "◦",
          alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 1080, hanging: 360 } } }
        }]
      },
      {
        reference: "numbers",
        levels: [{
          level: 0, format: LevelFormat.DECIMAL, text: "%1.",
          alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 720, hanging: 360 } } }
        }]
      },
    ]
  },
  styles: {
    default: {
      document: { run: { font: "Arial", size: 22, color: DARKGREY } }
    },
    paragraphStyles: [
      {
        id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 32, bold: true, font: "Arial", color: BLUE },
        paragraph: { spacing: { before: 360, after: 120 }, outlineLevel: 0 }
      },
      {
        id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 26, bold: true, font: "Arial", color: BLUE },
        paragraph: { spacing: { before: 240, after: 80 }, outlineLevel: 1 }
      },
      {
        id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 24, bold: true, font: "Arial", color: DARKGREY },
        paragraph: { spacing: { before: 180, after: 60 }, outlineLevel: 2 }
      },
    ]
  },
  sections: [{
    properties: {
      page: {
        size: { width: 12240, height: 15840 },
        margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 }
      }
    },
    headers: {
      default: new Header({
        children: [new Paragraph({
          border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: BLUE, space: 1 } },
          children: [
            new TextRun({ text: "Music Network Analysis", size: 18, font: "Arial", color: BLUE, bold: true }),
            new TextRun({ text: "   |   Who Makes a Song Successful?", size: 18, font: "Arial", color: "888888" })
          ]
        })]
      })
    },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          border: { top: { style: BorderStyle.SINGLE, size: 4, color: BLUE, space: 1 } },
          alignment: AlignmentType.CENTER,
          children: [
            new TextRun({ text: "Page ", size: 18, font: "Arial", color: "888888" }),
            new TextRun({ children: [PageNumber.CURRENT], size: 18, font: "Arial", color: "888888" }),
            new TextRun({ text: " of ", size: 18, font: "Arial", color: "888888" }),
            new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 18, font: "Arial", color: "888888" }),
          ]
        })]
      })
    },
    children: [

      // ════════════════════════════════════════════
      // TITLE PAGE
      // ════════════════════════════════════════════
      new Paragraph({ spacing: { before: 1440, after: 0 }, children: [new TextRun("")] }),

      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { before: 0, after: 120 },
        children: [new TextRun({ text: "MUSIC NETWORK ANALYSIS", bold: true, size: 52, font: "Arial", color: BLUE })]
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { before: 0, after: 480 },
        children: [new TextRun({ text: "Who Is Most Responsible for a Song's Success?", size: 30, font: "Arial", color: DARKGREY, italics: true })]
      }),

      divider(),

      new Paragraph({ spacing: { before: 240, after: 40 }, alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "Social Network Analysis 2.0", size: 22, font: "Arial", color: "888888" })]
      }),
      new Paragraph({ spacing: { before: 40, after: 40 }, alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "Higher School of Economics", size: 22, font: "Arial", color: "888888" })]
      }),
      new Paragraph({ spacing: { before: 40, after: 40 }, alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "2026", size: 22, font: "Arial", color: "888888" })]
      }),

      pageBreak(),

      // ════════════════════════════════════════════
      // 1. RESEARCH QUESTION
      // ════════════════════════════════════════════
      h1("1. Research Question"),
      divider(),

      p("The central question driving this project is deceptively simple: when a song becomes a hit, who deserves the credit? Is it the artist performing it, the producer who crafted the beat, the songwriter who wrote the lyrics, or the engineers who mixed and mastered the final recording?"),

      p("This project applies Social Network Analysis (SNA) to the music industry to answer this question empirically. By modelling music credits as a bipartite graph — connecting people to the songs they worked on — and correlating network-based reputation scores with song popularity, we aim to identify which professional role most strongly predicts commercial success."),

      new Paragraph({ spacing: { before: 120, after: 120 }, children: [new TextRun("")] }),

      callout(
        "Core hypothesis: In the music industry, certain roles (e.g. producer, songwriter) have a disproportionate influence on a song's success compared to others (e.g. mastering engineer). Network analysis of credits data can reveal this signal.",
        LIGHTBLUE, BLUE
      ),

      pageBreak(),

      // ════════════════════════════════════════════
      // 2. DATA SOURCES
      // ════════════════════════════════════════════
      h1("2. Data Sources & APIs"),
      divider(),

      p("The project required combining multiple data sources because no single API provides both comprehensive credits data and a reliable success metric. The following sources were evaluated and integrated:"),

      new Paragraph({ spacing: { before: 120, after: 80 }, children: [new TextRun("")] }),

      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [2200, 2200, 2960, 2000],
        rows: [
          new TableRow({ children: [
            headerCell("Source", 2200),
            headerCell("Used For", 2200),
            headerCell("Notes", 2960),
            headerCell("Status", 2000),
          ]}),
          new TableRow({ children: [
            dataCell("Spotify API", 2200, LIGHTGREY, true),
            dataCell("Track listings, popularity score", 2200, LIGHTGREY),
            dataCell("Originally the primary source. Blocked — requires Premium subscription", 2960, LIGHTGREY),
            dataCell("Removed", 2000, LIGHTGREY, false, RED),
          ]}),
          new TableRow({ children: [
            dataCell("iTunes Search API", 2200, "FFFFFF", true),
            dataCell("Track listings, duration", 2200),
            dataCell("Free, no authentication required. Used as album track source", 2960),
            dataCell("Active", 2000, "FFFFFF", false, GREEN),
          ]}),
          new TableRow({ children: [
            dataCell("Genius API", 2200, LIGHTGREY, true),
            dataCell("Full credits via custom_performances", 2200, LIGHTGREY),
            dataCell("Primary credits source. Returns producers, songwriters, engineers, mixers per track", 2960, LIGHTGREY),
            dataCell("Active", 2000, LIGHTGREY, false, GREEN),
          ]}),
          new TableRow({ children: [
            dataCell("Last.fm API", 2200, "FFFFFF", true),
            dataCell("Playcount (success metric)", 2200),
            dataCell("Community-driven scrobble counts. Not official streams but correlates with popularity", 2960),
            dataCell("Active", 2000, "FFFFFF", false, GREEN),
          ]}),
          new TableRow({ children: [
            dataCell("Discogs API", 2200, LIGHTGREY, true),
            dataCell("Album-level backup credits", 2200, LIGHTGREY),
            dataCell("Supplements Genius for album-level engineering credits", 2960, LIGHTGREY),
            dataCell("Active", 2000, LIGHTGREY, false, GREEN),
          ]}),
          new TableRow({ children: [
            dataCell("Wikipedia API", 2200, "FFFFFF", true),
            dataCell("Sales figures, certifications", 2200),
            dataCell("Scraped certification tables (RIAA, BPI) and salesamount fields", 2960),
            dataCell("Active", 2000, "FFFFFF", false, GREEN),
          ]}),
          new TableRow({ children: [
            dataCell("MusicBrainz API", 2200, LIGHTGREY, true),
            dataCell("Credits (producers, composers)", 2200, LIGHTGREY),
            dataCell("Removed due to strict 1 request/second rate limit making collection 10x slower", 2960, LIGHTGREY),
            dataCell("Removed", 2000, LIGHTGREY, false, RED),
          ]}),
        ]
      }),

      pageBreak(),

      // ════════════════════════════════════════════
      // 3. DATA COLLECTION PIPELINE
      // ════════════════════════════════════════════
      h1("3. Data Collection Pipeline"),
      divider(),

      p("Data collection went through three major iterations, each addressing limitations discovered in the previous approach."),

      new Paragraph({ spacing: { before: 120 }, children: [new TextRun("")] }),

      h2("3.1 Iteration 1 — Album-Level Collection"),

      p("The first collector (artist_discography_collector.py) assembled credits at the album level for 70+ famous artists, targeting 5-10 albums per artist for a total of 500+ albums. For each album the pipeline:"),

      bullet("Called iTunes Search API to get the track listing"),
      bullet("Called Discogs to get album-level production credits"),
      bullet("Called Wikipedia to scrape worldwide sales figures and RIAA/BPI certifications"),
      bullet("Called Genius once per track to get detailed per-song credits"),
      bullet("Called Last.fm once per track to get the playcount"),

      new Paragraph({ spacing: { before: 80 }, children: [new TextRun("")] }),

      p("Artists covered spanned Hip-Hop, Pop, R&B, Rock, and Electronic genres, including Kanye West, Eminem, Beyonce, Jay-Z, Drake, Taylor Swift, Radiohead, Coldplay, and Kendrick Lamar among many others."),

      new Paragraph({ spacing: { before: 120 }, children: [new TextRun("")] }),

      h2("3.2 Iteration 2 — Singles-Level Collection with Stratified Sampling"),

      p("The album-level approach was redesigned for the primary analysis. Instead of full albums, the singles collector (singles_collector.py) used Last.fm's artist.gettoptracks endpoint to automatically fetch the most-played songs for 100 artists, then applied stratified sampling:"),

      bullet("Top 5 songs (hits) — high playcount"),
      bullet("5 songs from the middle of the popularity ranking (mid-tier)"),
      bullet("5 songs from the bottom of the top-50 (deep cuts)"),

      new Paragraph({ spacing: { before: 80 }, children: [new TextRun("")] }),

      callout(
        "Why stratified sampling? If we only collected the top 10 songs per artist, every song would be a hit — there would be no variance in the success metric and any correlation would be meaningless. By including mid-tier and deep cuts, we create real variance between successful and unsuccessful songs from the same artist, which is the foundation of a valid correlation analysis.",
        "FFF9E6", "E8A04C"
      ),

      new Paragraph({ spacing: { before: 80 }, children: [new TextRun("")] }),
      p("This produced approximately 900-1,500 singles across 100 artists with genuine spread in playcount values."),

      new Paragraph({ spacing: { before: 120 }, children: [new TextRun("")] }),

      h2("3.3 Iteration 3 — Contributor-Centric Collection"),

      p("A third collector (contributor_collector.py) inverts the data collection approach entirely. Instead of starting from artists, it starts from 137 famous contributors across four roles:"),

      bullet("76 producers (Dr. Dre, Pharrell Williams, Rick Rubin, Metro Boomin, Finneas, Jack Antonoff, etc.)"),
      bullet("30 songwriters (Diane Warren, Sia, Ne-Yo, Julia Michaels, Justin Tranter, etc.)"),
      bullet("20 mixing engineers (Manny Marroquin, Derek Ali, Serban Ghenea, Chris Lord-Alge, etc.)"),
      bullet("12 mastering engineers (Bernie Grundman, Bob Ludwig, Emily Lazar, etc.)"),

      new Paragraph({ spacing: { before: 80 }, children: [new TextRun("")] }),

      p("For each contributor, the script fetches their Genius artist page, retrieves songs they worked on (across many different artists), verifies their credit in the expected role, and collects Last.fm playcounts. Target: ~4,000 additional songs. Combined with the singles dataset this reaches approximately 5,000 total data points."),

      pageBreak(),

      // ════════════════════════════════════════════
      // 4. PROBLEMS & SOLUTIONS
      // ════════════════════════════════════════════
      h1("4. Problems Encountered & How We Fixed Them"),
      divider(),

      h2("4.1 Spotify API Blocked"),
      mixed([
        { text: "Problem: ", bold: true },
        { text: "Spotify's Web API requires a Premium subscription as of 2024. The script was returning HTTP 403 errors for all search and track endpoints after working for the first ~38 albums (the token had been issued before the policy check took effect)." }
      ]),
      mixed([
        { text: "Solution: ", bold: true, color: GREEN },
        { text: "Replaced Spotify entirely with iTunes Search API (track listings, free, no auth) and Last.fm (playcount as popularity proxy)." }
      ]),

      new Paragraph({ spacing: { before: 80 }, children: [new TextRun("")] }),

      h2("4.2 MusicBrainz Rate Limiting"),
      mixed([
        { text: "Problem: ", bold: true },
        { text: "MusicBrainz enforces a strict 1 request per second rate limit for unauthenticated clients. Each track required 2 requests (recording lookup + work relationship lookup), making the collection approximately 10x slower than other APIs." }
      ]),
      mixed([
        { text: "Solution: ", bold: true, color: GREEN },
        { text: "Removed MusicBrainz entirely. Genius's custom_performances field was found to be richer and faster — it returns producers, engineers, mixers, songwriters, and performers all in a single API call per song." }
      ]),

      new Paragraph({ spacing: { before: 80 }, children: [new TextRun("")] }),

      h2("4.3 The Circularity Problem in Graph Analysis"),
      mixed([
        { text: "Problem: ", bold: true },
        { text: "The first graph analysis showed suspiciously identical correlation values (~0.65-0.70) for all roles — producer, songwriter, recording engineer, mastering engineer all scored the same. This is impossible in reality." }
      ]),
      p("The root cause was a circular definition: a person's reputation score was computed as the average playcount of all songs they worked on, then used to predict the playcount of those same songs. This means we were measuring 'popular artists have popular songs' rather than any role-specific effect."),

      callout(
        "Example of the circularity: Taylor Swift is credited as a songwriter on all her own songs. Her 'reputation as a songwriter' = average playcount of Taylor Swift songs. Then we 'predict' that Taylor Swift songs have high playcounts because their songwriter has high reputation. This is the same number used twice.",
        "FFE8E8", RED
      ),

      new Paragraph({ spacing: { before: 80 }, children: [new TextRun("")] }),

      mixed([
        { text: "Solution (Cross-Artist Reputation): ", bold: true, color: GREEN },
        { text: "Implemented a leave-one-out approach where a contributor's reputation for predicting a song by artist A is computed only from their work with artists other than A. This cleanly separates predictor from outcome." }
      ]),
      p("For example: when predicting the success of Drake's 'Hotline Bling' (produced by Nineteen85), Nineteen85's quality score is calculated from his productions for non-Drake artists only. If he produced hits for other artists, that is a genuine cross-validated signal."),

      new Paragraph({ spacing: { before: 80 }, children: [new TextRun("")] }),

      h2("4.4 Wikipedia Sales Data Quality"),
      mixed([
        { text: "Problem: ", bold: true },
        { text: "The Wikipedia scraper extracted salesamount values from certification tables — but these are regional sales figures, not worldwide totals. This led to obviously wrong results such as Kanye's Graduation showing 2,500 copies sold (a small regional entry) instead of ~10 million." }
      ]),
      mixed([
        { text: "Solution: ", bold: true, color: GREEN },
        { text: "Changed the waterfall priority in data_transformation.py to use RIAA US certification first (standardised, e.g. 10x Platinum = 10,000,000 copies) rather than raw salesamount values. Wikipedia salesamount is now only used as a fallback when it exceeds 500,000." }
      ]),

      new Paragraph({ spacing: { before: 80 }, children: [new TextRun("")] }),

      h2("4.5 CSV Column Misalignment"),
      mixed([
        { text: "Problem: ", bold: true },
        { text: "When the popularity_tier column was added to the script mid-collection, rows already saved to the CSV had 13 columns while new rows had 14. This caused column misalignment, with 'deep' appearing in the lastfm_playcount column." }
      ]),
      mixed([
        { text: "Solution: ", bold: true, color: GREEN },
        { text: "The analysis script was updated to handle missing popularity_tier gracefully (fillna). The first 20 affected rows were manually corrected in Excel. Future runs always write with consistent column ordering." }
      ]),

      new Paragraph({ spacing: { before: 80 }, children: [new TextRun("")] }),

      h2("4.6 Genius API Rate Limiting (10,000 req/day)"),
      mixed([
        { text: "Problem: ", bold: true },
        { text: "Parallelizing the contributor collector with 8 threads caused Genius API to be exhausted (10,000 daily requests) after just 3 contributors, because all 100 song slots were submitted simultaneously before early stopping could cancel them." }
      ]),
      mixed([
        { text: "Solution: ", bold: true, color: GREEN },
        { text: "Switched to batched parallelism — submit 10 songs at a time, stop the moment 30 confirmed songs are found. This caps calls per contributor at ~40-50 instead of ~100, bringing total daily usage to approximately 5,500 calls for all 137 contributors." }
      ]),

      pageBreak(),

      // ════════════════════════════════════════════
      // 5. GRAPH MODEL
      // ════════════════════════════════════════════
      h1("5. Graph Model"),
      divider(),

      h2("5.1 Structure"),
      p("The core data structure is a bipartite graph with two types of nodes:"),

      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [2000, 2500, 4860],
        rows: [
          new TableRow({ children: [
            headerCell("Node Type", 2000),
            headerCell("Example", 2500),
            headerCell("Attributes", 4860),
          ]}),
          new TableRow({ children: [
            dataCell("PERSON", 2000, LIGHTGREY, true),
            dataCell("Dr. Dre, Max Martin", 2500, LIGHTGREY),
            dataCell("name, roles (set of all roles observed), song_count, avg_plays", 4860, LIGHTGREY),
          ]}),
          new TableRow({ children: [
            dataCell("SONG", 2000, "FFFFFF", true),
            dataCell("Humble. by Kendrick Lamar", 2500),
            dataCell("title, artist, lastfm_playcount, popularity_tier (hit/mid/deep)", 4860),
          ]}),
        ]
      }),

      new Paragraph({ spacing: { before: 80 }, children: [new TextRun("")] }),

      p("Edges connect a PERSON to a SONG and carry a roles attribute (a set) indicating in which capacities the person contributed: producer, songwriter, mixing_engineer, mastering_engineer, recording_engineer, composer, or performer."),

      new Paragraph({ spacing: { before: 120 }, children: [new TextRun("")] }),

      h2("5.2 Metrics"),

      h3("Cross-Artist Reputation Score"),
      p("For every person P and every song S by artist A, P's reputation score relative to S is:"),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { before: 80, after: 80 },
        children: [new TextRun({ text: "reputation(P, S) = mean( playcount(song) for all songs worked on by P where artist != A )", size: 20, font: "Courier New", color: BLUE })]
      }),
      p("This is the cross-artist leave-one-out formulation that avoids the circularity problem."),

      h3("Role Quality Score"),
      p("For every song S and every role R, the role quality score is:"),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { before: 80, after: 80 },
        children: [new TextRun({ text: "quality(S, R) = max( reputation(P, S) for all P credited in role R on song S )", size: 20, font: "Courier New", color: BLUE })]
      }),
      p("This captures 'did this song have a star contributor in this role?' — star being defined by their track record with other artists."),

      h3("Correlation Analysis"),
      p("Pearson and Spearman correlations are computed between each role's quality scores and the songs' Last.fm playcounts. Both measures are reported because Pearson captures linear relationships while Spearman is robust to outliers."),

      pageBreak(),

      // ════════════════════════════════════════════
      // 6. RESULTS
      // ════════════════════════════════════════════
      h1("6. Results"),
      divider(),

      h2("6.1 Preliminary Results (Pre-Cross-Artist Fix)"),

      p("The first round of analysis (before the circularity fix) showed all roles with near-identical high correlations (~0.60-0.70, all p<0.001). This confirmed the circularity hypothesis — the analysis was measuring artist popularity, not role quality."),

      new Paragraph({ spacing: { before: 80 }, children: [new TextRun("")] }),

      h2("6.2 Cross-Artist Results (900 Singles Dataset)"),

      p("After applying the cross-artist reputation approach, the results became meaningfully differentiated. Key findings from the singles dataset:"),

      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [2800, 1800, 1800, 1900, 1060],
        rows: [
          new TableRow({ children: [
            headerCell("Role", 2800),
            headerCell("Pearson r", 1800),
            headerCell("Spearman r", 1800),
            headerCell("Significance", 1900),
            headerCell("Rank", 1060),
          ]}),
          new TableRow({ children: [
            dataCell("Recording Engineer", 2800, LIGHTGREY, true),
            dataCell("0.33", 1800, LIGHTGREY, false, BLUE),
            dataCell("0.35", 1800, LIGHTGREY),
            dataCell("p < 0.001 ***", 1900, LIGHTGREY, false, GREEN),
            dataCell("#1", 1060, LIGHTGREY, true, BLUE),
          ]}),
          new TableRow({ children: [
            dataCell("Mixing Engineer", 2800, "FFFFFF", true),
            dataCell("0.15", 1800),
            dataCell("0.22", 1800),
            dataCell("p < 0.05 *", 1900, "FFFFFF", false, GREEN),
            dataCell("#2", 1060, "FFFFFF", true, BLUE),
          ]}),
          new TableRow({ children: [
            dataCell("Songwriter", 2800, LIGHTGREY, true),
            dataCell("0.13", 1800, LIGHTGREY),
            dataCell("0.18", 1800, LIGHTGREY),
            dataCell("p < 0.001 ***", 1900, LIGHTGREY, false, GREEN),
            dataCell("#3", 1060, LIGHTGREY, true, BLUE),
          ]}),
          new TableRow({ children: [
            dataCell("Artist / Performer", 2800, "FFFFFF", true),
            dataCell("0.10", 1800),
            dataCell("0.15", 1800),
            dataCell("p < 0.001 ***", 1900, "FFFFFF", false, GREEN),
            dataCell("#4", 1060, "FFFFFF", true, BLUE),
          ]}),
          new TableRow({ children: [
            dataCell("Producer", 2800, LIGHTGREY, true),
            dataCell("0.04", 1800, LIGHTGREY),
            dataCell("0.08", 1800, LIGHTGREY),
            dataCell("p < 0.01 **", 1900, LIGHTGREY, false, GREEN),
            dataCell("#5", 1060, LIGHTGREY, true, BLUE),
          ]}),
          new TableRow({ children: [
            dataCell("Mastering Engineer", 2800, "FFFFFF", true),
            dataCell("−0.10", 1800, "FFFFFF", false, RED),
            dataCell("−0.15", 1800, "FFFFFF", false, RED),
            dataCell("p < 0.05 *", 1900, "FFFFFF", false, GREEN),
            dataCell("#6", 1060, "FFFFFF", true, BLUE),
          ]}),
        ]
      }),

      new Paragraph({ spacing: { before: 120 }, children: [new TextRun("")] }),

      callout(
        "Key finding: After removing the circularity bias, the correlations dropped substantially (from ~0.65 to ~0.04-0.33), which is expected — the true signal is much weaker than the circular one. The ranking of roles changed dramatically: Recording Engineer moved to #1, while Producer — often assumed to be the most important role — fell to #5. Mastering Engineer showed a slight negative correlation, suggesting it is an independent quality-control role rather than a success predictor.",
        "E8F4E8", GREEN
      ),

      new Paragraph({ spacing: { before: 120 }, children: [new TextRun("")] }),

      h2("6.3 Tier Breakdown"),

      p("The tier breakdown chart (Star contributor vs No-Star, split by hit/mid/deep) revealed an important asymmetry:"),

      bullet("For Recording Engineers: star contributors appear more frequently on hit songs than on deep cuts, with a visible gap at all tiers"),
      bullet("For Mixing Engineers: the star vs no-star gap is largest for hit songs but shrinks for deep cuts"),
      bullet("For Songwriters: the gap is smaller and less consistent, suggesting songwriting quality is harder to measure through cross-artist reputation alone"),

      new Paragraph({ spacing: { before: 120 }, children: [new TextRun("")] }),

      h2("6.4 Limitations of Current Results"),

      bullet("Sample size for cross-artist analysis is reduced: many contributors only appear in one artist's catalog, making their cross-artist reputation score unavailable (NaN). This is why sample sizes in the correlation table vary by role."),
      bullet("Last.fm playcount is community-driven and biased toward certain demographics (rock/indie listeners over-represented). Cross-genre comparisons may be skewed."),
      bullet("Genius coverage of engineering credits is uneven — older albums (pre-2010) have fewer custom_performances entries than newer ones."),
      bullet("The contributor-centric dataset is still being collected at the time of writing. Final results with 5,000+ songs may differ."),

      pageBreak(),

      // ════════════════════════════════════════════
      // 7. SCRIPTS & ARCHITECTURE
      // ════════════════════════════════════════════
      h1("7. Project Architecture"),
      divider(),

      p("The project consists of five Python scripts that form a sequential pipeline:"),

      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [3000, 3200, 3160],
        rows: [
          new TableRow({ children: [
            headerCell("Script", 3000),
            headerCell("Purpose", 3200),
            headerCell("Output", 3160),
          ]}),
          new TableRow({ children: [
            dataCell("artist_discography_collector.py", 3000, LIGHTGREY, true),
            dataCell("Collect album + track credits for 500+ albums from 70+ artists", 3200, LIGHTGREY),
            dataCell("artist_discography_credits.csv", 3160, LIGHTGREY),
          ]}),
          new TableRow({ children: [
            dataCell("singles_collector.py", 3000, "FFFFFF", true),
            dataCell("Collect stratified singles (hit/mid/deep) for 100 artists", 3200),
            dataCell("singles_credits.csv", 3160),
          ]}),
          new TableRow({ children: [
            dataCell("contributor_collector.py", 3000, LIGHTGREY, true),
            dataCell("Collect songs from 137 producers/songwriters/engineers' pages", 3200, LIGHTGREY),
            dataCell("contributor_credits.csv", 3160, LIGHTGREY),
          ]}),
          new TableRow({ children: [
            dataCell("data_transformation.py", 3000, "FFFFFF", true),
            dataCell("Compute unified sales_score using RIAA cert waterfall", 3200),
            dataCell("*_transformed.csv", 3160),
          ]}),
          new TableRow({ children: [
            dataCell("singles_graph_analysis.py", 3000, LIGHTGREY, true),
            dataCell("Build bipartite graph, compute cross-artist reputations, correlate roles with success", 3200, LIGHTGREY),
            dataCell("4 PNG charts + graph_metrics.csv", 3160, LIGHTGREY),
          ]}),
        ]
      }),

      pageBreak(),

      // ════════════════════════════════════════════
      // 8. NEXT STEPS
      // ════════════════════════════════════════════
      h1("8. Next Steps"),
      divider(),

      p("The following work remains to complete the analysis:"),

      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 60, after: 40 },
        children: [new TextRun({ text: "Complete contributor-centric data collection (contributor_collector.py) — currently paused due to Genius API daily limit reset", size: 22, font: "Arial", color: DARKGREY })]
      }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 60, after: 40 },
        children: [new TextRun({ text: "Merge all three datasets (singles + contributor) and re-run the graph analysis on the combined ~5,000 song dataset", size: 22, font: "Arial", color: DARKGREY })]
      }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 60, after: 40 },
        children: [new TextRun({ text: "Interpret final correlation results and identify the top contributors per role across the full dataset", size: 22, font: "Arial", color: DARKGREY })]
      }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 60, after: 40 },
        children: [new TextRun({ text: "Consider controlling for genre (hip-hop vs pop vs rock) to check if the role rankings differ by genre", size: 22, font: "Arial", color: DARKGREY })]
      }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 }, spacing: { before: 60, after: 40 },
        children: [new TextRun({ text: "Explore temporal analysis: does the importance of certain roles shift over time (e.g. producers becoming more dominant post-2010)?", size: 22, font: "Arial", color: DARKGREY })]
      }),

      new Paragraph({ spacing: { before: 240 }, children: [new TextRun("")] }),
      divider(),
      new Paragraph({ spacing: { before: 120 }, children: [new TextRun("")] }),

      new Paragraph({
        alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "End of Report", size: 20, font: "Arial", color: "888888", italics: true })]
      }),

    ]
  }]
});

Packer.toBuffer(doc).then(buffer => {
  fs.writeFileSync("C:\\1KOYARA\\ВШЭ\\SNA 2.0\\Music_Network_Analysis_Report.docx", buffer);
  console.log("Done: Music_Network_Analysis_Report.docx");
});
