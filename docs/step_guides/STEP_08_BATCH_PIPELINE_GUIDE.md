# [Phase 8] 100+편 대용량 원클릭 배치 파이프라인 (Batch Pipeline)

> **단계 개요**: 100편 이상의 대규모 논문을 비동기 병렬 다운로드하고, Tier 1(핵심 30%) 심층 분해와 Tier 2(배경 70%) 고속 요약을 결합하여 전체 코퍼스를 일괄 색인 및 분석하는 단계입니다.

---

## 1. 8단계의 역할 및 핵심 기능

1. **대용량 비동기 병렬 다운로더 (`AsyncPdfFetcher`)**:
   - `aiohttp`와 세마포어(동시성 제어)를 적용하여 수백 편의 PDF를 초고속 다운로드 (`data/raw/pdfs/`).
   - Rate-Limit 방어 및 로컬 캐시 멱등성(Idempotency) 보장.
   - 도서관 프록시 세션 자동 연동으로 유료 논문 원문 PDF 확보.
2. **2단계 계층형 심층 독해 (Tier 1 vs Tier 2)**:
   - **Tier 1 (상위 30% 핵심 논문)**: 12요소 완전 분해 + 수식 파싱 + 3단 요약 (Cloud LLM)
   - **Tier 2 (하위 70% 배경 논문)**: 핵심 섹션 추출 및 로컬 LLM 고속 요약 (비용 0원)
3. **대규모 통합 분석 리포트 발행**:
   - 전체 수집 통계, 분석 현황, 4대 연구 공백 및 추천 제안서를 단일 마스터 리포트로 통합 출력.

---

## 2. 8단계 실행 명령어

```powershell
# [기본 실행: 10편 배치 수집 및 12요소 분석]
python -m apps.cli.main run-batch-pipeline `
    --topic "sensor degradation, UAV navigation, multimodal sensor fusion" `
    --data "Fixed-wing UAV flight telemetry dataset" `
    --count 10

# [대용량 100편 확장 실행]
python -m apps.cli.main run-batch-pipeline `
    --topic "sensor degradation, UAV navigation, multimodal sensor fusion" `
    --data "Fixed-wing UAV flight telemetry dataset" `
    --count 100 --tier1-ratio 0.3
```

---

## 3. 8단계 산출물 명세 및 확인 방법

### 3.1 산출물 파일 경로
- `data/batch_runs/batch_run_<해시ID>.json` (배치 실행 메타데이터 및 전체 논문 분석 JSON)
- `data/batch_runs/<해시ID>_summary.md` (대용량 배치 마스터 요약 마크다운 보고서)
- `data/raw/pdfs/*.pdf` (다운로드된 실제 원문 PDF 캐시)

### 3.2 산출물 확인 명령어
```powershell
# [1] 생성된 배치 요약 보고서 확인
Get-ChildItem data/batch_runs/*_summary.md

# [2] 가장 최근 배치 요약 보고서 출력
Get-Content (Get-ChildItem data/batch_runs/*_summary.md | Select-Object -Last 1).FullName

# [3] 다운로드된 실제 PDF 파일 목록 확인
Get-ChildItem data/raw/pdfs/
```

---

## 4. 다음 단계 연계 (Phase 9, 10으로의 전환)
- 대용량으로 색인된 지식베이스는 **Phase 9 (8대 표준 에이전트 도구)** 와 **Phase 10 (인터랙티브 AI 연구 대시보드)** 에서 즉시 검색 및 D3.js 그래프로 시각화됩니다.
