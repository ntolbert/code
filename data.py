

def get_move_block_vals(sheet):
    start_cell = sheet.sheet1.acell('a1')
    start_row = start_cell.row
    start_col = start_cell.col
    cell_value = start_cell.value
    move_name = sheet.sheet1.cell(start_row +1, start_col ).value
    move_type= sheet.sheet1.cell(start_row +1, start_col +1).value
    move_tier = sheet.sheet1.cell(start_row +1, start_col +2).value
    move_class = sheet.sheet1.cell(start_row +1, start_col +3).value
    move_effect = sheet.sheet1.cell(start_row +3, start_col).value
    
    #
    return move_name, move_type, move_tier, move_class, move_effect


def get_row_vals(sheet):
    values_list = sheet.sheet1.row_values(1)
    print(values_list)
    return values_list

def make_newtab(sheet, tab_name):
    sheet.add_worksheet(title=tab_name, rows="100", cols="20")
    return tab_name


def headers(cellrange, sheet):
    make_headers = sheet.sheet1.get(cellrange)
    return make_headers

