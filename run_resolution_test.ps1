# Runs the OpenCV demo at 3 resolutions, 20 s each. Stay in front of the camera.
foreach ($r in @(@(320,240), @(640,480), @(1280,720))) { .\run.ps1 opencv $r[0] $r[1] 20 }
