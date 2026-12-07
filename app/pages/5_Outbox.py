
import os
import smtplib
import sqlite3
from email.message import EmailMessage
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from common import setup_page, render_sidebar, database_connection
from pharmapilot_agent import config


load_dotenv(Path(config.ROOT) / ".env")

setup_page("Outbox", "📧")
user = render_sidebar()

st.title("📧 Email Outbox")
st.write("Review and deliver email notifications queued by approved actions.")

ALLOWED_DOMAIN = "@pharmapilot.local"


def load_outbox(conn):
    rows = conn.execute(
        """
        SELECT id, action_id, to_addr, subject, body, status, created_at
        FROM outbox
        ORDER BY id DESC
        LIMIT 100
        """
    ).fetchall()
    return [dict(row) for row in rows]


def valid_recipient(address):
    address = (address or "").strip().lower()
    return (
        address.endswith(ALLOWED_DOMAIN)
        and address.count("@") == 1
        and " " not in address
    )


def smtp_settings():
    host = os.getenv("SMTP_HOST", "").strip()
    port = os.getenv("SMTP_PORT", "587").strip()
    username = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    sender = os.getenv("SMTP_FROM", "").strip()

    # No SMTP host means the app is running in demo mode.
    if not host:
        return None

    if not sender or not port:
        raise ValueError("SMTP_HOST is set, but SMTP_FROM or SMTP_PORT is missing.")

    try:
        port = int(port)
    except ValueError as exc:
        raise ValueError("SMTP_PORT must be a valid number.") from exc

    if not 1 <= port <= 65535:
        raise ValueError("SMTP_PORT must be between 1 and 65535.")

    return {
        "host": host,
        "port": port,
        "username": username,
        "password": password,
        "sender": sender,
    }


def send_email(message, settings):
    email = EmailMessage()
    email["From"] = settings["sender"]
    email["To"] = message["to_addr"]
    email["Subject"] = message["subject"]
    email.set_content(message["body"])

    with smtplib.SMTP(
        settings["host"], settings["port"], timeout=20
    ) as server:
        server.starttls()

        if settings["username"]:
            server.login(settings["username"], settings["password"])

        server.send_message(email)


def mark_as_sent(conn, message_id):
    with conn:
        cursor = conn.execute(
            """
            UPDATE outbox
            SET status = 'sent'
            WHERE id = ? AND status = 'queued'
            """,
            (message_id,),
        )
    return cursor.rowcount == 1


try:
    with database_connection() as conn:
        messages = load_outbox(conn)

        if not messages:
            st.info("The email outbox is currently empty.")
        else:
            st.metric("Messages in Outbox", len(messages))

            for message in messages:
                message_id = message["id"]
                status = message["status"]
                demo_ids = st.session_state.get("demo_sent_ids", set())

                display_status = (
                    "sent (demo)"
                    if status == "sent" and message_id in demo_ids
                    else status
                )

                with st.expander(
                    f"Email #{message_id} — {display_status}",
                    expanded=False,
                ):
                    st.write(f"**To:** {message['to_addr']}")
                    st.write(f"**Subject:** {message['subject']}")
                    st.write(f"**Status:** {display_status}")
                    st.write(f"**Created:** {message['created_at']}")

                    st.text_area(
                        "Email body",
                        value=message["body"],
                        height=180,
                        disabled=True,
                        key=f"body_{message_id}",
                    )

                    if status == "queued":
                        st.warning("This message is queued and has not been sent.")

                        if st.button(
                            "Send / Demo Send",
                            key=f"send_{message_id}",
                            type="primary",
                        ):
                            try:
                                if not valid_recipient(message["to_addr"]):
                                    st.error(
                                        "Blocked: only @pharmapilot.local "
                                        "recipients are allowed."
                                    )
                                    continue

                                settings = smtp_settings()

                                if settings is None:
                                    # Demo mode: no external email is sent.
                                    if mark_as_sent(conn, message_id):
                                        demo_ids = set(
                                            st.session_state.get(
                                                "demo_sent_ids", set()
                                            )
                                        )
                                        demo_ids.add(message_id)
                                        st.session_state["demo_sent_ids"] = demo_ids

                                        st.success(
                                            "Demo only: message marked as sent. "
                                            "No email was delivered."
                                        )
                                    else:
                                        st.warning(
                                            "This message was already handled."
                                        )
                                else:
                                    send_email(message, settings)

                                    if mark_as_sent(conn, message_id):
                                        st.success("Email sent successfully.")
                                    else:
                                        st.warning(
                                            "Email was sent, but its status "
                                            "was already changed."
                                        )

                                st.rerun()

                            except Exception as exc:
                                st.error(f"Email delivery failed: {exc}")

                    elif status == "failed":
                        st.error("This message has a failed delivery status.")

                    elif status == "sent":
                        st.success("This message is marked as sent.")

except (sqlite3.Error, Exception) as exc:
    st.error(f"Could not load email outbox: {exc}")


st.divider()
st.subheader("Email Delivery Configuration")

if os.getenv("SMTP_HOST", "").strip():
    st.success("SMTP host is configured. Real email delivery will be attempted.")
else:
    st.info(
        "Demo mode: without SMTP_HOST, messages can be marked as sent "
        "for demonstration only. No external email is delivered."
    )

st.caption(
    f"Outbox accessed by {user['username']} ({user['role']})."
)
