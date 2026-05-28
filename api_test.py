# -*- coding: utf-8 -*-
import sys, json, base64, http.client, ssl
from io import BytesIO
sys.stdout.reconfigure(encoding='utf-8')

# .env 파일에서 API 키 읽기
env = {}
with open(".env", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line and "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()

OPENROUTER_KEY = env.get("OPENROUTER_API_KEY", "")
print(f"API 키 로드 완료: {OPENROUTER_KEY[:20]}...")
print()

def call_openrouter(payload, label):
    print("=" * 60)
    print(f"[테스트] {label}")
    print("=" * 60)
    body_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    ctx = ssl._create_unverified_context()
    conn = http.client.HTTPSConnection("openrouter.ai", context=ctx, timeout=60)
    try:
        conn.request(
            "POST",
            "/api/v1/chat/completions",
            body=body_bytes,
            headers={
                "Authorization": f"Bearer {OPENROUTER_KEY}",
                "Content-Type": "application/json; charset=utf-8",
                "HTTP-Referer": "http://localhost:8080",
                "X-Title": "gwansang",
                "Content-Length": str(len(body_bytes)),
            }
        )
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8")
        data = json.loads(raw)

        if resp.status != 200:
            err = data.get("error", {})
            code = err.get("code", resp.status)
            meta = err.get("metadata", {}).get("raw") or err.get("message", "")
            print(f"HTTP : {resp.status} 오류")
            print(f"코드 : {code}")
            print(f"내용 : {meta[:400]}")
            return None

        msg = data["choices"][0]["message"]
        content   = msg.get("content") or ""
        reasoning = msg.get("reasoning") or ""
        rd_list   = msg.get("reasoning_details") or []
        rd_text   = " ".join(d.get("text", "") for d in rd_list if d.get("text"))

        usage = data.get("usage", {})
        print(f"HTTP      : {resp.status} OK")
        print(f"모델      : {data.get('model')}")
        print(f"프로바이더: {data.get('provider')}")
        print(f"토큰      : 입력={usage.get('prompt_tokens')} / 출력={usage.get('completion_tokens')}")
        print(f"비용      : ${usage.get('cost', 0):.6f}")
        print()
        print(f"[content 필드]")
        print(content[:600] if content else "(null 또는 빈값)")
        if reasoning:
            print()
            print(f"[reasoning 필드 - 전체 {len(reasoning)}자]")
            print(reasoning)
        if rd_text:
            print()
            print(f"[reasoning_details - 전체 {len(rd_text)}자]")
            print(rd_text)
        # 전체 응답 파일 저장
        with open("api_last_response.json", "w", encoding="utf-8") as fout:
            json.dump(data, fout, ensure_ascii=False, indent=2)
        return data
    except Exception as e:
        print(f"오류 발생: {type(e).__name__}: {e}")
        return None
    finally:
        conn.close()
        print()

# ══════════════════════════════════════════════
# 테스트 1: deepseek/deepseek-v4-flash:free (텍스트)
# ══════════════════════════════════════════════
text_payload = {
    "model": "deepseek/deepseek-v4-flash:free",
    "messages": [
        {"role": "user", "content": "안녕하세요. 한국어로 자기소개를 세 문장으로 해주세요."}
    ],
    "max_tokens": 200
}
call_openrouter(text_payload, "deepseek/deepseek-v4-flash:free (텍스트 모델)")

# ══════════════════════════════════════════════
# 테스트 2: nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free (이미지)
# PIL로 얼굴 모양 이미지 생성
# ══════════════════════════════════════════════
try:
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (200, 200), color=(245, 235, 220))
    draw = ImageDraw.Draw(img)
    draw.ellipse([25, 10, 175, 165], fill=(255, 210, 170), outline=(180,130,90), width=2)
    draw.ellipse([55, 50, 85, 72],   fill=(40, 25, 10))
    draw.ellipse([115, 50, 145, 72], fill=(40, 25, 10))
    draw.ellipse([85, 95, 115, 125], fill=(200, 130, 110))
    draw.arc([72, 125, 128, 155], start=5, end=175, fill=(140, 60, 60), width=4)
    draw.ellipse([15, 65, 38, 105],  fill=(255, 200, 165))
    draw.ellipse([162, 65, 185, 105],fill=(255, 200, 165))
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=90)
    img_bytes = buf.getvalue()
    img_b64 = base64.b64encode(img_bytes).decode("ascii")
    data_url = f"data:image/jpeg;base64,{img_b64}"
    print(f"테스트 이미지 생성: PIL JPEG 200x200 ({len(img_bytes):,} bytes)")
except ImportError:
    # PIL 없으면 작은 흰색 PNG 사용
    import struct, zlib
    def minimal_png():
        w, h = 50, 50
        rows = b"".join(b"\x00" + bytes([200,180,160]*w) for _ in range(h))
        def chunk(t, d):
            c = t + d
            return struct.pack(">I",len(d)) + c + struct.pack(">I",zlib.crc32(c)&0xffffffff)
        return (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB",w,h,8,2,0,0,0))
                + chunk(b"IDAT", zlib.compress(rows))
                + chunk(b"IEND", b""))
    png = minimal_png()
    img_b64 = base64.b64encode(png).decode("ascii")
    data_url = f"data:image/png;base64,{img_b64}"
    print(f"테스트 이미지 생성: 내장 PNG 50x50 ({len(png):,} bytes)")

print()

img_payload = {
    "model": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
    "messages": [
        {
            "role": "system",
            "content": "당신은 한국 전통 관상 전문가입니다. 이미지를 보고 반드시 JSON만 출력하십시오. 다른 텍스트 금지."
        },
        {
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": data_url}},
                {
                    "type": "text",
                    "text": (
                        "이 사람의 관상을 분석해서 JSON으로만 출력:\n"
                        '{"items":[{"name":"눈","score":80,"comment":"설명"},{"name":"코","score":75,"comment":"설명"}],'
                        '"total_score":77,"grade":"B+","verdict":"찬성","verdict_reason":"이유"}'
                    )
                }
            ]
        }
    ],
    "max_tokens": 2000
}
call_openrouter(img_payload, "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free (이미지 모델)")
