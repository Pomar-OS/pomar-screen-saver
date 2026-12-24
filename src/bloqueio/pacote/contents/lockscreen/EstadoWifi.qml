// Wi-Fi pelo módulo QML do plasma-nm: o leque do macOS com o nível do sinal. Sem Wi-Fi conectado, não aparece.
import QtQuick 2.15
import org.kde.plasma.networkmanagement 0.2 as PlasmaNM

Item {
    id: wifi
    property real escala: 1
    // ícones do plasma-nm: network-wireless-connected-80, network-wireless-60-locked, ...
    readonly property string icone: String(conexao.connectionIcon || "")
    readonly property var nivelLido: icone.match(/^network-wireless-(?:connected-)?(\d+)/)
    readonly property int nivel: nivelLido ? Math.max(1, Math.min(4, Math.round(parseInt(nivelLido[1], 10) / 25))) : 0
    visible: nivel > 0
    width: visible ? 20 * escala : 0
    height: 18 * escala

    PlasmaNM.ConnectionIcon { id: conexao }

    Glifo {
        anchors.fill: parent
        tipo: "wifi"
        nivel: wifi.nivel
    }
}
