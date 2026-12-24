/*
    Em Reprodução na tela de bloqueio, como no macOS: capa, título, artista e os controles.
    Pelo motor "mpris2" do Plasma (qualquer player: Música, VLC, o YouTube no Chrome). Sem nada tocando, some.
*/
import QtQuick 2.15
import QtGraphicalEffects 1.15
import org.kde.plasma.core 2.0 as PlasmaCore

Item {
    id: cartao
    property real escala: 1
    signal usado()

    readonly property var player: mpris.data["@multiplex"]
    readonly property bool temPlayer: mpris.sources.length > 1 && !!player
    readonly property string situacao: temPlayer ? String(player.PlaybackStatus || "") : ""
    readonly property bool tocando: situacao === "Playing"
    readonly property var meta: temPlayer && player.Metadata ? player.Metadata : ({})
    readonly property string titulo: {
        const t = meta["xesam:title"]
        if (t) return String(t)
        const url = meta["xesam:url"] ? String(meta["xesam:url"]) : ""
        return url ? decodeURIComponent(url.substring(url.lastIndexOf("/") + 1)) : ""
    }
    readonly property string artista: {
        const a = meta["xesam:artist"] || meta["xesam:albumArtist"] || []
        let s = Array.isArray(a) ? a.join(", ") : String(a)
        if (s.indexOf("QVariant(") === 0) s = ""          // player que manda a lista num formato estranho
        return s.length > 0 ? s : (temPlayer ? String(player.Identity || "") : "")
    }
    readonly property string capa: meta["mpris:artUrl"] ? String(meta["mpris:artUrl"]) : ""

    visible: temPlayer && (situacao === "Playing" || situacao === "Paused")
    width: 340 * escala
    height: visible ? 66 * escala : 0

    PlasmaCore.DataSource {
        id: mpris
        engine: "mpris2"
        connectedSources: ["@multiplex"]
        function operar(op) {
            const s = serviceForSource("@multiplex")
            s.startOperationCall(s.operationDescription(op))
        }
    }

    Rectangle {
        anchors.fill: parent
        radius: 18 * cartao.escala
        color: "#47202024"
        border.width: 1
        border.color: "#26ffffff"
    }

    Row {
        anchors.fill: parent
        anchors.margins: 11 * cartao.escala
        spacing: 11 * cartao.escala

        Item {
            id: caixaCapa
            width: 44 * cartao.escala
            height: width
            anchors.verticalCenter: parent.verticalCenter
            Rectangle {
                anchors.fill: parent
                radius: 7 * cartao.escala
                color: "#40ffffff"
                visible: imgCapa.status !== Image.Ready
                Text {
                    anchors.centerIn: parent
                    text: "\u266b"
                    color: "#ccffffff"
                    font.pixelSize: Math.round(22 * cartao.escala)
                }
            }
            Image {
                id: imgCapa
                anchors.fill: parent
                source: cartao.capa
                sourceSize.width: width * 2
                sourceSize.height: height * 2
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
                visible: false
            }
            Rectangle { id: mascaraCapa; anchors.fill: parent; radius: 7 * cartao.escala; visible: false }
            OpacityMask {
                anchors.fill: parent
                source: imgCapa
                maskSource: mascaraCapa
                visible: imgCapa.status === Image.Ready
            }
        }

        Column {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width - caixaCapa.width - botoes.width - 2 * parent.spacing
            spacing: 2 * cartao.escala
            Text {
                width: parent.width
                text: cartao.titulo.length > 0 ? cartao.titulo : "Sem título"
                elide: Text.ElideRight
                color: "white"
                font.family: "Inter"
                font.weight: Font.DemiBold
                font.pixelSize: Math.round(13 * cartao.escala)
                textFormat: Text.PlainText
            }
            Text {
                width: parent.width
                text: cartao.artista
                elide: Text.ElideRight
                color: "#bfffffff"
                font.family: "Inter"
                font.pixelSize: Math.round(12 * cartao.escala)
                textFormat: Text.PlainText
            }
        }

        Row {
            id: botoes
            anchors.verticalCenter: parent.verticalCenter
            spacing: 4 * cartao.escala
            Repeater {
                model: [
                    { tipo: "anterior", op: "Previous", pode: cartao.temPlayer && !!cartao.player.CanGoPrevious },
                    { tipo: cartao.tocando ? "pausa" : "play", op: "PlayPause", pode: cartao.temPlayer && !!cartao.player.CanControl },
                    { tipo: "proxima", op: "Next", pode: cartao.temPlayer && !!cartao.player.CanGoNext }
                ]
                delegate: Item {
                    width: 28 * cartao.escala
                    height: width
                    opacity: modelData.pode ? 1 : 0.35
                    Rectangle {
                        anchors.fill: parent
                        radius: width / 2
                        color: area.pressed ? "#40ffffff" : (area.containsMouse ? "#1fffffff" : "transparent")
                    }
                    Glifo {
                        anchors.centerIn: parent
                        width: (modelData.op === "PlayPause" ? 18 : 16) * cartao.escala
                        height: width
                        tipo: modelData.tipo
                        cor: "white"
                    }
                    MouseArea {
                        id: area
                        anchors.fill: parent
                        hoverEnabled: true
                        enabled: modelData.pode
                        onClicked: { cartao.usado(); mpris.operar(modelData.op) }
                    }
                }
            }
        }
    }
}
