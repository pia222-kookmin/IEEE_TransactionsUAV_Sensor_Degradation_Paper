# [Phase 3] 4대 계층 장기 기억 & 증거 앵커링 (Research Memory & RAG)

> **단계 개요**: 2단계에서 분해된 논문의 12요소 및 수식, 텍스트를 Qdrant 벡터 DB, SQLite 메타데이터, NetworkX 지식 그래프, Evidence Store의 4대 계층에 영구 저장하고 1:1 증거 앵커링을 구축하는 단계입니다.

---

## 1. 3단계의 역할 및 핵심 기능

1. **Qdrant Vector DB (의미론적 벡터 검색)**:
   - 논문 본문 및 12요소 청크를 임베딩하여 문맥 기반 유사도 검색 지원 (`packages/memory/vector/`).
2. **SQLite 구조화 데이터베이스**:
   - 논문 메타데이터, 저널 정보, 12요소 구조 분해 텍스트를 RDBMS 형태로 색인 및 관리 (`data/research_harness.db`).
3. **지식 그래프 (Knowledge Graph)**:
   - `NetworkX` 기반으로 논문 간의 `cites`, `uses_method`, `shares_dataset`, `improves` 관계망을 인메모리 및 JSON 형태로 구축 (`data/knowledge_graph.json`).
4. **증거 앵커링 스토어 (Evidence Store)**:
   - 논문의 주장(Claim)과 원문 PDF의 실제 페이지 번호, 섹션명, 단락 텍스트를 1:1로 결합하여 환각(Hallucination) 0% 보장 (`data/evidence_store.json`).

---

## 2. 3단계 실행 및 재구축 명령어

```powershell
# [1] 전체 지식베이스(벡터, SQLite, 지식그래프, 증거스토어) 전면 재구축
python -m apps.cli.main rebuild-knowledge-base
```

---

## 3. 3단계 산출물 명세 및 확인 방법

### 3.1 산출물 파일 경로
- `data/research_harness.db` (SQLite 메타데이터 DB)
- `data/vector_store.json` (로컬 벡터 스토어)
- `data/knowledge_graph.json` (인용 및 관계망 지식 그래프)
- `data/evidence_store.json` (원문 단락 1:1 증거 앵커링)

### 3.2 산출물 확인 명령어
```powershell
# [1] 4대 저장소 파일 크기 및 생성 상태 확인
Get-Item data/research_harness.db, data/vector_store.json, data/knowledge_graph.json, data/evidence_store.json

# [2] 지식 그래프 내 노드(논문) 및 엣지(관계) 샘플 확인
Get-Content data/knowledge_graph.json | Select-String -Pattern "nodes", "edges" -Context 0,10

# [3] 증거 앵커링 데이터 샘플 확인
Get-Content data/evidence_store.json | Select-Object -First 30
```

---

## 4. 다음 단계 연계 (Phase 4로의 전환)
- 3단계에서 구축된 4대 계층 장기 기억은 **Phase 4 (6대 자율 연구 에이전트)** 와 **Phase 5 (상태 기반 오케스트레이션)** 에서 에이전트들이 연구 공백을 도출하고 팩트체크를 수행하는 단일 진실 소스(Single Source of Truth)로 활용됩니다.
