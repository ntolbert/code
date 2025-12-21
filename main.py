import gspread
from google.oauth2.service_account import Credentials
from data import make_newtab, headers, get_move_block_vals, find_all_names_cells, find_all_names_a1, get_row_vals, get_all_move_blocks, list_of_moves, _safe_call
import time
import json
import os
from gspread.exceptions import APIError

def col_num_to_letter(col_num):
    """Convert column number to letter(s): 1->A, 26->Z, 27->AA, 46->AT"""
    result = ''
    while col_num > 0:
        col_num -= 1
        result = chr(65 + (col_num % 26)) + result
        col_num //= 26
    return result

def main():
    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = Credentials.from_service_account_file("credentials.json", scopes=scopes)
    client = gspread.authorize(creds)

    sheet_id ="1KK92TI_6LxrKLS_sWEgXqojWa7NBnS1oXWY9TgGcZzM"
    sheet = client.open_by_key(sheet_id)

    # Load/save persistent header list
    headers_file = 'headers.json'
    if os.path.exists(headers_file):
        with open(headers_file, 'r', encoding='utf-8') as f:
            saved_headers = json.load(f)
    else:
        saved_headers = []
    
    print(f'Starting with {len(saved_headers)} headers in list.')
    
    # Scan all worksheets in the spreadsheet
    for sheet_idx, ws in enumerate(sheet.worksheets()):
        if len(saved_headers) >= 825:
            break
        
        print(f'\nScanning sheet {sheet_idx + 1}: "{ws.title}"')
        sheet_headers_before = len(saved_headers)
        
        # Search columns A through AT (1-46), rows 1-589
        for col_num in range(1, 47):  # A=1, B=2, ..., AT=46
            if len(saved_headers) >= 825:
                break
            
            col_letter = col_num_to_letter(col_num)
            try:
                col_vals = _safe_call(ws.col_values, col_num)
                
                # Only search up to row 589
                for row_idx, val in enumerate(col_vals[:589], start=1):
                    if val == 'Name':
                        a1_addr = f"{ws.title}!{col_letter}{row_idx}"
                        if a1_addr not in saved_headers:
                            saved_headers.append(a1_addr)
                    
                    if len(saved_headers) >= 825:
                        break
            except Exception as e:
                print(f'  Error reading column {col_letter}: {e}')
        
        headers_found_in_sheet = len(saved_headers) - sheet_headers_before
        print(f'Found {headers_found_in_sheet} headers in sheet "{ws.title}" (total: {len(saved_headers)})')
    
    # Save headers
    with open(headers_file, 'w', encoding='utf-8') as f:
        json.dump(saved_headers, f, ensure_ascii=False, indent=2)
    
    print(f'\nTotal headers collected: {len(saved_headers)} (target: 825)')
    
    # Use saved headers for processing
    names_a1 = saved_headers

    # --- checkpointed slow processor helpers ---
    def _load_progress(path):
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                return {'last_index': -1, 'moves': []}
        return {'last_index': -1, 'moves': []}

    def _save_progress(path, data):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def process_moves_slowly(sheet, names_cells, progress_path='progress.json', delay=1):
        """Iterate over `names_cells`, read one move-block at a time, save progress, and sleep."""
        progress = _load_progress(progress_path)
        start_idx = progress.get('last_index', -1) + 1
        moves = progress.get('moves', [])

        total = len(names_cells)
        for i in range(start_idx, total):
            cell = names_cells[i]
            try:
                move_block = get_move_block_vals(sheet, start_cell=cell)
            except APIError as e:
                addr = cell if isinstance(cell, str) else getattr(cell, 'address', str(cell))
                print(f"APIError reading move {i} at {addr}: {e}; retrying after delay")
                time.sleep(delay * 2)
                try:
                    move_block = get_move_block_vals(sheet, start_cell=cell)
                except Exception as e2:
                    addr = cell if isinstance(cell, str) else getattr(cell, 'address', str(cell))
                    print(f"Failed again for {addr}: {e2}; skipping")
                    continue

            moves.append(move_block)
            progress = {'last_index': i, 'moves': moves}
            _save_progress(progress_path, progress)
            addr = cell if isinstance(cell, str) else getattr(cell, 'address', str(cell))
            print(f"Saved move {i+1}/{total} ({addr}). Sleeping {delay}s...")
            time.sleep(delay)

        print('Completed processing all moves.')

    # Run the slow processor starting from last saved position.
    process_moves_slowly(sheet, names_a1, progress_path='progress.json', delay=1)

    # print current cached move list
    try:
        print(f'\nTotal moves processed: {len(list_of_moves)}')
    except Exception:
        print('list_of_moves not available')
    
if __name__ == "__main__":
    main()