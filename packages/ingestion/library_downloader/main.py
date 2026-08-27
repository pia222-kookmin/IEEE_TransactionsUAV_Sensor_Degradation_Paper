"""
배터리 연구 논문 자동 다운로더 (Paper Downloader)
=================================================
배터리 X-ray 이미지 기반 SOH 예측 연구를 위한 논문 100편 자동 수집 도구

사용법:
    # 전체 분야 실행 (검색 + 다운로드)
    python main.py --all

    # 특정 분야만 실행
    python main.py --category battery_ct_xray
    python main.py --category soh_estimation
    python main.py --category xray_ai
    python main.py --category explainable_ai
    python main.py --category battery_review

    # 검색만 수행 (PDF 다운로드 없이 메타데이터만 수집)
    python main.py --category battery_ct_xray --search-only

    # 대기 중인 논문 다운로드만 수행
    python main.py --download-only

    # 결과 리포트 확인
    python main.py --report

    # CSV 카탈로그 내보내기
    python main.py --export

사전 준비:
    1. pip install -r requirements.txt
    2. config/settings.yaml 에 IEEE API 키 입력
    3. Chrome으로 학교 도서관 로그인 & 전자저널 진입 (세션 유지)
    4. 다운로더 실행
"""

import os
import sys
import argparse
import time
from datetime import datetime
from pathlib import Path

# 패키지 경로 설정
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
sys.path.insert(0, str(BASE_DIR))
os.chdir(PROJECT_ROOT)

import yaml

from database.models import PaperMetadata
from database.db_manager import DatabaseManager
from utils.logger import setup_logger
from utils.dedup import Deduplicator
from utils.report import ReportGenerator
from downloader.session_manager import SessionManager
from downloader.pdf_downloader import PDFDownloader
from scrapers.ieee_scraper import IEEEScraper
from scrapers.sciencedirect_scraper import ScienceDirectScraper
from scrapers.springer_scraper import SpringerScraper
from scrapers.scholar_scraper import ScholarScraper

logger = setup_logger("main")

# ──────────────────────────────────────────────────
# 설정 로드
# ──────────────────────────────────────────────────

