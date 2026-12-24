#!/bin/bash
# Testa o desbloqueio (senha certa e errada) num X separado (Xvfb), com um usuário temporário apagado no fim.
# Não encosta na sessão de ninguém: o greeter roda em --testing (não bloqueia nada) no display :57.
# uso: teste-senha.sh <pasta-do-pacote> [pasta-de-capturas]
PKG=$1; CAP=${2:-/tmp}; U=pomarteste$$; D=:57; R=0
limpar(){ [ -n "${G:-}" ] && sudo -n pkill -u $U -f libexec/kscreenlocker_greet 2>/dev/null; kill $X 2>/dev/null
  sudo -n pkill -u $U 2>/dev/null; sleep 0.5; sudo -n userdel -r $U 2>/dev/null; sudo -n rm -rf /tmp/pkg-$U; rm -f /tmp/pw.$$; }
trap limpar EXIT
Xvfb $D -screen 0 1280x800x24 -ac -nolisten tcp >/dev/null 2>&1 & X=$!; sleep 1.5
sudo -n useradd -m -s /bin/bash -c "Maria Teste" $U || exit 2
umask 077; head -c 18 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' > /tmp/pw.$$
echo "$U:$(cat /tmp/pw.$$)" | sudo -n chpasswd || exit 2
sudo -n cp -r "$PKG" /tmp/pkg-$U && sudo -n chown -R $U /tmp/pkg-$U
rodada(){  # $1 senha, $2 rótulo; imprime o código de saída do greeter (124 = continuou aberto)
  sudo -n -u $U env DISPLAY=$D LANG=pt_BR.UTF-8 HOME=/home/$U dbus-run-session -- \
    timeout 30 /usr/lib/x86_64-linux-gnu/libexec/kscreenlocker_greet --testing --theme /tmp/pkg-$U > /tmp/greet-$2.log 2>&1 &
  G=$!; sleep 7
  DISPLAY=$D xdotool mousemove 600 400 click 1 mousemove 650 450; sleep 1
  DISPLAY=$D xdotool type --delay 30 "$1"; DISPLAY=$D import -window root "$CAP/senha-$2-digitada.png"
  DISPLAY=$D xdotool key Return
  for i in $(seq 1 40); do kill -0 $G 2>/dev/null || break; sleep 0.25; done
  if kill -0 $G 2>/dev/null; then DISPLAY=$D import -window root "$CAP/senha-$2-depois.png"
    sudo -n pkill -u $U -f libexec/kscreenlocker_greet; wait $G 2>/dev/null; echo 124; else wait $G; echo $?; fi
  G=
}
e=$(rodada "senha-errada-123" errada)
if [ "$e" = 124 ]; then echo "OK   senha errada: continuou bloqueado"; else echo "FALHA senha errada: o greeter saiu ($e)"; R=1; fi
c=$(rodada "$(cat /tmp/pw.$$)" certa)
if [ "$c" = 0 ]; then echo "OK   senha certa: desbloqueou"; else echo "FALHA senha certa: não desbloqueou ($c)"; R=1; fi
for l in errada certa; do grep -E "qml|QML|falling back" /tmp/greet-$l.log | grep -v VirtualKeyboard | sed "s/^/  [$l] /" | head -5; rm -f /tmp/greet-$l.log; done
exit $R
