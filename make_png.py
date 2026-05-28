# -*- coding: utf-8 -*-
import sys, json, http.client, ssl, re, textwrap, os
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding='utf-8')

API_KEY = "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"
MODELS = [
    {"id": "openai/gpt-oss-20b:free",  "maxTokens": 1500, "timeout": 60, "label": "GPT OSS 20B"},
    {"id": "moonshotai/kimi-k2.6:free","maxTokens": 1500, "timeout": 60, "label": "Kimi K2.6"},
    {"id": "openai/gpt-oss-120b:free", "maxTokens": 1500, "timeout": 60, "label": "GPT OSS 120B"},
    {"id": "z-ai/glm-4.5-air:free",    "maxTokens": 1500, "timeout": 60, "label": "GLM 4.5 Air"},
]
SYSTEM_PROMPT = (
    "당신은 대한민국 금융상품 분석 전문가입니다. 반드시 한국어로만 응답하십시오.\n"
    "금융상품명을 입력받으면 아래 JSON만 반환합니다. 코드블록 없음, 추가 텍스트 없음.\n"
    '{"product_name":"공식명","product_type":"ETF|펀드|주식|기타","verdict":"추천|중도|비추천",'
    '"verdict_reason":"판정이유 1-2문장","scores":{"profitability":{"score":75,"comment":"한국어 2-3문장"},'
    '"risk":{"score":70,"comment":"한국어 2-3문장"},"liquidity":{"score":80,"comment":"한국어 2-3문장"},'
    '"market_outlook":{"score":72,"comment":"한국어 2-3문장"},"overall":{"score":74,"comment":"한국어 2-4문장"}},'
    '"caution":null,"suitable_for":"한국어 1문장"}\n'
    "알 수 없는 상품은 verdict를 분석불가로 설정하고 scores 모든 score를 0으로 반환합니다."
)

def parse_json(raw):
    text = re.sub(r'<think>[\s\S]*?</think>', '', raw, flags=re.IGNORECASE).strip()
    text = re.sub(r'^```(?:json)?\s*', '', text, flags=re.MULTILINE).strip()
    text = re.sub(r'\s*```\s*$', '', text).strip()
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r'\{[\s\S]*\}', text)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                pass
    return None

def analyze(product):
    for model in MODELS:
        try:
            payload = {
                "model": model["id"],
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": "다음 금융상품을 분석해주세요: " + product}
                ],
                "temperature": 0.3,
                "max_tokens": model["maxTokens"]
            }
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            ctx = ssl._create_unverified_context()
            conn = http.client.HTTPSConnection("openrouter.ai", context=ctx, timeout=model["timeout"])
            conn.request("POST", "/api/v1/chat/completions", body=body, headers={
                "Authorization": "Bearer " + API_KEY,
                "Content-Type": "application/json; charset=utf-8",
                "HTTP-Referer": "http://localhost:8080",
                "X-Title": "fin-analyzer",
                "Content-Length": str(len(body)),
            })
            resp = conn.getresponse()
            data = json.loads(resp.read().decode("utf-8"))
            conn.close()
            if resp.status != 200:
                raise Exception("HTTP " + str(resp.status))
            content = data["choices"][0]["message"].get("content") or ""
            if not content:
                raise Exception("Empty")
            parsed = parse_json(content)
            if not parsed:
                raise Exception("Parse fail")
            print("  API 성공: " + model["label"])
            return parsed
        except Exception as e:
            print("  [" + model["label"] + "] 실패: " + str(e))
    return None

product = sys.argv[1] if len(sys.argv) > 1 else "KODEX 200"
print("분석 중: " + product)
result = analyze(product)
if not result:
    print("API 전체 실패")
    sys.exit(1)

print("verdict: " + result.get("verdict", "?"))

# ── 색상 팔레트 ───────────────────────────────────────────
W       = 800
CREAM   = (253, 246, 227)
BORDER  = (139, 115, 85)
INK     = (26, 26, 26)
REDPEN  = (192, 57, 43)
LINE    = (201, 184, 154)
SCORE_HI  = (41, 128, 185)
SCORE_MID = (230, 126, 34)
SCORE_LO  = (192, 57, 43)
STAMP_MAP = {
    "추천":   (26, 82, 118),
    "중도":   (211, 84, 0),
    "비추천": (192, 57, 43),
    "분석불가": (127, 140, 141),
}

