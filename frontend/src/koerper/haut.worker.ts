// Rechnet die Haut abseits des Hauptfadens; die Seite bleibt bedienbar.
import { hautRechnen, puffer } from './haut';

self.onmessage = () => {
  const paket = hautRechnen();
  (self as unknown as Worker).postMessage(paket, puffer(paket));
};
