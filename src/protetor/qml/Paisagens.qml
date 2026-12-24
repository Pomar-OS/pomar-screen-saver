// Paisagens: os papéis de parede do sistema (pacote do Pomar e MacTahoe) em Ken Burns, como os aéreos do macOS.
import QtQuick 2.15

Item {
    KenBurns {
        anchors.fill: parent
        lista: raiz.d.imagens || []
    }
    Text {           // sem nenhuma imagem: um aviso discreto em vez de tela preta muda
        anchors.centerIn: parent
        visible: !raiz.d.imagens || raiz.d.imagens.length === 0
        text: "Nenhuma paisagem encontrada"
        color: "#80ffffff"
        font.family: "Inter"
        font.pixelSize: Math.round(18 * raiz.u)
    }
}
