import os
import openpyxl
import sys

# Set stdout to utf-8 to avoid encoding errors in printing
sys.stdout.reconfigure(encoding='utf-8')

target_dir = r"d:\自己\Report Filling"

try:
    if os.path.exists(target_dir):
        os.chdir(target_dir)
        print(f"Successfully changed to: {os.getcwd()}")
    else:
        print(f"Directory not found: {target_dir}")
        exit(1)

    wb = openpyxl.load_workbook('工作日报.xlsx')
    sheet = wb.active
    
    print(f"Sheet: {sheet.title}")
    
    # Iterate through first 20 rows and 10 columns
    for row in sheet.iter_rows(min_row=1, max_row=20, min_col=1, max_col=10):
        for cell in row:
            if cell.value:
                # Clean value for printing
                val = str(cell.value).strip().replace('\n', ' ')
                print(f"{cell.coordinate} :: {val}")

except Exception as e:
    print(f"Error: {e}")

