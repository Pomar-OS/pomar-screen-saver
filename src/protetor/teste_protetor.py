#!/usr/bin/env python3
"""Testes do Protetor de Tela, sem tela (offscreen), com relógio, inatividade, D-Bus e kwriteconfig5 falsos.
Nunca toca na configuração real: HOME e XDG_CONFIG_HOME vão para uma pasta temporária.
Uso: python3 teste_protetor.py [caminho/do/protetor.py]     SO=trecho filtra os casos."""
import json
import os
import subprocess
import sys
import tempfile
import traceback
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

BASE = Path(tempfile.mkdtemp(prefix='teste-protetor-'))
LOG_KW = BASE / 'kwrite.log'
FALSO_KW = BASE / 'kwriteconfig5'
FALSO_KW.write_text('#!/bin/sh\necho "$@" >> ' + str(LOG_KW) + '\n')
FALSO_KW.chmod(0o755)
os.environ.update({
    'QT_QPA_PLATFORM': 'offscreen', 'QT_QUICK_BACKEND': 'software', 'HOME': str(BASE / 'casa'),
    'XDG_CONFIG_HOME': str(BASE / 'xdg'), 'MACBOOK_PROTETOR_KWRITE': str(FALSO_KW),
    'MACBOOK_PROTETOR_PAPEIS': str(BASE / 'papeis'), 'MACBOOK_PROTETOR_SERVIDOR': 'macbook-protetor-teste-' + str(os.getpid()),
})
(BASE / 'casa').mkdir()
ARQ = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name('protetor.py')).resolve()
spec = spec_from_file_location('protetor', ARQ, loader=SourceFileLoader('protetor', str(ARQ)))
P = module_from_spec(spec)
sys.modules['protetor'] = P
spec.loader.exec_module(P)
casos = []


def caso(f):
    casos.append(f)
    return f


class Relogio:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


def _cfg(**k):
    c = dict(P.PADRAO)
    c.update(k)
    return c


def _limpar_config():
    try:
        P.caminho_config().unlink()
    except OSError:
        pass


# ---------------------------------------------------------------- configuração
@caso
def config_padrao_e_valores_invalidos():
    _limpar_config()
    assert P.ler_config() == P.PADRAO
    P.caminho_config().parent.mkdir(parents=True, exist_ok=True)
    P.caminho_config().write_text(json.dumps({'protetor': 'xyz', 'inativo': 7, 'exigir': 300, 'relogio': 'sim',
                                              'outra': 1, 'mensagem': 'Oi'}))
    c = P.ler_config()
    assert c['protetor'] == 'paisagens' and c['inativo'] == 1200 and c['relogio'] is False
    assert c['exigir'] == 300 and c['mensagem'] == 'Oi' and 'outra' not in c
    P.caminho_config().write_text('{quebrado')
    assert P.ler_config() == P.PADRAO
    _limpar_config()


@caso
def gravar_e_ler():
    _limpar_config()
    P.gravar_config(_cfg(protetor='relogio', inativo=300, exigir=5, relogio=True))
    c = P.ler_config()
    assert (c['protetor'], c['inativo'], c['exigir'], c['relogio']) == ('relogio', 300, 5, True)
    assert not list(P.caminho_config().parent.glob('*.tmp'))
    _limpar_config()


@caso
def escolhas_iguais_ao_macos():
    assert [v for v, _ in P.INATIVO] == [0, 60, 120, 300, 600, 1200, 1800, 3600]
    assert [v for v, _ in P.EXIGIR] == [0, 5, 60, 300, 900, 3600, 28800, -1]
    assert [k for k, _ in P.PROTETORES] == ['paisagens', 'fotos', 'relogio', 'mensagem', 'cor']


# ---------------------------------------------------------------- regras
@caso
def acao_desligado():
    assert P.proxima_acao(_cfg(inativo=0), 99999) == ('parado', 0)


@caso
def acao_dorme_o_que_falta():
    assert P.proxima_acao(_cfg(inativo=300), 0) == ('dormir', 300)
    assert P.proxima_acao(_cfg(inativo=300), 250) == ('dormir', 50)
    assert P.proxima_acao(_cfg(inativo=300), 299) == ('dormir', 2.0)      # nunca menos de 2 s
    assert P.proxima_acao(_cfg(inativo=300), 300) == ('iniciar', 0)
    assert P.proxima_acao(_cfg(inativo=300), 5000) == ('iniciar', 0)


