/* Your 2026, Unwrapped. Everything runs in the browser. Nothing is stored, sent or tracked. */
(function () {
  "use strict";
  var L = window.DDD_LINES;
  var HANDLE = "@the.daily.demotivation";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var intro = $("#intro"), story = $("#story"), form = $("#quiz"), cardsEl = $("#cards"), bars = $("#bars");
  var state = { cards: [], i: 0, answers: null, name: "" };

  // ---- deterministic "invented" numbers: same answers -> same stats ----
  function hash(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function rng(seed) { var a = seed >>> 0; return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function pick(r, arr) { return arr[Math.floor(r() * arr.length)]; }
  function ri(r, a, b) { return a + Math.floor(r() * (b - a + 1)); }
  function clean(s) { return String(s || "").replace(/<[^>]*>/g, "").replace(/[<>]/g, "").replace(/\s+/g, " ").trim().slice(0, 18); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function cap(s) { s = String(s); return s.charAt(0).toUpperCase() + s.slice(1); }
  function fill(t, m) { return t.replace(/\{(\w+)\}/g, function (_, k) { return m[k] != null ? m[k] : ""; }); }

  var JOB = { office: "Office", home: "Work from home", study: "Studying", freelance: "Freelance", care: "Looking after people" };
  var RES = { fit: "Get fit", save: "Save money", read: "Read more", organised: "Be more organised", none: "No resolution" };

  function buildCards(a, name) {
    var seed = hash(JSON.stringify(a) + "|" + name.toLowerCase());
    var r = rng(seed);
    var who = name || "";
    var cards = [];

    // 1. title
    cards.push({ kind: "title", label: "A year in review", who: who,
      title: who ? who + ", your 2026," : "Your 2026,", em: "Unwrapped.",
      sub: pick(r, L.intro) });

    // 2. phone
    var phoneLine = pick(r, L.phone), pnum, pnote = "Pickups per day. Allegedly.";
    var pn = { hand: [180, 260], once: [90, 150], down: [60, 110], limit: [120, 190] }[a.phone];
    if (/\{t\}/.test(phoneLine)) { var tt = ri(r, 1, 3) + ":" + String(ri(r, 10, 59)) + " AM"; phoneLine = fill(phoneLine, { t: tt }); pnum = tt; pnote = "First unlock. Allegedly."; }
    else if (/\{n\}%/.test(phoneLine)) { var pc = ri(r, 24, 88); phoneLine = fill(phoneLine, { n: pc }); pnum = "+" + pc + "%"; pnote = "Screen time vs 2025. Allegedly."; }
    else if (/\{n\}/.test(phoneLine)) { var pk = ri(r, pn[0], pn[1]); phoneLine = fill(phoneLine, { n: pk, n2: ri(r, 10, 40) }); pnum = String(pk); if (/knowing/.test(phoneLine)) pnote = "Facts learned. Allegedly."; }
    else { phoneLine = fill(phoneLine, {}); pnum = String(ri(r, pn[0], pn[1])); }
    cards.push({ kind: "stat", label: "Phone habit", num: pnum, text: phoneLine, note: pnote });

    // 3. job / days
    var work = a.job === "office" || a.job === "home";
    var pool = work ? L.work : L.minutes.concat(L.work.filter(function (t) { return /circling back|sounds good|Tabs open|to-do list|Tasks planned/.test(t); }));
    var wl = pick(r, pool), wn, wtext;
    if (/Meetings attended/.test(wl)) { wn = ri(r, 140, 480); wtext = fill(wl, { n: wn, n2: ri(r, 1, 4) }); }
    else if (/Emails sent/.test(wl)) { wn = ri(r, 600, 2400); wtext = fill(wl, { n: wn.toLocaleString("en-IN"), n2: ri(r, 40, 160) }); wn = wn.toLocaleString("en-IN"); }
    else if (/worked from home/.test(wl)) { wn = ri(r, 90, 210); wtext = fill(wl, { n: wn }); }
    else if (/Tabs open/.test(wl)) { wn = ri(r, 23, 87); wtext = fill(wl, { n: wn }); }
    else if (/Days you felt/.test(wl)) { wn = 2; wtext = fill(wl, { n: wn }); }
    else if (/Minutes of 2026/.test(wl)) { wn = ri(r, 9, 38); wtext = fill(wl, { n: wn }); }
    else if (/Minutes spent/.test(wl)) { wn = ri(r, 35, 95); wtext = fill(wl, { n: wn }); }
    else if (/\{n\}/.test(wl)) { wn = ri(r, 60, 240); wtext = fill(wl, { n: wn }); }
    else { wn = "2024"; wtext = wl; }
    cards.push({ kind: "stat", label: work ? "Work" : JOB[a.job], num: String(wn), text: wtext, note: "Counted by nobody. Estimated anyway." });

    // 4. gym / resolution
    var gtext, gnum, gnote = "Gym maths. Allegedly.";
    if (a.res !== "none" && r() < 0.45) {
      var rl = pick(r, L.resolution); var d = ri(r, 3, 19);
      gtext = fill(rl, { d: d }); gnote = "Resolution: " + RES[a.res] + ".";
      gnum = /lasted until|kept your resolution/.test(rl) ? "Jan " + d : "TBD";
      if (/kept your resolution/.test(rl)) gnum = d + " days";
    } else {
      var gl = { member: L.gym.slice(0, 2), walk: [L.gym[2], L.gym[4]], meant: [L.gym[1], L.gym[3], L.resolution[3]], go: [L.gym[2], L.gym[4]] }[a.gym];
      var gt = pick(r, gl);
      if (/Gym visits/.test(gt)) { gnum = String(a.gym === "go" ? ri(r, 60, 140) : ri(r, 2, 9)); gtext = fill(gt, { n: gnum }); }
      else if (/steps/i.test(gt)) { gnum = ri(r, 2100, 6400).toLocaleString("en-IN"); gtext = fill(gt, { n: gnum }); }
      else if (/postponed/.test(gt)) { gnum = "TBD"; gtext = gt; }
      else { gnum = /running shoes/.test(gt) ? "0 km" : "March"; gtext = gt; }
    }
    cards.push({ kind: "stat", label: "Gym & resolutions", num: gnum, text: gtext, note: gnote });

    // 5. genre (+ social)
    var genre = pick(r, L.genre);
    var social = pick(r, L.catchup);
    var sn = ri(r, 31, 88);
    cards.push({ kind: "genre", label: "Your top genre", genre: cap(genre.replace(/^Top genre: /, "")),
      text: fill(social, { n: sn }), note: "Based on vibes, not data." });

    // 6. final
    var forecast = pick(r, L.forecast);
    cards.push({ kind: "final", label: "Your 2027 forecast", who: who, forecast: cap(forecast.replace(/^Your 2027 forecast: /, "")),
      disc: L.disclaimer[0] });
    // rows for the summary image
    state.rows = [
      [cards[1].text, ""],
      [cards[2].text, ""],
      [cards[3].text, ""],
      ["Top genre: " + cards[4].genre, "top genre"]
    ];
    return cards;
  }

  function cardHTML(c, idx) {
    if (c.kind === "title") return '<p class="label">' + esc(c.label) + '</p><h2>' + (c.who ? esc(c.who) + ",<br>" : "") + 'your 2026,<br><em>' + esc(c.em) + '</em></h2><p class="sub dim">' + esc(c.sub) + '</p><p class="note">Tap or swipe to continue &rarr;</p>';
    if (c.kind === "stat") return '<p class="label">' + esc(c.label) + '</p><p class="big-num' + (String(c.num).length > 4 ? " small" : "") + '" aria-hidden="true">' + esc(c.num) + '</p><p class="sub">' + esc(c.text) + '</p><p class="note">' + esc(c.note) + '</p>';
    if (c.kind === "genre") return '<p class="label">' + esc(c.label) + '</p><h2><em>' + esc(c.genre) + '</em></h2><p class="sub">' + esc(c.text) + '</p><p class="note">' + esc(c.note) + '</p>';
    // final
    var rows = state.rows.map(function (x) { return "<li><span>" + esc(x[0]) + "</span></li>"; }).join("");
    return '<div class="summary"><p class="label">' + esc(c.who ? c.who + "'s" : "Your") + ' 2026, in short</p>' +
      '<p class="label tight">' + esc(c.label) + '</p><p class="fc flush">' + esc(c.forecast) + '</p></div>' +
      '<ul class="rows">' + rows + '</ul><p class="disc">' + esc(c.disc) + '</p>' +
      '<div class="share-row"><button type="button" class="btn primary" id="saveBtn">Save / share image</button></div>' +
      '<p class="share-hint">Makes a 1080&times;1920 image on your phone. Nothing is uploaded.</p>' +
      '<div class="dm"><h3>Demotivate me about 2027</h3>' +
      '<form id="dmForm" autocomplete="off"><label class="sr-only" for="goal">Your 2027 goal</label>' +
      '<input id="goal" type="text" maxlength="60" placeholder="Your 2027 goal, e.g. go to the gym">' +
      '<button type="submit" class="btn">Go</button></form>' +
      '<p class="out" id="dmOut" role="status" aria-live="polite" hidden></p>' +
      '<p class="wm">' + HANDLE + '</p></div>';
  }

  function render() {
    cardsEl.innerHTML = state.cards.map(function (c, i) { return '<article class="card' + (c.kind === "final" ? " final" : "") + '" data-i="' + i + '" aria-roledescription="card"></article>'; }).join("");
    state.cards.forEach(function (c, i) { cardsEl.children[i].innerHTML = cardHTML(c, i); });
    bars.innerHTML = state.cards.map(function () { return "<i><b></b></i>"; }).join("");
    var sb = $("#saveBtn"); if (sb) sb.addEventListener("click", saveImage);
    var df = $("#dmForm"); if (df) df.addEventListener("submit", demotivate);
  }

  function show(i, dir) {
    i = Math.max(0, Math.min(state.cards.length - 1, i));
    var prev = state.i; state.i = i;
    Array.prototype.forEach.call(cardsEl.children, function (el, k) {
      el.classList.toggle("active", k === i);
      el.classList.toggle("from-left", k < i);
      el.setAttribute("aria-hidden", k === i ? "false" : "true");
      if (el.classList.contains("final")) el.inert = k !== i;
    });
    Array.prototype.forEach.call(bars.children, function (b, k) { b.classList.toggle("done", k <= i); });
    $("#counter").textContent = (i + 1) + " / " + state.cards.length;
    $("#prevBtn").disabled = i === 0;
    $("#nextBtn").textContent = i === state.cards.length - 1 ? "Start over ↻" : "Next →";
    var final = i === state.cards.length - 1;
    $(".tap-next").style.pointerEvents = final ? "none" : "";
    $(".tap-prev").style.pointerEvents = final ? "none" : "";
  }

  function start(a, name) {
    state.answers = a; state.name = name;
    state.cards = buildCards(a, name);
    render();
    intro.hidden = true; story.hidden = false;
    state.i = 0; show(0);
    $("#nextBtn").focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }
  function reset() {
    story.hidden = true; intro.hidden = false;
    $("#name").focus({ preventScroll: true });
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var a = {}, ok = true;
    ["job", "phone", "gym", "res"].forEach(function (k) { var el = form.querySelector('input[name="' + k + '"]:checked'); if (el) a[k] = el.value; else ok = false; });
    $("#form-error").hidden = ok;
    if (!ok) { var first = form.querySelector("fieldset input:not(:checked)"); var fs = ["job", "phone", "gym", "res"].filter(function (k) { return !a[k]; })[0]; form.querySelector('input[name="' + fs + '"]').focus(); return; }
    start(a, clean($("#name").value));
  });

  $("#next").addEventListener("click", function () { show(state.i + 1); });
  $("#prev").addEventListener("click", function () { show(state.i - 1); });
  $("#nextBtn").addEventListener("click", function () { if (state.i === state.cards.length - 1) reset(); else show(state.i + 1); });
  $("#prevBtn").addEventListener("click", function () { show(state.i - 1); });
  $("#restart").addEventListener("click", reset);
  document.addEventListener("keydown", function (e) {
    if (story.hidden) return;
    if (e.target && /INPUT|TEXTAREA/.test(e.target.tagName)) return;
    if (e.key === "ArrowRight") { if (state.i < state.cards.length - 1) show(state.i + 1); }
    else if (e.key === "ArrowLeft") show(state.i - 1);
    else if (e.key === "Escape") reset();
  });
  // swipe
  var sx = 0, sy = 0, st = 0;
  story.addEventListener("touchstart", function (e) { var t = e.changedTouches[0]; sx = t.clientX; sy = t.clientY; st = Date.now(); }, { passive: true });
  story.addEventListener("touchend", function (e) {
    var t = e.changedTouches[0], dx = t.clientX - sx, dy = t.clientY - sy;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.3 && Date.now() - st < 800) {
      if (dx < 0) { if (state.i < state.cards.length - 1) show(state.i + 1); } else show(state.i - 1);
      suppressTap = true; setTimeout(function () { suppressTap = false; }, 350);
    }
  }, { passive: true });
  var suppressTap = false;
  ["#next", "#prev"].forEach(function (s) { $(s).addEventListener("click", function (e) { if (suppressTap) { e.stopImmediatePropagation(); } }, true); });

  // ---- demotivate me about 2027 ----
  var dmCount = 0;
  function demotivate(e) {
    e.preventDefault();
    var raw = clean60($("#goal").value);
    var out = $("#dmOut");
    if (!raw) { out.hidden = false; out.textContent = "Type a goal first. Even a vague one. Especially a vague one."; return; }
    var work = /\b(job|work|promot|boss|office|career|salary|raise|business|startup|client|study|exam|interview|meeting|email|inbox|mba|code|coding)\b/i.test(raw);
    var bank = work && Math.random() < 0.7 ? L.putdowns_work : L.putdowns;
    var t = bank[(hash(raw.toLowerCase()) + dmCount++) % bank.length];
    var g = raw.replace(/[.!?]+$/, "").replace(/^i (want|plan|will|need|would like|'ll) to\s+/i, "").replace(/^to\s+/i, "");
    var startsVerb = /^(to\s+)?(go|start|stop|lose|learn|read|save|run|eat|sleep|quit|get|be|become|write|finish|wake|drink|walk|exercise|gym|study|apply|launch|build|make|find|call|meditate|journal|travel|move|clean|cook|earn|join|pass|clear)\b/i.test(g);
    var text;
    if (/^To \{g\}|^You want to \{g\}/.test(t)) {
      var gg = g.replace(/^to\s+/i, "");
      if (!startsVerb) t = t.replace("To {g},", "{g}.").replace("To {g},", "{g}.").replace("You want to {g}.", "{g}.");
      g = /^To/.test(t) ? gg.charAt(0).toLowerCase() + gg.slice(1) : gg;
    }
    var quoted = /'{g}'/.test(t) || /(get to|want to|could) {g}/.test(t);
    var gq = quoted ? g.charAt(0).toLowerCase() + g.slice(1) : g;
    text = t.replace(/\{g\}/g, function () { return gq; });
    // capitalise the goal when it opens the sentence
    text = text.charAt(0).toUpperCase() + text.slice(1);
    out.hidden = false; out.textContent = text;
  }
  function clean60(s) { return String(s || "").replace(/<[^>]*>/g, "").replace(/[<>]/g, "").replace(/\s+/g, " ").trim().slice(0, 60); }

  // ---- share image: 1080x1920 PNG drawn client-side ----
  var C = { ink: "#141413", ink2: "#201f1d", bone: "#ECE7DE", dim: "#969188", accent: "#B23A2A", accent2: "#C9503D", line: "#3a3733" };
  function wrapText(ctx, text, maxw) {
    var words = String(text).split(" "), lines = [], cur = "";
    words.forEach(function (w) { var t = (cur + " " + w).trim(); if (ctx.measureText(t).width <= maxw || !cur) cur = t; else { lines.push(cur); cur = w; } });
    if (cur) lines.push(cur); return lines;
  }
  function loadFonts() {
    if (!document.fonts || !document.fonts.load) return Promise.resolve();
    return Promise.all([
      document.fonts.load('400 100px "DM Serif Display"'), document.fonts.load('italic 100px "DM Serif Display"'),
      document.fonts.load('400 40px "Inter"'), document.fonts.load('600 40px "Inter"'), document.fonts.load('400 30px "Space Mono"')
    ]).catch(function () {});
  }
  function drawShare() {
    var cv = document.createElement("canvas"); cv.width = 1080; cv.height = 1920;
    var x = cv.getContext("2d");
    var fin = state.cards[state.cards.length - 1], who = state.name;
    x.fillStyle = C.ink; x.fillRect(0, 0, 1080, 1920);
    x.textBaseline = "top";
    var SERIF = '"DM Serif Display", serif', SANS = '"Inter", sans-serif', MONO = '"Space Mono", monospace';
    x.fillStyle = C.dim; x.font = '400 28px ' + MONO; x.fillText("D A I L Y   D O S E   O F   D E M O T I V A T I O N", 96, 262);
    var y = 316;
    x.fillStyle = C.bone; x.font = '400 112px ' + SERIF;
    if (who) { var w = who; while (x.measureText(w + ",").width > 888 && w.length > 2) w = w.slice(0, -1); x.fillText(w + ",", 96, y); y += 120; }
    x.fillText("Your 2026,", 96, y); y += 120;
    x.fillStyle = C.accent2; x.font = 'italic 400 112px ' + SERIF; x.fillText("Unwrapped.", 96, y); y += 160;
    // Lay out rows, then the forecast, then disclaimer + watermark (all end by y 1490, clear of story UI).
    var DISC_Y = 1420, GAP = 40;
    var fs = 44, plan;
    function layout(size) {
      var lines = state.rows.map(function (rw, k) {
        x.font = k === 3 ? 'italic 400 ' + Math.round(size * 1.25) + 'px ' + SERIF : '400 ' + size + 'px ' + SANS;
        return wrapText(x, rw[0], 800);
      });
      var lh = lines.map(function (ls, k) { return k === 3 ? Math.round(size * 1.5) : Math.round(size * 1.3); });
      var rowsH = lines.reduce(function (h, ls, k) { return h + 24 + ls.length * lh[k] + 20 + 2; }, 0);
      var fl = wrapText(x, fin.forecast, 888); // measured later; estimate with 72px
      return { lines: lines, lh: lh, rowsEnd: y + rowsH };
    }
    while (fs > 26) {
      plan = layout(fs);
      x.font = '400 72px ' + SERIF;
      var flc = Math.min(3, wrapText(x, fin.forecast, 888).length);
      if (plan.rowsEnd + GAP + 46 + flc * 82 <= DISC_Y - 16) break;
      fs -= 2;
    }
    plan = layout(fs);
    var L = plan.lines;
    state.rows.forEach(function (rw, k) {
      x.strokeStyle = C.line; x.lineWidth = 2; x.beginPath(); x.moveTo(96, y); x.lineTo(984, y); x.stroke();
      y += 24;
      x.fillStyle = C.accent2; x.font = '700 30px ' + MONO; x.fillText("0" + (k + 1), 96, y + 6);
      x.fillStyle = C.bone;
      x.font = k === 3 ? 'italic 400 ' + Math.round(fs * 1.25) + 'px ' + SERIF : '400 ' + fs + 'px ' + SANS;
      L[k].forEach(function (ln) { x.fillText(ln, 180, y); y += plan.lh[k]; });
      y += 20;
    });
    x.strokeStyle = C.line; x.beginPath(); x.moveTo(96, y); x.lineTo(984, y); x.stroke();
    x.font = '400 72px ' + SERIF;
    var fl = wrapText(x, fin.forecast, 888).slice(0, 3);
    var blockH = 46 + fl.length * 82;
    y = y + GAP;
    // if there is spare room, let the forecast sit a bit lower for balance
    y = Math.max(y, Math.min(y + 30, DISC_Y - 16 - blockH));
    x.fillStyle = C.accent2; x.font = '400 28px ' + MONO; x.fillText("YOUR 2027 FORECAST", 96, y); y += 46;
    x.fillStyle = C.bone; x.font = '400 72px ' + SERIF;
    fl.forEach(function (ln) { x.fillText(ln, 96, y); y += 82; });
    x.fillStyle = C.accent; x.fillRect(96, 1392, 110, 8);
    x.fillStyle = C.dim; x.font = '400 29px ' + MONO; x.fillText(fin.disc, 96, 1420);
    x.fillStyle = C.bone; x.font = '700 31px ' + MONO; x.fillText(HANDLE, 96, 1464);
    return cv;
  }
  function toast(msg) { var t = $("#toast"); t.textContent = msg; t.classList.add("show"); clearTimeout(toast._t); toast._t = setTimeout(function () { t.classList.remove("show"); }, 3200); }
  function saveImage() {
    var btn = $("#saveBtn"); btn.disabled = true;
    loadFonts().then(function () {
      var cv = drawShare();
      cv.toBlob(function (blob) {
        btn.disabled = false;
        if (!blob) { toast("Couldn't make the image. Try a screenshot."); return; }
        var fname = "your-2026-unwrapped.png";
        var file = null;
        try { file = new File([blob], fname, { type: "image/png" }); } catch (e) {}
        if (file && navigator.canShare && navigator.canShare({ files: [file] }) && navigator.share) {
          navigator.share({ files: [file], title: "Your 2026, Unwrapped" }).catch(function (err) { if (!err || err.name !== "AbortError") download(blob, fname); });
        } else download(blob, fname);
      }, "image/png");
    });
  }
  function download(blob, fname) {
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a"); a.href = url; a.download = fname; document.body.appendChild(a); a.click(); a.remove();
    // iOS Safari ignores download: open the image so it can be saved with a long press
    var ios = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    if (ios) { window.open(url, "_blank"); toast("Long-press the image to save it."); }
    else toast("Image saved.");
    setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
  }

  // expose for testing / promo capture only
  window.DDD = { start: start, show: show, drawShare: drawShare, loadFonts: loadFonts, buildCards: buildCards, state: state };
})();
