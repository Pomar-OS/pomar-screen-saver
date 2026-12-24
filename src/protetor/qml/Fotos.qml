// Fotos: as fotos de uma pasta escolhida, nos estilos do macOS: Ken Burns, Deslizar, Flutuar e Mosaico.
import QtQuick 2.15

Item {
    id: fotos
    readonly property var lista: raiz.d.fotos || []
    readonly property string estilo: raiz.d.estiloFotos || "kenburns"

    Loader {
        anchors.fill: parent
        source: fotos.estilo === "deslizar" ? "FotosDeslizar.qml" : fotos.estilo === "flutuar" ? "FotosFlutuar.qml"
              : fotos.estilo === "mosaico" ? "FotosMosaico.qml" : "FotosKenBurns.qml"
    }
    Text {
        anchors.centerIn: parent
        visible: fotos.lista.length === 0
        text: "Nenhuma foto na pasta escolhida"
        color: "#80ffffff"
        font.family: "Inter"
        font.pixelSize: Math.round(18 * raiz.u)
    }
}
