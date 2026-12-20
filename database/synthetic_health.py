"""Optional test migration, outside the hosted Alembic path."""
SQL = """
-- Optional disposable test extension after 003_preference. Never run on a hosted database.
CREATE POLICY own_memory ON medinsight.health_profiles TO medinsight_runtime
 USING (user_id = nullif(current_setting('medinsight.owner',true),'')::uuid)
 WITH CHECK (user_id = nullif(current_setting('medinsight.owner',true),'')::uuid);
GRANT SELECT, DELETE, INSERT(user_id,age_group,allergies,conditions,medications,preference),
 UPDATE(age_group,allergies,conditions,medications,preference,updated_at)
 ON medinsight.health_profiles TO medinsight_runtime;
ALTER TABLE medinsight.consents ALTER COLUMN recorded_at SET DEFAULT clock_timestamp();
"""
