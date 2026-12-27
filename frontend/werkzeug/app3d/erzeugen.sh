#!/usr/bin/env bash
# Baut die 3D-Figur fuer die Android-App und legt sie in deren Assets.
# Nach jeder Aenderung an Figur oder Koerpermodell laufen lassen, dann die
# Fitness-APK neu bauen. Aufruf aus beliebigem Ordner.
set -euo pipefail
hier="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ziel="${1:-$hier/../../../../saganta-apps/app-fitness-android/src/androidMain/assets/koerper3d}"
cd "$hier/../.."
APP3D_AUS=/tmp/fitness-app3d npx vite build --config werkzeug/app3d/vite.config.ts
mkdir -p "$ziel"
# Nur die Dateien dieses Baus im Ziel: alte Stände raus, bevor kopiert wird.
find "$ziel" -maxdepth 1 -type f -delete
cp /tmp/fitness-app3d/*.html /tmp/fitness-app3d/*.js /tmp/fitness-app3d/*.css "$ziel/"
du -sh "$ziel"
