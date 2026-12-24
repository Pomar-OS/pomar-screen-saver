/*
    A tela de bloqueio em si. Só usa QtQuick e QtGraphicalEffects (sempre presentes); o que vem do Plasma fica
    em Loaders (Estado.qml, CapsLock.qml, EmReproducao.qml).

    Contexto dado pelo kscreenlocker_greet:
      authenticator          tryUnlock(), respond(senha); sinais failed, succeeded, prompt, promptForSecret,
                             infoMessage, errorMessage
      kscreenlocker_userName / kscreenlocker_userImage
      wallpaper              o item do papel de parede configurado em kscreenlockerrc (o mesmo da mesa)
      config                 as opções de config.xml (kscreenlockerrc [Greeter][LnF][General])
*/
import QtQuick 2.15
import QtGraphicalEffects 1.15

Item {
    id: tela
    objectName: "tela"

    // ---- estado
    property bool ativa: false              // o campo de senha aparece (algum toque, tecla ou movimento)
    property bool pediuSenha: false         // o PAM já pediu a senha
    property bool chamouDesbloqueio: false
    property bool verificando: false        // senha enviada, esperando a resposta
    property bool semSenha: false           // a conta não tem senha: mostra o botão Desbloquear
    property string pendente: ""            // senha digitada antes de o PAM pedir
    property int falhas: 0
    property string mensagem: ""
    property real fator: ativa ? 1 : 0      // 0 = papel de parede nítido; 1 = desfocado e escurecido
    Behavior on fator { NumberAnimation { duration: 450; easing.type: Easing.InOutQuad } }

    readonly property var autenticador: typeof authenticator !== "undefined" ? authenticator : null
    readonly property var opcoes: typeof config !== "undefined" ? config : null
    readonly property string login: typeof kscreenlocker_userName !== "undefined" ? kscreenlocker_userName : ""
    readonly property string foto: typeof kscreenlocker_userImage !== "undefined" ? kscreenlocker_userImage : ""
    readonly property string nomeVisivel: {
        const n = opcoes && opcoes.nomeCompleto ? String(opcoes.nomeCompleto) : ""
        if (n.length > 0) return n
        return login.length > 0 ? login.charAt(0).toUpperCase() + login.slice(1) : ""
    }
    readonly property bool mostrarEmReproducao: !opcoes || opcoes.mostrarEmReproducao !== false
    readonly property real u: Math.max(0.6, Math.min(width / 1440, height / 900))   // escala da tela

    function limpar() {
        senha.limpar()
        pendente = ""
        ativa = false
    }

    function acordar() {
        ativa = true
        esconder.restart()
        if (!chamouDesbloqueio && autenticador) {
            chamouDesbloqueio = true
            autenticador.tryUnlock()
        }
        if (!semSenha) senha.focar()
    }

    function enviar(texto) {
        if (verificando || texto.length === 0) return
        if (!pediuSenha) {       // o PAM ainda não pediu: guarda e manda quando pedir
            pendente = texto
            acordar()
            return
        }
        verificando = true
        mensagem = ""
        autenticador.respond(texto)
    }

    Connections {
        target: tela.autenticador
        ignoreUnknownSignals: true
        function onFailed() {
            tela.verificando = false
            tela.pediuSenha = false
            tela.falhas += 1
            senha.tremer()
            senha.limpar()
            tela.mensagem = ""
            novaTentativa.restart()
        }
        function onSucceeded() {
            if (tela.pediuSenha || tela.verificando) {
                Qt.quit()
            } else {
                tela.semSenha = true
                tela.ativa = true
            }
        }
        function onPrompt(msg) {           // pedido que não é segredo (raro: módulos PAM extras)
            tela.pediuSenha = true
            tela.mensagem = msg
        }
        function onPromptForSecret(msg) {
            tela.pediuSenha = true
            if (tela.pendente.length > 0) {
                const p = tela.pendente
                tela.pendente = ""
                tela.enviar(p)
            }
        }
        function onInfoMessage(msg) { tela.mensagem = msg }
        function onErrorMessage(msg) { tela.mensagem = msg }
    }

    // Depois de errar, recomeça a conversa com o PAM (como o macOS: dá para tentar de novo logo)
    Timer {
        id: novaTentativa
        interval: 900
        onTriggered: if (tela.autenticador) tela.autenticador.tryUnlock()
    }

    // Sem uso por um tempo, o campo some e o papel de parede volta a ficar nítido
    Timer {
        id: esconder
        interval: 20000
        onTriggered: if (senha.texto.length === 0 && !tela.verificando) tela.ativa = false
    }

    // Como o macOS ao acordar: o campo já aparece (some sozinho se ninguém mexer)
    Timer { interval: 350; running: true; onTriggered: tela.acordar() }

    Component.onCompleted: {
        if (typeof wallpaper !== "undefined" && wallpaper) {
            // o greeter já desenha o papel de parede por baixo; usamos o mesmo item para o desfoque
            desfoque.source = wallpaper
        }
    }

    // ---- fundo
    Image {        // só quando não há papel de parede do greeter (testes, prévia)
        id: fundoReserva
        anchors.fill: parent
        visible: typeof wallpaper === "undefined" || !wallpaper
        source: visible && opcoes && opcoes.fundoReserva ? opcoes.fundoReserva : ""
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        Rectangle {
            anchors.fill: parent
            visible: fundoReserva.status !== Image.Ready
            gradient: Gradient {
                GradientStop { position: 0; color: "#2b3f73" }
                GradientStop { position: 1; color: "#7a4b8f" }
            }
        }
    }
    FastBlur {
        id: desfoque
        anchors.fill: parent
        source: fundoReserva.visible ? fundoReserva : null
        radius: 64
        cached: true
        transparentBorder: false
        opacity: tela.fator
        visible: opacity > 0.01
    }
    Rectangle {
        anchors.fill: parent
        color: "black"
        opacity: 0.08 + 0.17 * tela.fator
    }

    // Qualquer toque ou movimento acorda a tela
    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        property point ultimo: Qt.point(-1, -1)
        onPressed: tela.acordar()
        onPositionChanged: {
            // ignora o primeiro evento (o cursor "aparece" ao abrir a tela)
            if (ultimo.x >= 0 && (Math.abs(mouse.x - ultimo.x) + Math.abs(mouse.y - ultimo.y)) > 2) tela.acordar()
            ultimo = Qt.point(mouse.x, mouse.y)
        }
    }

    // ---- topo direito: teclado, bateria, Wi-Fi
    Loader {
        id: estado
        anchors { top: parent.top; right: parent.right; topMargin: 9 * tela.u; rightMargin: 16 * tela.u }
        source: "Estado.qml"
        onLoaded: item.escala = Qt.binding(function () { return tela.u })
    }

    // ---- relógio
    Relogio {
        id: relogio
        anchors.horizontalCenter: parent.horizontalCenter
        y: tela.height * 0.075
        escala: tela.u
    }

    // ---- Em Reprodução (como o macOS mostra na tela de bloqueio)
    Loader {
        id: emReproducao
        active: tela.mostrarEmReproducao
        anchors.horizontalCenter: parent.horizontalCenter
        y: relogio.y + relogio.height + 26 * tela.u
        source: "EmReproducao.qml"
        onLoaded: {
            item.escala = Qt.binding(function () { return tela.u })
            item.usado.connect(function () { tela.acordar() })
        }
    }

    // ---- Caps Lock (estado vindo do Plasma; sem ele, o ícone simplesmente não aparece)
    Loader {
        id: capsLock
        source: "CapsLock.qml"
        readonly property bool ligado: item ? item.ligado : false
    }

    // ---- usuário e senha, na parte de baixo
    Column {
        id: bloco
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: tela.height * 0.085
        spacing: 10 * tela.u

        Avatar {
            anchors.horizontalCenter: parent.horizontalCenter
            tamanho: 64 * tela.u
            foto: tela.foto
            nome: tela.nomeVisivel
        }

        Text {
            id: nome
            anchors.horizontalCenter: parent.horizontalCenter
            text: tela.nomeVisivel
            color: "white"
            font.family: "Inter"
            font.pixelSize: Math.round(15 * tela.u)
            font.weight: Font.DemiBold
            layer.enabled: true
            layer.effect: DropShadow { radius: 6; samples: 13; color: "#50000000"; verticalOffset: 1 }
        }

        Item {
            width: senha.width
            height: senha.height
            anchors.horizontalCenter: parent.horizontalCenter

            Senha {
                id: senha
                escala: tela.u
                visible: !tela.semSenha
                opacity: tela.ativa ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 300 } }
                enabled: !tela.verificando && !novaTentativa.running
                ocupado: tela.verificando
                capsLock: capsLock.ligado
                dica: tela.falhas >= 3
                onEnviado: tela.enviar(texto)
                onDigitou: tela.acordar()
                onCancelado: tela.limpar()
            }

            // Conta sem senha: um botão, como o macOS na mesma situação
            Rectangle {
                visible: tela.semSenha
                anchors.centerIn: parent
                width: 150 * tela.u
                height: 30 * tela.u
                radius: height / 2
                color: botaoSemSenha.pressed ? "#55ffffff" : "#33ffffff"
                border.color: "#40ffffff"
                Text {
                    anchors.centerIn: parent
                    text: "Desbloquear"
                    color: "white"
                    font.family: "Inter"
                    font.pixelSize: Math.round(13 * tela.u)
                }
                MouseArea { id: botaoSemSenha; anchors.fill: parent; onClicked: Qt.quit() }
                Keys.onReturnPressed: Qt.quit()
                focus: tela.semSenha
            }
        }

        // Mensagens do PAM, Caps Lock e a dica depois de três tentativas
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            width: 380 * tela.u
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#e6ffffff"
            font.family: "Inter"
            font.pixelSize: Math.round(12 * tela.u)
            opacity: text.length > 0 && tela.ativa ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 250 } }
            text: {
                if (tela.mensagem.length > 0) return tela.mensagem
                if (senha.mostrandoDica)
                    return "Se você esqueceu a senha, entre como outro administrador e redefina-a em Usuários e Grupos."
                return ""
            }
            layer.enabled: true
            layer.effect: DropShadow { radius: 5; samples: 11; color: "#60000000"; verticalOffset: 1 }
        }
    }

    // Teclas: qualquer uma acorda; Esc esconde (o kscreenlocker apaga a tela com Esc)
    Keys.onPressed: {
        if (event.key === Qt.Key_Escape) {
            tela.limpar()
            event.accepted = true
            return
        }
        const tinha = senha.temFoco
        tela.acordar()
        // a primeira tecla, antes de o campo ter foco, não se perde
        if (!tinha && event.text.length > 0 && event.text.charCodeAt(0) >= 32) {
            senha.inserir(event.text)
            event.accepted = true
        } else {
            event.accepted = false
        }
    }
    focus: true
}
