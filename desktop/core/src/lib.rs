//! Shared application model and reproducible experiment launcher.

use serde_json::Value;
use sha2::{Digest, Sha256};
use std::fs;
use std::path::PathBuf;
use std::process::Command;
use std::time::{SystemTime, UNIX_EPOCH};

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ModuleStatus {
    pub id: &'static str,
    pub name: &'static str,
    pub state: &'static str,
    pub description: &'static str,
}

pub const MODULES: &[ModuleStatus] = &[
    ModuleStatus { id: "A01", name: "Research engine", state: "Available", description: "Core experiment orchestration" },
    ModuleStatus { id: "A14", name: "Max-Cut", state: "Available", description: "Exact-reference optimization study" },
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
            research_status: "Ready to launch a seeded Max-Cut study",
            data_status: "World Bank provider configured in the Python engine",
        }
    }
}

#[derive(Debug, Clone)]
pub struct MaxCutConfig {
    pub vertices: u32,
    pub instances: u32,
    pub seed: u64,
    pub annealing_iterations: u32,
    pub tabu_iterations: u32,
}

impl Default for MaxCutConfig {
    fn default() -> Self {
        Self { vertices: 14, instances: 5, seed: 20261223, annealing_iterations: 2000, tabu_iterations: 400 }
    }
}

#[derive(Debug, Clone)]
pub struct ExperimentOutcome {
    pub experiment_id: String,
    pub report_path: PathBuf,
    pub report_sha256: String,
    pub summary: String,
    pub report: Value,
}

fn project_root() -> Result<PathBuf, String> {
    if let Ok(root) = std::env::var("HYPERVERSAL_ROOT") {
        let path = PathBuf::from(root);
        if path.join("pyproject.toml").is_file() { return Ok(path); }
        return Err("HYPERVERSAL_ROOT does not contain pyproject.toml".into());
    }
    let start = std::env::current_dir().map_err(|e| e.to_string())?;
    for candidate in start.ancestors() {
        if candidate.join("pyproject.toml").is_file() && candidate.join("hv5").is_dir() {
            return Ok(candidate.to_path_buf());
        }
    }
    Err("Cannot locate HYPERVERSAL project root. Run the desktop app from the repository, or set HYPERVERSAL_ROOT.".into())
}

pub fn run_maxcut_experiment(config: &MaxCutConfig) -> Result<ExperimentOutcome, String> {
    if !(2..=20).contains(&config.vertices) { return Err("Vertices must be between 2 and 20 (exact reference is exponential).".into()); }
    if config.instances == 0 || config.instances > 100 { return Err("Instances must be between 1 and 100.".into()); }
    if config.annealing_iterations == 0 || config.tabu_iterations == 0 { return Err("Iteration budgets must be positive.".into()); }

    let root = project_root()?;
    let stamp = SystemTime::now().duration_since(UNIX_EPOCH).map_err(|e| e.to_string())?.as_millis();
    let experiment_id = format!("maxcut-{}-{}-{}-{}", config.seed, config.vertices, stamp, std::process::id());
    let archive_root = root.join("research/desktop-experiments");
    fs::create_dir_all(&archive_root).map_err(|e| format!("Cannot create experiment archive root: {e}"))?;
    let output_dir = archive_root.join(&experiment_id);
    fs::create_dir(&output_dir).map_err(|e| format!("Cannot create unique experiment archive: {e}"))?;
    let report_path = output_dir.join("report.json");

    let args: Vec<String> = vec![
        "--vertices".to_string(), config.vertices.to_string(),
        "--instances".to_string(), config.instances.to_string(),
        "--seed".to_string(), config.seed.to_string(),
        "--annealing-iterations".to_string(), config.annealing_iterations.to_string(),
        "--tabu-iterations".to_string(), config.tabu_iterations.to_string(),
        "--output".to_string(), report_path.to_string_lossy().into_owned(),
    ];
    let executable = root.join(".venv/bin/hv5-maxcut-study");
    let (program, command_args) = if executable.is_file() {
        (executable, args.clone())
    } else {
        let mut python_args = vec!["-m".to_string(), "hv5.research.maxcut_study".to_string()];
        python_args.extend(args);
        (PathBuf::from("python3"), python_args)
    };
    let output = Command::new(&program).args(&command_args).current_dir(&root).output()
        .map_err(|e| format!("Cannot start research engine: {e}"))?;
    if !output.status.success() {
        let _ = fs::remove_dir_all(&output_dir);
        return Err(format!("Research engine failed ({}): {}", output.status, String::from_utf8_lossy(&output.stderr)));
    }
    let bytes = fs::read(&report_path).map_err(|e| format!("Cannot read experiment report: {e}"))?;
    let report: Value = serde_json::from_slice(&bytes).map_err(|e| format!("Invalid experiment JSON: {e}"))?;
    let digest = format!("{:x}", Sha256::digest(&bytes));
    let summary = format!(
        "Max-Cut: {} instances, {} vertices. Simulated annealing: {}/{} exact hits, mean relative gap {:.6}. Tabu search: {}/{} exact hits, mean relative gap {:.6}.",
        config.instances, config.vertices,
        report["summary"]["simulated_annealing"]["optimality_hits"].as_u64().unwrap_or(0),
        config.instances,
        report["summary"]["simulated_annealing"]["mean_relative_gap"].as_f64().unwrap_or(f64::NAN),
        report["summary"]["tabu_search"]["optimality_hits"].as_u64().unwrap_or(0),
        config.instances,
        report["summary"]["tabu_search"]["mean_relative_gap"].as_f64().unwrap_or(f64::NAN),
    );
    let source_commit = Command::new("git").args(["rev-parse", "HEAD"]).current_dir(&root)
        .output().ok().filter(|result| result.status.success())
        .map(|result| String::from_utf8_lossy(&result.stdout).trim().to_string());
    let python_version = Command::new("python3").arg("--version").output().ok()
        .map(|result| {
            let stdout = String::from_utf8_lossy(&result.stdout).trim().to_string();
            if stdout.is_empty() { String::from_utf8_lossy(&result.stderr).trim().to_string() } else { stdout }
        })
        .unwrap_or_else(|| "unknown".to_string());
    let metadata = serde_json::json!({
        "experiment_id": experiment_id,
        "created_at_unix_ms": stamp,
        "source_commit": source_commit,
        "python_version": python_version,
        "engine": "hv5.research.maxcut_study",
        "config": {
            "vertices": config.vertices, "instances": config.instances, "seed": config.seed,
            "annealing_iterations": config.annealing_iterations, "tabu_iterations": config.tabu_iterations
        },
        "report_sha256": digest,
        "scope": "Seeded finite-instance benchmark against exact enumeration; not a universal algorithm claim."
    });
    fs::write(output_dir.join("experiment.json"), serde_json::to_vec_pretty(&metadata).map_err(|e| e.to_string())?)
        .map_err(|e| format!("Cannot write experiment metadata: {e}"))?;
    Ok(ExperimentOutcome { experiment_id, report_path, report_sha256: digest, summary, report })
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

    #[test]
    fn experiment_config_rejects_out_of_range_exact_instances() {
        let config = MaxCutConfig { vertices: 21, ..MaxCutConfig::default() };
        assert!(run_maxcut_experiment(&config).unwrap_err().contains("between 2 and 20"));
    }

    #[test]
    fn experiment_config_rejects_zero_instances() {
        let config = MaxCutConfig { instances: 0, ..MaxCutConfig::default() };
        assert!(run_maxcut_experiment(&config).unwrap_err().contains("between 1 and 100"));
    }
}
