# backend/app.py

import os
import mimetypes
from datetime import datetime
from functools import wraps

from flask import Flask, request, jsonify, send_file, abort
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from PIL import Image

# -------------------- 初始化 --------------------
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://file_user:YourPassword@localhost/file_share'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = 'your-strong-secret-key-change-in-production'
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
app.config['THUMBNAIL_FOLDER'] = os.path.join(os.path.dirname(__file__), 'thumbnails')
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB

# 确保目录存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['THUMBNAIL_FOLDER'], exist_ok=True)

CORS(app)  # 允许跨域
db = SQLAlchemy(app)
jwt = JWTManager(app)

# -------------------- 数据模型 --------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Folder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey('folder.id'), nullable=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    parent = db.relationship('Folder', remote_side=[id], backref='children')
    owner = db.relationship('User')

    def get_absolute_path(self):
        """物理路径：uploads/<folder_id>/"""
        return os.path.join(app.config['UPLOAD_FOLDER'], str(self.id))

class File(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    folder_id = db.Column(db.Integer, db.ForeignKey('folder.id'), nullable=False)
    size = db.Column(db.Integer, default=0)
    mime_type = db.Column(db.String(100))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('user.id'))

    folder = db.relationship('Folder', backref='files')
    uploader = db.relationship('User')

    def get_absolute_path(self):
        return os.path.join(self.folder.get_absolute_path(), self.name)

    def get_thumbnail_path(self):
        if self.mime_type and self.mime_type.startswith('image/'):
            return os.path.join(app.config['THUMBNAIL_FOLDER'], f"{self.id}.jpg")
        return None

    def generate_thumbnail(self):
        """生成 200x200 缩略图"""
        if not self.mime_type or not self.mime_type.startswith('image/'):
            return
        src = self.get_absolute_path()
        if not os.path.exists(src):
            return
        thumb_dir = app.config['THUMBNAIL_FOLDER']
        os.makedirs(thumb_dir, exist_ok=True)
        thumb_path = os.path.join(thumb_dir, f"{self.id}.jpg")
        try:
            img = Image.open(src)
            img.thumbnail((200, 200))
            img.save(thumb_path, 'JPEG')
        except Exception as e:
            app.logger.error(f"缩略图生成失败: {e}")

class Permission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    folder_id = db.Column(db.Integer, db.ForeignKey('folder.id'), nullable=False)
    can_read = db.Column(db.Boolean, default=False)
    can_write = db.Column(db.Boolean, default=False)
    can_delete = db.Column(db.Boolean, default=False)
    can_manage = db.Column(db.Boolean, default=False)

    user = db.relationship('User', backref='permissions')
    folder = db.relationship('Folder', backref='permissions')

    __table_args__ = (db.UniqueConstraint('user_id', 'folder_id', name='unique_user_folder'),)

# -------------------- 权限辅助函数 --------------------
def check_permission(user_id, folder_id, action):
    user = User.query.get(user_id)
    if user and user.is_admin:
        return True
    perm = Permission.query.filter_by(user_id=user_id, folder_id=folder_id).first()
    if not perm:
        return False
    actions = {
        'read': 'can_read',
        'write': 'can_write',
        'delete': 'can_delete',
        'manage': 'can_manage'
    }
    return getattr(perm, actions.get(action, ''), False)

