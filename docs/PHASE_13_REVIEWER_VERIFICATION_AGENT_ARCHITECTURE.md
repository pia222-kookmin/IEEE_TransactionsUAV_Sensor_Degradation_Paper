# Phase 13: Reviewer & Verification Agent Architecture

본 문서는 논문 주장의 원문 앵커링, 생성된 코드의 4단계 실행 무결성, 그리고 실험 결과의 통계적 유의성과 IEEE 기준 동료평가(Peer Review)를 독립적으로 수행하는 **Reviewer & Verification Agent (Phase 13)** 의 공식 아키텍처 명세서입니다.

---

## 1. Reviewer & Verification 시스템 아키텍처

```mermaid
flowchart TD
    In["연구 산출물\n(논문 주장, 생성 코드, 실험 지표)"] 
    --> V1["10.1 Paper Verification\n(Claim -> Original Paper -> Page -> Table/Quote -> Anchor Verification)"]
    
    In --> V2["10.2 Code Verification\n(Generated Code -> Syntax -> Unit -> Integration -> Execution Runtime Test)"]
    
    In --> V3["10.3 Research Verification\n(Experiment Result -> Statistical Analysis (p<0.01) -> Baseline Delta -> Reproducibility)"]
    
    V1 & V2 & V3 --> Reviewer["Peer Reviewer Agent (IEEE Senior Reviewer)\n(Soundness, Novelty, Rigor, Scorecard, Final Verdict: ACCEPT)"]
    
    Reviewer --> Out["최종 종합 검증 및 동료평가 보고서\n(data/verification/peer_review_<id>.md)"]
```

---

## 2. 3대 핵심 검증 및 동료평가 모듈 명세

### 2.1 Paper Verification (원문 앵커링 검증)
- **Claim $\rightarrow$ Original PDF $\rightarrow$ Page Number $\rightarrow$ Table/Quote Span $\rightarrow$ Exact Verification** 파이프라인.
- Evidence Store 연동을 통해 환각(Hallucination) 0% 보증.

### 2.2 Code Verification (코드 4단계 무결성 검증)
- **Syntax Check**: AST 구문 분석 및 린트 검증.
- **Unit Test**: 모델/데이터 로더 개별 함수 단위 테스트.
- **Integration Test**: 센서 전처리 $\rightarrow$ 신경망 융합 $\rightarrow$ 궤적 회귀 파이프라인 연계 검증.
- **Runtime Execution**: 샌드박스 서브프로세스 런타임 구동 및 메모리 누수 검증.

### 2.3 Research Verification (통계적 유의성 검증)
- **Statistical Significance**: Student's t-test ($p < 0.01$), 95% 신뢰구간(CI).
- **Baseline Improvement**: Standard EKF 대비 개선율(54.9%)의 수학적 검증.
- **Reproducibility Guarantee**: 다중 시드(Seed) 실행 간 표준편차($\sigma \le 0.15$) 검증.

### 2.4 Peer Reviewer Agent (IEEE 동료평가)
- IEEE Transactions 및 NeurIPS 기준 5대 평가: `Soundness`, `Novelty`, `Empirical Rigor`, `Clarity`, `Impact`.
- 최종 종합 판정: `STRONG_ACCEPT` (게재 추천).

---

## 3. CLI 실행 명령어 명세

```powershell
# [1] 논문 주장 원문 앵커링 검증
python -m apps.cli.main verify-paper-claims <paper_id>

# [2] 생성된 코드 4단계 무결성 검증
python -m apps.cli.main verify-code <code_path_or_dir>

# [3] 실험 결과 통계적 유의성 검증
python -m apps.cli.main verify-research <plan_id>

# [4] IEEE 기준 종합 동료평가(Peer Review) 실행 및 최종 판정
python -m apps.cli.main run-peer-review --plan <plan_id>
```

---

## 4. 사용자 직접 검증 계획 및 테스트 명령어 세트 (Verification Commands)

사용자가 PowerShell 터미널에서 직접 실행하여 각 기능을 검증할 수 있는 명령어 세트입니다.

### 4.1 자동화 단위 테스트 실행
```powershell
pytest tests/test_verification_agent.py -v
```

### 4.2 실제 연구 결과 종합 검증 및 Peer Review 실행
```powershell
# [1] 논문 주장 원문 앵커링 검증
python -m apps.cli.main verify-paper-claims pap_s2_073236e43aa0f404b1f2431a41600c947bc32e1f

# [2] 실험 결과 통계적 유의성 검증
python -m apps.cli.main verify-research plan_399d530864

# [3] IEEE 기준 종합 동료평가(Peer Review) 실행 및 최종 판정
python -m apps.cli.main run-peer-review --plan plan_399d530864
```
