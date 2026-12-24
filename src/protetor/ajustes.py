"""Painel "Protetor de Tela", como nos Ajustes do macOS: a prévia grande do escolhido, a grade de miniaturas
e as opções (quando inativo, exigir senha, mostrar com relógio; pasta e estilo do Fotos; texto da Mensagem).
Cada mudança grava ~/.config/macbook-protetor.json, ajusta o kscreenlockerrc e avisa o vigia.
Carregado pelo protetor.py (macbook-protetor ajustes)."""
import os
import sys
import time

from PyQt5.QtCore import QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import (QColor, QFont, QIcon, QImage, QImageReader, QLinearGradient, QPainter, QPainterPath,
                         QPalette, QPen, QPixmap, QRadialGradient)
from PyQt5.QtWidgets import (QApplication, QCheckBox, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
                             QLabel, QLineEdit, QMainWindow, QPushButton, QScrollArea, QVBoxLayout, QWidget)

P = sys.modules.get('protetor') or sys.modules.get('__main__')
if not hasattr(P, 'PROTETORES'):            # carregado sozinho (testes): importa o protetor.py ao lado
    import importlib.util
    _spec = importlib.util.spec_from_file_location('protetor', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'protetor.py'))
    P = importlib.util.module_from_spec(_spec)
    sys.modules['protetor'] = P
    _spec.loader.exec_module(P)

AZUL = QColor(10, 132, 255)


def tema_escuro():
    try:          # a escolha do usuário (macbook-aparencia) manda; a paleta é o plano B
        with open(os.path.expanduser('~/.config/macbook-aparencia')) as f:
            return f.read().strip() == 'escuro'
    except OSError:
        return QApplication.palette().color(QPalette.Window).lightness() < 128


def cores():
    if tema_escuro():
        return {'fundo': QColor(30, 30, 32), 'cartao': QColor(255, 255, 255, 14), 'borda': QColor(255, 255, 255, 26),
                'texto': QColor(236, 236, 240), 'sub': QColor(160, 160, 166)}
    return {'fundo': QColor(236, 236, 238), 'cartao': QColor(255, 255, 255, 190), 'borda': QColor(0, 0, 0, 22),
            'texto': QColor(28, 28, 30), 'sub': QColor(110, 110, 116)}


# ---------------------------------------------------------------- miniaturas desenhadas
_cache_img = {}


def _ler_reduzida(caminho, w, h):
    chave = (caminho, w, h)
    if chave not in _cache_img:
        r = QImageReader(caminho)
        r.setAutoTransform(True)
        s = r.size()
        if s.isValid() and s.width() > 0:
            f = max(w / s.width(), h / s.height())
            r.setScaledSize(QSize(max(1, int(s.width() * f + 1)), max(1, int(s.height() * f + 1))))
        _cache_img[chave] = r.read()
    return _cache_img[chave]


def _cobrir(p, img, r):
    """Desenha img cobrindo o retângulo r (como PreserveAspectCrop)."""
    if img is None or img.isNull():
        return False
    f = max(r.width() / img.width(), r.height() / img.height())
    w, h = img.width() * f, img.height() * f
    p.drawImage(QRectF(r.x() + (r.width() - w) / 2, r.y() + (r.height() - h) / 2, w, h), img)
    return True


