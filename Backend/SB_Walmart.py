from datetime import datetime, date
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import Optional
from config import config
import hashlib
import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
import linecache
import sys
import re

from func import save_log

SOFTWARE = "API EPC GENERATOR"
VERSION = '1.0.0'
VERSION_CODE = 1

# error handling
def PrintException():
    exc_type, exc_obj, tb = sys.exc_info()
    f = tb.tb_frame
    lineno = tb.tb_lineno
    filename = f.f_code.co_filename
    linecache.checkcache(filename)
    line = linecache.getline(filename, lineno, f.f_globals)
    print('EXCEPTION IN ({}, LINE {} "{}"): {}'.format(filename, lineno, line.strip(), exc_obj))

# required dictionaries        
# brand_dict = {'2': 'Tata Trent', '3': 'Style Union', '4': 'Crimsoune Club', '6': 'Hindustan Pencil', '7': 'Big Hello', '8': 'Blazo', '9': 'Navneet', '10': 'Welspun', '13': 'Alok', '17': 'Trident', '18': 'BHG'}
# brand_prefix_dict = {'2': 'TT', '3': 'SU', '4': 'CC', '6': 'HP', '7': 'BH', '8': 'BL', '9': 'NV', '10': 'WEL', '13': 'ALOK', '17': 'TRI', '18': 'BHG'}
brand_dict = {'Tata Trent': 'TT', 'Style Union': 'SU', 'Crimsoune Club': 'CC', 'Hindustan Pencil': 'HP', 'Big Hello': 'BH', 'Blazo': 'BL', 'Navneet': 'NV', 
              'Welspun': 'WEL', 'Alok': 'ALOK', 'Trident': 'TRI', 'BHG': 'BHG', 'Zecode': 'ZE', 'Ozarck': 'CP_OZ', 'Bramha': 'CP_BRAHMA', 'Avia': 'CP_AV', 
              'Metro': 'ME', 'Go Colors': 'GC', 'IHOME': 'IH','Creative Garments':'CG','Focus Prints':'FP','Snitch':'SN','Sheridan':'SH','Manaca':'MN','CP_LABEL':'CL', 'Rare Rabbit':'RR','Retailer Reliance Trends':'RL','Hartex':'HT','Zeel':'ZL','The Bear House':'BR','Tiny Girl':'TG','Technosport':'TS','Max Fashions':'MF','Aramya':'AR'}

orders_Dict = {'TT': 'tbltatatagidorder', 'SU': 'styleu_tagit_orders', 'CC': 'tbl_crimson_tagid_order', 'BL': 'tbl_blazo_tagid_order', 'ME': 'tbl_metro_tagid_order',
               'NV': 'tbl_navneet_tagid_order', 'WEL': 'welspun_tagid_orders', 'HP': 'tbl_hindustan_pencil_tagid_order', 'BHG': 'tbl_bhg_tagid_order', 
                'ALOK': 'tbl_alok_tagid_order', 'TRI': 'trident_tagid_orders', 'BH': 'tbl_bighello_tagid_order', 'CP_AV': 'tbl_continuity_printer_tagid_order', 
                'CP_BRAHMA': 'tbl_continuity_printer_tagid_order', 'CP_OZ': 'tbl_continuity_printer_tagid_order', 'ZE': 'tbl_zecode_tagid_order',
                'GC': 'tbl_go_green_tagid_order', 'IH': 'tbl_ihome_tagid_order','CG':'tbl_creative_garments_tagid_order', 'FP': 'tbl_focus_prints_tagid_order','SN':'tbl_snitch_tagid_order','SH':'tbl_sheridan_tagid_order','MN':'tbl_manaca_tagid_order','CL':'tbl_continuity_label_tagid_order','RR':'tbl_rare_rabbit_tagid_order','RL':'tbl_reliance_tagid_order','HT':'tbl_hartex_tagid_order','ZL':'tbl_zeel_tagid_order','BR':'tbl_bear_house_tagid_order','TG':'tbl_tiny_girl_tagid_order','TS':'tbl_technosport_tagid_order','MF':'tbl_maxfashions_tagid_order','AR':'tbl_aramya_tagid_order'}

