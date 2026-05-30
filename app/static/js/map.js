// Leaflet-karta med en dragbar markör för att sätta/justera en position.
// Använder en CSS-divIcon (ingen ikonbild behövs). Tiles från OpenStreetMap.
//
// jmStationMap(elId, lat, lon, onMove) -> { setPosition(lat, lon) }
//   onMove(lat, lon) anropas när markören placeras eller dras.

function jmStationMap(elId, lat, lon, onMove, opts = {}) {
  const hasPos = lat != null && lon != null && !(lat === 0 && lon === 0);
  // Startvy: markörens position om satt, annars opts.center (utan markör),
  // annars mitt i Sverige.
  let start = [62.0, 15.0], zoom = 4;
  if (hasPos) { start = [lat, lon]; zoom = 15; }
  else if (opts.center) { start = opts.center; zoom = opts.zoom || 13; }
  const map = L.map(elId).setView(start, zoom);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "© OpenStreetMap",
  }).addTo(map);

  const icon = L.divIcon({ className: "jm-pin", iconSize: [20, 20], iconAnchor: [10, 10] });
  let marker = null;

  function place(la, lo, notify = true) {
    if (marker) {
      marker.setLatLng([la, lo]);
    } else {
      marker = L.marker([la, lo], { draggable: true, icon }).addTo(map);
      marker.on("dragend", () => {
        const p = marker.getLatLng();
        onMove(p.lat, p.lng);
      });
    }
    if (notify) onMove(la, lo);
  }

  if (hasPos) place(lat, lon, false);
  map.on("click", (e) => place(e.latlng.lat, e.latlng.lng));

  // Säkerställ korrekt rendering om kartan låg i en dold container.
  setTimeout(() => map.invalidateSize(), 200);

  return {
    setPosition(la, lo) {
      place(la, lo);
      map.setView([la, lo], 16);
    },
  };
}
