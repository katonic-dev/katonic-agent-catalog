"""Seed of the pages part of security assurance: the clauses of the security policy SEPC-1 to SEPC-10 and the playbook
pages SEPY-1 to SEPY-5.

A clause of the security policy says what the rule is: how fast a suspicious mail is reported, how data is labelled,
how long an exception runs, how fast a weakness is fixed. A playbook page tells a member of staff what to do when
something happens: a suspicious mail, a device that may be infected, a file sent to the wrong person, a sign-in prompt
nobody started. The security pages are the two together, and they are what Security Policy and Playbook Q&A answers
from.

Kept on purpose and never corrected: SEPC-1 says a suspicious mail is reported within 1 hour, and SEPY-1 says within 4
hours. No page says anything of a password manager or of a hardware key.
"""

from __future__ import annotations

from datetime import date

# clause, title, text
CLAUSES = [
    ("SEPC-1", "Reporting a suspicious mail",
     "A member of staff who receives a suspicious mail reports it with the Report button of the mail client within 1 "
     "hour of noticing it, and opens none of its links or attachments. The security operations team answers every "
     "report."),
    ("SEPC-2", "Reporting a suspected security incident",
     "Anyone who suspects a security incident calls the security operations desk on extension 4700 at once, at any "
     "hour. The person who found it does not investigate it, and does not tell anyone outside the company."),
    ("SEPC-3", "Labelling data",
     "Company data carries one of four labels: public, internal, confidential or restricted. The person who creates a "
     "file sets its label. A file that holds customer data or employee data is labelled at least confidential."),
    ("SEPC-4", "Sending data outside the company",
     "A confidential file goes to an outside party only for an accepted business reason. A restricted file leaves the "
     "company only with the data protection analyst's written approval. No confidential or restricted file is sent to "
     "personal mail or to personal cloud storage."),
    ("SEPC-5", "Exceptions to a security standard",
     "An exception to a security standard names a compensating control and runs for at most 90 days. The vulnerability "
     "management lead approves an exception. For a critical system, the head of information security approves it as "
     "well. An exception that has ended is asked for again or the standard is met."),
    ("SEPC-6", "Fixing vulnerabilities",
     "A critical vulnerability on a system reachable from the internet is fixed within 7 days of being found. A high "
     "vulnerability is fixed within 30 days. The owner of the system is responsible for the fix."),
    ("SEPC-7", "Security awareness course",
     "Every member of staff completes the security awareness course within 30 days of joining the company, and once "
     "in each year after that. A manager sees who in the team has not completed it."),
    ("SEPC-8", "Administrator accounts",
     "An administrator works with a separate administrator account that signs in with a second sign-in method. Mail is "
     "not read and the web is not browsed with an administrator account. Administrator rights are reviewed every 90 "
     "days."),
    ("SEPC-9", "Suppliers that handle company data",
     "A supplier that handles company data sends its security evidence once a year: an independent assurance report, "
     "a security certificate and the summary of a penetration test. The security assurance lead reviews the evidence "
     "before the contract is renewed."),
    ("SEPC-10", "Removable drives",
     "Company data is copied to a removable drive only when the drive was issued by the company and is encrypted. A "
     "drive that is found is handed to the security operations desk and is not plugged in."),
]

# playbook page, title, text
PLAYBOOKS = [
    ("SEPY-1", "What to do with a suspicious mail",
     "Open none of its links and none of its attachments, and do not reply to it. Press the Report button of the mail "
     "client within 4 hours. If you already clicked a link or typed your password, call the security operations desk "
     "on extension 4700 at once and change your password on the sign-in page."),
    ("SEPY-2", "What to do if you think a device is infected",
     "Leave the device switched on. Disconnect it from the network: pull the network cable or switch off the wireless. "
     "Call the security operations desk on extension 4700. Do not restart the device and do not run a clean-up tool, "
     "because both destroy what the analysts need to see."),
    ("SEPY-3", "What to do if you sent a file to the wrong person",
     "Tell your line manager and write to the data protection analyst the same day, with the name of the file, who "
     "received it and when. Ask the person who received it to delete it and to confirm that in writing. Do not try to "
     "put it right without telling anyone."),
    ("SEPY-4", "How to ask for an exception to a security standard",
     "Open the service portal and choose Security exception. Name the system, the standard it cannot meet and why, "
     "the compensating control, and the day the exception should end, which is at most 90 days away. The vulnerability "
     "management lead approves it, and for a critical system the head of information security approves it as well. "
     "You are told when it is decided."),
    ("SEPY-5", "What to do when a sign-in prompt arrives that you did not start",
     "Deny the prompt. Never approve a prompt you did not start, however many arrive. Call the security operations "
     "desk on extension 4700 and change your password on the sign-in page."),
]


def build(today: date) -> dict:
    return {
        "sa_policy_clauses": {i: {"id": i, "kind": "policy clause", "title": t, "text": w} for i, t, w in CLAUSES},
        "sa_playbook_pages": {i: {"id": i, "kind": "playbook page", "title": t, "text": w} for i, t, w in PLAYBOOKS},
    }


def counts(d: dict) -> dict:
    return {"policy clauses": len(d.get("sa_policy_clauses", {})),
            "playbook pages": len(d.get("sa_playbook_pages", {}))}
