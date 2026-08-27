# [Phase 13] Reviewer & Verification Agent (무결성 및 IEEE 동료평가)

> **단계 개요**: 논문 주장의 원문 접지, 생성 코드의 4단계 무결성, 실험 결과의 통계적 유의성($p < 0.01$)을 독립 검증하고, IEEE Transactions 기준 동료평가(Peer Review)를 수행하여 `STRONG_ACCEPT` 판정을 산출하는 단계입니다.

---

## 1. 13단계의 역할 및 4대 무결성 검증

1. **원문 주장 접지 검증 (`verify-paper-claims`)**:
   - 추출된 주장이 실제 PDF 원문 페이지 번호 및 표/단락과 100% 일치하는지 무결성 검사.
2. **생성 코드 4단계 무결성 검증 (`verify-code`)**:
   - `1단계: Syntax`, `2단계: Import`, `3단계: Sandbox Execution`, `4단계: Output Shape` 검증.
3. **실험 통계적 유의성 검증 (`verify-research`)**:
   - t-test 및 Wilcoxon 순위합 검정을 통해 성능 개선의 통계적 유의성($p < 0.01$) 엄밀 검증.
4. **IEEE Transactions 동료평가 (`run-peer-review`)**:
   - 심사위원 기준(독창성, 엄밀성, 재현성, 명확성) 4개 항목을 평가하고 종합 스코어카드 및 `STRONG_ACCEPT` 최종 판정 리포트 발행.

---

## 2. 13단계 실행 명령어

```powershell
# [1] 논문 주장 원문 접지 검증
python -m apps.cli.main verify-paper-claims pap_s2_073236e43aa0f404b1f2431a41600c947bc32e1f

# [2] 생성 코드 4단계 무결성 검증
python -m apps.cli.main verify-code --path packages/telemetry

# [3] 실험 통계적 유의성 검증
python -m apps.cli.main verify-research --plan plan_399d530864

# [4] IEEE 심사위원 기준 종합 동료평가 실행
python -m apps.cli.main run-peer-review --plan plan_399d530864
```

---

## 3. 13단계 산출물 명세 및 확인 방법

### 3.1 산출물 파일 경로
- `data/verification/peer_review_<plan_id>.md` (IEEE 동료평가 심사 스코어카드 보고서)
- `data/verification/verification_report_<id>.md` (종합 무결성 검증서)

### 3.2 산출물 확인 명령어
```powershell
# [1] 생성된 검증 및 심사 보고서 목록 확인
Get-ChildItem data/verification/

# [2] 가장 최근에 생성된 IEEE 동료평가 보고서 출력
Get-Content (Get-ChildItem data/verification/peer_review_*.md | Select-Object -Last 1).FullName
```

---

## 4. 다음 단계 연계 (Phase 14로의 전환)
- `STRONG_ACCEPT` 판정을 통과한 실험 결과와 검증된 지표는 **Phase 14 (IEEE Paper Synthesis Engine)** 로 전달되어 정식 IEEE 출판용 논문으로 자동 합성됩니다.
