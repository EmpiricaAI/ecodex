//! ecodex: a tool dropped because its name is already taken is reported, never silent.
//!
//! Upstream keeps the first registration, skips the later one with a `tracing::warn!` nobody
//! sees, and fails the turn only when `error_on_tool_collisions` is set. ecodex keeps that default
//! (David, 2026-12-16: show it, do not fail) and tells the user, once per distinct tool.
#![cfg(not(target_os = "windows"))]
#![allow(clippy::unwrap_used)]

use anyhow::Result;
use codex_core::NewThread;
use codex_core::StartThreadOptions;
use codex_core::TurnInputRequest;
use codex_protocol::dynamic_tools::DynamicToolFunctionSpec;
use codex_protocol::dynamic_tools::DynamicToolSpec;
use codex_protocol::protocol::EventMsg;
use codex_protocol::user_input::UserInput;
use core_test_support::responses::ev_assistant_message;
use core_test_support::responses::ev_completed;
use core_test_support::responses::ev_response_created;
use core_test_support::responses::mount_sse_once;
use core_test_support::responses::mount_sse_sequence;
use core_test_support::responses::sse;
use core_test_support::responses::start_mock_server;
use core_test_support::skip_if_no_network;
use core_test_support::test_codex::test_codex;
use core_test_support::wait_for_event;
use serde_json::json;

fn dynamic_function(name: &str) -> DynamicToolSpec {
    DynamicToolSpec::Function(DynamicToolFunctionSpec {
        name: name.to_string(),
        description: "Supplied by the client.".to_string(),
        input_schema: json!({"type": "object", "properties": {}, "additionalProperties": false}),
        output_schema: None,
        defer_loading: false,
    })
}

async fn run_turn(dynamic_tools: Vec<DynamicToolSpec>) -> Result<Vec<EventMsg>> {
    let server = start_mock_server().await;
    mount_sse_once(
        &server,
        sse(vec![
            ev_response_created("resp-1"),
            ev_assistant_message("msg-1", "done"),
            ev_completed("resp-1"),
        ]),
    )
    .await;
    let mut builder = test_codex().with_config(|config| {
        config.update_plan_enabled = true;
    });
    let test = builder.build_with_auto_env(&server).await?;
    let NewThread { thread, .. } = test
        .thread_manager
        .start_thread(StartThreadOptions {
            dynamic_tools,
            ..StartThreadOptions::new(test.config.clone())
        })
        .await?;
    thread
        .start_or_steer_turn(TurnInputRequest::user_input(vec![UserInput::Text {
            text: "hello".to_string(),
            text_elements: Vec::new(),
        }]))
        .await?;
    let mut seen = Vec::new();
    wait_for_event(&thread, |event| {
        seen.push(event.clone());
        matches!(event, EventMsg::TurnComplete(_))
    })
    .await;
    Ok(seen)
}

fn collision_warnings(events: &[EventMsg]) -> Vec<String> {
    events
        .iter()
        .filter_map(|event| match event {
            EventMsg::Warning(warning) if warning.message.contains("registered more than once") => {
                Some(warning.message.clone())
            }
            _ => None,
        })
        .collect()
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn a_dropped_duplicate_tool_is_reported_and_the_turn_still_completes() -> Result<()> {
    skip_if_no_network!(Ok(()));
    let events = run_turn(vec![dynamic_function("update_plan")]).await?;
    let warnings = collision_warnings(&events);
    assert_eq!(
        warnings.len(),
        1,
        "one warning for one colliding tool: {warnings:?}"
    );
    assert!(
        warnings[0].contains("functions.update_plan"),
        "{}",
        warnings[0]
    );
    assert!(warnings[0].contains("only one registration is kept"), "{}", warnings[0]);
    let completed = events
        .iter()
        .find_map(|event| match event {
            EventMsg::TurnComplete(completed) => Some(completed),
            _ => None,
        })
        .expect("the turn completes");
    assert_eq!(
        completed.error, None,
        "default config must not fail the turn"
    );
    Ok(())
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn no_collision_means_no_warning() -> Result<()> {
    skip_if_no_network!(Ok(()));
    let events = run_turn(vec![dynamic_function("a_tool_nobody_else_has")]).await?;
    assert_eq!(collision_warnings(&events), Vec::<String>::new());
    Ok(())
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn the_same_collision_is_not_reported_again_on_the_next_turn() -> Result<()> {
    skip_if_no_network!(Ok(()));
    let server = start_mock_server().await;
    mount_sse_sequence(
        &server,
        vec![
            sse(vec![
                ev_response_created("resp-1"),
                ev_assistant_message("msg-1", "one"),
                ev_completed("resp-1"),
            ]),
            sse(vec![
                ev_response_created("resp-2"),
                ev_assistant_message("msg-2", "two"),
                ev_completed("resp-2"),
            ]),
        ],
    )
    .await;
    let mut builder = test_codex().with_config(|config| {
        config.update_plan_enabled = true;
    });
    let test = builder.build_with_auto_env(&server).await?;
    let NewThread { thread, .. } = test
        .thread_manager
        .start_thread(StartThreadOptions {
            dynamic_tools: vec![dynamic_function("update_plan")],
            ..StartThreadOptions::new(test.config.clone())
        })
        .await?;
    let mut seen = Vec::new();
    for text in ["first", "second"] {
        thread
            .start_or_steer_turn(TurnInputRequest::user_input(vec![UserInput::Text {
                text: text.to_string(),
                text_elements: Vec::new(),
            }]))
            .await?;
        wait_for_event(&thread, |event| {
            seen.push(event.clone());
            matches!(event, EventMsg::TurnComplete(_))
        })
        .await;
    }
    let turns = seen
        .iter()
        .filter(|event| matches!(event, EventMsg::TurnComplete(_)))
        .count();
    assert_eq!(turns, 2, "both turns ran");
    assert_eq!(
        collision_warnings(&seen).len(),
        1,
        "reported on the first turn only"
    );
    Ok(())
}
