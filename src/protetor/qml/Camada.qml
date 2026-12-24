// Uma camada do Ken Burns: entra com fusão e faz um zoom e um deslize lentos.
import QtQuick 2.15

Item {
    id: cam
    anchors.fill: parent
    opacity: 0
    property real duracao: 11000
    property real fusao: 2600
    property real x0: 0
    property real x1: 0
    property real y0: 0
    property real y1: 0
    property real s0: 1
    property real s1: 1.1
    signal falhou()

    function mostrar(url) {
        const zoomEntra = Math.random() < 0.5
        s0 = zoomEntra ? 1.02 : 1.14
        s1 = zoomEntra ? 1.14 : 1.02
        const dx = width * 0.05, dy = height * 0.04
        x0 = (Math.random() * 2 - 1) * dx; x1 = (Math.random() * 2 - 1) * dx
        y0 = (Math.random() * 2 - 1) * dy; y1 = (Math.random() * 2 - 1) * dy
        if (img.source == url && img.status === Image.Ready) movimento.restart()
        else img.source = url
    }

    Image {
        id: img
        width: cam.width
        height: cam.height
        fillMode: Image.PreserveAspectCrop
        sourceSize.width: Math.round(cam.width * 1.15)
        sourceSize.height: Math.round(cam.height * 1.15)
        asynchronous: true
        cache: false
        smooth: true
        onStatusChanged: {
            if (status === Image.Ready) movimento.restart()
            else if (status === Image.Error) cam.falhou()
        }
    }

    ParallelAnimation {
        id: movimento
        NumberAnimation { target: cam; property: "opacity"; from: 0; to: 1; duration: cam.fusao; easing.type: Easing.InOutQuad }
        NumberAnimation { target: img; property: "scale"; from: cam.s0; to: cam.s1; duration: cam.duracao + cam.fusao }
        NumberAnimation { target: img; property: "x"; from: cam.x0; to: cam.x1; duration: cam.duracao + cam.fusao }
        NumberAnimation { target: img; property: "y"; from: cam.y0; to: cam.y1; duration: cam.duracao + cam.fusao }
    }
}
