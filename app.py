from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'  # Change this to a random secret key
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///todo.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class Todo(db.Model):
    sno = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    desc = db.Column(db.String(500), nullable=True)
    date_created = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    def __repr__(self):
        return f"{self.sno} - {self.title}"

@app.route("/", methods=['GET', 'POST'])
def hello_world():
    if request.method == 'POST':
        try:
            # Get form data
            title = request.form.get('title', '').strip()
            desc = request.form.get('desc', '').strip()
            
            print(f"Received POST data - Title: '{title}', Desc: '{desc}'")  # Debug
            
            # Validate input
            if not title:
                flash('Task title is required!', 'error')
                return redirect(url_for('hello_world'))
            
            if len(title) > 200:
                flash('Task title is too long (max 200 characters)!', 'error')
                return redirect(url_for('hello_world'))
            
            if len(desc) > 500:
                flash('Task description is too long (max 500 characters)!', 'error')
                return redirect(url_for('hello_world'))
            
            # Create new todo
            todo = Todo(title=title, desc=desc if desc else None)
            db.session.add(todo)
            db.session.commit()
            
            flash(f'Task "{title}" added successfully!', 'success')
            print(f"Successfully added todo: {title}")  # Debug
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding task: {str(e)}', 'error')
            print(f"Error adding todo: {str(e)}")  # Debug
    
    # Get all todos
    try:
        allTodo = Todo.query.order_by(Todo.date_created.desc()).all()
        print(f"Retrieved {len(allTodo)} todos")  # Debug
    except Exception as e:
        allTodo = []
        flash(f'Error retrieving tasks: {str(e)}', 'error')
        print(f"Error retrieving todos: {str(e)}")  # Debug
    
    return render_template('index.html', allTodo=allTodo)

@app.route("/show")
def products():
    allTodo = Todo.query.all()
    print(f"All todos: {allTodo}")
    return f"<p>This is products page</p><br>Total todos: {len(allTodo)}<br>{[str(todo) for todo in allTodo]}"

@app.route('/delete/<int:sno>')
def delete(sno):
    try:
        todo = Todo.query.filter_by(sno=sno).first()
        if todo:
            todo_title = todo.title
            db.session.delete(todo)
            db.session.commit()
            flash(f'Task "{todo_title}" deleted successfully!', 'success')
            print(f"Deleted todo: {todo_title}")  # Debug
        else:
            flash('Task not found!', 'error')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting task: {str(e)}', 'error')
        print(f"Error deleting todo: {str(e)}")  # Debug
    
    return redirect(url_for('hello_world'))

@app.route("/update/<int:sno>", methods=['GET', 'POST'])
def update(sno):
    todo = Todo.query.filter_by(sno=sno).first()
    
    if not todo:
        flash('Task not found!', 'error')
        return redirect(url_for('hello_world'))
    
    if request.method == 'POST':
        try:
            # Get form data
            title = request.form.get('title', '').strip()
            desc = request.form.get('desc', '').strip()
            
            print(f"Updating todo {sno} - Title: '{title}', Desc: '{desc}'")  # Debug
            
            # Validate input
            if not title:
                flash('Task title is required!', 'error')
                return render_template('update.html', todo=todo)
            
            if len(title) > 200:
                flash('Task title is too long (max 200 characters)!', 'error')
                return render_template('update.html', todo=todo)
            
            if len(desc) > 500:
                flash('Task description is too long (max 500 characters)!', 'error')
                return render_template('update.html', todo=todo)
            
            # Update todo
            old_title = todo.title
            todo.title = title
            todo.desc = desc if desc else None
            db.session.commit()
            
            flash(f'Task "{old_title}" updated successfully!', 'success')
            print(f"Updated todo: {old_title} -> {title}")  # Debug
            
            return redirect(url_for('hello_world'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating task: {str(e)}', 'error')
            print(f"Error updating todo: {str(e)}")  # Debug
    
    return render_template('update.html', todo=todo)

@app.route('/search')
def search():
    """Search todos by title or description"""
    query = request.args.get('q', '').strip()
    if not query:
        flash('Please enter a search term!', 'error')
        return redirect(url_for('hello_world'))
    
    try:
        # Search in both title and description
        todos = Todo.query.filter(
            (Todo.title.contains(query)) | 
            (Todo.desc.contains(query))
        ).order_by(Todo.date_created.desc()).all()
        
        flash(f'Found {len(todos)} task(s) matching "{query}"', 'info')
        return render_template('index.html', allTodo=todos, search_query=query)
        
    except Exception as e:
        flash(f'Error searching tasks: {str(e)}', 'error')
        return redirect(url_for('hello_world'))

@app.route('/api/todos')
def api_todos():
    """API endpoint to get all todos as JSON"""
    try:
        todos = Todo.query.order_by(Todo.date_created.desc()).all()
        todos_list = []
        for todo in todos:
            todos_list.append({
                'sno': todo.sno,
                'title': todo.title,
                'desc': todo.desc,
                'date_created': todo.date_created.isoformat() if todo.date_created else None
            })
        return jsonify({
            'success': True,
            'todos': todos_list,
            'count': len(todos_list)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# Error handlers
@app.errorhandler(404)
def not_found(error):
    flash('Page not found!', 'error')
    return redirect(url_for('hello_world'))

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    flash('An internal error occurred!', 'error')
    return redirect(url_for('hello_world'))

# Database initialization
def init_database():
    """Initialize the database"""
    try:
        with app.app_context():
            db.create_all()
            print("Database tables created successfully!")
            return True
    except Exception as e:
        print(f"Error creating database: {str(e)}")
        return False

@app.route('/init-db')
def init_db_route():
    """Initialize database (for debugging)"""
    if init_database():
        return "Database initialized successfully!"
    else:
        return "Error initializing database!"

if __name__ == "__main__":
    print("Starting Flask Todo App...")
    print(f"Database URI: {app.config['SQLALCHEMY_DATABASE_URI']}")
    
    # Check if database file exists
    db_path = "todo.db"
    if os.path.exists(db_path):
        print(f"Database file exists: {db_path}")
    else:
        print(f"Database file will be created: {db_path}")
    
    # Initialize database
    if not init_database():
        print("Warning: Could not initialize database!")
    
    print("App starting on http://127.0.0.1:8000")
    app.run(debug=True, port=8000)