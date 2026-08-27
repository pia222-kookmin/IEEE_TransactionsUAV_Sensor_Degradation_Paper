# Phase 9: Multi-Agent Tooling & MCP (Model Context Protocol) Ecosystem Architecture

본 문서는 자율 연구 에이전트(Scout, Paper Analyst, Learning, Research Analyst 등)가 실제 외부 학술 API, GitHub 코드베이스, 로컬 파일시스템, 장기 기억 DB, 그리고 안전한 파이썬/도커 실행 샌드박스를 능동적으로 호출하여 연구를 수행할 수 있도록 지원하는 **표준 Tooling & MCP Ecosystem** 의 공식 아키텍처 명세서 및 최종 검증 문서입니다.

---

## 1. 8대 표준 에이전트 도구 인터페이스

```mermaid
flowchart TD
    Agent["자율 연구 에이전트군\n(Scout, Analyst, Learning, Reviewer)"] 
    --> ToolRouter["Tool Registry & Function Calling Router\n(OpenAI / Ollama Function Calling 표준 지원)"]
    
    ToolRouter --> T1["1. search_paper() / read_paper()\n(Paper Search & Parsing Tool)"]
    ToolRouter --> T2["2. search_github() / read_repository()\n(GitHub & Codebase Inspector Tool)"]
    ToolRouter --> T3["3. search_memory() / save_memory()\n(Research Memory & Hybrid RAG Tool)"]
    ToolRouter --> T4["4. run_python() / run_experiment()\n(Python Sandbox & Experiment Runner Tool)"]
```

---

## 2. 도구별 세부 계약 및 반환 스키마

### 2.1 `search_paper(query, limit=10)`
- **역할**: arXiv, Semantic Scholar, OpenAlex에서 관련 논문 메타데이터 일괄 수집.
- **반환**: `[{"paper_id": "...", "title": "...", "authors": [...], "abstract": "...", "pdf_url": "..."}]`

### 2.2 `read_paper(paper_id, section=None)`
- **역할**: PDF 원문 텍스트, 12요소 분석, 수식, 표 데이터 구조화 추출.
- **반환**: `{"paper_id": "...", "title": "...", "sections": {...}, "equations": [...], "limitations": "..."}`

### 2.3 `search_github(query, language="python", limit=5)`
- **역할**: GitHub 공개 레포지토리에서 관련 연구 오픈소스 코드 검색.
- **반환**: `[{"repo_name": "...", "url": "...", "stars": 120, "description": "..."}]`

### 2.4 `read_repository(repo_url_or_path, file_path=None)`
- **역할**: 코드 파일 내용, 모델 정의 클래스, 하이퍼파라미터 설정 파일 읽기.
- **반환**: `{"repo": "...", "file_path": "...", "content": "..."}`

### 2.5 `search_memory(query, top_k=5)`
- **역할**: Qdrant 벡터 스토어 + SQLite + 지식 그래프 하이브리드 RAG 검색.
- **반환**: `{"context_items": [...], "graph_entities": [...]}`

### 2.6 `save_memory(paper_id, content, metadata)`
- **역할**: 가설, 성능 수치, 원문 단락 Evidence를 장기 기억에 영구 적재.
- **반환**: `{"success": True, "indexed_chunks": 3}`

### 2.7 `run_python(code, timeout_sec=30)`
- **역할**: 격리된 가상환경 프로세스에서 Python 코드를 안전하게 실행하고 표준 출력/에러 반환.
- **반환**: `{"exit_code": 0, "stdout": "...", "stderr": "...", "execution_time_sec": 0.45}`

### 2.8 `run_experiment(config_path, code_path, environment="local")`
- **역할**: 실험 스크립트를 가동하고 메트릭(Accuracy, RMSE, F1) 자동 파싱.
- **반환**: `{"status": "completed", "metrics": {"rmse": 12.4, "f1": 0.94}}`

---

## 3. 컴포넌트 구성

- `packages/tools/registry.py`: 중앙 도구 레지스트리 및 OpenAI Function Calling 스키마 변환
- `packages/tools/paper_tools.py`: 논문 검색 및 독해 도구 (`search_paper`, `read_paper`)
- `packages/tools/github_tools.py`: 깃허브 코드 탐색 도구 (`search_github`, `read_repository`)
- `packages/tools/memory_tools.py`: 장기 기억 검색/저장 도구 (`search_memory`, `save_memory`)
- `packages/tools/execution_tools.py`: 파이썬/실험 실행 도구 (`run_python`, `run_experiment`)
- `packages/agents/base.py`: 에이전트 도구 호출 인터페이스 (`self.call_tool`)
- `tests/test_agent_tools.py`: 8대 도구 통합 단위 테스트

---

## 4. CLI 실행 명령어 명세

```powershell
# 1. 등록된 8대 도구 및 파라미터 스키마 목록 확인
python -m apps.cli.main list-tools

# 2. 에이전트 파이썬 샌드박스 직접 실행 테스트
python -m apps.cli.main run-tool run_python --args '{\"code\": \"import torch; print(f\\\"PyTorch: {torch.__version__}\\\")\"}'

# 3. 학술 논문 검색 도구 직접 호출
python -m apps.cli.main run-tool search_paper --args '{\"query\": \"UAV sensor degradation\", \"limit\": 3}'

# 4. 깃허브 오픈소스 레포지토리 검색 도구 직접 호출
python -m apps.cli.main run-tool search_github --args '{\"query\": \"kalman-filter-fusion\", \"limit\": 3}'
```

---

## 5. 사용자 직접 검증 계획 및 테스트 명령어 세트 (Verification Commands)

사용자가 PowerShell 터미널에서 직접 실행하여 각 기능을 검증할 수 있는 명령어 세트입니다.

### 5.1 자동화 단위 테스트 실행
```powershell
# Phase 9 에이전트 도구 8종 전체 단위 테스트
pytest tests/test_agent_tools.py -v
```

### 5.2 8대 표준 도구 등록 및 스키마 확인
```powershell
python -m apps.cli.main list-tools
```

### 5.3 도구 개별 직접 실행 검증
```powershell
# 1. 격리된 파이썬 실행 샌드박스 검증
python -m apps.cli.main run-tool run_python --args '{\"code\": \"import torch; print(f\\\"PyTorch Version: {torch.__version__}\\\")\"}'

# 2. 학술 논문 검색 도구 검증
python -m apps.cli.main run-tool search_paper --args '{\"query\": \"UAV sensor degradation\", \"limit\": 3}'

# 3. 깃허브 오픈소스 레포지토리 검색 도구 검증
python -m apps.cli.main run-tool search_github --args '{\"query\": \"kalman-filter-fusion\", \"limit\": 3}'

# 4. 장기 기억 저장 및 RAG 검색 도구 검증
python -m apps.cli.main run-tool save_memory --args '{\"paper_id\": \"pap_test_001\", \"content\": \"UAV fault-tolerant Kalman filter baseline\"}'
python -m apps.cli.main run-tool search_memory --args '{\"query\": \"Kalman filter baseline\", \"top_k\": 3}'
```
