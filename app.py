import sqlite3
import os
import time
import streamlit as st

from dotenv import load_dotenv
from google import genai
from utils.prompts import FINWISE_SYSTEM_PROMPT
# ==========================================
# 1. LOAD ENVIRONMENT VARIABLES
# ==========================================
load_dotenv()

try:
    API_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    API_KEY = os.getenv("GEMINI_API_KEY")
# ==========================================
# 2. STREAMLIT PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="FinWise AI",
    page_icon="💰",
    layout="wide"
)

# ==========================================
# SQLITE DATABASE
# ==========================================


# ==========================================
# SQLITE DATABASE
# ==========================================

DB_NAME = "finwise.db"


def initialize_database():
    conn = sqlite3.connect(DB_NAME)

    # Existing expense table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            date TEXT NOT NULL
        )
    """)

    # New chat history table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # New chat messages table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (chat_id) REFERENCES chats(id)
        )
    """)

    conn.commit()
    conn.close()


def load_expenses():
    conn = sqlite3.connect(DB_NAME)

    cursor = conn.execute("""
        SELECT description, amount, category, date
        FROM expenses
        ORDER BY id
    """)

    records = cursor.fetchall()
    conn.close()

    return [
        {
            "Description": row[0],
            "Amount": row[1],
            "Category": row[2],
            "Date": row[3]
        }
        for row in records
    ]


def save_expense(expense):
    conn = sqlite3.connect(DB_NAME)

    conn.execute("""
        INSERT INTO expenses
        (description, amount, category, date)
        VALUES (?, ?, ?, ?)
    """, (
        expense["Description"],
        expense["Amount"],
        expense["Category"],
        expense["Date"]
    ))

    conn.commit()
    conn.close()


def delete_all_expenses():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("DELETE FROM expenses")
    conn.commit()
    conn.close()


# Create a new conversation
def create_chat(title="New Chat"):
    conn = sqlite3.connect(DB_NAME)

    cursor = conn.execute(
        "INSERT INTO chats (title) VALUES (?)",
        (title,)
    )

    chat_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return chat_id


# Save a chatbot message
def save_chat_message(chat_id, role, content):
    conn = sqlite3.connect(DB_NAME)

    conn.execute("""
        INSERT INTO chat_messages (chat_id, role, content)
        VALUES (?, ?, ?)
    """, (chat_id, role, content))

    conn.commit()
    conn.close()


# Load all conversations
def load_chats():
    conn = sqlite3.connect(DB_NAME)

    cursor = conn.execute("""
        SELECT id, title, created_at
        FROM chats
        ORDER BY id DESC
    """)

    chats = cursor.fetchall()
    conn.close()

    return chats


# Load messages from a selected conversation
def load_chat_messages(chat_id):
    conn = sqlite3.connect(DB_NAME)

    cursor = conn.execute("""
        SELECT role, content
        FROM chat_messages
        WHERE chat_id = ?
        ORDER BY id
    """, (chat_id,))

    messages = cursor.fetchall()
    conn.close()

    return [
        {"role": row[0], "content": row[1]}
        for row in messages
    ]


# Update conversation title
def update_chat_title(chat_id, title):
    conn = sqlite3.connect(DB_NAME)

    conn.execute("""
        UPDATE chats
        SET title = ?
        WHERE id = ?
    """, (title, chat_id))

    conn.commit()
    conn.close()


initialize_database()
# ==========================================
# 3. APPLICATION HEADING
# ==========================================

st.title("💰 FinWise - Smart Finance Assistant")
st.caption("Your personal AI-powered finance companion")

st.divider()


# ==========================================
# 4. CHECK API KEY
# ==========================================

if not API_KEY:
    st.error(
        "Gemini API key not found. "
        "Please check your .env file."
    )
    st.stop()


# ==========================================
# 5. INITIALIZE GEMINI CLIENT
# ==========================================

client = genai.Client(api_key=API_KEY)



