use hyperversal_desktop_core::{run_maxcut_experiment, MaxCutConfig, MODULES};
use qmetaobject::prelude::*;

#[derive(QObject, Default)]
struct ResearchBackend {
    base: qt_base_class!(trait QObject),
    result: qt_property!(QString; NOTIFY result_changed),
    result_changed: qt_signal!(),
    run_study: qt_method!(fn run_study(&self, vertices: i32, instances: i32, seed: QString) {
        let qptr = QPointer::from(&*self);
        let parsed_seed = seed.to_string().parse::<u64>();
        let outcome = parsed_seed.map_err(|e| e.to_string()).and_then(|seed_value| {
            run_maxcut_experiment(&MaxCutConfig {
                vertices: vertices.clamp(2, 20) as u32,
                instances: instances.clamp(1, 100) as u32,
                seed: seed_value,
                ..MaxCutConfig::default()
            })
        });
        let result: QString = match outcome {
            Ok(run) => format!(
                "{}\\nExperiment: {}\\nReport: {}\\nSHA-256: {}",
                run.summary, run.experiment_id, run.report_path.display(), run.report_sha256
            ).into(),
            Err(error) => format!("Experiment failed: {error}").into(),
        }.into();
        qptr.as_pinned().map(|this| {
            this.borrow_mut().result = result;
            this.borrow().result_changed();
        });
    }),
}

fn main() {
    qml_register_type::<ResearchBackend>(cstr!("Hyperversal"), 1, 0, cstr!("ResearchBackend"));
    let modules = MODULES.iter().map(|m| format!(
        "                ListElement {{ code: \"{}\"; title: \"{}\"; detail: \"{}\"; state: \"{}\" }}",
        m.id, m.name, m.description, m.state
    )).collect::<Vec<_>>().join("\n");
    let qml = format!(r#"
import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import Hyperversal 1.0

ApplicationWindow {{
    visible: true
    width: 1000; height: 760; minimumWidth: 760; minimumHeight: 600
    title: "HYPERVERSAL Desktop — Qt"
    color: "#101722"
    ResearchBackend {{ id: backend }}
    component ListItem: Rectangle {{
        required property string code
        required property string title
        required property string detail
        required property string state
        Layout.fillWidth: true; height: 52; radius: 7; color: "#1b2736"
        RowLayout {{
            anchors.fill: parent; anchors.margins: 12
            Label {{ text: code; color: "#8bb8ff"; Layout.preferredWidth: 72 }}
            ColumnLayout {{ Layout.fillWidth: true; spacing: 2
                Label {{ text: title; color: "#f1f5f9"; font.bold: true }}
                Label {{ text: detail; color: "#a9b8ca"; font.pixelSize: 11 }}
            }}
            Label {{ text: state; color: "#75d6a0" }}
        }}
    }}
    ColumnLayout {{
        anchors.fill: parent; anchors.margins: 24; spacing: 10
        Label {{ text: "HYPERVERSAL"; color: "#f1f5f9"; font.pixelSize: 28; font.bold: true }}
        Label {{ text: "Scientific research control center · Qt Quick · Rust"; color: "#a9b8ca" }}
        Label {{ text: "Research modules"; color: "#f1f5f9"; font.pixelSize: 19; font.bold: true }}
        ListView {{
            Layout.fillWidth: true; Layout.preferredHeight: 280; spacing: 6
            model: ListModel {{
{modules}
            }}
            delegate: ListElement {{ code: model.code; title: model.title; detail: model.detail; state: model.state }}
        }}
        Label {{ text: "Reproducible Max-Cut experiment"; color: "#f1f5f9"; font.pixelSize: 19; font.bold: true }}
        RowLayout {{
            Label {{ text: "Vertices"; color: "#f1f5f9" }}
            SpinBox {{ id: vertices; from: 2; to: 20; value: 14 }}
            Label {{ text: "Instances"; color: "#f1f5f9" }}
            SpinBox {{ id: instances; from: 1; to: 100; value: 5 }}
            Label {{ text: "Seed"; color: "#f1f5f9" }}
            TextField {{ id: seed; text: "20261223"; Layout.preferredWidth: 130 }}
            Button {{ text: "Run experiment"; onClicked: backend.run_study(vertices.value, instances.value, seed.text) }}
        }}
        ScrollView {{
            Layout.fillWidth: true; Layout.fillHeight: true
            TextArea {{ readOnly: true; wrapMode: TextArea.Wrap; color: "#dce7f5"; text: backend.result; background: Rectangle {{ color: "#1b2736"; radius: 8 }} }}
        }}
        Label {{ text: "Seeded weighted random graphs · exact enumeration reference · simulated annealing vs tabu search. Finite benchmark only; no universal optimality claim."; color: "#8494a8"; wrapMode: Text.Wrap; font.pixelSize: 11 }}
    }}
}}
"#, modules = modules);
    let mut engine = QmlEngine::new();
    engine.load_data(qml.into());
    engine.exec();
}
