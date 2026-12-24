#!/usr/bin/env python3
"""Testes da tela de bloqueio, sem tela (offscreen) e sem bloquear nada.
Carrega o LockScreen.qml com um "authenticator" falso, igual ao que o kscreenlocker_greet dá, e confere o fluxo:
acordar pede o PAM, a senha vai para respond(), senha errada treme e limpa, a certa encerra.
Precisa de python3-pyqt5.qtquick (o mesmo pacote do protetor de tela); sem ele, só roda a parte estática.
Uso: python3 teste_bloqueio.py [pasta/do/pacote]     SO=trecho filtra os casos."""
import json
import os
import re
import shutil
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_QUICK_BACKEND', 'software')
AQUI = Path(__file__).resolve().parent
PACOTE = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else AQUI / 'pacote'
QML = PACOTE / 'contents' / 'lockscreen'
casos = []


def caso(f):
    casos.append(f)
    return f


# ---------------------------------------------------------------- parte estática
@caso
def metadados_validos():
    d = json.loads((PACOTE / 'metadata.json').read_text())
    assert d['KPlugin']['Id'] == 'org.pomar.bloqueio'
    assert d['KPackageStructure'] == 'Plasma/LookAndFeel'
    assert 'Plasma/LookAndFeel' in d['KPlugin']['ServiceTypes']


@caso
def so_a_tela_de_bloqueio():
    # o pacote não pode trazer partes de um tema global inteiro (não deve virar "tema" por engano)
    conteudo = sorted(p.name for p in (PACOTE / 'contents').iterdir())
    assert conteudo == ['lockscreen'], conteudo
    assert (QML / 'LockScreen.qml').is_file()


@caso
def config_xml_valido():
    raiz = ET.parse(QML / 'config.xml').getroot()
    nomes = {e.get('name') for e in raiz.iter('{http://www.kde.org/standards/kcfg/1.0}entry')}
    assert {'nomeCompleto', 'mostrarEmReproducao'} <= nomes, nomes


@caso
def raiz_com_api_do_greeter():
    s = (QML / 'LockScreen.qml').read_text()
    for nome in ('viewVisible', 'suspendToRamSupported', 'suspendToDiskSupported', 'notification',
                 'suspendToDisk', 'suspendToRam', 'clearPassword'):
        assert re.search(r'\b' + nome + r'\b', s), nome
    # o greeter recusa temas antigos que usam passwordSync: não podemos ter isso
    assert 'passwordSync' not in s


@caso
def modulos_do_plasma_so_em_loader():
    # Tela.qml e os componentes básicos não podem importar módulos do Plasma: se faltarem, a senha tem de funcionar
    basicos = ('LockScreen.qml', 'Tela.qml', 'Senha.qml', 'Relogio.qml', 'Avatar.qml', 'Glifo.qml', 'Estado.qml')
    for n in basicos:
        s = (QML / n).read_text()
        assert 'org.kde.' not in s, n
    for n in ('EstadoBateria.qml', 'EstadoWifi.qml', 'EstadoTeclado.qml', 'CapsLock.qml', 'EmReproducao.qml'):
        assert f'"{n}"' in ''.join((QML / b).read_text() for b in basicos), f'{n} sem Loader'


@caso
def textos_em_portugues():
    s = (QML / 'Senha.qml').read_text()
    assert '"Digite a Senha"' in s


