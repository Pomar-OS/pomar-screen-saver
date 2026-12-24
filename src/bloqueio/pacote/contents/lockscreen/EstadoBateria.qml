// Bateria (motor "powermanagement" do Plasma). Sem bateria (desktop, MacBook sem bateria), não aparece.
import QtQuick 2.15
import org.kde.plasma.core 2.0 as PlasmaCore

Row {
    id: bateria
    property real escala: 1
    readonly property var dados: fonte.data["Battery"]
    readonly property var tomada: fonte.data["AC Adapter"]
    readonly property bool tem: !!(dados && dados["Has Cumulative"])
    readonly property int nivel: dados && dados["Percent"] !== undefined ? dados["Percent"] : 0
    readonly property bool carregando: !!(tomada && tomada["Plugged in"])
    visible: tem
    spacing: 5 * escala

    PlasmaCore.DataSource {
        id: fonte
        engine: "powermanagement"
        connectedSources: ["Battery", "AC Adapter"]
    }
    Text {
        anchors.verticalCenter: parent.verticalCenter
        text: bateria.nivel + "%"
        color: "white"
        font.family: "Inter"
        font.pixelSize: Math.round(13 * bateria.escala)
        font.weight: Font.Medium
    }
    Glifo {
        anchors.verticalCenter: parent.verticalCenter
        width: 26 * bateria.escala
        height: 20 * bateria.escala
        tipo: "bateria"
        nivel: bateria.nivel
        carregando: bateria.carregando
    }
}
