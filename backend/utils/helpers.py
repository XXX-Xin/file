from models import Permission, User

def check_permission(user, folder_id, action):
    if user.is_admin:
        return True
    perm = Permission.query.filter_by(user_id=user.id, folder_id=folder_id).first()
    if not perm:
        return False
    actions = {'read': 'can_read', 'write': 'can_write', 'delete': 'can_delete', 'manage': 'can_manage'}
    return getattr(perm, actions.get(action, ''), False)

def get_user_accessible_folders(user, action='read'):
    if user.is_admin:
        from models import Folder
        return [f.id for f in Folder.query.all()]
    perms = Permission.query.filter_by(user_id=user.id, **{f'can_{action}': True}).all()
    return [p.folder_id for p in perms]