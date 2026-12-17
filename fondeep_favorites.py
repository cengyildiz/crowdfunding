# -*- coding: utf-8 -*-
"""FonDeep: authenticated, persistent project favorites (SQLite)."""
from flask import abort, flash, g, redirect, render_template, request, url_for


def install_favorites(app, get_db, login_required, load_projects):
    def ensure_table():
        db = get_db()
        db.execute('''
            CREATE TABLE IF NOT EXISTS project_favorites (
                user_id INTEGER NOT NULL,
                project_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, project_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            )
        ''')
        db.commit()
        return db

    @app.context_processor
    def inject_favorites():
        user = g.get('user')
        if user is None:
            return {'favorite_ids': set()}
        db = ensure_table()
        ids = {row['project_id'] for row in db.execute(
            'SELECT project_id FROM project_favorites WHERE user_id = ?', (user['id'],)
        ).fetchall()}
        return {'favorite_ids': ids}

    @app.route('/projeler/<int:project_id>/favori', methods=['POST'])
    @login_required
    def toggle_favorite(project_id):
        db = ensure_table()
        exists = db.execute('SELECT 1 FROM projects WHERE id = ?', (project_id,)).fetchone()
        if not exists:
            abort(404)
        uid = g.user['id']
        current = db.execute(
            'SELECT 1 FROM project_favorites WHERE user_id = ? AND project_id = ?',
            (uid, project_id)
        ).fetchone()
        if current:
            db.execute('DELETE FROM project_favorites WHERE user_id = ? AND project_id = ?',
                       (uid, project_id))
            flash('Proje favorilerden çıkarıldı.', 'success')
        else:
            db.execute('INSERT OR IGNORE INTO project_favorites (user_id, project_id) VALUES (?, ?)',
                       (uid, project_id))
            flash('Proje favorilerine eklendi!', 'success')
        db.commit()
        # Avoid unsafe external redirects.
        destination = request.form.get('next', '')
        if destination.startswith('/') and not destination.startswith('//') and '\\' not in destination:
            return redirect(destination)
        return redirect(url_for('project_detail', project_id=project_id))

    @app.route('/favoriler')
    @login_required
    def favorites():
        db = ensure_table()
        ids = [row['project_id'] for row in db.execute(
            'SELECT project_id FROM project_favorites WHERE user_id = ? ORDER BY created_at DESC, project_id DESC',
            (g.user['id'],)
        ).fetchall()]
        if not ids:
            projects = []
        else:
            marks = ', '.join('?' for _ in ids)
            projects = load_projects(f' WHERE p.id IN ({marks})', tuple(ids))
            positions = {pid: idx for idx, pid in enumerate(ids)}
            projects.sort(key=lambda item: positions.get(item['id'], 999999))
        return render_template('favorites.html', projects=projects)
