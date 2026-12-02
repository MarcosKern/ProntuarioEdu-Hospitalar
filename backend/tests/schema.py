"""Load selected tables and their constraints from the official MySQL DDL."""

import re
from pathlib import Path

from sqlalchemy import text

DDL_PATH = Path(__file__).resolve().parents[1] / "docs/database/prontuarioedu_mysql.sql"


def create_domain_tables(connection, *tables):
    source = DDL_PATH.read_text(encoding="utf-8")
    for table in tables:
        ddl = re.search(rf"CREATE TABLE `{re.escape(table)}` \(.*?;", source, re.S)
        assert ddl, f"Missing table in official DDL: {table}"
        connection.execute(text(ddl.group()))

    for pattern in (
        r"ALTER TABLE `([^`]+)`[^;]+;",
        r"CREATE UNIQUE INDEX [^;]+ ON `([^`]+)`[^;]+;",
    ):
        for match in re.finditer(pattern, source):
            if match[1] in tables:
                connection.execute(text(match.group()))