# ==========================================
# 6. INITIALIZE CHAT HISTORY
# ==========================================

if "current_chat_id" not in st.session_state:
    chats = load_chats()

    if chats:
        st.session_state.current_chat_id = chats[0][0]
        st.session_state.messages = load_chat_messages(chats[0][0])
    else:
        new_id = create_chat()
        st.session_state.current_chat_id = new_id
        st.session_state.messages = []


# ==========================================
# 7. SIDEBAR WITH CHAT HISTORY
# ==========================================

with st.sidebar:

    st.title("💰 FinWise AI")
    st.caption("Your Smart Finance Assistant")

    if st.button("➕ New Chat", use_container_width=True):
        new_id = create_chat()
        st.session_state.current_chat_id = new_id
        st.session_state.messages = []
        st.rerun()

    st.divider()

    st.subheader("💬 Chat History")

    chats = load_chats()

    if chats:
        for chat in chats:

            chat_id = chat[0]
            chat_title = chat[1]

            if st.button(
                f"💬 {chat_title}",
                key=f"history_{chat_id}",
                use_container_width=True
            ):
                st.session_state.current_chat_id = chat_id
                st.session_state.messages = load_chat_messages(chat_id)
                st.rerun()
    else:
        st.caption("No previous conversations yet.")

    st.divider()

    st.subheader("What I can help with")

    st.write("💵 Budget Planning")
    st.write("📊 Expense Management")
    st.write("🐷 Savings Tips")
    st.write("📚 Financial Learning")


# ==========================================
# 8. DISPLAY CHAT MESSAGES
# ==========================================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# ==========================================
# 9. CHAT INPUT
# ==========================================

user_input = st.chat_input(
    "Ask FinWise anything about personal finance..."
)


# ==========================================
# 10. PROCESS USER MESSAGE
# ==========================================

if user_input:

    chat_id = st.session_state.current_chat_id

    # Save user question
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    save_chat_message(chat_id, "user", user_input)

    # Automatically generate conversation title
    user_messages = [
        m for m in st.session_state.messages
        if m["role"] == "user"
    ]

    if len(user_messages) == 1:
        title = user_input[:35]
        update_chat_title(chat_id, title)

    # Prepare conversation context
    conversation = ""

    for message in st.session_state.messages[-10:]:
        conversation += (
            f'{message["role"]}: {message["content"]}\n'
        )

    full_prompt = (
        FINWISE_SYSTEM_PROMPT
        + "\n\nConversation:\n"
        + conversation
        + "\nFinWise:"
    )

    # Generate AI response
    with st.spinner("FinWise is thinking..."):

        try:
            for attempt in range(3):

                try:
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=full_prompt
                    )
                    break

                except Exception as e:
                    if "503" in str(e) and attempt < 2:
                        wait_time = 2 ** (attempt + 1)
                        st.warning(
                            f"Gemini is busy. Retrying in {wait_time} seconds..."
                        )
                        time.sleep(wait_time)
                    else:
                        raise

            answer = response.text

            if not answer:
                raise ValueError("Gemini returned an empty response.")

            # Save assistant response
            st.session_state.messages.append({
                "role": "assistant",
                "content": answer
            })

            save_chat_message(chat_id, "assistant", answer)

        except Exception as e:
            st.error("Unable to generate a response.")
            st.caption(f"Error details: {str(e)}")

    st.rerun()


    # ======================================
    # 11. PREPARE CONVERSATION CONTEXT
    # ======================================

    conversation = ""

    for message in st.session_state.messages[-10:]:

        conversation += (
            f'{message["role"]}: {message["content"]}\n'
        )


    full_prompt = (
        FINWISE_SYSTEM_PROMPT
        + "\n\nConversation:\n"
        + conversation
        + "\nFinWise:"
    )


    # ======================================
    # 12. GENERATE AI RESPONSE
    # ======================================

    with st.chat_message("assistant"):

        with st.spinner("FinWise is thinking..."):

            try:

                # Retry mechanism for temporary 503 errors
                for attempt in range(3):

                    try:

                        response = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=full_prompt
                        )

                        break

                    except Exception as e:

                        if "503" in str(e) and attempt < 2:

                            wait_time = 2 ** (attempt + 1)

                            st.warning(
                                f"Gemini is busy. Retrying "
                                f"in {wait_time} seconds..."
                            )

                            time.sleep(wait_time)

                        else:
                            raise


                # Extract AI response
                answer = response.text

                if not answer:
                    raise ValueError(
                        "Gemini returned an empty response."
                    )

                # Display response
                st.markdown(answer)

                # Save response in chat history
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })


            # ==================================
            # 13. ERROR HANDLING
            # ==================================

            except Exception as e:

                st.error(
                    "Unable to generate a response. "
                    "Please check your internet connection, "
                    "API key and Gemini model availability."
                )

                st.caption(f"Error details: {str(e)}")

