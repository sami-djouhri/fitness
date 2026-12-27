# Übungsbilder

Je Katalogübung ein Bildstreifen aus der 3D-Figur (16 Bilder à 256 px, WebP),
abgespielt hin und zurück: im Web per CSS (`.uebungsbild`), in der App Bild
für Bild. Die beteiligten Muskeln leuchten nach ihrem Anteil golden.

```bash
cd docker/fitness/frontend
npx vite build --config werkzeug/buehne/vite.config.ts          # Bühne nach /tmp/fitness-buehne
python3 -I werkzeug/uebungsbilder/auftrag.py public/uebungen /tmp/uebungsbilder-auftrag.json
nice -n 10 node werkzeug/uebungsbilder/rendern.mjs /tmp/fitness-buehne /tmp/uebungsbilder-auftrag.json public/uebungen
```

`rendern.mjs` rendert nur, was fehlt; nach einer Änderung an Figur oder
Bewegungen `--alle` anhängen. Gerendert wird mit Software-WebGL (SwiftShader),
auf host je Streifen 10 bis 30 s, der ganze Katalog also über eine Stunde.

Neue Katalogübung: `auftrag.py` und `rendern.mjs` laufen lassen, sonst
meldet `tests/test_uebungsbilder.py` die Lücke. Im Betrieb fiele sie nicht auf:
die Übung zeigte dann still die ungefärbte Figur ihres Musters.
