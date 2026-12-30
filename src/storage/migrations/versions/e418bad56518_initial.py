"""initial

Revision ID: e418bad56518
Revises:
Create Date: 2026-12-26 21:45:11.655174

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "e418bad56518"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
