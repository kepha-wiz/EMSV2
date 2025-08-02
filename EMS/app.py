import sqlite3
import os
from flask import Flask, render_template, request, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from models import db, Candidate, Vote, Post, PollingStation, Agent, Voter
from functools import wraps
from flask import flash, send_file
from xhtml2pdf import pisa
from io import BytesIO

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.secret_key = 'your_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///election.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
#yoo initialization of the database by CKS & D@in
db.init_app(app)
migrate = Migrate(app, db)





def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'username' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def agent_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'agent':
            flash('Access denied.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'admin':
            flash('Admins only.', 'error')
            return redirect(url_for('enter_votes'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('login'))
from werkzeug.security import generate_password_hash, check_password_hash
from flask import session, flash, redirect, url_for, render_template, request


@app.route('/admin_dashboard', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_dashboard():
    if session.get('role') != 'admin':
        flash('Access denied. Admins only.', 'error')
        return redirect(url_for('login'))

    if request.method == 'POST' and request.form.get('register_agent') == '1':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        role = 'agent'

        if not username or not password:
            flash('Username and password required.', 'error')
            return redirect(url_for('admin_dashboard'))

        existing_user = Agent.query.filter_by(username=username).first()
        if existing_user:
            flash('Username already exists.', 'error')
            return redirect(url_for('admin_dashboard'))

        hashed_password = generate_password_hash(password)
        new_agent = Agent(username=username, password=hashed_password, role=role)
        db.session.add(new_agent)
        db.session.commit()
        flash('Agent account created successfully.', 'success')
        return redirect(url_for('admin_dashboard'))

    agents = Agent.query.filter(Agent.role == 'agent').all()
    return render_template('admin_dashboard.html', agents=agents)

@app.route('/')
def index():
    return redirect(url_for('login'))

from werkzeug.security import check_password_hash

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']

        user = Agent.query.filter_by(username=username, role=role).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username   # <-- Add this line
            session['role'] = user.role
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user.role == 'agent':
                return redirect(url_for('enter_votes'))
        else:
            flash('Invalid credentials or role.', 'error')
    return render_template('login.html')


@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

@app.route('/register_voter', methods=['GET', 'POST'])
@login_required
@admin_required
def register_voter():
    if request.method == 'POST':
        voter_id = request.form.get('voter_id', '').strip()
        name = request.form.get('name', '').strip()

        if not voter_id or not name:
            flash('Please provide both Voter ID and Name.', 'error')
            return redirect(url_for('register_voter'))

        existing = Voter.query.get(voter_id)
        if existing:
            flash('Voter with this ID already exists.', 'error')
            return redirect(url_for('register_voter'))

        new_voter = Voter(id=voter_id, name=name)
        db.session.add(new_voter)
        db.session.commit()
        flash('Voter registered successfully', 'success')
        return redirect(url_for('register_voter'))

    return render_template('register_voter.html')

@app.route('/manage_posts', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_posts():
    if request.method == 'POST':
        post_name = request.form.get('post_name', '').strip()
        if not post_name:
            flash('Post name cannot be empty.', 'error')
        else:
            existing_post = Post.query.filter(db.func.lower(Post.name) == post_name.lower()).first()
            if existing_post:
                flash('A post with this name already exists.', 'error')
            else:
                new_post = Post(name=post_name)
                db.session.add(new_post)
                db.session.commit()
                flash('Post added successfully.', 'success')

    posts = Post.query.all()
    return render_template('manage_posts.html', posts=posts)

@app.route('/delete_post/<int:post_id>', methods=['POST'])
@login_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    db.session.delete(post)
    db.session.commit()
    flash('Post deleted successfully.', 'success')
    return redirect(url_for('manage_posts'))

@app.route('/register_candidate', methods=['GET', 'POST'])
@login_required
@admin_required
def register_candidate():
    posts = Post.query.all()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        post_id = request.form.get('post')

        if not name or not post_id:
            flash('Please provide candidate name and post.', 'error')
            return redirect(url_for('register_candidate'))

        existing_candidate = Candidate.query.filter(db.func.lower(Candidate.name) == name.lower()).first()
        if existing_candidate:
            flash('A candidate with this name already exists.', 'error')
        else:
            new_candidate = Candidate(name=name, post_id=post_id)
            db.session.add(new_candidate)
            db.session.commit()
            flash('Candidate registered successfully.', 'success')
            return redirect(url_for('register_candidate'))

    return render_template('register_candidate.html', posts=posts)

@app.route('/manage_polling_stations', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_polling_stations():
    if request.method == 'POST':
        station_name = request.form.get('station_name', '').strip()
        if not station_name:
            flash('Please enter a valid name.', 'error')
        else:
            new_station = PollingStation(name=station_name)
            db.session.add(new_station)
            db.session.commit()
            flash('Polling station added successfully', 'success')

    stations = PollingStation.query.all()
    return render_template('manage_polling_stations.html', stations=stations)

@app.route('/delete_polling_station/<int:station_id>', methods=['POST'])
@login_required
def delete_polling_station(station_id):
    station = PollingStation.query.get_or_404(station_id)
    db.session.delete(station)
    db.session.commit()
    flash('Polling station deleted successfully.', 'success')
    return redirect(url_for('manage_polling_stations'))

@app.route('/enter_votes', methods=['GET', 'POST'])
@agent_required
def enter_votes():
    candidates = Candidate.query.all()
    stations = PollingStation.query.all()

    if request.method == 'POST':
        candidate_id_str = request.form.get('candidate', '').strip()
        station_id_str = request.form.get('station', '').strip()
        votes_str = request.form.get('votes', '').strip()

        if not candidate_id_str or not station_id_str or not votes_str:
            flash('Please fill in all fields.', 'error')
            return redirect(url_for('enter_votes'))

        try:
            candidate_id = int(candidate_id_str)
            station_id = int(station_id_str)
            vote_count = int(votes_str)
        except ValueError:
            flash('Candidate, Station, and Votes must be valid numbers.', 'error')
            return redirect(url_for('enter_votes'))

        if vote_count < 0:
            flash('Vote count cannot be negative.', 'error')
            return redirect(url_for('enter_votes'))

        existing_vote = Vote.query.filter_by(candidate_id=candidate_id, polling_station_id=station_id).first()
        if existing_vote:
            existing_vote.votes += vote_count
        else:
            new_vote = Vote(candidate_id=candidate_id, polling_station_id=station_id, votes=vote_count)
            db.session.add(new_vote)

        db.session.commit()
        flash('Votes entered successfully', 'success')
        return redirect(url_for('enter_votes'))

    return render_template('enter_votes.html', candidates=candidates, stations=stations)

@app.route('/results')
@login_required
@admin_required
def results():
    results = (
        db.session.query(
            Candidate.name,
            db.func.coalesce(db.func.sum(Vote.votes), 0).label('vote_count')
        )
        .join(Vote)
        .group_by(Candidate.id)
        .order_by(db.desc('vote_count'))
        .all()
    )
    return render_template('results.html', results=results)

@app.route('/candidate/<int:candidate_id>/results')
def candidate_results(candidate_id):
    candidate = Candidate.query.get_or_404(candidate_id)

    results = (
        db.session.query(
            PollingStation.name,
            db.func.coalesce(db.func.sum(Vote.votes), 0).label('vote_count')
        )
        .outerjoin(
            Vote,
            (Vote.polling_station_id == PollingStation.id) & (Vote.candidate_id == candidate_id)
        )
        .group_by(PollingStation.id)
        .all()
    )

    return render_template('candidate_results.html', candidate=candidate, results=results)

@app.route('/all_results')
@login_required
@admin_required
def all_results():
    candidates = Candidate.query.all()

    results = []
    for candidate in candidates:
        if not candidate.post:
            continue
        vote_data = (
            db.session.query(
                PollingStation.name,
                db.func.coalesce(db.func.sum(Vote.votes), 0)
            )
            .join(Vote, Vote.polling_station_id == PollingStation.id)
            .filter(Vote.candidate_id == candidate.id)
            .group_by(PollingStation.name)
            .all()
        )
        results.append({
            'candidate': candidate.name,
            'post': candidate.post.name,
            'votes': vote_data
        })

    return render_template('all_results.html', results=results)

@app.route('/winners')
@login_required
@admin_required
def winners():
    posts = Post.query.all()
    winners = []

    for post in posts:
        total_votes = (
            db.session.query(db.func.coalesce(db.func.sum(Vote.votes), 0))
            .join(Candidate, Candidate.id == Vote.candidate_id)
            .filter(Candidate.post_id == post.id)
            .scalar()
        )

        top_candidate = (
            db.session.query(
                Candidate.name,
                db.func.coalesce(db.func.sum(Vote.votes), 0).label('vote_count')
            )
            .join(Vote)
            .filter(Candidate.post_id == post.id)
            .group_by(Candidate.id)
            .order_by(db.desc('vote_count'))
            .first()
        )

        if top_candidate:
            percentage = (top_candidate.vote_count / total_votes * 100) if total_votes > 0 else 0
            winners.append({
                'post': post.name,
                'candidate': top_candidate.name,
                'votes': top_candidate.vote_count,
                'percentage': round(percentage, 2)
            })

    return render_template('winners.html', winners=winners)

@app.route('/charts')
@login_required
@admin_required
def charts():
    posts = Post.query.all()
    chart_data = []

    for post in posts:
        candidates = Candidate.query.filter_by(post_id=post.id).all()
        labels = []
        votes = []

        for candidate in candidates:
            total_votes = (
                db.session.query(
                    db.func.coalesce(db.func.sum(Vote.votes), 0)
                )
                .filter_by(candidate_id=candidate.id)
                .scalar()
            )

            labels.append(candidate.name)
            votes.append(total_votes)

        chart_data.append({
            'post': post.name,
            'labels': labels,
            'votes': votes
        })

    return render_template('charts.html', chart_data=chart_data)

@app.route('/export_pdf')
@login_required
@admin_required
def export_pdf():
    posts = Post.query.all()
    winners = []

    for post in posts:
        total_votes = (
            db.session.query(db.func.coalesce(db.func.sum(Vote.votes), 0))
            .join(Candidate, Candidate.id == Vote.candidate_id)
            .filter(Candidate.post_id == post.id)
            .scalar()
        )

        top_candidate = (
            db.session.query(
                Candidate.name,
                db.func.coalesce(db.func.sum(Vote.votes), 0).label('vote_count')
            )
            .join(Vote)
            .filter(Candidate.post_id == post.id)
            .group_by(Candidate.id)
            .order_by(db.desc('vote_count'))
            .first()
        )

        if top_candidate:
            percentage = (top_candidate.vote_count / total_votes * 100) if total_votes > 0 else 0
            winners.append({
                'post': post.name,
                'candidate': top_candidate.name,
                'votes': top_candidate.vote_count,
                'percentage': round(percentage, 2)
            })

    html = render_template('pdf_template.html', winners=winners)
    result = BytesIO()
    pisa_status = pisa.CreatePDF(html, dest=result)

    if pisa_status.err:
        return "PDF generation failed", 500

    result.seek(0)
    return send_file(result, mimetype='application/pdf', as_attachment=True, download_name='winners_report.pdf')

if __name__ == '__main__':
    app.run(debug=True)


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm = request.form['confirm']

        if password != confirm:
            flash('Passwords do not match')
            return redirect(url_for('signup'))

        hashed_pw = generate_password_hash(password)

        conn = sqlite3.connect('cks.db')
        cursor = conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS agents (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            username TEXT UNIQUE,
                            password TEXT,
                            role TEXT)''')
        try:
            cursor.execute("INSERT INTO agents (username, password, role) VALUES (?, ?, 'admin')",
                           (username, hashed_pw))
            conn.commit()
            flash('Admin account created. You can now log in.')
        except sqlite3.IntegrityError:
            flash('Username already exists')
        conn.close()
        return redirect(url_for('login'))
    return render_template('signup_admin.html')
