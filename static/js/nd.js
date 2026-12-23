/* NyayDost front end: tool forms, voice typing, copying, filters, documents, quiz and the case file. */
(function () {
  "use strict";
  var PD = window.PD, U = window.PDUI, $ = U.$, $$ = U.$$, t = PD.i18n, esc = U.esc;
  function attr(s) { return esc(s).replace(/"/g, "&quot;"); }
  function json(id) { var e = document.getElementById(id); try { return e ? JSON.parse(e.textContent) : {}; } catch (x) { return {}; } }
  function uid() { return Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4); }

  /* ---------------- tool forms: post to /do/<tool>, get a piece of HTML back */
  function send(name, data) {
    data.append("csrf", PD.csrf);
    return fetch("/do/" + name, { method: "POST", credentials: "same-origin", headers: { "X-CSRF": PD.csrf }, body: data })
      .then(function (r) { return r.json(); }).catch(function () { return { ok: false, error: t.fail }; });
  }
  function run(f, submitter) {
    if (!f.checkValidity()) { f.reportValidity(); return; }
    if (f.classList.contains("busy")) return;
    var err = $("[data-err]", f), out = $("[data-doc-out]") && f.dataset.keep ? $("[data-doc-out]") : f.nextElementSibling;
    var b = (submitter && $("span", submitter)) || $("button[type=submit] span", f), old = b && b.textContent, data = new FormData(f);
    f.classList.add("busy"); if (b) b.textContent = t.working; err.hidden = true;
    send(f.dataset.tool, data).then(function (j) {
      f.classList.remove("busy"); if (b) b.textContent = old;
      if (!j.ok) { err.textContent = j.error || t.fail; err.hidden = false; return; }
      out.innerHTML = j.html; out.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }
  document.addEventListener("submit", function (e) {
    var f = e.target.closest("[data-tool]"); if (!f) return; e.preventDefault(); run(f, e.submitter);
  });
  var auto = $("form.autorun"); if (auto) run(auto);

  /* ---------------- copying */
  function copy(text) {
    var ok = function () { U.toast(t.copied); };
    if (navigator.clipboard && isSecureContext) navigator.clipboard.writeText(text).then(ok);
    else { var a = document.createElement("textarea"); a.value = text; document.body.appendChild(a); a.select(); document.execCommand("copy"); a.remove(); ok(); }
  }

  /* ---------------- voice typing (the browser's own speech service) */
  var rec = null;
  function mic(b) {
    var SR = window.SpeechRecognition || window.webkitSpeechRecognition, box = document.getElementById(b.dataset.mic);
    if (!SR) { U.toast(t.noMic); return; }
    if (rec) { rec.stop(); return; }
    rec = new SR(); rec.lang = PD.speech; rec.interimResults = false; rec.continuous = false;
    b.classList.add("listening");
    rec.onresult = function (e) { box.value = (box.value ? box.value + " " : "") + e.results[0][0].transcript; box.focus(); };
    rec.onerror = function () { U.toast(t.noMic); };
    rec.onend = function () { b.classList.remove("listening"); rec = null; };
    rec.start();
  }

  /* ---------------- the case file lives in this browser; a copy goes to the account when signed in */
  var KEY = "nd_file", file = U.store(KEY) || { cases: [], marks: [] }, rev = U.store("nd_rev") || 0, timer = null;
  function keep() {
    U.store(KEY, file);
    if (PD.signedIn) { state(false); clearTimeout(timer); timer = setTimeout(push, 900); }
  }
  function state(ok) { var s = $("[data-sync]"); if (s) s.textContent = CT ? (ok ? CT.synced : CT.noSync) : ""; }
  function push() {
    return U.postJSON("/me/file", { file: file, rev: rev }).then(function (r) {
      if (!r.ok) { if (r.j.error) U.toast(r.j.error); return; }
      var edited = timer && JSON.stringify(file) !== JSON.stringify(r.j.file) && document.activeElement && document.activeElement.closest && document.activeElement.closest("[data-cases]");
      rev = r.j.rev; U.store("nd_rev", rev);
      if (!edited) { file = r.j.file; U.store(KEY, file); }
      state(true);
    }).catch(function () { state(false); });
  }
  function pull() {
    var who = U.store("nd_who");
    return fetch("/me/file", { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (j) {
      if (!j.ok) return;
      if (who && who !== PD.uid) { file = j.file; }                       /* another person's account: never mix two files */
      else {
        var by = {}; j.file.cases.forEach(function (c) { by[c.id] = c; });
        file.cases.forEach(function (c) { if (!by[c.id] ? who !== PD.uid || c.at > (U.store("nd_seen") || 0) : c.at > by[c.id].at) by[c.id] = c; });
        var ms = {}; j.file.marks.concat(who === PD.uid ? [] : file.marks).forEach(function (m) { ms[m.u] = m; });
        file = { cases: Object.keys(by).map(function (k) { return by[k]; }), marks: Object.keys(ms).map(function (k) { return ms[k]; }) };
      }
      rev = j.rev; U.store("nd_rev", rev); U.store("nd_who", PD.uid); U.store("nd_seen", Date.now()); U.store(KEY, file);
      if (JSON.stringify(file) !== JSON.stringify(j.file)) push(); else state(true);
      draw();
    }).catch(function () {});
  }
  function addCase(d) {
    var c = { id: uid(), title: d.title || (CT ? CT["new"] : "Case"), kind: d.kind || "other", no: "", place: "", start: d.start || "", notes: "", done: false, at: Date.now(),
      dates: (d.dates || []).filter(function (x) { return x.d; }).map(function (x) { return { d: x.d, t: x.t, ok: false }; }), papers: (d.papers || []).map(function (p) { return { t: p, ok: false }; }) };
    file.cases.unshift(c); keep(); return c;
  }
  function marked(u) { return file.marks.some(function (m) { return m.u === u; }); }
  $$("[data-mark]").forEach(function (b) { if (marked(location.pathname)) b.classList.add("on"); });

  /* ---------------- buttons */
  document.addEventListener("click", function (e) {
    var b = e.target.closest("button"); if (!b) return; var d = b.dataset;
    if ("copy" in d) copy(d.copy);
    else if ("mic" in d) mic(b);
    else if ("newcase" in d) { addCase(JSON.parse(d.newcase)); U.toast(t.saved); b.disabled = true; }
    else if ("mark" in d) {
      var u = location.pathname;
      if (marked(u)) { file.marks = file.marks.filter(function (m) { return m.u !== u; }); U.toast(t.unmarked); b.classList.remove("on"); }
      else { file.marks.unshift({ u: u, t: d.mark }); U.toast(t.marked); b.classList.add("on"); }
      keep();
    }
    else if ("docfile" in d) {
      var f = $("[data-keep]"), old = f.action; f.action = "/documents/" + f.dataset.keep + "/file." + d.docfile;
      var c = $("[name=csrf]", f) || f.appendChild(Object.assign(document.createElement("input"), { type: "hidden", name: "csrf" })); c.value = PD.csrf;
      HTMLFormElement.prototype.submit.call(f); f.action = old;
    }
    else if ("i" in d && b.classList.contains("opt")) answer(b);
  });

  /* ---------------- filter a long list as you type */
  $$("[data-filter]").forEach(function (inp) {
    var root = $(inp.dataset.filter), items = $$("li, dl > div, :scope > div", root).filter(function (x) { return x.textContent.trim(); });
    inp.addEventListener("input", function () {
      var q = inp.value.trim().toLowerCase();
      items.forEach(function (x) { x.hidden = q && x.textContent.toLowerCase().indexOf(q) < 0; });
      $$("[data-group]", root).forEach(function (g) { g.hidden = !$$("li", g).some(function (x) { return !x.hidden; }); });
    });
  });
  $$("[data-autosubmit]").forEach(function (s) { s.addEventListener("change", function () { var f = s.form; if (f.elements.bench) f.elements.bench.value = ""; f.submit(); }); });

  /* ---------------- a document form keeps its answers in this tab only */
  var df = $("[data-keep]");
  if (df) {
    var DK = "nd_doc_" + df.dataset.keep;
    try { var was = JSON.parse(sessionStorage.getItem(DK) || "{}"); Object.keys(was).forEach(function (k) { if (df.elements[k] && k !== "csrf") df.elements[k].value = was[k]; }); } catch (x) { /* private mode */ }
    df.addEventListener("input", function () { try { var o = {}; new FormData(df).forEach(function (v, k) { if (k !== "csrf") o[k] = v; }); sessionStorage.setItem(DK, JSON.stringify(o)); } catch (x) { /* private mode */ } });
  }

  /* ---------------- quiz */
  var right = 0, done = 0;
  function answer(b) {
    var card = b.closest(".quizcard"); if (card.classList.contains("done")) return; card.classList.add("done");
    var a = +card.dataset.a, i = +b.dataset.i, all = $$(".opt", card);
    all.forEach(function (x) { x.disabled = true; }); all[a].classList.add("is-answer"); if (i !== a) b.classList.add("is-chosen"); else right++;
    $(".quiz-feedback", card).hidden = false; done++;
    if (done === $$(".quizcard").length) { var s = $("[data-score]"); s.hidden = false; $("[data-right]", s).textContent = right; s.scrollIntoView({ behavior: "smooth", block: "center" }); }
  }

  /* ================================================================== the case file page */
  var CT = document.getElementById("cf-i18n") ? json("cf-i18n") : null, TR = json("cf-track"), box = $("[data-cases]");
  function day(d) { var p = d.split("-"); return new Date(+p[0], +p[1] - 1, +p[2]).toLocaleDateString(PD.speech, { day: "numeric", month: "short", year: "numeric" }); }
  function isoToday() { var n = new Date(); return new Date(n.getTime() - n.getTimezoneOffset() * 60000).toISOString().slice(0, 10); }
  function left(d) { return Math.round((Date.parse(d) - Date.parse(isoToday())) / 864e5); }
  function plus(d, n) { return new Date(Date.parse(d) + n * 864e5).toISOString().slice(0, 10); }
  function inp(c, k, label, type) { return '<label class="field"><span>' + esc(label) + '</span><input data-f="' + k + '" type="' + (type || "text") + '" value="' + attr(c[k] || "") + '" dir="auto"></label>'; }
  function draw() {
    if (!box) return;
    var open = {}; $$("details[open]", box).forEach(function (x) { open[x.dataset.id] = 1; });
    var soon = [];
    file.cases.forEach(function (c) { if (!c.done) c.dates.forEach(function (x) { if (!x.ok && left(x.d) <= 30) soon.push([x, c]); }); });
    soon.sort(function (a, b) { return a[0].d < b[0].d ? -1 : 1; });
    $("[data-due]").innerHTML = soon.length ? '<div class="card duebox"><h2>' + esc(CT.due) + "</h2><ul class=\"datelist\">" + soon.slice(0, 8).map(function (s) {
      var n = left(s[0].d); return '<li class="' + (n < 0 ? "late" : "") + '"><span><b>' + esc(s[0].t) + "</b><small>" + esc(s[1].title) + "</small></span><b>" + esc(day(s[0].d)) + " · " + esc(n === 0 ? CT.today : n < 0 ? CT.late : n + " " + CT.days) + "</b></li>";
    }).join("") + "</ul></div>" : "";
    box.innerHTML = file.cases.length ? file.cases.map(function (c) {
      var kinds = Object.keys(TR).map(function (k) { return '<option value="' + k + '"' + (k === c.kind ? " selected" : "") + ">" + esc(TR[k].n) + "</option>"; }).join("");
      var letters = {}; (TR[c.kind] || TR.other).s.forEach(function (s) { letters[s[1]] = s[2]; });
      return '<details class="card casecard' + (c.done ? " closed" : "") + '" data-id="' + attr(c.id) + '"' + (open[c.id] ? " open" : "") + "><summary><b dir=\"auto\">" + esc(c.title) + '</b> <span class="chip small-chip">' + esc((TR[c.kind] || TR.other).n) + "</span>" + (c.done ? ' <span class="chip small-chip">' + esc(CT.closed) + "</span>" : "") + "</summary>" +
        '<div class="grid2">' + inp(c, "title", CT.title) + '<label class="field"><span>' + esc(CT.kind) + '</span><select data-f="kind">' + kinds + "</select></label>" + inp(c, "no", CT.no) + inp(c, "place", CT.place) + inp(c, "start", CT.start, "date") + "</div>" +
        "<h3>" + esc(CT.dates) + '</h3><ul class="datelist edit">' + c.dates.map(function (x, i) {
          return '<li class="' + (x.ok ? "ok" : left(x.d) < 0 ? "late" : "") + '"><label class="checkline"><input type="checkbox" data-tick="dates" data-n="' + i + '"' + (x.ok ? " checked" : "") + "> <span>" + esc(x.t) + (letters[x.t] ? ' <a href="/documents/' + attr(letters[x.t]) + '">' + esc(CT.letter) + "</a>" : "") + "</span></label><b>" + esc(day(x.d)) + '</b><button type="button" class="xbtn" data-drop="dates" data-n="' + i + '" aria-label="' + attr(CT.del) + '">×</button></li>';
        }).join("") + '</ul><div class="addrow"><input type="date" data-new-d aria-label="' + attr(CT.dates) + '"><input data-new-t placeholder="' + attr(CT.what) + '" aria-label="' + attr(CT.what) + '" maxlength="200"><button type="button" class="btn btn-small" data-put="dates">' + esc(CT.add) + "</button></div>" +
        ((TR[c.kind] || TR.other).s.length ? '<button type="button" class="btn btn-small btn-ghost" data-usual>' + esc(CT.next) + "</button>" : "") +
        "<h3>" + esc(CT.papers) + '</h3><ul class="datelist edit">' + c.papers.map(function (p, i) { return '<li class="' + (p.ok ? "ok" : "") + '"><label class="checkline"><input type="checkbox" data-tick="papers" data-n="' + i + '"' + (p.ok ? " checked" : "") + "> <span dir=\"auto\">" + esc(p.t) + '</span></label><button type="button" class="xbtn" data-drop="papers" data-n="' + i + '" aria-label="' + attr(CT.del) + '">×</button></li>'; }).join("") +
        '</ul><div class="addrow"><input data-new-p placeholder="' + attr(CT.what) + '" aria-label="' + attr(CT.what) + '" maxlength="160"><button type="button" class="btn btn-small" data-put="papers">' + esc(CT.add) + '</button></div><label class="field"><span>' + esc(CT.notes) + '</span><textarea data-f="notes" rows="3" maxlength="3000" dir="auto">' + esc(c.notes) + '</textarea></label><div class="row"><button type="button" class="btn btn-small btn-ghost" data-close>' + esc(c.done ? CT.reopen : CT.close) + '</button><button type="button" class="btn btn-small danger" data-kill>' + esc(CT.del) + "</button></div></details>";
    }).join("") : '<div class="empty">' + esc(CT.empty) + "</div>";
    $("[data-marks]").innerHTML = file.marks.length ? "<h2>" + esc(CT.marks) + '</h2><ul class="linklist card">' + file.marks.map(function (m, i) { return '<li><a href="' + attr(m.u) + '" dir="auto">' + esc(m.t) + '</a><button type="button" class="xbtn" data-unmark="' + i + '" aria-label="' + attr(CT.del) + '">×</button></li>'; }).join("") + "</ul>" : "";
  }
  if (box) {
    var of = function (el) { var id = el.closest("[data-id]").dataset.id; return file.cases.filter(function (c) { return c.id === id; })[0]; };
    var touch = function (c) { c.at = Date.now(); keep(); draw(); };
    box.addEventListener("change", function (e) {
      var d = e.target.dataset, c = e.target.closest("[data-id]") && of(e.target); if (!c) return;
      if (d.f) { c[d.f] = e.target.value; touch(c); } else if (d.tick) { c[d.tick][+d.n].ok = e.target.checked; touch(c); }
    });
    box.addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return; var d = b.dataset, c = of(b);
      if (d.drop) { c[d.drop].splice(+d.n, 1); touch(c); }
      else if (d.put === "dates") { var w = $("[data-new-d]", b.parentNode).value, x = $("[data-new-t]", b.parentNode).value.trim(); if (w && x) { c.dates.push({ d: w, t: x, ok: false }); c.dates.sort(function (a, z) { return a.d < z.d ? -1 : 1; }); touch(c); } }
      else if (d.put === "papers") { var p = $("[data-new-p]", b.parentNode).value.trim(); if (p) { c.papers.push({ t: p, ok: false }); touch(c); } }
      else if ("usual" in d) {
        if (!c.start) { U.toast(CT.needStart); return; }
        TR[c.kind].s.forEach(function (s) { if (!c.dates.some(function (y) { return y.t === s[1]; })) c.dates.push({ d: plus(c.start, s[0]), t: s[1], ok: false }); });
        c.dates.sort(function (a, z) { return a.d < z.d ? -1 : 1; }); touch(c);
      }
      else if ("close" in d) { c.done = !c.done; touch(c); }
      else if ("kill" in d && confirm(CT.sure)) { file.cases = file.cases.filter(function (y) { return y !== c; }); U.store("nd_seen", Date.now()); U.store(KEY, file); if (PD.signedIn) { clearTimeout(timer); push(); } draw(); }
    });
    $("[data-marks]").addEventListener("click", function (e) { var b = e.target.closest("[data-unmark]"); if (b) { file.marks.splice(+b.dataset.unmark, 1); keep(); draw(); } });
    $("[data-add-case]").addEventListener("click", function () { var c = addCase({}); draw(); var el = $('[data-id="' + c.id + '"]', box); el.open = true; var i = $("input", el); i.focus(); i.select(); });
    var save = function (text, name, type) { var a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: type })); a.download = name; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000); };
    $("[data-ics]").addEventListener("click", function () {
      var ev = [], E = function (s) { return String(s).replace(/([\\;,])/g, "\\$1").replace(/\n/g, "\\n"); }, stamp = new Date().toISOString().replace(/[-:]|\.\d+/g, "");
      file.cases.forEach(function (c) { if (!c.done) c.dates.forEach(function (x, i) { if (!x.ok && left(x.d) >= 0) ev.push(["BEGIN:VEVENT", "UID:" + c.id + "-" + x.d + "-" + i + "@nyaydost", "DTSTAMP:" + stamp, "DTSTART;VALUE=DATE:" + x.d.replace(/-/g, ""), "DTEND;VALUE=DATE:" + plus(x.d, 1).replace(/-/g, ""), "SUMMARY:" + E(x.t + " (" + c.title + ")"), "DESCRIPTION:" + E([c.no, c.place].filter(Boolean).join(", ")), "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + E(x.t), "TRIGGER:-P3D", "END:VALARM", "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + E(x.t), "TRIGGER:-PT15H", "END:VALARM", "END:VEVENT"].join("\r\n")); }); });
      if (!ev.length) { U.toast(CT.noDates); return; }
      save(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Ibtidaa Tech//NyayDost//EN"].concat(ev, ["END:VCALENDAR", ""]).join("\r\n"), "NyayDost-dates.ics", "text/calendar");
    });
    $("[data-backup]").addEventListener("click", function () { save(JSON.stringify({ app: "NyayDost", file: file }, null, 2), "NyayDost-case-file.json", "application/json"); });
    $("[data-restore]").addEventListener("change", function (e) {
      var r = new FileReader(), el = e.target; r.onload = function () {
        try {
          var j = JSON.parse(r.result); if (j.app !== "NyayDost" || !Array.isArray(j.file.cases)) throw new Error("x");
          var have = {}; file.cases.forEach(function (c) { have[c.id] = 1; });
          j.file.cases.forEach(function (c) { if (!have[c.id]) file.cases.push(Object.assign({ id: uid(), title: "", kind: "other", no: "", place: "", start: "", notes: "", done: false, at: Date.now(), dates: [], papers: [] }, c, { at: Date.now() })); });
          (j.file.marks || []).forEach(function (m) { if (/^\/(?!\/)/.test(m.u) && !marked(m.u)) file.marks.push(m); }); keep(); draw();
        } catch (x) { U.toast(CT.badFile); } el.value = "";
      }; if (el.files[0]) r.readAsText(el.files[0]);
    });
    draw(); if (PD.signedIn) pull();
  }
})();
