import streamlit as st
import pandas as pd
import sqlite3
import os
import smtplib
from email.message import EmailMessage
from openai import OpenAI
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from datetime import datetime


st.set_page_config(
    page_title="Work360 Readiness Model",
    page_icon="📊",
    layout="wide"
)


questions = {
    "Technology Readiness": [
        "Our systems are well integrated.",
        "Our data is accurate, accessible, and reliable.",
        "Our infrastructure can scale with digital or AI solutions.",
        "We understand our current technology limitations.",
        "We have the technical support needed to adopt new tools."
    ],
    "Process & Operations": [
        "Our workflows are clearly documented.",
        "We understand where our operational bottlenecks are.",
        "Our processes are suitable for automation.",
        "Teams understand their responsibilities clearly.",
        "We regularly review and improve how work is done."
    ],
    "People & Adoption": [
        "Staff are open to adopting new digital tools.",
        "Leadership actively supports transformation.",
        "Employees have the skills needed for digital change.",
        "Training is available when new systems are introduced.",
        "There is trust between leadership and staff during change."
    ],
    "Governance & Ethics": [
        "We have clear data governance policies.",
        "We understand GDPR and compliance requirements.",
        "We assess risks before adopting new technology.",
        "We have ethical guidelines for AI or automation.",
        "Accountability is clear when digital systems make or support decisions."
    ]
}


recommendations = {
    "Technology Readiness": [
        "Review system integration and data quality.",
        "Assess cloud, infrastructure, and security maturity.",
        "Create a technical roadmap for AI/digital adoption."
    ],
    "Process & Operations": [
        "Map key workflows and identify bottlenecks.",
        "Redesign weak processes before automation.",
        "Define ownership and performance indicators."
    ],
    "People & Adoption": [
        "Run a staff readiness and skills assessment.",
        "Create a change communication plan.",
        "Introduce structured training and adoption support."
    ],
    "Governance & Ethics": [
        "Create or update data governance policies.",
        "Define AI ethics and compliance standards.",
        "Assign accountability for technology-supported decisions."
    ]
}


DB_NAME = "work360_assessments.db"


def get_secret(name):
    try:
        return st.secrets.get(name, None)
    except Exception:
        return None


def get_api_key():
    return get_secret("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")


def get_maturity(score):
    if score <= 40:
        return "Level 1: Reactive", "High risk. The organisation lacks readiness structure."
    elif score <= 60:
        return "Level 2: Aware", "Some awareness exists, but readiness gaps remain."
    elif score <= 75:
        return "Level 3: Structured", "Basic readiness structures exist but are not fully aligned."
    elif score <= 90:
        return "Level 4: Integrated", "Strong readiness across most areas."
    else:
        return "Level 5: Optimised", "The organisation is highly ready for AI/digital transformation."


def get_alignment_insight(weakest_pillar):
    insights = {
        "People & Adoption": "High risk of adoption failure. The organisation may have tools, but people may not fully use or trust them.",
        "Technology Readiness": "Technology capability is the main constraint. Systems, data, or infrastructure may block transformation.",
        "Process & Operations": "Operational readiness is weak. AI or automation may fail if workflows are unclear.",
        "Governance & Ethics": "Governance risk is high. Compliance, ethics, or accountability must be strengthened before transformation."
    }
    return insights.get(weakest_pillar, "Further assessment is required.")


def generate_ai_recommendations(
    organisation,
    overall_score,
    maturity,
    strongest_pillar,
    weakest_pillar,
    pillar_scores
):
    api_key = get_api_key()

    if not api_key:
        return None

    client = OpenAI(api_key=api_key)

    prompt = f"""
You are a senior AI and digital transformation consultant.

Create a concise consulting recommendation for this organisation using the Work360 Readiness Model.

Organisation: {organisation}
Overall Score: {overall_score}%
Maturity Level: {maturity}
Strongest Pillar: {strongest_pillar}
Weakest Pillar: {weakest_pillar}
Pillar Scores: {pillar_scores}

Return:
1. Executive summary
2. Main readiness risk
3. Why this matters
4. Three recommended next actions
5. Suggested consulting conversation angle

Keep it professional, practical, and client-ready.
"""

    try:
        response = client.responses.create(
            model="gpt-4o-mini",
            input=prompt
        )
        return response.output_text
    except Exception as e:
        return f"AI recommendation could not be generated: {e}"


