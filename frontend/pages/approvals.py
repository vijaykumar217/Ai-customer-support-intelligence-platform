
import streamlit as st


ACTION_STATUSES = [
    "proposed",
    "pending_approval",
    "approved",
    "rejected",
    "executed",
    "failed",
]


def render_approvals():
    st.header("Human Approval Center")
    st.caption(
        "Review AI-proposed actions and inspect the complete "
        "resolution history."
    )

    api = st.session_state.api

    # --------------------------------------------------
    # LOAD DATA
    # --------------------------------------------------

    try:
        approvals = api.get_approvals()
        actions = api.get_resolution_actions()

    except Exception as exc:
        st.error(f"Unable to load resolution records: {exc}")
        return

    approvals_by_action = {
        approval["action_id"]: approval
        for approval in approvals
    }

    pending = [
        approval
        for approval in approvals
        if approval["status"] == "pending"
    ]

    # --------------------------------------------------
    # SUMMARY METRICS
    # --------------------------------------------------

    st.subheader("Resolution Overview")

    status_counts = {
        status: sum(
            1 for action in actions
            if action["status"] == status
        )
        for status in ACTION_STATUSES
    }

    total_actions = len(actions)

    metric_cols = st.columns(3)

    metric_cols[0].metric("Total Actions", total_actions)
    metric_cols[1].metric("Pending Approvals", len(pending))
    metric_cols[2].metric(
        "Executed Successfully",
        status_counts["executed"],
    )

    metric_cols = st.columns(3)

    metric_cols[0].metric(
        "Rejected",
        status_counts["rejected"],
    )
    metric_cols[1].metric(
        "Failed",
        status_counts["failed"],
    )
    metric_cols[2].metric(
        "Awaiting Approval",
        status_counts["pending_approval"],
    )

    st.divider()

    # --------------------------------------------------
    # PENDING APPROVALS
    # --------------------------------------------------

    st.subheader("Pending Approval Requests")

    if not pending:
        st.success("There are no pending approvals.")

    else:
        for approval in pending:
            action = next(
                (
                    item for item in actions
                    if item["id"] == approval["action_id"]
                ),
                None,
            )

            with st.container(border=True):
                st.markdown(
                    f"**Approval #{approval['id']} "
                    f"— Action #{approval['action_id']}**"
                )

                if action:
                    st.write(
                        f"Ticket: #{action['ticket_id']}"
                    )
                    st.write(
                        f"Action: {action['action_type']}"
                    )
                    st.write(action["description"])

                    with st.expander("Proposed changes"):
                        st.json(action.get("input_data") or {})

                comment = st.text_area(
                    "Review comment",
                    key=f"comment_{approval['id']}",
                )

                col1, col2 = st.columns(2)

                with col1:
                    if st.button(
                        "Approve",
                        key=f"approve_{approval['id']}",
                        type="primary",
                        use_container_width=True,
                    ):
                        try:
                            result = api.approve(
                                approval["id"],
                                comment,
                            )

                            execution_status = result.get(
                                "execution_status",
                                "unknown",
                            )

                            if execution_status == "executed":
                                st.success(
                                    "Approved and executed successfully."
                                )
                            else:
                                st.warning(
                                    "Approval recorded. "
                                    f"Execution status: {execution_status}"
                                )

                            st.rerun()

                        except Exception as exc:
                            st.error(str(exc))

                with col2:
                    if st.button(
                        "Reject",
                        key=f"reject_{approval['id']}",
                        use_container_width=True,
                    ):
                        try:
                            api.reject(
                                approval["id"],
                                comment,
                            )

                            st.success("Approval rejected.")
                            st.rerun()

                        except Exception as exc:
                            st.error(str(exc))

    st.divider()

    # --------------------------------------------------
    # RESOLUTION ACTION HISTORY
    # --------------------------------------------------

    st.subheader("Resolution Action History")

    filter_options = ["All"] + ACTION_STATUSES

    selected_status = st.selectbox(
        "Filter by action status",
        options=filter_options,
        key="resolution_history_filter",
    )

    filtered_actions = [
        action
        for action in actions
        if (
            selected_status == "All"
            or action["status"] == selected_status
        )
    ]

    st.caption(
        f"Showing {len(filtered_actions)} of "
        f"{total_actions} resolution actions."
    )

    if not filtered_actions:
        st.info("No resolution actions match this filter.")

    else:
        for action in filtered_actions:
            action_id = action["id"]
            approval = approvals_by_action.get(action_id)

            with st.container(border=True):
                header_col, status_col = st.columns([3, 1])

                with header_col:
                    st.markdown(
                        f"**Action #{action_id} — "
                        f"Ticket #{action['ticket_id']}**"
                    )

                with status_col:
                    st.markdown(
                        f"**{action['status'].replace('_', ' ').title()}**"
                    )

                st.write(
                    f"Action type: {action['action_type']}"
                )
                st.write(action["description"])

                detail_col1, detail_col2 = st.columns(2)

                with detail_col1:
                    st.caption("Created at")
                    st.write(action.get("created_at") or "Unavailable")

                with detail_col2:
                    st.caption("Executed at")
                    st.write(action.get("executed_at") or "Not executed")

                if action.get("retry_of_action_id"):
                    st.write(
                        "Retry of action: "
                        f"#{action['retry_of_action_id']}"
                    )

                with st.expander(
                    f"View details — Action #{action_id}"
                ):
                    st.markdown("**Requested changes**")
                    st.json(action.get("input_data") or {})

                    st.markdown("**Execution result**")
                    result_data = action.get("result_data")

                    if result_data:
                        st.json(result_data)
                    else:
                        st.info("No execution result recorded.")

                    st.divider()

                    st.markdown("**Human review details**")

                    if approval:
                        st.write(
                            f"Approval ID: #{approval['id']}"
                        )
                        st.write(
                            f"Decision: {approval['status']}"
                        )
                        st.write(
                            f"Reviewer: "
                            f"{approval.get('reviewer') or 'Not reviewed'}"
                        )
                        st.write(
                            f"Review comment: "
                            f"{approval.get('review_comment') or 'No comment'}"
                        )
                        st.write(
                            f"Requested at: {approval.get('requested_at')}"
                        )
                        st.write(
                            f"Reviewed at: "
                            f"{approval.get('reviewed_at') or 'Not reviewed'}"
                        )

                    else:
                        st.info(
                            "No approval request is associated "
                            "with this action."
                        )

    st.divider()

    st.caption(
        "Resolution history is read from the backend. "
        "Approval decisions and execution outcomes are retained "
        "in their respective database records."
    )
