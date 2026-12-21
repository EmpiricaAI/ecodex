//! ecodex: add the nearest registered tool name to the "unsupported call" reply.
//!
//! A model that calls `exec_comand` or `update_pln` gets upstream's bare "unsupported call: ..."
//! and often retries the same wrong name. Naming the nearest tool it was given lets it correct
//! itself in one step. The reply still starts with upstream's text, so anything matching on it keeps
//! working.

use codex_config::ecodex_unknown_keys::nearest;
use codex_tools::ToolName;

/// ` Did you mean `x`?` when a registered tool is a near miss for `called`, else empty.
pub(crate) fn did_you_mean_suffix<'a>(
    called: &ToolName,
    registered: impl Iterator<Item = &'a ToolName>,
) -> String {
    let candidates: Vec<String> = registered
        .filter(|tool| tool.namespace == called.namespace)
        .map(|tool| tool.name.clone())
        .collect();
    match nearest(&called.name, &candidates) {
        Some(name) => format!(" Did you mean `{name}`?"),
        None => String::new(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use pretty_assertions::assert_eq;

    fn plain(name: &str) -> ToolName {
        ToolName::plain(name)
    }

    #[test]
    fn a_near_miss_names_the_registered_tool() {
        let tools = [plain("exec_command"), plain("update_plan")];
        assert_eq!(
            did_you_mean_suffix(&plain("exec_comand"), tools.iter()),
            " Did you mean `exec_command`?"
        );
    }

    #[test]
    fn a_name_nothing_resembles_gets_no_suggestion() {
        let tools = [plain("exec_command"), plain("update_plan")];
        assert_eq!(did_you_mean_suffix(&plain("make_coffee"), tools.iter()), "");
    }

    #[test]
    fn a_tool_in_another_namespace_is_not_suggested() {
        let tools = [ToolName::namespaced("mcp__x__", "exec_command")];
        assert_eq!(did_you_mean_suffix(&plain("exec_comand"), tools.iter()), "");
    }
}
