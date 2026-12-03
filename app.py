import streamlit as st

from agents.sql_agent import generate_sql, explain_sql

from utils.database import (
    execute_sql,
    execute_modification,
    get_sql_operation,
    preview_modification,
    get_total_employees,
    get_average_salary,
    get_total_departments,
    get_database_tables,
    get_table_preview,
    import_dataset,
    normalize_table_name,
)

from utils.ui import render_sidebar
from utils.charts import show_chart
from utils.exports import dataframe_to_csv


# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="AI SQL Agent",
    page_icon="🤖",
    layout="wide"
)


# =========================================================
# SIDEBAR
# =========================================================

selected_page = render_sidebar()

if selected_page == "Upload Dataset":
    st.title("📤 Upload Dataset")
    st.caption("Import a CSV as a new table in the database used by the AI SQL Agent.")
    uploaded_file = st.file_uploader("Choose a CSV file", type=["csv"], key="dataset_csv")
    if uploaded_file is not None:
        try:
            import pandas as pd
            dataframe = pd.read_csv(uploaded_file)
            st.write(f"Preview · {len(dataframe):,} rows · {len(dataframe.columns)} columns")
            st.dataframe(dataframe.head(100), use_container_width=True)
            suggested_name = normalize_table_name(uploaded_file.name.rsplit(".", 1)[0])
            table_name = st.text_input("Table name", value=suggested_name, key="dataset_table_name")
            if st.button("Import dataset", type="primary"):
                imported_name = import_dataset(dataframe, table_name)
                st.success(f"Imported {len(dataframe):,} rows into '{imported_name}'. The AI SQL Agent can query it now.")
                st.rerun()
        except Exception as error:
            st.error(f"Could not read or import this CSV: {error}")
    st.stop()

if selected_page == "Database Tables":
    st.title("🗃️ Database Tables")
    table_names = get_database_tables()
    if not table_names:
        st.info("No tables are available yet.")
    else:
        selected_table = st.selectbox("Choose a table", table_names)
        preview = get_table_preview(selected_table)
        st.caption(f"Showing up to 100 rows · {len(preview.columns)} columns")
        st.dataframe(preview, use_container_width=True)
    st.stop()



# =========================================================
# DASHBOARD
# =========================================================

if selected_page == "Dashboard":
    st.title("🤖 AI SQL Agent")

    st.caption(
        "Your AI-powered database assistant"
    )

    col1, col2, col3 = st.columns(3)


    with col1:

        st.metric(
            "👥 Employees",
            get_total_employees()
        )


    with col2:

        st.metric(
            "💰 Avg Salary",
            f"₹ {get_average_salary():,.2f}"
        )


    with col3:

        st.metric(
            "🏢 Departments",
            get_total_departments()
        )


    st.divider()

    st.caption(
        "Ask questions about your database in plain English."
    )