# ==========================================
# 14. SMART BUDGET PLANNER
# ==========================================

st.divider()

st.header("💰 Smart Budget Planner")

st.write(
    "Plan your monthly income and automatically "
    "allocate money for needs, wants and savings."
)

# Monthly income
income = st.number_input(
    "Enter your monthly income (₹)",
    min_value=0,
    value=20000,
    step=1000
)

st.subheader("Allocate Your Income")

# Needs allocation
needs_pct = st.slider(
    "🏠 Needs (%)",
    min_value=0,
    max_value=100,
    value=50
)

# Wants allocation
wants_pct = st.slider(
    "🎉 Wants (%)",
    min_value=0,
    max_value=100 - needs_pct,
    value=min(30, 100 - needs_pct)
)

# Savings allocation
savings_pct = 100 - needs_pct - wants_pct

# Calculate amounts
needs_amount = income * needs_pct / 100
wants_amount = income * wants_pct / 100
savings_amount = income * savings_pct / 100

st.divider()

st.subheader("📊 Your Monthly Budget")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Needs",
        f"₹{needs_amount:,.2f}",
        f"{needs_pct}%"
    )

with col2:
    st.metric(
        "Wants",
        f"₹{wants_amount:,.2f}",
        f"{wants_pct}%"
    )

with col3:
    st.metric(
        "Savings",
        f"₹{savings_amount:,.2f}",
        f"{savings_pct}%"
    )

# Budget chart
st.subheader("📈 Budget Distribution")

budget_data = {
    "Category": ["Needs", "Wants", "Savings"],
    "Amount": [
        needs_amount,
        wants_amount,
        savings_amount
    ]
}

st.bar_chart(
    budget_data,
    x="Category",
    y="Amount"
)

# Budget summary
st.subheader("💡 Financial Summary")

st.write(f"**Monthly Income:** ₹{income:,.2f}")
st.write(f"**Total Allocated:** ₹{needs_amount + wants_amount + savings_amount:,.2f}")
st.write(f"**Savings Percentage:** {savings_pct}%")

if savings_pct >= 20:
    st.success("Great! You are maintaining a healthy savings allocation.")
else:
    st.warning("Consider increasing your savings allocation.")

st.info(
    "FinWise Tip: Follow the 50/30/20 budgeting rule "
    "as a starting point and adjust it according to your needs."
)

# ==========================================
# EXPENSE TRACKER
# ==========================================

# ==========================================
# EXPENSE TRACKER
# ==========================================

import pandas as pd
from datetime import date

st.divider()

st.header("💳 Expense Tracker")
st.write("Record and monitor your daily expenses.")

# Load expenses from SQLite database
if "expenses" not in st.session_state:
    st.session_state.expenses = load_expenses()

# Add expense form
st.subheader("➕ Add New Expense")

