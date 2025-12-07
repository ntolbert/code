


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

