// Live-kameraskanner. Öppnar en helskärmsmodal, auto-fångar en skarp/stabil
// bild (med manuell fångst som fallback), POST:ar till endpoint och anropar
// onResult med JSON-svaret.
//
// OBS: getUserMedia kräver secure context (HTTPS eller localhost).
// Auto-fångstens trösklar är gissade och otestade på riktig hårdvara -
// manuell fångst fungerar oavsett.

const JM_SHARP_MIN = 80; // lägsta Laplace-varians (skärpa)
const JM_MOTION_MAX = 5; // högsta rörelse mellan stickprov
const JM_STABLE_FRAMES = 3; // antal stabila stickprov före auto-fångst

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
    <video playsinline autoplay muted style="max-width:100%;max-height:75vh;background:#000"></video>
    <div style="color:#fff;margin:.5rem;font-size:.9rem" id="jmScanStatus">Startar kamera...</div>
    <div style="display:flex;gap:.5rem">
      <button type="button" class="btn btn-light" id="jmScanCapture">Fånga nu</button>
      <button type="button" class="btn btn-outline-light" id="jmScanCancel">Avbryt</button>
    </div>`;
  document.body.appendChild(overlay);

  const video = overlay.querySelector("video");
  const status = overlay.querySelector("#jmScanStatus");
  const small = document.createElement("canvas");
  small.width = 160; small.height = 120;
  const sctx = small.getContext("2d", { willReadFrequently: true });

  let stream = null, timer = null, prevGray = null, stableCount = 0, capturing = false;

  function cleanup() {
    if (timer) clearInterval(timer);
    if (stream) stream.getTracks().forEach((t) => t.stop());
    overlay.remove();
  }

  async function capture() {
    if (capturing) return;
    capturing = true;
    if (timer) clearInterval(timer);
    status.textContent = "Analyserar...";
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

  function sample() {
    if (capturing || !video.videoWidth) return;
    sctx.drawImage(video, 0, 0, small.width, small.height);
    const img = sctx.getImageData(0, 0, small.width, small.height).data;
    const gray = new Float32Array(small.width * small.height);
    for (let i = 0; i < gray.length; i++) {
      gray[i] = 0.299 * img[i * 4] + 0.587 * img[i * 4 + 1] + 0.114 * img[i * 4 + 2];
    }
    const sharp = jmLaplacianVar(gray, small.width, small.height);
    let motion = 999;
    if (prevGray) {
      let s = 0;
      for (let i = 0; i < gray.length; i++) s += Math.abs(gray[i] - prevGray[i]);
      motion = s / gray.length;
    }
    prevGray = gray;
    if (sharp > JM_SHARP_MIN && motion < JM_MOTION_MAX) stableCount++;
    else stableCount = 0;
    status.textContent = `Rikta mot displayen (skärpa ${Math.round(sharp)})`;
    if (stableCount >= JM_STABLE_FRAMES) capture();
  }

  overlay.querySelector("#jmScanCapture").addEventListener("click", capture);
  overlay.querySelector("#jmScanCancel").addEventListener("click", cleanup);

  navigator.mediaDevices
    .getUserMedia({ video: { facingMode: { ideal: "environment" } }, audio: false })
    .then((s) => {
      stream = s;
      video.srcObject = s;
      status.textContent = "Rikta mot displayen...";
      timer = setInterval(sample, 400);
    })
    .catch((err) => {
      showToast("Kunde inte öppna kameran: " + err.message, "danger");
      cleanup();
    });
}
