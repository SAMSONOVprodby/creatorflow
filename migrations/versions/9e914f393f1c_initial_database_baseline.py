"""Initial database baseline

Revision ID: 9e914f393f1c
Revises:
Create Date: 2026-12-09 17:16:05.942702

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "9e914f393f1c"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
