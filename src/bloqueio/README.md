# Tela de bloqueio (estilo macOS)

A tela de bloqueio do Pomar OS, no lugar da do Breeze, para o `kscreenlocker` do Plasma 5.27 (X11).
Igual à do macOS Sequoia/Tahoe:

- relógio grande no alto, com a data por extenso em cima ("quinta-feira, 24 de dezembro");
- o mesmo papel de parede da mesa por trás (o greeter lê `kscreenlockerrc [Greeter][Wallpaper]`, que o
  `macbook-fundo` mantém igual ao da mesa); quando o campo de senha aparece, o fundo fica desfocado e um pouco
  mais escuro, e volta a ficar nítido depois de 20 s sem uso;
- embaixo, a foto do usuário em círculo (a do KDE/AccountsService: `~/.face.icon`, `~/.face` ou
  `/var/lib/AccountsService/icons/<usuário>`; sem foto, o boneco cinza do macOS) e o nome completo da conta;
- o campo de senha em pílula translúcida, "Digite a Senha", com a seta de enviar, o símbolo do Caps Lock, o × de
  cancelar e, depois de três tentativas, o "?" da dica; senha errada: o campo treme, como no Mac;
- no canto superior direito, discretos: fonte de entrada (só com mais de um layout), bateria e Wi-Fi;
- Em Reprodução, com capa e controles, quando algo está tocando (qualquer player MPRIS);
- sem Desligar/Reiniciar/Mudar de Usuário: no macOS eles ficam na tela de início de sessão, não no bloqueio.

## Como funciona

O pacote `pacote/` é um "Look and Feel" do Plasma chamado `org.pomar.bloqueio` que **só tem** `contents/lockscreen/`.
O `instalar.sh` copia para `/usr/share/plasma/look-and-feel/org.pomar.bloqueio` e grava no usuário
`kscreenlockerrc [Greeter] Theme=org.pomar.bloqueio`. O kscreenlocker usa esse tema só para a tela de bloqueio;
o tema global continua o MacTahoe (claro/escuro), e o pacote do MacTahoe não é tocado.
Por que assim: trocar o tema global quebraria o modo claro/escuro (`macbook-aparencia` alterna o tema global) e
editar o pacote do MacTahoe seria desfeito a cada atualização dele. A chave `Theme` do greeter existe para isso.

Segurança (uma tela de bloqueio quebrada pode trancar o usuário do lado de fora):
- `Tela.qml` e as peças básicas só usam QtQuick e QtGraphicalEffects. Tudo que vem do Plasma (bateria, Wi-Fi,
  teclado, Caps Lock, Em Reprodução) está em `Loader`s: se um módulo faltar, só aquela parte some;
- o `instalar.sh` passa o QML pelo `qmllint` antes de ativar; com erro, não troca a tela;
- se o QML falhar ao carregar, o próprio `kscreenlocker_greet` usa o bloqueio embutido dele
  (`Failed to load lockscreen QML, falling back to built-in locker`): conferido na VM;
- para voltar à do tema global: `instalar.sh --remover <usuário>`.

API do greeter usada: `authenticator` (`tryUnlock`, `respond`, sinais `failed`, `succeeded`, `prompt`,
`promptForSecret`, `infoMessage`, `errorMessage`), `kscreenlocker_userName` (já vem com o nome completo),
`kscreenlocker_userImage`, `wallpaper` e `config` (`config.xml`, gravado em `[Greeter][LnF][General]`).

## Testes

- `python3 teste_bloqueio.py [pasta-do-pacote]`: sem tela; carrega o QML com um autenticador falso e confere o fluxo
  (acordar chama o PAM, a senha vai para `respond`, Enter antes do pedido espera o PAM, senha errada treme, limpa e
  tenta de novo, três erros mostram a dica, senha certa encerra, conta sem senha pede um clique, Esc esconde).
  Precisa de `python3-pyqt5.qtquick` (instalado pelo protetor de tela); sem ele, roda só a parte estática.
- `bash teste_desbloqueio_vm.sh <pasta-do-pacote> [pasta-das-capturas]` (só na VM de testes): sobe um Xvfb, cria um
  usuário temporário com senha aleatória, roda `kscreenlocker_greet --testing` (não bloqueia nada), digita a senha
  errada (tem de continuar bloqueado) e a certa (tem de desbloquear), e apaga o usuário no fim.
