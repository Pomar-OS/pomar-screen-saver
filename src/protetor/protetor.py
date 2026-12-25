#!/usr/bin/env python3
"""Protetor de Tela, como no macOS: o Plasma 5.27 só tem o bloqueio; este programa põe um protetor antes dele.

Partes (um arquivo só, instalado como macbook-protetor):
- vigia (macbook-protetor vigiar, no início da sessão): espera o tempo de inatividade escolhido e abre o protetor.
  É leve: não fica testando a cada segundo. Pergunta ao KDE há quanto tempo não se mexe no computador
  (org.freedesktop.ScreenSaver.GetSessionIdleTime) e dorme exatamente o que falta. Não abre o protetor se algum
  programa pediu para a tela não apagar (vídeo no Chrome, VLC, mpv: org.freedesktop.ScreenSaver.Inhibit) nem
  se há uma janela em tela cheia com algo tocando.
- protetor (macbook-protetor --tela NOME): janela em tela cheia, em QML (QtQuick, desenhado pela GPU), uma por
  monitor. Qualquer tecla, clique ou movimento do mouse fecha. Se "Exigir senha" já venceu, bloqueia antes de
  fechar, para a mesa nunca aparecer sem senha.
- ajustes (macbook-protetor, sem argumentos): o painel "Protetor de Tela", com as miniaturas e as opções.

Coerência com o bloqueio do KDE: as opções daqui mandam também no kscreenlockerrc ([Daemon] Autolock e Timeout),
como rede de segurança (se o protetor falhar, o KDE bloqueia sozinho um pouco depois). Ver README.md.

Linha de comando: macbook-protetor [ajustes] | vigiar | iniciar | previa NOME | estado | parar | aplicar
"""
import json
import math
import os
import random
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

__version__ = '1.0.0'
SERVIDOR = os.environ.get('MACBOOK_PROTETOR_SERVIDOR') or 'macbook-protetor-' + str(os.getuid())   # testes trocam
AQUI = Path(__file__).resolve().parent

# Os protetores, na ordem do painel: (chave, nome visível)
PROTETORES = [
    ('paisagens', 'Paisagens'),
    ('fotos', 'Fotos'),
    ('relogio', 'Relógio'),
    ('mensagem', 'Mensagem'),
    ('cor', 'Cor'),
]
NOMES = dict(PROTETORES)
# Estilos do protetor Fotos
ESTILOS_FOTOS = [('kenburns', 'Ken Burns'), ('deslizar', 'Deslizar'), ('flutuar', 'Flutuar'), ('mosaico', 'Mosaico')]

# As escolhas do macOS (Ajustes > Tela de Bloqueio). Segundos; 0 = Nunca.
INATIVO = [(0, 'Nunca'), (60, '1 minuto'), (120, '2 minutos'), (300, '5 minutos'), (600, '10 minutos'),
           (1200, '20 minutos'), (1800, '30 minutos'), (3600, '1 hora')]
# "Exigir senha após o protetor de tela começar ou a tela ser desligada". Segundos; -1 = nunca exigir.
EXIGIR = [(0, 'Imediatamente'), (5, 'Após 5 segundos'), (60, 'Após 1 minuto'), (300, 'Após 5 minutos'),
          (900, 'Após 15 minutos'), (3600, 'Após 1 hora'), (28800, 'Após 8 horas'), (-1, 'Nunca')]

PADRAO = {
    'protetor': 'paisagens',
    'inativo': 1200,
    'exigir': 0,
    'relogio': False,
    'mensagem': '',
    'fotos_pasta': '~/Imagens',
    'fotos_estilo': 'kenburns',
}
# Sem protetor, a "tela desligada" do macOS: o KDE bloqueia este tempo depois (soma-se o "exigir")
TELA_DESLIGADA_MIN = 10
EXTENSOES = ('.jpg', '.jpeg', '.png', '.webp')


# ---------------------------------------------------------------- configuração
def dir_config():
    return Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')


def caminho_config():
    return Path(os.environ.get('MACBOOK_PROTETOR_CONFIG') or dir_config() / 'macbook-protetor.json')


def _valido(chave, v):
    if chave == 'protetor':
        return v in NOMES
    if chave == 'inativo':
        return v in dict(INATIVO)
    if chave == 'exigir':
        return v in dict(EXIGIR)
    if chave == 'relogio':
        return isinstance(v, bool)
    if chave == 'fotos_estilo':
        return v in dict(ESTILOS_FOTOS)
    if chave in ('mensagem', 'fotos_pasta'):
        return isinstance(v, str) and len(v) < 400
    return False