def load_config() -> dict:
    """settings.yaml 로드"""
    config_path = BASE_DIR / "config" / "settings.yaml"
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_search_queries() -> dict:
    """search_queries.yaml 로드"""
    queries_path = BASE_DIR / "config" / "search_queries.yaml"
    with open(queries_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


# ──────────────────────────────────────────────────
# 스크래퍼 초기화
# ──────────────────────────────────────────────────

def init_scrapers(config: dict, session) -> dict:
    """분야별 사용할 스크래퍼 초기화"""
    scrapers = {
        "ieee": IEEEScraper(config, session),
        "sciencedirect": ScienceDirectScraper(config, session),
        "springer": SpringerScraper(config, session),
        "scholar": ScholarScraper(config, session),
    }
    return scrapers


def get_scrapers_for_category(category_config: dict, all_scrapers: dict) -> list:
    """카테고리의 저널 publisher에 맞는 스크래퍼 목록 반환"""
    publishers = set()
    for journal in category_config.get("journals", []):
        pub = journal.get("publisher", "").lower()
        if pub:
            publishers.add(pub)

    scraper_list = []
    # 순수 Top 저널 스크래퍼만 사용 (IEEE, ScienceDirect, Springer)
    if "ieee" in publishers and "ieee" in all_scrapers:
        scraper_list.append(all_scrapers["ieee"])
    if "sciencedirect" in publishers and "sciencedirect" in all_scrapers:
        scraper_list.append(all_scrapers["sciencedirect"])
    if "springer" in publishers and "springer" in all_scrapers:
        scraper_list.append(all_scrapers["springer"])

    return scraper_list


# ──────────────────────────────────────────────────
# 검색 파이프라인
# ──────────────────────────────────────────────────

def search_category(
    category_name: str,
    category_config: dict,
    scrapers: list,
    dedup: Deduplicator,
    db_manager: DatabaseManager,
    config: dict,
) -> list:
    """특정 분야의 논문을 검색하고 메타데이터를 DB에 저장"""
    target_count = category_config.get("target_count", 20)
    search_queries = category_config.get("search_queries", [])
    max_per_query = config.get("search", {}).get("max_results_per_query", 30)

    display_name = category_config.get("display_name", category_name)
    logger.info(f"\n{'='*60}")
    logger.info(f"  [{display_name}] 검색 시작 (목표: {target_count}편)")
    logger.info(f"{'='*60}")

    all_papers = []
    collected_count = 0

    for query in search_queries:
        if collected_count >= target_count:
            logger.info(f"목표 {target_count}편 달성! 검색 중단.")
            break

        remaining = target_count - collected_count
        per_query_limit = min(max_per_query, remaining + 5)  # 여유분 포함

        logger.info(f"\n  쿼리: {query}")
        logger.info(f"  사용 스크래퍼: {[s.__class__.__name__ for s in scrapers]}")

        for scraper in scrapers:
            if collected_count >= target_count:
                break

            scraper_name = scraper.__class__.__name__
            try:
                logger.info(f"    → {scraper_name} 검색 중...")
                papers = scraper.search(query, category_name, max_results=per_query_limit)
                logger.info(f"    → {scraper_name}: {len(papers)}편 발견")

                if not papers:
                    continue

                # PDF URL 설정
                for paper in papers:
                    if not paper.pdf_url:
                        try:
                            pdf_url = scraper.get_pdf_url(paper)
                            if pdf_url:
                                paper.pdf_url = pdf_url
                        except Exception as e:
                            logger.warning(f"    PDF URL 가져오기 실패: {e}")

                    # 타임스탬프 설정
                    if not paper.created_at:
                        paper.created_at = datetime.now().isoformat()

                # 중복 제거
                unique_papers = dedup.deduplicate_list(papers)
                logger.info(f"    → 중복 제거 후: {len(unique_papers)}편")

                # DB에 저장
                for paper in unique_papers:
                    if collected_count >= target_count:
                        break
                    try:
                        paper_id = db_manager.insert_paper(paper)
                        paper.id = paper_id
                        all_papers.append(paper)
                        collected_count += 1
                    except Exception as e:
                        # DOI 중복 등으로 인한 삽입 실패
                        logger.debug(f"    DB 삽입 스킵: {e}")

            except Exception as e:
                logger.error(f"    {scraper_name} 검색 오류: {e}")

    logger.info(f"\n  [{display_name}] 검색 완료: {collected_count}편 수집")
    return all_papers


# ──────────────────────────────────────────────────
# 다운로드 파이프라인
# ──────────────────────────────────────────────────

def download_papers(
    papers: list,
    downloader: PDFDownloader,
    category_name: str = None,
):
    """논문 PDF 다운로드"""
    if not papers:
        logger.info("다운로드할 논문이 없습니다.")
        return

    display = category_name or "전체"
    logger.info(f"\n{'='*60}")
    logger.info(f"  [{display}] PDF 다운로드 시작 ({len(papers)}편)")
    logger.info(f"{'='*60}")

    stats = downloader.download_batch(papers)

    logger.info(f"\n  [{display}] 다운로드 결과:")
    logger.info(f"    ✅ 성공: {stats.get('downloaded', 0)}편")
    logger.info(f"    ❌ 실패: {stats.get('failed', 0)}편")
    logger.info(f"    ⏭️  스킵: {stats.get('skipped', 0)}편")

    return stats


# ──────────────────────────────────────────────────
# 메인 파이프라인
# ──────────────────────────────────────────────────

def run_category(
    category_name: str,
    config: dict,
    search_queries: dict,
    db_manager: DatabaseManager,
    dedup: Deduplicator,
    scrapers: dict,
    downloader: PDFDownloader,
    search_only: bool = False,
):
    """특정 분야의 전체 파이프라인 실행 (검색 → 다운로드)"""
    categories = search_queries.get("categories", {})

    if category_name not in categories:
        logger.error(f"알 수 없는 카테고리: {category_name}")
        logger.info(f"사용 가능한 카테고리: {list(categories.keys())}")
        return

    cat_config = categories[category_name]
    cat_scrapers = get_scrapers_for_category(cat_config, scrapers)

    # 1단계: 검색
    papers = search_category(
        category_name, cat_config, cat_scrapers, dedup, db_manager, config
    )

    # 2단계: 다운로드
    if not search_only and papers:
        download_papers(papers, downloader, cat_config.get("display_name", category_name))


def run_all(
    config: dict,
    search_queries: dict,
    db_manager: DatabaseManager,
    dedup: Deduplicator,
    scrapers: dict,
    downloader: PDFDownloader,
    search_only: bool = False,
):
    """전체 분야 파이프라인 실행"""
    categories = search_queries.get("categories", {})

    logger.info("\n" + "=" * 60)
    logger.info("  📚 배터리 연구 논문 자동 수집 시작")
    logger.info(f"  총 {len(categories)}개 분야")
    logger.info("=" * 60)

    total_stats = {"downloaded": 0, "failed": 0, "skipped": 0, "searched": 0}

    for cat_name in categories:
        cat_config = categories[cat_name]
        cat_scrapers = get_scrapers_for_category(cat_config, scrapers)

        # 검색
        papers = search_category(
            cat_name, cat_config, cat_scrapers, dedup, db_manager, config
        )
        total_stats["searched"] += len(papers)

        # 다운로드
        if not search_only and papers:
            stats = download_papers(
                papers, downloader, cat_config.get("display_name", cat_name)
            )
            if stats:
                total_stats["downloaded"] += stats.get("downloaded", 0)
                total_stats["failed"] += stats.get("failed", 0)
                total_stats["skipped"] += stats.get("skipped", 0)

    logger.info("\n" + "=" * 60)
    logger.info("  📊 전체 수집 결과")
    logger.info(f"    검색된 논문: {total_stats['searched']}편")
    logger.info(f"    ✅ 다운로드 성공: {total_stats['downloaded']}편")
    logger.info(f"    ❌ 다운로드 실패: {total_stats['failed']}편")
    logger.info(f"    ⏭️  스킵: {total_stats['skipped']}편")
    logger.info("=" * 60)


# ──────────────────────────────────────────────────
# CLI 인터페이스
# ──────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="배터리 연구 논문 자동 다운로더",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예시:
  python main.py --all                          # 전체 분야 검색 + 다운로드
  python main.py --category battery_ct_xray     # 특정 분야만
  python main.py --all --search-only            # 검색만 (다운로드 없이)
  python main.py --download-only                # 대기 중인 논문 다운로드
  python main.py --report                       # 현재 상태 리포트
  python main.py --export                       # CSV 내보내기
        """,
    )
    parser.add_argument("--all", action="store_true", help="전체 분야 실행")
    parser.add_argument(
        "--category",
        type=str,
        choices=[
            "battery_ct_xray",
            "soh_estimation",
            "xray_ai",
            "explainable_ai",
            "battery_review",
            "core_novelty",
        ],
        help="특정 분야만 실행",
    )
    parser.add_argument(
        "--search-only", action="store_true", help="검색만 수행 (다운로드 없이)"
    )
    parser.add_argument(
        "--download-only", action="store_true", help="대기 중인 논문만 다운로드"
    )
    parser.add_argument("--report", action="store_true", help="다운로드 현황 리포트")
    parser.add_argument("--export", action="store_true", help="CSV 카탈로그 내보내기")
    parser.add_argument(
        "--start-year", type=int, help="수집할 시작 연도 지정 (예: --start-year 2022)"
    )
    parser.add_argument(
        "--no-session",
        action="store_true",
        help="세션 검증 없이 실행 (검색만 할 때 유용)",
    )

    args = parser.parse_args()

    # 아무 옵션도 없으면 도움말 출력
    if not any([args.all, args.category, args.search_only, args.download_only, args.report, args.export]):
        parser.print_help()
        return

    # ── 설정 로드 ──
    logger.info("설정 파일 로드 중...")
    config = load_config()
    search_queries = load_search_queries()
    
    # 세션 사용 안 함 옵션일 경우 프록시 우회 플래그 설정
    config["use_proxy"] = not args.no_session

    # CLI 인자로 --start-year가 지정된 경우 설정 오버라이드
    if args.start_year:
        if "search" not in config:
            config["search"] = {}
        if "date_range" not in config["search"]:
            config["search"]["date_range"] = {}
        config["search"]["date_range"]["start_year"] = args.start_year
        logger.info(f"수집 시작 연도 설정: {args.start_year}년 부터")

    # ── DB 초기화 ──
    db_path = os.path.join(str(PROJECT_ROOT), config.get("database", {}).get("sqlite_path", "metadata/papers.db"))
    db_manager = DatabaseManager(db_path)
    dedup = Deduplicator(db_manager)
    report_gen = ReportGenerator(db_manager)

    # ── 리포트 모드 ──
    if args.report:
        report_gen.print_category_stats()
        report_gen.generate_summary()
        return

    # ── CSV 내보내기 모드 ──
    if args.export:
        csv_path = os.path.join(str(PROJECT_ROOT), config.get("database", {}).get("csv_path", "metadata/papers_catalog.csv"))
        report_gen.generate_csv_report(csv_path)
        return

    # ── 세션 초기화 ──
    session = None
    if not args.no_session and not (args.search_only and not args.download_only):
        logger.info("학교 도서관 프록시 세션 초기화 중...")
        logger.info("⚠️  Chrome으로 학교 도서관에 로그인한 상태인지 확인하세요!")
        session_manager = SessionManager(config)
        session = session_manager.get_session()

        if session_manager.verify_session(session):
            logger.info("✅ 프록시 세션 검증 완료!")
        else:
            logger.warning("⚠️  프록시 세션 검증 실패. 검색은 가능하나 PDF 다운로드가 안 될 수 있습니다.")
            if not args.search_only:
                logger.warning("   학교 도서관에 로그인 후 다시 시도하세요.")
                logger.warning("   또는 --search-only 옵션으로 검색만 수행할 수 있습니다.")
    else:
        import requests as req
        session = req.Session()
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })

    # ── 스크래퍼 & 다운로더 초기화 ──
    scrapers = init_scrapers(config, session)
    downloader = PDFDownloader(config, session, db_manager)

    # ── 다운로드만 수행 ──
    if args.download_only:
        if args.category:
            pending = db_manager.get_pending_papers_by_category(args.category)
            logger.info(f"[{args.category}] 대기 중인 논문: {len(pending)}편")
        else:
            pending = db_manager.get_pending_papers()
            logger.info(f"전체 대기 중인 논문: {len(pending)}편")
            
        if pending:
            download_papers(pending, downloader, "대기 중")
        report_gen.print_category_stats()
        return

    # ── 분야별 실행 ──
    if args.all:
        run_all(config, search_queries, db_manager, dedup, scrapers, downloader, args.search_only)
    elif args.category:
        run_category(
            args.category, config, search_queries, db_manager, dedup,
            scrapers, downloader, args.search_only,
        )

    # ── 최종 리포트 ──
    report_gen.print_category_stats()

    # ── CSV 내보내기 ──
    csv_path = os.path.join(str(PROJECT_ROOT), config.get("database", {}).get("csv_path", "metadata/papers_catalog.csv"))
    report_gen.generate_csv_report(csv_path)

    logger.info("\n✅ 작업 완료!")


if __name__ == "__main__":
    main()