def permission_required(action):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            folder_id = kwargs.get('folder_id')
            if not folder_id:
                return jsonify({'msg': '缺少文件夹ID'}), 400
            user_id = get_jwt_identity()
            if not check_permission(user_id, folder_id, action):
                return jsonify({'msg': '无此操作权限'}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator

# -------------------- 认证接口 --------------------
@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.json
    user = User.query.filter_by(username=data.get('username')).first()
    if user and user.check_password(data.get('password')):
        access_token = create_access_token(identity=user.id)
        return jsonify(access_token=access_token, is_admin=user.is_admin)
    return jsonify({'msg': '用户名或密码错误'}), 401

@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    if not username or not password:
        return jsonify({'msg': '用户名和密码不能为空'}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({'msg': '用户名已存在'}), 400
    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify({'msg': '注册成功'}), 201

# -------------------- 文件夹接口 --------------------
@app.route('/api/folders/root', methods=['GET'])
@jwt_required()
def get_root_folders():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.is_admin:
        folders = Folder.query.filter_by(parent_id=None).all()
    else:
        # 获取有读权限的根文件夹
        perms = Permission.query.filter_by(user_id=user_id, can_read=True).all()
        folder_ids = [p.folder_id for p in perms]
        folders = Folder.query.filter(Folder.id.in_(folder_ids), Folder.parent_id.is_(None)).all()
    return jsonify([{'id': f.id, 'name': f.name} for f in folders])

@app.route('/api/folders/<int:folder_id>', methods=['GET'])
@jwt_required()
@permission_required('read')
def get_folder_content(folder_id):
    folder = Folder.query.get_or_404(folder_id)
    subfolders = Folder.query.filter_by(parent_id=folder_id).all()
    files = File.query.filter_by(folder_id=folder_id).all()
    result = {
        'folder': {
            'id': folder.id,
            'name': folder.name,
            'parent_id': folder.parent_id
        },
        'subfolders': [{'id': f.id, 'name': f.name} for f in subfolders],
        'files': [{
            'id': f.id,
            'name': f.name,
            'size': f.size,
            'mime_type': f.mime_type,
            'is_image': f.mime_type and f.mime_type.startswith('image/'),
            'thumbnail_url': f'/api/files/{f.id}/thumbnail' if (f.mime_type and f.mime_type.startswith('image/')) else None,
            'download_url': f'/api/files/{f.id}/download'
        } for f in files]
    }
    return jsonify(result)

@app.route('/api/folders', methods=['POST'])
@jwt_required()
def create_folder():
    user_id = get_jwt_identity()
    data = request.json
    parent_id = data.get('parent_id')
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'msg': '文件夹名称不能为空'}), 400
    if parent_id and not check_permission(user_id, parent_id, 'write'):
        return jsonify({'msg': '无创建子文件夹权限'}), 403
    # 检查同名
    if Folder.query.filter_by(parent_id=parent_id, name=name).first():
        return jsonify({'msg': '同名文件夹已存在'}), 400
    folder = Folder(name=name, parent_id=parent_id, owner_id=user_id)
    db.session.add(folder)
    db.session.commit()
    # 创建物理目录
    os.makedirs(folder.get_absolute_path(), exist_ok=True)
    # 给创建者全部权限
    perm = Permission(
        user_id=user_id,
        folder_id=folder.id,
        can_read=True,
        can_write=True,
        can_delete=True,
        can_manage=True
    )
    db.session.add(perm)
    db.session.commit()
    return jsonify({'id': folder.id, 'name': folder.name}), 201

@app.route('/api/folders/<int:folder_id>/rename', methods=['PUT'])
@jwt_required()
@permission_required('write')
def rename_folder(folder_id):
    folder = Folder.query.get_or_404(folder_id)
    new_name = request.json.get('name', '').strip()
    if not new_name:
        return jsonify({'msg': '名称不能为空'}), 400
    # 检查同父级下是否有同名
    existing = Folder.query.filter_by(parent_id=folder.parent_id, name=new_name).first()
    if existing and existing.id != folder.id:
        return jsonify({'msg': '同名文件夹已存在'}), 400
    folder.name = new_name
    db.session.commit()
    return jsonify({'msg': '重命名成功'})

@app.route('/api/folders/<int:folder_id>', methods=['DELETE'])
@jwt_required()
@permission_required('delete')
def delete_folder(folder_id):
    folder = Folder.query.get_or_404(folder_id)
    # 递归删除物理目录及所有子文件和子文件夹（这里需要递归删除，简化版只删空目录）
    # 实际应递归删除所有文件和子文件夹，此处演示删除空目录（若不为空则报错）
    import shutil
    path = folder.get_absolute_path()
    if os.path.exists(path):
        shutil.rmtree(path)  # 慎用，会删除所有内容
    # 删除数据库中所有文件和子文件夹（需要递归，略，可自行实现）
    # 简单起见，先删除权限、文件记录、子文件夹记录（递归）
    def delete_recursive(f):
        for child in f.children:
            delete_recursive(child)
        # 删除该文件夹下的文件记录
        File.query.filter_by(folder_id=f.id).delete()
        Permission.query.filter_by(folder_id=f.id).delete()
        db.session.delete(f)
    delete_recursive(folder)
    db.session.commit()
    return jsonify({'msg': '删除成功'})

# -------------------- 文件接口 --------------------
@app.route('/api/folders/<int:folder_id>/files', methods=['POST'])
@jwt_required()
@permission_required('write')
def upload_file(folder_id):
    if 'file' not in request.files:
        return jsonify({'msg': '未上传文件'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'msg': '文件名为空'}), 400
    filename = secure_filename(file.filename)
    folder = Folder.query.get_or_404(folder_id)
    if File.query.filter_by(folder_id=folder_id, name=filename).first():
        return jsonify({'msg': '同名文件已存在'}), 400
    # 保存文件
    folder_path = folder.get_absolute_path()
    os.makedirs(folder_path, exist_ok=True)
    file_path = os.path.join(folder_path, filename)
    file.save(file_path)
    size = os.path.getsize(file_path)
    mime_type = mimetypes.guess_type(file_path)[0] or 'application/octet-stream'
    new_file = File(
        name=filename,
        folder_id=folder_id,
        size=size,
        mime_type=mime_type,
        uploaded_by=get_jwt_identity()
    )
    db.session.add(new_file)
    db.session.commit()
    # 生成缩略图
    if mime_type and mime_type.startswith('image/'):
        new_file.generate_thumbnail()
    return jsonify({'id': new_file.id, 'name': new_file.name}), 201

