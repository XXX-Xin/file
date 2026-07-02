from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        from werkzeug.security import generate_password_hash
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)

class Folder(db.Model):
    __tablename__ = 'folders'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey('folders.id'), nullable=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    parent = db.relationship('Folder', remote_side=[id], backref='children')
    owner = db.relationship('User')

    def get_absolute_path(self, base_folder):
        return os.path.join(base_folder, str(self.id))

class File(db.Model):
    __tablename__ = 'files'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    folder_id = db.Column(db.Integer, db.ForeignKey('folders.id'), nullable=False)
    size = db.Column(db.Integer, default=0)
    mime_type = db.Column(db.String(100))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'))

    folder = db.relationship('Folder', backref='files')
    uploader = db.relationship('User')

    def get_absolute_path(self, base_folder):
        folder_path = self.folder.get_absolute_path(base_folder)
        return os.path.join(folder_path, self.name)

    def get_thumbnail_path(self, thumb_folder):
        if self.mime_type and self.mime_type.startswith('image/'):
            return os.path.join(thumb_folder, f"{self.id}.jpg")
        return None

    def generate_thumbnail(self, thumb_folder):
        from PIL import Image
        src = self.get_absolute_path(app.config['UPLOAD_FOLDER'])
        if not os.path.exists(src):
            return
        os.makedirs(thumb_folder, exist_ok=True)
        thumb_path = os.path.join(thumb_folder, f"{self.id}.jpg")
        try:
            img = Image.open(src)
            img.thumbnail((200, 200))
            img.save(thumb_path, 'JPEG')
        except Exception:
            pass

class Permission(db.Model):
    __tablename__ = 'permissions'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    folder_id = db.Column(db.Integer, db.ForeignKey('folders.id'), nullable=False)
    can_read = db.Column(db.Boolean, default=False)
    can_write = db.Column(db.Boolean, default=False)
    can_delete = db.Column(db.Boolean, default=False)
    can_manage = db.Column(db.Boolean, default=False)

    __table_args__ = (db.UniqueConstraint('user_id', 'folder_id', name='unique_user_folder'),)