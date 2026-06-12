/* Mapping the Power Dynamics of the Music Industry — SNA deck (8 slides, ~10 min)
   Academic register. Dark canvas matched to the generated figures (#0D1117).
   Narrative: structure (who holds the network) vs prediction (what drives a hit). */
const pptxgen = require("pptxgenjs");
const path = require("path");

const DIR = __dirname;
const p = f => path.join(DIR, f);

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";            // 13.33 x 7.5 in
const W = 13.33, H = 7.5;
pres.author = "SNA Project";
pres.title = "Mapping the Power Dynamics of the Music Industry";

// ── palette ────────────────────────────────────────────────────────────
const BG = "0D1117", PANEL = "161B22", PANEL2 = "1C2540", BORDER = "2B3340";
const WHITE = "FFFFFF", TXT = "E6EDF3", MUT = "8B98B0", FAINT = "5C6B82";
const PROD = "E84C4C", SONG = "E8A04C", PERF = "4C9BE8", MIX = "4CE8D8",
      MAST = "E8E84C", COMP = "D4A8F0", REC = "4CE87A";
const HF = "Georgia", BF = "Calibri";

// ── helpers ────────────────────────────────────────────────────────────
const shadow = () => ({ type: "outer", color: "000000", blur: 9, offset: 3, angle: 90, opacity: 0.35 });

function base(pillar, idx) {
  const s = pres.addSlide();
  s.background = { color: BG };
  if (pillar) {
    s.addText(pillar, { x: 0.6, y: 0.42, w: 9, h: 0.3, fontFace: BF, fontSize: 11,
      color: FAINT, bold: true, charSpacing: 3, align: "left" });
  }
  s.addText("Mapping Power Dynamics in the Music Industry  ·  Social Network Analysis",
    { x: 0.6, y: H - 0.42, w: 9, h: 0.3, fontFace: BF, fontSize: 9, color: FAINT, align: "left" });
  if (idx) s.addText(String(idx), { x: W - 1.1, y: H - 0.42, w: 0.5, h: 0.3,
    fontFace: BF, fontSize: 9, color: FAINT, align: "right" });
  return s;
}

function title(s, t, y = 0.85) {
  s.addText(t, { x: 0.6, y, w: 12.1, h: 0.9, fontFace: HF, fontSize: 31,
    color: WHITE, bold: true, align: "left", valign: "middle" });
}

function card(s, x, y, w, h, fill = PANEL, accent) {
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill },
    line: { color: BORDER, width: 1 }, shadow: shadow() });
  if (accent) s.addShape(pres.shapes.RECTANGLE, { x, y, w: 0.07, h, fill: { color: accent } });
}

function bullets(s, items, x, y, w, h, fontSize = 16, color = TXT) {
  s.addText(items.map((it) => ({
    text: typeof it === "string" ? it : it.text,
    options: { bullet: { code: "2022", indent: 18 }, breakLine: true,
      color: (it.color) || color, bold: !!it.bold, fontSize: it.fontSize || fontSize,
      paraSpaceAfter: 10, fontFace: BF }
  })), { x, y, w, h, valign: "top", align: "left" });
}

const dot = (s, x, y, d, c) => s.addShape(pres.shapes.OVAL,
  { x: x - d/2, y: y - d/2, w: d, h: d, fill: { color: c }, line: { color: WHITE, width: 0.75 } });
const sq = (s, x, y, d, c) => s.addShape(pres.shapes.RECTANGLE,
  { x: x - d/2, y: y - d/2, w: d, h: d, fill: { color: c }, line: { color: WHITE, width: 0.75 } });
const link = (s, x1, y1, x2, y2, c = FAINT, wd = 1) => s.addShape(pres.shapes.LINE,
  { x: Math.min(x1,x2), y: Math.min(y1,y2), w: Math.abs(x2-x1), h: Math.abs(y2-y1),
    line: { color: c, width: wd, beginArrowType: "none", endArrowType: "none" },
    flipH: (x2 < x1), flipV: (y2 < y1) });

