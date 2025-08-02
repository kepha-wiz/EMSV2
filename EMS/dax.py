from app import app, db
from models import Agent  # or from app.models import Agent

with app.app_context():
    admin = Agent(username='admin', role='admin')
    admin.set_password('admin123')
    db.session.add(admin)
    db.session.commit()