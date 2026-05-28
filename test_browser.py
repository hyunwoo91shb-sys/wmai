# -*- coding: utf-8 -*-
import sys, os, time, glob
sys.stdout.reconfigure(encoding='utf-8')

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

DOWNLOAD_DIR = os.path.abspath(r"C:\Users\hyw_j\Desktop\260523")
URL = "http://localhost:8080"

opts = Options()
opts.add_experimental_option("prefs", {
    "download.default_directory": DOWNLOAD_DIR,
    "download.prompt_for_download": False,
    "download.directory_upgrade": True,
    "safebrowsing.enabled": True,
})
# headless 모드 해제 — 실제 화면 표시
# opts.add_argument("--headless=new")
opts.add_argument("--window-size=900,900")
opts.add_argument("--disable-gpu")
opts.add_argument("--no-sandbox")

driver = webdriver.Chrome(options=opts)
wait = WebDriverWait(driver, 90)

try:
    print("1. 앱 열기:", URL)
    driver.get(URL)
    time.sleep(2)

    print("2. 상품명 입력: KODEX 200")
    inp = wait.until(EC.presence_of_element_located((By.ID, "product-input")))
    inp.clear()
    inp.send_keys("KODEX 200")

    print("3. 분석하기 버튼 클릭")
    btn = driver.find_element(By.ID, "analyze-btn")
    btn.click()

    print("4. 결과 대기 중 (최대 90초)...")
    # 결과 화면이 나타날 때까지 대기
    result_screen = wait.until(
        EC.visibility_of_element_located((By.ID, "result-screen"))
    )
    print("   결과 화면 표시됨")

    # 도장(verdict) 텍스트 읽기
    time.sleep(1)
    try:
        stamp = driver.find_element(By.CSS_SELECTOR, ".stamp-text, #verdict-stamp, .verdict-stamp")
        print("   판정:", stamp.text)
    except Exception:
        pass

    # 스크린샷 (결과 확인용)
    driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_result.png"))
    print("   스크린샷 저장: screenshot_result.png")

    print("5. PNG 저장 버튼 클릭")
    save_btn = wait.until(EC.element_to_be_clickable((By.ID, "save-btn")))
    save_btn.click()

    print("6. 다운로드 완료 대기 (최대 30초)...")
    deadline = time.time() + 30
    downloaded = None
    while time.time() < deadline:
        # financial_analysis_*.png 파일 탐색
        matches = glob.glob(os.path.join(DOWNLOAD_DIR, "financial_analysis_*.png"))
        if matches:
            # 가장 최근 파일
            downloaded = max(matches, key=os.path.getmtime)
            break
        time.sleep(1)

    if downloaded:
        size = os.path.getsize(downloaded)
        print(f"   PNG 다운로드 성공: {os.path.basename(downloaded)} ({size:,} bytes)")
        print("\n[PASS] 버튼 클릭 -> PNG 저장 정상 작동")
    else:
        print("   PNG 파일을 찾지 못했습니다.")
        # 현재 폴더 png 목록
        all_png = glob.glob(os.path.join(DOWNLOAD_DIR, "*.png"))
        print("   폴더 내 PNG 파일:", [os.path.basename(p) for p in all_png])
        print("\n[FAIL] PNG 저장 실패")

    time.sleep(2)

except Exception as e:
    print(f"오류: {type(e).__name__}: {e}")
    driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_error.png"))
    print("오류 스크린샷: screenshot_error.png")

finally:
    driver.quit()
    print("브라우저 종료")
