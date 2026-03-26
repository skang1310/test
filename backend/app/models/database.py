import sqlalchemy
from databases import Database
from config.settings import settings

database = Database(settings.DATABASE_URL)
metadata = sqlalchemy.MetaData()

# Projects table
projects = sqlalchemy.Table(
    "projects",
    metadata,
    sqlalchemy.Column("id", sqlalchemy.Integer, primary_key=True, autoincrement=True),
    sqlalchemy.Column("title", sqlalchemy.String(200), nullable=False),
    sqlalchemy.Column("topic", sqlalchemy.String(500)),
    sqlalchemy.Column("source_url", sqlalchemy.String(1000)),
    sqlalchemy.Column("script", sqlalchemy.Text),
    sqlalchemy.Column("status", sqlalchemy.String(50), default="draft"),  # draft, generating, ready, uploading, published, failed
    sqlalchemy.Column("video_path", sqlalchemy.String(500)),
    sqlalchemy.Column("audio_path", sqlalchemy.String(500)),
    sqlalchemy.Column("thumbnail_path", sqlalchemy.String(500)),
    sqlalchemy.Column("youtube_video_id", sqlalchemy.String(100)),
    sqlalchemy.Column("youtube_title", sqlalchemy.String(200)),
    sqlalchemy.Column("youtube_description", sqlalchemy.Text),
    sqlalchemy.Column("youtube_tags", sqlalchemy.Text),  # JSON array
    sqlalchemy.Column("scheduled_at", sqlalchemy.DateTime),
    sqlalchemy.Column("published_at", sqlalchemy.DateTime),
    sqlalchemy.Column("created_at", sqlalchemy.DateTime, server_default=sqlalchemy.func.now()),
    sqlalchemy.Column("updated_at", sqlalchemy.DateTime, server_default=sqlalchemy.func.now()),
)

# Schedules table
schedules = sqlalchemy.Table(
    "schedules",
    metadata,
    sqlalchemy.Column("id", sqlalchemy.Integer, primary_key=True, autoincrement=True),
    sqlalchemy.Column("project_id", sqlalchemy.Integer, sqlalchemy.ForeignKey("projects.id")),
    sqlalchemy.Column("cron_expression", sqlalchemy.String(100)),
    sqlalchemy.Column("is_active", sqlalchemy.Boolean, default=True),
    sqlalchemy.Column("last_run", sqlalchemy.DateTime),
    sqlalchemy.Column("next_run", sqlalchemy.DateTime),
    sqlalchemy.Column("created_at", sqlalchemy.DateTime, server_default=sqlalchemy.func.now()),
)

# Initialize database engine for table creation
engine = sqlalchemy.create_engine(
    settings.DATABASE_URL.replace("+aiosqlite", ""),
    connect_args={"check_same_thread": False},
)


def create_tables():
    metadata.create_all(engine)
