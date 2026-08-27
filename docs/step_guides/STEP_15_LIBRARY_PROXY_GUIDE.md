# [Phase 15] 국민대학교 도서관 프록시 & Full-Text PDF 다운로더 (Institutional Library Proxy Engine)

> **단계 개요**: 대학 도서관(국민대학교 등)의 권한 및 로그인 세션을 연동하여, 유료 페이월(Paywall)로 잠긴 IEEE Xplore, ScienceDirect, Springer 등의 실제 100% 원문 풀 텍스트(Full-Text) PDF를 자동으로 다운로드하고 최신 원문 기준으로 지식베이스를 전면 동기화하는 단계입니다.

---

## 1. 15단계의 역할 및 핵심 기능

1. **도서관 프록시 URL 자동 변환 (URL Rewriter)**:
   - 일반 학술 URL/DOI를 국민대 도서관 프록시 도메인(`*.ssl.proxy.kookmin.ac.kr`)으로 자동 변환.
2. **세션 & 쿠키 관리자 (Session & Cookie Manager)**:
   - 도서관 인증 쿠키(`data/library_cookie.txt`)를 로드하여 세션을 유지하고 인증 헤더 자동 주입.
3. **다중 출판사 Full-Text PDF 자동 다운로더**:
   - IEEE Xplore (`/stamp/stamp.jsp`), Elsevier ScienceDirect, Springer Link에서 원문 PDF 바이너리를 추출하여 `data/raw/pdfs/<paper_id>.pdf`에 영구 캐시.
4. **마스터 지식베이스 전면 재구축 (Master Rebuild)**:
   - 확보된 실제 Full-Text PDF를 읽고 12요소 분해, Qdrant 벡터 스토어, 지식 그래프, Evidence 스토어를 실제 원문으로 100% 동기화.

---

## 2. 15단계 실행 명령어

### 2.1 도서관 쿠키 복사 및 1회 등록
Chrome 브라우저에서 국민대 도서관 로그인 $\rightarrow$ 전자저널 IEEE 접속 $\rightarrow$ F12 콘솔에서 `document.cookie` 복사 후 아래 명령어 실행:

```powershell
# [1] 시스템에 도서관 쿠키 영구 등록
python -m apps.cli.main set-library-cookie "복사한_쿠키_문자열_전체"
```

### 2.2 유료 논문 실제 Full-Text PDF 일괄 다운로드
```powershell
# [2] 미다운로드 논문 전체 일괄 다운로드 (0 = 전체)
python -m apps.cli.main redownload-missing-pdfs

# 또는 개수를 지정하여 다운로드 (예: 50편)
python -m apps.cli.main redownload-missing-pdfs --max-papers 50
```

### 2.3 최신 원문 PDF 기준 RAG & 지식 그래프 전면 재구축
```powershell
# [3] 최신 풀 텍스트 PDF 전수 파싱 및 지식베이스 동기화
python -m apps.cli.main rebuild-knowledge-base
```

---

## 3. 15단계 산출물 명세 및 확인 방법

### 3.1 산출물 파일 경로
- `data/library_cookie.txt` (등록된 도서관 프록시 세션 쿠키)
- `data/raw/pdfs/*.pdf` (다운로드된 100% 실제 Full-Text 원본 PDF 파일들)

### 3.2 산출물 확인 명령어
```powershell
# [1] 등록된 쿠키 확인
Get-Content data/library_cookie.txt

# [2] 실제 다운로드된 Full-Text PDF 파일 목록 및 크기 확인
Get-ChildItem data/raw/pdfs/
```

---

## 4. 전체 파이프라인과의 통합
- 15단계 도서관 프록시 엔진은 **Phase 1 (수집)**, **Phase 8 (배치 다운로드)**, **Phase 2 (12요소 심층 독해)** 에 유기적으로 결합되어 시스템의 모든 파이프라인이 실제 원문 PDF를 기반으로 연구를 수행할 수 있도록 지원합니다.
