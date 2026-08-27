# Phase 15: Institutional Library Proxy & Full-Text PDF Downloader Architecture

본 문서는 대학 도서관(국민대학교 등)의 권한 및 로그인 세션을 연동하여, 유료 페이월(Paywall)로 잠긴 IEEE Xplore, ScienceDirect(Elsevier), Springer 등의 **실제 100% 원문 풀 텍스트(Full-Text) PDF를 자동으로 다운로드** 하는 **Institutional Library Proxy Engine (Phase 15)** 의 공식 아키텍처 명세서입니다.

---

## 1. 시스템 아키텍처

```mermaid
flowchart TD
    Paper["수집 대상 논문\n(IEEE Xplore, ScienceDirect, Springer, Wiley)"] 
    --> ProxyResolver["15.1 Library Proxy URL Rewriter\n(도서관 EZProxy 도메인으로 URL 자동 변환)"]
    
    ProxyResolver --> SessionMgr["15.2 Session & Cookie Manager\n(국민대 도서관 로그인 세션 쿠키 주입)"]
    
    SessionMgr --> MultiDownloader["15.3 Multi-Publisher Full-Text PDF Downloader\n(IEEE Stamp PDF, Elsevier ScienceDirect, Springer Link 직접 다운로드)"]
    
    MultiDownloader --> PDFStorage["data/raw/pdfs/<paper_id>.pdf\n(100% 실제 풀 텍스트 PDF 영구 캐시)"]
```

---

## 2. 3대 핵심 모듈 명세

### 2.1 Institutional Library Proxy URL Rewriter (`url_rewriter.py`)
- 일반 논문 URL 또는 DOI를 대학 도서관 프록시 도메인(`*.ssl.access.kookmin.ac.kr`)으로 자동 변환.

### 2.2 Session & Cookie Manager (`session_manager.py`)
- 도서관 인증 세션 쿠키(`JSESSIONID`, `EZproxy`) 로드 및 HTTP 헤더 주입, 세션 유지.

### 2.3 Multi-Publisher Full-Text PDF Downloader (`pdf_resolver.py`)
- **IEEE Xplore**: `/stamp/stamp.jsp?tp=&arnumber=...` 바이너리 PDF 스트림 직접 추출.
- **ScienceDirect**: `/pdfft?isDTMRedir=true&download=true` 스트림 추출.
- **Springer / Wiley / arXiv**: Direct PDF Endpoint 자동 감지 및 고속 다운로드.

---

## 3. CLI 실행 명령어 명세

```powershell
# [1] 도서관 로그인 세션 쿠키 등록
python -m apps.cli.main set-library-session --cookies "JSESSIONID=xxxx; EZproxy=yyyy"

# [2] 대학 도서관 프록시 연동 100% 풀 텍스트 PDF 대용량 수집 및 다운로드
python -m apps.cli.main run-batch-pipeline --topic "sensor degradation, UAV navigation, multimodal sensor fusion" --data "Fixed-wing flight telemetry" --count 10
```

---

## 4. 사용자 직접 검증 계획 및 테스트 명령어 세트 (Verification Commands)

사용자가 PowerShell 터미널에서 직접 실행하여 각 기능을 검증할 수 있는 명령어 세트입니다.

### 4.1 자동화 단위 테스트 실행
```powershell
pytest tests/test_library_proxy.py -v
```

### 4.2 실제 풀 텍스트 PDF 다운로드 검증
```powershell
python -m apps.cli.main run-batch-pipeline --topic "sensor degradation, UAV navigation, multimodal sensor fusion" --data "Fixed-wing flight telemetry" --count 10
```
