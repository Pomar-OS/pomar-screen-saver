// Deslizar: a foto seguinte entra pela direita empurrando a atual, com uma pausa entre as trocas.
import QtQuick 2.15

Item {
    id: d
    property var lista: raiz.d.fotos || []
    property int indice: 0
    property bool vez: false
    clip: true

    function url(i) { return lista.length ? lista[(i + lista.length) % lista.length] : "" }

    Image {
        id: a
        width: d.width; height: d.height
        fillMode: Image.PreserveAspectCrop
        sourceSize.width: d.width; sourceSize.height: d.height
        asynchronous: true; cache: false
        source: d.url(0)
    }
    Image {
        id: b
        x: d.width
        width: d.width; height: d.height
        fillMode: Image.PreserveAspectCrop
        sourceSize.width: d.width; sourceSize.height: d.height
        asynchronous: true; cache: false
        source: d.url(1)
    }

    Timer {
        interval: 6500
        running: d.lista.length > 1
        repeat: true
        onTriggered: {
            const sai = d.vez ? b : a, entra = d.vez ? a : b
            if (entra.status !== Image.Ready) return        // espera a próxima carregar
            entra.x = d.width
            anim.sai = sai; anim.entra = entra
            anim.restart()
        }
    }
    SequentialAnimation {
        id: anim
        property Item sai
        property Item entra
        ParallelAnimation {
            NumberAnimation { target: anim.sai; property: "x"; to: -d.width * 0.35; duration: 1400; easing.type: Easing.InOutCubic }
            NumberAnimation { target: anim.sai; property: "opacity"; to: 0.0; duration: 1400; easing.type: Easing.InCubic }
            NumberAnimation { target: anim.entra; property: "x"; to: 0; duration: 1400; easing.type: Easing.InOutCubic }
        }
        ScriptAction {
            script: {
                anim.entra.z = 0; anim.sai.z = 1
                anim.sai.opacity = 1
                anim.sai.x = d.width
                d.indice += 1
                anim.sai.source = d.url(d.indice + 1)
                d.vez = !d.vez
            }
        }
    }
}
