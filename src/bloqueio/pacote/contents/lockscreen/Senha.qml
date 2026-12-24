/*
    O campo de senha do macOS: uma pílula translúcida com "Digite a Senha", a seta de enviar quando há texto,
    o símbolo do Caps Lock e o "?" da dica depois de três tentativas. Senha errada: o campo treme.
*/
import QtQuick 2.15

Item {
    id: campo
    objectName: "campoSenha"
    property real escala: 1
    property bool ocupado: false
    property bool capsLock: false
    property bool dica: false
    property bool mostrandoDica: false
    readonly property string texto: entrada.text
    readonly property bool temFoco: entrada.activeFocus
    property real deslocamento: 0

    signal enviado(string texto)
    signal digitou()
    signal cancelado()

    width: 212 * escala
    height: 30 * escala
    transform: Translate { x: campo.deslocamento }

    function limpar() { entrada.text = ""; mostrandoDica = false }
    function focar() { entrada.forceActiveFocus() }
    function inserir(t) { entrada.insert(entrada.cursorPosition, t); entrada.forceActiveFocus() }
    function tremer() { tremor.restart() }

    // O tremor do macOS: rápido, amortecido, só na horizontal
    SequentialAnimation {
        id: tremor
        objectName: "tremor"
        property real a: 14 * campo.escala
        NumberAnimation { target: campo; property: "deslocamento"; to: -tremor.a; duration: 45; easing.type: Easing.OutQuad }
        NumberAnimation { target: campo; property: "deslocamento"; to: tremor.a; duration: 70; easing.type: Easing.InOutQuad }
        NumberAnimation { target: campo; property: "deslocamento"; to: -tremor.a * 0.8; duration: 70; easing.type: Easing.InOutQuad }
        NumberAnimation { target: campo; property: "deslocamento"; to: tremor.a * 0.6; duration: 65; easing.type: Easing.InOutQuad }
        NumberAnimation { target: campo; property: "deslocamento"; to: -tremor.a * 0.35; duration: 60; easing.type: Easing.InOutQuad }
        NumberAnimation { target: campo; property: "deslocamento"; to: tremor.a * 0.15; duration: 55; easing.type: Easing.InOutQuad }
        NumberAnimation { target: campo; property: "deslocamento"; to: 0; duration: 50; easing.type: Easing.OutQuad }
    }

    // Cancelar (×), à esquerda, como no macOS quando há algo digitado
    Rectangle {
        id: cancelar
        width: 20 * campo.escala
        height: width
        radius: width / 2
        anchors.right: pilula.left
        anchors.rightMargin: 8 * campo.escala
        anchors.verticalCenter: pilula.verticalCenter
        color: areaCancelar.pressed ? "#66ffffff" : "#33ffffff"
        opacity: entrada.text.length > 0 ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 180 } }
        Glifo { anchors.fill: parent; tipo: "x"; cor: "white" }
        MouseArea { id: areaCancelar; anchors.fill: parent; onClicked: campo.cancelado() }
    }

    Rectangle {
        id: pilula
        anchors.fill: parent
        radius: height / 2
        color: entrada.activeFocus ? "#38ffffff" : "#2affffff"
        border.width: 1
        border.color: "#4dffffff"
        Behavior on color { ColorAnimation { duration: 200 } }

        TextInput {
            id: entrada
            objectName: "entrada"
            anchors.left: parent.left
            anchors.right: direita.left
            anchors.leftMargin: 13 * campo.escala
            anchors.rightMargin: 4 * campo.escala
            anchors.verticalCenter: parent.verticalCenter
            echoMode: TextInput.Password
            passwordCharacter: "\u25cf"
            passwordMaskDelay: 0
            color: "white"
            selectionColor: "#80ffffff"
            font.family: "Inter"
            font.pixelSize: Math.round((entrada.text.length > 0 ? 10 : 13) * campo.escala)
            font.letterSpacing: entrada.text.length > 0 ? 2 * campo.escala : 0
            clip: true
            focus: true
            inputMethodHints: Qt.ImhHiddenText | Qt.ImhSensitiveData | Qt.ImhNoAutoUppercase | Qt.ImhNoPredictiveText
            onTextEdited: campo.digitou()
            onAccepted: campo.enviado(text)
            Keys.onEscapePressed: { campo.cancelado(); event.accepted = true }

            Text {
                anchors.verticalCenter: parent.verticalCenter
                x: 3 * campo.escala
                visible: entrada.text.length === 0
                text: "Digite a Senha"
                color: "#b3ffffff"
                font.family: "Inter"
                font.pixelSize: Math.round(13 * campo.escala)
            }
        }

        // Lado direito: seta (com texto), Caps Lock e dica
        Row {
            id: direita
            anchors.right: parent.right
            anchors.rightMargin: 5 * campo.escala
            anchors.verticalCenter: parent.verticalCenter
            spacing: 4 * campo.escala

            Item {
                width: 18 * campo.escala
                height: width
                visible: campo.capsLock
                Glifo { anchors.fill: parent; tipo: "caps"; cor: "#e6ffffff" }
            }
            Rectangle {      // "?" da dica
                width: 20 * campo.escala
                height: width
                radius: width / 2
                visible: campo.dica && entrada.text.length === 0
                color: areaDica.pressed ? "#80ffffff" : "#40ffffff"
                Glifo { anchors.fill: parent; tipo: "dica"; cor: "white" }
                MouseArea { id: areaDica; anchors.fill: parent; onClicked: campo.mostrandoDica = !campo.mostrandoDica }
            }
            Rectangle {      // seta de enviar
                width: 20 * campo.escala
                height: width
                radius: width / 2
                visible: entrada.text.length > 0
                color: "white"
                opacity: campo.ocupado ? 0.45 : (areaSeta.pressed ? 0.7 : 0.92)
                Glifo { anchors.fill: parent; tipo: "seta"; cor: "#3a3a3c" }
                MouseArea { id: areaSeta; anchors.fill: parent; onClicked: campo.enviado(entrada.text) }
            }
        }
    }
}
