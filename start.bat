@echo off
chcp 65001 > nul
echo.
echo  관상 전문가 - 로컬 서버 시작
echo  ================================
echo.

:: 잠시 후 브라우저 열기 (서버 시작 대기)
start "" cmd /c "timeout /t 2 /nobreak > nul && start http://localhost:8080"

:: Python 3 시도
python --version > nul 2>&1
if %errorlevel% == 0 (
  echo  Python HTTP 서버를 시작합니다 (포트 8080)
  echo  브라우저가 자동으로 열립니다.
  echo  종료하려면 이 창에서 Ctrl+C 를 누르세요.
  echo.
  python -m http.server 8080
  goto :end
)

:: Python 3 (py 명령어) 시도
py --version > nul 2>&1
if %errorlevel% == 0 (
  echo  Python HTTP 서버를 시작합니다 (포트 8080)
  echo  브라우저가 자동으로 열립니다.
  echo  종료하려면 이 창에서 Ctrl+C 를 누르세요.
  echo.
  py -m http.server 8080
  goto :end
)

:: Node.js npx serve 시도
npx --version > nul 2>&1
if %errorlevel% == 0 (
  echo  Node.js serve 를 시작합니다 (포트 8080)
  echo  브라우저가 자동으로 열립니다.
  echo  종료하려면 이 창에서 Ctrl+C 를 누르세요.
  echo.
  npx serve . -p 8080 -s
  goto :end
)

:: 모두 실패
echo  [오류] Python 또는 Node.js 가 설치되어 있지 않습니다.
echo.
echo  해결 방법:
echo   1. https://www.python.org 에서 Python 설치 후 다시 실행
echo   2. 또는 VS Code 의 Live Server 확장 프로그램 사용
echo.
pause

:end
