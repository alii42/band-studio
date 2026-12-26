(function () {
  const STORAGE_KEY = "band_studio_v8_designs_json";
  const W = 192, H = 490;
  const ARABIC = "٠١٢٣٤٥٦٧٨٩";

  const canvas = document.getElementById("bandCanvas");
  const ctx = canvas.getContext("2d");
  const faceSelect = document.getElementById("faceSelect");
  const layerListEl = document.getElementById("layerList");
  const propEditorEl = document.getElementById("propEditor");
  const statusBar = document.getElementById("statusBar");

  let collection = loadCollection();
  let faceIdx = 0;
  let selectedKey = "Hour";
  let dragging = false;
  let dragStart = { x: 0, y: 0 };
  const imgCache = new Map();

  function loadCollection() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (parsed && Array.isArray(parsed.faces) && parsed.faces.length) return parsed;
      }
    } catch (_) {}
    return JSON.parse(JSON.stringify(window.BAND_STUDIO_COLLECTION));
  }

  function face() { return collection.faces[faceIdx]; }
  function fmt(s) {
    return face().style === "arabic" ? String(s).replace(/\d/g, d => ARABIC[d]) : String(s);
  }

  function getLayers() {
    const f = face();
    const list = [];
    if (f.analog) {
      list.push({ key: "Analog", label: "Analog İbreler (Shape 27)", type: "analog" });
    } else {
      list.push({ key: "Hour", label: "Saat (0811)", type: "layout" });
      list.push({ key: "Minute", label: "Dakika (1011)", type: "layout" });
    }
    (f.customImages || []).forEach((ci, idx) => {
      list.push({ key: "img_" + idx, label: "Görsel: " + ci.name, type: "image", idx });
    });
    return list;
  }

  function drawV8Background(f) {
    ctx.fillStyle = f.background;
    ctx.fillRect(0, 0, W, H);
    const accent = f.accent;
    const name = f.name;

    ctx.save();
    if (name === "Orbit") {
      for (let k = 0; k < 4; k++) {
        ctx.strokeStyle = k ? "#32294e" : accent;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.ellipse(96, 155, 84 - k * 5, 97 - k * 5, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
    } else if (name === "Future") {
      ctx.strokeStyle = accent; ctx.lineWidth = 3;
      for (const x of [18, 174]) {
        for (const y of [62, 246]) {
          const dx = x === 18 ? 18 : -18, dy = y === 62 ? 18 : -18;
          ctx.beginPath(); ctx.moveTo(x + dx, y); ctx.lineTo(x, y); ctx.lineTo(x, y + dy); ctx.stroke();
        }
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
        const t = ((i * 6 - 90) * Math.PI) / 180;
        const r = i % 5 === 0 ? 69 : 76;
        ctx.strokeStyle = i % 5 === 0 ? accent : "#555555";
        ctx.lineWidth = i % 5 === 0 ? 2 : 1;
        ctx.beginPath();
        ctx.moveTo(96 + r * Math.cos(t), 150 + r * Math.sin(t));
        ctx.lineTo(96 + 82 * Math.cos(t), 150 + 82 * Math.sin(t));
        ctx.stroke();
      }
    } else if (name === "Editorial") {
      ctx.fillStyle = "#202020"; ctx.fillRect(12, 150, 168, 100);
      ctx.fillStyle = "#bd302b"; ctx.beginPath(); ctx.arc(20, 38, 4, 0, Math.PI * 2); ctx.fill();
    } else {
      ctx.strokeStyle = accent; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(32, 250); ctx.lineTo(160, 250); ctx.stroke();
    }

    // Battery & Steps boxes
    for (const [y, label] of [[266, "PIL %"], [350, "ADIM"]]) {
      if (name === "Terminal") {
        ctx.strokeStyle = "#315b40"; ctx.lineWidth = 1; ctx.strokeRect(20, y, 152, 76);
      } else if (name === "Editorial") {
        ctx.fillStyle = "#202020"; ctx.fillRect(20, y, 152, 76);
      } else if (name === "Future") {
        ctx.fillStyle = "#14242c"; ctx.strokeStyle = accent; ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(20, y + 12); ctx.lineTo(32, y); ctx.lineTo(172, y);
        ctx.lineTo(172, y + 64); ctx.lineTo(160, y + 76); ctx.lineTo(20, y + 76);
        ctx.closePath(); ctx.fill(); ctx.stroke();
      } else {
        ctx.fillStyle = "#202326";
        ctx.beginPath(); ctx.roundRect(24, y, 144, 76, 18); ctx.fill();
      }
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
    ctx.restore();
  }

  function drawHand(cx, cy, angleDeg, len, width, color) {
    const rad = ((angleDeg - 90) * Math.PI) / 180;
    ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(cx, cy);
    ctx.lineTo(cx + Math.cos(rad) * len, cy + Math.sin(rad) * len);
    ctx.stroke();
  }

  function draw() {
    const f = face();
    ctx.clearRect(0, 0, W, H);
    drawV8Background(f);

    if (f.analog) {
      const a = f.analog;
      const cx = a.x + a.width / 2, cy = a.y + a.height / 2;
      drawHand(cx, cy, a.hands.Hour.previewAngle, a.hands.Hour.length, a.hands.Hour.width, a.hands.Hour.color);
      drawHand(cx, cy, a.hands.Minute.previewAngle, a.hands.Minute.length, a.hands.Minute.width, a.hands.Minute.color);
      drawHand(cx, cy, a.hands.Second.previewAngle, a.hands.Second.length, a.hands.Second.width, a.hands.Second.color);
      if (selectedKey === "Analog") {
        ctx.strokeStyle = "#c5fa59"; ctx.setLineDash([4, 3]); ctx.strokeRect(a.x, a.y, a.width, a.height); ctx.setLineDash([]);
      }
    } else {
      for (const [k, sample] of [["Hour", "12"], ["Minute", "34"]]) {
        const ly = f.layouts[k];
        ctx.fillStyle = ly.colorOverride || f.accent;
        ctx.font = `700 ${ly.size}px sans-serif`;
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        const cx = ly.x + (ly.digits * ly.w) / 2;
        ctx.fillText(fmt(sample), cx, ly.y + ly.h / 2);
        if (selectedKey === k) {
          ctx.strokeStyle = "#c5fa59"; ctx.setLineDash([4, 3]);
          ctx.strokeRect(ly.x, ly.y, ly.w * ly.digits, ly.h);
          ctx.setLineDash([]);
        }
      }
    }

    // Battery & Steps sample values
    ctx.fillStyle = "#ffffff"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "700 32px sans-serif"; ctx.fillText(fmt("089"), 96, 318);
    ctx.font = "700 30px sans-serif"; ctx.fillText(fmt("06428"), 96, 404);

    ctx.fillStyle = f.accent;
    if (f.bottomMode === "heartRate") {
      ctx.font = "700 26px sans-serif"; ctx.fillText(fmt("072"), 133, 457);
    } else {
      ctx.font = "700 23px sans-serif"; ctx.fillText(fmt("25"), 60, 466); ctx.fillText(fmt("12"), 132, 466);
    }

    // Custom images
    (f.customImages || []).forEach((ci, idx) => {
      let im = imgCache.get(ci.dataUrl);
      if (!im) { im = new Image(); im.onload = draw; im.src = ci.dataUrl; imgCache.set(ci.dataUrl, im); }
      if (im.complete) ctx.drawImage(im, ci.x, ci.y, ci.w, ci.h);
      if (selectedKey === "img_" + idx) {
        ctx.strokeStyle = "#c5fa59"; ctx.setLineDash([3, 3]); ctx.strokeRect(ci.x, ci.y, ci.w, ci.h); ctx.setLineDash([]);
      }
    });
  }

  function populateFaces() {
    faceSelect.innerHTML = "";
    collection.faces.forEach((f, i) => {
      const o = document.createElement("option");
      o.value = i; o.textContent = `${f.id} • ${f.name}`;
      faceSelect.appendChild(o);
    });
    faceSelect.value = faceIdx;
  }

  function syncFaceFields() {
    const f = face();
    document.getElementById("fProjectId").value = f.projectId;
    document.getElementById("fEmbeddedId").value = f.embeddedId;
    document.getElementById("fBg").value = f.background;
    document.getElementById("fAccent").value = f.accent;
    document.getElementById("fStyle").value = f.style;
    document.getElementById("fBottom").value = f.bottomMode || "date";
  }

  function renderLayers() {
    layerListEl.innerHTML = "";
    const layers = getLayers();
    if (!layers.some(l => l.key === selectedKey) && layers.length) selectedKey = layers[0].key;
    layers.forEach(l => {
      const div = document.createElement("div");
      div.className = "layer-item" + (l.key === selectedKey ? " active" : "");
      div.innerHTML = `<span>${l.label}</span>` + (l.type === "image" ? `<button class="btn btn-danger" data-del="${l.idx}">×</button>` : "");
      div.onclick = (e) => {
        if (e.target.dataset.del !== undefined) {
          face().customImages.splice(Number(e.target.dataset.del), 1);
          selectedKey = getLayers()[0]?.key || "";
        } else {
          selectedKey = l.key;
        }
        renderLayers(); renderProps(); draw();
      };
      layerListEl.appendChild(div);
    });
  }

  function renderProps() {
    const f = face();
    if (selectedKey === "Analog" && f.analog) {
      const a = f.analog;
      propEditorEl.innerHTML = `
        <div class="grid-2">
          <div class="field"><label>X</label><input type="number" id="p_x" value="${a.x}" min="0" max="192" /></div>
          <div class="field"><label>Y</label><input type="number" id="p_y" value="${a.y}" min="0" max="490" /></div>
        </div>
        <div class="field"><label>Saat Uzunluk</label><input type="number" id="p_hl" value="${a.hands.Hour.length}" min="10" max="70" /></div>
        <div class="field"><label>Dakika Uzunluk</label><input type="number" id="p_ml" value="${a.hands.Minute.length}" min="10" max="70" /></div>
        <div class="field"><label>Saniye Uzunluk</label><input type="number" id="p_sl" value="${a.hands.Second.length}" min="10" max="72" /></div>
        <div class="field"><label>Saniye Rengi</label><input type="color" id="p_sc" value="${a.hands.Second.color}" /></div>
      `;
      const bind = (id, fn) => { document.getElementById(id).oninput = e => { fn(e.target.value); draw(); }; };
      bind("p_x", v => a.x = Number(v)); bind("p_y", v => a.y = Number(v));
      bind("p_hl", v => a.hands.Hour.length = Number(v));
      bind("p_ml", v => a.hands.Minute.length = Number(v));
      bind("p_sl", v => a.hands.Second.length = Number(v));
      bind("p_sc", v => a.hands.Second.color = v);
    } else if (f.layouts && f.layouts[selectedKey]) {
      const ly = f.layouts[selectedKey];
      propEditorEl.innerHTML = `
        <div class="grid-2">
          <div class="field"><label>X</label><input type="number" id="p_x" value="${ly.x}" min="0" max="192" /></div>
          <div class="field"><label>Y</label><input type="number" id="p_y" value="${ly.y}" min="0" max="490" /></div>
        </div>
        <div class="grid-2">
          <div class="field"><label>Hücre W</label><input type="number" id="p_w" value="${ly.w}" min="12" max="96" /></div>
          <div class="field"><label>Hücre H</label><input type="number" id="p_h" value="${ly.h}" min="12" max="140" /></div>
        </div>
        <div class="field"><label>Font Boyutu</label><input type="number" id="p_s" value="${ly.size}" min="12" max="110" /></div>
        <div class="field"><label>Value_Src</label><input type="text" value="${ly.src}" readonly /></div>
      `;
      const bind = (id, key) => { document.getElementById(id).oninput = e => { ly[key] = Number(e.target.value); draw(); }; };
      bind("p_x", "x"); bind("p_y", "y"); bind("p_w", "w"); bind("p_h", "h"); bind("p_s", "size");
    } else if (selectedKey.startsWith("img_")) {
      const ci = f.customImages[Number(selectedKey.split("_")[1])];
      propEditorEl.innerHTML = `
        <div class="grid-2">
          <div class="field"><label>X</label><input type="number" id="p_x" value="${ci.x}" /></div>
          <div class="field"><label>Y</label><input type="number" id="p_y" value="${ci.y}" /></div>
        </div>
        <div class="grid-2">
          <div class="field"><label>W</label><input type="number" id="p_w" value="${ci.w}" /></div>
          <div class="field"><label>H</label><input type="number" id="p_h" value="${ci.h}" /></div>
        </div>
      `;
      const bind = (id, key) => { document.getElementById(id).oninput = e => { ci[key] = Number(e.target.value); draw(); }; };
      bind("p_x", "x"); bind("p_y", "y"); bind("p_w", "w"); bind("p_h", "h");
    }
  }

  // Dragging on canvas
  function cpos(e) {
    const r = canvas.getBoundingClientRect();
    return { x: Math.round(((e.clientX - r.left) / r.width) * W), y: Math.round(((e.clientY - r.top) / r.height) * H) };
  }

  canvas.addEventListener("pointerdown", e => {
    dragging = true; dragStart = cpos(e); canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointermove", e => {
    if (!dragging) return;
    const p = cpos(e);
    const dx = p.x - dragStart.x, dy = p.y - dragStart.y;
    dragStart = p;
    const f = face();
    if (selectedKey === "Analog" && f.analog) {
      f.analog.x = Math.max(0, Math.min(W - f.analog.width, f.analog.x + dx));
      f.analog.y = Math.max(0, Math.min(H - f.analog.height, f.analog.y + dy));
      statusBar.textContent = `Analog: X=${f.analog.x}, Y=${f.analog.y}`;
    } else if (f.layouts && f.layouts[selectedKey]) {
      const ly = f.layouts[selectedKey];
      ly.x = Math.max(0, Math.min(W - ly.w * ly.digits, ly.x + dx));
      ly.y = Math.max(0, Math.min(H - ly.h, ly.y + dy));
      statusBar.textContent = `${selectedKey}: X=${ly.x}, Y=${ly.y}`;
    } else if (selectedKey.startsWith("img_")) {
      const ci = f.customImages[Number(selectedKey.split("_")[1])];
      ci.x = Math.max(0, Math.min(W - ci.w, ci.x + dx));
      ci.y = Math.max(0, Math.min(H - ci.h, ci.y + dy));
    }
    renderProps(); draw();
  });
  canvas.addEventListener("pointerup", () => { dragging = false; });

  faceSelect.onchange = () => { faceIdx = Number(faceSelect.value); syncFaceFields(); renderLayers(); renderProps(); draw(); };
  document.getElementById("fBg").oninput = e => { face().background = e.target.value; draw(); };
  document.getElementById("fAccent").oninput = e => { face().accent = e.target.value; draw(); };
  document.getElementById("fStyle").onchange = e => { face().style = e.target.value; draw(); };
  document.getElementById("fBottom").onchange = e => { face().bottomMode = e.target.value; draw(); };

  document.getElementById("btnImportImage").onclick = () => document.getElementById("imgFileInput").click();
  document.getElementById("imgFileInput").onchange = e => {
    const file = e.target.files[0]; if (!file) return;
    const r = new FileReader();
    r.onload = () => {
      face().customImages = face().customImages || [];
      face().customImages.push({ name: file.name.slice(0, 14), x: 64, y: 200, w: 64, h: 64, dataUrl: r.result });
      selectedKey = "img_" + (face().customImages.length - 1);
      renderLayers(); renderProps(); draw();
    };
    r.readAsDataURL(file);
  };

  document.getElementById("btnSaveLocal").onclick = () => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(collection));
    statusBar.textContent = "Yerel depoya kaydedildi.";
  };

  document.getElementById("btnExportJson").onclick = () => {
    const blob = new Blob([JSON.stringify(collection, null, 2)], { type: "application/json" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "designs.json"; a.click();
  };

  document.getElementById("btnImportJson").onclick = () => document.getElementById("jsonFileInput").click();
  document.getElementById("jsonFileInput").onchange = e => {
    const file = e.target.files[0]; if (!file) return;
    const r = new FileReader();
    r.onload = () => {
      try {
        const parsed = JSON.parse(r.result);
        if (!Array.isArray(parsed.faces)) throw new Error("faces dizisi eksik");
        collection = parsed; faceIdx = 0;
        populateFaces(); syncFaceFields(); renderLayers(); renderProps(); draw();
        statusBar.textContent = `${parsed.faces.length} kadran yüklendi.`;
      } catch (err) { statusBar.textContent = "Hata: " + err.message; }
    };
    r.readAsText(file);
  };

  document.getElementById("btnExportFprj").onclick = () => {
    const f = face();
    const lines = [
      `<?xml version='1.0' encoding='utf-8'?>`,
      `<FaceProject DeviceType="9" Id="${f.projectId}">`,
      `  <Screen Title="${f.name}" Bitmap="preview.png">`,
      `    <Widget Shape="30" Name="Background" Bitmap="bg.png" X="0" Y="0" Width="192" Height="490" Alpha="255" Visible_Src="0" />`
    ];
    if (f.analog) {
      const a = f.analog;
      lines.push(`    <Widget Shape="27" Name="Analog" X="${a.x}" Y="${a.y}" Width="${a.width}" Height="${a.height}" Alpha="255" Visible_Src="0" HourHandCorrection_En="0" MinuteHandCorrection_En="0" Background_ImageName="" BgImage_rotate_xc="0" BgImage_rotate_yc="0" HourHand_ImageName="HourHand.png" HourImage_rotate_xc="${a.pivotX}" HourImage_rotate_yc="${a.pivotY}" MinuteHand_Image="MinuteHand.png" MinuteImage_rotate_xc="${a.pivotX}" MinuteImage_rotate_yc="${a.pivotY}" SecondHand_Image="SecondHand.png" SecondImage_rotate_xc="${a.pivotX}" SecondImage_rotate_yc="${a.pivotY}" />`);
    } else {
      for (const k of ["Hour", "Minute"]) {
        const ly = f.layouts[k];
        const cx = ly.x + Math.floor((ly.digits * ly.w) / 2);
        const list = Array.from({ length: 10 }, (_, n) => `${k}_${n}.png`).join("|");
        lines.push(`    <Widget Shape="32" Name="${k}" BitmapList="${list}" X="${cx}" Y="${ly.y}" Width="${ly.w}" Height="${ly.h}" Alpha="255" Visible_Src="0" Digits="${ly.digits}" Alignment="0" Value_Src="${ly.src}" Spacing="0" Blanking="0" />`);
      }
    }
    lines.push(`  </Screen>`, `</FaceProject>`);
    const blob = new Blob([lines.join("\n")], { type: "application/xml" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `${f.name.toLowerCase()}.fprj`; a.click();
  };

  populateFaces(); syncFaceFields(); renderLayers(); renderProps(); draw();
})();
