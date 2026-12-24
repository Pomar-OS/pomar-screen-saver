/*
    Cor: degradês que giram e mudam de tom bem devagar (como o protetor de cores do macOS).
    Dois quadrados grandes com degradê, girando em sentidos opostos (o giro roda no fio de desenho).
*/
import QtQuick 2.15

Rectangle {
    id: c
    color: "#101020"
    clip: true
    readonly property real lado: Math.sqrt(width * width + height * height) * 1.1
    QtObject {
        id: tons
        property color a: "#3b4cca"
        property color b: "#c2418c"
        property color c: "#f3a253"
        property color d: "#1f9c9a"
    }
    SequentialAnimation {
        running: true
        loops: Animation.Infinite
        ParallelAnimation {
            ColorAnimation { target: tons; property: "a"; to: "#7a2fd0"; duration: 26000 }
            ColorAnimation { target: tons; property: "b"; to: "#ef6a5b"; duration: 26000 }
            ColorAnimation { target: tons; property: "c"; to: "#3fb6d9"; duration: 26000 }
        }
        ParallelAnimation {
            ColorAnimation { target: tons; property: "a"; to: "#1c6fd6"; duration: 26000 }
            ColorAnimation { target: tons; property: "b"; to: "#7a3fd8"; duration: 26000 }
            ColorAnimation { target: tons; property: "c"; to: "#ef9b6a"; duration: 26000 }
        }
        ParallelAnimation {
            ColorAnimation { target: tons; property: "a"; to: "#3b4cca"; duration: 26000 }
            ColorAnimation { target: tons; property: "b"; to: "#c2418c"; duration: 26000 }
            ColorAnimation { target: tons; property: "c"; to: "#f3a253"; duration: 26000 }
        }
    }
    Rectangle {
        width: c.lado; height: c.lado
        anchors.centerIn: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: tons.a }
            GradientStop { position: 0.55; color: tons.b }
            GradientStop { position: 1.0; color: tons.c }
        }
        RotationAnimator on rotation { from: 0; to: 360; duration: 180000; loops: Animation.Infinite }
    }
    Rectangle {
        width: c.lado; height: c.lado
        anchors.centerIn: parent
        opacity: 0.55
        gradient: Gradient {
            GradientStop { position: 0.0; color: "transparent" }
            GradientStop { position: 0.5; color: tons.d }
            GradientStop { position: 1.0; color: "transparent" }
        }
        RotationAnimator on rotation { from: 360; to: 0; duration: 130000; loops: Animation.Infinite }
    }
}
