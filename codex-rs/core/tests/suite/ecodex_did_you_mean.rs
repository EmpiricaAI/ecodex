//! ecodex: an unsupported tool call that is a typo of a registered tool names the nearest one.
//!
//! Upstream answers "unsupported call: <name>" and nothing else; a model often retries the same
//! wrong name. The reply keeps upstream's text as its start and appends the suggestion.
#![cfg(not(target_os = "windows"))]
#![allow(clippy::unwrap_used)]

use anyhow::Result;
use core_test_support::responses::ev_completed;
use core_test_support::responses::ev_function_call;
use core_test_support::responses::ev_response_created;
use core_test_support::responses::mount_sse_sequence;
use core_test_support::responses::sse;
use core_test_support::responses::start_mock_server;
use core_test_support::skip_if_no_network;
use core_test_support::test_codex::test_codex;

async fn output_for_call(called: &str) -> Result<String> {
    let server = start_mock_server().await;
    let mock = mount_sse_sequence(
        &server,
        vec![
            sse(vec![
                ev_response_created("resp-1"),
                ev_function_call("call-1", called, "{}"),
                ev_completed("resp-1"),
            ]),
            sse(vec![ev_response_created("resp-2"), ev_completed("resp-2")]),
        ],
    )
    .await;
    let mut builder = test_codex().with_config(|config| {
        config.update_plan_enabled = true;
    });
    let test = builder.build_with_auto_env(&server).await?;
    test.submit_turn("call the tool").await?;
    let requests = mock.requests();
    assert_eq!(requests.len(), 2);
    Ok(requests[1]
        .function_call_output_text("call-1")
        .expect("the call has an output"))
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn a_misspelled_registered_tool_gets_the_nearest_name() -> Result<()> {
    skip_if_no_network!(Ok(()));
    let output = output_for_call("update_pln").await?;
    assert_eq!(
        output,
        "unsupported call: update_pln Did you mean `update_plan`?"
    );
    Ok(())
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn a_name_nothing_resembles_keeps_upstreams_exact_reply() -> Result<()> {
    skip_if_no_network!(Ok(()));
    let output = output_for_call("make_coffee_please").await?;
    assert_eq!(output, "unsupported call: make_coffee_please");
    Ok(())
}
