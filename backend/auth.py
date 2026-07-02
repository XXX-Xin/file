from flask import request, jsonify
from functools import wraps
import jwt
import os
from models import User

def jwt_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token or not token.startswith('Bearer '):
            return jsonify(msg='Missing or invalid token'), 401
        token = token.split(' ')[1]
        try:
            payload = jwt.decode(token, os.getenv('JWT_SECRET_KEY'), algorithms=['HS256'])
            user_id = payload['user_id']
            # 可添加用户查询验证
            user = User.query.get(user_id)
            if not user:
                return jsonify(msg='User not found'), 401
            kwargs['current_user'] = user
        except jwt.ExpiredSignatureError:
            return jsonify(msg='Token expired'), 401
        except jwt.InvalidTokenError:
            return jsonify(msg='Invalid token'), 401
        return f(*args, **kwargs)
    return decorated

def create_token(user_id):
    import jwt, datetime, os
    payload = {
        'user_id': user_id,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(days=1)
    }
    return jwt.encode(payload, os.getenv('JWT_SECRET_KEY'), algorithm='HS256')