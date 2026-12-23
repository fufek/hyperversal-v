use gtk::prelude::*;
use gtk::{Application, ApplicationWindow, Box as GtkBox, Button, Label, ListBox, Orientation};
use hyperversal_desktop_core::{DashboardSnapshot, MODULES};

fn build_ui(app: &Application) {
    let snapshot = DashboardSnapshot::current();
    let window = ApplicationWindow::builder()
        .application(app)
        .title("HYPERVERSAL Desktop — GTK")
        .default_width(980)
        .default_height(680)
        .build();

    let root = GtkBox::new(Orientation::Vertical, 16);
    root.set_margin_top(24);
    root.set_margin_bottom(24);
    root.set_margin_start(28);
    root.set_margin_end(28);

    let heading = Label::new(Some("HYPERVERSAL"));
    heading.add_css_class("title-1");
    heading.set_xalign(0.0);
    root.append(&heading);

    let subtitle = Label::new(Some("Research control center · GTK 4 · Rust"));
    subtitle.set_xalign(0.0);
    root.append(&subtitle);

    let summary = Label::new(Some(&format!(
        "Version {}    •    {} modules    •    {} available",
        snapshot.version, snapshot.module_count, snapshot.available_count
    )));
    summary.set_xalign(0.0);
    summary.add_css_class("dim-label");
    root.append(&summary);

    let section = Label::new(Some("Research modules"));
    section.add_css_class("title-2");
    section.set_xalign(0.0);
    root.append(&section);

    let list = ListBox::new();
    list.add_css_class("boxed-list");
    for module in MODULES {
        let row = GtkBox::new(Orientation::Horizontal, 12);
        row.set_margin_top(10);
        row.set_margin_bottom(10);
        row.set_margin_start(12);
        row.set_margin_end(12);
        let id = Label::new(Some(module.id));
        id.add_css_class("heading");
        id.set_width_chars(7);
        let detail = GtkBox::new(Orientation::Vertical, 3);
        let name = Label::new(Some(module.name));
        name.set_xalign(0.0);
        let description = Label::new(Some(module.description));
        description.set_xalign(0.0);
        description.add_css_class("dim-label");
        detail.append(&name);
        detail.append(&description);
        let status = Label::new(Some(module.state));
        status.add_css_class("success");
        row.append(&id);
        row.append(&detail);
        row.append(&status);
        list.append(&row);
    }
    root.append(&list);

    let actions = GtkBox::new(Orientation::Horizontal, 8);
    let refresh = Button::with_label("Refresh status");
    let refresh_label = summary.clone();
    refresh.connect_clicked(move |_| {
        let current = DashboardSnapshot::current();
        refresh_label.set_text(&format!(
            "Version {}    •    {} modules    •    {} available",
            current.version, current.module_count, current.available_count
        ));
    });
    let about = Button::with_label("About");
    about.connect_clicked(|_| {
        let dialog = gtk::AboutDialog::builder()
            .program_name("HYPERVERSAL Desktop")
            .version(env!("CARGO_PKG_VERSION"))
            .comments("Native GTK4 control center for the HYPERVERSAL research engine.")
            .build();
        dialog.present();
    });
    actions.append(&refresh);
    actions.append(&about);
    root.append(&actions);

    let footer = Label::new(Some("Research results remain subject to the project's verification and evidence policies."));
    footer.set_xalign(0.0);
    footer.add_css_class("dim-label");
    root.append(&footer);

    window.set_child(Some(&root));
    window.present();
}

fn main() {
    let app = Application::builder()
        .application_id("org.hyperversal.Desktop.GTK")
        .build();
    app.connect_activate(build_ui);
    app.run();
}
