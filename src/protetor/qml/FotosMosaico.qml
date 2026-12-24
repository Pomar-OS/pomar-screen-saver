// Mosaico: uma parede de fotos; de tempos em tempos um quadro gira e mostra outra foto.
import QtQuick 2.15

Rectangle {
    id: m
    color: "black"
    property var lista: raiz.d.fotos || []
    property int proximo: 0
    readonly property int colunas: Math.max(3, Math.round(width / (height / 3)))
    readonly property int linhas: 3

    function pegar() {
        if (!lista.length) return ""
        const u = lista[proximo % lista.length]
        proximo += 1
        return u
    }

    Grid {
        id: grade
        anchors.fill: parent
        columns: m.colunas
        spacing: 3
        Repeater {
            id: rep
            model: m.colunas * m.linhas
            delegate: Item {
                id: q
                width: (m.width - (m.colunas - 1) * 3) / m.colunas
                height: (m.height - (m.linhas - 1) * 3) / m.linhas
                function trocar() { giro.restart() }
                Component.onCompleted: img.source = m.pegar()
                Image {
                    id: img
                    anchors.fill: parent
                    fillMode: Image.PreserveAspectCrop
                    sourceSize.width: width
                    sourceSize.height: height
                    asynchronous: true
                    cache: false
                    transform: Scale { id: escala; origin.x: q.width / 2; xScale: 1 }
                }
                SequentialAnimation {
                    id: giro
                    NumberAnimation { target: escala; property: "xScale"; to: 0; duration: 320; easing.type: Easing.InQuad }
                    ScriptAction { script: img.source = m.pegar() }
                    PauseAnimation { duration: 120 }
                    NumberAnimation { target: escala; property: "xScale"; to: 1; duration: 380; easing.type: Easing.OutQuad }
                }
            }
        }
    }
    Timer {
        interval: 1800
        running: m.lista.length > 1
        repeat: true
        onTriggered: rep.itemAt(Math.floor(Math.random() * rep.count)).trocar()
    }
}
