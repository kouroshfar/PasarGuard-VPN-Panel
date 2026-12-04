"""merge site limits branch with upstream v5.6.0 migrations

Revision ID: 7c4f2a9e1d05
Revises: 5a1e7c3d9b20, 1a2b3c4d5e6f
Create Date: 2026-12-04 00:00:00.000000

Site limits (5a1e7c3d9b20) branched off c8d2e4f6a1b3 and is already applied on
deployed databases, so it is merged here instead of being moved after the
upstream migrations (moving it would make Alembic skip them on those databases).
"""


# revision identifiers, used by Alembic.
revision = "7c4f2a9e1d05"
down_revision = ("5a1e7c3d9b20", "1a2b3c4d5e6f")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
