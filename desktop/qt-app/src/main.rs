use hyperversal_desktop_core::{DashboardSnapshot, MODULES};
use qmetaobject::QmlEngine;

fn main() {
    let snapshot = DashboardSnapshot::current();
    let module_rows = MODULES.iter().map(|module| {
        format!(
            "                ListItem {{ code: \"{}\"; title: \"{}\"; detail: \"{}\"; state: \"{}\" }}",
            module.id, module.name, module.description, module.state
        )
    }).collect::<Vec<_>>().join("\n");

    let qml = format!(r#"
import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

ApplicationWindow {{
    visible: true
    width: 980
    height: 680
    minimumWidth: 720
    minimumHeight: 520
    title: "HYPERVERSAL Desktop — Qt"
    color: "#101722"

    component ListItem: Rectangle {{
        required property string code
        required property string title
        required property string detail
        required property string state
        Layout.fillWidth: true
        height: 68
        radius: 8
        color: "#1b2736"
        RowLayout {{
            anchors.fill: parent
            anchors.leftMargin: 16
            anchors.rightMargin: 16
            spacing: 16
            Label {{ text: code; color: "#8bb8ff"; font.bold: true; Layout.preferredWidth: 72 }}
            ColumnLayout {{
                Layout.fillWidth: true
                spacing: 3
                Label {{ text: title; color: "#f1f5f9"; font.bold: true }}
                Label {{ text: detail; color: "#a9b8ca"; font.pixelSize: 12 }}
            }}
            Label {{ text: state; color: "#75d6a0" }}
        }}
    }}

    ColumnLayout {{
        anchors.fill: parent
        anchors.margins: 28
        spacing: 16
        Label {{ text: "HYPERVERSAL"; color: "#f1f5f9"; font.pixelSize: 30; font.bold: true }}
        Label {{ text: "Research control center · Qt Quick · Rust"; color: "#a9b8ca" }}
        Rectangle {{
            Layout.fillWidth: true
            height: 72
            radius: 8
            color: "#1b2736"
            RowLayout {{
                anchors.fill: parent
                anchors.margins: 16
                Label {{ text: "Version {version}"; color: "#f1f5f9" }}
                Label {{ text: "{modules} modules"; color: "#f1f5f9" }}
                Label {{ text: "{available} available"; color: "#75d6a0" }}
            }}
        }}
        Label {{ text: "Research modules"; color: "#f1f5f9"; font.pixelSize: 20; font.bold: true }}
        ListView {{
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 8
            model: ListModel {{
{rows}
            }}
            delegate: ListItem {{ code: model.code; title: model.title; detail: model.detail; state: model.state }}
        }}
        Label {{
            text: "Research results remain subject to the project's verification and evidence policies."
            color: "#8494a8"
            font.pixelSize: 11
        }}
    }}
}}
"#,
        version = snapshot.version,
        modules = snapshot.module_count,
        available = snapshot.available_count,
        rows = module_rows
    );

    let mut engine = QmlEngine::new();
    engine.load_data(qml.into());
    engine.exec();
}