// =======================================================================
// SLIDE 1 — Title
// =======================================================================
{
  const s = pres.addSlide();
  s.background = { color: BG };
  s.addImage({ path: p("singles_credits_network_viz.png"), x: 4.0, y: -0.85, w: 9.33, h: 8.7,
    sizing: { type: "cover", w: 9.33, h: 8.7 }, transparency: 64 });
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 7.6, h: H, fill: { color: BG, transparency: 18 }, line: { type: "none" } });
  s.addText("SOCIAL NETWORK ANALYSIS", { x: 0.7, y: 2.05, w: 8, h: 0.4, fontFace: BF,
    fontSize: 13, color: PERF, bold: true, charSpacing: 4 });
  s.addText("Mapping the Power Dynamics\nof the Music Industry",
    { x: 0.66, y: 2.55, w: 9.2, h: 1.9, fontFace: HF, fontSize: 40, color: WHITE, bold: true, lineSpacingMultiple: 1.0 });
  s.addText("Who holds the collaboration network together — and what actually predicts a hit. A study of producers, songwriters, engineers and artists across nearly six thousand songs.",
    { x: 0.7, y: 4.55, w: 7.3, h: 1.0, fontFace: BF, fontSize: 15, color: TXT, italic: true });
  s.addText([
    { text: "5,832", options: { color: WHITE, bold: true, fontSize: 16 } },
    { text: " songs      ", options: { color: MUT, fontSize: 14 } },
    { text: "8,026", options: { color: WHITE, bold: true, fontSize: 16 } },
    { text: " contributors      ", options: { color: MUT, fontSize: 14 } },
    { text: "30,055", options: { color: WHITE, bold: true, fontSize: 16 } },
    { text: " credited connections", options: { color: MUT, fontSize: 14 } },
  ], { x: 0.7, y: 5.75, w: 11, h: 0.5, fontFace: BF, align: "left" });
  s.addText("Last.fm × Genius  ·  Python / NetworkX / SciPy  ·  2026",
    { x: 0.7, y: H - 0.5, w: 8, h: 0.3, fontFace: BF, fontSize: 10, color: FAINT });
  s.addNotes(
    "Good afternoon. This is a social network analysis of the contemporary music industry." +
    "Instead of studying songs or artists one at a time, I model the whole industry as a network of collaboration: " +
    "every person credited on a track is a node, and every shared credit is a connection. " +
    "The data covers 5,832 songs by 189 artists, just over eight thousand distinct contributors, and about thirty thousand connections. " +
    "I ask two separate questions, and it is worth keeping them apart from the start. " +
    "The first is STRUCTURAL — who sits at the centre of this network and who holds it together. " +
    "The second is PREDICTIVE — does the credit list actually explain why one song outperforms another. " +
    "As we'll see, the two questions have very different answers, and the gap between them is the real story of the talk.");
}

