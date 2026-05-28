# -*- coding: utf-8 -*-
import sys, os, time, json
sys.stdout.reconfigure(encoding='utf-8')

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

DOWNLOAD_DIR = os.path.abspath(r"C:\Users\hyw_j\Desktop\260523")

opts = Options()
opts.add_argument("--window-size=1000,900")
opts.add_argument("--disable-gpu")
opts.add_argument("--no-sandbox")
opts.add_argument("--disable-dev-shm-usage")
# 콘솔 로그 캡처
opts.set_capability("goog:loggingPrefs", {"browser": "ALL"})
opts.add_experimental_option("prefs", {
    "download.default_directory": DOWNLOAD_DIR,
    "download.prompt_for_download": False,
})

driver = webdriver.Chrome(options=opts)
wait = WebDriverWait(driver, 10)

try:
    # 1. 먼저 Chrome이 외부 API에 접근 가능한지 테스트
    print("=== fetch 접근 테스트 ===")
    driver.get("http://localhost:8080")
    time.sleep(1)

    result = driver.execute_script("""
        return new Promise((resolve) => {
            fetch('https://openrouter.ai/api/v1/models', {
                headers: { 'Authorization': 'Bearer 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' }
            })
            .then(r => resolve('HTTP ' + r.status))
            .catch(e => resolve('ERR: ' + e.message));
        });
    """)
    print(f"OpenRouter 접근: {result}")

    # 2. 실제 분석 요청 테스트 (단일 모델)
    print("\n=== 단일 모델 fetch 테스트 ===")
    payload = {
        "model": "openai/gpt-oss-20b:free",
        "messages": [
            {"role": "user", "content": "한국어로 안녕하세요 라고만 답하세요."}
        ],
        "max_tokens": 50
    }
    result2 = driver.execute_script("""
        const payload = arguments[0];
        return new Promise((resolve) => {
            fetch('https://openrouter.ai/api/v1/chat/completions', {
                method: 'POST',
                headers: {
                    'Authorization': 'Bearer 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',
                    'Content-Type': 'application/json',
                    'HTTP-Referer': 'http://localhost:8080',
                    'X-Title': 'test'
                },
                body: JSON.stringify(payload)
            })
            .then(async r => {
                const text = await r.text();
                return 'HTTP ' + r.status + ' | ' + text.slice(0, 200);
            })
            .catch(e => 'FETCH_ERR: ' + e.message + ' | type=' + e.name);
        });
    """, payload)
    print(f"API 응답: {result2}")

    # 3. 콘솔 로그 출력
    print("\n=== 브라우저 콘솔 로그 ===")
    for entry in driver.get_log("browser"):
        print(f"  [{entry['level']}] {entry['message'][:200]}")

except Exception as e:
    print(f"오류: {type(e).__name__}: {e}")
    driver.save_screenshot(os.path.join(DOWNLOAD_DIR, "screenshot_debug.png"))
finally:
    driver.quit()
    print("\n브라우저 종료")