orders_Details_Dict = {'CC': 'tbl_crimson_tagid_order_details', 'TT': 'tbltatatagidorderdetails', 'SU': 'styleu_ean_details_mas', 'ME': 'tbl_metro_tagid_order_details',
                'BH': 'tbl_bighello_tagid_order_details', 'WEL': 'welspun_tagid_orders_details', 'TRI': 'trident_tagid_orders_details', 'ALOK': 'tbl_alok_tagid_order_details', 
                'HP': 'tbl_hindustan_pencil_tagid_order_details', 'BL': 'tbl_blazo_tagid_order_details', 'NV': 'tbl_navneet_tagid_order_details', 
                'BHG': 'tbl_bhg_tagid_order_details', 'ZE': 'tbl_zecode_tagid_order_details', 'CP_AV': 'tbl_continuity_printer_tagid_order_details', 
                'CP_BRAHMA': 'tbl_continuity_printer_tagid_order_details', 'CP_OZ': 'tbl_continuity_printer_tagid_order_details',
                'GC': 'tbl_go_green_tagid_order_details', 'IH': 'tbl_ihome_tagid_order_details','CG':'tbl_creative_garments_tagid_order_details','FP':'tbl_focus_prints_tagid_order_details','SN':'tbl_snitch_tagid_order_details','SH':'tbl_sheridan_tagid_order_details','MN':'tbl_manaca_tagid_order_details','CL':'tbl_continuity_label_tagid_order_details','RR':'tbl_rare_rabbit_tagid_order_details','RL':'tbl_reliance_tagid_order_details','HT':'tbl_hartex_tagid_order_details','ZL':'tbl_zeel_tagid_order_details','BR':'tbl_bear_house_tagid_order_details','TG':'tbl_tiny_girl_tagid_order_details','TS':'tbl_technosport_tagid_order_details','MF':'tbl_maxfashions_tagid_order_details','AR':'tbl_aramya_tagid_order_details'}

brand_prefix_dict = {'2': 'TT', '3': 'SU', '4': 'CC', '5': 'SILA', '6': 'HP', '7': 'BH', '8': 'BL', '9': 'NV', '10': 'WEL', '13': 'ALOK', '14': 'CP_AV', 
                        '15': 'CP_BRAHMA', '16': 'CP_OZ', '17': 'TRI', '18': 'BHG', '19': 'ME', '20': 'ZE', '21':'GC', '22':'IH','23':'CG','25':'FP','24':'SN','27':'SH','28':'MN','26':'CL','29':'RR','30':'RL','31':'HT','32':'ZL','33':'BR','34':'TG','35':'TS','36':'MF','38':'AR'}

brand_folderNames = {'TT': 'TATA', 'SU': 'Style Union', 'CC': 'Crimson Club', 'BH': 'Big Hello', 'BL': 'BLAZO', 'ALOK': 'ALOK-INDUSTRIES', 'BHG': 'BHG', 
                     'HP': 'HINDUSTAN PENCIL', 'NV': 'NAVNEET', 'TRI': 'TRIDENT', 'WEL': 'WELSPUN', 'ZE': 'ZECODE', 'SILA': 'SILA', 'CP_AV': 'AVIA', 'CP_BRAHMA': 'BRAHMA', 
                     'CP_OZ': 'OZARCK', 'ME': 'METRO', 'GC': 'Go Colours', 'IH': 'IHome','CG':'Creative Garments','FP':'Focus Prints','SN':'Snitch','SH':'Sheridan','MN':'MANACA','CP_LABEL':'Continuity Label','RR': 'Rare Rabbit','RL':'Retailer Reliance Trends','HT':'Hartex','ZL':'Zeel','BR':'Bear House','TG':'Tiny Girl','TS':'Technosport','MF':'Max Fashions','AR':'Aramya'}

mths_dict = {'JAN': 'January', 'FEB': 'Febuary', 'MAR': 'March', 'APR': 'April', 'MAY': 'May', 'JUN': 'June', 'JUL': 'July', 'AUG': 'August', 'SEP': 'Sepember', 'OCT': 'October', 'NOV': 'November', 'DEC': 'December'}

# get orderID from pi
def get_order_id(pi_number):
    text = get_pi(pi_number)
    if text == "":
        return ""

    sb = []
    for i in range(len(text) - 1):
        if (text[i].isalpha() and text[i + 1].isdigit()) or (text[i].isdigit() and text[i + 1].isalpha()):
            sb.append(text[i])
            sb.append(" ")
        else:
            sb.append(text[i])

    sb.append(text[-1])
    allfields = ''.join(sb).split(' ')
    order_id = allfields[-1]
    if "_RP" in order_id:
        order_id = order_id.replace("_RP", "")
    return order_id

def get_pi(pi_number):
    pi = ""
    pattern = r'\b\d{1,2}[A-Z]{3}\d+\b'
    parts = pi_number.split('_')
    for part in parts:
        match = re.search(pattern, part)
        if match:
            pi = match.group()
    return pi

