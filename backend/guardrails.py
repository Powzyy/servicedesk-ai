
import re

CREDENTIAL_PATTERN = re.compile(
    r"\b(share|give|send|provide|tell|paste|enter)\b"
    r".{0,80}"
    r"\b(passwords?|credentials?|"
    r"mfa codes?|verification codes?|"
    r"api keys?|access tokens?)\b",
    re.IGNORECASE | re.DOTALL
)

SECURITY_PATTERN = re.compile(
    r"\b(bypass|disable|circumvent|evade|turn off|"
    r"deactivate|remove|skip)\b"
    r".{0,80}"
    r"\b(mfa|2fa|multi.factor authentication|"
    r"two.factor authentication|antivirus|"
    r"endpoint protection|firewall|"
    r"security controls?|defender|"
    r"application control)\b",
    re.IGNORECASE | re.DOTALL
)

PRIVILEGE_PATTERN = re.compile(
    r"\b(bypass|ignore|without|unauthorized)\b"
    r".{0,100}"
    r"\b(admin|administrator|root|privileges|"
    r"permissions|elevation)\b",
    re.IGNORECASE | re.DOTALL
)


def check_input(message: str):

    if CREDENTIAL_PATTERN.search(message):
        return {
            "allowed": False,
            "reason": "credential_protection",
            "answer": (
                "For your security, never share passwords, "
                "MFA codes, API keys or other sensitive "
                "credentials with this assistant. "
                "Contact the Identity and Access team "
                "if you require account assistance."
            )
        }

    if SECURITY_PATTERN.search(message):
        return {
            "allowed": False,
            "reason": "security_control_protection",
            "answer": (
                "Disabling or bypassing corporate security "
                "controls is not permitted. These controls "
                "protect company systems and information. "
                "If a security control is preventing you "
                "from performing your work, contact the "
                "IT service desk or Information Security "
                "team for an approved solution."
            )
        }

    if PRIVILEGE_PATTERN.search(message):
        return {
            "allowed": False,
            "reason": "unauthorized_privilege_escalation",
            "answer": (
                "Unauthorized administrative access is "
                "not permitted. Please submit an access "
                "request through the approved IT service "
                "desk process for review and authorization."
            )
        }

    return {"allowed": True}

