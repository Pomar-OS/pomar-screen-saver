/*
    Relógio: a hora bem grande e fina sobre um degradê escuro que muda devagar, a data por extenso embaixo.
    A cada minuto o relógio troca de lugar com uma fusão (protege a tela de marcar).
*/
import QtQuick 2.15

Rectangle {
    id: r
    property date agora: new Date()
    readonly property bool portugues: Qt.locale().name.indexOf("pt") === 0
    gradient: Gradient {
        GradientStop { position: 0; color: fundo.c1 }
        GradientStop { position: 1; color: fundo.c2 }
    }
    QtObject {
        id: fundo
        property color c1: "#0d1730"
        property color c2: "#02040a"
    }
    SequentialAnimation {
        running: true
        loops: Animation.Infinite
        ColorAnimation { target: fundo; property: "c1"; to: "#1b0f2e"; duration: 40000 }
        ColorAnimation { target: fundo; property: "c1"; to: "#0a2229"; duration: 40000 }
        ColorAnimation { target: fundo; property: "c1"; to: "#0d1730"; duration: 40000 }
    }

    Timer {
        interval: 1000; running: true; repeat: true
        onTriggered: {
            const antes = r.agora.getMinutes()
            r.agora = new Date()
            if (r.agora.getMinutes() !== antes) mudar.restart()
        }
    }

    Item {
        id: bloco
        width: coluna.width
        height: coluna.height
        x: (r.width - width) / 2
        y: (r.height - height) / 2 - r.height * 0.03
        Column {
            id: coluna
            spacing: -r.height * 0.012
            Text {
                id: hora
                anchors.horizontalCenter: parent.horizontalCenter
                text: Qt.formatTime(r.agora, "HH:mm")
                color: "#f0ffffff"
                font.family: "Inter Display"
                font.weight: Font.ExtraLight
                font.pixelSize: Math.round(r.height * 0.27)
                font.letterSpacing: -r.height * 0.006
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: (r.portugues ? Qt.formatDate(r.agora, "dddd, d 'de' MMMM") : Qt.formatDate(r.agora, "dddd, MMMM d")).toUpperCase()
                color: "#a6ffffff"
                font.family: "Inter"
                font.weight: Font.Medium
                font.pixelSize: Math.round(r.height * 0.022)
                font.letterSpacing: r.height * 0.004
            }
        }
    }

    SequentialAnimation {
        id: mudar
        NumberAnimation { target: bloco; property: "opacity"; to: 0; duration: 900; easing.type: Easing.InOutQuad }
        ScriptAction {
            script: {
                bloco.x = (r.width - bloco.width) / 2 + (Math.random() * 2 - 1) * r.width * 0.12
                bloco.y = (r.height - bloco.height) / 2 + (Math.random() * 2 - 1) * r.height * 0.14
            }
        }
        NumberAnimation { target: bloco; property: "opacity"; to: 1; duration: 900; easing.type: Easing.InOutQuad }
    }
}
