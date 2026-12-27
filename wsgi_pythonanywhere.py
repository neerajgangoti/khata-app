"""Paste this into the WSGI configuration file on PythonAnywhere.

Change YOUR-USERNAME first.
"""
import os
import sys

project = "/home/YOUR-USERNAME/khata-app"
sys.path.insert(0, project)
os.environ["KHATA_HTTPS"] = "1"  # send the sign-in cookie over HTTPS only

from app import app as application  # noqa: E402,F401
