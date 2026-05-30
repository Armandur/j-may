// Geolocation-hjälpare. Kräver secure context (HTTPS/localhost).

function jmGetLocation(onOk) {
  if (!navigator.geolocation) {
    showToast("Enheten saknar platsstöd", "danger");
    return;
  }
  navigator.geolocation.getCurrentPosition(
    (pos) => onOk(pos.coords.latitude, pos.coords.longitude, pos.coords.accuracy),
    (err) => showToast("Kunde inte hämta plats: " + err.message, "danger"),
    { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
  );
}

function jmFormatDistance(m) {
  return m < 1000 ? Math.round(m) + " m" : (m / 1000).toFixed(1) + " km";
}
