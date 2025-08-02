from app import app, db
from models import Agent

with app.app_context():
    if not Agent.query.filter_by(username='admin').first():
        admin = Agent(username='admin', role='admin')
        admin.set_password('admin123')  # Use your desired password
        db.session.add(admin)
        db.session.commit()
        print("Admin user created successfully.")
    else:
        print("Admin user already exists.")