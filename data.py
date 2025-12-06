def get_row_vals(sheet):
    values_list = sheet.sheet1.row_values(1)
    print(values_list)
    return values_list