# -*- coding: utf-8 -*-
import sys, os, time, glob
sys.stdout.reconfigure(encoding='utf-8')

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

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

API_KEY = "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"

MODELS_TO_TRY = [
    "moonshotai/kimi-k2.6:free",
    "openai/gpt-oss-120b:free",
    "z-ai/glm-4.5-air:free",
    "openai/gpt-oss-20b:free",
]

driver = webdriver.Chrome(options=opts)
driver.set_script_timeout(90)

try:
    driver.get("http://localhost:8080")
    time.sleep(1)

    # 어느 모델이 지금 응답하는지 확인
    print("=== 현재 사용 가능한 모델 탐색 ===")
    working_model = None
    for mid in MODELS_TO_TRY:
        print(f"  테스트: {mid} ...", end=" ", flush=True)
        try:
            res = driver.execute_async_script("""
                const [model, key, done] = arguments;
                const ctrl = new AbortController();
                setTimeout(() => ctrl.abort(), 20000);
                fetch('https://openrouter.ai/api/v1/chat/completions', {
                    method: 'POST',
                    headers: {
                        'Authorization': 'Bearer ' + key,
                        'Content-Type': 'application/json',
                        'HTTP-Referer': 'http://localhost:8080'
                    },
                    signal: ctrl.signal,
                    body: JSON.stringify({model: model, messages:[{role:'user',content:'hi'}], max_tokens:10})
                })
                .then(r => done('HTTP ' + r.status))
                .catch(e => done('ERR:' + e.message));
            """, mid, API_KEY)
            print(res)
            if res == "HTTP 200":
                working_model = mid
                break
        except Exception as e:
            print(f"TIMEOUT/ERR: {e}")

    if not working_model:
        print("\n현재 사용 가능한 무료 모델 없음. 잠시 후 재시도 필요.")
        driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_nomodel.png"))
    else:
        print(f"\n사용 가능한 모델: {working_model}")
        print("\n=== 앱에서 분석 테스트 ===")

        # 이전 png 목록 기록
        before = set(glob.glob(os.path.join(DOWNLOAD_DIR, "financial_analysis_*.png")))

        inp = driver.find_element(By.ID, "product-input")
        inp.clear()
        inp.send_keys("삼성전자")
        driver.find_element(By.ID, "analyze-btn").click()
        print("  '분석하기' 클릭 완료. 결과 대기 중 (최대 90초)...")

        # result-screen이 보일 때까지 대기
        deadline = time.time() + 90
        result_ok = False
        while time.time() < deadline:
            try:
                rs = driver.find_element(By.ID, "result-screen")
                if rs.is_displayed():
                    result_ok = True
                    break
            except Exception:
                pass
            time.sleep(1)

        if result_ok:
            print("  결과 화면 표시됨!")
            driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_result.png"))

            print("  PNG 저장 버튼 클릭...")
            save_btn = driver.find_element(By.ID, "save-btn")
            driver.execute_script("arguments[0].scrollIntoView(true);", save_btn)
            time.sleep(0.5)
            save_btn.click()

            print("  다운로드 대기 (30초)...")
            deadline2 = time.time() + 30
            downloaded = None
            while time.time() < deadline2:
                after = set(glob.glob(os.path.join(DOWNLOAD_DIR, "financial_analysis_*.png")))
                new_files = after - before
                if new_files:
                    downloaded = max(new_files, key=os.path.getmtime)
                    break
                time.sleep(1)

            if downloaded:
                size = os.path.getsize(downloaded)
                print(f"\n[PASS] PNG 저장 성공!")
                print(f"  파일: {os.path.basename(downloaded)}")
                print(f"  크기: {size:,} bytes")
            else:
                # alert 확인
                try:
                    alert = driver.switch_to.alert
                    print(f"\n[FAIL] alert 발생: {alert.text}")
                    alert.accept()
                except Exception:
                    pass
                # 콘솔 로그
                for e in driver.get_log("browser"):
                    if e["level"] != "INFO":
                        print(f"  [{e['level']}] {e['message'][:200]}")
                print("\n[FAIL] PNG 파일 생성되지 않음")
        else:
            err_el = driver.find_element(By.ID, "api-error")
            print(f"  오류: {err_el.text[:300]}")
            driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_apierr.png"))

except Exception as e:
    print(f"예외: {type(e).__name__}: {e}")
    try:
        driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_exc.png"))
    except Exception:
        pass
finally:
    driver.quit()
    print("\n브라우저 종료")
