use super::*;
use pretty_assertions::assert_eq;

const MISSPELLED: &str = r#"model = "gpt-5.6-terra"
sandbox_modee = "read-only"
approval_policcy = "never"

[features]
daemon_auto_start = false
shell_tol = true
made_up_feature = true

[tui]
status_lines = ["x"]
"#;

fn by_path<'a>(keys: &'a [UnknownConfigKey], path: &str) -> &'a UnknownConfigKey {
    keys.iter()
        .find(|k| k.path == path)
        .unwrap_or_else(|| panic!("`{path}` not reported in {keys:?}"))
}

#[test]
fn every_unknown_key_is_listed_not_only_the_first() {
    let keys = unknown_config_keys(MISSPELLED);
    let mut paths: Vec<&str> = keys.iter().map(|k| k.path.as_str()).collect();
    paths.sort_unstable();
    assert_eq!(
        paths,
        vec![
            "approval_policcy",
            "features.made_up_feature",
            "features.shell_tol",
            "sandbox_modee",
            "tui.status_lines"
        ]
    );
}

#[test]
fn a_misspelled_top_level_key_gets_the_nearest_valid_name_and_its_line() {
    let keys = unknown_config_keys(MISSPELLED);
    let k = by_path(&keys, "sandbox_modee");
    assert_eq!(k.suggestion.as_deref(), Some("sandbox_mode"));
    assert_eq!(k.line, 2);
    assert_eq!(
        by_path(&keys, "approval_policcy").suggestion.as_deref(),
        Some("approval_policy")
    );
}

#[test]
fn a_misspelled_feature_gets_the_nearest_feature_key() {
    let keys = unknown_config_keys(MISSPELLED);
    assert_eq!(
        by_path(&keys, "features.shell_tol").suggestion.as_deref(),
        Some("shell_tool")
    );
}

#[test]
fn a_misspelled_tui_key_gets_the_nearest_tui_key() {
    let keys = unknown_config_keys(MISSPELLED);
    assert_eq!(
        by_path(&keys, "tui.status_lines").suggestion.as_deref(),
        Some("status_line")
    );
}

#[test]
fn a_key_with_nothing_close_is_reported_without_a_guess() {
    let keys = unknown_config_keys(MISSPELLED);
    assert_eq!(by_path(&keys, "features.made_up_feature").suggestion, None);
}

#[test]
fn a_valid_config_reports_nothing() {
    let valid = r#"model = "gpt-5.6-terra"
model_provider = "openai"
sandbox_mode = "workspace-write"
approval_policy = "on-request"

[features]
shell_tool = true
daemon_auto_start = false

[tui]
status_line = ["model"]

[profiles.fast.features]
shell_tool = false
"#;
    assert_eq!(unknown_config_keys(valid), Vec::new());
}

#[test]
fn a_feature_written_as_a_table_and_a_profile_feature_are_not_flagged() {
    let table_form = "[features.code_mode]\nenabled = true\n";
    assert_eq!(unknown_config_keys(table_form), Vec::new());
}

#[test]
fn a_misspelled_feature_inside_a_profile_is_found_and_suggested() {
    let keys = unknown_config_keys("[profiles.fast.features]\nshell_tol = true\n");
    let k = by_path(&keys, "profiles.fast.features.shell_tol");
    assert_eq!(k.suggestion.as_deref(), Some("shell_tool"));
}

#[test]
fn text_that_is_not_toml_reports_nothing_because_the_real_loader_reports_it() {
    assert_eq!(unknown_config_keys("this = is = not toml"), Vec::new());
}

#[test]
fn the_warning_names_the_file_the_line_the_key_and_the_suggestion() {
    let lines = unknown_config_key_warnings(Path::new("/h/.codex/config.toml"), MISSPELLED);
    let line = lines
        .iter()
        .find(|l| l.contains("sandbox_modee"))
        .expect("a warning for sandbox_modee");
    assert!(line.contains("config.toml"), "{line}");
    assert!(line.contains(":2"), "{line}");
    assert!(line.contains("did you mean `sandbox_mode`"), "{line}");
    let no_guess = lines
        .iter()
        .find(|l| l.contains("made_up_feature"))
        .expect("a warning for made_up_feature");
    assert!(!no_guess.contains("did you mean"), "{no_guess}");
}

#[test]
fn a_badly_broken_file_is_capped_with_a_count_of_the_rest() {
    let mut text = String::new();
    for i in 0..25 {
        text.push_str(&format!("zz_unknown_{i} = 1\n"));
    }
    let lines = unknown_config_key_warnings(Path::new("config.toml"), &text);
    assert_eq!(lines.len(), 6, "five warnings plus one summary: {lines:?}");
    assert!(lines.last().unwrap().contains("20 more"), "{lines:?}");
}

#[test]
fn a_clean_file_gives_no_warning_lines() {
    assert!(unknown_config_key_warnings(Path::new("config.toml"), "model = \"x\"\n").is_empty());
}

#[test]
fn the_by_home_entry_point_reads_config_toml_and_tolerates_a_missing_file() {
    let home = tempfile::tempdir().expect("tempdir");
    assert!(
        unknown_config_key_warnings_in(home.path()).is_empty(),
        "no file: no warning"
    );
    std::fs::write(
        home.path().join("config.toml"),
        "sandbox_modee = \"read-only\"\n",
    )
    .expect("write");
    let lines = unknown_config_key_warnings_in(home.path());
    assert_eq!(lines.len(), 1, "{lines:?}");
    assert!(
        lines[0].contains("did you mean `sandbox_mode`"),
        "{lines:?}"
    );
}