// =======================================================================
// SLIDE 2 — Data gathering
// =======================================================================
{
  const s = base("THE DATA", 2);
  title(s, "Where the data comes from");

  // left column — two source cards
  card(s, 0.6, 1.95, 5.95, 1.92, PANEL, PERF);
  s.addText("Last.fm — the success metric", { x: 0.85, y: 2.07, w: 5.5, h: 0.35, fontFace: HF, fontSize: 16, color: WHITE, bold: true });
  bullets(s, [
    { text: "Each of 189 artists → top tracks ranked by playcount (total times a track has been played; 18 to 176 M here).", fontSize: 12.5 },
    { text: "30 tracks / artist, stratified — hits, mid-tier, deep cuts — so the data has real variance, not only winners.", fontSize: 12.5 },
  ], 0.85, 2.48, 5.5, 1.3, 12.5);

  card(s, 0.6, 4.02, 5.95, 1.92, PANEL, SONG);
  s.addText("Genius — the credits", { x: 0.85, y: 4.14, w: 5.5, h: 0.35, fontFace: HF, fontSize: 16, color: WHITE, bold: true });
  bullets(s, [
    { text: "Each song searched on Genius → its full credit list (the custom_performances field).", fontSize: 12.5 },
    { text: "Everyone mapped to 7 standard roles → one CSV row per song: playcount + all credits. 5,832 songs.", fontSize: 12.5 },
  ], 0.85, 4.55, 5.5, 1.3, 12.5);

  s.addText("Collector: auto-retry on rate limits  ·  resumable  ·  polite pacing between artists",
    { x: 0.6, y: 6.1, w: 5.95, h: 0.35, fontFace: "Consolas", fontSize: 10.5, color: FAINT, italic: true });

  // right column — the seven roles
  card(s, 6.75, 1.95, 6.0, 4.7, PANEL, PERF);
  s.addText("Seven credited roles", { x: 7.0, y: 2.08, w: 5.5, h: 0.35, fontFace: HF, fontSize: 16, color: WHITE, bold: true });
  const roles = [
    [PROD, "Producer", "shapes the beat and overall sound of the record"],
    [SONG, "Songwriter / Lyricist", "writes the words and the topline melody"],
    [COMP, "Composer", "writes and arranges the underlying music"],
    [PERF, "Artist / Performer", "the credited lead and featured vocalists"],
    [REC,  "Recording Engineer", "captures the performance in the studio"],
    [MIX,  "Mixing Engineer", "balances all the parts into one mix"],
    [MAST, "Mastering Engineer", "the final polish and loudness for release"],
  ];
  let ry = 2.6;
  roles.forEach(r => {
    s.addShape(pres.shapes.RECTANGLE, { x: 7.05, y: ry + 0.05, w: 0.22, h: 0.22, fill: { color: r[0] }, line: { type: "none" } });
    s.addText([
      { text: r[1], options: { color: WHITE, bold: true, fontSize: 13.5 } },
      { text: "  — " + r[2], options: { color: MUT, fontSize: 12 } },
    ], { x: 7.42, y: ry - 0.05, w: 5.2, h: 0.42, fontFace: BF, valign: "middle", align: "left" });
    ry += 0.565;
  });

  s.addNotes(
    "Before any analysis, here is the raw material and where it comes from — two sources. " +
    "Last.fm gives me the SUCCESS measure. For 189 seed artists I pull their top tracks ranked by PLAYCOUNT — " +
    "the total number of times a track has been played on the platform. That is my outcome variable, and it ranges from a few dozen plays to about 176 million. " +
    "One deliberate choice: rather than only each artist's biggest hits, I take a spread of thirty tracks each — hits, mid-tier songs, and deep cuts — " +
    "so the data contains real variation in success and not just winners. " +
    "Genius gives me the CREDITS. I look up each song and read its full credit list — Genius exposes this in a field called custom-performances — " +
    "and map everyone onto seven standard roles. Briefly: the PRODUCER shapes the beat and overall sound; the SONGWRITER writes the words and topline melody; " +
    "the COMPOSER writes and arranges the underlying music; the ARTIST and featured performers do the singing; and there are three engineers — " +
    "the RECORDING engineer captures the take, the MIXING engineer balances all the parts into one mix, and the MASTERING engineer does the final polish for release. " +
    "Each song becomes a single row: its playcount plus everyone who touched it — about 5,800 songs in total. " +
    "The collector is built to be reliable: it retries on rate limits, it can resume after an interruption, and it paces itself between artists. " +
    "With that data in hand, I ask three things: how the network is SHAPED, who BRIDGES it, and whether the credit actually PREDICTS success.");
}

