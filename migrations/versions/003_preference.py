"""Optional personal care preference. No runtime grant or activation."""
from alembic import op
import sqlalchemy as sa

revision = "003_preference"
down_revision = "002_accounts"


def upgrade():
    op.add_column("health_profiles", sa.Column("preference", sa.String(160)), schema="medinsight")


def downgrade():
    raise RuntimeError("Preserve existing records. Use a reviewed forward migration.")
