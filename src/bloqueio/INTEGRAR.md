# Integrar: Tela de bloqueio

A integração está junto com a do protetor de tela, em `../protetor/INTEGRAR.md` (instalação, testes, decisões e
página do app). Resumo do que é desta pasta:

- 75-macos.sh: `bash "$ARQ/bloqueio/instalar.sh" "$DESKTOP_USER"` (e `--remover` no bloco de remoção);
- 85-testes.sh: `teste_app "Tela de bloqueio" bloqueio/teste_bloqueio.py /usr/share/plasma/look-and-feel/org.pomar.bloqueio`
  e a checagem de `kscreenlockerrc [Greeter] Theme = org.pomar.bloqueio`;
- precisa de `python3-pyqt5.qtquick` só para o teste com QML (o mesmo pacote do protetor).
