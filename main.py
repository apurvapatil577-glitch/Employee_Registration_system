from fastapi import FastAPI, Request,Form,File,UploadFile
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles 

import shutil
import os

import mysql.connector

app = FastAPI()

app.mount(
    "/uploads",
    StaticFiles(directory="uploads"),
    name="uploads"
)

templates = Jinja2Templates(directory="templates")

conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root@1234",
    database="employee_management1"
)

cursor = conn.cursor()

os.makedirs("uploads/photos", exist_ok=True)
os.makedirs("uploads/resumes", exist_ok=True)
os.makedirs("uploads/videos", exist_ok=True)

@app.get("/")
def login(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="login.html"
    )

@app.post("/login")
def check_login(
    username: str = Form(...),
    password: str = Form(...)
):

    if username == "admin" and password == "admin123":

        return RedirectResponse(
            url="/dashboard",
            status_code=303
        )

    return {"error": "Invalid Username or Password"}


@app.get("/dashboard")
def dashboard(request: Request):

    cursor.execute("SELECT COUNT(*) FROM employees")
    total_employees = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM employees WHERE gender='Male'")
    male_employees = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM employees WHERE gender='Female'")
    female_employees = cursor.fetchone()[0]

    cursor.execute("SELECT * FROM employees")
    employees = cursor.fetchall()

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "request": request,
            "total_employees": total_employees,
            "male_employees": male_employees,
            "female_employees": female_employees,
            "employees": employees
        }
    )



@app.get("/employees")
def employees(request: Request):

    cursor.execute("SELECT * FROM employees")

    employees = cursor.fetchall()

    return templates.TemplateResponse(
        request=request,
        name="employees.html",
        context={
            "request": request,
            "employees": employees
        }
    )

@app.get("/register")
def register(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="register.html"
    )

from typing import List

@app.post("/save")
async def save_employee(

    username: str = Form(...),
    passw: str = Form(..., alias="pass"),

    fname: str = Form(...),
    mname: str = Form(...),
    lname: str = Form(...),

    bdate: str = Form(...),
    email: str = Form(...),
    number: str = Form(...),

    gender: str = Form(...),

    local_address: str = Form(...),
    permanent_address: str = Form(...),

    skills: List[str] = Form([]),

    photo: UploadFile = File(...),
    resume: UploadFile = File(...),
    video: UploadFile = File(...)
):
    
        # PHOTO VALIDATION
    if not photo.filename.lower().endswith((".jpg", ".jpeg", ".png")):
        return {"error": "Only JPG, JPEG, PNG allowed"}

    # RESUME VALIDATION
    if not resume.filename.lower().endswith(".pdf"):
        return {"error": "Only PDF allowed"}

    resume_content = await resume.read()

    if len(resume_content) > 1024 * 1024:
        return {"error": "Resume size must be under 1 MB"}

    await resume.seek(0)

    # VIDEO  
    if not video.filename.lower().endswith(".mp4"):
        return {"error": "Only MP4 video allowed"}

    # FILE PATHS
    photo_path = f"uploads/photos/{photo.filename}"
    resume_path = f"uploads/resumes/{resume.filename}"
    video_path = f"uploads/videos/{video.filename}"

    # SAVE FILES
    with open(photo_path, "wb") as buffer:
        shutil.copyfileobj(photo.file, buffer)

    with open(resume_path, "wb") as buffer:
        shutil.copyfileobj(resume.file, buffer)

    with open(video_path, "wb") as buffer:
        shutil.copyfileobj(video.file, buffer)
    
    cursor.execute(
    """
    INSERT INTO employees
(
    username,
    password,
    first_name,
    middle_name,
    last_name,
    dob,
    email,
    phone,
    gender,
    local_address,
    permanent_address,
    photo,
    resume,
    video
)
VALUES
(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """,
    (
        username,
        passw,
        fname,
        mname,
        lname,
        bdate,
        email,
        number,
        gender,
        local_address,
        permanent_address,
        photo_path,
        resume_path,
        video_path
     )
        )

    conn.commit()

    return RedirectResponse(
    url="/employees",
    status_code=303
)

@app.get("/delete/{id}")
def delete_employee(id: int):

    cursor.execute(
        "DELETE FROM employees WHERE id=%s",
        (id,)
    )

    conn.commit()

    return RedirectResponse(
        url="/dashboard",
        status_code=303
    ) 

@app.get("/employee/{id}")
def view_employee(id: int, request: Request):

    cursor.execute(
        "SELECT * FROM employees WHERE id=%s",
        (id,)
    )

    employee = cursor.fetchone()

    return templates.TemplateResponse(
        request=request,
        name="view_employee.html",
        context={
            "request": request,
            "employee": employee
        }
    )

@app.get("/edit/{id}")
def edit_employee(id: int, request: Request):

    cursor.execute(
        "SELECT * FROM employees WHERE id=%s",
        (id,)
    )

    employee = cursor.fetchone()

    return templates.TemplateResponse(
        request=request,
        name="edit_employee.html",
        context={
            "request": request,
            "employee": employee
        }
    )

@app.post("/update/{id}")
def update_employee(
    id: int,
    username: str = Form(...),
    fname: str = Form(...),
    mname: str = Form(...),
    lname: str = Form(...)
):

    cursor.execute(
        """
        UPDATE employees
        SET
            username=%s,
            first_name=%s,
            middle_name=%s,
            last_name=%s
        WHERE id=%s
        """,
        (
            username,
            fname,
            mname,
            lname,
            id
        )
    )

    conn.commit()

    return RedirectResponse(
        url="/dashboard",
        status_code=303
    )