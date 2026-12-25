# Kavyashala
A place where anyone can post Hindi and English writings.

## Put it on GitHub
Create a repository named `kavyashala` and upload `app.py`, `requirements.txt` and `README.md`.
The `.gitignore` file is already included in the zip.
Never put your admin password in the code.

## Make it public (PythonAnywhere free account)
1. Sign up, open a Bash console and run:
   `git clone https://github.com/iamishan2207-jpg/kavyashala.git`
2. Web tab: Add a new web app, choose Flask and a Python version.
   When asked for a path, accept the default (not your cloned file).
3. Web tab: open the WSGI configuration file, replace everything with this
   (use your PythonAnywhere username and your own long password):

       import os, sys
       os.environ["ADMIN_PASSWORD"] = "choose-a-long-password"
       sys.path.insert(0, "/home/YOURUSERNAME/kavyashala")
       from app import app as application

4. Press Reload. Your site is at YOURUSERNAME.pythonanywhere.com

The repository must be public for the clone command to work without signing in.
A free web app expires after 1 month unless you extend it on the Web tab.
