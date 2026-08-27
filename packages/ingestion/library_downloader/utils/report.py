import os
from tqdm import tqdm

try:
    from database.db_manager import DatabaseManager
except ImportError:
    from ..database.db_manager import DatabaseManager

class ReportGenerator:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager

    def generate_summary(self):
        stats = self.db_manager.get_stats()
        print("\n--- Download Summary ---")
        for category, status_counts in stats.items():
            total = sum(status_counts.values())
            downloaded = status_counts.get("downloaded", 0)
            
            print(f"{category}:")
            with tqdm(total=total, initial=downloaded, desc=f"  {category[:15]:<15}", unit="paper") as pbar:
                pbar.update(0)

    def generate_csv_report(self, output_path: str):
        self.db_manager.export_to_csv(output_path)
        print(f"CSV report generated at: {output_path}")

    def print_category_stats(self):
        stats = self.db_manager.get_stats()
        print(f"\n{'Category':<20} | {'Total':<6} | {'Pending':<8} | {'Downloaded':<10} | {'Failed':<6} | {'Skipped':<7}")
        print("-" * 65)
        for category, counts in stats.items():
            total = sum(counts.values())
            pending = counts.get('pending', 0)
            downloaded = counts.get('downloaded', 0)
            failed = counts.get('failed', 0)
            skipped = counts.get('skipped', 0)
            print(f"{category:<20} | {total:<6} | {pending:<8} | {downloaded:<10} | {failed:<6} | {skipped:<7}")
