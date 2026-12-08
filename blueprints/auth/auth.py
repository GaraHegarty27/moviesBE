from flask import Blueprint, request, make_response, jsonify
import jwt
import datetime
import bcrypt
import globals
from decorators import jwt_required

auth_bp = Blueprint("auth_bp", __name__)

blacklist = globals.db.blacklist
users = globals.db.users


@auth_bp.route('/api/v1.0/register', methods=['POST'])
def register():
    if 'name' in request.form and 'username' in request.form and 'password' in request.form and 'email' in request.form:
        if users.find_one({'username': request.form['username']}) is not None:
            return make_response(jsonify({'error': 'Username already taken'}), 409)
        new_user = {
            'name': request.form['name'],
            'username': request.form['username'],
            'password': bcrypt.hashpw(bytes(request.form['password'], 'UTF-8'), bcrypt.gensalt()),
            'email': request.form['email'],
            'admin': False
        }
        users.insert_one(new_user)
        return make_response(jsonify({'message': 'User registered'}), 201)
    else:
        return make_response(jsonify({'error': 'Missing Form Data'}), 404)


@auth_bp.route('/api/v1.0/login', methods=['GET'])
def login():
    auth = request.authorization
    if auth:
        user = users.find_one({'username': auth.username})
        if user is not None:
            if bcrypt.checkpw(bytes(auth.password, 'UTF-8'), user['password']):
                token = jwt.encode({
                    'user': auth.username,
                    'admin': user['admin'],
                    'exp': datetime.datetime.now(datetime.UTC) + datetime.timedelta(minutes=30)
                }, globals.secret_key, algorithm='HS256')
                return make_response(jsonify({'token': token}), 200)
            else:
                return make_response(jsonify({'message': 'Bad password'}), 401)
        else:
            return make_response(jsonify({'message': 'Bad username'}), 401)
    return make_response(jsonify({'message': 'Authentication required'}), 401)


@auth_bp.route('/api/v1.0/logout', methods=['GET'])
@jwt_required
def logout():
    token = request.headers['x-access-token']
    blacklist.insert_one({'token': token})
    return make_response(jsonify({'message': 'Logout successful'}), 200)