def miniatura(nome, w, h, cfg=None, imagens=None, fotos=None):
    """A imagem que representa cada protetor no painel (estática, como no macOS)."""
    cfg = cfg or P.PADRAO
    px = QPixmap(w, h)
    px.fill(Qt.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    r = QRectF(0, 0, w, h)
    raio = max(6, h * 0.09)
    cam = QPainterPath()
    cam.addRoundedRect(r, raio, raio)
    p.setClipPath(cam)
    if nome == 'paisagens':
        imgs = imagens if imagens is not None else P.imagens_paisagens()
        if not (imgs and _cobrir(p, _ler_reduzida(imgs[0], w, h), r)):
            g = QLinearGradient(0, 0, 0, h)
            g.setColorAt(0, QColor(120, 170, 220))
            g.setColorAt(1, QColor(40, 70, 110))
            p.fillRect(r, g)
    elif nome == 'fotos':
        g = QLinearGradient(0, 0, 0, h)
        g.setColorAt(0, QColor(32, 32, 38))
        g.setColorAt(1, QColor(8, 8, 10))
        p.fillRect(r, g)
        lista = fotos if fotos is not None else (P.listar_fotos(cfg.get('fotos_pasta'), limite=3)
                                                 or (imagens if imagens is not None else P.imagens_paisagens()))
        pos = [(0.10, 0.22, -6), (0.56, 0.12, 5), (0.34, 0.46, -2)]
        for k, (fx, fy, ang) in enumerate(pos):
            p.save()
            cw, ch = w * 0.40, w * 0.30
            p.translate(w * fx + cw / 2, h * fy + ch / 2)
            p.rotate(ang)
            q = QRectF(-cw / 2, -ch / 2, cw, ch)
            p.fillRect(q.translated(2, 3), QColor(0, 0, 0, 90))
            p.fillRect(q, QColor(246, 246, 243))
            dentro = q.adjusted(4, 4, -4, -4)
            if not (lista and _cobrir_clip(p, _ler_reduzida(lista[k % len(lista)], int(cw), int(ch)), dentro)):
                p.fillRect(dentro, QColor(120, 150, 190))
            p.restore()
    elif nome == 'relogio':
        g = QLinearGradient(0, 0, 0, h)
        g.setColorAt(0, QColor(13, 23, 48))
        g.setColorAt(1, QColor(2, 4, 10))
        p.fillRect(r, g)
        f = QFont('Inter Display')
        f.setPixelSize(int(h * 0.36))
        f.setWeight(QFont.ExtraLight)
        p.setFont(f)
        p.setPen(QColor(255, 255, 255, 235))
        p.drawText(r.adjusted(0, -h * 0.06, 0, 0), Qt.AlignCenter, time.strftime('%H:%M'))
    elif nome == 'mensagem':
        p.fillRect(r, QColor(0, 0, 0))
        f = QFont('Inter Display')
        f.setPixelSize(int(h * 0.15))
        f.setWeight(QFont.Light)
        p.setFont(f)
        p.setPen(QColor(255, 255, 255, 230))
        txt = (cfg.get('mensagem') or 'Olá').strip()
        p.drawText(QRectF(w * 0.12, h * 0.30, w * 2, h * 0.3), Qt.AlignLeft | Qt.AlignVCenter, txt)
    else:   # cor
        g = QLinearGradient(0, 0, w, h)
        g.setColorAt(0, QColor(59, 76, 202))
        g.setColorAt(0.55, QColor(194, 65, 140))
        g.setColorAt(1, QColor(243, 162, 83))
        p.fillRect(r, g)
        rg = QRadialGradient(w * 0.3, h * 0.8, w * 0.6)
        rg.setColorAt(0, QColor(31, 156, 154, 150))
        rg.setColorAt(1, QColor(31, 156, 154, 0))
        p.fillRect(r, rg)
    if cfg.get('relogio') and nome != 'relogio' and h >= 160:
        f = QFont('Inter Display')
        f.setPixelSize(int(h * 0.08))
        f.setWeight(QFont.Medium)
        p.setFont(f)
        p.setPen(QColor(255, 255, 255, 220))
        p.drawText(QRectF(0, h * 0.78, w, h * 0.12), Qt.AlignCenter, time.strftime('%H:%M'))
    p.setClipping(False)
    p.setPen(QPen(QColor(0, 0, 0, 40), 1))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), raio, raio)
    p.end()
    return px


def _cobrir_clip(p, img, r):
    p.save()
    p.setClipRect(r, Qt.IntersectClip)
    ok = _cobrir(p, img, r)
    p.restore()
    return ok


# ---------------------------------------------------------------- peças
class Fundo(QWidget):
    """Fundo pintado à mão: o Kvantum ignora o fundo vindo de folha de estilo."""

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), cores()['fundo'])


