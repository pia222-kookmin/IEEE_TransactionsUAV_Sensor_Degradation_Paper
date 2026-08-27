# [Phase 10] 인터랙티브 AI 연구 대시보드 (Research Web Dashboard)

> **단계 개요**: FastAPI 기반 웹 서버와 현대적인 프론트엔드 UI를 가동하여 수집된 논문, D3.js 대화형 지식 그래프, 실시간 실험 리더보드를 시각적으로 탐색할 수 있는 인터랙티브 대시보드 단계입니다.

---

## 1. 10단계의 역할 및 핵심 기능

1. **Research Overview Dashboard**:
   - 총 수집 논문 수, 유료/무료 비율, 12요소 분석 현황, 연구 진척도 실시간 통계 차트.
2. **Interactive Paper Explorer**:
   - 논문별 10초/5분 요약 및 12대 요소, 5차원 평가 스코어카드 브라우징.
3. **D3.js Interactive Knowledge Graph**:
   - 논문 간의 인용 계보, 기법(Method) 공유 관계, 데이터셋 연결망을 3차원 네트워크 시각화로 탐색.
4. **Experiment Benchmark Viewer**:
   - 진행 중인 PyTorch 학습 손실 곡선(Loss Curve) 및 SOTA 대비 성능 개선율 실시간 확인.

---

## 2. 10단계 실행 명령어

```powershell
# 웹 대시보드 서버 가동 (기본 포트: 8000)
python -m apps.cli.main run-dashboard --port 8000
```

---

## 3. 10단계 산출물 명세 및 확인 방법

### 3.1 산출물 접속 주소
- **웹 UI 주소**: `http://localhost:8000`
- **Swagger API 문서**: `http://localhost:8000/docs`

### 3.2 확인 방법
- 브라우저를 열고 `http://localhost:8000`에 접속하여 대시보드 카드, 논문 탐색기, 지식 그래프 탭을 직접 조작하며 확인합니다.

---

## 4. 다음 단계 연계 (Phase 11로의 전환)
- 대시보드를 통해 연구 방향을 점검한 후, 실제 원천 텔레메트리 데이터 전처리와 코드 재현을 위해 **Phase 11 (Research-to-Code 파이프라인)** 로 진입합니다.
