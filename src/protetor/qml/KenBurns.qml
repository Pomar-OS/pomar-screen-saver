/*
    Ken Burns com fusão: cada imagem entra devagar, com um zoom e um deslize lentos, e se funde na seguinte.
    Usado pelo Paisagens e pelo estilo "Ken Burns" do Fotos. Duas camadas que se revezam: nunca mais de duas
    imagens na memória, decodificadas no tamanho da tela (sourceSize), em segundo plano.
*/
import QtQuick 2.15

Item {
    id: kb
    property var lista: []
    property real duracao: 11000        // tempo de cada imagem
    property real fusao: 2600
    property int indice: -1
    property int vez: 0
    property int falhas: 0
    clip: true

    function proxima() {
        if (!lista || lista.length === 0) return
        indice = (indice + 1) % lista.length
        const camada = vez === 0 ? a : b
        vez = 1 - vez
        camada.mostrar(lista[indice])
    }

    function falhou() {          // imagem ilegível: pula para a seguinte (sem rodar em círculo se todas falharem)
        falhas += 1
        if (falhas < lista.length) proxima()
    }

    Component.onCompleted: proxima()

    Timer {
        id: troca
        interval: kb.duracao - kb.fusao
        repeat: true
        running: kb.lista && kb.lista.length > 1
        onTriggered: kb.proxima()
    }

    Camada { id: a; z: kb.vez === 1 ? 1 : 0; duracao: kb.duracao; fusao: kb.fusao; onFalhou: kb.falhou() }
    Camada { id: b; z: kb.vez === 0 ? 1 : 0; duracao: kb.duracao; fusao: kb.fusao; onFalhou: kb.falhou() }
}