@caso
def acao_respeita_inibicao_e_bloqueio():
    assert P.proxima_acao(_cfg(inativo=60), 120, inibido=True) == ('dormir', 30)
    assert P.proxima_acao(_cfg(inativo=60), 120, bloqueado=True) == ('dormir', 60)
    assert P.proxima_acao(_cfg(inativo=60), 120, protetor_ativo=True) == ('dormir', 60)


@caso
def exigir_senha():
    c0, c5, cn = _cfg(exigir=0), _cfg(exigir=5), _cfg(exigir=-1)
    assert P.deve_bloquear(c0, 100, 100)
    assert not P.deve_bloquear(c5, 100, 104.9)
    assert P.deve_bloquear(c5, 100, 105)
    assert not P.deve_bloquear(cn, 0, 1e9)
    assert not P.deve_bloquear(c0, 0, 1e9, previa=True)       # a prévia nunca bloqueia


@caso
def politica_do_kscreenlocker():
    assert P.politica_bloqueio(_cfg(exigir=-1)) == {'Autolock': False, 'Timeout': None}
    assert P.politica_bloqueio(_cfg(inativo=1200, exigir=0)) == {'Autolock': True, 'Timeout': 30}
    assert P.politica_bloqueio(_cfg(inativo=300, exigir=3600)) == {'Autolock': True, 'Timeout': 65}
    assert P.politica_bloqueio(_cfg(inativo=60, exigir=5)) == {'Autolock': True, 'Timeout': 11}
    assert P.politica_bloqueio(_cfg(inativo=0, exigir=300)) == {'Autolock': True, 'Timeout': 15}
    # o protetor sempre aparece antes do bloqueio automático
    for i, _ in P.INATIVO[1:]:
        for e, _ in P.EXIGIR[:-1]:
            assert P.politica_bloqueio(_cfg(inativo=i, exigir=e))['Timeout'] * 60 > i


@caso
def aplicar_grava_kscreenlockerrc():
    LOG_KW.write_text('')
    P.aplicar(_cfg(inativo=600, exigir=60))
    linhas = LOG_KW.read_text().splitlines()
    assert any('Daemon --key Autolock --type bool true' in l for l in linhas), linhas
    assert any('Daemon --key Timeout -- 20' in l for l in linhas), linhas
    LOG_KW.write_text('')
    P.aplicar(_cfg(exigir=-1))
    linhas = LOG_KW.read_text().splitlines()
    assert any('Autolock --type bool false' in l for l in linhas) and not any('Timeout' in l for l in linhas)


# ---------------------------------------------------------------- inibições (dbus-monitor)
LINHA_INIB = ('method call time=1798112988.675905 sender=:1.203 -> destination=org.freedesktop.ScreenSaver serial=2 '
              'path=/org/freedesktop/ScreenSaver; interface=org.freedesktop.ScreenSaver; member=Inhibit')


@caso
def ler_monitor():
    assert P.ler_linha_monitor(LINHA_INIB) == ('Inhibit', ':1.203')
    assert P.ler_linha_monitor(LINHA_INIB.replace('member=Inhibit', 'member=UnInhibit')) == ('UnInhibit', ':1.203')
    assert P.ler_linha_monitor('   string "Running Script"') is None
    assert P.ler_linha_monitor(LINHA_INIB.replace('member=Inhibit', 'member=GetActive')) is None
    assert P.ler_linha_monitor('signal time=1 sender=org.freedesktop.DBus -> destination=:1.2 member=NameAcquired') is None


@caso
def contar_inibicoes():
    vivos = {':1.203', ':1.50'}
    i = P.Inibicoes(vivo=lambda q: q in vivos)
    i.linha(LINHA_INIB)
    i.linha(LINHA_INIB)
    i.linha(LINHA_INIB.replace(':1.203', ':1.50'))
    assert i.ativas() == 3
    i.linha(LINHA_INIB.replace('member=Inhibit', 'member=UnInhibit'))
    assert i.ativas() == 2
    vivos.discard(':1.50')            # o programa fechou sem UnInhibit
    assert i.ativas() == 1
    i.linha(LINHA_INIB.replace('member=Inhibit', 'member=UnInhibit'))
    i.linha(LINHA_INIB.replace('member=Inhibit', 'member=UnInhibit'))     # a mais: não fica negativo
    assert i.ativas() == 0


