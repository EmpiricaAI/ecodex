//! ecodex: tell the user when the registry drops a tool because its name is already taken.
//!
//! Upstream keeps the first registration, skips the later one with a `tracing::warn!` nobody sees,
//! and fails the turn only when `error_on_tool_collisions` is set. ecodex keeps that default
//! (David, 2026-12-16: show it, do not fail) and says so once per distinct tool, because the router
//! is built for every model request and an unchanged collision should not repeat.

use crate::session::session::Session;
use crate::session::turn_context::TurnContext;
use codex_protocol::protocol::EventMsg;
use codex_protocol::protocol::WarningEvent;
use codex_tools::ToolName;
use std::collections::HashSet;
use std::sync::Mutex;

/// The collisions already reported on this thread.
#[derive(Default)]
pub(crate) struct ReportedToolCollisions(Mutex<HashSet<String>>);

impl ReportedToolCollisions {
    /// True the first time `key` is seen.
    fn first_time(&self, key: &str) -> bool {
        match self.0.lock() {
            Ok(mut seen) => seen.insert(key.to_string()),
            // A poisoned lock means another report panicked; saying nothing is the worse failure.
            Err(poisoned) => poisoned.into_inner().insert(key.to_string()),
        }
    }
}

pub(crate) fn collision_key(namespace: Option<&str>, name: &str) -> String {
    format!("{}.{name}", namespace.unwrap_or("functions"))
}

pub(crate) fn collision_message(key: &str) -> String {
    format!(
        "Tool `{key}` is registered more than once, and only one registration is kept; the other \
         is dropped and the model cannot call it. Rename one, or set \
         features.tool_registry.error_on_tool_collisions = true to refuse a configuration like this."
    )
}

/// Warn the user about each collision this thread has not reported yet.
pub(crate) async fn warn_about_new_collisions(
    session: &Session,
    turn_context: &TurnContext,
    collisions: &[ToolName],
) {
    if collisions.is_empty() {
        return;
    }
    let reported = session
        .services
        .thread_extension_data
        .get_or_init(ReportedToolCollisions::default);
    for tool_name in collisions {
        let key = collision_key(tool_name.namespace.as_deref(), &tool_name.name);
        if reported.first_time(&key) {
            session
                .send_event(
                    turn_context,
                    EventMsg::Warning(WarningEvent {
                        message: collision_message(&key),
                    }),
                )
                .await;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use pretty_assertions::assert_eq;

    #[test]
    fn a_collision_is_reported_once_however_often_the_router_is_built() {
        let reported = ReportedToolCollisions::default();
        assert!(reported.first_time("functions.update_plan"));
        assert!(!reported.first_time("functions.update_plan"));
        assert!(!reported.first_time("functions.update_plan"));
    }

    #[test]
    fn a_different_collision_is_still_reported() {
        let reported = ReportedToolCollisions::default();
        assert!(reported.first_time("functions.update_plan"));
        assert!(reported.first_time("shared.first"));
    }

    #[test]
    fn the_key_names_the_namespace_and_defaults_to_functions() {
        assert_eq!(collision_key(None, "update_plan"), "functions.update_plan");
        assert_eq!(collision_key(Some("shared"), "first"), "shared.first");
    }

    #[test]
    fn the_message_names_the_tool_says_one_registration_is_dropped_and_how_to_refuse() {
        let message = collision_message("functions.update_plan");
        assert!(message.contains("`functions.update_plan`"), "{message}");
        assert!(message.contains("registered more than once"), "{message}");
        assert!(message.contains("only one registration is kept"), "{message}");
        // Some paths drop the earlier registration (code mode's `exec`, `tool_search`), so the text
        // must not claim the first one wins.
        assert!(!message.contains("first registration"), "{message}");
        assert!(
            message.contains("error_on_tool_collisions = true"),
            "{message}"
        );
    }
}
