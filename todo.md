# Backlog - James May

Planerade funktioner och kända deferrals. Uppdateras i dialog.

## Stationer

- **Redigera stationens position genom att dra punkten på en karta.**
  Visa stationen som en markör på en karta (Leaflet + OSM-tiles) och låt
  användaren dra markören för att justera lat/lon. Spara via en
  uppdaterings-endpoint. Gäller både redigering av befintlig station och
  finjustering direkt efter att man hämtat GPS-position (GPS kan vara
  några tiotal meter fel).
- **OSM-matchning av stationer** (medvetet uppskjutet från Fas 3). Matcha
  sparade stationer mot OpenStreetMap (Overpass `amenity=fuel`) för att
  fylla i `osm_id` och kedja/märke automatiskt. Kolumnen `osm_id` finns
  redan i modellen. Paras lämpligen med kart-stödet ovan (samma Leaflet).

## Kvarvarande faser (se plan)

- **Fas 4** - Live-kameraskanning (pump, kvitto, odometer) via Claude Vision.
- **Fas 5** - QR-inloggning till specifik bil.
- **Fas 6** - Service-påminnelser (VehicleAlert).
