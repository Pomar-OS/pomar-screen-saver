# Protetor de Tela (estilo macOS)

O Plasma 5.27 não tem protetor de tela, só o bloqueio. Este recurso põe um, como o do macOS, na frente do
bloqueio do KDE: depois de N minutos sem uso aparece o protetor; qualquer tecla, clique ou movimento o fecha;
se "Exigir senha" já venceu, a tela bloqueia antes de o protetor sumir (a mesa nunca aparece sem senha).

Protetores:
- **Paisagens**: os papéis de parede do sistema (pacote `Pomar-*` em `/usr/share/wallpapers` e
  `~/.local/share/wallpapers`, depois MacTahoe; sem eles, qualquer pacote ou `/usr/share/backgrounds`), com o
  efeito Ken Burns (zoom e deslize lentos) e fusão entre as imagens;
- **Fotos**: uma pasta escolhida (até 3 níveis de subpastas), nos estilos Ken Burns, Deslizar, Flutuar e Mosaico;
- **Relógio**: a hora grande e fina, a data embaixo, sobre um degradê escuro que muda devagar; troca de lugar a
  cada minuto (para a tela não marcar);
- **Mensagem**: um texto que atravessa a tela devagar (sem texto, o nome do computador);
- **Cor**: degradês que giram e mudam de tom lentamente.
- Opção **Mostrar com relógio** (hora e data discretas embaixo de qualquer protetor).

Opções, com as escolhas do macOS: "Iniciar Protetor de Tela quando inativo" (Nunca, 1, 2, 5, 10, 20, 30 min, 1 h)
e "Exigir senha após o protetor de tela começar ou a tela ser desligada" (Imediatamente, 5 s, 1 min, 5 min,
15 min, 1 h, 8 h, Nunca). Padrão: Paisagens, 20 minutos, Imediatamente.

## Peças

- `protetor.py` → `/usr/local/bin/macbook-protetor`:
  - `macbook-protetor` ou `ajustes`: o painel "Protetor de Tela" (`ajustes.py`), com a prévia grande, a grade de
    miniaturas e as opções; botão **Pré-visualizar**;
  - `vigiar`: o vigia, aberto no início da sessão (`macbook-protetor-vigia.desktop` em `~/.config/autostart`);
  - `iniciar`: abre o protetor agora (para o canto ativo "Iniciar Protetor de Tela"); vale o "Exigir senha";
  - `previa NOME`: abre um protetor só para ver (nunca bloqueia); NOME: paisagens, fotos, relogio, mensagem, cor;
  - `estado`: o estado do vigia em JSON (protetor, tempos, inatividade, inibições, próxima ação);
  - `parar`, `recarregar`, `aplicar` (grava a política de bloqueio no kscreenlockerrc).
- `qml/`: os protetores (QtQuick). Instalados em `/usr/local/share/pomar/protetor/qml/`.

## Leveza

- O vigia não fica testando a cada segundo: pergunta ao KDE há quanto tempo não se usa o computador
  (`org.freedesktop.ScreenSaver.GetSessionIdleTime`, o mesmo KIdleTime do bloqueio) e **dorme exatamente o que
  falta** (um temporizador de disparo único). Com 20 minutos, acorda no máximo a cada 20 minutos enquanto se usa
  o computador. Desligado, só confere a configuração a cada 5 minutos. Sem QtWidgets nem QtQuick: ~30 MB.
- O protetor só existe enquanto está na tela. É QML: o grafo de cena move texturas prontas pela GPU (nada é
  redesenhado pela CPU a cada quadro); as imagens são decodificadas no tamanho da tela, em segundo plano, no máximo
  duas por vez no Ken Burns; um só fio de desenho (`QSG_RENDER_LOOP=basic`).

## Quando não abrir

- Um programa pediu para a tela não apagar (`org.freedesktop.ScreenSaver.Inhibit`: vídeo no Chrome, VLC, mpv,
  `kde-inhibit --screenSaver`). O KDE não lista essas inibições, então o vigia acompanha as chamadas com um
  `dbus-monitor` filtrado só para `Inhibit`/`UnInhibit` e confere se quem pediu ainda existe.
- A janela ativa está em tela cheia e algo está tocando (MPRIS).
- A sessão já está bloqueada.

## Coerência com o bloqueio do KDE

O macOS junta protetor e senha; aqui as opções do painel mandam nos dois:
- o próprio protetor bloqueia ao fechar, se já passou o tempo de "Exigir senha" (e só fecha a janela depois que o
  bloqueio está na tela);
- se o protetor cair (falha), o vigia bloqueia no lugar dele, pela mesma regra;
- o `kscreenlockerrc [Daemon]` fica como rede de segurança: `Autolock=true` e
  `Timeout = protetor + max(10 min, exigir)` (sem protetor: 10 min + exigir, como a "tela desligada" do macOS).
  O protetor sempre aparece antes; se ele não abrir, o KDE bloqueia sozinho um pouco depois;
- "Exigir senha: Nunca" desliga o bloqueio automático do KDE (`Autolock=false`).
- Se o KDE bloquear com o protetor aberto, o protetor fecha sozinho por baixo do bloqueio.

## Testes

`python3 teste_protetor.py [caminho/do/protetor.py]`: sem tela, com relógio, inatividade, D-Bus e kwriteconfig5
falsos (regras do vigia, inibições, exigir senha, política do kscreenlockerrc, saída do protetor, busca de imagens
e fotos, linha de comando, QML de cada protetor e estilo, painel de ajustes).