class Cartao(QFrame):
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = cores()
        p.setPen(QPen(c['borda'], 1))
        p.setBrush(c['cartao'])
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 10, 10)


class Rotulo(QLabel):
    def __init__(self, texto='', tam=13, negrito=False, sub=False):
        super().__init__(texto)
        f = self.font()
        f.setPixelSize(tam)
        f.setBold(negrito)
        self.setFont(f)
        c = cores()['sub' if sub else 'texto']
        self.setStyleSheet(f'color: {c.name()}; background: transparent;')


class Miniatura(QWidget):
    """Uma miniatura da grade; a escolhida ganha o anel azul do macOS."""
    escolhida = pyqtSignal(str)
    LARG, ALT = 128, 80

    def __init__(self, chave, nome):
        super().__init__()
        self.chave, self.nome = chave, nome
        self.marcada = False
        self.px = None
        self.setFixedSize(self.LARG + 8, self.ALT + 30)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName(nome)

    def definir(self, px, marcada):
        self.px, self.marcada = px, marcada
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.px:
            p.drawPixmap(4, 4, self.px)
        if self.marcada or self.hasFocus():
            p.setPen(QPen(AZUL if self.marcada else QColor(AZUL.red(), AZUL.green(), AZUL.blue(), 110), 3))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(2, 2, self.LARG + 4, self.ALT + 4), 11, 11)
        f = QFont(self.font())
        f.setPixelSize(12)
        p.setFont(f)
        p.setPen(cores()['texto'])
        p.drawText(QRectF(0, self.ALT + 10, self.width(), 18), Qt.AlignCenter, self.nome)

    def mouseReleaseEvent(self, e):
        if self.rect().contains(e.pos()):
            self.escolhida.emit(self.chave)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self.escolhida.emit(self.chave)
        else:
            super().keyPressEvent(e)


def _combo(opcoes, valor):
    c = QComboBox()
    for v, nome in opcoes:
        c.addItem(nome, v)
    i = c.findData(valor)
    c.setCurrentIndex(max(0, i))
    return c


