#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="${1:-${VERSION:-0.1.0}}"
VERSION="${VERSION#v}"
PYTHON="${PYTHON:-python3}"

rm -rf build dist
(cd frontend && npm ci && npx nuxi generate)
"$PYTHON" -m pip install -r requirements.txt -r installer/requirements-build.txt
"$PYTHON" -m PyInstaller --noconfirm --clean --distpath dist --workpath build/pyinstaller installer/legend_guess.spec

APPDIR=build/LegendGuess.AppDir
mkdir -p "$APPDIR/usr/bin"
cp -r dist/LegendGuess/. "$APPDIR/usr/bin/"
cp installer/icon.png "$APPDIR/legend-guess.png"
cat > "$APPDIR/legend-guess.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Legend Guess
Comment=Guess the Mobile Legends hero in 20 questions
Exec=LegendGuess
Icon=legend-guess
Categories=Game;
Terminal=false
DESKTOP
cat > "$APPDIR/AppRun" <<'APPRUN'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/bin/LegendGuess" "$@"
APPRUN
chmod +x "$APPDIR/AppRun"

TOOL=build/appimagetool
if [ ! -x "$TOOL" ]; then
  curl -L -o "$TOOL" https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
  chmod +x "$TOOL"
fi
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$TOOL" "$APPDIR" "dist/LegendGuess-${VERSION}.AppImage"
echo "Built dist/LegendGuess-${VERSION}.AppImage"
