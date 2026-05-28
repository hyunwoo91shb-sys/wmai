# -*- coding: utf-8 -*-
import sys, os, time, glob
sys.stdout.reconfigure(encoding='utf-8')

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

DOWNLOAD_DIR = os.path.abspath(r"C:\Users\hyw_j\Desktop\260523")
API_KEY = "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"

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
driver.set_script_timeout(30)

try:
    # ── 1단계: 어느 모델이 살아있는지 별도 탭에서 확인 ──
    print("=== 모델 상태 확인 ===")
    driver.get("about:blank")
    working_model = None
    for mid in ["moonshotai/kimi-k2.6:free", "openai/gpt-oss-120b:free",
                "z-ai/glm-4.5-air:free", "openai/gpt-oss-20b:free"]:
        print(f"  {mid} ...", end=" ", flush=True)
        try:
            res = driver.execute_async_script("""
                const [model, key, done] = arguments;
                const ctrl = new AbortController();
                setTimeout(() => ctrl.abort(), 15000);
                fetch('https://openrouter.ai/api/v1/chat/completions', {
                    method: 'POST',
                    headers: {'Authorization':'Bearer '+key,'Content-Type':'application/json','HTTP-Referer':'http://localhost:8080'},
                    signal: ctrl.signal,
                    body: JSON.stringify({model:model, messages:[{role:'user',content:'hi'}], max_tokens:5})
                }).then(r=>done(''+r.status)).catch(e=>done('ERR'));
            """, mid, API_KEY)
            print(res)
            if res == "200":
                working_model = mid
                break
        except Exception:
            print("TIMEOUT")

    if not working_model:
        print("현재 사용 가능한 모델 없음. 잠시 후 재시도 필요.")
        sys.exit(1)

    print(f"\n사용 모델: {working_model}")

    # ── 2단계: 앱 새로 로드 (깨끗한 상태) ──
    print("\n=== 앱 로드 ===")
    driver.get("http://localhost:8080")
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "product-input"))
    )
    time.sleep(1)

    # loading-overlay 강제 숨김 (이전 상태 잔재 제거)
    driver.execute_script("""
        const ol = document.getElementById('loading-overlay');
        if (ol) ol.classList.remove('active');
        const btn = document.getElementById('analyze-btn');
        if (btn) btn.disabled = false;
    """)

    # 이전 png 목록 스냅샷
    before = set(glob.glob(os.path.join(DOWNLOAD_DIR, "financial_analysis_*.png")))

    # ── 3단계: 상품명 입력 & 분석 ──
    print("=== 분석 시작: 삼성전자 ===")
    inp = driver.find_element(By.ID, "product-input")
    inp.clear()
    inp.send_keys("삼성전자")

    # JS로 직접 클릭 (overlay 차단 우회)
    driver.execute_script("document.getElementById('analyze-btn').click();")
    print("  '분석하기' 클릭. 결과 대기 중 (최대 90초)...")

    # result-screen이 표시될 때까지 폴링
    deadline = time.time() + 90
    result_ok = False
    while time.time() < deadline:
        displayed = driver.execute_script(
            "return document.getElementById('result-screen').offsetParent !== null;"
        )
        if displayed:
            result_ok = True
            break
        time.sleep(2)

    if not result_ok:
        # 에러 메시지 확인
        err_txt = driver.execute_script(
            "return document.getElementById('api-error').innerText;"
        )
        print(f"  API 오류 메시지:\n{err_txt}")
        driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_fail.png"))
        for e in driver.get_log("browser"):
            if e["level"] != "INFO":
                print(f"  [{e['level']}] {e['message'][:200]}")
        sys.exit(1)

    print("  결과 화면 표시됨!")
    driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_result.png"))

    # 판정 읽기
    verdict = driver.execute_script("""
        const el = document.querySelector('.stamp-text') ||
                   document.querySelector('[class*="stamp"]');
        return el ? el.innerText : '?';
    """)
    print(f"  판정: {verdict}")

    # ── 4단계: PNG 저장 버튼 클릭 ──
    print("\n=== PNG 저장 버튼 클릭 ===")
    driver.execute_script(
        "document.getElementById('save-btn').scrollIntoView(true);"
    )
    time.sleep(0.5)
    driver.execute_script("document.getElementById('save-btn').click();")

    print("  다운로드 대기 (30초)...")
    deadline2 = time.time() + 30
    downloaded = None
    while time.time() < deadline2:
        after = set(glob.glob(os.path.join(DOWNLOAD_DIR, "financial_analysis_*.png")))
        new_files = after - before
        if new_files:
            newest = max(new_files, key=os.path.getmtime)
            if time.time() - os.path.getmtime(newest) < 20:
                downloaded = newest
                break
        time.sleep(1)

    if downloaded:
        size = os.path.getsize(downloaded)
        print(f"\n[PASS] PNG 저장 성공!")
        print(f"  파일명: {os.path.basename(downloaded)}")
        print(f"  크기:   {size:,} bytes")
        # 최종 스크린샷
        driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_final.png"))
    else:
        # alert 처리
        try:
            alert_txt = driver.switch_to.alert.text
            print(f"[FAIL] alert: {alert_txt}")
            driver.switch_to.alert.accept()
        except Exception:
            pass
        for e in driver.get_log("browser"):
            if e["level"] != "INFO":
                print(f"  [{e['level']}] {e['message'][:200]}")
        print("\n[FAIL] PNG 파일 생성되지 않음")

except Exception as e:
    print(f"예외: {type(e).__name__}: {e}")
    try:
        driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_exc.png"))
    except Exception:
        pass
finally:
    driver.quit()
    print("\n브라우저 종료")
