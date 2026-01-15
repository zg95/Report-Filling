import openpyxl

try:
    # Load the workbook
    wb = openpyxl.load_workbook('工作日报.xlsx')
    sheet = wb.active

    print(f"Sheet Name: {sheet.title}")
    print("-" * 30)

    # Print the first 20 rows and 10 columns to understand layout
    for row in sheet.iter_rows(min_row=1, max_row=20, min_col=1, max_col=10, values_only=False):
        row_data = []
        for cell in row:
            if cell.value:
                # Print coordinate and value (e.g., A1: Daily Report)
                row_data.append(f"{cell.coordinate}: {cell.value}")
        if row_data:
            print(" | ".join(row_data))

except Exception as e:
    print(f"Error reading excel: {e}")
