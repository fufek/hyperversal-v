use hyperversal_desktop_core::{run_maxcut_experiment, MaxCutConfig};
use std::fs;

#[test]
fn desktop_launcher_runs_real_engine_and_archives_hashed_report() {
    let config = MaxCutConfig {
        vertices: 4,
        instances: 1,
        seed: 731_991,
        annealing_iterations: 8,
        tabu_iterations: 8,
    };
    let outcome = run_maxcut_experiment(&config).expect("existing Python research engine should run");
    assert!(outcome.report_path.is_file());
    assert_eq!(outcome.report_sha256.len(), 64);
    assert_eq!(outcome.report["configuration"]["seed"].as_u64(), Some(config.seed));
    assert_eq!(outcome.report["records"].as_array().map(Vec::len), Some(1));
    assert!(outcome.report["summary"]["simulated_annealing"]["mean_relative_gap"].is_number());
    assert!(outcome.report["summary"]["tabu_search"]["mean_relative_gap"].is_number());

    let metadata_path = outcome.report_path.parent().unwrap().join("experiment.json");
    let metadata: serde_json::Value =
        serde_json::from_slice(&fs::read(metadata_path).unwrap()).unwrap();
    assert_eq!(metadata["report_sha256"].as_str(), Some(outcome.report_sha256.as_str()));
    assert_eq!(metadata["engine"].as_str(), Some("hv5.research.maxcut_study"));

    fs::remove_dir_all(outcome.report_path.parent().unwrap()).unwrap();
}