@app.route('/api/files/<int:file_id>/download', methods=['GET'])
@jwt_required()
def download_file(file_id):
    file = File.query.get_or_404(file_id)
    if not check_permission(get_jwt_identity(), file.folder_id, 'read'):
        return jsonify({'msg': '无读权限'}), 403
    return send_file(file.get_absolute_path(), as_attachment=True)

@app.route('/api/files/<int:file_id>/thumbnail', methods=['GET'])
@jwt_required()
def get_thumbnail(file_id):
    file = File.query.get_or_404(file_id)
    if not check_permission(get_jwt_identity(), file.folder_id, 'read'):
        return jsonify({'msg': '无读权限'}), 403
    thumb_path = file.get_thumbnail_path()
    if not thumb_path or not os.path.exists(thumb_path):
        return jsonify({'msg': '缩略图不存在'}), 404
    return send_file(thumb_path, mimetype='image/jpeg')

@app.route('/api/files/<int:file_id>/rename', methods=['PUT'])
@jwt_required()
def rename_file(file_id):
    file = File.query.get_or_404(file_id)
    if not check_permission(get_jwt_identity(), file.folder_id, 'write'):
        return jsonify({'msg': '无写入权限'}), 403
    new_name = request.json.get('name', '').strip()
    if not new_name:
        return jsonify({'msg': '名称不能为空'}), 400
    existing = File.query.filter_by(folder_id=file.folder_id, name=new_name).first()
    if existing and existing.id != file.id:
        return jsonify({'msg': '同名文件已存在'}), 400
    old_path = file.get_absolute_path()
    new_path = os.path.join(os.path.dirname(old_path), secure_filename(new_name))
    os.rename(old_path, new_path)
    file.name = new_name
    db.session.commit()
    return jsonify({'msg': '重命名成功'})

@app.route('/api/files/<int:file_id>', methods=['DELETE'])
@jwt_required()
def delete_file(file_id):
    file = File.query.get_or_404(file_id)
    if not check_permission(get_jwt_identity(), file.folder_id, 'delete'):
        return jsonify({'msg': '无删除权限'}), 403
    path = file.get_absolute_path()
    if os.path.exists(path):
        os.remove(path)
    thumb = file.get_thumbnail_path()
    if thumb and os.path.exists(thumb):
        os.remove(thumb)
    db.session.delete(file)
    db.session.commit()
    return jsonify({'msg': '删除成功'})

# -------------------- 权限管理接口 --------------------
@app.route('/api/folders/<int:folder_id>/permissions', methods=['GET'])
@jwt_required()
@permission_required('manage')
def get_permissions(folder_id):
    perms = Permission.query.filter_by(folder_id=folder_id).all()
    result = []
    for p in perms:
        user = User.query.get(p.user_id)
        result.append({
            'user_id': p.user_id,
            'username': user.username,
            'can_read': p.can_read,
            'can_write': p.can_write,
            'can_delete': p.can_delete,
            'can_manage': p.can_manage
        })
    return jsonify(result)

@app.route('/api/folders/<int:folder_id>/permissions', methods=['POST'])
@jwt_required()
@permission_required('manage')
def update_permission(folder_id):
    data = request.json
    target_user_id = data.get('user_id')
    if not target_user_id:
        return jsonify({'msg': '缺少用户ID'}), 400
    # 不能修改自己的管理权限（防止锁死）
    if target_user_id == get_jwt_identity():
        return jsonify({'msg': '不能修改自己的权限'}), 403
    perm = Permission.query.filter_by(user_id=target_user_id, folder_id=folder_id).first()
    if not perm:
        perm = Permission(user_id=target_user_id, folder_id=folder_id)
    perm.can_read = data.get('can_read', False)
    perm.can_write = data.get('can_write', False)
    perm.can_delete = data.get('can_delete', False)
    perm.can_manage = data.get('can_manage', False)
    db.session.add(perm)
    db.session.commit()
    return jsonify({'msg': '权限更新成功'})

# -------------------- 启动 --------------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=False, host='0.0.0.0', port=5000)