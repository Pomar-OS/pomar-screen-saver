// Estado do Caps Lock, pelo motor "keystate" do Plasma. Carregado num Loader: se faltar, o ícone não aparece.
import QtQuick 2.15
import org.kde.plasma.core 2.0 as PlasmaCore

Item {
    readonly property bool ligado: !!(fonte.data["Caps Lock"] && fonte.data["Caps Lock"]["Locked"])
    PlasmaCore.DataSource {
        id: fonte
        engine: "keystate"
        connectedSources: ["Caps Lock"]
    }
}
