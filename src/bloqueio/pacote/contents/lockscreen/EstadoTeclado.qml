// Fonte de entrada (layout do teclado): só aparece se houver mais de uma, como no macOS. Clicar troca.
import QtQuick 2.15
import org.kde.plasma.workspace.components 2.0 as PW

Rectangle {
    id: teclado
    property real escala: 1
    visible: trocador.hasMultipleKeyboardLayouts
    width: visible ? rotulo.implicitWidth + 10 * escala : 0
    height: 18 * escala
    radius: 4 * escala
    color: "transparent"
    border.width: 1
    border.color: "#d9ffffff"

    PW.KeyboardLayoutSwitcher {
        id: trocador
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton      // o clique (e a roda) já trocam o layout no próprio componente
    }
    Text {
        id: rotulo
        anchors.centerIn: parent
        text: String(trocador.layoutNames.shortName || "").toUpperCase()
        color: "white"
        font.family: "Inter"
        font.pixelSize: Math.round(11 * teclado.escala)
        font.weight: Font.DemiBold
    }
}
