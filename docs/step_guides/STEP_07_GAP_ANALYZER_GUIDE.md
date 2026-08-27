# [Phase 7] 연구 공백 탐색 & 6차원 아이디어 랭킹 (Research Gap Agent)

> **단계 개요**: 다수 논문의 7대 요소를 비교 매트릭스로 대조하고, 4단계 Gap 감지 기법을 통해 기존 연구들이 해결하지 못한 공백을 찾아낸 뒤, 6차원 가중 평가로 1위 연구 제안서를 자동 발행하는 단계입니다.

---

## 1. 7단계의 역할 및 핵심 기능

1. **7대 요소 비교 매트릭스 (Comparison Matrix)**:
   - `Problem`, `Method`, `Dataset`, `Architecture`, `Metric`, `Result`, `Limitation`을 논문별로 행렬 구조로 자동 정렬.
2. **4단계 연구 공백(Gap) 감지**:
   - **Data Gap**: 특정 극한 센서 결함/열화 환경 데이터 부재
   - **Method Gap**: 기존 필터/딥러닝 알고리즘의 비선형/다중 고장 처리 한계
   - **Evaluation Gap**: 계산 복잡도(Latency, Memory) 및 실시간성 검증 부재
   - **Scale Gap**: 대규모 텔레메트리 환경 확장성 검증 부재
3. **조합형 연구 질문 (RQ) 생성**:
   - 도출된 Gap들을 결합하여 구체적인 RQ(Research Question) 1~3개 자동 생성.
4. **6차원 가중 랭킹 시스템 (Proposal Ranking)**:
   - `Novelty`(독창성, 25%), `Feasibility`(실현성, 20%), `Impact`(파급력, 20%), `Data Alignment`(보유 데이터 적합도, 15%), `Complexity`(난이도 역산, 10%), `Expected Gain`(기대 효과, 10%)을 종합하여 1위 연구 제안서 선정.

---

## 2. 7단계 실행 명령어

```powershell
# [1] 개별 논문들을 지정하여 연구 공백 분석 및 1위 제안서 발행
python -m apps.cli.main analyze-research-gaps pap_s2_073236e43aa0f404b1f2431a41600c947bc32e1f pap_s2_54e17ef1ff8cb0a6adce8d9c57e5dff045b854bb
```

---

## 3. 7단계 산출물 명세 및 확인 방법

### 3.1 산출물 파일 경로
- `data/gaps/gap_analysis_<해시ID>.md` (연구 공백 분석 보고서 및 최상위 연구 제안서)

### 3.2 산출물 확인 명령어
```powershell
# [1] 생성된 공백 분석 보고서 목록 확인
Get-ChildItem data/gaps/

# [2] 가장 최근에 생성된 1위 연구 제안서 보고서 출력
Get-Content (Get-ChildItem data/gaps/*.md | Select-Object -Last 1).FullName
```

---

## 4. 다음 단계 연계 (Phase 11, 12로의 전환)
- 선정된 1위 연구 제안서는 **Phase 11 (Research-to-Code & 텔레메트리 전처리)** 과 **Phase 12 (Autonomous Experiment Agent)** 로 전달되어 실제 PyTorch 학습 및 벤치마크 실험 설계의 근간이 됩니다.
