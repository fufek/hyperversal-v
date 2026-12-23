//! Shared, UI-independent application model for the HYPERVERSAL desktop clients.

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ModuleStatus {
    pub id: &'static str,
    pub name: &'static str,
    pub state: &'static str,
    pub description: &'static str,
}

pub const MODULES: &[ModuleStatus] = &[
    ModuleStatus { id: "A01", name: "Research engine", state: "Available", description: "Core experiment orchestration" },
    ModuleStatus { id: "A14", name: "Max-Cut", state: "Available", description: "Bounded optimization experiments" },
    ModuleStatus { id: "A22", name: "Evidence verifier", state: "Available", description: "Integrity and consistency checks" },
    ModuleStatus { id: "A29", name: "Global data", state: "Available", description: "World Bank data and provenance" },
    ModuleStatus { id: "UI-QT", name: "Qt desktop", state: "Prototype", description: "Native Qt Quick frontend" },
    ModuleStatus { id: "UI-GTK", name: "GTK desktop", state: "Prototype", description: "Native GTK4 frontend" },
];

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DashboardSnapshot {
    pub product_name: &'static str,
    pub version: &'static str,
    pub module_count: usize,
    pub available_count: usize,
    pub research_status: &'static str,
    pub data_status: &'static str,
}

impl DashboardSnapshot {
    pub fn current() -> Self {
        Self {
            product_name: "HYPERVERSAL",
            version: env!("CARGO_PKG_VERSION"),
            module_count: MODULES.len(),
            available_count: MODULES.iter().filter(|m| m.state == "Available").count(),
            research_status: "Ready to launch from the project CLI",
            data_status: "World Bank provider configured in the Python engine",
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dashboard_counts_modules_from_registry() {
        let snapshot = DashboardSnapshot::current();
        assert_eq!(snapshot.module_count, MODULES.len());
        assert_eq!(snapshot.available_count, 4);
    }

    #[test]
    fn module_ids_are_unique_and_non_empty() {
        for (index, module) in MODULES.iter().enumerate() {
            assert!(!module.id.is_empty());
            assert!(!module.name.is_empty());
            assert!(!MODULES[index + 1..].iter().any(|other| other.id == module.id));
        }
    }

    #[test]
    fn snapshot_identifies_hyperversal() {
        let snapshot = DashboardSnapshot::current();
        assert_eq!(snapshot.product_name, "HYPERVERSAL");
        assert!(!snapshot.version.is_empty());
    }
}
