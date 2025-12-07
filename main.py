import gspread
from google.oauth2.service_account import Credentials
from data import  make_newtab, headers

def main():
    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = Credentials.from_service_account_file("credentials.json", scopes=scopes)
    client = gspread.authorize(creds)

    sheet_id ="1KK92TI_6LxrKLS_sWEgXqojWa7NBnS1oXWY9TgGcZzM"
    sheet = client.open_by_key(sheet_id)
    #make_newtab(sheet, "test_tab")
    replacemet_header = headers("A1:C1", sheet)
    print(replacemet_header)
    start_cell = sheet.sheet1.acell('a1')
    start_row = start_cell.row
    start_col = start_cell.col
    cell_value = start_cell.value

    move_name = sheet.sheet1.cell(start_row +1, start_col ).value
    move_type= sheet.sheet1.cell(start_row +1, start_col +1).value
    move_tier = sheet.sheet1.cell(start_row +1, start_col +2).value
   
    print("move name:",move_name)
    print("move type:",move_type)
    print("move tier:",move_tier)

if __name__ == "__main__":
    main()