// =======================================================================
// SLIDE 3 — Method: building the network + measuring it
// =======================================================================
{
  const s = base("METHOD", 3);
  title(s, "From credits to a network — and to a test");

  // left card: building the network
  card(s, 0.6, 1.9, 6.05, 4.55, PANEL, PERF);
  s.addText("Building the network", { x: 0.85, y: 2.05, w: 5.5, h: 0.35, fontFace: HF, fontSize: 18, color: WHITE, bold: true });
  // bipartite schematic
  const px = 1.4, sx = 2.95;
  const people = [[px,3.15,PROD],[px,3.85,SONG],[px,4.55,PERF],[px,5.25,MAST]];
  const songs  = [[sx,3.5,"23314F"],[sx,4.35,"23314F"],[sx,5.15,"23314F"]];
  const edges  = [[0,0],[0,1],[1,0],[1,2],[2,1],[3,1],[3,2]];
  edges.forEach(([a,b]) => link(s, people[a][0], people[a][1], songs[b][0], songs[b][1], "3A4760", 1.1));
  people.forEach(pt => dot(s, pt[0], pt[1], 0.34, pt[2]));
  songs.forEach(pt => sq(s, pt[0], pt[1], 0.38, pt[2]));
  s.addText("people\n(7 roles)", { x: px-0.65, y: 2.5, w: 1.3, h: 0.55, fontFace: BF, fontSize: 10, color: MUT, align: "center" });
  s.addText("songs\n(playcount)", { x: sx-0.65, y: 2.5, w: 1.3, h: 0.55, fontFace: BF, fontSize: 10, color: MUT, align: "center" });
  bullets(s, [
    { text: "Bipartite graph: an edge = a credited contribution.", fontSize: 12.5 },
    { text: "Projected to person-to-person ties (weight = songs shared).", fontSize: 12.5 },
    { text: "Each song node carries its playcount, so success is built into the graph.", fontSize: 12.5 },
  ], 3.75, 2.95, 2.85, 3.0, 12.5);
  s.addText("13,858 nodes  ·  30,055 edges  ·  built in NetworkX",
    { x: 0.85, y: 5.95, w: 5.6, h: 0.35, fontFace: "Consolas", fontSize: 11, color: FAINT, italic: true });

  // right card: measuring it
  card(s, 6.85, 1.9, 5.85, 4.55, PANEL, SONG);
  s.addText("Measuring it", { x: 7.1, y: 2.05, w: 5.4, h: 0.35, fontFace: HF, fontSize: 18, color: WHITE, bold: true });
  const measures = [
    ["Degree centrality", "raw connectivity — finds the hubs", PERF],
    ["Betweenness centrality", "brokerage — who lies on the paths between others (k = 300 pivots)", MAST],
    ["Correlation", "does a role's track record move with playcount? (one role at a time)", MIX],
    ["Multiple regression", "which role matters once ALL roles compete at once", PROD],
    ["Mann–Whitney U test", "do songs with a notable name stream more? (notable defined independently)", SONG],
  ];
  let my = 2.5;
  measures.forEach(m => {
    s.addShape(pres.shapes.RECTANGLE, { x: 7.1, y: my + 0.04, w: 0.07, h: 0.62, fill: { color: m[2] } });
    s.addText(m[0], { x: 7.32, y: my, w: 5.2, h: 0.32, fontFace: BF, fontSize: 14, color: WHITE, bold: true });
    s.addText(m[1], { x: 7.32, y: my + 0.32, w: 5.15, h: 0.42, fontFace: BF, fontSize: 11.5, color: MUT, valign: "top" });
    my += 0.78;
  });
  s.addNotes(
    "Now that you've seen the raw data, this is what I do with it — two methodological points. " +
    "First, how the network is built. I use a BIPARTITE graph — two kinds of node that only connect across types: " +
    "people on one side, songs on the other, and an edge wherever a person is credited on a track. " +
    "Each song node also carries its playcount, so the outcome is baked into the structure. " +
    "To study people specifically, I PROJECT the graph: two contributors who share a song become linked, weighted by how many songs they share. " +
    "Second, how I measure. DEGREE centrality is just how many songs you touch — it finds hubs. " +
    "BETWEENNESS centrality is brokerage — how often you sit on the shortest path between two others; that is who holds separate regions together. " +
    "Then the statistical layer, and the distinction here is the heart of the analysis. " +
    "A simple CORRELATION tests one role on its own. A MULTIPLE REGRESSION puts every role in at once and asks which still matters when they all compete — " +
    "that is what isolates a role from the fact that hits attract good people everywhere. " +
    "And the Mann–Whitney test compares songs with and without a notable name, where 'notable' was defined from a separate dataset before any playcount was looked at, " +
    "so the test can't be accused of circular reasoning.");
}

// =======================================================================
// SLIDE 4 — Macro structure
// =======================================================================
{
  const s = pres.addSlide();
  s.background = { color: BG };
  s.addText("RESULTS · STRUCTURE", { x: 0.6, y: 0.42, w: 9, h: 0.3, fontFace: BF, fontSize: 11, color: FAINT, bold: true, charSpacing: 3 });
  s.addText("One connected, scale-free network", { x: 0.6, y: 0.78, w: 12, h: 0.7, fontFace: HF, fontSize: 31, color: WHITE, bold: true });
  s.addImage({ path: p("singles_credits_network_viz.png"), x: 5.0, y: 1.45, w: 7.9, h: 6.0,
    sizing: { type: "contain", w: 7.9, h: 6.0 } });
  const stats = [
    ["100%", "of nodes in a single connected component", REC],
    ["0.00064", "graph density — sparse, yet fully linked", PERF],
    ["275 vs 1", "top contributor's songs vs the median", MAST],
    ["58%", "of contributors appear on one song only", PROD],
  ];
  let y = 1.75;
  stats.forEach(st => {
    card(s, 0.6, y, 4.2, 1.18, PANEL, st[2]);
    s.addText(st[0], { x: 0.85, y: y + 0.16, w: 3.8, h: 0.55, fontFace: HF, fontSize: 26, color: st[2], bold: true });
    s.addText(st[1], { x: 0.85, y: y + 0.72, w: 3.8, h: 0.4, fontFace: BF, fontSize: 11.5, color: MUT, valign: "top" });
    y += 1.32;
  });
  s.addText("Collaboration network — top 120 contributors by connectivity (full graph: 8,026 people)",
    { x: 5.0, y: 7.12, w: 7.9, h: 0.3, fontFace: BF, fontSize: 10, color: FAINT, align: "center", italic: true });
  s.addNotes(
    "This is the macro view of the whole dataset, and it answers the structure question. " +
    "The first result is connectivity: despite spanning many genres and several decades, the network is a SINGLE connected component — " +
    "one hundred percent of nodes. There are no islands; any contributor can be reached from any other through shared collaborators. " +
    "The second result is the shape. The network is extremely sparse — a density of about six in ten thousand — yet it stays fully linked, " +
    "which can only happen if a small number of heavily connected nodes hold everything together. " +
    "The numbers make that concrete: the top contributor sits on 275 songs while the median sits on one, " +
    "and fifty-eight percent of all contributors appear on a single track. " +
    "That heavy-tailed pattern is what network science calls SCALE-FREE — a few enormous hubs and a very long tail of one-time names. " +
    "How to read the picture: each dot is a contributor, dot SIZE is brokerage, colour is their main role, and a line means they shared a song. " +
    "The dense middle is the structural core that keeps the field connected.");
}

