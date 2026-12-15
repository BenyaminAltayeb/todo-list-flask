from flask import Flask, render_template, request, url_for, redirect, flash
from extensions import db
from models import Task
from sqlalchemy import case
from flask_bootstrap import Bootstrap5
import os

app = Flask(__name__)
Bootstrap5(app)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
database_url = os.getenv('DATABASE_URL')

if database_url:
    if database_url.startswith('postgres://'):
        database_url = database_url.replace(
            'postgres://',
            'postgresql+psycopg://',
            1
        )
    elif database_url.startswith('postgresql://'):
        database_url = database_url.replace(
            'postgresql://',
            'postgresql+psycopg://',
            1
        )

    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///db.sqlite'
db.init_app(app)

with app.app_context():
    db.create_all()
@app.route('/', methods=['POST','GET'])
def index():
    filter_type = request.args.get('filter', 'all').strip()
    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form['description']
        priority = request.form['priority']
        if title:
            new_task = Task(title=title, description=description, priority=priority)
            db.session.add(new_task)
            db.session.commit()
            return redirect(url_for('index'))
        else:
            flash('Please enter a title!', 'danger')
    query = db.select(Task)
    priority_order = case(
        (Task.priority == 'High', 1),
        (Task.priority == 'Medium', 2),
        (Task.priority == 'Low', 3),
        else_=4
    )
    if filter_type == 'active':
        query = query.where(Task.is_completed == False)
    elif filter_type == 'completed':
        query = query.where(Task.is_completed == True)
    tasks = db.session.execute(
        query.order_by(priority_order, Task.created_at.desc())
    ).scalars().all()
    total_tasks = db.session.scalar(
        db.select(db.func.count()).select_from(Task)
    )
    completed_tasks = db.session.scalar(
        db.select(db.func.count()).select_from(Task).where(Task.is_completed == True)
    )
    active_tasks = db.session.scalar(
        db.select(db.func.count()).select_from(Task).where(Task.is_completed == False)
    )
    return render_template('index.html', tasks=tasks, total_tasks=total_tasks,
                           active_tasks=active_tasks, completed_tasks=completed_tasks, filter_type=filter_type)


@app.route('/delete/<int:task_id>', methods=['POST'])
def delete_task(task_id):
    task = db.get_or_404(Task, task_id)
    try:
        db.session.delete(task)
        db.session.commit()
        flash('Task deleted successfully!', 'success')
        return redirect(url_for('index'))
    except Exception:
        db.session.rollback()
        app.logger.exception('Error while deleting a task')
        flash('Something went wrong. Please try again.', 'danger')
        return redirect(url_for('index'))

@app.route('/change/<int:task_id>', methods=['POST'])
def change_condition(task_id):
    task = db.get_or_404(Task, task_id)
    task.is_completed = not task.is_completed
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/edit/<int:task_id>', methods=['POST','GET'])
def edit_task(task_id):
    task = db.get_or_404(Task, task_id)
    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form['description']
        priority = request.form['priority']
        if title:
            task.title = title
            task.description = description
            task.priority = priority
            db.session.commit()
            return redirect(url_for('index'))
        else:
            flash('Task title can not be emtpy!', 'danger')
    return render_template('edit.html', task=task)

if __name__ == '__main__':
    app.run(debug=True)