def find_font(size):
    for p in [
        r"C:\Windows\Fonts\malgunbd.ttf",
        r"C:\Windows\Fonts\malgun.ttf",
        r"C:\Windows\Fonts\NanumMyeongjo.ttf",
        r"C:\Windows\Fonts\gulim.ttc",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

f_title = find_font(26)
f_sub   = find_font(17)
f_body  = find_font(14)
f_small = find_font(12)
f_stamp = find_font(48)
f_score = find_font(20)

SCORE_KEYS = [
    ("수익성",  "profitability"),
    ("위험성",  "risk"),
    ("유동성",  "liquidity"),
    ("시장전망","market_outlook"),
    ("총평",    "overall"),
]

# ── 높이 사전 계산 ────────────────────────────────────────
def calc_h():
    h = 40 + 56 + 20 + 40 + 24 + 16 + 20
    for _, key in SCORE_KEYS:
        comment = result["scores"][key]["comment"]
        h += 28 + len(textwrap.wrap(comment, 54)) * 17 + 10
    h += 16 + 22 + len(textwrap.wrap(result.get("verdict_reason",""), 60)) * 18 + 12
    if result.get("caution"):
        h += 26 + len(textwrap.wrap(result["caution"], 56)) * 17 + 10
    h += 22 + 20 + 16 + 20 + 40
    return h

H = calc_h()
img  = Image.new("RGB", (W, H), CREAM)
draw = ImageDraw.Draw(img)

# 이중 테두리
draw.rectangle([8, 8, W-9, H-9],   outline=BORDER, width=2)
draw.rectangle([14, 14, W-15, H-15], outline=LINE,   width=1)

y = 40

# 헤더
draw.text((W//2, y), "금융상품 AI 분석 결과", font=f_title, fill=INK, anchor="mt")
y += 36
draw.text((W//2, y), "본 분석은 AI 추정치이며 실제 투자 권유가 아닙니다", font=f_small, fill=(150, 130, 100), anchor="mt")
y += 22
draw.line([(30, y), (W-30, y)], fill=BORDER, width=1)
y += 16

# 상품명 + 도장
pname = result.get("product_name", product)
ptype = result.get("product_type", "")
draw.text((40, y), pname, font=f_sub, fill=INK)
y += 28
draw.text((40, y), "종류: " + ptype, font=f_small, fill=(100, 80, 60))
y += 20
draw.line([(30, y), (W-30, y)], fill=LINE, width=1)
y += 20

# 도장 (상단 오른쪽)
verdict = result.get("verdict", "분석불가")
sc_col  = STAMP_MAP.get(verdict, STAMP_MAP["분석불가"])
sx, sy  = W - 140, 52
draw.ellipse([sx, sy, sx+108, sy+108], outline=sc_col, width=4)
draw.ellipse([sx+6, sy+6, sx+102, sy+102], outline=sc_col, width=1)
draw.text((sx+54, sy+54), verdict, font=f_stamp, fill=sc_col, anchor="mm")

# 점수 항목
BAR_X = 130
BAR_W = 400
BAR_H = 13

for kor, key in SCORE_KEYS:
    sc      = result["scores"][key]["score"]
    comment = result["scores"][key]["comment"]
    sc_color = SCORE_HI if sc >= 75 else (SCORE_MID if sc >= 50 else SCORE_LO)

    draw.text((40, y + 2), kor, font=f_sub, fill=INK)
    # 바 배경
    draw.rounded_rectangle([BAR_X, y+4, BAR_X+BAR_W, y+4+BAR_H], radius=6, fill=(220, 210, 195))
    # 바 채움
    fw = max(1, int(BAR_W * sc / 100)) if sc > 0 else 0
    if fw:
        draw.rounded_rectangle([BAR_X, y+4, BAR_X+fw, y+4+BAR_H], radius=6, fill=sc_color)
    # 점수 숫자
    draw.text((BAR_X + BAR_W + 14, y), str(sc) + "점", font=f_score, fill=REDPEN)

    y += 26
    for line in textwrap.wrap(comment, 54):
        draw.text((BAR_X, y), line, font=f_small, fill=(80, 60, 40))
        y += 17
    y += 10

# 구분선
draw.line([(30, y), (W-30, y)], fill=LINE, width=1)
y += 14

# 판정 이유
draw.text((40, y), "[판정 이유]", font=f_sub, fill=BORDER)
y += 22
for line in textwrap.wrap(result.get("verdict_reason", ""), 60):
    draw.text((40, y), line, font=f_body, fill=INK)
    y += 18
y += 8

# 주의사항
caution = result.get("caution")
if caution:
    draw.rectangle([30, y, W-30, y+4], fill=(255, 248, 200))
    y += 8
    for line in textwrap.wrap("주의: " + caution, 56):
        draw.text((44, y), line, font=f_small, fill=(160, 100, 0))
        y += 17
    y += 10

# 적합한 투자자
sf = result.get("suitable_for", "")
draw.text((40, y), "적합 투자자: " + sf, font=f_small, fill=(80, 80, 80))
y += 24

# 구분선 + 면책
draw.line([(30, y), (W-30, y)], fill=LINE, width=1)
y += 12
draw.text((W//2, y),
    "※ 본 분석은 AI가 생성한 참고 정보이며, 실제 투자 권유가 아닙니다. 투자 결정은 본인 책임 하에 이루어져야 합니다.",
    font=f_small, fill=(150, 130, 100), anchor="mt")

# 저장
fname = "result_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".png"
img.save(fname, "PNG")
print("PNG 저장: " + fname + "  (" + str(W) + "x" + str(H) + "px)")
