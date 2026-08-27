# Phase 3: Research Memory & Multi-Store Hybrid RAG Architecture

## 1. 개요 (Overview)
AI 연구 에이전트 하네스의 영구적 장기 연구 기억(Long-Term Research Memory)을 구축하기 위해, **PostgreSQL(구조화 데이터) + Qdrant(시맨틱 벡터) + Knowledge Graph(네트워크 그래프) + Verifiable Evidence Store(원문 근거 추적)** 4대 저장소를 유기적으로 결합하는 멀티스토어 하이브리드 RAG 아키텍처 명세서입니다.

---

## 2. 4대 저장소 세부 설계

### 3.1 PostgreSQL / Relational Store (`packages/memory/relational/`)
- **역할**: 정형 메타데이터, 트랜잭션, 감사 로그, 관계형 쿼리.
- **테이블 스키마**:
  1. `papers`: 논문 마스터 메타데이터
  2. `authors` & `paper_authors`: 저자 정보 및 공동 저자 관계
  3. `topics`: 연구 토픽 및 분류 태그
  4. `experiments`: 실험 세팅, 환경, 하이퍼파라미터
  5. `research_projects`: 연구 프로젝트/캠페인 마스터
  6. `research_questions`: 해결하려는 핵심 연구 질문 및 가설 매핑
- **연결 모드**:
  - 기본 로컬: SQLite (`data/research_harness.db`) 무중단 동작
  - 프로덕션: `.env`의 `POSTGRES_URL` 설정 시 PostgreSQL 엔진으로 자동 전환

### 3.2 Qdrant / Semantic Vector Store (`packages/memory/vector/`)
- **역할**: 고차원 벡터 기반 시맨틱 검색.
- **4대 컬렉션 (Collections)**:
  1. `paper_embeddings`: 논문 전체 요약(10s/5m) 임베딩
  2. `chunk_embeddings`: 섹션별(Introduction, Method, Results 등) 상세 문단 청크 임베딩
  3. `research_notes`: 사용자와 에이전트의 관찰 노트 및 아이디어 임베딩
  4. `experiment_results`: 실험 수치 결과 및 성능 벤치마크 임베딩
- **임베딩 파이프라인**:
  - 로컬 Ollama (`nomic-embed-text`, `bge-m3`, `all-minilm`) + OpenAI (`text-embedding-3-small`) 하이브리드 지원
  - Qdrant 미실행 시 로컬 인메모리/디스크 코사인 유사도 벡터 스토어로 자동 폴백

### 3.3 Knowledge Graph Store (`packages/memory/graph/`)
- **역할**: 학술 연구 지식 그래프 및 멀티홉(Multi-hop) 추론.
- **엔티티 노드**: `Paper`, `Author`, `Dataset`, `Method`, `Repository`, `Claim`, `Metric`
- **관계 엣지**:
  - `Paper -[CITES]-> Paper` (인용 관계)
  - `Paper -[USES_DATASET]-> Dataset` (벤치마크 활용)
  - `Method -[IMPROVES]-> Method` (선행 방법론 개선 계보)
  - `Paper -[IMPLEMENTED_BY]-> Repository` (GitHub 코드 구현)
  - `Paper -[EVALUATES_WITH]-> Metric` (평가 지표)
  - `Paper -[MAKES_CLAIM]-> Claim` (논문 주장)
- **엔진 구성**:
  - 기본 로컬: `NetworkX` 기반 인메모리/JSON-Pickle 그래프 스토어
  - 엔터프라이즈: `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD` 설정 시 Neo4j Cypher 연동

### 3.4 Verifiable Evidence Store (`packages/memory/evidence/`)
- **역할**: “이 주장의 원문 근거가 무엇인가?”를 정확히 추적하고 검증.
- **계층 구조**:
  $$\text{Claim (주장)} \longrightarrow \text{Evidence (근거)} \longrightarrow \text{Paper (논문)} \longrightarrow \text{Page / Section / Table / Figure}$$
- **기능**:
  - `register_evidence(claim_id, paper_id, quote, section, page, table_id)`
  - `verify_claim(claim_text, paper_id)`: 원문 인용문의 문자열 일치도, 섹션 위치, 시맨틱 함의(Entailment) 검증 점수 산출

