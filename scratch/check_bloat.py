import os
import django
import sys

# Setup django
sys.path.append(os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from web_core.models import AIDatasetReport
import json

def check_bloat():
    try:
        # Check all reports to find the big one
        for report in AIDatasetReport.objects.all():
            analysis_size = len(json.dumps(report.ai_analysis_json))
            meta_size = len(json.dumps(report.sheets_metadata))
            total_rows = report.rows.count()
            print(f"Report {report.id} ({report.filename}):")
            print(f"  AI Analysis Size: {analysis_size / 1024 / 1024:.2f} MB")
            print(f"  Sheets Metadata Size: {meta_size / 1024 / 1024:.2f} MB")
            print(f"  Total Rows: {total_rows}")
            
            if analysis_size > 1*1024*1024:
                print("  !!! BLOAT DETECTED IN AI ANALYSIS !!!")
            if meta_size > 1*1024*1024:
                print("  !!! BLOAT DETECTED IN METADATA !!!")
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_bloat()
