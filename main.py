from flask import Flask, render_template, request, redirect, session, url_for, send_from_directory
import csv, os
from werkzeug.utils import secure_filename

app = Flask(__name__, static_folder='static')

AVATAR_FOLDER = 'sources/avatars'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = AVATAR_FOLDER

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def check_credentials(username, password):
    with open('users.csv', newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            if row['user'] == username and row['password'] == password:
                session['avatar'] = row['avatar']
                return True
    return False

def is_admin(username):
    return username == 'admin'

def register_user(username, password, avatar_path):
    with open('users.csv', newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            if row['user'] == username:
                return False 
    with open('users.csv', 'a', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([username, password, avatar_path])
    return True

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = request.form['username']
        pwd = request.form['password']
        if check_credentials(user, pwd):
            session['username'] = user
            return redirect('/main')
        else:
            return "Неверный логин или пароль"
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user = request.form['username']
        pwd = request.form['password']
        file = request.files['avatar']
        if file and allowed_file(file.filename):
            filename = secure_filename(f"{user}_{file.filename}")
            full_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(full_path)
            relative_path = f"avatars/{filename}"
            if register_user(user, pwd, relative_path):
                return f"Регистрация успешна! <a href='/'>Войти</a><br><img src='/avatars/{filename}' width='100'>"
            else:
                return "Пользователь уже существует"
        else:
            return "Ошибка загрузки аватара"
    return render_template('register.html')

@app.route('/main')
def main():
    username = session.get('username')
    avatar = session.get('avatar')
    if not username:
        return redirect('/')
    if is_admin(username):
        message = f"Добро пожаловать, {username}! Это скрытая среда."
    else:
        message = f"Добро пожаловать, {username}! Обще доступная среда."
    return render_template('main.html', message=message, avatar_filename=avatar)

@app.route('/avatars/<filename>')
def avatar(filename):
    return send_from_directory('sources/avatars', filename)

if __name__ == '__main__':
    os.makedirs(AVATAR_FOLDER, exist_ok=True)
    if not os.path.exists('users.csv'):
        with open('users.csv', 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['user', 'password', 'avatar'])
    app.run(debug=True)
