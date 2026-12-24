/*
    A foto do usuário em círculo (~/.face.icon, ~/.face ou a do AccountsService, que o greeter já resolve).
    Sem foto: o boneco cinza do macOS, desenhado aqui.
*/
import QtQuick 2.15
import QtGraphicalEffects 1.15

Item {
    id: avatar
    property real tamanho: 64
    property string foto: ""
    property string nome: ""
    width: tamanho
    height: tamanho

    readonly property bool temFoto: imagem.status === Image.Ready

    Image {
        id: imagem
        anchors.fill: parent
        visible: false
        source: avatar.foto.length > 0 ? (avatar.foto.indexOf("/") === 0 ? "file://" + avatar.foto : avatar.foto) : ""
        sourceSize.width: avatar.tamanho * 2
        sourceSize.height: avatar.tamanho * 2
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        cache: false
    }
    Rectangle {
        id: mascara
        anchors.fill: parent
        radius: width / 2
        visible: false
    }
    OpacityMask {
        anchors.fill: parent
        visible: avatar.temFoto
        source: imagem
        maskSource: mascara
    }

    // Sem foto: círculo cinza em degradê com a silhueta branca
    Rectangle {
        anchors.fill: parent
        visible: !avatar.temFoto
        radius: width / 2
        clip: true
        gradient: Gradient {
            GradientStop { position: 0; color: "#a7a9b0" }
            GradientStop { position: 1; color: "#7c7f87" }
        }
        Rectangle {        // cabeça
            width: parent.width * 0.38
            height: width
            radius: width / 2
            color: "#f5f5f7"
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.18
        }
        Rectangle {        // ombros (meio círculo cortado pela borda)
            width: parent.width * 0.74
            height: width
            radius: width / 2
            color: "#f5f5f7"
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.62
        }
    }
    // Borda fina clara, como o macOS
    Rectangle {
        anchors.fill: parent
        radius: width / 2
        color: "transparent"
        border.width: 1
        border.color: "#33ffffff"
    }
}