@caso
def qmllint():
    ql = '/usr/lib/qt5/bin/qmllint'
    if not os.path.exists(ql):
        print('    (sem qmllint: pulado)')
        return
    r = subprocess.run([ql, *map(str, sorted(QML.glob('*.qml')))], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


@caso
def instalador_sintaxe():
    r = subprocess.run(['bash', '-n', str(AQUI / 'instalar.sh')], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


# ---------------------------------------------------------------- QML de verdade, com o autenticador falso
def tem_quick():
    try:
        from PyQt5 import QtQuick  # noqa: F401
        return True
    except ImportError:
        return False


class Ambiente:
    """Um QQuickView com o mesmo contexto que o kscreenlocker_greet monta."""

    def __init__(self, usuario='Maria Silva', foto=''):
        from PyQt5.QtCore import QObject, QUrl, pyqtSignal, pyqtSlot
        from PyQt5.QtQuick import QQuickView

        class Autenticador(QObject):
            failed = pyqtSignal()
            succeeded = pyqtSignal()
            prompt = pyqtSignal(str)
            promptForSecret = pyqtSignal(str)
            infoMessage = pyqtSignal(str)
            errorMessage = pyqtSignal(str)

            def __init__(self):
                super().__init__()
                self.tentativas = 0
                self.respostas = []

            @pyqtSlot()
            def tryUnlock(self):
                self.tentativas += 1

            @pyqtSlot(str)
            def respond(self, s):
                self.respostas.append(s)

        self.auth = Autenticador()
        self.saiu = False
        self.view = QQuickView()
        ctx = self.view.rootContext()
        ctx.setContextProperty('authenticator', self.auth)
        ctx.setContextProperty('kscreenlocker_userName', usuario)
        ctx.setContextProperty('kscreenlocker_userImage', foto)
        self.view.engine().quit.connect(self._sair)
        self.view.resize(1280, 800)
        self.view.setSource(QUrl.fromLocalFile(str(QML / 'LockScreen.qml')))
        erros = [e.toString() for e in self.view.errors()]
        assert not erros, erros
        self.view.show()
        self.raiz = self.view.rootObject()
        self.tela = self.raiz.findChild(QObject, 'tela')
        self.campo = self.raiz.findChild(QObject, 'campoSenha')
        self.entrada = self.raiz.findChild(QObject, 'entrada')
        self.tremor = self.raiz.findChild(QObject, 'tremor')
        assert self.tela and self.campo and self.entrada and self.tremor
        self.processar(150)

    def _sair(self):
        self.saiu = True

    def processar(self, ms=60):
        from PyQt5.QtCore import QCoreApplication, QElapsedTimer
        t = QElapsedTimer()
        t.start()
        while t.elapsed() < ms:
            QCoreApplication.processEvents()

    def tecla(self, k, texto=''):
        from PyQt5.QtCore import QEvent, Qt
        from PyQt5.QtGui import QKeyEvent
        from PyQt5.QtWidgets import QApplication
        for tipo in (QEvent.KeyPress, QEvent.KeyRelease):
            QApplication.sendEvent(self.view, QKeyEvent(tipo, k, Qt.NoModifier, texto))
        self.processar(30)

    def digitar(self, s):
        from PyQt5.QtCore import Qt
        for ch in s:
            self.tecla(Qt.Key_A if ch.isalpha() else Qt.Key_0, ch)

    def enter(self):
        from PyQt5.QtCore import Qt
        self.tecla(Qt.Key_Return, '\r')

    def fechar(self):
        self.view.close()
        self.view.deleteLater()
        self.processar(30)


def _quick(f):
    def g():
        if not tem_quick():
            print('    (sem PyQt5.QtQuick: pulado)')
            return
        a = Ambiente()
        try:
            f(a)
        finally:
            a.fechar()
    g.__name__ = f.__name__
    return caso(g)


@_quick
def carrega_sem_erros(a):
    assert a.tela.property('ativa') is False
    assert a.tela.property('nomeVisivel') == 'Maria Silva'


@_quick
def acorda_sozinho_ao_abrir(a):
    # como o macOS ao sair do protetor: o campo de senha já aparece e o PAM já é chamado
    a.processar(600)
    assert a.tela.property('ativa') is True
    assert a.auth.tentativas == 1


@_quick
def primeira_tecla_acorda_e_nao_se_perde(a):
    from PyQt5.QtCore import Qt
    a.tecla(Qt.Key_S, 's')
    assert a.tela.property('ativa') is True
    assert a.auth.tentativas == 1, a.auth.tentativas
    assert a.entrada.property('text') == 's', a.entrada.property('text')


@_quick
def senha_vai_para_o_pam(a):
    a.digitar('x')
    a.auth.promptForSecret.emit('Senha:')
    a.processar()
    a.digitar('yz1')
    a.enter()
    assert a.auth.respostas == ['xyz1'], a.auth.respostas
    assert a.tela.property('verificando') is True


@_quick
def enter_antes_do_pedido_espera_o_pam(a):
    a.digitar('abc')
    a.enter()                          # o PAM ainda não pediu
    assert a.auth.respostas == []
    a.auth.promptForSecret.emit('Senha:')
    a.processar()
    assert a.auth.respostas == ['abc'], a.auth.respostas


@_quick
def senha_errada_treme_limpa_e_tenta_de_novo(a):
    a.digitar('e')
    a.auth.promptForSecret.emit('Senha:')
    a.processar()
    a.digitar('rrada')
    a.enter()
    a.auth.failed.emit()
    a.processar(40)
    assert a.tremor.property('running') is True, 'sem tremor'
    assert a.entrada.property('text') == ''
    assert a.tela.property('falhas') == 1
    assert not a.saiu
    a.processar(1200)                  # depois do tremor, a conversa com o PAM recomeça
    assert a.auth.tentativas == 2, a.auth.tentativas
    assert a.campo.property('deslocamento') == 0


@_quick
def dica_depois_de_tres_erros(a):
    a.digitar('e')
    for _ in range(3):
        a.auth.promptForSecret.emit('Senha:')
        a.processar()
        a.digitar('x')
        a.enter()
        a.auth.failed.emit()
        a.processar(1000)
    assert a.campo.property('dica') is True


@_quick
def senha_certa_desbloqueia(a):
    a.digitar('c')
    a.auth.promptForSecret.emit('Senha:')
    a.processar()
    a.digitar('erta')
    a.enter()
    a.auth.succeeded.emit()
    a.processar()
    assert a.saiu, 'não chamou Qt.quit()'


@_quick
def sucesso_sem_senha_pede_clique(a):
    # conta sem senha: o PAM diz "sucesso" sem pedir nada; não pode sair sozinho (pede um clique, como o Breeze)
    a.tela.setProperty('chamouDesbloqueio', True)
    a.auth.succeeded.emit()
    a.processar()
    assert not a.saiu
    assert a.tela.property('semSenha') is True


@_quick
def esc_limpa_e_esconde(a):
    from PyQt5.QtCore import Qt
    a.processar(500)
    a.digitar('abc')
    a.tecla(Qt.Key_Escape)
    assert a.entrada.property('text') == ''
    assert a.tela.property('ativa') is False


@_quick
def clear_password_do_greeter(a):
    a.digitar('abc')
    from PyQt5.QtCore import QMetaObject
    QMetaObject.invokeMethod(a.raiz, 'clearPassword')
    a.processar()
    assert a.entrada.property('text') == ''


def main():
    app = None
    if tem_quick():
        from PyQt5.QtWidgets import QApplication
        app = QApplication(sys.argv[:1])
    so = os.environ.get('SO', '')
    ok = falhas = 0
    for f in casos:
        if so and so not in f.__name__:
            continue
        nome = f.__name__.replace('_', ' ')
        try:
            f()
            ok += 1
            print(f'OK    bloqueio: {nome}', flush=True)
        except Exception as e:
            falhas += 1
            print(f'FALHA bloqueio: {nome}\n        → {e!r}', flush=True)
            traceback.print_exc()
    print(f'== Tela de bloqueio: {ok}/{ok + falhas} OK')
    del app
    return 1 if falhas else 0


if __name__ == '__main__':
    sys.exit(main())
