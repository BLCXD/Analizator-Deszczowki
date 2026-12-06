"""Private photo gallery for dashboard users."""
from pathlib import Path

from flask import abort, current_app, render_template, send_from_directory, session

from app.controllers.base import create_blueprint

photos_bp = create_blueprint('photos', __name__)
PHOTO_DIR = Path(__file__).resolve().parents[2] / 'img-karta'
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.avif'}


@photos_bp.route('/')
def index():
    if not session.get('authenticated'):
        from flask import redirect, url_for
        return redirect(url_for('auth.login'))

    photos = sorted(
        (path.name for path in PHOTO_DIR.iterdir() if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS),
        key=str.casefold,
    ) if PHOTO_DIR.is_dir() else []
    return render_template('photos.html', active_page='photos', photos=photos)


@photos_bp.route('/image/<path:filename>')
def image(filename):
    if not session.get('authenticated'):
        abort(404)
    if Path(filename).suffix.lower() not in IMAGE_EXTENSIONS:
        abort(404)
    return send_from_directory(PHOTO_DIR, filename)
