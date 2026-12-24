// Mensagem: um texto grande que flutua devagar pela tela, sempre inteiro dentro dela (como o protetor do macOS).
// Vai de um ponto a outro, escolhidos dentro da área livre (tela menos o tamanho do texto), com velocidade constante.
import QtQuick 2.15

Rectangle {
    id: m
    color: "black"
    readonly property string texto: raiz.d.mensagem || ""
    readonly property real margem: Math.min(width, height) * 0.04
    readonly property real livreX: Math.max(0, width - t.width - 2 * margem)
    readonly property real livreY: Math.max(0, height - t.height - 2 * margem)

    Text {
        id: t
        objectName: "textoMensagem"
        text: m.texto
        color: "#ebffffff"
        font.family: "Inter Display"
        font.weight: Font.Light
        // texto longo: a fonte diminui até caber na largura (nunca sai da tela)
        font.pixelSize: Math.round(Math.min(m.height * 0.085, (m.width - 2 * m.margem) / Math.max(1, m.texto.length) * 1.9))
        textFormat: Text.PlainText
        x: m.margem + m.livreX / 2
        y: m.margem + m.livreY * 0.4
        opacity: 0
    }

    function proximo() {
        const nx = m.margem + Math.random() * m.livreX
        const ny = m.margem + Math.random() * m.livreY
        const dist = Math.sqrt(Math.pow(nx - t.x, 2) + Math.pow(ny - t.y, 2))
        const d = Math.max(4000, dist / Math.max(1, m.height * 0.05) * 1000)     // velocidade constante e lenta
        ax.duration = d
        ay.duration = d
        ax.to = nx
        ay.to = ny
        ida.restart()
    }
    ParallelAnimation {
        id: ida
        NumberAnimation { id: ax; target: t; property: "x"; easing.type: Easing.InOutSine }
        NumberAnimation { id: ay; target: t; property: "y"; easing.type: Easing.InOutSine }
        onFinished: m.proximo()
    }
    NumberAnimation { target: t; property: "opacity"; from: 0; to: 1; duration: 1500; running: true }
    Component.onCompleted: proximo()
    // a tela mudou de tamanho: traz o texto de volta para dentro
    function dentro() {
        ida.stop()
        t.x = Math.min(Math.max(t.x, m.margem), m.margem + m.livreX)
        t.y = Math.min(Math.max(t.y, m.margem), m.margem + m.livreY)
        proximo()
    }
    onWidthChanged: dentro()
    onHeightChanged: dentro()
    Connections { target: t; function onWidthChanged() { m.dentro() } }
}
