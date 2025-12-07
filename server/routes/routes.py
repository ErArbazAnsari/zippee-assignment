from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from db.db import get_db
from datetime import datetime

bp = Blueprint('tasks', __name__)


def get_task_dict(row):
    """Convert database row to dictionary"""
    return {
        'id': row['id'],
        'title': row['title'],
        'description': row['description'],
        'completed': bool(row['completed']),
        'created_at': row['created_at'],
        'updated_at': row['updated_at'],
        'user_id': row['user_id']
    }


@bp.route('/tasks', methods=['GET'])
@jwt_required()
def get_tasks():
    """Get all tasks for current user with pagination and filtering
    ---
    tags:
      - Tasks
    security:
      - Bearer: []
    parameters:
      - name: page
        in: query
        type: integer
        default: 1
        description: Page number for pagination
      - name: per_page
        in: query
        type: integer
        default: 10
        description: Number of tasks per page
      - name: completed
        in: query
        type: string
        enum: ['true', 'false']
        description: Filter by completion status
    responses:
      200:
        description: List of tasks with pagination info
        schema:
          properties:
            tasks:
              type: array
              items:
                type: object
                properties:
                  id:
                    type: integer
                  title:
                    type: string
                  description:
                    type: string
                  completed:
                    type: boolean
                  created_at:
                    type: string
                  updated_at:
                    type: string
                  user_id:
                    type: integer
            total:
              type: integer
            pages:
              type: integer
            current_page:
              type: integer
      401:
        description: Unauthorized - missing or invalid token
    """
    current_user_id = get_jwt_identity()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    completed = request.args.get('completed')

    offset = (page - 1) * per_page

    query = "SELECT * FROM task WHERE user_id = ?"
    params = [current_user_id]

    if completed is not None:
        is_completed = 1 if completed.lower() == 'true' else 0
        query += " AND completed = ?"
        params.append(is_completed)

    # Get total count for pagination
    count_query = query.replace("SELECT *", "SELECT COUNT(*)")
    db = get_db()
    total = db.execute(count_query, params).fetchone()[0]

    # Get paginated items
    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
    params.extend([per_page, offset])

    rows = db.execute(query, params).fetchall()
    tasks = [get_task_dict(row) for row in rows]

    return jsonify({
        'tasks': tasks,
        'total': total,
        'pages': (total + per_page - 1) // per_page,
        'current_page': page
    }), 200


@bp.route('/tasks/<int:id>', methods=['GET'])
@jwt_required()
def get_task(id):
    """Get a specific task by ID
    ---
    tags:
      - Tasks
    security:
      - Bearer: []
    parameters:
      - name: id
        in: path
        type: integer
        required: true
        description: Task ID
    responses:
      200:
        description: Task details
        schema:
          type: object
          properties:
            id:
              type: integer
            title:
              type: string
            description:
              type: string
            completed:
              type: boolean
            created_at:
              type: string
            updated_at:
              type: string
            user_id:
              type: integer
      404:
        description: 'Task not found'
      401:
        description: 'Unauthorized - missing or invalid token'
    """
    current_user_id = get_jwt_identity()
    db = get_db()
    task = db.execute(
        'SELECT * FROM task WHERE id = ? AND user_id = ?',
        (id, current_user_id)
    ).fetchone()

    if task is None:
        return jsonify({'message': 'Task not found'}), 404

    return jsonify(get_task_dict(task)), 200


@bp.route('/tasks', methods=['POST'])
@jwt_required()
def create_task():
    """Create a new task
    ---
    tags:
      - Tasks
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            title:
              type: string
              description: 'Task title - required field'
            description:
              type: string
              description: 'Task description - optional field'
            completed:
              type: boolean
              description: 'Task completion status - defaults to false'
          required:
            - title
    responses:
      201:
        description: Task created successfully
        schema:
          type: object
          properties:
            id:
              type: integer
            title:
              type: string
            description:
              type: string
            completed:
              type: boolean
            created_at:
              type: string
            updated_at:
              type: string
            user_id:
              type: integer
      400:
        description: 'Bad request - title is required'
      401:
        description: 'Unauthorized - missing or invalid token'
    """
    current_user_id = get_jwt_identity()
    data = request.get_json()

    if not data or not data.get('title'):
        return jsonify({'message': 'Title is required'}), 400

    title = data['title']
    description = data.get('description', '')
    completed = 1 if data.get('completed', False) else 0

    db = get_db()
    cursor = db.execute(
        'INSERT INTO task (title, description, completed, user_id) VALUES (?, ?, ?, ?)',
        (title, description, completed, current_user_id)
    )
    db.commit()

    task_id = cursor.lastrowid
    task = db.execute('SELECT * FROM task WHERE id = ?', (task_id,)).fetchone()

    return jsonify(get_task_dict(task)), 201


@bp.route('/tasks/<int:id>', methods=['PUT'])
@jwt_required()
def update_task(id):
    """Update a task
    ---
    tags:
      - Tasks
    security:
      - Bearer: []
    parameters:
      - name: id
        in: path
        type: integer
        required: true
        description: Task ID
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            title:
              type: string
              description: Task title
            description:
              type: string
              description: Task description
            completed:
              type: boolean
              description: Task completion status
    responses:
      200:
        description: Task updated successfully
        schema:
          type: object
          properties:
            id:
              type: integer
            title:
              type: string
            description:
              type: string
            completed:
              type: boolean
            created_at:
              type: string
            updated_at:
              type: string
            user_id:
              type: integer
      404:
        description: 'Task not found'
      401:
        description: 'Unauthorized - missing or invalid token'
    """
    current_user_id = get_jwt_identity()
    db = get_db()

    # Check if task exists and belongs to user
    task = db.execute(
        'SELECT * FROM task WHERE id = ? AND user_id = ?',
        (id, current_user_id)
    ).fetchone()

    if task is None:
        return jsonify({'message': 'Task not found'}), 404

    data = request.get_json()
    updates = []
    params = []

    if 'title' in data:
        updates.append("title = ?")
        params.append(data['title'])
    if 'description' in data:
        updates.append("description = ?")
        params.append(data['description'])
    if 'completed' in data:
        updates.append("completed = ?")
        params.append(1 if data['completed'] else 0)

    if not updates:
        return jsonify(get_task_dict(task)), 200

    updates.append("updated_at = CURRENT_TIMESTAMP")

    query = f"UPDATE task SET {', '.join(updates)} WHERE id = ? AND user_id = ?"
    params.extend([id, current_user_id])

    db.execute(query, params)
    db.commit()

    updated_task = db.execute(
        'SELECT * FROM task WHERE id = ?', (id,)).fetchone()
    return jsonify(get_task_dict(updated_task)), 200


@bp.route('/tasks/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_task(id):
    """Delete a task
    ---
    tags:
      - Tasks
    security:
      - Bearer: []
    parameters:
      - name: id
        in: path
        type: integer
        required: true
        description: Task ID
    responses:
      200:
        description: Task deleted successfully
        schema:
          type: object
          properties:
            message:
              type: string
      404:
        description: 'Task not found'
      401:
        description: 'Unauthorized - missing or invalid token'
    """
    current_user_id = get_jwt_identity()
    db = get_db()

    cursor = db.execute(
        'DELETE FROM task WHERE id = ? AND user_id = ?',
        (id, current_user_id)
    )
    db.commit()

    if cursor.rowcount == 0:
        return jsonify({'message': 'Task not found'}), 404

    return jsonify({'message': 'Task deleted successfully'}), 200