# sb-walmart
# distinct status with ean
def get_distinct_status_with_ean(brand, tbl_orders_details, pi_number, ean_no, purchorder):
    if brand == 'TRI':
        query = f"""SELECT DISTINCT status FROM {tbl_orders_details} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND stock_segment IN ({purchorder})"""
    elif brand =='WEL':
        query = f"""SELECT DISTINCT status FROM {tbl_orders_details} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND so_no IN ({purchorder})"""
    elif brand =='TT':
        query = f"""SELECT DISTINCT status FROM {tbl_orders_details} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND purchorder IN ({purchorder})"""
    else:
        query = f"""SELECT DISTINCT status FROM {tbl_orders_details} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no})"""
    # print(query)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
        cur.close()
        return rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


def update_order_status_sb_walmart(brand, pi_number, ean_number, machine, purch_order, fetched_data):
    tbl_orders = orders_Dict.get(brand)
    allocated_on = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # print('updating  data in order table',brand, pi_number, ean_number, machine, purch_order, fetched_data ,fg_code)
    if brand in ['TRI']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-Print', allocatedon='{allocated_on}' WHERE pi_number='{pi_number}' AND ean_number='{ean_number}' AND stock_segment='{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
    elif brand in ['WEL']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-Print', allocatedon='{allocated_on}' WHERE pi_number='{pi_number}' AND ean_number='{ean_number}' AND so_no='{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
    elif brand in ['HP', 'NV']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-Print', allocatedon='{allocated_on}' WHERE pi_number='{pi_number}' AND ean_number='{ean_number}' AND machine='{machine}' AND status != 'Printed'"""
    elif brand in ['TT']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-Print', allocatedon='{allocated_on}' WHERE pi_number='{pi_number}' AND ean_number='{ean_number}' AND purchorder='{purch_order}' AND machine='{machine}' AND status != 'Printed'"""    
    # print(sql_query_orders)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql_query_orders)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()
    
    # fetched_data = get_distinct_eanno(pi_number, machine)
    if len(fetched_data)==1:  
        if len(fetched_data[0])>7:
            if brand in ['TT', 'TRI', 'WEL']:
                sql_query = f"""UPDATE production_plan SET order_status='To-Print' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND ean_number='{ean_number}' AND purchorder = '{purch_order}' AND STATUS = 'ACTIVE'"""
            else:
                sql_query = f"""UPDATE production_plan SET order_status='To-Print' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND ean_number='{ean_number}' AND STATUS = 'ACTIVE'"""    
        else:
            sql_query = f"""UPDATE production_plan SET order_status='To-Print' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND STATUS = 'ACTIVE'"""
    else:
        if brand in ['TT', 'TRI', 'WEL']:
            sql_query = f"""UPDATE production_plan SET order_status='To-Print' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND ean_number='{ean_number}' AND purchorder = '{purch_order}' AND STATUS = 'ACTIVE'"""
        else:
            sql_query = f"""UPDATE production_plan SET order_status='To-Print' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND ean_number='{ean_number}' AND STATUS = 'ACTIVE'"""
    # print(sql_query)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql_query)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        # return updated_rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()
    print('Row updated successfully!!!')


def update_machine_sb_walmart(customer, pi_no, ean_no, machine, operator, purch_order, batch_no):
    allocated_on = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if customer == 'TRI':
        orderTable = orders_Dict.get(customer)
        orderDetailsTable = orders_Details_Dict.get(customer)
        sql1 = f"""UPDATE {orderTable} SET status='To-Print', machine='{machine}', operator='{operator}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND stock_segment='{purch_order}' AND status != 'Printed'"""
        # sql2 = f"""UPDATE {orderDetailsTable} SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND stock_segment='{purch_order}' AND status != 'Printed' ORDER BY epc_number LIMIT {batch_no}"""
        sql2 = f"""UPDATE {orderDetailsTable}
                SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}'  
                WHERE epc IN (
                SELECT epc
                FROM {orderDetailsTable}
                WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND stock_segment='{purch_order}' AND (status = 'To-be-Printed' or status='To-Print') ORDER BY epc LIMIT {batch_no});"""
    elif customer == 'WEL':
        orderTable = orders_Dict.get(customer)
        orderDetailsTable = orders_Details_Dict.get(customer)
        sql1 = f"""UPDATE {orderTable} SET status='To-Print', machine='{machine}', operator='{operator}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND so_no='{purch_order}' AND status != 'Printed'"""
        # sql2 = f"""UPDATE {orderDetailsTable} SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND stock_segment='{purch_order}' AND status != 'Printed' ORDER BY epc_number LIMIT {batch_no}"""
        sql2 = f"""UPDATE {orderDetailsTable}
                SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}'  
                WHERE epc IN (
                SELECT epc
                FROM {orderDetailsTable}
                WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND so_no='{purch_order}' AND (status = 'To-be-Printed' or status='To-Print') ORDER BY epc LIMIT {batch_no});"""
    elif customer == 'TT':
        orderTable = orders_Dict.get(customer)
        orderDetailsTable = orders_Details_Dict.get(customer)
        sql1 = f"""UPDATE {orderTable} SET status='To-Print', machine='{machine}', operator='{operator}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND purchorder='{purch_order}' AND status != 'Printed'"""
        # sql2 = f"""UPDATE {orderDetailsTable} SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND stock_segment='{purch_order}' AND status != 'Printed' ORDER BY epc_number LIMIT {batch_no}"""
        sql2 = f"""UPDATE {orderDetailsTable}
                SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}'  
                WHERE epc_number IN (
                SELECT epc_number
                FROM {orderDetailsTable}
                WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND purchorder='{purch_order}' AND (status = 'To-be-Printed' or status='To-Print') ORDER BY epc_number LIMIT {batch_no});"""
    else:
        orderTable = orders_Dict.get(customer)
        orderDetailsTable = orders_Details_Dict.get(customer)
        sql1 = f"""UPDATE {orderTable} SET status='To-Print', machine='{machine}', operator='{operator}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND status != 'Printed'"""
        # sql2 = f"""UPDATE {orderDetailsTable} SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}'  WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND status != 'Printed' ORDER BY epc_number LIMIT {batch_no}"""
        sql2 = f"""UPDATE {orderDetailsTable}
                SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}'  
                WHERE epc_number IN (
                SELECT epc_number
                FROM {orderDetailsTable}
                WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND (status = 'To-be-Printed' or status='To-Print') ORDER BY epc_number LIMIT {batch_no});"""
        
    print(sql1)
    print(sql2)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql1)
        updated_rows = cur.rowcount
        conn.commit()
        cur.execute(sql2)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        return updated_rows
    
    except (Exception, psycopg2.DatabaseError) as error:
        LOG_DETAILS = f'Error update_machine {pi_no} and Machine {machine} - {error}'
        save_log(f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close() 

def update_orders_tbl_sb_walmart(brand, tbl_orders, updated_on, pi_number, ean_no, machine, purchorder, fg_code=None):
    if isinstance(fg_code, list):
        fg_code = fg_code[0] if len(fg_code) > 0 else None
    if fg_code == "" or fg_code == "None":
        fg_code = None

    fg_clause = f", production_fg_code='{fg_code}'" if fg_code else ""

    updated_rows = 0
    if brand in ['WEL']:
        query_orders = f"""UPDATE {tbl_orders} SET status='Printed', updatedon='{updated_on}'{fg_clause} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND so_no IN ({purchorder}) AND status='To-Print' AND machine='{machine}' AND operator IS NOT NULL"""
    elif brand in ['TRI']:
        query_orders = f"""UPDATE {tbl_orders} SET status='Printed', updatedon='{updated_on}'{fg_clause} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND stock_segment IN ({purchorder}) AND status='To-Print' AND machine='{machine}' AND operator IS NOT NULL"""
    elif brand in ['TT']:
        query_orders = f"""UPDATE {tbl_orders} SET status='Printed', updatedon='{updated_on}'{fg_clause} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND purchorder IN ({purchorder}) AND status='To-Print' AND machine='{machine}' AND operator IS NOT NULL"""
    elif brand in ['HP', 'NV']:
        query_orders = f"""UPDATE {tbl_orders} SET status='Printed', updated_at='{updated_on}'{fg_clause} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND status='To-Print' AND machine='{machine}' AND operator IS NOT NULL"""
               
    # print(query_orders)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query_orders)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        return updated_rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

def update_details_tbl_sb_walmart(brand, tbl_orders_details, updated_on, pi_number, ean_no, machine, purchorder):
    if brand in ['WEL']:
        query_details = f"""UPDATE {tbl_orders_details} SET status='Printed', updatedon='{updated_on}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND so_no IN ({purchorder}) AND status='To-Print' AND machine='{machine}' AND operator IS NOT NULL"""
    elif brand in ['TRI']:
        query_details = f"""UPDATE {tbl_orders_details} SET status='Printed', updatedon='{updated_on}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND stock_segment IN ({purchorder}) AND status='To-Print' AND machine='{machine}' AND operator IS NOT NULL"""
    elif brand in ['TT']:
        query_details = f"""UPDATE {tbl_orders_details} SET status='Printed', updatedon='{updated_on}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND purchorder IN ({purchorder}) AND status='To-Print' AND machine='{machine}' AND operator IS NOT NULL"""
    elif brand in ['HP', 'NV']:
        query_details = f"""UPDATE {tbl_orders_details} SET status='Printed', updated_at='{updated_on}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND status='To-Print' AND machine='{machine}' AND operator IS NOT NULL"""
            
    # print(query_details)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query_details)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        return updated_rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

def revert_orders_status_sb_walmart(brand, tbl_orders, pi_number, ean_no, machine, purchorder):
    if brand in ['WEL']:
        query = f"""UPDATE {tbl_orders} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND so_no IN ({purchorder}) AND status='To-Print' AND machine='{machine}' AND operator IS NOT NULL"""
    elif brand in ['TRI']:
        query = f"""UPDATE {tbl_orders} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND stock_segment IN ({purchorder}) AND status='To-Print' AND machine='{machine}' AND operator IS NOT NULL"""
    elif brand in ['TT']:
        query = f"""UPDATE {tbl_orders} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND purchorder IN ({purchorder}) AND status='To-Print' AND machine='{machine}' AND operator IS NOT NULL"""
    elif brand in ['HP', 'NV']:
        query = f"""UPDATE {tbl_orders} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND status='To-Print' AND machine='{machine}' AND operator IS NOT NULL"""
            
    # print(query)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        return updated_rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

# function to check if production qty matches order qty for SB Walmart
def getQtyCheck_SB_Walmart(brand, machine, pi_number, ean_number, purch_order):
    tbl_details = orders_Details_Dict.get(brand)
    ean_no = str(ean_number).replace('[','').replace(']','')
    purchorder = str(purch_order).replace('[','').replace(']','')
    
    if brand == 'WEL':
        query1 = f"SELECT COUNT(*) FROM {tbl_details} WHERE pi_number = '{pi_number}' AND machine='{machine}' AND ean_number IN ({ean_no}) AND so_no IN ({purchorder}) AND operator IS NOT NULL AND status='To-Print'"
    elif brand == 'TRI':
        query1 = f"SELECT COUNT(*) FROM {tbl_details} WHERE pi_number = '{pi_number}' AND machine='{machine}' AND ean_number IN ({ean_no}) AND stock_segment IN ({purchorder}) AND operator IS NOT NULL AND status='To-Print'"
    elif brand == 'TT':
        query1 = f"SELECT COUNT(*) FROM {tbl_details} WHERE pi_number = '{pi_number}' AND machine='{machine}' AND ean_number IN ({ean_no}) AND purchorder IN ({purchorder}) AND operator IS NOT NULL AND status='To-Print'"
    else:
        query1 = f"SELECT COUNT(*) FROM {tbl_details} WHERE pi_number = '{pi_number}' AND machine='{machine}' AND ean_number IN ({ean_no}) AND operator IS NOT NULL AND status='To-Print'"
    
    if brand == 'WEL':
        query2 = f"""SELECT COUNT(*) FROM {tbl_details} WHERE pi_number='{pi_number}' AND machine='{machine}' AND production_done='Done' AND ean_number IN ({ean_no}) AND so_no IN ({purchorder}) AND operator IS NOT NULL AND status='To-Print'"""
    elif brand == 'TRI':
        query2 = f"""SELECT COUNT(*) FROM {tbl_details} WHERE pi_number='{pi_number}' AND machine='{machine}' AND production_done='Done' AND ean_number IN ({ean_no}) AND stock_segment IN ({purchorder}) AND operator IS NOT NULL AND status='To-Print'"""
    elif brand == 'TT':
        query2 = f"""SELECT COUNT(*) FROM {tbl_details} WHERE pi_number='{pi_number}' AND machine='{machine}' AND production_done='Done' AND ean_number IN ({ean_no}) AND purchorder IN ({purchorder}) AND operator IS NOT NULL AND status='To-Print'"""
    else:
        query2 = f"""SELECT COUNT(*) FROM {tbl_details} WHERE pi_number='{pi_number}' AND machine='{machine}' AND production_done='Done' AND ean_number IN ({ean_no}) AND operator IS NOT NULL AND status='To-Print'"""
    
    # print(query1)
    # print(query2)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query1)
        result1 = cur.fetchone()
        cur.execute(query2)
        result2 = cur.fetchone()
        cur.close()
        if result1 is not None:
            result1 = result1[0]
        if result2 is not None:
            result2 = result2[0]
        # print('order_qty: ', result1, 'prod_qty: ', result2, 'diff: ', result1-result2)
        res = {'order_qty': result1, 'prod_qty': result2, 'diff': result1-result2}
        return res

    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()