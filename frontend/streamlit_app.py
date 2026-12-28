
import streamlit as st

from frontend.utils.auth import (
    initialize_auth,
    login_user,
    logout_user,
)

st.set_page_config(
    page_title="AI Customer Support Intelligence",
    page_icon="🤖",
    layout="wide",
)

initialize_auth()

st.title("🤖 AI Customer Support Intelligence Platform")
st.caption("Intelligent support operations with human-supervised resolution.")

# --------------------------------------------------
# LOGIN AND REGISTRATION
# --------------------------------------------------

if not st.session_state.authenticated:

    login_tab, register_tab = st.tabs(["Login", "Create Account"])

    with login_tab:
        st.subheader("Welcome Back")

        email = st.text_input("Email", key="login_email")
        password = st.text_input(
            "Password",
            type="password",
            key="login_password",
        )

        if st.button("Login", type="primary", use_container_width=True):
            try:
                login_user(email, password)

                st.success("Login successful.")
                st.rerun()

            except Exception as exc:
                st.error(str(exc))

    with register_tab:
        st.subheader("Create Customer Account")

        full_name = st.text_input("Full Name", key="register_name")
        register_email = st.text_input(
            "Registration Email",
            key="register_email",
        )
        register_password = st.text_input(
            "Create Password",
            type="password",
            key="register_password",
        )

        if st.button("Register", use_container_width=True):
            try:
                result = st.session_state.api.register(
                    full_name,
                    register_email,
                    register_password,
                )

                st.success(
                    f"Account created for {result['full_name']}. "
                    "Please log in."
                )

            except Exception as exc:
                st.error(str(exc))

# --------------------------------------------------
# AUTHENTICATED APPLICATION
# --------------------------------------------------

else:
    user = st.session_state.user
    role = str(user.get("role", "customer")).lower().strip()

    pages = [
        "Dashboard",
        "Customer Chat",
    ]

    if role in ("admin", "support_agent"):
        pages.extend([
            "Operations",
            "Approvals",
        ])

    # --------------------------------------------------
    # SIDEBAR NAVIGATION
    # --------------------------------------------------

    with st.sidebar:
        st.title("🤖 Support Workspace")

        st.write(f"**{user['full_name']}**")
        st.caption(f"Role: {role}")

        st.divider()
        st.subheader("Navigation")

        if "next_page" in st.session_state:
            requested_page = st.session_state.pop("next_page")

            if requested_page in pages:
                st.session_state["main_navigation"] = requested_page

        if "main_navigation" not in st.session_state:
            st.session_state["main_navigation"] = "Dashboard"

        page = st.radio(
            "Select a workspace",
            options=pages,
            key="main_navigation",
            label_visibility="collapsed",
        )

        st.divider()

        if st.button("🚪 Logout", use_container_width=True):
            logout_user()
            st.rerun()

    # --------------------------------------------------
    # DASHBOARD
    # --------------------------------------------------

    if page == "Dashboard":
        st.header("Dashboard")

        st.write(
            f"Welcome, **{user['full_name']}**. "
            "Your AI Customer Support workspace is ready."
        )

        st.divider()

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("💬 Customer Chat")
            st.write(
                "Create support conversations, ask questions, "
                "and receive AI-powered assistance."
            )

            if st.button(
                "Open Customer Chat",
                type="primary",
                use_container_width=True,
            ):
                st.session_state["next_page"] = "Customer Chat"
                st.rerun()

        with col2:
            if role in ("admin", "support_agent"):
                st.subheader("✅ Resolution Approvals")
                st.write(
                    "Review and approve proposed ticket resolution actions."
                )

                if st.button("Open Approvals", use_container_width=True):
                    st.session_state["next_page"] = "Approvals"
                    st.rerun()

            else:
                st.subheader("🤖 AI Assistance")
                st.write(
                    "Get knowledge-base-grounded answers "
                    "from the customer support agent."
                )

    # --------------------------------------------------
    # CUSTOMER CHAT
    # --------------------------------------------------

    elif page == "Customer Chat":
        from frontend.pages.customer_chat import render_customer_chat

        render_customer_chat()

    elif page == "Operations":
        if role not in ("admin", "support_agent"):
            st.error("You are not authorized to access operations.")
        else:
            from frontend.pages.operations import render_operations

            render_operations()

    # --------------------------------------------------
    # APPROVALS
    # --------------------------------------------------

    elif page == "Approvals":
        if role not in ("admin", "support_agent"):
            st.error("You are not authorized to access approvals.")
        else:
            from frontend.pages.approvals import render_approvals

            render_approvals()
