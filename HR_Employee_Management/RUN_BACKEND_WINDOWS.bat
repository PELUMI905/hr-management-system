@echo off
cd /d "%~dp0backend"
py -m venv venv
call venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py makemigrations hr
python manage.py migrate
python manage.py runserver
pause
