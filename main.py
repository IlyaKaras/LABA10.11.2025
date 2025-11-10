from fastapi import FastAPI, Request, Form, UploadFile, File, Depends
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from passlib.hash import bcrypt
import csv, os, uuid
from datetime import datetime
from starlette.middleware import Middleware
from fastapi.responses import JSONResponse

APP_VERSION = "1.0.0"
AVATAR_FOLDER = 'sources/avatars'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key="your_secret_key")
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/avatars", StaticFiles(directory=AVATAR_FOLDER), name="avatars")
templates = Jinja2Templates(directory="templates")

active_sessions = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def log_action(username, action):
    role = 'admin' if username == 'admin' else 'user'
    with open('logs.csv', 'a', newline='', encoding='utf-8') as logfile:
        writer = csv.writer(logfile)
        writer.writerow([datetime.now().isoformat(), username, action, role])

def check_credentials(username, password):
    with open('users.csv', newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            if row['user'] == username and bcrypt.verify(password, row['password']):
                return row['avatar'], row['role']
    return None, None


def register_user(username, password, avatar_path):
    with open('users.csv', newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            if row['user'] == username:
                return False
    hashed_password = bcrypt.hash(password)
    with open('users.csv', 'a', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([username, hashed_password, avatar_path, 'user'])
    log_action(username, "регистрация")
    return True

@app.get("/", response_class=HTMLResponse)
async def root():
    return RedirectResponse("/login")

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    request.session.clear()
    return templates.TemplateResponse("login.html", {"request": request, "version": APP_VERSION})


@app.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    avatar, role = check_credentials(username, password)
    if avatar is not None:
        session_id = str(uuid.uuid4())
        request.session['username'] = username
        request.session['session_id'] = session_id
        request.session['avatar'] = avatar
        request.session['role'] = role
        active_sessions[username] = session_id
        log_action(username, "вход в аккаунт")
        response = RedirectResponse(f"/main/{username}", status_code=302)
        response.set_cookie("logged_in", "true", max_age=86400)
        return response
    return templates.TemplateResponse("login.html", {"request": request, "version": APP_VERSION, "error": "Неверный логин или пароль"})


@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    role = request.session.get("role")
    if role != "admin":
        return templates.TemplateResponse("register_blocked.html", {"request": request, "version": APP_VERSION})
    return templates.TemplateResponse("register.html", {"request": request, "version": APP_VERSION})

@app.post("/register")
async def register(request: Request, username: str = Form(...), password: str = Form(...), avatar: UploadFile = File(...)):
    admin = request.session.get("username")
    if not admin or admin != "admin":
        return templates.TemplateResponse("register_blocked.html", {"request": request, "version": APP_VERSION})

    if allowed_file(avatar.filename):
        filename = f"{username}_{avatar.filename}"
        full_path = os.path.join(AVATAR_FOLDER, filename)
        with open(full_path, "wb") as f:
            f.write(await avatar.read())
        relative_path = f"avatars/{filename}"
        if register_user(username, password, relative_path):
            return RedirectResponse(f"/register/{username}", status_code=302)
        return HTMLResponse("Пользователь уже существует", status_code=400)
    return HTMLResponse("Ошибка загрузки аватара", status_code=400)

@app.get("/register/{username}", response_class=HTMLResponse)
async def register_success(request: Request, username: str):
    return HTMLResponse(f"Регистрация успешна для {username}! <a href='/login'>Войти</a>")

@app.get("/main/{username}", response_class=HTMLResponse)
async def main_page(request: Request, username: str):
    current_user = request.session.get("username")
    session_id = request.session.get("session_id")
    if not current_user or active_sessions.get(current_user) != session_id:
        request.session.clear()
        return RedirectResponse("/login")
    avatar = request.session.get("avatar")
    log_action(current_user, "загрузка главной страницы")
    is_admin = current_user == "admin"
    message = f"Добро пожаловать, {username}! {'Это скрытая среда.' if is_admin else 'Обще доступная среда.'}"
    return templates.TemplateResponse("main.html", {
        "request": request,
        "message": message,
        "avatar_filename": avatar,
        "version": APP_VERSION,
        "is_admin": is_admin
    })

@app.post("/logout")
@app.get("/logout")
async def logout(request: Request):
    username = request.session.get("username")
    request.session.clear()
    active_sessions.pop(username, None)

    action_type = "автоматический выход" if request.query_params.get("auto") == "true" else "ручной выход"
    log_action(username, action_type)

    if request.query_params.get("auto") == "true":
        return JSONResponse({"message": "Вы были автоматически выведены из системы."})

    response = RedirectResponse("/login", status_code=302)
    response.delete_cookie("logged_in")
    return response

if not os.path.exists(AVATAR_FOLDER):
    os.makedirs(AVATAR_FOLDER)
if not os.path.exists("users.csv"):
    with open("users.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["user", "password", "avatar", "role"])
if not os.path.exists("logs.csv"):
    with open("logs.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "username", "action", "role"])
