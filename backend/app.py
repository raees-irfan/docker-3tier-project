from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2
import os
import time

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend

def get_db_connection():
    max_retries = 5
    for i in range(max_retries):
        try:
            conn = psycopg2.connect(
                host=os.environ['DB_HOST'],
                database=os.environ['DB_NAME'],
                user=os.environ['DB_USER'],
                password=os.environ['DB_PASSWORD']
            )
            return conn
        except psycopg2.OperationalError:
            if i < max_retries - 1:
                time.sleep(2)
            else:
                raise

@app.route('/')
def home():
    return jsonify({"message": "Todo API is running!"})

@app.route('/todos', methods=['GET'])
def get_todos():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, task, completed FROM todos ORDER BY id;')
    todos = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify([{"id": t[0], "task": t[1], "completed": t[2]} for t in todos])

@app.route('/todos', methods=['POST'])
def add_todo():
    task = request.json.get('task')
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('INSERT INTO todos (task) VALUES (%s) RETURNING id;', (task,))
    todo_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"id": todo_id, "task": task, "completed": False}), 201

@app.route('/todos/<int:todo_id>', methods=['PUT'])
def update_todo(todo_id):
    completed = request.json.get('completed')
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('UPDATE todos SET completed = %s WHERE id = %s;', (completed, todo_id))
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"id": todo_id, "completed": completed})

@app.route('/todos/<int:todo_id>', methods=['DELETE'])
def delete_todo(todo_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('DELETE FROM todos WHERE id = %s;', (todo_id,))
    conn.commit()
    cur.close()
    conn.close()
    return '', 204

@app.route('/init-db')
def init_db():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS todos (
            id SERIAL PRIMARY KEY,
            task TEXT NOT NULL,
            completed BOOLEAN DEFAULT FALSE
        );
    ''')
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"message": "Database initialized!"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)