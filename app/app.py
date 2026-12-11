import os
import sqlite3
import uuid
from datetime import date
from flask import Flask, jsonify, request

app = Flask(__name__)
DB_PATH = os.environ.get('DB_PATH', '/data/loans.db')
ALLOWED_STATUSES = {'borrowed', 'returned'}

def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute(
            'CREATE TABLE IF NOT EXISTS loans ('
            'loanId TEXT PRIMARY KEY, '
            'equipmentName TEXT NOT NULL, '
            'borrowerName TEXT NOT NULL, '
            'loanDate TEXT NOT NULL, '
            'dueDate TEXT NOT NULL, '
            'status TEXT NOT NULL)'
        )

init_db()

@app.route('/health', methods=['GET'])
def health():
    with get_db() as conn:
        count = conn.execute('SELECT COUNT(*) FROM loans').fetchone()[0]
    return jsonify({'status': 'healthy', 'dbPath': DB_PATH, 'totalLoans': count}), 200

@app.route('/loans', methods=['POST'])
def create_loan():
    data = request.get_json(silent=True) or {}
    equipment = str(data.get('equipmentName', '')).strip()
    borrower = str(data.get('borrowerName', '')).strip()
    due_date = str(data.get('dueDate', '')).strip()
    loan_date = str(data.get('loanDate', date.today().isoformat())).strip()
    status = str(data.get('status', 'borrowed')).strip().lower()

    if not equipment or not borrower or not due_date:
        return jsonify({'error': 'equipmentName, borrowerName, and dueDate are required'}), 400
    if status not in ALLOWED_STATUSES:
        return jsonify({'error': 'status must be borrowed or returned'}), 400

    loan = {
        'loanId': str(uuid.uuid4()),
        'equipmentName': equipment,
        'borrowerName': borrower,
        'loanDate': loan_date,
        'dueDate': due_date,
        'status': status
    }
    with get_db() as conn:
        conn.execute(
            'INSERT INTO loans (loanId, equipmentName, borrowerName, loanDate, dueDate, status) VALUES (?, ?, ?, ?, ?, ?)',
            (loan['loanId'], loan['equipmentName'], loan['borrowerName'], loan['loanDate'], loan['dueDate'], loan['status'])
        )
    return jsonify(loan), 201

@app.route('/loans', methods=['GET'])
def list_loans():
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM loans ORDER BY loanDate DESC').fetchall()
    return jsonify([dict(r) for r in rows]), 200

@app.route('/loans/<loan_id>', methods=['GET'])
def get_loan(loan_id):
    with get_db() as conn:
        row = conn.execute('SELECT * FROM loans WHERE loanId = ?', (loan_id,)).fetchone()
    if not row:
        return jsonify({'error': 'Loan not found'}), 404
    return jsonify(dict(row)), 200

@app.route('/loans/<loan_id>', methods=['PUT'])
def update_loan(loan_id):
    data = request.get_json(silent=True) or {}
    with get_db() as conn:
        row = conn.execute('SELECT * FROM loans WHERE loanId = ?', (loan_id,)).fetchone()
        if not row:
            return jsonify({'error': 'Loan not found'}), 404
        current = dict(row)
        status = str(data.get('status', current['status'])).strip().lower()
        if status not in ALLOWED_STATUSES:
            return jsonify({'error': 'status must be borrowed or returned'}), 400
        equipment = str(data.get('equipmentName', current['equipmentName'])).strip()
        borrower = str(data.get('borrowerName', current['borrowerName'])).strip()
        due_date = str(data.get('dueDate', current['dueDate'])).strip()
        if not equipment or not borrower or not due_date:
            return jsonify({'error': 'Fields cannot be empty'}), 400
        conn.execute(
            'UPDATE loans SET equipmentName=?, borrowerName=?, dueDate=?, status=? WHERE loanId=?',
            (equipment, borrower, due_date, status, loan_id)
        )
        updated = conn.execute('SELECT * FROM loans WHERE loanId = ?', (loan_id,)).fetchone()
    return jsonify(dict(updated)), 200

@app.route('/loans/<loan_id>', methods=['DELETE'])
def delete_loan(loan_id):
    with get_db() as conn:
        row = conn.execute('SELECT * FROM loans WHERE loanId = ?', (loan_id,)).fetchone()
        if not row:
            return jsonify({'error': 'Loan not found'}), 404
        conn.execute('DELETE FROM loans WHERE loanId = ?', (loan_id,))
    return jsonify({'deleted': True, 'loanId': loan_id}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