def ler_config():
    cfg = dict(PADRAO)
    try:
        d = json.loads(caminho_config().read_text(encoding='utf-8'))
    except (OSError, ValueError):
        d = {}
    if isinstance(d, dict):
        for k, v in d.items():
            if k in PADRAO and _valido(k, v):
                cfg[k] = v
    return cfg


def gravar_config(cfg):
    c = caminho_config()
    c.parent.mkdir(parents=True, exist_ok=True)
    limpo = {k: cfg.get(k, PADRAO[k]) for k in PADRAO if _valido(k, cfg.get(k, PADRAO[k]))}
    tmp = c.with_suffix('.tmp')
    tmp.write_text(json.dumps(limpo, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    os.replace(tmp, c)


# ---------------------------------------------------------------- regras (puras, testadas com relógio falso)
def proxima_acao(cfg, ocioso_s, inibido=False, bloqueado=False, protetor_ativo=False):
    """O que o vigia faz agora: ('dormir', segundos), ('iniciar', 0) ou ('parado', 0) (desligado).
    ocioso_s: segundos sem teclado e mouse. Nunca dorme menos de 2 s nem acorda à toa: dorme o que falta."""
    inativo = cfg.get('inativo', 0)
    if not inativo:
        return ('parado', 0)
    if bloqueado or protetor_ativo:
        return ('dormir', 60)          # o sinal de desbloqueio acorda antes; isto é só a garantia
    falta = inativo - ocioso_s
    if falta > 0.5:
        return ('dormir', max(2.0, falta))
    if inibido:
        return ('dormir', 30)          # um vídeo pediu para não apagar: confere de novo daqui a pouco
    return ('iniciar', 0)


def deve_bloquear(cfg, inicio, agora, previa=False):
    """Ao fechar o protetor: bloqueia se o "Exigir senha" já venceu (macOS). A prévia nunca bloqueia."""
    if previa:
        return False
    exigir = cfg.get('exigir', 0)
    if exigir < 0:
        return False
    return (agora - inicio) >= exigir


def politica_bloqueio(cfg):
    """Os valores do kscreenlockerrc [Daemon] que acompanham estas opções (rede de segurança do KDE).
    - Sem exigir senha: o KDE não bloqueia sozinho.
    - Com protetor: o KDE bloqueia depois do protetor + o maior entre "exigir" e 10 min (a tela já teria
      apagado no macOS). Assim o protetor aparece primeiro e, se ele falhar, o bloqueio vem do mesmo jeito.
    - Sem protetor: como a "tela desligada" do macOS, 10 min + "exigir"."""
    exigir = cfg.get('exigir', 0)
    if exigir < 0:
        return {'Autolock': False, 'Timeout': None}
    ex_min = math.ceil(exigir / 60)
    if cfg.get('inativo', 0):
        t = math.ceil(cfg['inativo'] / 60) + max(TELA_DESLIGADA_MIN, ex_min)
    else:
        t = TELA_DESLIGADA_MIN + ex_min
    return {'Autolock': True, 'Timeout': int(t)}


def ler_linha_monitor(linha):
    """Uma linha do dbus-monitor → ('Inhibit'|'UnInhibit', remetente) ou None."""
    if not linha.startswith('method call') or 'interface=org.freedesktop.ScreenSaver' not in linha:
        return None
    m = re.search(r'member=(Inhibit|UnInhibit)\b', linha)
    s = re.search(r'sender=(\S+)', linha)
    if not m or not s:
        return None
    return (m.group(1), s.group(1))


class Inibicoes:
    """Quem pediu para a tela não apagar, contado por remetente do D-Bus (o KDE não expõe essa lista)."""

    def __init__(self, vivo=None):
        self.contagem = {}
        self.vivo = vivo or (lambda remetente: True)

    def linha(self, texto):
        r = ler_linha_monitor(texto)
        if not r:
            return
        membro, quem = r
        if membro == 'Inhibit':
            self.contagem[quem] = self.contagem.get(quem, 0) + 1
        elif quem in self.contagem:
            self.contagem[quem] -= 1
            if self.contagem[quem] <= 0:
                del self.contagem[quem]

    def ativas(self):
        # quem fechou sem UnInhibit (o KDE também solta quando o programa sai): confere se ainda existe
        for quem in list(self.contagem):
            if not self.vivo(quem):
                del self.contagem[quem]
        return sum(self.contagem.values())


# ---------------------------------------------------------------- imagens
def _resolucao(nome):
    m = re.match(r'(\d+)x(\d+)', nome)
    return int(m.group(1)) * int(m.group(2)) if m else 0


def _melhor_arquivo(pasta, alvo=1440 * 900):
    """Numa pasta images/ de um pacote de papel de parede, o arquivo mais próximo (e não menor) da tela."""
    try:
        arqs = [a for a in os.listdir(pasta) if a.lower().endswith(EXTENSOES)]
    except OSError:
        return None
    if not arqs:
        return None
    maiores = sorted((a for a in arqs if _resolucao(a) >= alvo), key=_resolucao)
    escolha = maiores[0] if maiores else max(arqs, key=lambda a: (_resolucao(a), os.path.getsize(os.path.join(pasta, a))))
    return os.path.join(pasta, escolha)


def bases_papeis():
    b = os.environ.get('MACBOOK_PROTETOR_PAPEIS')
    if b:
        return [Path(x) for x in b.split(':')]
    return [Path.home() / '.local/share/wallpapers', Path('/usr/share/wallpapers')]


def imagens_paisagens(bases=None, alvo=1440 * 900):
    """As paisagens: o pacote do Pomar (Pomar-*) primeiro, depois o MacTahoe, depois o que houver.
    De cada pacote, a versão clara e a escura (são fotos diferentes do mesmo lugar)."""
    vistos, grupos = set(), ([], [], [])
    for base in bases or bases_papeis():
        try:
            pacotes = sorted(os.listdir(base))
        except OSError:
            continue
        for p in pacotes:
            if p in vistos:
                continue
            vistos.add(p)
            g = 0 if p.startswith('Pomar') else (1 if p.startswith('MacTahoe') else 2)
            for sub in ('images', 'images_dark'):
                a = _melhor_arquivo(os.path.join(base, p, 'contents', sub), alvo)
                if a:
                    grupos[g].append(a)
    r = grupos[0] + grupos[1]
    if not r:
        r = grupos[2]
    if not r:
        for d in ('/usr/share/backgrounds',):
            try:
                r += sorted(os.path.join(d, a) for a in os.listdir(d) if a.lower().endswith(EXTENSOES))
            except OSError:
                pass
    return r


def listar_fotos(pasta, limite=400, profundidade=3):
    """Fotos de uma pasta (e subpastas até 3 níveis), sem pastas ocultas. Para pastas enormes, uma amostra."""
    pasta = os.path.expanduser(pasta or '')
    if not pasta or not os.path.isdir(pasta):
        return []
    achadas = []
    raiz = pasta.rstrip('/').count('/')
    for d, subs, arqs in os.walk(pasta):
        if d.count('/') - raiz >= profundidade:
            subs[:] = []
        subs[:] = [s for s in subs if not s.startswith('.')]
        achadas += [os.path.join(d, a) for a in arqs if a.lower().endswith(EXTENSOES) and not a.startswith('.')]
        if len(achadas) > limite * 5:
            break
    random.shuffle(achadas)
    return achadas[:limite]


def nome_computador():
    try:
        r = subprocess.run(['hostnamectl', '--pretty'], capture_output=True, text=True, timeout=2)
        if r.stdout.strip():
            return r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return socket.gethostname()


def dados_protetor(nome, cfg, previa=False, semente=None):
    """O que o QML recebe (contextProperty "dados")."""
    imgs = imagens_paisagens()
    fotos = listar_fotos(cfg.get('fotos_pasta')) if nome == 'fotos' else []
    if nome == 'fotos' and not fotos:
        fotos = imgs                     # pasta vazia: mostra as paisagens no estilo escolhido
    rnd = random.Random(semente)
    imgs = imgs[:]
    rnd.shuffle(imgs)
    return {
        'protetor': nome,
        'imagens': ['file://' + a for a in imgs],
        'fotos': ['file://' + a for a in fotos],
        'estiloFotos': cfg.get('fotos_estilo', 'kenburns'),
        'mensagem': cfg.get('mensagem') or nome_computador(),
        'relogio': bool(cfg.get('relogio')) and nome != 'relogio',
        'previa': previa,
        'semente': rnd.randint(0, 1 << 30),
    }


# ---------------------------------------------------------------- D-Bus (só o necessário)
def _bus():
    from PyQt5.QtDBus import QDBusConnection
    return QDBusConnection.sessionBus()


def _iface(servico, caminho, interface):
    from PyQt5.QtDBus import QDBusInterface
    return QDBusInterface(servico, caminho, interface, _bus())


def ocioso_s():
    """Segundos sem uso. O KDE devolve milissegundos em GetSessionIdleTime (o mesmo do XScreenSaver)."""
    r = _iface('org.freedesktop.ScreenSaver', '/ScreenSaver', 'org.freedesktop.ScreenSaver').call('GetSessionIdleTime')
    a = r.arguments()
    if a and isinstance(a[0], int):
        return a[0] / 1000.0
    return _ocioso_xss()


def _ocioso_xss():
    try:
        import ctypes

        class Info(ctypes.Structure):
            _fields_ = [('window', ctypes.c_ulong), ('state', ctypes.c_int), ('kind', ctypes.c_int),
                        ('til_or_since', ctypes.c_ulong), ('idle', ctypes.c_ulong), ('event_mask', ctypes.c_ulong)]
        x11 = ctypes.CDLL('libX11.so.6')
        xss = ctypes.CDLL('libXss.so.1')
        x11.XOpenDisplay.restype = ctypes.c_void_p
        x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        x11.XDefaultRootWindow.restype = ctypes.c_ulong
        xss.XScreenSaverAllocInfo.restype = ctypes.POINTER(Info)
        d = x11.XOpenDisplay(None)
        if not d:
            return 0.0
        i = xss.XScreenSaverAllocInfo()
        xss.XScreenSaverQueryInfo(ctypes.c_void_p(d), x11.XDefaultRootWindow(ctypes.c_void_p(d)), i)
        v = i.contents.idle / 1000.0
        x11.XFree(i)
        x11.XCloseDisplay(ctypes.c_void_p(d))
        return v
    except (OSError, AttributeError):
        return 0.0


def sessao_bloqueada():
    a = _iface('org.freedesktop.ScreenSaver', '/ScreenSaver', 'org.freedesktop.ScreenSaver').call('GetActive').arguments()
    return bool(a and a[0])


def ouvir_bloqueio(funcao):
    """Chama funcao(bool) quando o bloqueio do KDE liga ou desliga (sinal ActiveChanged). Guarde o retorno."""
    from PyQt5.QtCore import QObject, pyqtSlot

    class Ouvinte(QObject):
        @pyqtSlot(bool)
        def mudou(self, ativo):
            funcao(bool(ativo))

    o = Ouvinte()
    _bus().connect('org.freedesktop.ScreenSaver', '/ScreenSaver', 'org.freedesktop.ScreenSaver', 'ActiveChanged',
                   o.mudou)
    return o


def bloquear():
    """Pede o bloqueio ao KDE (assíncrono: quem chama espera o ActiveChanged ou confere GetActive)."""
    i = _iface('org.freedesktop.ScreenSaver', '/ScreenSaver', 'org.freedesktop.ScreenSaver')
    i.asyncCall('Lock')


def algo_tocando():
    from PyQt5.QtDBus import QDBusMessage
    b = _bus()
    nomes = b.interface().registeredServiceNames().value() or []
    for n in nomes:
        if not n.startswith('org.mpris.MediaPlayer2.'):
            continue
        m = QDBusMessage.createMethodCall(n, '/org/mpris/MediaPlayer2', 'org.freedesktop.DBus.Properties', 'Get')
        m.setArguments(['org.mpris.MediaPlayer2.Player', 'PlaybackStatus'])
        r = b.call(m, timeout=800)
        a = r.arguments()
        v = a[0] if a else None
        v = getattr(v, 'variant', lambda: v)() if v is not None else None
        if str(v) == 'Playing':
            return True
    return False


def janela_tela_cheia():
    """A janela ativa está em tela cheia? (xprop; só consultado na hora de decidir)."""
    try:
        r = subprocess.run(['xprop', '-root', '_NET_ACTIVE_WINDOW'], capture_output=True, text=True, timeout=2)
        m = re.search(r'(0x[0-9a-f]+)', r.stdout)
        if not m or int(m.group(1), 16) == 0:
            return False
        r = subprocess.run(['xprop', '-id', m.group(1), '_NET_WM_STATE'], capture_output=True, text=True, timeout=2)
        return '_NET_WM_STATE_FULLSCREEN' in r.stdout
    except (OSError, subprocess.SubprocessError):
        return False


# ---------------------------------------------------------------- o kscreenlockerrc
def kwrite(grupo, chave, valor):
    exe = os.environ.get('MACBOOK_PROTETOR_KWRITE') or 'kwriteconfig5'
    args = [exe, '--file', 'kscreenlockerrc', '--group', grupo, '--key', chave]
    args += ['--delete'] if valor is None else (['--type', 'bool', 'true' if valor else 'false']
                                                 if isinstance(valor, bool) else ['--', str(valor)])
    try:
        subprocess.run(args, timeout=5, check=False, capture_output=True)
    except (OSError, subprocess.SubprocessError):
        pass


def aplicar(cfg=None):
    """Grava a política no kscreenlockerrc e avisa o kscreenlocker."""
    p = politica_bloqueio(cfg or ler_config())
    kwrite('Daemon', 'Autolock', p['Autolock'])
    if p['Timeout']:
        kwrite('Daemon', 'Timeout', p['Timeout'])
    if not os.environ.get('MACBOOK_PROTETOR_KWRITE'):
        try:
            _iface('org.freedesktop.ScreenSaver', '/ScreenSaver', 'org.kde.screensaver').call('configure')
        except Exception:
            pass
    return p


# ---------------------------------------------------------------- conversa com o vigia
def pedir(cmd, espera=1500):
    """Manda um comando ao vigia; devolve a resposta (str) ou None se ele não está rodando."""
    from PyQt5.QtNetwork import QLocalSocket
    s = QLocalSocket()
    s.connectToServer(SERVIDOR)
    if not s.waitForConnected(400):
        return None
    s.write((cmd + '\n').encode())
    s.flush()
    s.waitForBytesWritten(400)
    resp = b''
    if s.waitForReadyRead(espera):
        resp = bytes(s.readAll())
        while s.waitForReadyRead(150):
            resp += bytes(s.readAll())
    s.disconnectFromServer()
    return resp.decode(errors='replace').strip()


def comando_protetor(nome, previa=False):
    """Como abrir a janela do protetor: este mesmo programa com --tela."""
    exe = os.environ.get('MACBOOK_PROTETOR_EXE') or os.path.abspath(sys.argv[0] if sys.argv[0] else __file__)
    return [sys.executable, exe, '--tela', nome] + (['--previa'] if previa else [])


class Vigia:
    """O vigia da inatividade. Um temporizador de disparo único: dorme o que falta, nunca fica "batendo"."""

    def __init__(self, relogio=time.monotonic, ocioso=None, inibido=None, bloqueado=None, abrir=None):
        self.relogio = relogio
        self.ocioso = ocioso or ocioso_s
        self.inibido = inibido
        self.bloqueado = bloqueado or sessao_bloqueada
        self.abrir = abrir
        self.cfg = ler_config()
        self._mtime = self._ler_mtime()
        self.proc = None             # o protetor aberto
        self.inicio = None
        self.previa = False
        self.ultima = ('', 0)
        self.inib = Inibicoes(self._remetente_vivo)
        self.timer = None
        self.monitor = None

    # -- configuração recarregada quando o arquivo muda (conferido a cada despertar: um stat, nada mais)
    def _ler_mtime(self):
        try:
            return caminho_config().stat().st_mtime
        except OSError:
            return 0

    def recarregar(self, forcar=False):
        m = self._ler_mtime()
        if forcar or m != self._mtime:
            self._mtime = m
            self.cfg = ler_config()

    def _remetente_vivo(self, quem):
        try:
            return bool(_bus().interface().isServiceRegistered(quem).value())
        except Exception:
            return True

    def esta_inibido(self):
        if self.inibido:
            return self.inibido()
        if self.inib.ativas() > 0:
            return True
        return janela_tela_cheia() and algo_tocando()

    def _garantir_servidor(self):
        # se outro vigia, ao sair, apagou o soquete deste (troca na reinstalação), abre de novo
        srv = getattr(self, 'servidor', None)
        if srv is not None and srv.isListening() and not os.path.exists(srv.fullServerName()):
            from PyQt5.QtNetwork import QLocalServer
            srv.close()
            QLocalServer.removeServer(SERVIDOR)
            srv.listen(SERVIDOR)

    def decidir(self):
        """Uma decisão; devolve a ação (para os testes) e agenda a próxima."""
        self._garantir_servidor()
        self.recarregar()
        ativo = self.proc is not None
        try:
            bloq = self.bloqueado() if not ativo else False
        except Exception:
            bloq = False
        ocioso = self.ocioso() if not ativo and not bloq else 0
        acao = proxima_acao(self.cfg, ocioso, False, bloq, ativo)
        if acao[0] == 'iniciar' and self.esta_inibido():
            acao = proxima_acao(self.cfg, ocioso, True, bloq, ativo)
        self.ultima = acao
        if acao[0] == 'iniciar':
            self.iniciar()
        self._agendar(acao)
        return acao

    def _agendar(self, acao):
        if self.timer is None:
            return
        self.timer.stop()
        if acao[0] == 'dormir':
            self.timer.start(int(acao[1] * 1000))
        elif acao[0] == 'parado':
            self.timer.start(5 * 60 * 1000)     # desligado: só confere se o usuário ligou (ou recebe "recarregar")

    def iniciar(self, nome=None, previa=False):
        if self.proc is not None:
            return False
        nome = nome or self.cfg['protetor']
        self.inicio = self.relogio()
        self.previa = previa
        if self.abrir:                # testes
            self.proc = self.abrir(nome, previa)
            return True
        from PyQt5.QtCore import QProcess
        p = QProcess()
        p.setProcessChannelMode(QProcess.ForwardedChannels)
        cmd = comando_protetor(nome, previa)
        p.finished.connect(lambda cod, st: self.terminou(cod, st != QProcess.NormalExit))
        p.start(cmd[0], cmd[1:])
        self.proc = p
        return True

    def terminou(self, codigo=0, falhou=False):
        """O protetor fechou. Se caiu (falha) e a senha já era exigida, bloqueia: a mesa não fica exposta."""
        previa, inicio = self.previa, self.inicio
        self.proc = None
        self.inicio = None
        if (falhou or codigo not in (0, 3)) and inicio is not None and deve_bloquear(self.cfg, inicio, self.relogio(), previa):
            try:
                bloquear()
            except Exception:
                pass
        self.decidir()

    def parar(self):
        if self.proc is not None and hasattr(self.proc, 'terminate'):
            self.proc.terminate()

    def estado(self):
        try:
            oc = round(self.ocioso(), 1)
        except Exception:
            oc = None
        return {
            'vigia': 'rodando', 'protetor': self.cfg['protetor'], 'inativo': self.cfg['inativo'],
            'exigir': self.cfg['exigir'], 'relogio': self.cfg['relogio'], 'ocioso': oc,
            'ativo': self.proc is not None, 'inibicoes': self.inib.ativas(),
            'proxima': self.ultima[0], 'em': round(self.timer.remainingTime() / 1000) if self.timer else None,
        }

    # -- partes de verdade (fora dos testes)
    def ligar(self):
        from PyQt5.QtCore import QProcess, QTimer
        from PyQt5.QtNetwork import QLocalServer
        self.timer = QTimer()
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.decidir)
        # o bloqueio do KDE avisa quando trava e destrava: no destrave, recomeça a contar
        self._ouvinte = ouvir_bloqueio(self._ativo_mudou)
        # quem pede para a tela não apagar (o KDE não lista): o dbus-monitor só entrega essas chamadas
        if shutil.which('dbus-monitor'):
            self.monitor = QProcess()
            self.monitor.readyReadStandardOutput.connect(self._ler_monitor)
            self.monitor.start('dbus-monitor', ['--session',
                                                "type='method_call',interface='org.freedesktop.ScreenSaver',member='Inhibit'",
                                                "type='method_call',interface='org.freedesktop.ScreenSaver',member='UnInhibit'"])
        if pedir('estado', espera=500) is not None:
            print('macbook-protetor: outro vigia já está rodando', file=sys.stderr)
            return False
        QLocalServer.removeServer(SERVIDOR)
        self.servidor = QLocalServer()
        self.servidor.newConnection.connect(self._conexao)
        if not self.servidor.listen(SERVIDOR):
            print('macbook-protetor: outro vigia já está rodando', file=sys.stderr)
            return False
        QTimer.singleShot(3000, self.decidir)
        return True

    def _ativo_mudou(self, ativo):
        if not ativo:
            from PyQt5.QtCore import QTimer
            QTimer.singleShot(1000, self.decidir)

    def _ler_monitor(self):
        while self.monitor.canReadLine():
            self.inib.linha(bytes(self.monitor.readLine()).decode(errors='replace'))

    def _conexao(self):
        while self.servidor.hasPendingConnections():
            c = self.servidor.nextPendingConnection()
            c.readyRead.connect(lambda c=c: self._comando(c))

    def _comando(self, c):
        if not c.canReadLine():
            return
        partes = bytes(c.readLine()).decode(errors='replace').split()
        cmd = partes[0] if partes else ''
        if cmd == 'iniciar':
            self.recarregar(True)
            r = 'ok' if self.iniciar() else 'já aberto'
        elif cmd == 'previa' and len(partes) > 1 and partes[1] in NOMES:
            r = 'ok' if self.iniciar(partes[1], previa=True) else 'já aberto'
        elif cmd == 'parar':
            self.parar()
            r = 'ok'
        elif cmd == 'recarregar':
            self.recarregar(True)
            self.decidir()
            r = 'ok'
        elif cmd == 'estado':
            r = json.dumps(self.estado(), ensure_ascii=False)
        else:
            r = 'comando desconhecido'
        c.write((r + '\n').encode())
        c.flush()
        c.disconnectFromServer()


def vigiar():
    from PyQt5.QtCore import QCoreApplication
    app = QCoreApplication(sys.argv[:1])
    app.setApplicationName('macbook-protetor')
    v = Vigia()
    if not v.ligar():
        return 1
    import signal
    signal.signal(signal.SIGTERM, lambda *a: app.quit())
    signal.signal(signal.SIGINT, lambda *a: app.quit())
    from PyQt5.QtCore import QTimer
    t = QTimer()             # deixa o Python tratar os sinais (o laço do Qt não devolve o controle sozinho)
    t.start(2000)
    t.timeout.connect(lambda: None)
    r = app.exec_()
    v.parar()
    if v.monitor is not None:
        v.monitor.kill()
    return r


# ---------------------------------------------------------------- a janela do protetor
class Saida:
    """Fecha o protetor no primeiro sinal de vida, bloqueando antes se for o caso."""

    def __init__(self, app, cfg, previa, relogio=time.monotonic, bloquear_fn=None, bloqueado_fn=None):
        self.app, self.cfg, self.previa = app, cfg, previa
        self.relogio = relogio
        self.inicio = relogio()
        self.bloquear_fn = bloquear_fn or bloquear
        self.bloqueado_fn = bloqueado_fn or sessao_bloqueada
        self.saindo = False
        self.pos0 = None
        self.codigo = 0

    def acordou(self):
        if self.saindo:
            return
        self.saindo = True
        if deve_bloquear(self.cfg, self.inicio, self.relogio(), self.previa):
            try:
                self.bloquear_fn()
            except Exception:
                pass
            self._esperar_bloqueio(0)
        else:
            self.app.quit()

    def _esperar_bloqueio(self, n):
        # a janela só some depois que o bloqueio está na tela (até 5 s; depois disso, sai de qualquer jeito)
        from PyQt5.QtCore import QTimer
        try:
            pronto = self.bloqueado_fn()
        except Exception:
            pronto = True
        if pronto or n >= 25:
            if not pronto:
                subprocess.call(['loginctl', 'lock-session'], stderr=subprocess.DEVNULL)
            QTimer.singleShot(250, self.app.quit)
        else:
            QTimer.singleShot(200, lambda: self._esperar_bloqueio(n + 1))

    def bloqueou_por_fora(self, ativo):
        """O KDE bloqueou com o protetor aberto (o tempo de segurança venceu): o protetor sai de baixo."""
        if ativo:
            self.codigo = 3
            self.saindo = True
            self.app.quit()

    def evento(self, tipo, pos=None):
        """tipo: 'tecla', 'clique', 'roda' ou 'mover' (com pos)."""
        if self.relogio() - self.inicio < 0.8:     # ignora o que vem junto com a abertura
            if tipo == 'mover':
                self.pos0 = pos
            return
        if tipo == 'mover':
            if self.pos0 is None:
                self.pos0 = pos
                return
            if abs(pos[0] - self.pos0[0]) + abs(pos[1] - self.pos0[1]) < 14:
                return
        self.acordou()


def rodar_tela(nome, previa=False):
    from PyQt5.QtCore import QEvent, QObject, QUrl, Qt, QTimer
    from PyQt5.QtGui import QColor, QCursor, QGuiApplication
    from PyQt5.QtQuick import QQuickView
    os.environ.setdefault('QSG_RENDER_LOOP', 'basic')     # um só fio de desenho: mais leve na HD 3000
    app = QGuiApplication(sys.argv[:1])
    app.setApplicationName('macbook-protetor')
    app.setQuitOnLastWindowClosed(False)
    cfg = ler_config()
    saida = Saida(app, cfg, previa)

    class Filtro(QObject):
        def eventFilter(self, obj, ev):
            t = ev.type()
            if t == QEvent.KeyPress:
                saida.evento('tecla')
                return True
            if t in (QEvent.MouseButtonPress, QEvent.TouchBegin):
                saida.evento('clique')
                return True
            if t == QEvent.Wheel:
                saida.evento('roda')
                return True
            if t == QEvent.MouseMove:
                p = QCursor.pos()
                saida.evento('mover', (p.x(), p.y()))
            return False

    filtro = Filtro()
    app.installEventFilter(filtro)
    try:
        ouvinte = ouvir_bloqueio(saida.bloqueou_por_fora)  # noqa: F841 (precisa ficar vivo)
    except Exception:
        pass
    janelas = []
    for i, tela in enumerate(app.screens()):
        g = tela.geometry()
        v = QQuickView()
        v.setScreen(tela)
        v.setColor(QColor('black'))
        # por cima de tudo (barra, dock, notificações), sem passar pelo gerenciador de janelas
        v.setFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.X11BypassWindowManagerHint)
        v.setResizeMode(QQuickView.SizeRootObjectToView)
        v.setCursor(Qt.BlankCursor)
        v.rootContext().setContextProperty('dados', dados_protetor(nome, cfg, previa, semente=i * 7919 + int(time.time())))
        v.setSource(QUrl.fromLocalFile(str(pasta_qml() / 'Protetor.qml')))
        for e in v.errors():
            print('macbook-protetor:', e.toString(), file=sys.stderr)
        v.setGeometry(g)
        v.show()
        janelas.append(v)
    if not janelas or any(v.status() == QQuickView.Error for v in janelas):
        return 1
    # o teclado vem para cá (janela sem gerenciador: o Qt dá o foco direto) e volta se algo o tomar
    def focar():
        if not saida.saindo:
            janelas[0].requestActivate()
    QTimer.singleShot(100, focar)
    janelas[0].activeChanged.connect(lambda: QTimer.singleShot(300, focar) if not janelas[0].isActive() else None)
    print('pronto', flush=True)
    app.exec_()
    app.removeEventFilter(filtro)      # filtro Python no app: na faxina do fim do processo derruba o PyQt (SIGSEGV)
    for v in janelas:
        v.hide()
    return saida.codigo


