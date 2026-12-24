#!/usr/bin/env bash
# Protetor de Tela do Pomar OS (estilo macOS). Idempotente.
#   /usr/local/bin/macbook-protetor               vigia, protetor, painel e linha de comando
#   /usr/local/share/pomar/protetor/               ajustes.py e os QML dos protetores
#   /usr/local/share/applications/macbook-protetor.desktop   o painel "Protetor de Tela"
#   ~/.config/autostart/macbook-protetor-vigia.desktop       o vigia, no início da sessão
# Depois grava a política de bloqueio (kscreenlockerrc [Daemon]) que acompanha as opções.
# Uso (root): instalar.sh <usuário>        instalar.sh --remover <usuário>
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
remover=0; [ "${1:-}" = --remover ] && { remover=1; shift; }
U=${1:-${DESKTOP_USER:-}}
[ "$(id -u)" = 0 ] || { echo "ERRO: execute como root" >&2; exit 1; }
[ -n "$U" ] && UHOME=$(getent passwd "$U" | cut -d: -f6) || { echo "ERRO: informe o usuário" >&2; exit 1; }
G=$(id -gn "$U")
COMP=/usr/local/share/pomar/protetor
AUTO=$UHOME/.config/autostart/macbook-protetor-vigia.desktop

if [ $remover = 1 ]; then
  pkill -u "$U" -f 'macbook-protetor vigiar' 2>/dev/null || true
  rm -rf "$COMP" /usr/local/bin/macbook-protetor /usr/local/share/applications/macbook-protetor.desktop "$AUTO"
  echo "protetor: removido (o bloqueio automático do KDE fica como está em kscreenlockerrc)"
  exit 0
fi

# QtQuick para Python (as animações rodam na GPU pelo grafo de cena; ~1 MB)
python3 -c 'from PyQt5 import QtQuick' 2>/dev/null || \
  apt-get -o DPkg::Lock::Timeout=600 install -y --no-install-recommends python3-pyqt5.qtquick
command -v dbus-monitor >/dev/null || apt-get -o DPkg::Lock::Timeout=600 install -y --no-install-recommends dbus-bin

install -Dm755 "$AQUI/protetor.py" /usr/local/bin/macbook-protetor
install -Dm644 "$AQUI/ajustes.py" "$COMP/ajustes.py"
rm -rf "$COMP/qml"; install -d "$COMP/qml"
install -m644 "$AQUI"/qml/*.qml "$COMP/qml/"
install -Dm644 "$AQUI/macbook-protetor.desktop" /usr/local/share/applications/macbook-protetor.desktop
install -D -o "$U" -g "$G" -m644 "$AQUI/macbook-protetor-vigia.desktop" "$AUTO"
python3 -m py_compile /usr/local/bin/macbook-protetor "$COMP/ajustes.py"
rm -rf "$COMP/__pycache__" /usr/local/bin/__pycache__

# a política de bloqueio que acompanha as opções (sem sessão aberta, só grava; o KDE lê ao entrar)
runuser -u "$U" -- env HOME="$UHOME" XDG_CONFIG_HOME="$UHOME/.config" \
  DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u "$U")/bus" macbook-protetor aplicar || true

# vigia: se a sessão já está aberta, (re)inicia na hora (sem esperar o próximo login)
if [ -S "/run/user/$(id -u "$U")/bus" ] && pgrep -u "$U" -x plasmashell >/dev/null; then
  pkill -u "$U" -f 'macbook-protetor vigiar' 2>/dev/null || true
  for _ in $(seq 1 20); do pgrep -u "$U" -f 'macbook-protetor vigiar' >/dev/null || break; sleep 0.25; done
  P=$(pgrep -u "$U" -x plasmashell | head -1)
  AMB=(); while IFS= read -r -d '' kv; do
    case "${kv%%=*}" in DISPLAY|XAUTHORITY|DBUS_SESSION_BUS_ADDRESS|XDG_RUNTIME_DIR|LANG) AMB+=("$kv");; esac
  done < "/proc/$P/environ"
  runuser -u "$U" -- env HOME="$UHOME" "${AMB[@]}" setsid -f macbook-protetor vigiar >/dev/null 2>&1 || true
fi
echo "protetor: instalado para $U"
