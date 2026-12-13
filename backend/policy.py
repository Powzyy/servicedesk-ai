import re
import psycopg

from psycopg.rows import dict_row

DB_DSN = "dbname=servicedesk_ai"

SOFTWARE_PATTERN = re.compile(
    r"\b(install|installing|installation|"
    r"reinstall|download|downloading|sideload)\b"
    r"|\b(get|request|need|obtain)\b.{0,80}"
    r"\b(software|applications?|apps?|"
    r"acrobat|visio|photoshop)\b"
    r"|\b(company portal|software request)\b",
    re.IGNORECASE | re.DOTALL
)


def requires_software_policy(message):
    return bool(SOFTWARE_PATTERN.search(message))


async def get_software_policy():

    async with await psycopg.AsyncConnection.connect(
        DB_DSN,
        row_factory=dict_row
    ) as conn:

        cursor = await conn.execute(
            """
            SELECT id, title, content
            FROM knowledge_documents
            WHERE id = %s
            """,
            ("KB-005",)
        )

        document = await cursor.fetchone()

    if not document:
        return []

    return [{
        **document,
        "score": None,
        "match_type": "policy"
    }]


def software_policy_answer(documents):

    if not documents:
        return (
            "I cannot verify our approved software "
            "installation procedure right now. "
            "Please contact the IT service desk before "
            "downloading or installing any software."
        )

    content = documents[0]["content"]

    # Remove the Markdown article heading.
    body = "\n".join(content.splitlines()[1:]).strip()

    return (
        "For a company-managed device, please follow "
        "our approved software installation process "
        "rather than downloading an installer from "
        "the internet.\n\n"
        + body
        + "\n\n**Source: KB-005**"
    )