# ---------------------------------------------------------------- o vigia, com relógio falso
class Falso:
    def __init__(self):
        self.ocioso = 0.0
        self.inibido = False
        self.bloqueado = False
        self.abertos = []

    def abrir(self, nome, previa):
        self.abertos.append((nome, previa))
        return object()


def _vigia(cfg, f, rel):
    P.gravar_config(cfg)
    return P.Vigia(relogio=rel, ocioso=lambda: f.ocioso, inibido=lambda: f.inibido,
                   bloqueado=lambda: f.bloqueado, abrir=f.abrir)


@caso
def vigia_espera_e_abre():
    f, rel = Falso(), Relogio()
    v = _vigia(_cfg(inativo=120, protetor='cor'), f, rel)
    assert v.decidir() == ('dormir', 120)
    f.ocioso = 100
    assert v.decidir() == ('dormir', 20)
    f.ocioso = 0                       # o usuário mexeu no meio do caminho: recomeça
    assert v.decidir() == ('dormir', 120)
    f.ocioso = 121
    assert v.decidir() == ('iniciar', 0)
    assert f.abertos == [('cor', False)]
    assert v.decidir() == ('dormir', 60)          # já aberto: não abre outro
    assert len(f.abertos) == 1
    _limpar_config()


@caso
def vigia_nao_abre_com_video():
    f, rel = Falso(), Relogio()
    v = _vigia(_cfg(inativo=60), f, rel)
    f.ocioso, f.inibido = 500, True
    assert v.decidir() == ('dormir', 30)
    assert f.abertos == []
    f.inibido = False
    assert v.decidir() == ('iniciar', 0)
    _limpar_config()


@caso
def vigia_nao_abre_bloqueado():
    f, rel = Falso(), Relogio()
    v = _vigia(_cfg(inativo=60), f, rel)
    f.ocioso, f.bloqueado = 500, True
    assert v.decidir() == ('dormir', 60) and f.abertos == []
    _limpar_config()


@caso
def vigia_relê_a_config():
    f, rel = Falso(), Relogio()
    v = _vigia(_cfg(inativo=0), f, rel)
    assert v.decidir() == ('parado', 0)
    P.gravar_config(_cfg(inativo=300))
    os.utime(P.caminho_config(), (1, 12345))          # mtime diferente
    assert v.decidir() == ('dormir', 300)
    _limpar_config()


@caso
def vigia_bloqueia_se_o_protetor_cair():
    f, rel = Falso(), Relogio()
    chamadas = []
    original = P.bloquear
    P.bloquear = lambda: chamadas.append('lock')
    try:
        v = _vigia(_cfg(inativo=60, exigir=5), f, rel)
        f.ocioso = 61
        v.decidir()
        rel.t += 2
        f.ocioso = 0
        v.terminou(codigo=-11, falhou=True)    # caiu antes dos 5 s: sem bloqueio
        assert chamadas == []
        f.ocioso = 61
        v.decidir()
        rel.t += 30
        v.terminou(codigo=-11, falhou=True)    # caiu depois: bloqueia
        assert chamadas == ['lock']
        f.ocioso = 61
        v.decidir()
        rel.t += 30
        f.ocioso = 0
        v.terminou(codigo=0)                   # saída normal: quem bloqueia é o próprio protetor
        assert chamadas == ['lock']
        assert v.iniciar('relogio', previa=True)
        rel.t += 999
        v.terminou(codigo=-11, falhou=True)    # prévia nunca bloqueia
        assert chamadas == ['lock']
    finally:
        P.bloquear = original
        _limpar_config()


# ---------------------------------------------------------------- a saída do protetor
class AppFalso:
    def __init__(self):
        self.saiu = 0

    def quit(self):
        self.saiu += 1


def _saida(exigir, previa=False):
    rel = Relogio()
    app = AppFalso()
    estado = {'bloq': False, 'pedidos': 0}

    def bloq():
        estado['pedidos'] += 1
        estado['bloq'] = True
    s = P.Saida(app, _cfg(exigir=exigir), previa, relogio=rel, bloquear_fn=bloq, bloqueado_fn=lambda: estado['bloq'])
    return s, app, rel, estado


@caso
def saida_ignora_tremidas_e_o_comeco():
    s, app, rel, _ = _saida(-1)
    s.evento('tecla')                  # junto com a abertura: ignora
    assert not s.saindo
    rel.t += 1
    s.evento('mover', (100, 100))
    s.evento('mover', (105, 104))      # mexidinha
    assert not s.saindo
    s.evento('mover', (130, 110))
    assert s.saindo and app.saiu == 1


