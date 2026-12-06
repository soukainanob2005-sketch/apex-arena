(function () {
  const css = `
  #penseesJury, #derniereReponse { display:none; }
  .tb { display:flex; flex-direction:column; gap:14px; }
  .tb-haut { display:flex; align-items:center; gap:18px; }
  .anneau { position:relative; width:112px; height:112px; flex:none; }
  .anneau svg { transform:rotate(-90deg); }
  .anneau b { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; font-size:26px; }
  .tb-verdict { font-size:13px; color:#6a7b71; }
  .tb-verdict strong { display:block; font-size:18px; color:#15231b; }
  .tb h5 { margin:4px 0 8px; font-size:12px; text-transform:uppercase; letter-spacing:.8px; color:#6a7b71; }
  .crit { display:grid; grid-template-columns:105px 1fr 44px; align-items:center; gap:10px; font-size:13px; margin-bottom:8px; }
  .piste { height:9px; border-radius:6px; background:#e3f5e8; overflow:hidden; }
  .piste i { display:block; height:100%; border-radius:6px; }
  .crit span:last-child { text-align:right; font-weight:600; }
  .etoiles { display:flex; gap:6px; flex-wrap:wrap; }
  .etoiles span { padding:4px 10px; border-radius:999px; font-size:12px; background:#f1f5f2; color:#6a7b71; }
  .etoiles span.ok { background:#e3f5e8; color:#17795a; font-weight:600; }
  .tbl { width:100%; border-collapse:collapse; font-size:13px; }
  .tbl th { text-align:left; color:#6a7b71; font-size:11px; text-transform:uppercase; padding:6px; border-bottom:1px solid #e2eae4; }
  .tbl td { padding:8px 6px; border-bottom:1px solid #eef3ef; }
  .mini { display:inline-block; width:46px; height:7px; border-radius:5px; background:#e3f5e8; margin-right:6px; overflow:hidden; }
  .mini i { display:block; height:100%; }
  .avis { background:#f7faf8; border:1px solid #e2eae4; border-radius:14px; padding:10px 12px; font-size:13px; line-height:1.45; }
  .avis b { display:block; margin-bottom:2px; }
  .avis em { color:#b4504d; }
  `;
  const coul = p => p >= 70 ? "#1f9d6b" : p >= 45 ? "#d99a1b" : "#d9534f";
  const el = (t, c, txt) => { const e = document.createElement(t); if (c) e.className = c; if (txt !== undefined) e.textContent = txt; return e; };
  const NOMS = { contenu: "Contenu", structure: "Structure", confiance: "Confiance", star: "Méthode STAR", fluidite: "Fluidité" };
  const ETAPES = { situation: "Situation", task: "Tâche", action: "Action", result: "Résultat" };
  const REAC = { nod: "Positive", frown: "Réservée", neutral: "Neutre" };

  window.rendreJury = function (d) {
    if (!document.getElementById("tbStyle")) {
      const s = el("style"); s.id = "tbStyle"; s.textContent = css; document.head.appendChild(s);
    }
    const vue = document.getElementById("vueJury");
    let tb = document.getElementById("tb");
    if (!tb) { tb = el("div", "tb"); tb.id = "tb"; vue.prepend(tb); }
    tb.replaceChildren();
    const g = d.bilan.global;

    const haut = el("div", "tb-haut");
    const an = el("div", "anneau");
    an.innerHTML = '<svg width="112" height="112" viewBox="0 0 112 112"><circle cx="56" cy="56" r="48" fill="none" stroke="#e3f5e8" stroke-width="10"/>' +
      '<circle cx="56" cy="56" r="48" fill="none" stroke="' + coul(g) + '" stroke-width="10" stroke-linecap="round" stroke-dasharray="' + (g * 3.016) + ' 302"/></svg>';
    an.appendChild(el("b", "", g + " %"));
    const ver = el("div", "tb-verdict");
    ver.append(el("strong", "", g >= 75 ? "Très solide" : g >= 60 ? "Solide" : g >= 45 ? "À consolider" : "À retravailler"),
               document.createTextNode("Score global après " + d.bilan.lignes.length + " réponse(s) notée(s)"));
    haut.append(an, ver);
    tb.appendChild(haut);

    tb.appendChild(el("h5", "", "Cette réponse, critère par critère"));
    for (const k of Object.keys(NOMS)) {
      const v = d.criteres[k], r = el("div", "crit"), p = el("div", "piste"), i = el("i");
      i.style.width = v + "%"; i.style.background = coul(v); p.appendChild(i);
      r.append(el("span", "", NOMS[k]), p, el("span", "", v + " %"));
      tb.appendChild(r);
    }

    tb.appendChild(el("h5", "", "Structure de la réponse (méthode STAR)"));
    const et = el("div", "etoiles");
    for (const k of Object.keys(ETAPES)) et.appendChild(el("span", d.star[k] ? "ok" : "", ETAPES[k]));
    tb.appendChild(et);

    tb.appendChild(el("h5", "", "Détail par question"));
    const t = el("table", "tbl");
    t.innerHTML = "<tr><th>N°</th><th>Question</th><th>Contenu</th><th>Structure</th><th>Global</th><th>Réaction</th></tr>";
    d.bilan.lignes.forEach((l, n) => {
      const tr = el("tr");
      tr.appendChild(el("td", "", String(n + 1)));
      tr.appendChild(el("td", "", l.q.length > 34 ? l.q.slice(0, 34) + "…" : l.q));
      tr.appendChild(el("td", "", l.contenu + " %"));
      tr.appendChild(el("td", "", l.structure + " %"));
      const tdg = el("td"), m = el("span", "mini"), mi = el("i");
      mi.style.width = l.global + "%"; mi.style.background = coul(l.global); m.appendChild(mi);
      tdg.append(m, document.createTextNode(l.global + " %")); tr.appendChild(tdg);
      tr.appendChild(el("td", "", REAC[l.reaction] || ""));
      t.appendChild(tr);
    });
    const dec = el("div"); dec.style.overflowX = "auto"; dec.appendChild(t); tb.appendChild(dec);

    tb.appendChild(el("h5", "", "Ce qu'ils pensent vraiment"));
    for (const [nom, a] of [["Expert technique", d.expert], ["Ressources humaines", d.hr]]) {
      const bl = el("div", "avis");
      bl.append(el("b", "", nom + " : " + a.score + " / 5"), document.createTextNode("Dit : " + a.says), document.createElement("br"),
                el("em", "", "Pense : " + a.thinks));
      tb.appendChild(bl); tb.appendChild(document.createElement("br"));
    }
    tb.appendChild(el("h5", "", "Surnom : " + d.nickname + (d.disagreement ? " (désaccord dans le jury)" : "")));
  };
})();