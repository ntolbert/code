import gspread
from google.oauth2.service_account import Credentials
from data import get_row_vals

def main():
    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = Credentials.from_service_account_file("credentials.json", scopes=scopes)
    client = gspread.authorize(creds)

    sheet_id ="1KK92TI_6LxrKLS_sWEgXqojWa7NBnS1oXWY9TgGcZzM"
    sheet = client.open_by_key(sheet_id)

    
    all_row = get_row_vals(sheet)
    print(all_row)

if __name__ == "__main__":
    main()