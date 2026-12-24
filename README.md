🇧🇷 Português · [🇺🇸 English](README.en.md)

# Pomar Protetor de Tela

Protetor de tela e tela de bloqueio como os do macOS: Paisagens, Fotos, Relógio, Mensagem e Cor, e a senha pedida na hora certa.

Faz parte do **[Pomar OS](https://github.com/Pomar-OS/pomar-os)**, que dá o jeito do Mac a qualquer computador com Ubuntu 24.04, principalmente aos Macs antigos. O desenvolvimento acontece no `pomar-os`; este repositório é uma cópia sincronizada a cada versão, para quem quer estudar ou reaproveitar só este programa.

![Protetor de Tela](https://raw.githubusercontent.com/Pomar-OS/pomar-os/main/docs/imagens/protetor-de-tela.webp)

## O que faz

- Paisagens: os papéis de parede do sistema em Ken Burns, com fusão entre eles
- Fotos de uma pasta: Ken Burns, Deslizar, Flutuar ou Mosaico
- Relógio grande e fino, Mensagem que atravessa a tela e Cor em degradês que giram
- Mostrar com relógio; Pré-visualizar no painel
- Iniciar quando inativo e Exigir senha com as mesmas escolhas do macOS
- Não abre durante vídeos (Chrome, VLC, mpv) nem com a sessão bloqueada
- Tela de bloqueio: relógio grande, papel de parede da mesa desfocado, foto e nome, senha em pílula que treme ao errar, bateria, Wi-Fi e Em Reprodução
- Leve: o vigia dorme o tempo que falta; o protetor é animado pela GPU

## Atalhos

| Atalho | O que faz |
|---|---|
| qualquer tecla ou movimento | fechar o protetor |
| Esc (no bloqueio) | esconder o campo de senha |
| Enter (no bloqueio) | desbloquear |

## Usar

O jeito mais simples é instalar o Pomar OS inteiro: veja o [guia de instalação](https://github.com/Pomar-OS/pomar-os/blob/main/docs/INSTALAR.md).

Para estudar ou rodar só este programa num Ubuntu 24.04 com KDE Plasma 5, o código está em `src/` (com `src/comum/`, a biblioteca comum dos apps). As dependências de cada app estão na etapa `75-macos.sh` do pomar-os.

Os nomes que aparecem na tela vêm do pacote de marca (`src/comum/marca.py`).

## Testes

Os arquivos `teste_*.py` rodam sem tela (`QT_QPA_PLATFORM=offscreen`), com dados e serviços falsos.

## Licença e autores

GPL-3.0. Criado por **Alan Grossi** e **Claude** (Anthropic), 2026.

