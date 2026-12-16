"""Owner accounts, opaque sessions, approval commands and Google state."""
from alembic import op
from app.models.workspace import tables

revision = "81ad708cf100"
down_revision = "437f4a77da22"
branch_labels = depends_on = None


def upgrade():
    for table in tables:
        table.create(op.get_bind())


def downgrade():
    for table in reversed(tables):
        table.drop(op.get_bind())