@caso
def saida_sem_senha_ainda():
    s, app, rel, est = _saida(60)
    rel.t += 10
    s.evento('tecla')
    assert app.saiu == 1 and est['pedidos'] == 0


@caso
def saida_bloqueia_antes_de_sumir():
    from PyQt5.QtCore import QCoreApplication
    qapp = QCoreApplication.instance() or QCoreApplication([])
    s, app, rel, est = _saida(0)
    rel.t += 3
    s.evento('clique')
    assert est['pedidos'] == 1
    # a janela só some depois que o bloqueio está na tela
    from PyQt5.QtCore import QElapsedTimer
    t = QElapsedTimer()
    t.start()
    while app.saiu == 0 and t.elapsed() < 2000:
        qapp.processEvents()
    assert app.saiu == 1
    s.evento('tecla')                  # mais eventos não pedem de novo
    assert est['pedidos'] == 1


@caso
def saida_previa_nao_bloqueia():
    s, app, rel, est = _saida(0, previa=True)
    rel.t += 3
    s.evento('roda')
    assert app.saiu == 1 and est['pedidos'] == 0


@caso
def saida_quando_o_kde_bloqueia():
    s, app, rel, est = _saida(0)
    s.bloqueou_por_fora(False)
    assert app.saiu == 0
    s.bloqueou_por_fora(True)
    assert app.saiu == 1 and s.codigo == 3


# ---------------------------------------------------------------- imagens
def _arquivo(p, n=10):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b'x' * n)


@caso
def paisagens_pomar_primeiro():
    pap = BASE / 'papeis'
    for pac in ('Pomar-Lago', 'MacTahoe-Light', 'Next'):
        for r in ('1280x800.jpg', '2880x1800.jpg', '3840x2160.jpg'):
            _arquivo(pap / pac / 'contents' / 'images' / r)
    _arquivo(pap / 'Pomar-Lago' / 'contents' / 'images_dark' / '2880x1800.jpg')
    _arquivo(pap / 'Pomar-Lago' / 'contents' / 'screenshot.jpg')
    l = P.imagens_paisagens()
    assert l[0].endswith('Pomar-Lago/contents/images/2880x1800.jpg'), l     # o mais perto (e não menor) de 1440x900
    assert l[1].endswith('Pomar-Lago/contents/images_dark/2880x1800.jpg'), l
    assert any('MacTahoe' in a for a in l) and not any('/Next/' in a for a in l), l
    assert not any('screenshot' in a for a in l)


@caso
def paisagens_reserva():
    vazio = BASE / 'vazio'
    vazio.mkdir(exist_ok=True)
    _arquivo(BASE / 'outros' / 'Next' / 'contents' / 'images' / '1920x1080.png')
    l = P.imagens_paisagens([vazio, BASE / 'outros'])
    assert len(l) == 1 and l[0].endswith('1920x1080.png')


@caso
def fotos_da_pasta():
    f = BASE / 'fotos'
    _arquivo(f / 'a.jpg')
    _arquivo(f / 'B.PNG')
    _arquivo(f / 'nota.txt')
    _arquivo(f / '.oculta' / 'x.jpg')
    _arquivo(f / 'viagem' / 'c.webp')
    _arquivo(f / '1' / '2' / '3' / '4' / 'fundo.jpg')
    l = sorted(os.path.basename(a) for a in P.listar_fotos(str(f)))
    assert l == ['B.PNG', 'a.jpg', 'c.webp'], l
    assert P.listar_fotos(str(BASE / 'nao-existe')) == []
    assert len(P.listar_fotos(str(f), limite=2)) == 2


@caso
def dados_para_o_qml():
    d = P.dados_protetor('fotos', _cfg(fotos_pasta=str(BASE / 'fotos'), relogio=True, mensagem=''))
    assert all(u.startswith('file://') for u in d['fotos'] + d['imagens'])
    assert d['relogio'] is True and d['mensagem']
    assert P.dados_protetor('relogio', _cfg(relogio=True))['relogio'] is False     # o relógio não ganha outro
    d = P.dados_protetor('fotos', _cfg(fotos_pasta=str(BASE / 'vazio')))
    assert d['fotos'] == d['fotos'] and len(d['fotos']) > 0     # pasta vazia: usa as paisagens


