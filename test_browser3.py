# -*- coding: utf-8 -*-
import sys, os, time, glob
sys.stdout.reconfigure(encoding='utf-8')

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

DOWNLOAD_DIR = os.path.abspath(r"C:\Users\hyw_j\Desktop\260523")

opts = Options()
opts.add_argument("--window-size=1100,900")
opts.add_argument("--disable-gpu")
opts.add_argument("--no-sandbox")
opts.add_argument("--disable-dev-shm-usage")
opts.set_capability("goog:loggingPrefs", {"browser": "ALL"})
opts.add_experimental_option("prefs", {
    "download.default_directory": DOWNLOAD_DIR,
    "download.prompt_for_download": False,
    "download.directory_upgrade": True,
    "safebrowsing.enabled": True,
})

driver = webdriver.Chrome(options=opts)
driver.set_script_timeout(120)  # async script 최대 120초

try:
    print("1. 앱 열기")
    driver.get("http://localhost:8080")
    time.sleep(1)

    # completions API 단독 테스트 (async script, 60초 타임아웃)
    print("2. completions API 직접 테스트 (최대 60초)...")
    result = driver.execute_async_script("""
        const done = arguments[arguments.length - 1];
        fetch('https://openrouter.ai/api/v1/chat/completions', {
            method: 'POST',
            headers: {
                'Authorization': 'Bearer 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',
                'Content-Type': 'application/json',
                'HTTP-Referer': 'http://localhost:8080',
                'X-Title': 'test'
            },
            body: JSON.stringify({
                model: 'openai/gpt-oss-20b:free',
                messages: [{role:'user', content:'안녕'}],
                max_tokens: 30
            })
        })
        .then(async r => {
            const text = await r.text();
            done('HTTP ' + r.status + ' | ' + text.slice(0, 300));
        })
        .catch(e => done('FETCH_ERR: ' + e.message));
    """)
    print(f"   응답: {result}")

    # 콘솔 로그
    logs = driver.get_log("browser")
    if logs:
        print("\n   콘솔 로그:")
        for e in logs:
            print(f"   [{e['level']}] {e['message'][:200]}")

    # HTTP 200이면 실제 앱 테스트 진행
    if result and result.startswith("HTTP 200"):
        print("\n3. 앱 분석 시작")
        inp = driver.find_element(By.ID, "product-input")
        inp.clear()
        inp.send_keys("삼성전자")
        driver.find_element(By.ID, "analyze-btn").click()

        print("   결과 대기 중 (최대 90초)...")
        # result-screen 또는 api-error 중 하나가 나타날 때까지 대기
        wait = WebDriverWait(driver, 90)
        wait.until(lambda d:
            d.find_element(By.ID, "result-screen").is_displayed() or
            d.find_element(By.ID, "api-error").get_attribute("class") and
            "visible" in d.find_element(By.ID, "api-error").get_attribute("class")
        )

        if driver.find_element(By.ID, "result-screen").is_displayed():
            print("   결과 화면 표시됨")
            driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_result.png"))

            # PNG 저장 버튼 클릭
            print("4. PNG 저장 버튼 클릭")
            save_btn = driver.find_element(By.ID, "save-btn")
            driver.execute_script("arguments[0].scrollIntoView(true);", save_btn)
            time.sleep(0.5)
            save_btn.click()

            print("   다운로드 대기 (30초)...")
            deadline = time.time() + 30
            downloaded = None
            while time.time() < deadline:
                matches = glob.glob(os.path.join(DOWNLOAD_DIR, "financial_analysis_*.png"))
                if matches:
                    downloaded = max(matches, key=os.path.getmtime)
                    if time.time() - os.path.getmtime(downloaded) < 10:
                        break
                time.sleep(1)

            if downloaded and time.time() - os.path.getmtime(downloaded) < 15:
                size = os.path.getsize(downloaded)
                print(f"\n[PASS] PNG 저장 성공: {os.path.basename(downloaded)} ({size:,} bytes)")
            else:
                print("\n[FAIL] PNG 파일 없음")
                for e in driver.get_log("browser"):
                    print(f"  콘솔: {e['message'][:200]}")
        else:
            err_text = driver.find_element(By.ID, "api-error").text
            print(f"   오류 메시지: {err_text[:200]}")
            driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_apierr.png"))
    else:
        print("   -> 브라우저에서 API 직접 호출 실패. 원인 확인 필요.")

except Exception as e:
    print(f"오류: {type(e).__name__}: {e}")
    try:
        driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_exc.png"))
    except Exception:
        pass
finally:
    driver.quit()
    print("\n브라우저 종료")
