# Integrar: Protetor de Tela e Tela de Bloqueio

Dois recursos que andam juntos, cada um na sua pasta:
- `scripts/remote/arquivos/bloqueio/` — a tela de bloqueio no estilo do macOS (pacote `org.pomar.bloqueio`);
- `scripts/remote/arquivos/protetor/` — o protetor de tela (`macbook-protetor`).

Fora dessas pastas nada foi alterado. A pasta `bloqueio/` tem um INTEGRAR.md curto que aponta para este.
Nomes visíveis: "Protetor de Tela" e "Tela de Bloqueio" são os nomes do próprio macOS em português; valem
para as duas marcas (pomar e apple), então não entram no pacote de marca.

## 1. Etapa de instalação (75-macos.sh)

Pacote novo (o protetor é QML desenhado pela GPU; ~1 MB). Acrescentar à linha `apt_i` do 75-macos.sh:

```
python3-pyqt5.qtquick
```

(O `protetor/instalar.sh` também instala se faltar; o `dbus-monitor` vem do `dbus-bin`, já presente.)

Depois de instalar os apps do macOS (antes do bloco "7) Aplica agora na sessão aberta"):

```bash
# Tela de bloqueio estilo macOS (só [Greeter] Theme do kscreenlocker; o tema global não muda)
bash "$ARQ/bloqueio/instalar.sh" "$DESKTOP_USER" || aviso "tela de bloqueio do Pomar não instalada (fica a do tema)"
# Protetor de Tela (vigia no início da sessão, painel, macbook-protetor iniciar|previa|estado)
bash "$ARQ/protetor/instalar.sh" "$DESKTOP_USER" || aviso "protetor de tela não instalado"
```

No bloco `--remover`:

```bash
  bash "$ARQ/protetor/instalar.sh" --remover "$DESKTOP_USER" || true
  bash "$ARQ/bloqueio/instalar.sh" --remover "$DESKTOP_USER" || true
```

Na linha do `py_compile` (linha ~149), acrescentar `protetor` à lista de `/usr/local/bin/macbook-{...}`.

Se o painel de Ajustes do sistema tiver um lugar para "Protetor de Tela" (no macOS: Ajustes ▸ Protetor de Tela, e
Ajustes ▸ Tela de Bloqueio para os tempos), o atalho é `macbook-protetor ajustes`
(`/usr/local/share/applications/macbook-protetor.desktop`).

Canto ativo "Iniciar Protetor de Tela" (outro recurso): chamar `macbook-protetor iniciar`.

## 2. Testes (85-testes.sh)

Na parte dos apps, com o `teste_app` que já existe:

```bash
teste_app "Protetor de Tela"     protetor/teste_protetor.py /usr/local/bin/macbook-protetor
teste_app "Tela de bloqueio"     bloqueio/teste_bloqueio.py /usr/share/plasma/look-and-feel/org.pomar.bloqueio
```

Checagens (na seção do sistema/sessão):

```bash
chk "Tela de bloqueio do Pomar ativa"   "[ \"\$(lerk kscreenlockerrc Greeter Theme)\" = org.pomar.bloqueio ] && [ -f /usr/share/plasma/look-and-feel/org.pomar.bloqueio/contents/lockscreen/LockScreen.qml ]"
chk "Vigia do protetor rodando"         "sess macbook-protetor estado | grep -q '\"vigia\": \"rodando\"'"
chk "Bloqueio do KDE segue o protetor"  "sess macbook-protetor aplicar | grep -q Autolock"
```

No teste da tela de bloqueio que já existe (o `loginctl lock-session "$SID"` perto do fim), logo depois do
`chk "[$modo] tela de bloqueio ativa"`, conferir que o QML do Pomar carregou (e não o reserva do greeter; o aviso vai para o diário do usuário, pelo
ksmserver — conferido na VM com um QML quebrado de propósito):

```bash
  chk "[$modo] bloqueio sem cair no reserva" "! sess journalctl --user --since '-30 s' --no-pager | grep -q 'falling back to built-in locker'"
  sess import -window root "$O/$modo/90-tela-de-bloqueio.png" 2>/dev/null   # o greeter do 5.27 deixa capturar
```

E, se quiser capturar os protetores (cada um ~6 s; fecha com uma tecla, a prévia nunca bloqueia):

```bash
for p in paisagens fotos relogio mensagem cor; do
  sess bash -c "macbook-protetor previa $p & sleep 6; import -window root $O/$modo/91-protetor-$p.png; xdotool key shift; wait" 2>/dev/null
done
```

## 3. docs/DECISOES.md

