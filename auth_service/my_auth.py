from flask import Flask, jsonify, request, abort
from flask_jwt_extended import JWTManager, jwt_required, get_jwt_identity, create_access_token
from flask_sqlalchemy import SQLAlchemy 

my_auth = Flask('my_auth')
##########################################################################################################
#   Using sqlite as a placeholder for now                                                              ##
#  'This service maintains its own database, where it stores all user-related information.'            ##
#  'For the user database, a simple relational database can be utilized, or you can re-use the DDS'    ##
#   pg.4 vsam                                                                                          ##
#   Not sure if we need to set up etcd in the future                                                   ##
#   keep in mind that etcd works with key-value pairs while sqlite is not                              ##
#   so there might be changes needed                                                                   ##
##########################################################################################################
db_path = "/data/auth/test.db"
my_auth.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite://{db_path}'
my_auth.config['JWT_SECRET_KEY'] = 'super_secret_key'

db = SQLAlchemy(my_auth)
jwt = JWTManager(my_auth)


# User model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(80), nullable=False)
    role = db.Column(db.String(80), nullable=False)  # 'plain ' or 'admin'


# Every time db is created it deletes the previous one
# Should be changed in the future
def create_tables():
    with my_auth.app_context():
        # db.drop_all()
        db.create_all()

        # first admin user, can edit plain users and turn them into admins
        admin_user = User(username='Admin1', email='admin@tuc.gr', password='admin123', role='admin')
        user = User(username='user1', email='user@tuc.gr', password='123', role='plain')
        db.session.add(admin_user)
        db.session.add(user)
        db.session.commit()


# what happens if 2 users try to access at the same time
# Register route
# POST: to submit data to be processed to the server. (https://www.geeksforgeeks.org/flask-http-method/)
@my_auth.route('/register', methods=['POST'])
@jwt_required()
def register():
    current_user = get_jwt_identity()
    if current_user['role'] != 'admin':
        return abort(403, description='Admin access required.')

    data = request.get_json()

    # Check if the username or email already exists
    if User.query.filter_by(username=data['username']).first():
        return abort(403, description='Username already exists.')
    if User.query.filter_by(email=data['email']).first():
        return abort(403, description='Email already exists.')

    # could and probably should hash password for added protection
    new_user = User(username=data['username'], email=data['email'], password=data['password'], role=data['role'])
    db.session.add(new_user)
    db.session.commit()
    return jsonify({'message': 'User registered successfully.'})


# Login route
@my_auth.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    print(f"Data in auth {data}")
    user = User.query.filter_by(username=data['username']).first()
    if not user or (user.password != data['password']):
        return abort(401, description="Could not verify.")
    else:
        access_token = create_access_token(
            identity={'id': user.id, 'username': user.username, 'email': user.email, 'role': user.role})
        return jsonify({'token': access_token})


# Get user route
# GET: to request data from the server.
@my_auth.route('/user', methods=['GET'])
@jwt_required()
def get_user():
    current_user = get_jwt_identity()
    return jsonify(current_user)


# Edit user route
@my_auth.route('/edit_user', methods=['POST'])
@jwt_required()
def edit_user():
    user_to_edit, data = try_get_user()
    user_to_edit.role = 'admin' if user_to_edit.role == 'plain' else 'plain'
    db.session.commit()

    return jsonify({'message': f"User with id {data['id']} role changed."})


@my_auth.route('/delete_user', methods=['DELETE'])
@jwt_required()
def delete_user():
    user_to_delete, data = try_get_user()
    db.session.delete(user_to_delete)
    db.session.commit()

    return jsonify({'message': f"User {data['id']} deleted successfully."})


def try_get_user():
    current_user = get_jwt_identity()
    if current_user['role'] != 'admin':
        return abort(403, description='Admin access required.')

    data = request.get_json()
    user = User.query.filter_by(id=data['id']).first()
    if not user:
        return abort(404, description='User not found.')

    return user, data


@my_auth.route('/users', methods=['GET'])
@jwt_required()
def get_all_users():
    current_user = get_jwt_identity()
    if current_user['role'] != 'admin':
        return abort(403, description='Admin access required.')

    users = User.query.all()

    users_list = [{'id': user.id, 'username': user.username, 'email': user.email, 'role': user.role} for user in users]
    return jsonify(users_list)

def main():
    create_tables()
    print(f"Creating database at : {db_path}")
    my_auth.run(host="0.0.0.0", port=19929, debug=True)

if __name__ == '__main__':
    main()