// =======================================================================
// SLIDE 5 — Brokers are infrastructure
// =======================================================================
{
  const s = base("RESULTS · BROKERAGE", 5);
  title(s, "The biggest brokers are studios, not stars");
  const names = ["Sterling Sound","Bernie Grundman","Larrabee Sound","Kanye West","MixStar Studios",
                 "Max Martin","Lil Wayne","Nicki Minaj","Drake","Beyoncé"];
  const vals  = [0.1399,0.0802,0.0746,0.0335,0.0324,0.0287,0.0275,0.0248,0.0239,0.0235];
  const cols  = [MAST,MAST,MIX,PROD,MIX,PROD,PERF,PERF,PERF,PERF];
  s.addChart(pres.charts.BAR, [{ name: "Betweenness", labels: names, values: vals }], {
    x: 0.55, y: 1.85, w: 7.7, h: 5.0, barDir: "bar",
    chartColors: cols, chartColorsOpacity: 100,
    showTitle: false, showLegend: false, showValue: false,
    barGapWidthPct: 45,
    catAxisLabelColor: TXT, catAxisLabelFontFace: BF, catAxisLabelFontSize: 12,
    valAxisLabelColor: MUT, valAxisLabelFontSize: 10, valAxisLabelFontFace: BF,
    valGridLine: { color: "232A33", size: 0.5 }, catGridLine: { style: "none" },
    valAxisMinVal: 0, valAxisMaxVal: 0.15,
    chartArea: { fill: { color: BG } }, plotArea: { fill: { color: BG } },
  });
  card(s, 8.55, 1.95, 4.2, 4.55, PANEL, MAST);
  s.addText("Ranked by betweenness centrality", { x: 8.8, y: 2.15, w: 3.8, h: 0.5, fontFace: BF, fontSize: 12, color: MUT, italic: true });
  s.addText([
    { text: "The three highest-brokerage nodes are mixing and mastering facilities, not artists.", options: { color: TXT, breakLine: true, fontSize: 14, paraSpaceAfter: 10 } },
    { text: "Sterling Sound", options: { color: MAST, bold: true, fontSize: 15, breakLine: true } },
    { text: "appears on 275 songs and records the highest brokerage in the network — about twice the next node.", options: { color: MUT, fontSize: 13, breakLine: true, paraSpaceAfter: 10 } },
    { text: "Stars (Kanye, Max Martin, Drake, Beyoncé) are central, but sit below the finishing studios every genre routes through.", options: { color: MUT, fontSize: 13 } },
  ], { x: 8.8, y: 2.6, w: 3.75, h: 3.8, fontFace: BF, valign: "top", align: "left" });
  s.addText([
    { text: "■ ", options: { color: MAST } }, { text: "mastering   ", options: { color: MUT, fontSize: 10 } },
    { text: "■ ", options: { color: MIX } }, { text: "mixing   ", options: { color: MUT, fontSize: 10 } },
    { text: "■ ", options: { color: PROD } }, { text: "producer   ", options: { color: MUT, fontSize: 10 } },
    { text: "■ ", options: { color: PERF } }, { text: "performer", options: { color: MUT, fontSize: 10 } },
  ], { x: 0.6, y: 6.85, w: 8, h: 0.3, fontFace: BF, fontSize: 10, align: "left" });
  s.addNotes(
    "This answers the brokerage question, and it is the most striking STRUCTURAL result. " +
    "Betweenness centrality measures how often a node lies on the shortest path between two others — in plain terms, who you have to go through. " +
    "When every contributor is ranked this way, the three highest are not artists and not even famous producers. They are mixing and mastering STUDIOS. " +
    "Sterling Sound has the highest betweenness in the entire network — it appears on 275 songs, with a brokerage score roughly double the next node, Bernie Grundman Mastering. " +
    "The reason is intuitive once you see it: almost every record, regardless of genre or label, passes through a small number of finishing studios at the end of the chain, " +
    "so those studios become the connective tissue between scenes that otherwise share no personnel. " +
    "The familiar names do appear — Kanye West, Max Martin, Drake, Beyoncé are colour-coded as producers and performers — and they are genuine hubs, " +
    "but they rank BELOW the infrastructure the whole industry routes through. " +
    "So structural power sits largely with people, and places, the audience never hears about. Hold onto that — because the next two slides ask whether that structural power " +
    "actually translates into making a song successful.");
}

