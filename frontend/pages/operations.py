
import streamlit as st


TICKET_STATUSES = [
    "open",
    "in_progress",
    "resolved",
    "closed",
]

TICKET_PRIORITIES = [
    "low",
    "medium",
    "high",
    "urgent",
]

ACTION_STATUSES = [
    "proposed",
    "pending_approval",
    "approved",
    "rejected",
    "executed",
    "failed",
]


def render_operations():
    st.header("Support Agent Operations")
    st.caption(
        "Monitor support tickets, manage priorities, "
        "and track AI resolution activity."
    )

    api = st.session_state.api

    # --------------------------------------------------
    # LOAD BACKEND DATA
    # --------------------------------------------------

    try:
        tickets = api.get_tickets() or []
        actions = api.get_resolution_actions() or []

    except Exception as exc:
        st.error(f"Unable to load operations data: {exc}")
        return

    # --------------------------------------------------
    # TICKET METRICS
    # --------------------------------------------------

    total = len(tickets)

    open_count = sum(
        1 for t in tickets if t["status"] == "open"
    )

    progress_count = sum(
        1 for t in tickets if t["status"] == "in_progress"
    )

    resolved_count = sum(
        1 for t in tickets
        if t["status"] in ("resolved", "closed")
    )

    urgent_count = sum(
        1 for t in tickets
        if t["priority"] in ("high", "urgent")
    )

    st.subheader("Ticket Overview")

    cols = st.columns(5)

    cols[0].metric("Total Tickets", total)
    cols[1].metric("Open", open_count)
    cols[2].metric("In Progress", progress_count)
    cols[3].metric("Resolved / Closed", resolved_count)
    cols[4].metric("High / Urgent", urgent_count)

    st.divider()

    # --------------------------------------------------
    # RESOLUTION METRICS
    # --------------------------------------------------

    st.subheader("AI Resolution Overview")

    action_counts = {
        status: sum(
            1 for action in actions
            if action["status"] == status
        )
        for status in ACTION_STATUSES
    }

    cols = st.columns(4)

    cols[0].metric("Total Actions", len(actions))
    cols[1].metric("Executed", action_counts["executed"])
    cols[2].metric("Rejected", action_counts["rejected"])
    cols[3].metric("Failed", action_counts["failed"])

    st.divider()

    # --------------------------------------------------
    # TICKET FILTERS
    # --------------------------------------------------

    st.subheader("Ticket Management")

    search_col, status_col, priority_col = st.columns(3)

    with search_col:
        search_text = st.text_input(
            "Search ticket",
            placeholder="Ticket ID or subject",
        ).strip().lower()

    with status_col:
        selected_status = st.selectbox(
            "Filter by status",
            ["All"] + TICKET_STATUSES,
        )

    with priority_col:
        selected_priority = st.selectbox(
            "Filter by priority",
            ["All"] + TICKET_PRIORITIES,
        )

    filtered_tickets = []

    for ticket in tickets:
        if (
            selected_status != "All"
            and ticket["status"] != selected_status
        ):
            continue

        if (
            selected_priority != "All"
            and ticket["priority"] != selected_priority
        ):
            continue

        searchable = (
            str(ticket["id"])
            + " "
            + ticket["subject"]
            + " "
            + str(ticket["customer_id"])
        ).lower()

        if search_text and search_text not in searchable:
            continue

        filtered_tickets.append(ticket)

    st.caption(
        f"Showing {len(filtered_tickets)} of {total} tickets."
    )

    # --------------------------------------------------
    # TICKET CARDS
    # --------------------------------------------------

    st.subheader("All Support Tickets")

    if not filtered_tickets:
        st.info("No tickets match the selected filters.")

    else:
        for ticket in filtered_tickets:
            ticket_id = ticket["id"]

            with st.container(border=True):

                header_col, status_col, priority_col = st.columns(
                    [3, 1, 1]
                )

                with header_col:
                    st.markdown(
                        f"**Ticket #{ticket_id}**"
                    )
                    st.write(ticket["subject"])

                with status_col:
                    st.caption("STATUS")
                    st.write(
                        ticket["status"].replace(
                            "_", " "
                        ).title()
                    )

                with priority_col:
                    st.caption("PRIORITY")
                    st.write(
                        ticket["priority"].upper()
                    )

                st.divider()

                customer_col, category_col, created_col = (
                    st.columns(3)
                )

                customer_col.write(
                    f"Customer: #{ticket['customer_id']}"
                )

                category_col.write(
                    f"Category: "
                    f"{ticket.get('category') or 'Uncategorized'}"
                )

                created_col.write(
                    f"Created: {ticket['created_at']}"
                )

                st.markdown("**Description**")
                st.write(ticket["description"])

    st.divider()

    # --------------------------------------------------
    # TICKET DETAILS AND STAFF UPDATES
    # --------------------------------------------------

    st.subheader("Ticket Details and Management")

    if not filtered_tickets:
        st.info("There are no tickets available to manage.")

    for ticket in filtered_tickets:
        ticket_id = ticket["id"]

        with st.expander(
            f"Manage Ticket #{ticket_id} — {ticket['subject']}"
        ):
            col1, col2 = st.columns(2)

            with col1:
                st.write(
                    f"**Customer ID:** {ticket['customer_id']}"
                )
                st.write(
                    f"**Status:** {ticket['status']}"
                )
                st.write(
                    f"**Priority:** {ticket['priority']}"
                )

            with col2:
                st.write(
                    f"**Category:** "
                    f"{ticket.get('category') or 'Uncategorized'}"
                )
                st.write(
                    f"**Created:** {ticket['created_at']}"
                )
                st.write(
                    f"**Updated:** {ticket['updated_at']}"
                )

            st.markdown("**Update Ticket**")

            current_status = ticket["status"]
            current_priority = ticket["priority"]

            if current_status not in TICKET_STATUSES:
                st.warning(
                    f"Unknown ticket status: {current_status}"
                )
                continue

            if current_priority not in TICKET_PRIORITIES:
                st.warning(
                    f"Unknown ticket priority: {current_priority}"
                )
                continue

            with st.form(key=f"ticket_update_{ticket_id}"):

                new_status = st.selectbox(
                    "Ticket status",
                    TICKET_STATUSES,
                    index=TICKET_STATUSES.index(current_status),
                    key=f"status_{ticket_id}",
                )

                new_priority = st.selectbox(
                    "Ticket priority",
                    TICKET_PRIORITIES,
                    index=TICKET_PRIORITIES.index(current_priority),
                    key=f"priority_{ticket_id}",
                )

                submitted = st.form_submit_button(
                    "Save Ticket Changes",
                    type="primary",
                    use_container_width=True,
                )

                if submitted:
                    updates = {}

                    if new_status != current_status:
                        updates["status"] = new_status

                    if new_priority != current_priority:
                        updates["priority"] = new_priority

                    if not updates:
                        st.info("No changes were made.")

                    else:
                        try:
                            api.update_ticket(
                                ticket_id,
                                updates,
                            )

                            st.success(
                                f"Ticket #{ticket_id} updated successfully."
                            )

                            st.rerun()

                        except Exception as exc:
                            st.error(
                                f"Ticket update failed: {exc}"
                            )

    st.divider()

    # --------------------------------------------------
    # RECENT RESOLUTION ACTIVITY
    # --------------------------------------------------

    st.subheader("Recent AI Resolution Activity")

    recent_actions = sorted(
        actions,
        key=lambda action: action.get("created_at") or "",
        reverse=True,
    )[:10]

    if not recent_actions:
        st.info("No resolution actions recorded yet.")

    else:
        activity_data = [
            {
                "Action ID": action["id"],
                "Ticket ID": action["ticket_id"],
                "Action Type": action["action_type"],
                "Status": action["status"],
                "Created": action.get("created_at"),
            }
            for action in recent_actions
        ]

        st.dataframe(
            activity_data,
            use_container_width=True,
            hide_index=True,
        )

    st.caption(
        "Ticket updates are performed through the authenticated "
        "staff API. AI resolution actions remain subject to "
        "the human approval workflow."
    )
