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

## Skanning (uppskjutet från Fas 4)

- **Spara skannade bilder (Attachment-modell).** Skanningen fyller bara i
  formuläret idag; bilden arkiveras inte. Lägg till en Attachment-modell och
  koppla pump-/kvitto-/odometerbilder till tankningen om man vill kunna gå
  tillbaka och granska originalet.
- **Auto-fångstens trösklar** (skärpa/rörelse i `scanner.js`) är gissade och
  otestade på riktig hårdvara - justera efter test på telefon.

## Rimlighetskontroll av inmatade värden

- **Varna vid orimliga värden, baserat på historik.** När en tankning/utgift
  sparas (eller redan vid skanning), jämför mot bilens tidigare data och varna
  mjukt om något sticker ut:
  - **Odometer lägre än senaste** → kraftig varning (kräv bekräftelse), då det
    nästan alltid är ett misstag eller mätarbyte.
  - Orimlig **förbrukning** jämfört med bilens snitt (t.ex. > 2x eller < 0,3x).
  - Utstickande **literpris** eller **mängd** (större än tankens rimliga volym).
  - Orimligt stort **odometer-hopp** sedan förra tankningen.
  Visa som inline-varning man kan bekräfta - blockera inte hårt (kan vara
  legitimt: mätarbyte, släpkörning, dunktankning).

## Notiser via meddelandetjänster

- **Aktiva notiser när service-påminnelser förfaller** (kräver schemaläggare,
  som vi medvetet hållit borta hittills). Stöd för flera kanaler: e-post
  (SMTP/Lettermint enligt standardstacken), och push via t.ex. ntfy,
  Telegram, Pushover eller Discord-webhook. Konfigureras per användare/bil.
  Idag beräknas förfallostatus bara vid sidladdning (Fas 6) - detta lägger
  till utskick.

## Kvarvarande faser (se plan)

- **Fas 4** - Live-kameraskanning (pump, kvitto, odometer) via Claude Vision.
- **Fas 5** - QR-inloggning till specifik bil.
- **Fas 6** - Service-påminnelser (VehicleAlert).
