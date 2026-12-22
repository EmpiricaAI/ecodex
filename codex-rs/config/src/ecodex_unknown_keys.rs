//! ecodex: report the config keys this version ignores, each with the nearest valid name.
//!
//! Upstream's `--strict-config` makes the first unknown key a fatal error and offers no
//! suggestion; without the flag a misspelled key is dropped in silence. This lists every one and
//! never fails, so a startup warning can say `sandbox_modee` is not `sandbox_mode`.

use crate::config_toml::ConfigToml;
use crate::diagnostics::span_for_toml_key_path;
use crate::strict_config::ignored_toml_value_fields;
use crate::strict_config::unknown_tui_toml_value_path;
use crate::types::Tui;
use codex_features::FEATURES;
use codex_features::is_known_feature_key;
use schemars::schema_for;
use std::collections::BTreeSet;
use std::path::Path;
use toml::Value as TomlValue;

/// Warnings shown before the rest are summarised as a count.
const MAX_WARNINGS: usize = 5;

/// One key codex read from `config.toml` and ignored.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct UnknownConfigKey {
    /// Dotted path as written, e.g. `features.shell_tol`.
    pub path: String,
    /// 1-based line in the file, or 0 when it could not be located.
    pub line: usize,
    /// The nearest valid sibling, when one is close enough to be a likely typo.
    pub suggestion: Option<String>,
}

/// Every key in `contents` that this version of codex ignores. Empty when the file is not valid
/// TOML (the real loader reports that) or when nothing is ignored.
pub fn unknown_config_keys(contents: &str) -> Vec<UnknownConfigKey> {
    let Ok(value) = toml::from_str::<TomlValue>(contents) else {
        return Vec::new();
    };
    let mut paths: Vec<Vec<String>> = Vec::new();
    // A type error in a known field is the real loader's to report; it ignores no key here.
    if let Ok(ignored) = ignored_toml_value_fields::<ConfigToml>(value.clone()) {
        paths.extend(ignored);
    }
    paths.extend(unknown_tui_toml_value_path(&value));
    paths.extend(unknown_feature_paths(&value));

    let mut seen = BTreeSet::new();
    let mut keys = Vec::new();
    for segments in paths {
        let path = segments.join(".");
        if !seen.insert(path.clone()) {
            continue;
        }
        let line = span_for_toml_key_path(contents, &segments)
            .map(|span| {
                contents[..span.start.min(contents.len())]
                    .matches('\n')
                    .count()
                    + 1
            })
            .unwrap_or(0);
        let (name, parent) = segments
            .split_last()
            .expect("an ignored path has a last segment");
        keys.push(UnknownConfigKey {
            path,
            line,
            suggestion: nearest(name, &candidates_under(parent)),
        });
    }
    keys.sort_by(|a, b| (a.line == 0, a.line, &a.path).cmp(&(b.line == 0, b.line, &b.path)));
    keys
}

/// The startup-warning lines for `config_path`'s `contents`, capped so a badly broken file does
/// not bury the screen.
pub fn unknown_config_key_warnings(config_path: &Path, contents: &str) -> Vec<String> {
    let keys = unknown_config_keys(contents);
    let mut lines: Vec<String> = keys
        .iter()
        .take(MAX_WARNINGS)
        .map(|key| {
            let place = if key.line == 0 {
                config_path.display().to_string()
            } else {
                format!("{}:{}", config_path.display(), key.line)
            };
            let hint = key
                .suggestion
                .as_ref()
                .map(|s| format!("; did you mean `{s}`?"))
                .unwrap_or_default();
            format!(
                "{place}: unknown config key `{}` is ignored{hint}",
                key.path
            )
        })
        .collect();
    if keys.len() > MAX_WARNINGS {
        lines.push(format!(
            "{}: {} more unknown config keys are ignored",
            config_path.display(),
            keys.len() - MAX_WARNINGS
        ));
    }
    lines
}

