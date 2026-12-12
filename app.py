from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///blog.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    posts = db.relationship('Post', backref='author', lazy=True)
    comments = db.relationship('Comment', backref='author', lazy=True)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    comments = db.relationship('Comment', backref='post', cascade='all, delete-orphan', lazy=True)

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)

with app.app_context():
    db.create_all()

def get_or_create_user(username):
    clean_name = username.strip()
    user = User.query.filter_by(username=clean_name).first()
    if not user:
        user = User(username=clean_name)
        db.session.add(user)
        db.session.commit()
    return user

@app.route('/')
def index():
    posts = Post.query.order_by(Post.date_posted.desc()).all()
    return render_template('index.html', posts=posts)

@app.route('/createpost', methods=['GET', 'POST'])
def create():
    if request.method == 'POST':
        username = request.form['username']
        title = request.form['title']
        content = request.form['content']
        
        user = get_or_create_user(username)
        new_post = Post(title=title, content=content, author=user)
        db.session.add(new_post)
        db.session.commit()
        return redirect(url_for('index'))
        
    return render_template('createpost.html')

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit(id):
    post = Post.query.get_or_404(id)
    if request.method == 'POST':
        post.title = request.form['title']
        post.content = request.form['content']
        db.session.commit()
        return redirect(url_for('index'))
        
    return render_template('edit.html', post=post)

@app.route('/delete/<int:id>', methods=['POST'])
def delete(id):
    post = Post.query.get_or_404(id)
    db.session.delete(post)
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/comment/<int:post_id>', methods=['POST'])
def add_comment(post_id):
    post = Post.query.get_or_404(post_id)
    username = request.form['username']
    text = request.form['text']
    
    user = get_or_create_user(username)
    new_comment = Comment(text=text, author=user, post=post)
    db.session.add(new_comment)
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/delete_comment/<int:id>', methods=['POST'])
def delete_comment(id):
    comment = Comment.query.get_or_404(id)
    db.session.delete(comment)
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/users', methods=['GET', 'POST'])
def users():
    if request.method == 'POST':
        username = request.form['username']
        if username.strip():
            get_or_create_user(username)
        return redirect(url_for('users'))
        
    all_users = User.query.all()
    return render_template('users.html', users=all_users)

@app.route('/edit_user/<int:id>', methods=['POST'])
def edit_user(id):
    user = User.query.get_or_404(id)
    new_name = request.form['username'].strip()
    if new_name and not User.query.filter_by(username=new_name).first():
        user.username = new_name
        db.session.commit()
    return redirect(url_for('users'))

@app.route('/delete_user/<int:id>', methods=['POST'])
def delete_user(id):
    user = User.query.get_or_404(id)
    for post in user.posts:
        db.session.delete(post)
    for comment in user.comments:
        db.session.delete(comment)
    db.session.delete(user)
    db.session.commit()
    return redirect(url_for('users'))

if __name__ == '__main__':
    app.run(debug=True)