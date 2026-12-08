ASYNC CONTROLLER HEALTH OVERLAY v1

Files:
  native/jaka_servo_worker/main.cpp
  tests/test_native_jaka_servo_worker.py
  apply_and_verify.sh

Expected Thor verification:
  bash apply_and_verify.sh /home/user01/projects/jaka-edg8ms-capture-validated-20261126

Equivalent manual build:
  cmake -S native/jaka_servo_worker -B <cache>/async-health-build
  cmake --build <cache>/async-health-build -j2
  JAKA_SERVO_WORKER=<cache>/async-health-build/jaka_servo_worker \
    PYTHONPATH=src .venv/bin/python -m pytest -q \
    tests/test_native_jaka_servo_worker.py

The monitor runs only get_robot_status_simple() in the background.
Collision/E-stop classification runs on the control thread only after an alarm.
A stale snapshot is a hard stop.