// =======================================================================
// SLIDE 6 — Notable-collaborator effect (Track B)
// =======================================================================
{
  const s = base("RESULTS · EFFECT OF CREDIT", 6);
  title(s, "A notable name tracks with far more plays");
  s.addText("Median Last.fm playcount, songs with vs. without a notable contributor in each role (millions).",
    { x: 0.6, y: 1.72, w: 12, h: 0.4, fontFace: BF, fontSize: 14, color: MUT, italic: true });
  const labels = ["Producer", "Songwriter", "Mixing Engineer"];
  s.addChart(pres.charts.BAR, [
    { name: "No notable", labels, values: [0.335, 0.358, 0.464] },
    { name: "Notable",    labels, values: [0.861, 1.044, 1.443] },
  ], {
    x: 0.55, y: 2.3, w: 7.8, h: 4.45, barDir: "col", barGrouping: "clustered",
    chartColors: [FAINT, PROD], chartColorsOpacity: 100, barGapWidthPct: 55,
    showTitle: false, showLegend: true, legendPos: "t", legendColor: TXT, legendFontFace: BF, legendFontSize: 12,
    showValue: true, dataLabelPosition: "outEnd", dataLabelColor: TXT, dataLabelFontFace: BF, dataLabelFontSize: 11,
    dataLabelFormatCode: '0.00"M"',
    catAxisLabelColor: TXT, catAxisLabelFontFace: BF, catAxisLabelFontSize: 13,
    valAxisLabelColor: MUT, valAxisLabelFontSize: 10, valAxisHidden: false, valAxisMaxVal: 1.6, valAxisMinVal: 0,
    valGridLine: { color: "232A33", size: 0.5 }, catGridLine: { style: "none" },
    chartArea: { fill: { color: BG } }, plotArea: { fill: { color: BG } },
  });
  const lifts = [["Producer","+157%","r = 0.17",PROD],["Songwriter","+192%","r = 0.20",SONG],["Mixing","+211%","r = 0.25",MIX]];
  let y = 2.35;
  lifts.forEach(l => {
    card(s, 8.6, y, 4.15, 1.18, PANEL, l[3]);
    s.addText(l[1], { x: 8.85, y: y + 0.13, w: 1.9, h: 0.6, fontFace: HF, fontSize: 26, color: l[3], bold: true });
    s.addText("median lift", { x: 8.85, y: y + 0.72, w: 1.9, h: 0.35, fontFace: BF, fontSize: 11, color: MUT });
    s.addText([{ text: l[0], options: { color: TXT, bold: true, fontSize: 13, breakLine: true } },
               { text: l[2], options: { color: MUT, fontSize: 12 } }],
      { x: 10.55, y: y + 0.2, w: 2.0, h: 0.8, fontFace: BF, valign: "middle", align: "left" });
    y += 1.32;
  });
  s.addText("Mann–Whitney U, one-sided;  all p < 0.001   ·   but this is association, not proof",
    { x: 8.6, y: 6.3, w: 4.15, h: 0.6, fontFace: BF, fontSize: 11.5, color: FAINT, italic: true });
  s.addNotes(
    "Now the effect-of-credit question, first with the simplest fair test. " +
    "To avoid circular reasoning, the list of 'notable' contributors was defined from a SEPARATE dataset — built by collecting prolific people's careers across many artists — " +
    "before any of these songs' playcounts were examined. I then split the songs into those that do and don't include such a person in a given role, " +
    "and compared the playcount distributions with a one-sided Mann–Whitney U test, which works on ranks and doesn't assume a normal distribution. " +
    "The gaps are large and significant in every role at p below 0.001. A notable producer goes with a median playcount about 157 percent higher; " +
    "a notable songwriter about 192 percent; a notable mixing engineer about 211 percent. The effect sizes, the r values on the cards, are small-to-moderate. " +
    "Read the chart simply: grey is songs without a notable name in that role, colour is songs with one, and the colour bar is always two to three times taller. " +
    "But I want to be honest about what this does and does not show. It is an ASSOCIATION. " +
    "It cannot yet separate 'the notable person helped the song' from 'big songs simply attract notable people', " +
    "and it tests each role on its own, ignoring that the same hit usually has notable people in several seats at once. " +
    "The next slide fixes both problems — and the picture changes.");
}