```
| 2026-12-24 | Tela de bloqueio própria como pacote Look and Feel `org.pomar.bloqueio` que só tem `lockscreen/`, ativado por `kscreenlockerrc [Greeter] Theme` | O kscreenlocker do 5.27 aceita um tema só para o bloqueio. Trocar o tema global quebraria o claro/escuro (`macbook-aparencia` alterna o MacTahoe) e editar o pacote do MacTahoe seria desfeito nas atualizações |
| 2026-12-24 | No QML do bloqueio, módulos do Plasma só dentro de Loaders; `qmllint` antes de ativar | Bloqueio quebrado tranca o usuário: se faltar um módulo, só some aquela parte (bateria, Wi-Fi, Em Reprodução); se o QML inteiro falhar, o greeter usa o bloqueio embutido (conferido) |
| 2026-12-24 | Sem Desligar/Reiniciar/Mudar de Usuário na tela de bloqueio | No macOS esses botões ficam na tela de início de sessão, não no bloqueio |
| 2026-12-24 | O campo de senha já aparece ao bloquear e some depois de 20 s sem uso | Como o macOS ao acordar do protetor; o Breeze exigia um toque a mais |
| 2026-12-24 | Protetor de tela próprio (`macbook-protetor`): vigia em QtCore + QtDBus, janela em QML (python3-pyqt5.qtquick) | O Plasma 5.27 não tem protetor. QML anima pela GPU (texturas prontas, sem redesenho pela CPU), leve na HD 3000; o vigia fica em ~30 MB e não importa QtWidgets nem QtQuick |
| 2026-12-24 | O vigia dorme exatamente o tempo que falta (GetSessionIdleTime do KDE, em ms), sem laço de consulta | Com 20 min, acorda no máximo a cada 20 min enquanto se usa o computador. Plano B: XScreenSaver por ctypes |
| 2026-12-24 | Inibições (vídeo) lidas por `dbus-monitor` filtrado em `org.freedesktop.ScreenSaver.Inhibit/UnInhibit` | O kscreenlocker guarda as inibições só para si (nem o PolicyAgent do PowerDevil as vê no 5.27, conferido); o filtro só entrega essas chamadas. Também não abre com janela em tela cheia tocando algo |
| 2026-12-24 | "Exigir senha" do protetor manda no `kscreenlockerrc [Daemon]`: Autolock e Timeout = protetor + max(10 min, exigir) | O protetor bloqueia ao fechar (macOS); o bloqueio automático do KDE fica como rede de segurança, sempre depois do protetor. "Nunca" desliga o Autolock |
| 2026-12-24 | Janela do protetor sem gerenciador de janelas (override-redirect) e sem "grab" de teclado | Fica por cima da barra, da Dock e das notificações; sem grab, o kscreenlocker consegue bloquear por cima a qualquer momento (com grab, o bloqueio falharia) |
| 2026-12-24 | Protetor Relógio próprio (hora fina e grande, data, troca de lugar a cada minuto), sem imitar o "hello" | Elegante e original; mudar de lugar evita marcar a tela |
```

## 4. scripts/publicar/apps.py

O Protetor de Tela é um app próprio (painel + protetores). Proposta:

```python
    dict(repo='pomar-screen-saver', nome='Protetor de Tela', en='Screen Saver', pagina='protetor-de-tela',
         papel='Protetor de Tela e Tela de Bloqueio', papel_en='Screen Saver and Lock Screen',
         fontes=['protetor', 'bloqueio'], bin='macbook-protetor',
         imagens=['protetor-de-tela', 'protetor-paisagens', 'tela-de-bloqueio'],
         resumo='Protetor de tela e tela de bloqueio como os do macOS: Paisagens, Fotos, Relógio, Mensagem e Cor, e a senha pedida na hora certa.',
         resumo_en='A screen saver and lock screen like the Mac ones: Landscapes, Photos, Clock, Message and Color, and the password asked at the right time.',
         itens=['Paisagens: os papéis de parede do sistema em Ken Burns, com fusão entre eles',
                'Fotos de uma pasta: Ken Burns, Deslizar, Flutuar ou Mosaico',
                'Relógio grande e fino, Mensagem que atravessa a tela e Cor em degradês que giram',
                'Mostrar com relógio; Pré-visualizar no painel',
                'Iniciar quando inativo e Exigir senha com as mesmas escolhas do macOS',
                'Não abre durante vídeos (Chrome, VLC, mpv) nem com a sessão bloqueada',
                'Tela de bloqueio: relógio grande, papel de parede da mesa desfocado, foto e nome, senha em pílula que treme ao errar, bateria, Wi-Fi e Em Reprodução',
                'Leve: o vigia dorme o tempo que falta; o protetor é animado pela GPU'],
         itens_en=['Landscapes: the system wallpapers with a Ken Burns effect and crossfades',
                   'Photos from a folder: Ken Burns, Sliding, Floating or Mosaic',
                   'A large thin Clock, a Message that drifts across the screen and Color with rotating gradients',
                   'Show with clock; Preview in the settings',
                   'Start when inactive and Require password with the same choices as macOS',
                   'Does not start during videos (Chrome, VLC, mpv) or when the session is locked',
                   'Lock screen: large clock, blurred desktop wallpaper, picture and name, a pill password field that shakes on a wrong password, battery, Wi-Fi and Now Playing',
                   'Light: the watcher sleeps exactly until it is needed; the saver is animated by the GPU'],
         atalhos=[('qualquer tecla ou movimento', 'fechar o protetor', 'dismiss the screen saver'),
                  ('Esc (no bloqueio)', 'esconder o campo de senha', 'hide the password field'),
                  ('Enter (no bloqueio)', 'desbloquear', 'unlock')]),
```

EQUIVALENCIAS (macOS → Pomar):

| pt | en |
|---|---|
| Ajustes ▸ Protetor de Tela → Protetor de Tela (`macbook-protetor`) | System Settings ▸ Screen Saver → Screen Saver (`macbook-protetor`) |
| Ajustes ▸ Tela de Bloqueio ▸ Iniciar Protetor de Tela / Exigir senha → mesmas opções no painel Protetor de Tela | System Settings ▸ Lock Screen ▸ Start Screen Saver / Require password → same options in the Screen Saver panel |
| Protetores Aéreos/Paisagens → Paisagens (papéis de parede do sistema em Ken Burns) | Aerial/Landscape savers → Landscapes (system wallpapers with Ken Burns) |
| Hello → Relógio (sem a letra cursiva do "hello") | Hello → Clock (without the "hello" script lettering) |
| Tela de bloqueio do macOS → tela de bloqueio do Pomar (kscreenlocker com tema próprio) | macOS lock screen → Pomar lock screen (kscreenlocker with its own theme) |
| Canto ativo "Iniciar Protetor de Tela" → `macbook-protetor iniciar` | Hot corner "Start Screen Saver" → `macbook-protetor iniciar` |
