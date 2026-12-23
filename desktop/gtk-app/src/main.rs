use gtk::prelude::*;
use gtk::{Application, ApplicationWindow, Box as GtkBox, Button, Entry, Label, ListBox, Orientation, SpinButton};
use hyperversal_desktop_core::{run_maxcut_experiment, DashboardSnapshot, MaxCutConfig, MODULES};

fn build_ui(app: &Application) {
    let snapshot = DashboardSnapshot::current();
    let window = ApplicationWindow::builder().application(app)
        .title("HYPERVERSAL Desktop — GTK").default_width(1040).default_height(760).build();
    let root = GtkBox::new(Orientation::Vertical, 12);
    root.set_margin_top(22); root.set_margin_bottom(22); root.set_margin_start(26); root.set_margin_end(26);

    let heading = Label::new(Some("HYPERVERSAL"));
    heading.add_css_class("title-1"); heading.set_xalign(0.0); root.append(&heading);
    let subtitle = Label::new(Some("Scientific research control center · GTK 4 · Rust"));
    subtitle.set_xalign(0.0); root.append(&subtitle);
    let summary = Label::new(Some(&format!("Version {} · {} modules · {} available", snapshot.version, snapshot.module_count, snapshot.available_count)));
    summary.set_xalign(0.0); summary.add_css_class("dim-label"); root.append(&summary);

    let section = Label::new(Some("Research modules"));
    section.add_css_class("title-2"); section.set_xalign(0.0); root.append(&section);
    let list = ListBox::new(); list.add_css_class("boxed-list");
    for module in MODULES {
        let row = GtkBox::new(Orientation::Horizontal, 12);
        row.set_margin_top(7); row.set_margin_bottom(7); row.set_margin_start(12); row.set_margin_end(12);
        let id = Label::new(Some(module.id)); id.set_width_chars(7);
        let detail = GtkBox::new(Orientation::Vertical, 2);
        let name = Label::new(Some(module.name)); name.set_xalign(0.0);
        let desc = Label::new(Some(module.description)); desc.set_xalign(0.0); desc.add_css_class("dim-label");
        detail.append(&name); detail.append(&desc);
        let state = Label::new(Some(module.state)); state.add_css_class("success");
        row.append(&id); row.append(&detail); row.append(&state); list.append(&row);
    }
    root.append(&list);

    let experiment_title = Label::new(Some("Run a reproducible Max-Cut experiment"));
    experiment_title.add_css_class("title-2"); experiment_title.set_xalign(0.0); root.append(&experiment_title);
    let controls = GtkBox::new(Orientation::Horizontal, 8);
    let vertices = SpinButton::with_range(2.0, 20.0, 1.0); vertices.set_value(14);
    let instances = SpinButton::with_range(1.0, 100.0, 1.0); instances.set_value(5);
    let seed = Entry::new(); seed.set_text("20261223"); seed.set_width_chars(12);
    controls.append(&Label::new(Some("Vertices"))); controls.append(&vertices);
    controls.append(&Label::new(Some("Instances"))); controls.append(&instances);
    controls.append(&Label::new(Some("Seed"))); controls.append(&seed);
    root.append(&controls);

    let run = Button::with_label("Run exact-reference study");
    let result = Label::new(Some("No experiment run in this session."));
    result.set_xalign(0.0); result.set_wrap(true);
    let result_label = result.clone();
    let vertices_input = vertices.clone();
    let instances_input = instances.clone();
    let seed_input = seed.clone();
    run.connect_clicked(move |button| {
        button.set_sensitive(false);
        result_label.set_text("Running seeded study…");
        let parsed_seed = seed_input.text().parse::<u64>();
        let outcome = parsed_seed.map_err(|e| e.to_string()).and_then(|seed_value| {
            run_maxcut_experiment(&MaxCutConfig {
                vertices: vertices_input.value_as_int() as u32,
                instances: instances_input.value_as_int() as u32,
                seed: seed_value,
                ..MaxCutConfig::default()
            })
        });
        match outcome {
            Ok(run) => result_label.set_text(&format!(
                "{}\nExperiment: {}\nReport: {}\nSHA-256: {}",
                run.summary, run.experiment_id, run.report_path.display(), run.report_sha256
            )),
            Err(error) => result_label.set_text(&format!("Experiment failed: {error}")),
        }
        button.set_sensitive(true);
    });
    root.append(&run); root.append(&result);

    let note = Label::new(Some("Method: seeded weighted Erdos–Renyi graphs; exact enumeration reference; simulated annealing and tabu search. Finite benchmark only — not a general optimality or theorem claim."));
    note.set_xalign(0.0); note.set_wrap(true); note.add_css_class("dim-label"); root.append(&note);
    window.set_child(Some(&root)); window.present();
}

fn main() {
    let app = Application::builder().application_id("org.hyperversal.Desktop.GTK").build();
    app.connect_activate(build_ui);
    app.run();
}
