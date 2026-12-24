// Flutuar: fotos com moldura branca sobem devagar, em profundidades diferentes (as pequenas, ao fundo e mais lentas).
import QtQuick 2.15

Rectangle {
    id: f
    property var lista: raiz.d.fotos || []
    property int proximo: 0
    gradient: Gradient {
        GradientStop { position: 0; color: "#1c1c22" }
        GradientStop { position: 1; color: "#050507" }
    }

    function pegar() {
        if (!lista.length) return ""
        const u = lista[proximo % lista.length]
        proximo += 1
        return u
    }

    Repeater {
        model: 7
        delegate: Item {
            id: cartao
            objectName: "cartaoFoto"
            property real prof: 0.55 + (index % 4) * 0.15          // 0.55 (fundo) .. 1.0 (frente)
            property real lado: f.height * 0.30 * prof
            width: lado * 1.33 + 16
            height: lado + 16
            z: prof
            // só aparece depois que a foto está decodificada (no tamanho do cartão), com uma fusão
            readonly property bool pronta: foto.status === Image.Ready
            opacity: pronta ? 0.55 + 0.45 * prof : 0
            Behavior on opacity { NumberAnimation { duration: 900; easing.type: Easing.InOutQuad } }
            rotation: 0
            y: f.height

            function recomecar(inicio) {
                foto.source = f.pegar()
                x = Math.random() * (f.width - width)
                rotation = (Math.random() * 2 - 1) * 5
                subir.duration = (30000 + Math.random() * 8000) / prof
                subir.from = inicio ? f.height * (Math.random() * 1.1) - height * 0.2 : f.height + 20
                subir.restart()
            }
            Component.onCompleted: recomecar(true)

            NumberAnimation {
                id: subir
                target: cartao
                property: "y"
                to: -cartao.height - 30
                easing.type: Easing.Linear
                onFinished: cartao.recomecar(false)
            }

            Rectangle {      // sombra simples (sem efeito: barata)
                anchors.fill: parent
                anchors.margins: -2
                anchors.topMargin: 6
                anchors.leftMargin: 5
                color: "#55000000"
                radius: 4
            }
            Rectangle {
                anchors.fill: parent
                color: cartao.pronta ? "#f6f6f3" : "#2a2a2e"     // reserva escura e neutra, nunca branca
                radius: 2
                Image {
                    id: foto
                    anchors.fill: parent
                    anchors.margins: 8
                    fillMode: Image.PreserveAspectCrop
                    sourceSize.width: Math.round(width)
                    sourceSize.height: Math.round(height)
                    asynchronous: true
                    cache: false
                }
            }
        }
    }
}
