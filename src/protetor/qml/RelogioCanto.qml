// A hora sobre o protetor ("Mostrar com relógio")
import QtQuick 2.15
import QtGraphicalEffects 1.15

Column {
    id: c
    property real escala: 1
    property date agora: new Date()
    spacing: 0
    Timer { interval: 1000; running: true; repeat: true; onTriggered: c.agora = new Date() }
    layer.enabled: true
    layer.effect: DropShadow { radius: 12; samples: 25; color: "#80000000"; verticalOffset: 1 }
    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        text: Qt.formatTime(c.agora, "HH:mm")
        color: "#e6ffffff"
        font.family: "Inter Display"
        font.weight: Font.Medium
        font.pixelSize: Math.round(64 * c.escala)
    }
    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        text: Qt.formatDate(c.agora, Qt.locale().name.indexOf("pt") === 0 ? "dddd, d 'de' MMMM" : "dddd, MMMM d")
        color: "#d9ffffff"
        font.family: "Inter"
        font.weight: Font.DemiBold
        font.pixelSize: Math.round(17 * c.escala)
    }
}
