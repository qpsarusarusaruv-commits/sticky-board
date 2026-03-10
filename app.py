from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO, emit

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///sticky.db'
app.config['SECRET_KEY'] = 'secret!'
db = SQLAlchemy(app)
socketio = SocketIO(app, cors_allowed_origins="*")

class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.String(200))
    x = db.Column(db.Integer, default=100)
    y = db.Column(db.Integer, default=100)
    color = db.Column(db.String(20), default='#ffff88')
    section = db.Column(db.String(50), default='info') # 'info' か 'proposal'

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    notes = Note.query.all()
    return render_template('index.html', notes=notes)

@socketio.on('move_note')
def handle_move(data):
    note = Note.query.get(data['id'])
    if note:
        note.x, note.y = data['x'], data['y']
        # 座標によってセクションを判定（画面の半分を境界とする）
        note.section = data['section']
        db.session.commit()
        emit('note_moved', data, broadcast=True, include_self=False)

@socketio.on('add_note')
def handle_add(data):
    # クリックされた場所のセクションを受け取る
    new_note = Note(
        content="新しいアイデア", 
        x=data['x'], y=data['y'], 
        color='#ffff88', 
        section=data['section']
    )
    db.session.add(new_note)
    db.session.commit()
    emit('note_added', {
        'id': new_note.id, 'content': new_note.content,
        'x': new_note.x, 'y': new_note.y, 
        'color': new_note.color, 'section': new_note.section
    }, broadcast=True)

# 編集・削除は以前と同じため省略（そのまま残してOK）
@socketio.on('edit_note')
def handle_edit(data):
    note = Note.query.get(data['id'])
    if note:
        note.content = data['content']
        db.session.commit()
        emit('note_edited', data, broadcast=True, include_self=False)

@socketio.on('delete_note')
def handle_delete(data):
    note = Note.query.get(data['id'])
    if note:
        db.session.delete(note)
        db.session.commit()
        emit('note_deleted', {'id': data['id']}, broadcast=True)

@socketio.on('change_color')
def handle_color(data):
    note = Note.query.get(data['id'])
    if note:
        note.color = data['color']
        db.session.commit()
        emit('color_changed', data, broadcast=True, include_self=False)

if __name__ == '__main__':
    socketio.run(app, debug=True)