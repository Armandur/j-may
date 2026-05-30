// Live-kameraskanner med ADAPTIV autofångst. Öppnar en helskärmsmodal, känner
// av när bilden är stabil och skarp (relativt kamerans egen brus-/skärpenivå -
// inga fasta trösklar) och fångar då automatiskt. Manuell "Fånga nu" finns kvar.
//
// Adaptiv logik per stickprov (~150 ms) på en nedskalad gråskalebild:
//   - motionFloor = lägsta rörelsen i ett glidande fönster (kamerans "stilla"-nivå)
//   - sharpPeak   = högsta skärpan (Laplace-varians) i fönstret
//   - "bra" frame = rörelse nära golvet OCH skärpa nära toppen
//   - håller en "bra" serie i HOLD stickprov i rad -> lås och fånga
//
// OBS: getUserMedia kräver secure context (HTTPS eller localhost).

const JM_SAMPLE_MS = 150;
const JM_WINDOW = 20; // stickprov i glidande fönster (~3 s)
const JM_MIN_SAMPLES = 6; // uppvärmning innan lås tillåts
// Generösa värden så man inte behöver hålla helt stilla - ett kort, någorlunda
// stadigt ögonblick räcker.
const JM_STABLE_K = 4.0; // rörelse < golv * K (+ epsilon)
const JM_STABLE_EPS = 4.0;
const JM_SHARP_FRAC = 0.78; // skärpa >= topp * frac
const JM_HOLD = 2; // antal bra stickprov i rad för lås (~300 ms)

function jmLaplacianVar(gray, w, h) {
  let sum = 0, sumSq = 0, n = 0;
  for (let y = 1; y < h - 1; y++) {
    for (let x = 1; x < w - 1; x++) {
      const i = y * w + x;
      const v = gray[i - w] + gray[i + w] + gray[i - 1] + gray[i + 1] - 4 * gray[i];
      sum += v; sumSq += v * v; n++;
    }
  }
  const mean = sum / n;
  return sumSq / n - mean * mean;
}

function jmScan(endpoint, onResult) {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    showToast("Kameran kräver HTTPS (eller localhost) - se README", "danger");
    return;
  }

  const overlay = document.createElement("div");
  overlay.style.cssText =
    "position:fixed;inset:0;z-index:1090;background:#000;display:flex;flex-direction:column;align-items:center;justify-content:center";
  overlay.innerHTML = `
    <video playsinline autoplay muted style="max-width:100%;max-height:70vh;background:#000"></video>
    <div style="width:min(90%,420px);margin:.5rem 0">
      <div id="jmScanStatus" style="color:#fff;font-size:.9rem;margin-bottom:.25rem">Startar kamera...</div>
      <div style="height:8px;background:#444;border-radius:4px;overflow:hidden">
        <div id="jmScanBar" style="height:100%;width:0%;background:#ffc107;transition:width .12s,background .2s"></div>
      </div>
    </div>
    <div style="display:flex;gap:.5rem">
      <button type="button" class="btn btn-light" id="jmScanCapture">Fånga nu</button>
      <button type="button" class="btn btn-outline-light" id="jmScanCancel">Avbryt</button>
    </div>`;
  document.body.appendChild(overlay);

  const video = overlay.querySelector("video");
  const status = overlay.querySelector("#jmScanStatus");
  const bar = overlay.querySelector("#jmScanBar");
  const small = document.createElement("canvas");
  small.width = 160; small.height = 120;
  const sctx = small.getContext("2d", { willReadFrequently: true });

  let stream = null, timer = null, prevGray = null, capturing = false;
  let hold = 0, samples = 0;
  const motionHist = [], sharpHist = [];

  function setStatus(text, pct, color) {
    status.textContent = text;
    if (pct != null) bar.style.width = Math.round(pct) + "%";
    if (color) bar.style.background = color;
  }

  function cleanup() {
    if (timer) clearInterval(timer);
    if (stream) stream.getTracks().forEach((t) => t.stop());
    overlay.remove();
  }

  async function capture(auto) {
    if (capturing) return;
    capturing = true;
    if (timer) clearInterval(timer);
    setStatus(auto ? "Låst - analyserar..." : "Analyserar...", 100, "#198754");
    const w = video.videoWidth, h = video.videoHeight;
    const scale = Math.min(1, 1280 / Math.max(w, h));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(w * scale); canvas.height = Math.round(h * scale);
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(async (blob) => {
      const fd = new FormData();
      fd.append("image", blob, "scan.jpg");
      fd.append("csrf_token", window.JM_CSRF);
      let res;
      try {
        res = await fetch(endpoint, { method: "POST", body: fd });
      } catch (e) {
        showToast("Nätverksfel vid skanning", "danger");
        cleanup();
        return;
      }
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        showToast(data.error || "Skanning misslyckades", "danger");
        cleanup();
        return;
      }
      cleanup();
      onResult(data);
    }, "image/jpeg", 0.9);
  }

  function pushHist(arr, v) {
    arr.push(v);
    if (arr.length > JM_WINDOW) arr.shift();
  }

  function sample() {
    if (capturing || !video.videoWidth) return;
    sctx.drawImage(video, 0, 0, small.width, small.height);
    const img = sctx.getImageData(0, 0, small.width, small.height).data;
    const gray = new Float32Array(small.width * small.height);
    for (let i = 0; i < gray.length; i++) {
      gray[i] = 0.299 * img[i * 4] + 0.587 * img[i * 4 + 1] + 0.114 * img[i * 4 + 2];
    }
    const sharp = jmLaplacianVar(gray, small.width, small.height);
    let motion = Infinity;
    if (prevGray) {
      let s = 0;
      for (let i = 0; i < gray.length; i++) s += Math.abs(gray[i] - prevGray[i]);
      motion = s / gray.length;
    }
    prevGray = gray;
    samples++;
    pushHist(sharpHist, sharp);
    if (motion !== Infinity) pushHist(motionHist, motion);

    if (samples < JM_MIN_SAMPLES || motion === Infinity) {
      setStatus("Riktar in...", (samples / JM_MIN_SAMPLES) * 20, "#ffc107");
      return;
    }

    const floor = Math.min(...motionHist);
    const peak = Math.max(...sharpHist);
    const stable = motion < floor * JM_STABLE_K + JM_STABLE_EPS;
    const sharpEnough = sharp >= peak * JM_SHARP_FRAC;

    if (stable && sharpEnough) {
      hold++;
      if (hold >= JM_HOLD) { capture(true); return; }
      setStatus("Håll stilla...", 40 + (hold / JM_HOLD) * 60, "#0dcaf0");
    } else {
      hold = 0;
      setStatus(stable ? "Söker skärpa..." : "Håll stilla mot displayen...", 25, "#ffc107");
    }
  }

  overlay.querySelector("#jmScanCapture").addEventListener("click", () => capture(false));
  overlay.querySelector("#jmScanCancel").addEventListener("click", cleanup);

  navigator.mediaDevices
    .getUserMedia({ video: { facingMode: { ideal: "environment" } }, audio: false })
    .then((s) => {
      stream = s;
      video.srcObject = s;
      setStatus("Rikta mot displayen...", 0, "#ffc107");
      timer = setInterval(sample, JM_SAMPLE_MS);
    })
    .catch((err) => {
      showToast("Kunde inte öppna kameran: " + err.message, "danger");
      cleanup();
    });
}
