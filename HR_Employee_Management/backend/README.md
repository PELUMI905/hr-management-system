# HR & Employee Management API

## Backend setup (Windows PowerShell)
```powershell
cd backend
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py makemigrations hr
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
API: `http://127.0.0.1:8000/api/`  
Admin: `http://127.0.0.1:8000/admin/`

## Authentication
Register an ordinary account with `POST /api/auth/register/`, then log in with
`POST /api/auth/login/` using `{"username":"...","password":"..."}`. Send
`Authorization: Bearer <access>` on protected requests. Registration always creates
an EMPLOYEE. Create HR/MANAGER/ADMIN accounts using Django Admin or a trusted
superuser; never expose role assignment in public registration.

## Employee creation
HR/Admin: `POST /api/employees/`. Include employee fields plus `username` and
`password` to create the linked login. Example:
```json
{"username":"john","password":"StrongPass123!","employee_number":"EMP001",
"first_name":"John","last_name":"Doe","email":"john@example.com","department":1,
"job_title":"Developer","employment_date":"2026-01-15","employment_type":"FULL_TIME",
"basic_salary":"250000.00"}
```

## Important routes
- Departments: `/api/departments/`
- Employees: `/api/employees/`
- Attendance: `/api/attendance/clock-in/`, `/clock-out/`, `/my-history/`, `/summary/`
- Leave: `/api/leaves/`, `/<id>/approve/`, `/<id>/reject/`, `/<id>/cancel/`
- Payroll: `/api/payroll/`, `/<id>/mark-paid/`, `/my-history/`
- Dashboard: `/api/dashboard/?month=11&year=2026`

Router actions use underscores in route names (e.g. `clock_in`, `my_history`) by default.
DRF routers may also expose hyphenated action paths depending on router configuration; use the route list from `/api/` to confirm.

## Testing
```powershell
python manage.py test
```

## Notes
- Logout is stateless JWT logout: the client must discard its access and refresh tokens.
- Attendance records use the server's Africa/Lagos date/time.
- The starter project uses SQLite for local development. Change SECRET_KEY, DEBUG,
  ALLOWED_HOSTS, CORS and database settings before deployment.
- For real use, add throttling, audit logs, stronger account lifecycle handling,
  and a refresh-token blacklist if server-side JWT revocation is required.