def pasta_qml():
    for p in (AQUI / 'qml', Path('/usr/local/share/pomar/protetor/qml'), AQUI.parent / 'share/pomar/protetor/qml'):
        if (p / 'Protetor.qml').is_file():
            return p
    return AQUI / 'qml'


# ---------------------------------------------------------------- linha de comando
def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if a[:1] == ['--tela']:
        nome = a[1] if len(a) > 1 and a[1] in NOMES else ler_config()['protetor']
        return rodar_tela(nome, previa='--previa' in a)
    cmd = a[0] if a else 'ajustes'
    if cmd == 'vigiar':
        return vigiar()
    if cmd == 'aplicar':
        p = aplicar()
        print(f"kscreenlockerrc: Autolock={'true' if p['Autolock'] else 'false'}"
              + (f" Timeout={p['Timeout']}" if p['Timeout'] else ''))
        return 0
    if cmd == 'previa':     # a prévia abre direto (não bloqueia, não depende do vigia)
        nome = a[1] if len(a) > 1 else ler_config()['protetor']
        if nome not in NOMES:
            print('protetores: ' + ', '.join(NOMES), file=sys.stderr)
            return 2
        return rodar_tela(nome, previa=True)
    if cmd in ('iniciar', 'estado', 'parar', 'recarregar'):
        from PyQt5.QtCore import QCoreApplication
        _app = QCoreApplication(sys.argv[:1])  # noqa: F841 (o QLocalSocket precisa de uma aplicação)
        r = pedir(cmd)
        if r is not None:
            print(r)
            return 0
        # sem vigia
        if cmd == 'iniciar':
            c = comando_protetor(ler_config()['protetor'])
            os.execv(c[0], c)
        if cmd == 'estado':
            c = ler_config()
            print(json.dumps({'vigia': 'parado', **c}, ensure_ascii=False))
            return 0
        return 0
    if cmd in ('ajustes', '--ajustes'):
        import importlib.util
        for p in (AQUI / 'ajustes.py', Path('/usr/local/share/pomar/protetor/ajustes.py')):
            if p.is_file():
                spec = importlib.util.spec_from_file_location('protetor_ajustes', p)
                m = importlib.util.module_from_spec(spec)
                sys.modules['protetor_ajustes'] = m
                spec.loader.exec_module(m)
                return m.main()
        print('macbook-protetor: painel de ajustes não encontrado', file=sys.stderr)
        return 1
    if cmd in ('-h', '--help', 'ajuda'):
        print(__doc__)
        return 0
    print('uso: macbook-protetor [ajustes] | vigiar | iniciar | previa NOME | estado | parar | aplicar', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main())
