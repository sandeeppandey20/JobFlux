"""initial schema

Revision ID: 0001_initial
Revises: 
Create Date: 2026-08-18 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # ### commands auto generated ###
    op.create_table('jobs',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('external_id', sa.String(length=255), nullable=False),
        sa.Column('source', sa.String(length=100), nullable=False),
        sa.Column('title', sa.String(length=500), nullable=False),
        sa.Column('company', sa.String(length=255), nullable=False),
        sa.Column('location', sa.String(length=255), nullable=False, server_default='Remote'),
        sa.Column('description', sa.Text(), nullable=False, server_default=''),
        sa.Column('job_url', sa.Text(), nullable=False),
        sa.Column('published_at', sa.DateTime(), nullable=True),
        sa.Column('scraped_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('salary_min', sa.Float(), nullable=True),
        sa.Column('salary_max', sa.Float(), nullable=True),
        sa.Column('salary_currency', sa.String(length=50), nullable=True),
        sa.Column('salary_period', sa.String(length=50), nullable=True),
        sa.Column('job_type', sa.String(length=100), nullable=True),
        sa.Column('industry', sa.String(length=200), nullable=True),
    )
    op.create_index('idx_jobs_source', 'jobs', ['source'])
    op.create_index('idx_jobs_title', 'jobs', ['title'])
    op.create_index('idx_jobs_company', 'jobs', ['company'])
    op.create_index('idx_jobs_created_at', 'jobs', ['created_at'])
    op.create_unique_constraint('uq_source_external_id', 'jobs', ['source', 'external_id'])

    op.create_table('ingestion_runs',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('source', sa.String(length=100), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=False),
        sa.Column('finished_at', sa.DateTime(), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('jobs_found', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('jobs_inserted', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('jobs_updated', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('jobs_skipped', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('error_message', sa.Text(), nullable=True),
    )
    op.create_index('idx_ingestion_runs_source', 'ingestion_runs', ['source'])
    op.create_index('idx_ingestion_runs_started_at', 'ingestion_runs', ['started_at'])

    op.create_table('source_health',
        sa.Column('source', sa.String(length=100), primary_key=True),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='HEALTHY'),
        sa.Column('last_success', sa.DateTime(), nullable=True),
        sa.Column('last_failure', sa.DateTime(), nullable=True),
        sa.Column('consecutive_failures', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('last_error', sa.Text(), nullable=True),
        sa.Column('jobs_in_last_run', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
    )
    # ### end Alembic commands ###


def downgrade():
    # ### commands auto generated ###
    op.drop_table('source_health')
    op.drop_index('idx_ingestion_runs_started_at', table_name='ingestion_runs')
    op.drop_index('idx_ingestion_runs_source', table_name='ingestion_runs')
    op.drop_table('ingestion_runs')
    op.drop_constraint('uq_source_external_id', 'jobs', type_='unique')
    op.drop_index('idx_jobs_created_at', table_name='jobs')
    op.drop_index('idx_jobs_company', table_name='jobs')
    op.drop_index('idx_jobs_title', table_name='jobs')
    op.drop_index('idx_jobs_source', table_name='jobs')
    op.drop_table('jobs')
    # ### end Alembic commands ###