with st.form("expense_form", clear_on_submit=True):

    expense_name = st.text_input(
        "Expense Description",
        placeholder="Example: Food, Travel, Database Test"
    )

    expense_amount = st.number_input(
        "Amount (₹)",
        min_value=0.0,
        value=0.0,
        step=10.0
    )

    expense_category = st.selectbox(
        "Select Category",
        [
            "Food",
            "Travel",
            "Education",
            "Shopping",
            "Entertainment",
            "Bills",
            "Healthcare",
            "Other"
        ]
    )

    expense_date = st.date_input(
        "Expense Date",
        value=date.today()
    )

    submitted = st.form_submit_button(
        "Add Expense",
        use_container_width=True
    )

# Save expense
if submitted:

    if not expense_name.strip():
        st.warning("Please enter an expense description.")

    elif expense_amount <= 0:
        st.warning("Please enter an amount greater than zero.")

    else:

        new_expense = {
            "Description": expense_name.strip(),
            "Amount": float(expense_amount),
            "Category": expense_category,
            "Date": str(expense_date)
        }

        try:
            # Save permanently to SQLite
            save_expense(new_expense)

            # Reload saved expenses
            st.session_state.expenses = load_expenses()

            st.success("Expense added successfully!")

            st.rerun()

        except Exception as e:
            st.error(f"Unable to save expense: {e}")

# Expense Summary
st.divider()
st.subheader("📊 Expense Summary")

if st.session_state.expenses:

    df = pd.DataFrame(st.session_state.expenses)

    total_expenses = df["Amount"].sum()
    expense_count = len(df)

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Total Expenses",
            f"₹{total_expenses:,.2f}"
        )

    with col2:
        st.metric(
            "Number of Transactions",
            expense_count
        )

    st.subheader("📋 Transaction History")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("📈 Category-wise Spending")

    category_data = df.groupby("Category")["Amount"].sum()

    st.bar_chart(category_data)

    csv_data = df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="📥 Download Expense Report",
        data=csv_data,
        file_name="FinWise_Expense_Report.csv",
        mime="text/csv",
        use_container_width=True
    )

    # Clear expenses
    if st.button("🗑️ Clear All Expenses"):

        delete_all_expenses()

        st.session_state.expenses = []

        st.success("All expenses deleted successfully!")

        st.rerun()

else:

    st.info(
        "No expenses recorded yet. "
        "Add your first expense above!"
    )

# ==========================================
# FINANCIAL DASHBOARD
# ==========================================

from datetime import datetime

st.divider()

st.header("📊 FinWise Financial Dashboard")

st.write(
    "Get a complete overview of your financial activities."
)

# Check expense records
if "expenses" not in st.session_state:
    st.session_state.expenses = []

# Convert expenses into DataFrame
if st.session_state.expenses:

    df_dashboard = pd.DataFrame(
        st.session_state.expenses
    )

    df_dashboard["Date"] = pd.to_datetime(
        df_dashboard["Date"]
    )

    # Current month expenses
    current_month = datetime.now().month
    current_year = datetime.now().year

    monthly_df = df_dashboard[
        (df_dashboard["Date"].dt.month == current_month) &
        (df_dashboard["Date"].dt.year == current_year)
    ]

    monthly_expenses = monthly_df["Amount"].sum()

else:
    df_dashboard = pd.DataFrame(
        columns=["Description", "Amount", "Category", "Date"]
    )
    monthly_df = df_dashboard
    monthly_expenses = 0


# Dashboard metrics
monthly_income = float(income)

remaining_balance = monthly_income - monthly_expenses

savings_rate = (
    (remaining_balance / monthly_income) * 100
    if monthly_income > 0 else 0
)

st.subheader("💰 Monthly Financial Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Monthly Income",
        f"₹{monthly_income:,.2f}"
    )

with col2:
    st.metric(
        "Monthly Expenses",
        f"₹{monthly_expenses:,.2f}"
    )