// =======================================================================
// SLIDE 7 — Regression + the honest caveat (CENTREPIECE)
// =======================================================================
{
  const s = base("RESULTS · WHAT ACTUALLY DRIVES SUCCESS", 7);
  title(s, "Control for everything, and the credit list barely matters");
  // native horizontal coefficient chart
  const rLabels = ["Artist / Performer","Songwriter","Producer","Mixing Eng.","Recording Eng.","Mastering Eng."];
  const rVals   = [0.114, 0.080, 0.043, 0.001, -0.005, -0.045];
  const rCols   = [PERF, SONG, PROD, MIX, REC, MAST];
  s.addChart(pres.charts.BAR, [{ name: "Standardized coefficient", labels: rLabels, values: rVals }], {
    x: 0.55, y: 1.95, w: 7.3, h: 4.5, barDir: "bar",
    chartColors: rCols, chartColorsOpacity: 100,
    showTitle: false, showLegend: false, showValue: true,
    dataLabelPosition: "outEnd", dataLabelColor: TXT, dataLabelFontFace: BF, dataLabelFontSize: 11,
    dataLabelFormatCode: "0.000",
    barGapWidthPct: 45,
    catAxisLabelColor: TXT, catAxisLabelFontFace: BF, catAxisLabelFontSize: 12,
    catAxisLabelPos: "low",
    valAxisLabelColor: MUT, valAxisLabelFontSize: 10, valAxisLabelFontFace: BF,
    valGridLine: { color: "232A33", size: 0.5 }, catGridLine: { style: "none" },
    valAxisMinVal: -0.08, valAxisMaxVal: 0.16,
    chartArea: { fill: { color: BG } }, plotArea: { fill: { color: BG } },
  });
  s.addText("Effect on (log) playcount with every other role held constant  ·  standardized  ·  n = 5,832",
    { x: 0.55, y: 6.5, w: 7.3, h: 0.35, fontFace: BF, fontSize: 10.5, color: FAINT, italic: true, align: "center" });

  // the headline caveat
  card(s, 8.1, 1.95, 4.65, 2.0, PANEL2, PROD);
  s.addText("3.8%", { x: 8.35, y: 2.05, w: 4.2, h: 0.95, fontFace: HF, fontSize: 52, color: PROD, bold: true });
  s.addText([
    { text: "All six roles combined explain just ", options: { color: TXT } },
    { text: "3.8%", options: { color: PROD, bold: true } },
    { text: " of why one song outperforms another. The other ~96% sits outside the studio credits entirely.", options: { color: TXT } },
  ], { x: 8.35, y: 2.95, w: 4.25, h: 0.95, fontFace: BF, fontSize: 12.5, valign: "top" });

  card(s, 8.1, 4.1, 4.65, 2.4, PANEL, PERF);
  s.addText("What survives the controls", { x: 8.35, y: 4.22, w: 4.2, h: 0.35, fontFace: BF, fontSize: 12, color: MUT, bold: true, charSpacing: 1 });
  s.addText([
    { text: "Artist / Performer", options: { color: PERF, bold: true, fontSize: 14 } },
    { text: "  is the strongest of a weak field (β 0.11).", options: { color: TXT, fontSize: 13, breakLine: true, paraSpaceAfter: 7 } },
    { text: "Songwriter and producer follow, smaller but real.", options: { color: TXT, fontSize: 13, breakLine: true, paraSpaceAfter: 7 } },
    { text: "The mixing-engineer ", options: { color: MUT, fontSize: 13 } },
    { text: "“edge”", options: { color: MIX, fontSize: 13 } },
    { text: " from the last slide collapses to zero once the other roles compete — it was a small-sample artefact.", options: { color: MUT, fontSize: 13 } },
  ], { x: 8.35, y: 4.58, w: 4.25, h: 1.85, fontFace: BF, valign: "top", align: "left" });
  s.addNotes(
    "This is the centrepiece, and it is where the careful method pays off. A MULTIPLE REGRESSION puts every role into one model at the same time. " +
    "Each bar is the effect of that role on playcount AFTER subtracting what every other role already explains — the standardized coefficient. " +
    "A positive bar means an independent push upward; a bar near zero means that role adds nothing once the others are accounted for. " +
    "Two things happen. First, the ranking flips. The artist's own track record becomes the strongest predictor, then the songwriter, then a small producer effect — " +
    "and the mixing engineer, which looked like the winner on the previous two slides, collapses to essentially zero. " +
    "That earlier 'win' was a SELECTION artefact: only about a thousand songs had engineer data and only a hundred-odd had a notable engineer, " +
    "and those happened to be big, well-documented records. Once all roles compete on the full 5,832 songs, the engineer effect disappears. " +
    "Importantly, the diagnostics are clean — the variance-inflation factors are all near one — so this is not a case of the model being confused by overlap. The ranking is trustworthy. " +
    "But the SECOND, bigger result is the number on the right. The R-squared is 0.038. " +
    "The entire credit list — producer, songwriter, performer, all three engineers — explains under four percent of why one song outperforms another. " +
    "Roughly ninety-six percent lives somewhere else entirely: marketing budgets, an artist's existing fan base, playlist placement, virality, timing, luck. " +
    "That is the honest headline of the whole project, and I think it is more interesting than a tidy winner would have been.");
}

