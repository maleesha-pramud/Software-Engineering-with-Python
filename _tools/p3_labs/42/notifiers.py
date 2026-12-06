"""Ways to tell a member about a loan. Each one has the same method: loan_confirmed()."""
import smtplib
from email.message import EmailMessage


class EmailNotifier:
    """Sends a real email through a mail server."""

    def __init__(self, host, port=25):
        self.host, self.port = host, port

    def loan_confirmed(self, member, book_id, loan_id):
        message = EmailMessage()
        message["From"] = "loans@pagebound.example"
        message["To"] = f"{member}@pagebound.example"
        message["Subject"] = f"You borrowed book {book_id}"
        message.set_content("Enjoy your book! Please return it within 14 days.")
        with smtplib.SMTP(self.host, self.port, timeout=5) as mail_server:
            mail_server.send_message(message)


class LogNotifier:
    """For development: writes a line to a file instead of sending an email."""

    def __init__(self, path="sent_emails.log"):
        self.path = path

    def loan_confirmed(self, member, book_id, loan_id):
        with open(self.path, "a") as log:
            log.write(f"loan {loan_id}: confirmation sent to {member}\n")