with col3:
    st.metric(
        "Remaining Balance",
        f"₹{remaining_balance:,.2f}",
        delta=f"{remaining_balance:,.2f}"
    )


# Savings rate
st.subheader("🐷 Savings Overview")

st.metric(
    "Remaining Income Percentage",
    f"{savings_rate:.1f}%"
)

# Expense category analysis
st.subheader("📈 Spending Analysis")

if not monthly_df.empty:

    category_summary = (
        monthly_df.groupby("Category")["Amount"]
        .sum()
        .sort_values(ascending=False)
    )

    st.bar_chart(category_summary)

    st.subheader("📋 Recent Transactions")

    st.dataframe(
        monthly_df.sort_values(
            "Date",
            ascending=False
        ).head(5),
        use_container_width=True,
        hide_index=True
    )

else:
    st.info(
        "No expenses recorded for this month. "
        "Add expenses to see your financial analysis."
    )


# Financial insights
st.subheader("💡 FinWise Financial Insights")

if monthly_income == 0:

    st.warning("Enter your monthly income in the Budget Planner.")

elif remaining_balance < 0:

    st.error(
        "Your expenses exceed your monthly income. "
        "Review your spending."
    )

elif savings_rate >= 20:

    st.success(
        "Great financial management! "
        "You have maintained at least 20% of your income."
    )

else:

    st.warning(
        "Your remaining income is below 20%. "
        "Try reducing unnecessary expenses."
    )

st.caption(
    "FinWise Dashboard | Personal Finance Management"
)

# ==========================================
# SAVINGS GOAL CALCULATOR
# ==========================================

import math

st.divider()

st.header("🐷 Savings Goal Calculator")

st.write(
    "Set your financial goal and calculate "
    "how long it will take to achieve it."
)

st.subheader("🎯 Set Your Savings Goal")

goal_name = st.text_input(
    "What are you saving for?",
    placeholder="Example: New Laptop, Bike, Education"
)

goal_amount = st.number_input(
    "Target Amount (₹)",
    min_value=0,
    value=50000,
    step=1000
)

current_savings = st.number_input(
    "Current Savings (₹)",
    min_value=0,
    value=5000,
    step=500
)

monthly_saving = st.number_input(
    "How much can you save every month? (₹)",
    min_value=0,
    value=3000,
    step=500
)

st.divider()

if st.button("Calculate My Savings Goal", use_container_width=True):

    if not goal_name.strip():
        st.warning("Please enter your savings goal.")

    elif goal_amount <= current_savings:
        st.success("Congratulations! You have already achieved your goal.")

    elif monthly_saving <= 0:
        st.warning("Enter a monthly savings amount greater than zero.")

    else:

        remaining = goal_amount - current_savings

        months = math.ceil(
            remaining / monthly_saving
        )

        years = months // 12
        remaining_months = months % 12

        st.success("Your savings plan is ready!")

        st.subheader("📊 Savings Goal Summary")

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Target Amount",
                f"₹{goal_amount:,.0f}"
            )

        with col2:
            st.metric(
                "Remaining Amount",
                f"₹{remaining:,.0f}"
            )

        st.metric(
            "Time Required",
            f"{months} Months"
        )

        st.write(
            f"**Goal:** {goal_name}"
        )

        st.write(
            f"**Monthly Savings:** ₹{monthly_saving:,.0f}"
        )

        st.write(
            f"**Current Savings:** ₹{current_savings:,.0f}"
        )

        if years > 0:
            st.info(
                f"You can achieve your goal in "
                f"{years} years and {remaining_months} months."
            )
        else:
            st.info(
                f"You can achieve your goal in {months} months."
            )

        progress = min(
            current_savings / goal_amount,
            1.0
        )

        st.subheader("🎯 Current Goal Progress")

        st.progress(progress)

        st.write(
            f"{progress * 100:.1f}% completed"
        )

        st.caption(
            "Calculation assumes fixed monthly savings "
            "and does not include interest or investment returns."
        )
