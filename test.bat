@echo off
echo Running BugFlow Automated Test Suite...
python -m unittest tests/test_bugflow.py -v
pause
