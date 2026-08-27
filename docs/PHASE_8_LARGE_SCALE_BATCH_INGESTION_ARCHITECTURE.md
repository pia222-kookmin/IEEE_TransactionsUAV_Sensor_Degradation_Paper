# Phase 8: Large-Scale Multi-Paper Batch Ingestion & Deep Reading Architecture

본 문서는 100편 이상의 대량 학술 논문을 검색부터 **원문 PDF 비동기 병렬 다운로드**, **2단계 지능형 심층 독해(Full-Text Deep Reading)**, **장기 기억(Qdrant/SQLite/Graph) 일괄 색인**, 그리고 **100편 통합 연구 공백 매트릭스 도출**까지 완전 자동화하는 **Large-Scale Batch Ingestion Pipeline** 의 공식 아키텍처 명세서입니다.

---

## 1. 4단계 대용량 배치 파이프라인 아키텍처

```mermaid
flowchart TD
    Harvest["1. 100+ 논문 전수 수집 목록\n(Harvested Paper URLs & DOIs)"] 
    --> AsyncDownloader["2. Async Parallel PDF Fetcher\n- aiohttp 비동기 병렬 다운로드\n- 도메인별 Rate-Limit & Exponential Backoff\n- data/raw/pdfs/ 로컬 캐싱 및 기다운로드 Skip"]
    
    AsyncDownloader --> TierProcessor["3. 2-Stage Batch Document Processor\n- Tier 1 (핵심 논문): 12요소 완전 분해 + 수식 파싱 + Evidence 앵커링\n- Tier 2 (배경 논문): 고속 섹션 요약 & 메타데이터 추출\n- 로컬 Ollama (qwen2.5/deepseek-r1) 비용 0원 고속 처리"]
    
    TierProcessor --> BulkIndexer["4. Bulk Research Memory Indexer\n- Qdrant Vector DB 배치 청킹 및 고속 Upsert\n- SQLite 트랜잭션 일괄 커밋\n- 지식 그래프 (인용망/기법 연계) 자동 확장"]
    
    BulkIndexer --> MasterMatrix["5. 100-Paper Master Comparison Matrix & Gap Report\n- 100편 통합 비교표 및 미개척 연구 공백 도출\n- 최상위 IEEE 연구 제안서 랭킹 발행"]
```

---

## 2. 세부 컴포넌트 설계 명세

### 2.1 비동기 PDF 병렬 다운로더 (`packages/batch/fetcher.py`)
- **비동기 세션 관리 (`aiohttp`)**: 최대 5~10개의 동시 다운로드 세션 운영.
- **멱등성(Idempotency) 및 체크포인트**: 이미 다운로드된 PDF는 해시 및 파일 크기로 검증하여 중복 다운로드 건너뜀.
- **저장소**: `data/raw/pdfs/<paper_id>.pdf`

### 2.2 2단계 지능형 배치 프로세서 (`packages/batch/processor.py`)
- **Tier 1 (Core Target Papers)**: 상위 20~30% 논문 대상. 12요소 구조 분해, 3단 요약, 수식 LaTeX 파싱, Claim-Evidence 앵커링 수행.
- **Tier 2 (Survey & Background Papers)**: 하위 70~80% 논문 대상. 고속 본문 임베딩 및 인용망/메타데이터 정제.
- **하이브리드 비용 최적화**: 100편의 텍스트 파싱/임베딩은 로컬 Ollama 모델을 활용하여 API 비용을 $0원으로 절감.

### 2.3 일괄 색인기 (`packages/batch/indexer.py`)
- Qdrant Vector DB 배치 삽입 (`batch_size=64`).
- SQLite 일괄 트랜잭션 커밋으로 I/O 병목 제거.
- 지식 그래프에 100편의 인용/기법 관계 노드 및 엣지 일괄 연결.

### 2.4 마스터 배치 오케스트레이터 (`packages/batch/orchestrator.py`)
- `BatchResearchPipeline`: 전체 워크플로우를 관장하며 진행률(Progress)과 중간 상태를 `data/batch_runs/<run_id>.json`에 실시간 체크포인트로 보존.

---

## 3. CLI 명령어 명세

- `python -m apps.cli.main run-batch-pipeline --topic "<주제>" --data "<데이터특성>" --count 10`
- `python -m apps.cli.main batch-download-pdfs <paper_ids>`

---

## 4. 검증 계획

1. **단위 테스트**: `pytest tests/test_batch_pipeline.py -v`
2. **수동 CLI 검증**: 5~10편 단위 배치 실행 및 DB 적재 확인.
