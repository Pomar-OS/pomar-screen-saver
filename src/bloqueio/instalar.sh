#!/usr/bin/env bash
# Tela de bloqueio do Pomar OS (estilo macOS) para o kscreenlocker do Plasma 5.27.
# Instala o pacote org.pomar.bloqueio (um "Look and Feel" que só tem a tela de bloqueio) e aponta o greeter
# para ele em ~/.config/kscreenlockerrc ([Greeter] Theme). O tema global (MacTahoe) não é tocado.
# Antes de ativar, confere o QML com o qmllint: se houver erro, não ativa (fica a tela anterior).
# Se ainda assim o QML falhar ao carregar, o kscreenlocker usa o bloqueio embutido dele: nunca tranca para fora.
# Uso (root): instalar.sh <usuário>        instalar.sh --remover <usuário>
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
ID=org.pomar.bloqueio
DEST=/usr/share/plasma/look-and-feel/$ID
remover=0; [ "${1:-}" = --remover ] && { remover=1; shift; }
U=${1:-${DESKTOP_USER:-}}
[ "$(id -u)" = 0 ] || { echo "ERRO: execute como root" >&2; exit 1; }
[ -n "$U" ] && UHOME=$(getent passwd "$U" | cut -d: -f6) || { echo "ERRO: informe o usuário" >&2; exit 1; }
kw(){ runuser -u "$U" -- env HOME="$UHOME" XDG_CONFIG_HOME="$UHOME/.config" kwriteconfig5 --file kscreenlockerrc "$@"; }
recarregar(){   # o kscreenlocker relê a configuração (só se a sessão estiver aberta)
  local uid; uid=$(id -u "$U")
  [ -S "/run/user/$uid/bus" ] || return 0
  runuser -u "$U" -- env DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" \
    qdbus org.freedesktop.ScreenSaver /ScreenSaver org.kde.screensaver.configure >/dev/null 2>&1 || true
}

if [ $remover = 1 ]; then
  kw --group Greeter --key Theme --delete
  rm -rf "$DEST"
  recarregar
  echo "bloqueio: removido (volta a tela de bloqueio do tema global)"
  exit 0
fi

# 1) conferir o QML antes de qualquer coisa
QL=$(ls /usr/lib/qt5/bin/qmllint 2>/dev/null || true)   # o /usr/bin/qmllint é o qtchooser, que pode não achar o Qt
if [ -n "$QL" ]; then
  if ! "$QL" "$AQUI"/pacote/contents/lockscreen/*.qml; then
    echo "AVISO: bloqueio: o qmllint achou erro no QML; a tela de bloqueio NÃO foi trocada" >&2
    exit 1
  fi
fi
python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$AQUI/pacote/metadata.json"

# 2) instalar o pacote (cópia limpa: sem restos de versões antigas)
rm -rf "$DEST.novo"
cp -r "$AQUI/pacote" "$DEST.novo"
find "$DEST.novo" -type d -exec chmod 755 {} +; find "$DEST.novo" -type f -exec chmod 644 {} +
rm -rf "$DEST"; mv "$DEST.novo" "$DEST"

# 3) apontar o greeter para ele; o papel de parede continua o do grupo [Greeter][Wallpaper] (o da mesa)
kw --group Greeter --key Theme "$ID"
kw --group Greeter --group LnF --group General --key mostrarEmReproducao true
recarregar
echo "bloqueio: $ID instalado e ativo para $U"
