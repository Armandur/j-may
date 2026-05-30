# Backlog - J May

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

## Skanning (uppskjutet från Fas 4)

- **Spara skannade bilder (Attachment-modell).** Skanningen fyller bara i
  formuläret idag; bilden arkiveras inte. Lägg till en Attachment-modell och
  koppla pump-/kvitto-/odometerbilder till tankningen om man vill kunna gå
  tillbaka och granska originalet.
- **Auto-fångstens trösklar** (skärpa/rörelse i `scanner.js`) är gissade och
  otestade på riktig hårdvara - justera efter test på telefon.

## Rimlighetskontroll av inmatade värden

GENOMFÖRD för tanknings- och utgiftsformulären (`app/services/validation.py`):
mjuka varningar med "spara ändå" för lägre odometer, stort odo-hopp, avvikande
förbrukning/mängd/pris. Kvar:
- **QR-flödets** snabbtankning (`/qr/fillup`) saknar ännu rimlighetskontrollen.

## Notiser via meddelandetjänster

- **Aktiva notiser när service-påminnelser förfaller** (kräver schemaläggare,
  som vi medvetet hållit borta hittills). Stöd för flera kanaler: e-post
  (SMTP/Lettermint enligt standardstacken), och push via t.ex. ntfy,
  Telegram, Pushover eller Discord-webhook. Konfigureras per användare/bil.
  Idag beräknas förfallostatus bara vid sidladdning (Fas 6) - detta lägger
  till utskick.

(Alla planerade faser 0-6 är genomförda; punkterna ovan är förbättringar
ovanpå det.)
