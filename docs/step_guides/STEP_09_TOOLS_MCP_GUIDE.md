# [Phase 9] 8대 표준 에이전트 도구 & MCP 생태계 (Agent Tools & MCP)

> **단계 개요**: Model Context Protocol (MCP) 표준 규격에 따라 연구 에이전트가 활용할 수 있는 8대 표준 도구 레지스트리를 제공하고 단독 실행 및 LLM 호출을 중계하는 단계입니다.

---

## 1. 9단계의 역할 및 8대 표준 도구 명세

1. **`search_paper`**: 논문 키워드, 제목, 저자, 카테고리 기반 검색.
2. **`read_paper`**: 특정 논문의 12요소 분석 데이터 및 요약문 조회.
3. **`search_github`**: 논문 관련 오픈소스 GitHub 레포지토리 검색.
4. **`read_repository`**: 레포지토리 구조 및 README/코드 파일 탐색.
5. **`search_memory`**: Qdrant 벡터 스토어 및 RAG 지식베이스 의미 검색.
6. **`save_memory`**: 새로운 연구 발견 및 통찰을 장기 기억에 영구 저장.
7. **`run_python`**: 파이썬 코드 실행 샌드박스 및 결과 반환.
8. **`run_experiment`**: PyTorch 딥러닝 모델 학습 및 평가 파이프라인 가동.

---

## 2. 9단계 실행 명령어

```powershell
# [1] 등록된 8대 표준 도구 레지스트리 목록 조회
python -m apps.cli.main list-tools

# [2] 특정 도구 직접 실행 테스트 (JSON 인자 전달)
python -m apps.cli.main run-tool search_paper '{"query": "sensor degradation", "limit": 3}'

# [3] 메모리 검색 도구 직접 실행 테스트
python -m apps.cli.main run-tool search_memory '{"query": "multimodal fusion UAV navigation", "limit": 2}'
```

---

## 3. 9단계 산출물 명세 및 확인 방법

### 3.1 산출물 파일 경로
- `logs/llm_calls.log` (도구 실행 및 LLM 모델 간 호출 지표 로그)
- 콘솔 표준 출력 JSON 데이터

### 3.2 산출물 확인 명령어
```powershell
# [1] LLM 호출 작업(Task) 및 레이턴시 확인
Get-Content logs/llm_calls.log -Tail 20
```

---

## 4. 다음 단계 연계 (Phase 10으로의 전환)
- 등록된 도구들과 저장된 메모리 데이터는 **Phase 10 (인터랙티브 웹 대시보드)** 에서 사용자 UI와 연동되어 시각화됩니다.