# ---------------------------------------------------------------- linha de comando
@caso
def cli_estado_sem_vigia():
    r = subprocess.run([sys.executable, str(ARQ), 'estado'], capture_output=True, text=True, timeout=20,
                       env=dict(os.environ, DBUS_SESSION_BUS_ADDRESS='unix:path=/nao/existe'))
    d = json.loads(r.stdout.strip().splitlines()[-1])
    assert d['vigia'] == 'parado' and d['protetor'] == 'paisagens', r.stdout + r.stderr


@caso
def cli_aplicar():
    LOG_KW.write_text('')
    r = subprocess.run([sys.executable, str(ARQ), 'aplicar'], capture_output=True, text=True, timeout=20)
    assert 'Autolock=true Timeout=30' in r.stdout, r.stdout + r.stderr


@caso
def cli_previa_nome_errado():
    r = subprocess.run([sys.executable, str(ARQ), 'previa', 'xyz'], capture_output=True, text=True, timeout=20)
    assert r.returncode == 2 and 'paisagens' in r.stderr


# ---------------------------------------------------------------- QML dos protetores
def tem_quick():
    try:
        from PyQt5 import QtQuick  # noqa: F401
        return True
    except ImportError:
        return False


@caso
def qml_de_cada_protetor_carrega():
    if not tem_quick():
        print('    (sem PyQt5.QtQuick: pulado)')
        return
    from PyQt5.QtCore import QElapsedTimer, QUrl
    from PyQt5.QtGui import QGuiApplication
    from PyQt5.QtQuick import QQuickView
    app = QGuiApplication.instance()
    qml = P.pasta_qml() / 'Protetor.qml'
    combinacoes = [(n, 'kenburns') for n in P.NOMES] + [('fotos', e) for e, _ in P.ESTILOS_FOTOS]
    for nome, estilo in combinacoes:
        avisos = []
        from PyQt5.QtCore import qInstallMessageHandler
        qInstallMessageHandler(lambda t, ctx, msg: avisos.append(msg))
        v = QQuickView()
        d = P.dados_protetor(nome, _cfg(fotos_pasta=str(BASE / 'fotos'), fotos_estilo=estilo, relogio=True))
        v.rootContext().setContextProperty('dados', d)
        v.setSource(QUrl.fromLocalFile(str(qml)))
        v.resize(640, 400)
        v.show()
        t = QElapsedTimer()
        t.start()
        while t.elapsed() < 400:
            app.processEvents()
        erros = [e.toString() for e in v.errors()]
        qInstallMessageHandler(None)
        ruins = [a for a in avisos if any(k in a for k in ('Binding loop', 'is not a type', 'ReferenceError',
                                                           'TypeError', 'unavailable', 'Cannot assign'))]
        v.close()
        v.deleteLater()
        assert not erros and not ruins, (nome, estilo, erros, ruins)


def _abrir_qml(nome, cfg, ms):
    from PyQt5.QtCore import QElapsedTimer, QUrl
    from PyQt5.QtGui import QGuiApplication
    from PyQt5.QtQuick import QQuickView
    v = QQuickView()
    v.rootContext().setContextProperty('dados', P.dados_protetor(nome, cfg))
    v.setResizeMode(QQuickView.SizeRootObjectToView)      # como na janela de verdade
    v.setSource(QUrl.fromLocalFile(str(P.pasta_qml() / 'Protetor.qml')))
    v.resize(640, 400)
    v.show()
    app = QGuiApplication.instance()

    def esperar(t_ms):
        t = QElapsedTimer()
        t.start()
        while t.elapsed() < t_ms:
            app.processEvents()
    esperar(ms)
    return v, esperar


@caso
def mensagem_sempre_inteira_na_tela():
    if not tem_quick():
        print('    (sem PyQt5.QtQuick: pulado)')
        return
    from PyQt5.QtCore import QObject
    for texto in ('Olá, Pomar', 'Uma mensagem bem comprida que não caberia inteira na tela com a fonte grande'):
        v, esperar = _abrir_qml('mensagem', _cfg(mensagem=texto), 200)
        t = v.rootObject().findChild(QObject, 'textoMensagem')
        assert t is not None
        for _ in range(12):
            esperar(250)
            x, y, w, h = (t.property(k) for k in ('x', 'y', 'width', 'height'))
            W, H = v.rootObject().width(), v.rootObject().height()
            assert (W, H) == (640, 400), (W, H)
            assert x >= -0.5 and y >= -0.5 and x + w <= W + 0.5 and y + h <= H + 0.5, (texto, x, y, w, h)
        v.close()
        v.deleteLater()


