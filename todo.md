# Backlog - J May

Planerade funktioner och kända deferrals. Uppdateras i dialog.

## Stationer

- ~~Redigera stationens position genom att dra punkten på en karta.~~
  GENOMFÖRD: Leaflet-karta med dragbar markör på lägg-till-formuläret och
  ny redigeringssida (`stations/edit.html`), `map.js`-hjälpare.
- **OSM-matchning av stationer** (medvetet uppskjutet från Fas 3). Matcha
  sparade stationer mot OpenStreetMap (Overpass `amenity=fuel`) för att
  fylla i `osm_id` och kedja/märke automatiskt. Kolumnen `osm_id` finns
  redan i modellen. Paras lämpligen med kart-stödet ovan (samma Leaflet).

## Skanning (uppskjutet från Fas 4)

- **Spara skannade bilder (Attachment-modell).** Skanningen fyller bara i
  formuläret idag; bilden arkiveras inte. Lägg till en Attachment-modell och
  koppla pump-/kvitto-/odometerbilder till tankningen om man vill kunna gå
  tillbaka och granska originalet.
- ~~Auto-fångstens trösklar~~ GENOMFÖRD: autofångsten är nu adaptiv och
  självkalibrerande (relativt kamerans brusgolv och skärpetopp), med en
  lås-indikator. Inga fasta trösklar att trimma; verifiera bara på telefon.
- **Skanna stationens prisskylt (reklamstolpen)** utan koppling till en
  tankning. Läs av de annonserade priserna per bränslegrad från pris-pylonen
  och spara som prisobservation på stationen (egen tabell, t.ex.
  StationPrice: station_id, fuel_sub_type/grad, pris, datum). Ger prishistorik
  per station och möjlighet att jämföra mackar - skilt från faktiska
  tankningar. Återanvänd vision (`/scan/auto` får ett nytt kind, eller eget
  läge) plus en koppling till vald/närmaste station.

## Rimlighetskontroll av inmatade värden

GENOMFÖRD (`app/services/validation.py`) för tankning, utgift och QR-snabb-
tankning: mjuka varningar med "spara ändå" för lägre odometer, stort odo-hopp,
avvikande förbrukning/mängd/pris.

## Admin

- **Admin-vy över alla bilar i systemet** (inte bara de knutna till eget
  konto). Lista alla fordon oavsett ägare/medlemskap, med ägare/förare och
  nyckeltal, och möjlighet att gå in på vilken bil som helst. (Admin ser
  redan alla bilar i `/vehicles` via `vehicles_for_user`, men en dedikerad
  admin-översikt - gärna under `/admin` - efterfrågas.)

## Notiser via meddelandetjänster

- **Aktiva notiser när service-påminnelser förfaller** (kräver schemaläggare,
  som vi medvetet hållit borta hittills). Stöd för flera kanaler: e-post
  (SMTP/Lettermint enligt standardstacken), och push via t.ex. ntfy,
  Telegram, Pushover eller Discord-webhook. Konfigureras per användare/bil.
  Idag beräknas förfallostatus bara vid sidladdning (Fas 6) - detta lägger
  till utskick.

(Alla planerade faser 0-6 är genomförda; punkterna ovan är förbättringar
ovanpå det.)
