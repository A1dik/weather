"""Initial tables

Revision ID: 235385e3489e
Revises:
Create Date: 2026-01-05 20:11:03.227162

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '235385e3489e'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'locations',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('city', sa.String(length=100), nullable=False),
        sa.Column('country', sa.String(length=100), nullable=False),
        sa.Column('latitude', sa.Float(), nullable=False),
        sa.Column('longitude', sa.Float(), nullable=False),
        sa.Column('timezone', sa.String(length=50), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id', name='pk_locations'),
        sa.UniqueConstraint('city', 'country', name='uq_city_country'),
    )
    op.create_index('ix_location_is_active', 'locations', ['is_active'])

    op.create_table(
        'weather_observations',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('location_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('temperature_c', sa.Float(), nullable=False),
        sa.Column('humidity_percent', sa.Float(), nullable=True),
        sa.Column('pressure_hpa', sa.Float(), nullable=True),
        sa.Column('wind_speed_mps', sa.Float(), nullable=True),
        sa.Column('source', sa.String(length=50), nullable=False),
        sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id', name='pk_weather_observations'),
        sa.ForeignKeyConstraint(['location_id'], ['locations.id'], name='fk_weather_observations_location_id_locations', ondelete='CASCADE'),
        sa.UniqueConstraint('location_id'),
    )
    op.create_index('ix_weather_location_id', 'weather_observations', ['location_id'])
    op.create_index('ix_weather_fetched_at', 'weather_observations', ['fetched_at'])

    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('ts', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('level', sa.String(length=10), nullable=False),
        sa.Column('action', sa.String(length=20), nullable=False),
        sa.Column('entity', sa.String(length=20), nullable=False),
        sa.Column('entity_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('meta', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.PrimaryKeyConstraint('id', name='pk_audit_logs'),
    )
    op.create_index('ix_audit_log_ts', 'audit_logs', ['ts'])
    op.create_index('ix_audit_log_action', 'audit_logs', ['action'])
    op.create_index('ix_audit_log_entity', 'audit_logs', ['entity'])
    op.create_index('ix_audit_log_level', 'audit_logs', ['level'])


def downgrade() -> None:
    op.drop_index('ix_audit_log_level', table_name='audit_logs')
    op.drop_index('ix_audit_log_entity', table_name='audit_logs')
    op.drop_index('ix_audit_log_action', table_name='audit_logs')
    op.drop_index('ix_audit_log_ts', table_name='audit_logs')
    op.drop_table('audit_logs')

    op.drop_index('ix_weather_fetched_at', table_name='weather_observations')
    op.drop_index('ix_weather_location_id', table_name='weather_observations')
    op.drop_table('weather_observations')

    op.drop_index('ix_location_is_active', table_name='locations')
    op.drop_table('locations')
