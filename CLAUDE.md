# 금융상품 AI 추천 분석기

## 프로젝트 개요

금융상품명(ETF, 펀드, 주식)을 텍스트로 입력하면 AI가 수익성·위험성·유동성·시장전망·총평 5개 항목을 분석하고,
"추천 / 중도 / 비추천" 3단계로 판정하는 단일 HTML 웹앱입니다.

- 타겟: 금융상품 선택에 참고 정보가 필요한 한국어 사용자 (입문~중급)
- 형태: 단일 index.html (백엔드 서버 없음)
- UI 컨셉: 학교 시험지/성적표 스타일, 빨간 펜 채점, 도장 판정

---

## 기술 스택

| 항목 | 내용 |
|------|------|
| 파일 구조 | 단일 `index.html` (HTML + CSS + JS 인라인) |
| AI API | OpenRouter API (텍스트 모델, 이미지 불필요) |
| 모델 우선순위 | 1순위: `deepseek/deepseek-v4-flash:free` |
| | 2순위: `anthropic/claude-haiku-4-5` |
| API 키 관리 | `.env` 파일 로드 또는 UI 내 입력 필드 |
| 외부 의존성 | 나눔명조 폰트 (Google Fonts CDN) |

---

## 주요 기능

### 1. 상품명 입력
- 자유 텍스트 입력 (ETF명, 펀드명, 종목명)
- placeholder 예시: "KODEX 200", "삼성전자", "미래에셋 글로벌 혁신 펀드"
- Enter 키 또는 버튼 클릭으로 분석 시작
- 빈 입력 방지 (인라인 유효성 검사)

### 2. AI 분석 (OpenRouter API 호출)
- 시스템 프롬프트로 JSON 구조 응답 강제
- 응답 구조:
  ```json
  {
    "product_name": "...",
    "product_type": "ETF|펀드|주식|기타",
    "verdict": "추천|중도|비추천",
    "verdict_reason": "...",
    "scores": {
      "profitability": { "score": 75, "comment": "..." },
      "risk":          { "score": 65, "comment": "..." },
      "liquidity":     { "score": 90, "comment": "..." },
      "market_outlook":{ "score": 72, "comment": "..." },
      "overall":       { "score": 76, "comment": "..." }
    },
    "caution": "...",
    "suitable_for": "..."
  }
  ```

### 3. 결과 표시 — 시험지/성적표 스타일
- 판정 도장: CSS 회전 + 컬러 스탬프 스타일
  - 추천: 진파랑(#1A5276)
  - 중도: 주황(#D35400)
  - 비추천: 빨강(#C0392B)
- 항목별 점수: 빨간 펜 채점 스타일 (0-100점)
- 항목별 코멘트: 2-3문장 한국어 설명
- 결과 하단: 투자 면책 고지 문구 필수

### 4. API 키 관리
- 페이지 로드 시 `.env` 파일의 `OPENROUTER_API_KEY` 값 읽기 시도
- 값이 없으면 UI 상단 입력 필드 표시
- 입력된 키는 sessionStorage에만 저장 (보안)

---

## 개발 지침

### 아키텍처 원칙
- **단일 파일 유지**: 모든 HTML, CSS, JS를 `index.html` 한 파일에 작성
- **백엔드 없음**: API 키는 클라이언트에서 직접 OpenRouter에 요청
- **순수 JS**: 프레임워크(React/Vue 등) 사용 금지. Vanilla JS만 사용

### API 호출 패턴
```javascript
// 모델 fallback 순서
const MODELS = [
  "deepseek/deepseek-v4-flash:free",  // 1순위: 무료
  "anthropic/claude-haiku-4-5"         // 2순위: 유료 fallback
];

const API_URL = "https://openrouter.ai/api/v1/chat/completions";

// temperature: 0.3 (일관된 분석 결과 유지)
// max_tokens: 1500
```

### 응답 파싱
```javascript
function parseResponse(rawText) {
  // 1차: JSON.parse 직접 시도
  try {
    return JSON.parse(rawText.trim());
  } catch (e) {
    // 2차: 텍스트에서 JSON 블록 추출
    const match = rawText.match(/\{[\s\S]*\}/);
    if (match) {
      try { return JSON.parse(match[0]); } catch (e2) {}
    }
    return null; // 파싱 완전 실패 → 에러 처리 진입
  }
}
```

### 에러 처리
- API 호출 실패 시 다음 순위 모델로 자동 재시도
- 모든 모델 실패 시 "분석 중 오류가 발생했습니다. 잠시 후 다시 시도해주세요." 표시
- 네트워크 오류 / API 키 오류 구분하여 안내
- `verdict === "분석불가"` 처리 (알 수 없는 상품명)

### UI/스타일 가이드
- 배경색: #FFFEF5 (크림 화이트, 시험지 느낌)
- 폰트: 나눔명조 (Google Fonts)
- 텍스트: #1A1A1A
- 채점 색상: #E74C3C (빨간 펜)
- 도장 효과: CSS `transform: rotate(-8deg)` + 반투명 + border
- 반응형: 모바일 우선 (max-width: 480px 기준)
- 점수 색상 구간:
  - 80+: 파란색 (#2980B9)
  - 50-79: 주황색 (#E67E22)
  - 0-49: 빨간색 (#C0392B)

### 보안 주의사항
- API 키를 localStorage에 저장하지 말 것 (sessionStorage만 허용)
- `.env` 파일을 git에 커밋하지 말 것 (`.gitignore`에 추가)

---

## 시스템 프롬프트

`system_prompt_product_recommendation.md` 파일 참조.
AI 응답은 반드시 JSON 형식으로 반환되어야 하며,
앞뒤 추가 텍스트 없이 순수 JSON만 반환하도록 지시한다.

---

## 면책 고지 문구 (결과 화면 하단 필수)

```
※ 본 분석은 AI가 생성한 참고 정보이며, 실제 투자 권유가 아닙니다.
   투자 결정은 본인의 판단과 책임하에 이루어져야 합니다.
```

---

## 파일 구조

```
260523/
├── index.html                              # 앱 전체 (단일 파일)
├── .env                                    # API 키 (git 제외)
├── .gitignore
├── CLAUDE.md                               # 이 파일
├── PRD_product_recommendation.md           # PRD 문서
└── system_prompt_product_recommendation.md # AI 시스템 프롬프트
```

---

## 테스트 케이스 (QA 기준)

| 입력 상품명 | 기대 verdict | 확인 항목 |
|-------------|-------------|-----------|
| KODEX 200 | 추천 또는 중도 | 5개 항목 전부 표시 |
| 삼성전자 | 추천 또는 중도 | 주식 타입 인식 |
| KODEX 레버리지 | 중도 또는 비추천 | 위험성 score 낮음 |
| 미래에셋 글로벌 혁신 펀드 | 중도 | 펀드 타입 인식 |
| 존재하지않는상품XYZ | 분석불가 | 오류 처리 확인 |