/// The warning lines for `<codex_home>/config.toml`; empty when the file is absent or unreadable.
pub fn unknown_config_key_warnings_in(codex_home: &Path) -> Vec<String> {
    let path = codex_home.join("config.toml");
    match std::fs::read_to_string(&path) {
        Ok(contents) => unknown_config_key_warnings(&path, &contents),
        Err(_) => Vec::new(),
    }
}

/// Unknown `features` keys in the root table and in each profile. Upstream's own walk is private;
/// this one asks the same question of the same registry (`is_known_feature_key`).
fn unknown_feature_paths(root: &TomlValue) -> Vec<Vec<String>> {
    let mut paths = Vec::new();
    let mut push = |prefix: Vec<String>, features: Option<&TomlValue>| {
        let Some(table) = features.and_then(TomlValue::as_table) else {
            return;
        };
        for key in table.keys().filter(|k| !is_known_feature_key(k)) {
            let mut path = prefix.clone();
            path.push(key.clone());
            paths.push(path);
        }
    };
    let Some(table) = root.as_table() else {
        return paths;
    };
    push(vec!["features".into()], table.get("features"));
    if let Some(profiles) = table.get("profiles").and_then(TomlValue::as_table) {
        for (name, profile) in profiles {
            push(
                vec!["profiles".into(), name.clone(), "features".into()],
                profile.as_table().and_then(|p| p.get("features")),
            );
        }
    }
    paths
}

/// The valid names that could stand in for an unknown key under `parent`.
fn candidates_under(parent: &[String]) -> Vec<String> {
    match parent {
        [] => schema_keys(&serde_json::to_value(schema_for!(ConfigToml)).unwrap_or_default()),
        [only] if only == "tui" => {
            schema_keys(&serde_json::to_value(schema_for!(Tui)).unwrap_or_default())
        }
        [.., last] if last == "features" => {
            let mut keys: Vec<String> = FEATURES.iter().map(|spec| spec.key.to_string()).collect();
            keys.push("tool_registry".to_string());
            keys
        }
        _ => Vec::new(),
    }
}

/// Property names of a JSON schema, including those a flattened field contributes.
fn schema_keys(schema: &serde_json::Value) -> Vec<String> {
    let mut keys = BTreeSet::new();
    collect_properties(schema, &mut keys);
    keys.into_iter().collect()
}

fn collect_properties(node: &serde_json::Value, keys: &mut BTreeSet<String>) {
    let Some(object) = node.as_object() else {
        return;
    };
    if let Some(properties) = object
        .get("properties")
        .and_then(serde_json::Value::as_object)
    {
        keys.extend(properties.keys().cloned());
    }
    for combiner in ["allOf", "anyOf", "oneOf"] {
        if let Some(items) = object.get(combiner).and_then(serde_json::Value::as_array) {
            for item in items {
                collect_properties(item, keys);
            }
        }
    }
}

/// The closest candidate, if it is near enough to be a likely typo of `name`.
pub fn nearest(name: &str, candidates: &[String]) -> Option<String> {
    let limit = (name.chars().count() / 3).clamp(1, 3);
    candidates
        .iter()
        .map(|candidate| (edit_distance(name, candidate), candidate))
        .filter(|(distance, candidate)| *distance <= limit && candidate.as_str() != name)
        .min_by(|a, b| a.0.cmp(&b.0).then_with(|| a.1.cmp(b.1)))
        .map(|(_, candidate)| candidate.clone())
}

/// Levenshtein distance over characters.
fn edit_distance(a: &str, b: &str) -> usize {
    let b: Vec<char> = b.chars().collect();
    let mut previous: Vec<usize> = (0..=b.len()).collect();
    for (i, ca) in a.chars().enumerate() {
        let mut current = vec![i + 1];
        for (j, cb) in b.iter().enumerate() {
            let substitution = previous[j] + usize::from(ca != *cb);
            current.push(substitution.min(previous[j + 1] + 1).min(current[j] + 1));
        }
        previous = current;
    }
    previous[b.len()]
}

#[cfg(test)]
#[path = "ecodex_unknown_keys_tests.rs"]
mod tests;
