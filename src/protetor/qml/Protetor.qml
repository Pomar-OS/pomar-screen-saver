/*
    Raiz de uma janela do protetor (uma por monitor). "dados" vem do protetor.py:
      protetor, imagens, fotos, estiloFotos, mensagem, relogio, previa, semente.
    Tudo é animado pelo grafo de cena do QtQuick (a GPU move texturas prontas): leve na HD 3000.
*/
import QtQuick 2.15

Rectangle {
    id: raiz
    color: "black"
    width: 1280
    height: 800
    readonly property var d: typeof dados !== "undefined" ? dados : ({ protetor: "cor" })
    readonly property real u: Math.max(0.5, Math.min(width / 1440, height / 900))

    Loader {
        id: protetor
        anchors.fill: parent
        source: {
            const n = raiz.d.protetor
            return n === "paisagens" ? "Paisagens.qml" : n === "fotos" ? "Fotos.qml" : n === "relogio" ? "Relogio.qml"
                 : n === "mensagem" ? "Mensagem.qml" : "Cor.qml"
        }
    }

    // Opção "Mostrar com relógio" (como no macOS): hora e data discretas embaixo
    Loader {
        active: !!raiz.d.relogio
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: raiz.height * 0.07
        sourceComponent: RelogioCanto { escala: raiz.u }
    }

    // A entrada suave do macOS: o protetor aparece do preto
    Rectangle {
        anchors.fill: parent
        color: "black"
        NumberAnimation on opacity { from: 1; to: 0; duration: 1200; easing.type: Easing.InOutQuad }
        visible: opacity > 0
    }
}
