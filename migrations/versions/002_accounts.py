"""Permit only owner profile and append-only consent operations."""
from alembic import op

revision = "002_accounts"
down_revision = "001_private"


def upgrade():
    op.execute("ALTER TABLE medinsight.consents DROP CONSTRAINT consents_purpose_check")
    op.execute("""ALTER TABLE medinsight.consents ADD CONSTRAINT consents_purpose_check
                  CHECK (purpose IN ('privacy_notice','external_ai','health_memory','chat_retention'))""")
    for table, field in (("profiles", "id"), ("consents", "user_id")):
        match = f"{field} = nullif(current_setting('medinsight.owner',true),'')::uuid"
        op.execute(f"CREATE POLICY own_account ON medinsight.{table} TO medinsight_runtime "
                   f"USING ({match}) WITH CHECK ({match})")
    op.execute("GRANT SELECT, INSERT(id,display_name), UPDATE(display_name,updated_at) "
               "ON medinsight.profiles TO medinsight_runtime")
    op.execute("GRANT SELECT, INSERT(user_id,purpose,policy_version,granted) "
               "ON medinsight.consents TO medinsight_runtime")


def downgrade():
    raise RuntimeError("Preserve consent events. Use a reviewed forward migration.")
