/*
    Tela de bloqueio do Pomar OS, no estilo do macOS (Sequoia/Tahoe).
    Raiz exigida pelo kscreenlocker_greet (Plasma 5.27): as propriedades e sinais abaixo são procurados pelo
    greeter pelo nome. A interface fica em Tela.qml; as partes que dependem de módulos do Plasma (bateria,
    Wi-Fi, teclado, Caps Lock, Em Reprodução) ficam em Loaders: se um módulo faltar, só aquela parte some,
    e a senha continua funcionando. Se este arquivo falhar ao carregar, o próprio greeter usa o bloqueio
    embutido (qrc:/fallbacktheme), então nunca se fica trancado do lado de fora.
*/
import QtQuick 2.15

Item {
    id: root

    // Propriedades "mágicas" que o kscreenlocker procura
    property bool viewVisible: false
    property bool suspendToRamSupported: false
    property bool suspendToDiskSupported: false
    property string notification

    // Sinais "mágicos"
    signal suspendToDisk()
    signal suspendToRam()
    signal clearPassword()

    implicitWidth: 1280
    implicitHeight: 800

    Tela {
        id: tela
        anchors.fill: parent
    }

    Connections {
        target: root
        function onClearPassword() { tela.limpar() }
    }
}