def generate_next_meeting_script(
    organisation,
    overall_score,
    maturity,
    strongest_pillar,
    weakest_pillar,
    pillar_scores
):
    api_key = get_api_key()

    if not api_key:
        return None

    client = OpenAI(api_key=api_key)

    prompt = f"""
You are a senior Work360 consultant.

Create a follow-up meeting script after a client completed the Work360 Readiness Diagnostic.

Organisation: {organisation}
Overall Readiness Score: {overall_score}%
Maturity Level: {maturity}
Strongest Pillar: {strongest_pillar}
Weakest Pillar: {weakest_pillar}
Pillar Scores: {pillar_scores}

Return:
1. Opening statement
2. Three discovery questions
3. How to explain their weakest area
4. How to position Work360's value
5. Recommended paid offer between £500 and £5,000
6. Closing statement

Make it natural, professional, and suitable for a 30-minute sales/consulting meeting.
"""

    try:
        response = client.responses.create(
            model="gpt-4o-mini",
            input=prompt
        )
        return response.output_text
    except Exception as e:
        return f"Meeting script could not be generated: {e}"


def create_pdf_report(
    name,
    organisation,
    email,
    role,
    overall_score,
    maturity,
    meaning,
    pillar_scores,
    strongest,
    weakest,
    ai_recommendation=None
):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("Work360 Readiness Model Report", styles["Title"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph(f"<b>Name:</b> {name}", styles["Normal"]))
    story.append(Paragraph(f"<b>Organisation:</b> {organisation}", styles["Normal"]))
    story.append(Paragraph(f"<b>Email:</b> {email}", styles["Normal"]))
    story.append(Paragraph(f"<b>Role:</b> {role}", styles["Normal"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph(f"<b>Overall Readiness Score:</b> {overall_score}%", styles["Heading2"]))
    story.append(Paragraph(f"<b>Maturity Level:</b> {maturity}", styles["Normal"]))
    story.append(Paragraph(meaning, styles["Normal"]))
    story.append(Spacer(1, 12))

    table_data = [["Pillar", "Score (%)"]]
    for pillar, score in pillar_scores.items():
        table_data.append([pillar, f"{score}%"])

    table = Table(table_data)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))

    story.append(table)
    story.append(Spacer(1, 12))

    story.append(Paragraph(f"<b>Strongest Area:</b> {strongest}", styles["Normal"]))
    story.append(Paragraph(f"<b>Main Risk Area:</b> {weakest}", styles["Normal"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Alignment Insight", styles["Heading2"]))
    story.append(Paragraph(get_alignment_insight(weakest), styles["Normal"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Recommended Next Actions", styles["Heading2"]))
    for action in recommendations[weakest]:
        story.append(Paragraph(f"- {action}", styles["Normal"]))

    if ai_recommendation:
        story.append(Spacer(1, 12))
        story.append(Paragraph("AI-Generated Consulting Insight", styles["Heading2"]))
        for line in ai_recommendation.split("\n"):
            if line.strip():
                story.append(Paragraph(line.strip(), styles["Normal"]))
                story.append(Spacer(1, 4))

    doc.build(story)
    pdf = buffer.getvalue()
    buffer.close()
    return pdf


def send_email_report(to_email, client_name, organisation, pdf_file):
    smtp_email = get_secret("SMTP_EMAIL") or os.getenv("SMTP_EMAIL")
    smtp_password = get_secret("SMTP_PASSWORD") or os.getenv("SMTP_PASSWORD")

    if not smtp_email or not smtp_password:
        return False, "SMTP_EMAIL or SMTP_PASSWORD is missing."

    msg = EmailMessage()
    msg["Subject"] = "Your Work360 Readiness Report"
    msg["From"] = smtp_email
    msg["To"] = to_email

    msg.set_content(f"""
Hello {client_name},

Thank you for completing the Work360 Readiness Diagnostic.

Attached is your personalised Work360 Readiness Report for {organisation}.

The report highlights:
- Your overall readiness score
- Your strongest readiness area
- Your main risk area
- Recommended next actions

Kind regards,

Work360 Team
""")

    msg.add_attachment(
        pdf_file,
        maintype="application",
        subtype="pdf",
        filename="work360_readiness_report.pdf"
    )

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(smtp_email, smtp_password)
            smtp.send_message(msg)

        return True, "Report sent successfully."
    except Exception as e:
        return False, str(e)


def send_internal_lead_notification(
    name,
    organisation,
    email,
    role,
    overall_score,
    maturity,
    weakest_pillar
):
    smtp_email = get_secret("SMTP_EMAIL") or os.getenv("SMTP_EMAIL")
    smtp_password = get_secret("SMTP_PASSWORD") or os.getenv("SMTP_PASSWORD")
    work360_email = get_secret("WORK360_EMAIL") or os.getenv("WORK360_EMAIL")

    if not smtp_email or not smtp_password or not work360_email:
        return False

    msg = EmailMessage()
    msg["Subject"] = f"New Work360 Readiness Lead: {organisation}"
    msg["From"] = smtp_email
    msg["To"] = work360_email

    msg.set_content(f"""
New Work360 Readiness Diagnostic completed.

Name: {name}
Organisation: {organisation}
Email: {email}
Role: {role}

Overall Score: {overall_score}%
Maturity Level: {maturity}
Main Risk Area: {weakest_pillar}

Suggested follow-up:
Offer a readiness review conversation and discuss a paid diagnostic or transformation roadmap.
""")

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(smtp_email, smtp_password)
            smtp.send_message(msg)

        return True
    except Exception:
        return False


def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            name TEXT,
            organisation TEXT,
            email TEXT,
            role TEXT,
            overall_score REAL,
            maturity_level TEXT,
            strongest_pillar TEXT,
            weakest_pillar TEXT,
            technology_score REAL,
            process_score REAL,
            people_score REAL,
            governance_score REAL
        )
    """)

    conn.commit()
    conn.close()


def save_assessment(
    name,
    organisation,
    email,
    role,
    overall_score,
    maturity_level,
    strongest_pillar,
    weakest_pillar,
    pillar_scores
):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO assessments (
            created_at,
            name,
            organisation,
            email,
            role,
            overall_score,
            maturity_level,
            strongest_pillar,
            weakest_pillar,
            technology_score,
            process_score,
            people_score,
            governance_score
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        name,
        organisation,
        email,
        role,
        overall_score,
        maturity_level,
        strongest_pillar,
        weakest_pillar,
        pillar_scores.get("Technology Readiness", 0),
        pillar_scores.get("Process & Operations", 0),
        pillar_scores.get("People & Adoption", 0),
        pillar_scores.get("Governance & Ethics", 0)
    ))

    conn.commit()
    conn.close()


def load_assessments():
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query("SELECT * FROM assessments ORDER BY id DESC", conn)
    conn.close()
    return df


init_db()


page = st.sidebar.radio(
    "Navigation",
    ["Readiness Diagnostic", "Admin Dashboard"]
)


if page == "Readiness Diagnostic":

    st.title("Work360 Readiness Model")
    st.subheader("AI & Digital Transformation Readiness Diagnostic")

    st.write("""
Assess organisational readiness across four critical layers:
Technology, Process, People, and Governance.
""")

    st.sidebar.header("Organisation Details")
    name = st.sidebar.text_input("Your Name")
    organisation = st.sidebar.text_input("Organisation")
    email = st.sidebar.text_input("Email")
    role = st.sidebar.text_input("Role")

    responses = {}

    st.markdown("## Diagnostic Questions")
    st.write("Rate each statement from **1 = Not Ready** to **5 = Fully Ready**.")

    for pillar, qs in questions.items():
        st.markdown(f"### {pillar}")
        responses[pillar] = []

        for q in qs:
            score = st.slider(
                q,
                min_value=1,
                max_value=5,
                value=3,
                key=f"{pillar}_{q}"
            )
            responses[pillar].append(score)

    if st.button("Generate Readiness Report"):

        pillar_scores = {}

        for pillar, scores in responses.items():
            pillar_scores[pillar] = round((sum(scores) / 25) * 100, 2)

        overall_score = round(sum(pillar_scores.values()) / 4, 2)
        maturity, meaning = get_maturity(overall_score)

        weakest_pillar = min(pillar_scores, key=pillar_scores.get)
        strongest_pillar = max(pillar_scores, key=pillar_scores.get)

        ai_recommendation = generate_ai_recommendations(
            organisation=organisation or "Not provided",
            overall_score=overall_score,
            maturity=maturity,
            strongest_pillar=strongest_pillar,
            weakest_pillar=weakest_pillar,
            pillar_scores=pillar_scores
        )

        meeting_script = generate_next_meeting_script(
            organisation=organisation or "Not provided",
            overall_score=overall_score,
            maturity=maturity,
            strongest_pillar=strongest_pillar,
            weakest_pillar=weakest_pillar,
            pillar_scores=pillar_scores
        )

        save_assessment(
            name=name or "Not provided",
            organisation=organisation or "Not provided",
            email=email or "Not provided",
            role=role or "Not provided",
            overall_score=overall_score,
            maturity_level=maturity,
            strongest_pillar=strongest_pillar,
            weakest_pillar=weakest_pillar,
            pillar_scores=pillar_scores
        )

        st.success("Assessment saved successfully.")

        st.markdown("---")
        st.markdown("## Work360 Readiness Report")

        col1, col2, col3 = st.columns(3)

        col1.metric("Overall Readiness", f"{overall_score}%")
        col2.metric("Maturity Level", maturity)
        col3.metric("Main Risk Area", weakest_pillar)

        st.info(meaning)

        df = pd.DataFrame({
            "Pillar": list(pillar_scores.keys()),
            "Score (%)": list(pillar_scores.values())
        })

        st.markdown("### Pillar Scores")
        st.dataframe(df, use_container_width=True)
        st.bar_chart(df.set_index("Pillar"))

        st.markdown("### Alignment Insight")
        st.warning(get_alignment_insight(weakest_pillar))

        st.markdown("### Strength")
        st.success(f"Strongest area: **{strongest_pillar}**")

        st.markdown("### Recommended Next Actions")
        for action in recommendations[weakest_pillar]:
            st.write(f"- {action}")

        st.markdown("### AI-Generated Consulting Insight")
        if ai_recommendation:
            st.write(ai_recommendation)
        else:
            st.info("AI recommendations are not active yet. Add your OPENAI_API_KEY to enable this feature.")

        st.markdown("### AI-Powered Next Meeting Script")
        if meeting_script:
            st.write(meeting_script)
        else:
            st.info("Add OPENAI_API_KEY to generate the next meeting script.")

        pdf = create_pdf_report(
            name=name or "Not provided",
            organisation=organisation or "Not provided",
            email=email or "Not provided",
            role=role or "Not provided",
            overall_score=overall_score,
            maturity=maturity,
            meaning=meaning,
            pillar_scores=pillar_scores,
            strongest=strongest_pillar,
            weakest=weakest_pillar,
            ai_recommendation=ai_recommendation
        )

        st.download_button(
            label="Download PDF Report",
            data=pdf,
            file_name="work360_readiness_report.pdf",
            mime="application/pdf"
        )

        if email and "@" in email:
            sent, message = send_email_report(
                to_email=email,
                client_name=name or "there",
                organisation=organisation or "your organisation",
                pdf_file=pdf
            )

            if sent:
                st.success("PDF report sent to client email.")
            else:
                st.warning(f"Email not sent: {message}")

            internal_sent = send_internal_lead_notification(
                name=name or "Not provided",
                organisation=organisation or "Not provided",
                email=email or "Not provided",
                role=role or "Not provided",
                overall_score=overall_score,
                maturity=maturity,
                weakest_pillar=weakest_pillar
            )

            if internal_sent:
                st.success("Internal Work360 lead notification sent.")
        else:
            st.info("Client email not provided, so report was not emailed.")


elif page == "Admin Dashboard":

    st.title("Work360 Admin Dashboard")
    st.subheader("Assessment Leads & Readiness Insights")

    df = load_assessments()

    if df.empty:
        st.info("No assessments submitted yet.")

    else:
        col1, col2, col3 = st.columns(3)

        col1.metric("Total Assessments", len(df))
        col2.metric("Average Readiness", f"{round(df['overall_score'].mean(), 2)}%")
        col3.metric("Most Common Risk Area", df["weakest_pillar"].mode()[0])

        st.markdown("### Recent Assessments")
        st.dataframe(df, use_container_width=True)

        st.markdown("### Readiness Score by Organisation")
        chart_df = df[["organisation", "overall_score"]].copy()
        st.bar_chart(chart_df.set_index("organisation"))

        st.markdown("### Export Leads")
        csv = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download All Assessments CSV",
            data=csv,
            file_name="work360_all_assessments.csv",
            mime="text/csv"
        )