# ---------------------------------------------------------------- a janela
class Painel(QMainWindow):
    def __init__(self, cfg=None, salvar=None):
        super().__init__()
        self.cfg = dict(cfg or P.ler_config())
        self._salvar = salvar or self._salvar_de_verdade
        self.setWindowTitle('Protetor de Tela')
        self.setWindowIcon(QIcon(miniatura('paisagens', 64, 64)))
        self.resize(760, 660)
        self.imagens = P.imagens_paisagens()

        fundo = Fundo()
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        rolagem.setFrameShape(QFrame.NoFrame)
        rolagem.viewport().setAutoFillBackground(False)
        rolagem.setWidget(fundo)
        rolagem.setStyleSheet('QScrollArea { background: transparent; }')
        self.setCentralWidget(rolagem)
        raiz = QVBoxLayout(fundo)
        raiz.setContentsMargins(24, 20, 24, 22)
        raiz.setSpacing(12)

        raiz.addWidget(Rotulo('Protetor de Tela', 20, True))

        # prévia grande + nome + botões
        topo = Cartao()
        lt = QHBoxLayout(topo)
        lt.setContentsMargins(16, 16, 16, 16)
        lt.setSpacing(18)
        self.previa = QLabel()
        self.previa.setFixedSize(272, 170)
        lt.addWidget(self.previa)
        info = QVBoxLayout()
        info.setSpacing(6)
        self.r_nome = Rotulo('', 16, True)
        self.r_desc = Rotulo('', 12, sub=True)
        self.r_desc.setWordWrap(True)
        info.addWidget(self.r_nome)
        info.addWidget(self.r_desc)
        info.addStretch(1)
        self.b_previa = QPushButton('Pré-visualizar')
        self.b_previa.clicked.connect(self.pre_visualizar)
        info.addWidget(self.b_previa, 0, Qt.AlignLeft)
        lt.addLayout(info, 1)
        raiz.addWidget(topo)

        # grade
        raiz.addSpacing(4)
        raiz.addWidget(Rotulo('Protetores de Tela', 13, True))
        grade = QGridLayout()
        grade.setHorizontalSpacing(10)
        grade.setVerticalSpacing(8)
        self.minis = {}
        for k, (chave, nome) in enumerate(P.PROTETORES):
            m = Miniatura(chave, nome)
            m.escolhida.connect(self.escolher)
            grade.addWidget(m, k // 5, k % 5)
            self.minis[chave] = m
        grade.setColumnStretch(5, 1)
        raiz.addLayout(grade)

        # opções do protetor escolhido (Fotos e Mensagem)
        self.caixa_opcoes = Cartao()
        lo = QGridLayout(self.caixa_opcoes)
        lo.setContentsMargins(16, 12, 16, 12)
        lo.setHorizontalSpacing(12)
        lo.setVerticalSpacing(8)
        self.r_pasta_t = Rotulo('Pasta de fotos:', 13)
        self.b_pasta = QPushButton()
        self.b_pasta.clicked.connect(self.escolher_pasta)
        self.r_estilo_t = Rotulo('Estilo:', 13)
        self.c_estilo = _combo(P.ESTILOS_FOTOS, self.cfg['fotos_estilo'])
        self.c_estilo.currentIndexChanged.connect(lambda: self.mudar('fotos_estilo', self.c_estilo.currentData()))
        self.r_msg_t = Rotulo('Mensagem:', 13)
        self.e_msg = QLineEdit(self.cfg['mensagem'])
        self.e_msg.setPlaceholderText(P.nome_computador())
        self.e_msg.setMaxLength(120)
        self._msg_timer = QTimer(self)
        self._msg_timer.setSingleShot(True)
        self._msg_timer.setInterval(500)
        self._msg_timer.timeout.connect(lambda: self.mudar('mensagem', self.e_msg.text().strip()))
        self.e_msg.textEdited.connect(lambda _t: self._msg_timer.start())
        lo.addWidget(self.r_pasta_t, 0, 0, Qt.AlignRight)
        lo.addWidget(self.b_pasta, 0, 1, Qt.AlignLeft)
        lo.addWidget(self.r_estilo_t, 1, 0, Qt.AlignRight)
        lo.addWidget(self.c_estilo, 1, 1, Qt.AlignLeft)
        lo.addWidget(self.r_msg_t, 2, 0, Qt.AlignRight)
        lo.addWidget(self.e_msg, 2, 1)
        lo.setColumnStretch(1, 1)
        raiz.addWidget(self.caixa_opcoes)

        # quando começar e quando exigir a senha (no macOS ficam em Tela de Bloqueio; aqui, juntos)
        raiz.addSpacing(4)
        raiz.addWidget(Rotulo('Inatividade e senha', 13, True))
        caixa = Cartao()
        lc = QGridLayout(caixa)
        lc.setContentsMargins(16, 12, 16, 12)
        lc.setHorizontalSpacing(12)
        lc.setVerticalSpacing(10)
        self.c_inativo = _combo(P.INATIVO, self.cfg['inativo'])
        self.c_inativo.currentIndexChanged.connect(lambda: self.mudar('inativo', self.c_inativo.currentData()))
        self.c_exigir = _combo(P.EXIGIR, self.cfg['exigir'])
        self.c_exigir.currentIndexChanged.connect(lambda: self.mudar('exigir', self.c_exigir.currentData()))
        self.k_relogio = QCheckBox('Mostrar com relógio')
        self.k_relogio.setChecked(self.cfg['relogio'])
        self.k_relogio.toggled.connect(lambda v: self.mudar('relogio', bool(v)))
        lc.addWidget(Rotulo('Iniciar Protetor de Tela quando inativo:', 13), 0, 0)
        lc.addWidget(self.c_inativo, 0, 1, Qt.AlignRight)
        lc.addWidget(Rotulo('Exigir senha após o protetor de tela começar\nou a tela ser desligada:', 13), 1, 0)
        lc.addWidget(self.c_exigir, 1, 1, Qt.AlignRight)
        lc.addWidget(self.k_relogio, 2, 0, 1, 2)
        lc.setColumnStretch(0, 1)
        raiz.addWidget(caixa)
        self.r_aviso = Rotulo('', 11, sub=True)
        self.r_aviso.setWordWrap(True)
        raiz.addWidget(self.r_aviso)
        raiz.addStretch(1)
        self.atualizar()

    DESCRICOES = {
        'paisagens': 'As paisagens do sistema, com zoom e deslize lentos e uma fusão entre elas.',
        'fotos': 'As fotos de uma pasta: Ken Burns, Deslizar, Flutuar ou Mosaico.',
        'relogio': 'A hora bem grande e a data, sobre um fundo escuro que muda devagar.',
        'mensagem': 'Um texto que atravessa a tela devagar. Sem texto, o nome do computador.',
        'cor': 'Degradês que giram e mudam de tom lentamente.',
    }

    def atualizar(self):
        nome = self.cfg['protetor']
        for chave, m in self.minis.items():
            m.definir(miniatura(chave, Miniatura.LARG, Miniatura.ALT, self.cfg, self.imagens), chave == nome)
        self.previa.setPixmap(miniatura(nome, 272, 170, self.cfg, self.imagens))
        self.r_nome.setText(P.NOMES[nome])
        self.r_desc.setText(self.DESCRICOES[nome])
        fotos, msg = nome == 'fotos', nome == 'mensagem'
        for w in (self.r_pasta_t, self.b_pasta, self.r_estilo_t, self.c_estilo):
            w.setVisible(fotos)
        for w in (self.r_msg_t, self.e_msg):
            w.setVisible(msg)
        self.caixa_opcoes.setVisible(fotos or msg)
        pasta = os.path.expanduser(self.cfg['fotos_pasta'])
        self.b_pasta.setText(os.path.basename(pasta.rstrip('/')) or pasta)
        self.b_pasta.setToolTip(pasta)
        pol = P.politica_bloqueio(self.cfg)
        if not self.cfg['inativo']:
            self.r_aviso.setText('O protetor está desligado.' + (
                f" A tela bloqueia sozinha depois de {pol['Timeout']} minutos sem uso." if pol['Autolock'] else ''))
        elif pol['Autolock']:
            self.r_aviso.setText('Se o protetor não puder abrir, a tela bloqueia sozinha depois de '
                                 f"{pol['Timeout']} minutos sem uso.")
        else:
            self.r_aviso.setText('Sem senha: ao mexer no computador, o protetor some e a mesa aparece direto.')

    def escolher(self, chave):
        self.mudar('protetor', chave)

    def escolher_pasta(self):
        atual = os.path.expanduser(self.cfg['fotos_pasta'])
        d = QFileDialog.getExistingDirectory(self, 'Escolher a pasta de fotos', atual)
        if d:
            casa = os.path.expanduser('~')
            self.mudar('fotos_pasta', '~' + d[len(casa):] if d.startswith(casa + '/') or d == casa else d)

    def mudar(self, chave, valor):
        if self.cfg.get(chave) == valor:
            return
        self.cfg[chave] = valor
        self._salvar(self.cfg)
        self.atualizar()

    def _salvar_de_verdade(self, cfg):
        P.gravar_config(cfg)
        P.aplicar(cfg)
        P.pedir('recarregar', espera=600)

    def pre_visualizar(self):
        cmd = P.comando_protetor(self.cfg['protetor'], previa=True)
        from PyQt5.QtCore import QProcess
        QProcess.startDetached(cmd[0], cmd[1:])


def main():
    app = QApplication(sys.argv[:1])
    app.setApplicationName('macbook-protetor')
    app.setDesktopFileName('macbook-protetor')
    f = app.font()
    f.setFamily('Inter')
    app.setFont(f)
    janela = Painel()
    janela.show()
    return app.exec_()
