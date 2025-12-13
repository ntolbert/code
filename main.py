import gspread
from google.oauth2.service_account import Credentials
from data import  make_newtab, headers, get_move_block_vals,get_move_block_start_cell,find_all_names_a1

def main():
    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = Credentials.from_service_account_file("credentials.json", scopes=scopes)
    client = gspread.authorize(creds)

    sheet_id ="1KK92TI_6LxrKLS_sWEgXqojWa7NBnS1oXWY9TgGcZzM"
    sheet = client.open_by_key(sheet_id)

    sheet1 = sheet.sheet1
    #make_newtab(sheet, "test_tab")
    replacemet_header = headers("A1:C1", sheet)
    #print(replacemet_header)
    move_block = get_move_block_vals(sheet)
    #print(move_block)
    start_cell = get_move_block_start_cell(sheet)

    find_all_names_a1(sheet)
    for names in find_all_names_a1(sheet1):  
         start_cell = names
         move_list = get_move_block_vals(sheet1, start_cell)
         print(move_list)
    
if __name__ == "__main__":
    main()