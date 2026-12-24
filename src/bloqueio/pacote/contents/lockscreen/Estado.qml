// Canto superior direito, discreto como no macOS: fonte de entrada (se houver mais de uma), bateria e Wi-Fi.
// Cada parte num Loader: se o módulo do Plasma dela faltar, só ela some.
import QtQuick 2.15
import QtGraphicalEffects 1.15

Row {
    id: estado
    property real escala: 1
    spacing: 14 * escala
    layer.enabled: true
    layer.effect: DropShadow { radius: 5; samples: 11; color: "#45000000"; verticalOffset: 1 }

    Loader {
        anchors.verticalCenter: parent.verticalCenter
        source: "EstadoTeclado.qml"
        onLoaded: item.escala = Qt.binding(function () { return estado.escala })
    }
    Loader {
        anchors.verticalCenter: parent.verticalCenter
        source: "EstadoBateria.qml"
        onLoaded: item.escala = Qt.binding(function () { return estado.escala })
    }
    Loader {
        anchors.verticalCenter: parent.verticalCenter
        source: "EstadoWifi.qml"
        onLoaded: item.escala = Qt.binding(function () { return estado.escala })
    }
}
