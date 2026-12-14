
import os
import smtplib
import sqlite3
from email.message import EmailMessage
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from common import (
    setup_page, render_sidebar, database_connection, page_header, stat_grid,
    chip, esc, empty_state, format_timestamp,
    approval_stepper, success_card, lock_card, user_badge,
)
from pharmapilot_agent import config


load_dotenv(Path(config.ROOT) / ".env")

setup_page("Outbox", "📧")
user = render_sidebar()

page_header(
    "Notifications",
    "Email <em>Outbox</em>",
    "Review and deliver email notifications queued by approved actions.",
)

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


LIVE = bool(os.getenv("SMTP_HOST", "").strip())

try:
    with database_connection() as conn:
        messages = load_outbox(conn)
        count = lambda s: sum(m["status"] == s for m in messages)
        stat_grid([
            ("Messages", len(messages), "Latest 100"),
            ("Queued", count("queued"), "Waiting to be sent"),
            ("Sent", count("sent"), "Delivered or demo-sent"),
            ("Delivery mode", "SMTP" if LIVE else "Demo", "Real email" if LIVE else "No email leaves the system"),
        ])

        if LIVE:
            st.success("SMTP is configured. Pressing Send delivers a real email (internal @pharmapilot.local recipients only).")
        else:
            st.info("Demo mode: no SMTP_HOST is set, so “Send” only marks a message as sent. No external email is delivered.")

        if not messages:
            empty_state("📭", "The outbox is empty", "Emails queued by approved actions will appear here.")
        else:
            demo_ids = st.session_state.get("demo_sent_ids", set())
            st.dataframe(
                [{
                    "ID": m["id"], "To": m["to_addr"], "Subject": m["subject"],
                    "Status": "sent (demo)" if m["status"] == "sent" and m["id"] in demo_ids else m["status"],
                    "Action": m["action_id"], "Created": format_timestamp(m["created_at"]),
                } for m in messages],
                use_container_width=True, hide_index=True,
            )

            st.html('<div class="pp-card-title" style="margin-top:18px;">✉️ &nbsp;Message details</div>')
            for message in messages:
                message_id = message["id"]
                status = message["status"]
                display_status = "sent (demo)" if status == "sent" and message_id in demo_ids else status

                with st.expander(f"#{message_id} · {message['subject']} · {display_status}", expanded=False):
                    if status == "sent":
                        st.html(approval_stepper(4))
                    elif status == "failed":
                        st.html(approval_stepper(3, failed_at=3))
                    else:
                        st.html(approval_stepper(3))  # email stage glows while queued
                    st.html(
                        f'{chip(display_status, "ok" if status == "sent" else None)} '
                        f'&nbsp;<span style="color:#8FB9D0;font-size:12px;">To {esc(message["to_addr"])} · '
                        f'{esc(format_timestamp(message["created_at"]))}</span>'
                    )
                    st.text_area("Email body", value=message["body"], height=180, disabled=True, key=f"body_{message_id}")

                    if status == "queued":
                        st.warning("This message is queued and has not been sent.")
                        if st.button("Send" if LIVE else "Demo send", key=f"send_{message_id}", type="primary"):
                            try:
                                if not valid_recipient(message["to_addr"]):
                                    st.html(lock_card("Blocked", "Only @pharmapilot.local recipients are allowed."))
                                    continue

                                settings = smtp_settings()

                                if settings is None:
                                    # Demo mode: no external email is sent.
                                    if mark_as_sent(conn, message_id):
                                        demo_ids = set(st.session_state.get("demo_sent_ids", set()))
                                        demo_ids.add(message_id)
                                        st.session_state["demo_sent_ids"] = demo_ids
                                        st.html(success_card("Marked as sent", None, "Demo only: no email was delivered."))
                                    else:
                                        st.warning("This message was already handled.")
                                else:
                                    send_email(message, settings)
                                    if mark_as_sent(conn, message_id):
                                        st.html(success_card("Email sent", None, "Delivered successfully."))
                                    else:
                                        st.warning("Email was sent, but its status was already changed.")

                                st.rerun()

                            except Exception as exc:
                                st.error(f"Email delivery failed: {exc}")

                    elif status == "failed":
                        st.error("This message has a failed delivery status.")
                    elif status == "sent":
                        st.success("This message is marked as sent.")

except (sqlite3.Error, Exception) as exc:
    st.error(f"Could not load email outbox: {exc}")

user_badge(user, "Outbox accessed by")