if selected_page == "AI SQL Chat":
    st.title("💬 AI SQL Chat")

    # =========================================================
    # SESSION STATE
    # =========================================================

    if "messages" not in st.session_state:

        st.session_state.messages = []


    if "pending_sql" not in st.session_state:

        st.session_state.pending_sql = None


    if "pending_operation" not in st.session_state:

        st.session_state.pending_operation = None


    # =========================================================
    # SHOW CHAT HISTORY
    # =========================================================

    for msg in st.session_state.messages:

        with st.chat_message(msg["role"]):

            # ---------------------------------------------
            # USER MESSAGE
            # ---------------------------------------------

            if msg["role"] == "user":

                st.write(
                    msg["content"]
                )

            # ---------------------------------------------
            # ASSISTANT MESSAGE
            # ---------------------------------------------

            else:

                st.write(
                    "### Generated SQL"
                )

                st.code(
                    msg["sql"],
                    language="sql"
                )


                # -----------------------------------------
                # AI EXPLANATION
                # -----------------------------------------

                if msg.get("explanation"):

                    st.write(
                        "### 🧠 AI Explanation"
                    )

                    st.info(
                        msg["explanation"]
                    )


                # -----------------------------------------
                # RESULTS
                # -----------------------------------------

                if msg.get("result") is not None:

                    st.write(
                        "### Results"
                    )

                    st.dataframe(
                        msg["result"],
                        use_container_width=True
                    )

                    # Chart

                    show_chart(
                        msg["result"]
                    )


    # =========================================================
    # PENDING DATABASE MODIFICATION
    # =========================================================

    if st.session_state.pending_sql:

        st.divider()

        st.warning(
            "⚠️ Database Modification Pending"
        )


        # ---------------------------------------------
        # Operation
        # ---------------------------------------------

        st.write(
            f"**Operation:** "
            f"`{st.session_state.pending_operation}`"
        )


        # ---------------------------------------------
        # SQL
        # ---------------------------------------------

        st.write(
            "### SQL to be executed"
        )

        st.code(
            st.session_state.pending_sql,
            language="sql"
        )


        # =====================================================
        # PREVIEW UPDATE / DELETE
        # =====================================================

        pending_operation = (
            st.session_state.pending_operation
        )


        if pending_operation in ["UPDATE", "DELETE"]:

            try:

                preview_result = preview_modification(
                    st.session_state.pending_sql
                )


                if preview_result is not None:

                    st.write(
                        "### 👀 Preview of Affected Records"
                    )


                    # -----------------------------------------
                    # No records
                    # -----------------------------------------

                    if preview_result.empty:

                        st.info(
                            "No records match the condition."
                        )


                    # -----------------------------------------
                    # Records found
                    # -----------------------------------------

                    else:

                        st.warning(
                            f"{len(preview_result)} "
                            "record(s) will be affected."
                        )

                        st.dataframe(
                            preview_result,
                            use_container_width=True
                        )


            except Exception as e:

                st.error(
                    f"Could not preview changes: {e}"
                )


        # =====================================================
        # CREATE / ALTER / DROP MESSAGE
        # =====================================================

        if pending_operation in [
            "CREATE",
            "ALTER",
            "DROP"
        ]:

            if pending_operation == "CREATE":

                st.info(
                    "ℹ️ This will create a new database object."
                )


            elif pending_operation == "ALTER":

                st.warning(
                    "⚠️ This will change the structure "
                    "of your database."
                )


            elif pending_operation == "DROP":

                st.error(
                    "🚨 DANGER: DROP permanently removes "
                    "the selected database object and its data."
                )


        st.write(
            "Please carefully review the SQL before "
            "executing it."
        )


        # =====================================================
        # CONFIRM / CANCEL
        # =====================================================

        confirm_col, cancel_col = st.columns(2)


        # =====================================================
        # CONFIRM
        # =====================================================

        with confirm_col:

            if st.button(
                "✅ Confirm & Execute",
                type="primary",
                use_container_width=True
            ):

                try:

                    result = execute_modification(
                        st.session_state.pending_sql
                    )


                    st.success(
                        f"✅ {result['operation']} "
                        "executed successfully!"
                    )


                    # -----------------------------------------
                    # Rows affected
                    # -----------------------------------------

                    affected_rows = result.get(
                        "affected_rows",
                        -1
                    )


                    if affected_rows >= 0:

                        st.info(
                            f"Rows affected: "
                            f"{affected_rows}"
                        )


                    # -----------------------------------------
                    # Clear pending operation
                    # -----------------------------------------

                    st.session_state.pending_sql = None

                    st.session_state.pending_operation = None


                    st.rerun()


                except Exception as e:

                    st.error(
                        f"❌ Database error: {e}"
                    )


        # =====================================================
        # CANCEL
        # =====================================================

        with cancel_col:

            if st.button(
                "❌ Cancel",
                use_container_width=True
            ):

                st.session_state.pending_sql = None

                st.session_state.pending_operation = None

                st.info(
                    "Operation cancelled. "
                    "Your database was not changed."
                )

                st.rerun()


    # =========================================================
    # CHAT INPUT
    # =========================================================

    question = st.chat_input(
        "Ask your database..."
    )


    # =========================================================
    # PROCESS USER QUESTION
    # =========================================================

    if question:

        # =====================================================
        # SAVE USER MESSAGE
        # =====================================================

        st.session_state.messages.append(
            {
                "role": "user",
                "content": question
            }
        )


        # =====================================================
        # DISPLAY USER MESSAGE
        # =====================================================

        with st.chat_message("user"):

            st.write(
                question
            )


        # =====================================================
        # AI RESPONSE
        # =====================================================

        with st.chat_message("assistant"):

            with st.spinner(
                "🤖 AI is thinking..."
            ):

                try:

                    # -----------------------------------------
                    # Generate SQL
                    # -----------------------------------------

                    sql = generate_sql(
                        question
                    )


                    # -----------------------------------------
                    # Detect SQL Operation
                    # -----------------------------------------

                    operation = get_sql_operation(
                        sql
                    )


                    if operation is None:

                        raise ValueError(
                            "The AI generated an unsupported "
                            "SQL operation."
                        )


                    # =================================================
                    # SELECT
                    # =================================================

                    if operation == "SELECT":

                        # Execute immediately

                        result = execute_sql(
                            sql
                        )


                        # -----------------------------------------
                        # SQL
                        # -----------------------------------------

                        st.write(
                            "### Generated SQL"
                        )

                        st.code(
                            sql,
                            language="sql"
                        )


                        # -----------------------------------------
                        # Explanation
                        # -----------------------------------------

                        explanation = explain_sql(
                            sql
                        )


                        st.write(
                            "### 🧠 AI Explanation"
                        )

                        st.info(
                            explanation
                        )


                        # -----------------------------------------
                        # Results
                        # -----------------------------------------

                        st.write(
                            "### Results"
                        )

                        st.dataframe(
                            result,
                            use_container_width=True
                        )


                        # -----------------------------------------
                        # Chart
                        # -----------------------------------------

                        show_chart(
                            result
                        )


                        # -----------------------------------------
                        # CSV
                        # -----------------------------------------

                        csv = dataframe_to_csv(
                            result
                        )


                        st.download_button(
                            label="⬇ Download CSV",
                            data=csv,
                            file_name="query_results.csv",
                            mime="text/csv"
                        )


                        # -----------------------------------------
                        # Save Assistant Message
                        # -----------------------------------------

                        st.session_state.messages.append(
                            {
                                "role": "assistant",
                                "sql": sql,
                                "explanation": explanation,
                                "result": result
                            }
                        )


                    # =================================================
                    # INSERT / UPDATE / DELETE / CREATE / ALTER / DROP
                    # =================================================

                    else:

                        st.write(
                            "### ⚠️ Database Modification"
                        )


                        # -----------------------------------------
                        # SQL
                        # -----------------------------------------

                        st.code(
                            sql,
                            language="sql"
                        )


                        # -----------------------------------------
                        # Explanation
                        # -----------------------------------------

                        explanation = explain_sql(
                            sql
                        )


                        st.write(
                            "### 🧠 AI Explanation"
                        )

                        st.info(
                            explanation
                        )


                        # -----------------------------------------
                        # Warning
                        # -----------------------------------------

                        st.warning(
                            f"This operation is "
                            f"`{operation}` and will modify "
                            "your database."
                        )


                        # -----------------------------------------
                        # Save Pending SQL
                        # -----------------------------------------

                        st.session_state.pending_sql = sql

                        st.session_state.pending_operation = (
                            operation
                        )


                        st.info(
                            "The database has NOT been changed. "
                            "Review the SQL and use the confirmation "
                            "button above to execute it."
                        )


                        # -----------------------------------------
                        # Rerun to show confirmation panel
                        # -----------------------------------------

                        st.rerun()


                except Exception as e:

                    st.error(
                        f"❌ Error: {e}"
                    )