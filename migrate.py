from sqlalchemy import text
from main import app, db

with app.app_context():
    db.session.execute(text("""
        ALTER TABLE task
        ADD COLUMN priority VARCHAR(10) NOT NULL DEFAULT 'Medium'
    """))
    db.session.commit()

print("Database updated successfully!")