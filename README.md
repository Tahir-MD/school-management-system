# AL HABIB Public School Thul, School Management System

This is a web app built with Streamlit for AL HABIB Public School Thul. It has three separate roles, admin, teacher, and student, each with their own login and their own set of pages.

## What the admin can do

The admin can add and remove teachers, add and remove students, create classes and assign a class teacher, manage fee records for each student, build the class timetable, and view all attendance and grade records across the whole school.

## What a teacher can do

A teacher can see which class they are the class teacher of, mark daily attendance for any class, enter grades for any student, and view their own personal timetable.

## What a student can do

A student can view their own attendance history and overall attendance percentage, view their own grades, view their own fee records, and view their own class timetable.

## Files in this project

app.py is the main application file that runs the whole system.
database.py sets up the database tables and creates the first admin account automatically.
auth.py handles login, logout, and checking who is logged in.
requirements.txt lists the packages needed to run the app.
The .streamlit folder holds the color theme for the app.

## Running it on your own computer

Open a terminal in this folder and run these two commands one at a time.

```
pip install -r requirements.txt
streamlit run app.py
```

A browser tab will open with the app running. The first time it runs, it will create a file called school.db which holds all the data. This file should not be deleted once you start adding real students and teachers.

## The first login

When the app runs for the first time, it creates one admin account automatically.

Username: admin
Password: admin123

Please log in and think about changing this password by editing the database directly, or ask me later and I can add a change password page for you.

## Putting this on GitHub

Create a new repository on your GitHub account, then run these commands from inside this folder, replacing the last line with your own repository web address.

```
git init
git add .
git commit -m "First version of AL HABIB Public School Thul management system"
git branch -M main
git remote add origin https://github.com/Tahir-MD/YOUR-REPOSITORY-NAME.git
git push -u origin main
```

## Putting this online with Streamlit Community Cloud

Go to share.streamlit.io and sign in with your GitHub account. Choose New app, then pick the repository you just pushed. Set the main file path to app.py, then click Deploy. Streamlit Community Cloud will read requirements.txt on its own and install everything it needs. After a minute or two, your school will have a public web address that anyone can open in a browser.

## A note about the database on Streamlit Community Cloud

The free version of Streamlit Community Cloud does not keep the school.db file permanently between deployments. This means that if the app restarts or you push a new update, the data you entered could be reset. This is fine for showing the project or for a demonstration, but if you plan to use this for real school records every day, it would be better to move to a proper hosted database later such as Postgres on a service like Supabase or Neon. I am happy to help you make that change whenever you are ready for it.
