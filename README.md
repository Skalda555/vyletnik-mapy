# Výletník – offline mapy

Mapové balíčky pro aplikaci Výletník. Soubory jsou v [posledním vydání](../../releases/latest); aplikace si je stahuje sama, seznam s velikostmi a otisky SHA-256 je v `katalog.json`.

- `mapa-*.mbtiles` – vektorová mapa celé ČR a jednotlivých krajů (schéma OpenMapTiles, zoom 0–14)
- `cesty-cr-*.zip` – data cest pro výpočet pěších tras (formát BRouter)

Vrstvy mapy mají samostatné vydání [vrstvy](../../releases/tag/vrstvy) s vlastním `katalog.json`:

- `teren-*.mbtiles` – stínování terénu
- `orto50-*.mbtiles` – historická ortofotomapa z 50. let
- `vrstevnice-*.mbtiles` – vrstevnice
- `ztm-*.mbtiles` – Základní topografická mapa ČR
- `ortofoto-*.mbtiles` – současné ortofoto
- `vm2-*.mbtiles`, `vm3-*.mbtiles` – II. a III. vojenské mapování, jen pro nekomerční použití

Složka [houby](houby) obsahuje `pocasi.json`: souhrn srážek a teplot ze stanic ČHMÚ pro houbařskou mapu, který se každý den sám obnovuje.

## Licence a zdroje

Mapy a cesty (`mapa-*`, `cesty-*`): © [přispěvatelé OpenStreetMap](https://www.openstreetmap.org/copyright), dostupná pod licencí [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Balíčky jsou z nich odvozené databáze a platí pro ně stejná licence.

Stínování terénu a vrstevnice (`teren-*`, `vrstevnice-*`): [ČÚZK](https://geoportal.cuzk.cz/), 2026 (DMR 5G), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.cs), upraveno.

Ortofoto z 50. let (`orto50-*`): Historická ortofotomapa © [CENIA](https://www.cenia.cz/) 2010 a © GEODIS Brno, spol. s r.o. 2010. Podkladové letecké snímky poskytl VGHMÚř Dobruška, © MO ČR 2009. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.cs), upraveno.

Topografická mapa a ortofoto (`ztm-*`, `ortofoto-*`): © [ČÚZK](https://geoportal.cuzk.gov.cz/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.cs), upraveno.

Počasí (`houby/pocasi.json`): [ČHMÚ](https://opendata.chmi.cz/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.cs), upraveno (součty a průměry za období).

Vojenská mapování (`vm2-*`, `vm3-*`): © MŽP ČR / CENIA / Laboratoř geoinformatiky FŽP UJEP, u II. vojenského mapování také Rakouský státní archiv / Válečný archiv Vídeň; upraveno. **Jen pro nekomerční použití, nejsou pod licencí Creative Commons.**

Schéma mapy: © [OpenMapTiles](https://openmaptiles.org/) (CC BY 4.0). Sestaveno nástroji [Planetiler](https://github.com/onthegomap/planetiler) a [BRouter](https://github.com/abrensch/brouter) z výřezu [Geofabrik](https://download.geofabrik.de/europe/czech-republic.html).

Mapy jsou bez záruky a v terénu neověřené.
