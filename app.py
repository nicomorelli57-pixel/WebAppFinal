from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///blog.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

post_tags = db.Table(
    'post_tags',
    db.Column('post_id', db.Integer, db.ForeignKey('post.id'), primary_key=True),
    db.Column('tag_id', db.Integer, db.ForeignKey('tag.id'), primary_key=True)
)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    posts = db.relationship('Post', backref='author', lazy=True)


class Tag(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    tags = db.relationship('Tag', secondary=post_tags, backref=db.backref('posts', lazy='dynamic'))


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


def parse_tags(raw_tags):
    tag_objects = []
    if not raw_tags:
        return tag_objects
    names = {t.strip().lower() for t in raw_tags.split(',') if t.strip()}
    for name in names:
        tag = Tag.query.filter_by(name=name).first()
        if not tag:
            tag = Tag(name=name)
            db.session.add(tag)
        tag_objects.append(tag)
    return tag_objects


@app.route('/')
def index():
    posts = Post.query.order_by(Post.date_posted.desc()).all()
    all_tags = Tag.query.order_by(Tag.name).all()
    return render_template('index.html', posts=posts, all_tags=all_tags, active_tag=None)


@app.route('/tag/<string:tag_name>')
def posts_by_tag(tag_name):
    tag = Tag.query.filter_by(name=tag_name.lower()).first_or_404()
    posts = tag.posts.order_by(Post.date_posted.desc()).all()
    all_tags = Tag.query.order_by(Tag.name).all()
    return render_template('index.html', posts=posts, active_tag=tag, all_tags=all_tags)


@app.route('/createpost', methods=['GET', 'POST'])
def create():
    if request.method == 'POST':
        username = request.form['username']
        title = request.form['title']
        content = request.form['content']

        user = get_or_create_user(username)
        new_post = Post(title=title, content=content, author=user)
        new_post.tags = parse_tags(request.form.get('tags'))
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
        post.tags = parse_tags(request.form.get('tags'))
        db.session.commit()
        return redirect(url_for('index'))

    return render_template('edit.html', post=post)


@app.route('/delete/<int:id>', methods=['POST'])
def delete(id):
    post = Post.query.get_or_404(id)
    db.session.delete(post)
    db.session.commit()
    return redirect(url_for('index'))


@app.route('/users', methods=['GET', 'POST'])
def users():
    if request.method == 'POST':
        username = request.form['username'].strip()
        if username:
            existing_user = User.query.filter_by(username=username).first()
            if not existing_user:
                new_user = User(username=username)
                db.session.add(new_user)
                db.session.commit()
        return redirect(url_for('users'))

    all_users = User.query.order_by(User.id.asc()).all()
    return render_template('users.html', users=all_users)


@app.route('/users/<int:user_id>/delete', methods=['POST'])
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    return redirect(url_for('users'))


@app.route('/edit_user/<int:id>', methods=['POST'])
def edit_user(id):
    user = User.query.get_or_404(id)
    new_name = request.form['username'].strip()
    if new_name and not User.query.filter_by(username=new_name).first():
        user.username = new_name
        db.session.commit()
    return redirect(url_for('users')) 