@caso
def flutuar_so_mostra_fotos_carregadas():
    if not tem_quick():
        print('    (sem PyQt5.QtQuick: pulado)')
        return
    from PyQt5.QtGui import QColor, QImage
    pasta = BASE / 'fotos-reais'
    pasta.mkdir(exist_ok=True)
    for k in range(4):
        im = QImage(320, 240, QImage.Format_RGB32)
        im.fill(QColor(40 * k, 90, 160))
        im.save(str(pasta / f'f{k}.jpg'))
    v, esperar = _abrir_qml('fotos', _cfg(fotos_pasta=str(pasta), fotos_estilo='flutuar'), 300)
    def itens(i):            # os cartões do Repeater ficam na árvore visual (childItems), não na de QObject
        for c in i.childItems():
            yield c
            yield from itens(c)
    cartoes = [c for c in itens(v.rootObject()) if c.objectName() == 'cartaoFoto']
    assert len(cartoes) == 7
    for c in cartoes:          # logo no começo: invisível até a foto ficar pronta
        if not c.property('pronta'):
            assert c.property('opacity') == 0, c.property('opacity')
    esperar(2000)
    assert all(c.property('pronta') for c in cartoes)
    assert all(c.property('opacity') > 0.4 for c in cartoes)
    v.close()
    v.deleteLater()


@caso
def painel_de_ajustes():
    from PyQt5.QtWidgets import QApplication
    if QApplication.instance() is None or not isinstance(QApplication.instance(), QApplication):
        print('    (sem QApplication: pulado)')
        return
    import importlib.util
    aj = ARQ.parent / 'ajustes.py'
    if not aj.is_file():
        aj = Path('/usr/local/share/pomar/protetor/ajustes.py')
    s = importlib.util.spec_from_file_location('protetor_ajustes', aj)
    A = importlib.util.module_from_spec(s)
    s.loader.exec_module(A)
    salvos = []
    j = A.Painel(cfg=_cfg(), salvar=lambda c: salvos.append(dict(c)))
    j.show()
    assert j.minis['paisagens'].marcada
    assert not j.caixa_opcoes.isVisibleTo(j)
    j.minis['fotos'].escolhida.emit('fotos')
    assert salvos[-1]['protetor'] == 'fotos' and j.minis['fotos'].marcada
    assert j.caixa_opcoes.isVisibleTo(j) and j.c_estilo.isVisibleTo(j) and not j.e_msg.isVisibleTo(j)
    j.c_estilo.setCurrentIndex(j.c_estilo.findData('mosaico'))
    assert salvos[-1]['fotos_estilo'] == 'mosaico'
    j.c_inativo.setCurrentIndex(j.c_inativo.findData(300))
    j.c_exigir.setCurrentIndex(j.c_exigir.findData(-1))
    j.k_relogio.setChecked(True)
    assert (salvos[-1]['inativo'], salvos[-1]['exigir'], salvos[-1]['relogio']) == (300, -1, True)
    assert 'Sem senha' in j.r_aviso.text()
    j.minis['mensagem'].escolhida.emit('mensagem')
    assert j.e_msg.isVisibleTo(j) and not j.c_estilo.isVisibleTo(j)
    n = len(salvos)
    j.minis['mensagem'].escolhida.emit('mensagem')       # mesma escolha: não grava de novo
    assert len(salvos) == n
    for chave in P.NOMES:          # as miniaturas desenham sem erro em vários tamanhos
        for w, h in ((128, 80), (272, 170), (32, 20)):
            assert not A.miniatura(chave, w, h, _cfg(relogio=True)).isNull()
    j.close()


def main():
    try:
        from PyQt5.QtWidgets import QApplication
        app = QApplication(sys.argv[:1])  # noqa: F841
    except ImportError:
        pass
    so = os.environ.get('SO', '')
    ok = falhas = 0
    for f in casos:
        if so and so not in f.__name__:
            continue
        nome = f.__name__.replace('_', ' ')
        try:
            f()
            ok += 1
            print(f'OK    protetor: {nome}', flush=True)
        except Exception as e:
            falhas += 1
            print(f'FALHA protetor: {nome}\n        → {e!r}', flush=True)
            traceback.print_exc()
    print(f'== Protetor de Tela: {ok}/{ok + falhas} OK')
    return 1 if falhas else 0


if __name__ == '__main__':
    try:
        r = main()
    finally:
        import shutil
        shutil.rmtree(BASE, ignore_errors=True)
    sys.exit(r)
