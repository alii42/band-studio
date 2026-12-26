(function () {
  const W = 192, H = 490;
  const ARABIC = "٠١٢٣٤٥٦٧٨٩";
  const canvas = document.getElementById("simCanvas");
  const ctx = canvas.getContext("2d", { willReadFrequently: true });

  const simFace = document.getElementById("simFace");
  const clockMode = document.getElementById("clockMode");
  const manualMin = document.getElementById("manualMin");
  const valBat = document.getElementById("valBat");
  const valSteps = document.getElementById("valSteps");
  const valHr = document.getElementById("valHr");
  const chkAod = document.getElementById("chkAod");
  const chkBounds = document.getElementById("chkBounds");
  const badgeOpr = document.getElementById("badgeOpr");
  const badgeBounds = document.getElementById("badgeBounds");
  const infoBox = document.getElementById("infoBox");

  let collection = JSON.parse(JSON.stringify(window.BAND_STUDIO_COLLECTION));
  let idx = 0;
  let simSec = 12 * 3600 + 34 * 60;
  let lastTs = performance.now();

  function populate() {
    simFace.innerHTML = "";
    collection.faces.forEach((f, i) => {
      const o = document.createElement("option");
      o.value = i; o.textContent = `${f.id} • ${f.name} (${f.embeddedId})`;
      simFace.appendChild(o);
    });
    simFace.value = idx;
  }

  function fmt(f, s) {
    return f.style === "arabic" ? String(s).replace(/\d/g, c => ARABIC[c]) : String(s);
  }

  function getTime(ts) {
    const dt = (ts - lastTs) / 1000;
    lastTs = ts;
    if (clockMode.value === "live") {
      const n = new Date();
      return { h: n.getHours(), m: n.getMinutes(), s: n.getSeconds() + n.getMilliseconds() / 1000, d: n.getDate(), mo: n.getMonth() + 1 };
    }
    if (clockMode.value === "fast60") {
      simSec = (simSec + dt * 60) % 86400;
      return { h: Math.floor(simSec / 3600), m: Math.floor((simSec % 3600) / 60), s: simSec % 60, d: 25, mo: 12 };
    }
    const mins = Number(manualMin.value);
    return { h: Math.floor(mins / 60), m: mins % 60, s: (ts / 1000) % 60, d: 25, mo: 12 };
  }

  function drawHand(cx, cy, deg, len, w, color) {
    const rad = ((deg - 90) * Math.PI) / 180;
    ctx.strokeStyle = color; ctx.lineWidth = w; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(cx, cy);
    ctx.lineTo(cx + Math.cos(rad) * len, cy + Math.sin(rad) * len);
    ctx.stroke();
  }

  function computeOpr() {
    const d = ctx.getImageData(0, 0, W, H).data;
    let lit = 0;
    for (let i = 0; i < d.length; i += 4) if (d[i] > 12 || d[i + 1] > 12 || d[i + 2] > 12) lit++;
    return Number(((lit / (W * H)) * 100).toFixed(1));
  }

  function frame(ts) {
    const f = collection.faces[idx];
    const t = getTime(ts);
    const pad = (n, len = 2) => String(Math.floor(n)).padStart(len, "0");

    document.getElementById("clockVal").textContent = `${pad(t.h)}:${pad(t.m)}`;
    document.getElementById("manualVal").textContent = `${pad(Math.floor(manualMin.value / 60))}:${pad(manualMin.value % 60)}`;
    document.getElementById("lblBat").textContent = pad(valBat.value, 3);
    document.getElementById("lblSteps").textContent = pad(valSteps.value, 5);
    document.getElementById("lblHr").textContent = pad(valHr.value, 3);

    const aod = chkAod.checked;
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = aod ? "#000000" : f.background;
    ctx.fillRect(0, 0, W, H);

    const violations = [];

    if (!aod) {
      const accent = f.accent, name = f.name;
      if (name === "Orbit") {
        for (let k = 0; k < 4; k++) {
          ctx.strokeStyle = k ? "#32294e" : accent; ctx.lineWidth = 1;
          ctx.beginPath(); ctx.ellipse(96, 155, 84 - k * 5, 97 - k * 5, 0, 0, Math.PI * 2); ctx.stroke();
        }
      } else if (name === "Future") {
        ctx.strokeStyle = accent; ctx.lineWidth = 3;
        for (const x of [18, 174]) for (const y of [62, 246]) {
          const dx = x === 18 ? 18 : -18, dy = y === 62 ? 18 : -18;
          ctx.beginPath(); ctx.moveTo(x + dx, y); ctx.lineTo(x, y); ctx.lineTo(x, y + dy); ctx.stroke();
        }
      } else if (name === "Terminal") {
        ctx.strokeStyle = "#183b28"; ctx.lineWidth = 1;
        for (let y = 55; y < 250; y += 12) { ctx.beginPath(); ctx.moveTo(20, y); ctx.lineTo(172, y); ctx.stroke(); }
        ctx.fillStyle = accent; ctx.font = "12px sans-serif"; ctx.textAlign = "left"; ctx.fillText("SYS / TIME", 18, 75);
        ctx.font = "20px sans-serif"; ctx.textAlign = "center"; ctx.fillText(":", 91, 130);
      } else if (name === "Zumrut") {
        ctx.strokeStyle = accent; ctx.lineWidth = 1;
        for (const k of [0, 8, 16]) {
          ctx.beginPath();
          ctx.moveTo(96, 48 + k); ctx.lineTo(177 - k, 150); ctx.lineTo(96, 252 - k); ctx.lineTo(15 + k, 150);
          ctx.closePath(); ctx.stroke();
        }
      } else if (name === "Chronograph") {
        for (let i = 0; i < 60; i++) {
          const rad = ((i * 6 - 90) * Math.PI) / 180;
          const r = i % 5 === 0 ? 69 : 76;
          ctx.strokeStyle = i % 5 === 0 ? accent : "#555555"; ctx.lineWidth = i % 5 === 0 ? 2 : 1;
          ctx.beginPath();
          ctx.moveTo(96 + r * Math.cos(rad), 150 + r * Math.sin(rad));
          ctx.lineTo(96 + 82 * Math.cos(rad), 150 + 82 * Math.sin(rad));
          ctx.stroke();
        }
      } else if (name === "Editorial") {
        ctx.fillStyle = "#202020"; ctx.fillRect(12, 150, 168, 100);
        ctx.fillStyle = "#bd302b"; ctx.beginPath(); ctx.arc(20, 38, 4, 0, Math.PI * 2); ctx.fill();
      } else {
        ctx.strokeStyle = accent; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(32, 250); ctx.lineTo(160, 250); ctx.stroke();
      }

      for (const [y, label] of [[266, "PIL %"], [350, "ADIM"]]) {
        if (name === "Terminal") { ctx.strokeStyle = "#315b40"; ctx.strokeRect(20, y, 152, 76); }
        else if (name === "Editorial") { ctx.fillStyle = "#202020"; ctx.fillRect(20, y, 152, 76); }
        else if (name === "Future") {
          ctx.fillStyle = "#14242c"; ctx.strokeStyle = accent;
          ctx.beginPath(); ctx.moveTo(20, y + 12); ctx.lineTo(32, y); ctx.lineTo(172, y);
          ctx.lineTo(172, y + 64); ctx.lineTo(160, y + 76); ctx.lineTo(20, y + 76); ctx.closePath(); ctx.fill(); ctx.stroke();
        } else { ctx.fillStyle = "#202326"; ctx.beginPath(); ctx.roundRect(24, y, 144, 76, 18); ctx.fill(); }
        ctx.fillStyle = "#91a9b8"; ctx.font = "17px sans-serif"; ctx.textAlign = "center"; ctx.textBaseline = "top";
        ctx.fillText(label, 96, y + 9);
      }

      ctx.fillStyle = accent; ctx.font = "17px sans-serif"; ctx.textAlign = "center"; ctx.textBaseline = "top";
      ctx.fillText(name.toUpperCase(), 96, 40);

      if (f.bottomMode === "heartRate") {
        ctx.textAlign = "left"; ctx.font = "13px sans-serif"; ctx.fillText("NABIZ", 24, 444);
        ctx.font = "11px sans-serif"; ctx.fillText("BPM", 24, 460);
      } else {
        ctx.textAlign = "center"; ctx.font = "12px sans-serif"; ctx.fillText("TARIH", 96, 436);
        ctx.textBaseline = "middle"; ctx.font = "18px sans-serif"; ctx.fillText("/", 96, 463);
      }
    }

    // Time: Analog or Digital
    if (f.analog) {
      const a = f.analog;
      const cx = a.x + a.width / 2, cy = a.y + a.height / 2;
      const hDeg = ((t.h % 12) + t.m / 60) * 30;
      const mDeg = (t.m + t.s / 60) * 6;
      const sDeg = t.s * 6;
      drawHand(cx, cy, hDeg, a.hands.Hour.length, a.hands.Hour.width, aod ? "#71717a" : a.hands.Hour.color);
      drawHand(cx, cy, mDeg, a.hands.Minute.length, a.hands.Minute.width, aod ? "#71717a" : a.hands.Minute.color);
      if (!aod) drawHand(cx, cy, sDeg, a.hands.Second.length, a.hands.Second.width, a.hands.Second.color);
      if (a.x < 0 || a.x + a.width > W || a.y < 0 || a.y + a.height > H) violations.push("Analog");
    } else {
      for (const [k, val] of [["Hour", pad(t.h)], ["Minute", pad(t.m)]]) {
        const ly = f.layouts[k];
        const total = ly.w * ly.digits;
        const cx = ly.x + Math.floor(total / 2);
        if (cx - Math.floor(total / 2) < 0 || cx + Math.floor((total + 1) / 2) > W || ly.y < 0 || ly.y + ly.h > H) {
          violations.push(k);
        }
        ctx.fillStyle = aod ? "#94a3b8" : (ly.colorOverride || f.accent);
        ctx.font = `700 ${ly.size}px sans-serif`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(fmt(f, val), cx, ly.y + ly.h / 2);
        if (chkBounds.checked && !aod) {
          ctx.strokeStyle = "rgba(197,250,89,0.35)"; ctx.strokeRect(ly.x, ly.y, total, ly.h);
        }
      }
    }

    if (!aod) {
      ctx.fillStyle = "#ffffff"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = "700 32px sans-serif"; ctx.fillText(fmt(f, pad(valBat.value, 3)), 96, 318);
      ctx.font = "700 30px sans-serif"; ctx.fillText(fmt(f, pad(valSteps.value, 5)), 96, 404);
      ctx.fillStyle = f.accent;
      if (f.bottomMode === "heartRate") {
        ctx.font = "700 26px sans-serif"; ctx.fillText(fmt(f, pad(valHr.value, 3)), 133, 457);
      } else {
        ctx.font = "700 23px sans-serif"; ctx.fillText(fmt(f, pad(t.d)), 60, 466); ctx.fillText(fmt(f, pad(t.mo)), 132, 466);
      }
    }

    const opr = computeOpr();
    badgeOpr.textContent = `OPR: ${opr}%`;
    badgeOpr.className = "badge " + (aod ? (opr <= 15 ? "ok" : "err") : "ok");

    badgeBounds.textContent = violations.length ? `Sınır İhlali: ${violations.join(",")}` : "V8 Sınır: OK";
    badgeBounds.className = "badge " + (violations.length ? "err" : "ok");

    infoBox.innerHTML = `
      <strong>${f.name}</strong> • Project ID: <code>${f.projectId}</code> • Embedded ID: <code>${f.embeddedId}</code><br/>
      Palet: <code>${f.background}</code> / <code>${f.accent}</code> • Stil: <code>${f.style}</code> • Alt: <code>${f.bottomMode}</code>
    `;

    requestAnimationFrame(frame);
  }

  simFace.onchange = () => { idx = Number(simFace.value); };
  document.getElementById("btnLoadJson").onclick = () => document.getElementById("simJsonInput").click();
  document.getElementById("simJsonInput").onchange = e => {
    const file = e.target.files[0]; if (!file) return;
    const r = new FileReader();
    r.onload = () => {
      try {
        const parsed = JSON.parse(r.result);
        if (Array.isArray(parsed.faces) && parsed.faces.length) { collection = parsed; idx = 0; populate(); }
      } catch (_) {}
    };
    r.readAsText(file);
  };

  populate();
  requestAnimationFrame(frame);
})();
