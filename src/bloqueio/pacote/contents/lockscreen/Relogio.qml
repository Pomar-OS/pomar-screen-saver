/*
    O relógio do macOS Sequoia/Tahoe: a data por extenso em cima ("quarta-feira, 24 de dezembro") e a hora
    muito grande embaixo, em branco levemente translúcido, sem segundos.
*/
import QtQuick 2.15
import QtGraphicalEffects 1.15

Item {
    id: relogio
    property real escala: 1
    property date agora: new Date()
    readonly property bool portugues: Qt.locale().name.indexOf("pt") === 0
    readonly property bool doze: Qt.locale().timeFormat(Locale.ShortFormat).toLowerCase().indexOf("a") >= 0

    width: Math.max(data.implicitWidth, hora.implicitWidth)
    height: coluna.height

    Timer {          // acorda uma vez por segundo, mas o texto só muda na virada do minuto
        interval: 1000
        running: true
        repeat: true
        onTriggered: relogio.agora = new Date()
    }

    Column {
        id: coluna
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: -6 * relogio.escala
        layer.enabled: true
        layer.effect: DropShadow { radius: 10; samples: 21; color: "#38000000"; verticalOffset: 1 }

        Text {
            id: data
            anchors.horizontalCenter: parent.horizontalCenter
            text: relogio.portugues ? Qt.formatDate(relogio.agora, "dddd, d 'de' MMMM")
                                    : Qt.formatDate(relogio.agora, "dddd, MMMM d")
            color: "#f2ffffff"
            font.family: "Inter Display"
            font.weight: Font.DemiBold
            font.pixelSize: Math.round(24 * relogio.escala)
        }
        Text {
            id: hora
            anchors.horizontalCenter: parent.horizontalCenter
            text: Qt.formatTime(relogio.agora, relogio.doze ? "h:mm" : "HH:mm")
            color: "#e6ffffff"
            font.family: "Inter Display"
            font.weight: Font.Medium
            font.pixelSize: Math.round(132 * relogio.escala)
            font.letterSpacing: -3 * relogio.escala
        }
    }
}
