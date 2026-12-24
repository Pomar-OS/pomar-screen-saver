/*
    Símbolos desenhados pela própria tela (não dependem do tema de ícones): x, caps, dica, seta,
    anterior, proxima, play, pausa, wifi (com nivel 0..4), bateria (com nivel 0..100 e carregando).
*/
import QtQuick 2.15

Canvas {
    id: g
    property string tipo: "x"
    property color cor: "white"
    property int nivel: 4
    property bool carregando: false
    property bool sombra: false

    onTipoChanged: requestPaint()
    onCorChanged: requestPaint()
    onNivelChanged: requestPaint()
    onCarregandoChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    renderStrategy: Canvas.Cooperative

    onPaint: {
        const c = getContext("2d")
        c.reset()
        const w = width, h = height, s = Math.min(w, h) / 24
        if (s <= 0) return
        c.save()
        c.translate((w - 24 * s) / 2, (h - 24 * s) / 2)
        c.scale(s, s)
        c.strokeStyle = g.cor
        c.fillStyle = g.cor
        c.lineCap = "round"
        c.lineJoin = "round"
        c.lineWidth = 2.2
        if (g.sombra) {
            c.shadowColor = "rgba(0,0,0,0.35)"
            c.shadowBlur = 3
            c.shadowOffsetY = 0.5
        }
        switch (g.tipo) {
        case "x":
            c.beginPath(); c.moveTo(8, 8); c.lineTo(16, 16); c.moveTo(16, 8); c.lineTo(8, 16); c.stroke()
            break
        case "seta":
            c.lineWidth = 2.4
            c.beginPath(); c.moveTo(6.5, 12); c.lineTo(17, 12); c.moveTo(12.5, 7.5); c.lineTo(17, 12); c.lineTo(12.5, 16.5); c.stroke()
            break
        case "dica":
            c.lineWidth = 2.2
            c.beginPath(); c.arc(12, 9.5, 3.6, Math.PI * 1.05, Math.PI * 2.35, false); c.lineTo(12, 14.2); c.stroke()
            c.beginPath(); c.arc(12, 17.8, 1.3, 0, Math.PI * 2); c.fill()
            break
        case "caps":     // seta para cima vazada com a barra embaixo (⇪)
            c.lineWidth = 1.7
            c.beginPath()
            c.moveTo(12, 3.5); c.lineTo(20, 12); c.lineTo(15.5, 12); c.lineTo(15.5, 16); c.lineTo(8.5, 16)
            c.lineTo(8.5, 12); c.lineTo(4, 12); c.closePath(); c.stroke()
            c.beginPath(); c.rect(8.5, 18.5, 7, 2.2); c.fill()
            break
        case "anterior":
        case "proxima":
            if (g.tipo === "proxima") { c.translate(24, 0); c.scale(-1, 1) }
            c.beginPath(); c.moveTo(12, 12); c.lineTo(21, 6); c.lineTo(21, 18); c.closePath(); c.fill()
            c.beginPath(); c.moveTo(3, 12); c.lineTo(12, 6); c.lineTo(12, 18); c.closePath(); c.fill()
            break
        case "play":
            c.beginPath(); c.moveTo(7, 4.5); c.lineTo(20, 12); c.lineTo(7, 19.5); c.closePath(); c.fill()
            break
        case "pausa":
            c.beginPath(); c.rect(6, 5, 4.2, 14); c.rect(13.8, 5, 4.2, 14); c.fill()
            break
        case "wifi":     // o leque do macOS: 3 arcos e o ponto; os apagados ficam translúcidos
            for (let i = 0; i < 3; i++) {
                const r = 4.2 + i * 4.3
                c.globalAlpha = g.nivel >= i + 2 ? 1 : 0.32
                c.lineWidth = 2.3
                c.beginPath(); c.arc(12, 19, r, Math.PI * 1.25, Math.PI * 1.75, false); c.stroke()
            }
            c.globalAlpha = g.nivel >= 1 ? 1 : 0.32
            c.beginPath(); c.arc(12, 19, 1.6, 0, Math.PI * 2); c.fill()
            break
        case "bateria":
            c.lineWidth = 1.2
            c.globalAlpha = 0.55
            c.beginPath(); c.roundedRect(1.5, 7, 19, 10, 3, 3); c.stroke()
            c.beginPath(); c.rect(21.5, 10.3, 1.5, 3.4); c.fill()
            c.globalAlpha = 1
            const n = Math.max(0, Math.min(100, g.nivel))
            if (n > 0) {
                c.fillStyle = n <= 10 && !g.carregando ? "#ff453a" : g.cor
                c.beginPath(); c.roundedRect(3, 8.5, Math.max(2, 16 * n / 100), 7, 1.6, 1.6); c.fill()
            }
            if (g.carregando) {
                c.fillStyle = n > 45 ? "rgba(0,0,0,0.75)" : g.cor
                c.beginPath(); c.moveTo(12.5, 6.5); c.lineTo(8.3, 12.6); c.lineTo(11.3, 12.6); c.lineTo(10.2, 17.5)
                c.lineTo(14.5, 11.3); c.lineTo(11.5, 11.3); c.closePath(); c.fill()
            }
            break
        }
        c.restore()
    }
}
