
import streamlit as st


def render_customer_chat():
    api = st.session_state.api
    user = st.session_state.user

    st.header("💬 Customer Support Chat")

    # --------------------------------------------------
    # INITIALIZE SESSION STATE
    # --------------------------------------------------

    if "selected_ticket" not in st.session_state:
        st.session_state.selected_ticket = None

    if "selected_conversation" not in st.session_state:
        st.session_state.selected_conversation = None

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    if "latest_agent_result" not in st.session_state:
        st.session_state.latest_agent_result = None

    # --------------------------------------------------
    # SUCCESS NOTIFICATION
    # --------------------------------------------------

    if "ticket_created_message" in st.session_state:
        st.success(st.session_state.pop("ticket_created_message"))

    # --------------------------------------------------
    # CREATE SUPPORT TICKET
    # --------------------------------------------------

    st.subheader("Create a Support Ticket")

    with st.form("create_ticket_form"):
        subject = st.text_input(
            "Subject",
            max_chars=255,
            placeholder="Briefly describe your issue",
        )

        description = st.text_area(
            "Description",
            placeholder="Explain your issue in detail...",
        )

        category = st.text_input(
            "Category",
            placeholder="e.g. account_access, payments, orders",
        )

        priority = st.selectbox(
            "Priority",
            ["low", "medium", "high", "urgent"],
            index=1,
        )

        submitted = st.form_submit_button(
            "Create Support Ticket",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        if not subject.strip() or not description.strip():
            st.error("Subject and description are required.")

        else:
            customer_id = user.get("customer_id")

            if customer_id is None:
                st.error(
                    "Your account is not linked to a customer profile. "
                    "Please contact support."
                )

            else:
                try:
                    with st.spinner("Creating your support ticket..."):
                        result = api.create_ticket(
                            customer_id=customer_id,
                            subject=subject.strip(),
                            description=description.strip(),
                            category=category.strip() or None,
                            priority=priority,
                        )

                    st.session_state.ticket_created_message = (
                        f"Ticket #{result['id']} created successfully!"
                    )

                    st.session_state.selected_ticket = result["id"]
                    st.session_state.selected_conversation = None
                    st.session_state.chat_history = []
                    st.session_state.latest_agent_result = None

                    st.rerun()

                except Exception as exc:
                    st.error(f"Ticket creation failed: {exc}")

    st.divider()

    # --------------------------------------------------
    # LOAD SUPPORT TICKETS
    # --------------------------------------------------

    st.subheader("Your Support Tickets")

    try:
        tickets = api.get_tickets()

    except Exception as exc:
        st.error(f"Unable to load tickets: {exc}")
        return

    if not tickets:
        st.info("You don't have any support tickets yet.")
        return

    ticket_options = {
        f"Ticket #{ticket['id']} - "
        f"{ticket.get('subject', 'Support request')}": ticket["id"]
        for ticket in tickets
    }

    labels = list(ticket_options.keys())

    selected_index = 0

    if st.session_state.selected_ticket in ticket_options.values():
        selected_index = list(ticket_options.values()).index(
            st.session_state.selected_ticket
        )

    selected_label = st.selectbox(
        "Select Support Ticket",
        labels,
        index=selected_index,
        key="ticket_selector",
    )

    ticket_id = ticket_options[selected_label]

    if st.session_state.selected_ticket != ticket_id:
        st.session_state.selected_ticket = ticket_id
        st.session_state.selected_conversation = None
        st.session_state.chat_history = []
        st.session_state.latest_agent_result = None

    # --------------------------------------------------
    # LOAD CONVERSATIONS
    # --------------------------------------------------

    try:
        conversations = api.get_conversations(ticket_id)

    except Exception as exc:
        st.error(f"Unable to load conversations: {exc}")
        return

    if not conversations:
        st.info("No conversation exists for this ticket yet.")

        if st.button("Start Conversation", type="primary"):
            try:
                conversation = api.create_conversation(ticket_id)

                st.session_state.selected_conversation = (
                    conversation["id"]
                )

                st.session_state.chat_history = []
                st.session_state.latest_agent_result = None

                st.rerun()

            except Exception as exc:
                st.error(f"Unable to start conversation: {exc}")

        return

    # --------------------------------------------------
    # SELECT CONVERSATION
    # --------------------------------------------------

    conversation_options = {
        f"Conversation #{item['id']} ({item['status']})": item["id"]
        for item in conversations
    }

    conversation_labels = list(conversation_options.keys())

    selected_conversation_index = 0

    if st.session_state.selected_conversation in conversation_options.values():
        selected_conversation_index = list(
            conversation_options.values()
        ).index(st.session_state.selected_conversation)

    selected_conversation_label = st.selectbox(
        "Select Conversation",
        conversation_labels,
        index=selected_conversation_index,
        key="conversation_selector",
    )

    conversation_id = conversation_options[
        selected_conversation_label
    ]

    if st.session_state.selected_conversation != conversation_id:
        st.session_state.selected_conversation = conversation_id
        st.session_state.latest_agent_result = None

        try:
            messages = api.get_messages(conversation_id)
            st.session_state.chat_history = messages

        except Exception as exc:
            st.error(f"Unable to load messages: {exc}")
            return

    # --------------------------------------------------
    # CHAT INTERFACE
    # --------------------------------------------------

    st.divider()
    st.subheader("Conversation")

    for message in st.session_state.chat_history:
        role = (
            "assistant"
            if message["sender_type"] == "agent"
            else "user"
        )

        with st.chat_message(role):
            st.write(message["content"])

    # --------------------------------------------------
    # RAW AGENT API RESPONSE AND DIAGNOSTICS
    # --------------------------------------------------

    agent_result = st.session_state.latest_agent_result

    st.divider()
    st.subheader("AI Agent Diagnostics")

    with st.expander("Raw Agent API Response", expanded=True):
        if agent_result is not None:
            if isinstance(agent_result, dict):
                st.json(agent_result)
            else:
                st.write(agent_result)
        else:
            st.info(
                "No agent API response is available yet. "
                "Send a message to the AI assistant first."
            )

    if isinstance(agent_result, dict):

        # Knowledge base context
        st.write(
            "Knowledge Base Context:",
            "Available"
            if agent_result.get("has_context")
            else "Not available",
        )

        # Knowledge base sources
        sources = agent_result.get("sources") or []

        with st.expander("Knowledge Base Sources"):
            if sources:
                for index, source in enumerate(sources, start=1):
                    st.markdown(f"**Source {index}**")

                    if isinstance(source, dict):
                        st.json(source)
                    else:
                        st.write(source)
            else:
                st.warning("No knowledge-base sources were returned.")

        # Tools used
        tools_used = agent_result.get("tools_used") or []

        with st.expander("Tools Used"):
            if tools_used:
                st.write(tools_used)
            else:
                st.warning("No tools were reported by the API.")

        # Resolution action
        resolution_action = agent_result.get("resolution_action")

        with st.expander("Resolution Action"):
            if resolution_action:
                st.json(resolution_action)
            else:
                st.info("No resolution action was returned by the API.")

        # Approval request
        approval_request = agent_result.get("approval_request")

        with st.expander("Approval Request"):
            if approval_request:
                st.json(approval_request)
            else:
                st.info("No approval request was returned by the API.")

    elif agent_result is not None:
        st.warning(
            "The agent API response is not a dictionary. "
            "Check the raw response above."
        )

    # --------------------------------------------------
    # CHECK CONVERSATION STATUS
    # --------------------------------------------------

    conversation = next(
        (
            item for item in conversations
            if item["id"] == conversation_id
        ),
        None,
    )

    if conversation is None:
        st.error("Selected conversation could not be found.")
        return

    if conversation["status"] == "closed":
        st.warning("This conversation is closed.")
        return

    # --------------------------------------------------
    # SEND CUSTOMER MESSAGE
    # --------------------------------------------------

    prompt = st.chat_input(
        "Describe your issue or ask a question..."
    )

    if prompt:
        with st.chat_message("user"):
            st.write(prompt)

        try:
            with st.spinner("AI assistant is thinking..."):
                result = api.send_agent_message(
                    conversation_id,
                    prompt,
                )

            # Preserve the complete API response
            st.session_state.latest_agent_result = result

            if not isinstance(result, dict):
                st.error(
                    "The agent API returned an unexpected response."
                )
                st.write(result)
                return

            # Add customer message to chat history
            customer_message = result.get("customer_message")

            if customer_message:
                st.session_state.chat_history.append(
                    customer_message
                )

            # Add agent response to chat history
            agent_message = result.get("agent_message")

            if agent_message:
                st.session_state.chat_history.append(
                    agent_message
                )

            # Refresh the page to display the response and diagnostics
            st.rerun()

        except Exception as exc:
            st.error(f"Unable to process your message: {exc}")
