#!/usr/bin/env bash
#
# Constroi o "LogProfiler Console.app" a partir do codigo deste repositorio.
#
set -euo pipefail

APP_NAME="LogProfiler Console"
BUNDLE_ID="io.github.pedroakbar.logprofiler-console"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD="$ROOT/build"
DIST="$ROOT/dist"
APP="$DIST/$APP_NAME.app"

INSTALL=1
for arg in "$@"; do
  [ "$arg" = "--no-install" ] && INSTALL=0
done

say() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
die() { printf '\033[1;31merro:\033[0m %s\n' "$*" >&2; exit 1; }

[ "$(uname -s)" = "Darwin" ] || die "este build so roda no macOS"
command -v osacompile >/dev/null || die "osacompile nao encontrado"
[ -x /usr/bin/python3 ] || die "/usr/bin/python3 nao encontrado (instale o Command Line Tools)"

rm -rf "$BUILD" "$DIST"; mkdir -p "$BUILD" "$DIST"

say "compilando o applet"
osacompile -o "$APP" "$ROOT/app/LogProfilerConsole.applescript"

say "embutindo o analisador"
cp -R "$ROOT/logprofiler_console" "$APP/Contents/Resources/"
cp "$ROOT/app/analyze.py" "$APP/Contents/Resources/"
find "$APP/Contents/Resources" -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true

say "gerando o icone"
/usr/bin/python3 "$ROOT/tools/make_icon.py" "$BUILD/icon.png" >/dev/null
ICONSET="$BUILD/icon.iconset"; mkdir -p "$ICONSET"
for s in 16 32 64 128 256 512 1024; do
  sips -z $s $s "$BUILD/icon.png" --out "$ICONSET/icon_${s}x${s}.png" >/dev/null 2>&1
done
# nomes que o iconutil espera para as variantes @2x
cp "$ICONSET/icon_32x32.png"     "$ICONSET/icon_16x16@2x.png"
cp "$ICONSET/icon_64x64.png"     "$ICONSET/icon_32x32@2x.png"
cp "$ICONSET/icon_256x256.png"   "$ICONSET/icon_128x128@2x.png"
cp "$ICONSET/icon_512x512.png"   "$ICONSET/icon_256x256@2x.png"
cp "$ICONSET/icon_1024x1024.png" "$ICONSET/icon_512x512@2x.png"
rm -f "$ICONSET/icon_64x64.png" "$ICONSET/icon_1024x1024.png"
iconutil -c icns "$ICONSET" -o "$APP/Contents/Resources/applet.icns"

say "ajustando o Info.plist"
PLIST="$APP/Contents/Info.plist"
PB=/usr/libexec/PlistBuddy
# o applet do osacompile nao traz todas as chaves; Set falha se nao existir
plset() { # plset <chave> <tipo> <valor>
  $PB -c "Set :$1 $3" "$PLIST" 2>/dev/null || $PB -c "Add :$1 $2 $3" "$PLIST"
}
plset CFBundleName string "$APP_NAME"
plset CFBundleIdentifier string "$BUNDLE_ID"
plset CFBundleShortVersionString string 1.0.0
plset CFBundleVersion string 1.0.0
# aceitar .log em "Abrir com" e no arrastar-e-soltar
$PB -c "Add :CFBundleDocumentTypes array" "$PLIST" 2>/dev/null || true
$PB -c "Add :CFBundleDocumentTypes:0 dict" "$PLIST"
$PB -c "Add :CFBundleDocumentTypes:0:CFBundleTypeName string 'Log do AppServer'" "$PLIST"
$PB -c "Add :CFBundleDocumentTypes:0:CFBundleTypeRole string Viewer" "$PLIST"
$PB -c "Add :CFBundleDocumentTypes:0:LSHandlerRank string Alternate" "$PLIST"
$PB -c "Add :CFBundleDocumentTypes:0:LSItemContentTypes array" "$PLIST"
$PB -c "Add :CFBundleDocumentTypes:0:LSItemContentTypes:0 string public.log" "$PLIST"
$PB -c "Add :CFBundleDocumentTypes:0:LSItemContentTypes:1 string public.plain-text" "$PLIST"

say "assinando (ad-hoc)"
codesign --force --deep --sign - "$APP" >/dev/null 2>&1 || true

say "pronto: $APP"

if [ "$INSTALL" = "1" ]; then
  say "instalando em /Applications"
  rm -rf "/Applications/$APP_NAME.app"
  cp -R "$APP" /Applications/
  /System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister \
      -f "/Applications/$APP_NAME.app" 2>/dev/null || true
  say "instalado. arraste um console.log sobre o icone, ou abra pelo Spotlight"
fi