// =======================================================================
// SLIDE 8 — Where this goes next (future research)
// =======================================================================
{
  const s = base("WHERE THIS GOES NEXT", 8);
  title(s, "Further research & upgrades");
  s.addText([
    { text: "I can explain who holds the network together — but only about ", options: { color: TXT } },
    { text: "4% of what makes a hit", options: { color: PROD, bold: true } },
    { text: ". Four ways to close that gap:", options: { color: TXT } },
  ], { x: 0.6, y: 1.66, w: 12.1, h: 0.45, fontFace: BF, fontSize: 15, italic: true, valign: "middle" });

  const cards = [
    ["01", "Collect more data", "A wider artist pool, more songs and deeper credits — especially more engineer coverage, which was thin here.", REC],
    ["02", "Compare genres", "Build one network per genre and compare: do hip-hop, pop and country have different brokers and power structures?", PERF],
    ["03", "Track power over time", "Rebuild the ranking decade by decade — does the structural elite stay the same, or does it turn over?", MAST],
    ["04", "Add more parameters", "Features beyond the credit list — label, release timing, playlist reach, audio features — to chase the missing 96%.", PROD],
  ];
  const x0 = 0.6, y0 = 2.25, gw = 6.05, gh = 2.0, gx = 0.55, gy = 0.3;
  cards.forEach((c, i) => {
    const cx = x0 + (i % 2) * (gw + gx), cy = y0 + Math.floor(i / 2) * (gh + gy);
    card(s, cx, cy, gw, gh, PANEL, c[3]);
    s.addText(c[0], { x: cx + 0.25, y: cy + 0.22, w: 1.2, h: 0.7, fontFace: HF, fontSize: 30, color: c[3], bold: true });
    s.addText(c[1], { x: cx + 1.45, y: cy + 0.26, w: gw - 1.7, h: 0.45, fontFace: HF, fontSize: 19, color: WHITE, bold: true });
    s.addText(c[2], { x: cx + 1.45, y: cy + 0.78, w: gw - 1.7, h: 1.05, fontFace: BF, fontSize: 13, color: MUT, valign: "top" });
  });
  s.addNotes(
    "That's the core of what I found — so I'll close on where it goes next. " +
    "The one-line summary first: the studio explains the network, but it barely explains the hit — " +
    "the credit list accounts for only about four percent of why a song succeeds, so the obvious next step is to chase the other ninety-six percent. Four directions. " +
    "First, MORE DATA — a wider set of artists, more songs, and deeper credits, especially for engineers, where coverage here was thin. " +
    "Second, COMPARE GENRES — instead of one network, build one per genre and see whether hip-hop, pop and country have different brokers and power structures. " +
    "Third, POWER OVER TIME — rebuild the centrality ranking decade by decade and ask whether the structural elite is stable or turns over. " +
    "And fourth, MORE PARAMETERS — bring in things outside the credit list, like the label, release timing, playlist placement, even audio features, " +
    "which is where most of that missing ninety-six percent probably lives. " +
    "Each of those sharpens either the structural picture or the predictive one. Thank you — I'm happy to take questions.");
}

pres.writeFile({ fileName: "Mapping_Power_Dynamics_SNA.pptx" }).then(f => console.log("WROTE", f));
