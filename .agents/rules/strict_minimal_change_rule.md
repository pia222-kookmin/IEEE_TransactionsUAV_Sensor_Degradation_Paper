# Strict Minimal Change & Zero Side-Effect Policy

## Core Principle
1. **문제 지정 영역 외 수정 절대 금지 (Zero Unintended Modifications)**:
   - 사용자가 지적하거나 식별된 결함의 원인이 되는 정확한 코드 라인 외에는 기존 코드를 임의로 리팩토링, 변경, 재작성하지 않는다.
   - 동작 중인 정상 로직, 베이스라인 정의, 인터페이스, 모델 스펙 등을 요청 없이 변경하여 의도치 않은 사이드 이펙트(Side Effect)를 유발하지 않는다.
2. **외과적 정밀 수정 (Surgical & Targeted Edits)**:
   - 모든 수정은 최소한의 줄 수와 영향 범위(Scope)로 제한한다.
   - 변수명 충돌 해소, 수식 정합성 일치 등 문제의 직접적인 원인만 정확히 수정한다.
3. **변경 전후 정합성 검증 (Regression Prevention)**:
   - 수정 후 다른 모듈이나 지표에 부작용이 없는지 독립 검증을 수행한다.