---

## 3. 하이브리드 RAG 검색기 (`packages/memory/hybrid_rag.py`)

- **검색 흐름**:
  1. `Dense Vector Search` (Qdrant): 시맨틱 유사도 상위 $k$개 문서/청크 검색
  2. `Graph Traversal` (Knowledge Graph): 검색된 논문의 인용망(Citations), 사용 데이터셋(Datasets), 개선 계보(Improves) 멀티홉 확장
  3. `Relational Filter` (PostgreSQL): 프로젝트/토픽/저자 메타데이터 필터링
  4. `Evidence Verification` (Evidence Store): 허위 사실(Hallucination) 방지를 위한 원문 근거 필터링
  5. `Reciprocal Rank Fusion (RRF)`: 다중 검색 결과의 순위를 융합하여 최종 고신뢰도 지식 컨텍스트 도출

---

## 4. Implementation Walkthrough & Verification (구현 및 검증 결과)

### 4.1 구현 완료 모듈
- **Relational Memory Store (PostgreSQL / SQLite)** ([packages/memory/relational/](file:///d:/16.자동화/packages/memory/relational/)):
  - 엔티티: `papers`, `authors`, `topics`, `experiments`, `research_projects`, `research_questions`
- **Vector Memory Store (Qdrant & Local Store)** ([packages/memory/vector/](file:///d:/16.자동화/packages/memory/vector/)):
  - 4대 컬렉션: `paper_embeddings`, `chunk_embeddings`, `research_notes`, `experiment_results`
  - Ollama, OpenAI (`text-embedding-3-small`), Local 유사 시맨틱 해시 벡터 임베딩 생성기
- **Academic Knowledge Graph Store (NetworkX & Neo4j)** ([packages/memory/graph/](file:///d:/16.자동화/packages/memory/graph/)):
  - 노드: `Paper`, `Author`, `Dataset`, `Method`, `Repository`, `Claim`, `Metric`
  - 엣지: `cites`, `uses`, `improves`, `implemented_by`, `authored_by`, `makes_claim`
  - 다중 홉 탐색: 인용 서브그래프, 방법론 진화 계보(`improver --[IMPROVES]--> baseline`) 추적
- **Verifiable Evidence Store** ([packages/memory/evidence/](file:///d:/16.자동화/packages/memory/evidence/)):
  - Claim -> Evidence -> Paper -> Section/Table/Figure 검증 엔진
  - 의미적 유사도와 어휘 일치도 결합 Entailment 검증 및 상태 분류(`VERIFIED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`)
- **Hybrid Research RAG & Memory Manager Facade** ([packages/memory/hybrid_rag.py](file:///d:/16.자동화/packages/memory/hybrid_rag.py), [packages/memory/memory_manager.py](file:///d:/16.자동화/packages/memory/memory_manager.py)):
  - Reciprocal Rank Fusion ($RRF = \sum \frac{1}{60 + \text{rank}}$) 다중 저장소 검색 및 논문 분석 시 4대 저장소 자동 동기화

### 4.2 자동화 테스트 결과
```bash
pytest tests/
======================= 44 passed in 300.25s ========================
```
- `tests/test_relational_memory.py`: 관계형 엔티티 및 연구 질문 관리 검증 통과
- `tests/test_vector_memory.py`: 4대 벡터 컬렉션 및 유사도 검색 검증 통과
- `tests/test_knowledge_graph.py`: 2-hop 인용망 및 방법론 진화 계보 탐색 검증 통과
- `tests/test_evidence_store.py`: 원문 근거 인용구 대조 및 주장 검증 판정 검증 통과
- `tests/test_hybrid_rag.py`: E2E 4-Store 동기화 및 RRF 통합 검색 검증 통과

### 4.3 CLI 실 데이터 동작 확인
1. `python -m apps.cli.main memory-stats`: 4대 저장소 통계 확인
2. `python -m apps.cli.main search-memory "<query>"`: 하이브리드 RAG 검색 및 지식 그래프 엔티티 연계 확인
3. `python -m apps.cli.main verify-claim "<claim>" <paper_id>`: 원문 근거 검증 보고서 출력
4. `python -m apps.cli.main graph-lineage "<method>"`: 방법론 진화 계보 트리 출력

