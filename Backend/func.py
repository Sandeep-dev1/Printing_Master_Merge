from datetime import datetime, date
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import Optional
from config import config
from config_tagid import config_tagid
import hashlib
import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
import linecache
import sys
import re

orders_Dict = {'TT': 'tbltatatagidorder', 'SU': 'styleu_tagit_orders', 'CC': 'tbl_crimson_tagid_order', 'BL': 'tbl_blazo_tagid_order', 'ME': 'tbl_metro_tagid_order',
               'NV': 'tbl_navneet_tagid_order', 'WEL': 'welspun_tagid_orders', 'HP': 'tbl_hindustan_pencil_tagid_order', 'BHG': 'tbl_bhg_tagid_order', 
                'ALOK': 'tbl_alok_tagid_order', 'TRI': 'trident_tagid_orders', 'BH': 'tbl_bighello_tagid_order', 'CP_AV': 'tbl_continuity_printer_tagid_order', 
                'CP_BRAHMA': 'tbl_continuity_printer_tagid_order', 'CP_OZ': 'tbl_continuity_printer_tagid_order', 'ZE': 'tbl_zecode_tagid_order',
                'GC': 'tbl_go_green_tagid_order', 'IH': 'tbl_ihome_tagid_order','CG':'tbl_creative_garments_tagid_order','FP': 'tbl_focus_prints_tagid_order','SN':'tbl_snitch_tagid_order','SH':'tbl_sheridan_tagid_order','MN':'tbl_manaca_tagid_order','CL':'tbl_continuity_label_tagid_order','RR':'tbl_rare_rabbit_tagid_order','RL':'tbl_reliance_tagid_order','HT':'tbl_hartex_tagid_order','ZL':'tbl_zeel_tagid_order','BR':'tbl_bear_house_tagid_order','TG':'tbl_tiny_girl_tagid_order','TS':'tbl_technosport_tagid_order','MF':'tbl_maxfashions_tagid_order','AR':'tbl_aramya_tagid_order'}
                
orders_Details_Dict = {'CC': 'tbl_crimson_tagid_order_details', 'TT': 'tbltatatagidorderdetails', 'SU': 'styleu_ean_details_mas', 'ME': 'tbl_metro_tagid_order_details',
                'BH': 'tbl_bighello_tagid_order_details', 'WEL': 'welspun_tagid_orders_details', 'TRI': 'trident_tagid_orders_details', 'ALOK': 'tbl_alok_tagid_order_details', 
                'HP': 'tbl_hindustan_pencil_tagid_order_details', 'BL': 'tbl_blazo_tagid_order_details', 'NV': 'tbl_navneet_tagid_order_details', 
                'BHG': 'tbl_bhg_tagid_order_details', 'ZE': 'tbl_zecode_tagid_order_details', 'CP_AV': 'tbl_continuity_printer_tagid_order_details', 
                'CP_BRAHMA': 'tbl_continuity_printer_tagid_order_details', 'CP_OZ': 'tbl_continuity_printer_tagid_order_details',
                'GC': 'tbl_go_green_tagid_order_details', 'IH': 'tbl_ihome_tagid_order_details','CG':'tbl_creative_garments_tagid_order_details','FP':'tbl_focus_prints_tagid_order_details','SN':'tbl_snitch_tagid_order_details','SH':'tbl_sheridan_tagid_order_details','MN':'tbl_manaca_tagid_order_details','CL':'tbl_continuity_label_tagid_order_details','RR':'tbl_rare_rabbit_tagid_order_details','RL':'tbl_reliance_tagid_order_details','HT':'tbl_hartex_tagid_order_details','ZL':'tbl_zeel_tagid_order_details','BR':'tbl_bear_house_tagid_order_details','TG':'tbl_tiny_girl_tagid_order_details','TS':'tbl_technosport_tagid_order_details','MF':'tbl_maxfashions_tagid_order_details','AR':'tbl_aramya_tagid_order_details'}
# error handling
def PrintException():
    exc_type, exc_obj, tb = sys.exc_info()
    f = tb.tb_frame
    lineno = tb.tb_lineno
    filename = f.f_code.co_filename
    linecache.checkcache(filename)
    line = linecache.getline(filename, lineno, f.f_globals)
    print('EXCEPTION IN ({}, LINE {} "{}"): {}'.format(filename, lineno, line.strip(), exc_obj))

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


SOFTWARE = "PRINTING API"
VERSION = "1.2.12"

def log_portal_sync_exception(error_query, software_exception):
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        sql = """INSERT INTO public.portal_sync_exception(
            software_name, software_version, error_query, software_exception)
            VALUES (%s, %s, %s, %s)"""
        cur.execute(sql, (SOFTWARE, VERSION, error_query, str(software_exception)))
        conn.commit()
        cur.close()
    except Exception as e:
        PrintException()
        print("Failed to insert portal sync exception:", e)
    finally:
        if conn is not None:
            conn.close()

# update login status at software users table
def update_login_status(username):
    today = datetime.today()
    log_in_time = today.strftime("%Y-%m-%d %H:%M:%S")
    sql = f"""UPDATE software_users SET current_status='LOG IN', log_in_time='{log_in_time}' WHERE username='{username}' AND user_status = 'ACTIVE'"""
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


# def get_portal_data(orderID):
#     conn = None
#     try:
#         params = config_tagid()
#         conn = psycopg2.connect(**params)
#         cur = conn.cursor()
#         sql = f"""SELECT printer_code, printer_date FROM orders WHERE id='{orderID}'"""
#         cur.execute(sql)
#         # print("The number details =: ", cur.rowcount)
#         row = cur.fetchone()
#         if row is not None:
#             res = {'printer_code': row[0], 'printer_date': row[1]}
#         cur.close()
#         return res
#     except (Exception, psycopg2.DatabaseError) as error:
#         PrintException()
#         print(error)
#     finally:
#         if conn is not None:
#             conn.close()


def update_portal_printing(pi_number):
    printingDate = datetime.now().strftime("%Y-%m-%d")
    formatted_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')  
    if '_SAMPLE' in pi_number or '_EXT' in pi_number:
        return
    
    orderID = get_order_id(pi_number) 
    sql = f"""UPDATE orders SET status_id='7',updated_at='{formatted_datetime}' WHERE id='{orderID}' AND status_id='6'"""
    conn = None
    print('for status_id 7',sql)

    updated_rows = 0
    try:
                params = config_tagid()
                conn = psycopg2.connect(**params)
                cur = conn.cursor()
                cur.execute(sql)
                updated_rows = cur.rowcount
                conn.commit()
                cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
                PrintException()
                print(error)
                log_portal_sync_exception(sql, error)
    finally:
                if conn is not None:
                    conn.close()
                
def allocate_portal_printing(pi_number, printingCode):
    printingDate = datetime.now().strftime("%Y-%m-%d")  
    formatted_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    if '_SAMPLE' in pi_number or '_EXT' in pi_number:
        return
    orderID = get_order_id(pi_number)

    sql = f"""UPDATE orders SET printer_code='{printingCode}', printer_date='{printingDate}', status_id='6',updated_at='{formatted_datetime}' WHERE id='{orderID}' AND (status_id='16' or status_id='5') AND printer_code ISNULL AND printer_date ISNULL"""
    conn = None
    print('for status_id 6',sql)
    updated_rows = 0
    try:
        params = config_tagid()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
        log_portal_sync_exception(sql, error)
    finally:
         if conn is not None:
            conn.close()

def update_local_start(pi_number, factory_location=None):
    current_date = datetime.now().strftime("%Y-%m-%d")     
    # orderID = get_order_id(pi_number)       
    loc_cond = ""
    if factory_location:
        if factory_location == 'Head Office':
            loc_cond = " AND (factory_location = 'Head Office' OR factory_location IS NULL)"
        else:
            loc_cond = f" AND factory_location = '{factory_location}'"
    sql = f"""UPDATE order_date_tracker SET printing_start_date='{current_date}', qc_start_date='{current_date}' WHERE pi_number='{pi_number}' AND printing_start_date ISNULL{loc_cond}"""
    # print(sql)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


def update_local_completed(pi_number, factory_location=None):
    current_date = datetime.now().strftime("%Y-%m-%d")   
    # orderID = get_order_id(pi_number)        
    loc_cond = ""
    if factory_location:
        if factory_location == 'Head Office':
            loc_cond = " AND (factory_location = 'Head Office' OR factory_location IS NULL)"
        else:
            loc_cond = f" AND factory_location = '{factory_location}'"
    sql = f"""UPDATE order_date_tracker SET printing_done_date='{current_date}', qc_done_date='{current_date}' WHERE pi_number='{pi_number}'{loc_cond}""" 
    # print(sql)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


# def save_log(software, logType, logData):
#     current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")   
    
#     sql = f"""INSERT INTO public.logs(software, type, details, event_time) VALUES ('{software}', '{logType}', '{logData}', '{current_date}')"""
#     conn = None
#     try:
#         params = config()
#         conn = psycopg2.connect(**params)
#         cur = conn.cursor()
#         cur.execute(sql)
#         conn.commit()
#         cur.close()
#     except (Exception, psycopg2.DatabaseError) as error:
#         print(error)
#     finally:
#         if conn is not None:
#             conn.close()

def save_log(software, logType, logData, order_id=None):
    current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")   
    
    sql = """
        INSERT INTO public.logs (software, type, details, event_time, order_id)
        VALUES (%s, %s, %s, %s, %s)
    """
    
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql, (software, logType, logData, current_date, order_id))
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        print("Database error:", error)
    finally:
        if conn is not None:
            conn.close()

def logOut_func(username):
    today = datetime.today()
    log_out_time = today.strftime("%Y-%m-%d %H:%M:%S")
    sql = f"""UPDATE software_users SET current_status='LOG OUT', log_out_time='{log_out_time}' WHERE username = '{username}'"""
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        return updated_rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
    finally:
        if conn is not None:
            conn.close()

def check_order_confirmed(brand, pi_number):
    order_tbl = orders_Dict.get(brand)
    sql = f"""SELECT COUNT(*) FROM {order_tbl} WHERE pi_number = '{pi_number}' and pi_confirmed = 'YES' and artwork_confirmed = 'YES'"""
    # print(sql)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        row = cur.fetchone()
        cur.close()
        return row[0]
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

def check_isdeleted(pi_number):
    orderID = get_order_id(pi_number) 
    sql = f"""SELECT count(*) FROM orders WHERE id={orderID} AND (status_id=11 OR delete_requested IS NOT NULL OR deleted_by IS NOT NULL OR deleted_at IS NOT NULL)"""
    # print('PORTAL',sql)
    conn = None
    try:
        params = config_tagid()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        row = cur.fetchone()
        cur.close()
        return row[0]
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

def check_isdeleted_inorderdate(pi_number, factory_location=None):
    orderID = get_order_id(pi_number) 
    loc_cond = ""
    if factory_location:
        if factory_location == 'Head Office':
            loc_cond = " AND (factory_location = 'Head Office' OR factory_location IS NULL)"
        else:
            loc_cond = f" AND factory_location = '{factory_location}'"
    sql = f"""SELECT COUNT(*) FROM public.order_date_tracker WHERE order_id='{orderID}' AND (status_id='11' OR deleted_at IS NOT NULL){loc_cond}"""
    # print('LOCAL',sql)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        row = cur.fetchone()
        cur.close()
        return row[0]
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

def check_isHold(pi_number):
    orderID = get_order_id(pi_number) 
    sql = f"""SELECT COUNT(*) FROM orders WHERE id={orderID} AND status_id='15'"""
    print(sql)
    conn = None
    try:
        params = config_tagid()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        row = cur.fetchone()
        cur.close()
        return row[0]
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

def check_isHold_order_date_tracker(pi_number, factory_location=None):
    orderID = get_order_id(pi_number) 
    loc_cond = ""
    if factory_location:
        if factory_location == 'Head Office':
            loc_cond = " AND (factory_location = 'Head Office' OR factory_location IS NULL)"
        else:
            loc_cond = f" AND factory_location = '{factory_location}'"
    sql = f"""SELECT COUNT(*) FROM order_date_tracker WHERE order_id='{orderID}' AND status_id='15'{loc_cond}"""
    print(sql)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        row = cur.fetchone()
        cur.close()
        return row[0]
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


def Get_fg_code(pi_number, factory_location=None):
    orderID = get_order_id(pi_number) 
    loc_cond = ""
    if factory_location:
        if factory_location == 'Head Office':
            loc_cond = " AND (o.factory_location = 'Head Office' OR o.factory_location IS NULL)"
        else:
            loc_cond = f" AND o.factory_location = '{factory_location}'"
    sql = f"""SELECT DISTINCT f.fg_code FROM public.order_date_tracker o JOIN fg_codes f ON o.company_id = f.company_id AND o.order_product_type = f.order_product_type WHERE o.order_id = '{orderID}'{loc_cond}"""
    # print(sql)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        row = cur.fetchone()
        cur.close()
        return row[0]
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

def allocated_count(machine, factory_location=None): 
    loc_cond = ""
    if factory_location:
        if factory_location == 'Head Office':
            loc_cond = " AND (factory_location = 'Head Office' OR factory_location IS NULL)"
        else:
            loc_cond = f" AND factory_location = '{factory_location}'"
    sql = f"""SELECT COUNT(*) FROM production_plan WHERE order_status='To-Print' AND status='ACTIVE' AND planned_machine='{machine}' AND  pi_number NOT LIKE '%_RP%' AND pi_number NOT LIKE '%_SAMPLE%' AND pi_number NOT LIKE '%_EXT%'{loc_cond}"""
    print(sql)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        row = cur.fetchone()
        cur.close()
        return row[0]
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

def get_local_order_qty(brand, pi_number,machine, ean_number_list):
    tbl_orders = orders_Dict.get(brand)
    ean_number = ",".join(f"'{x}'" for x in ean_number_list)
    if brand in ['SU', 'WEL', 'TRI', 'TT']:
        if machine not in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:
            # query = f"SELECT COALESCE(SUM(CAST(quantity AS integer)), 0) FROM {tbl_orders} WHERE pi_number = '{pi_number}' AND status = 'To-be-Printed' AND ean_number IN ({ean_number})"
            query = f"SELECT COALESCE(SUM(CAST(quantity AS integer)), 0) FROM {tbl_orders} WHERE pi_number = '{pi_number}' AND ean_number IN ({ean_number})"
        else:
            query = f"SELECT COALESCE(SUM(CAST(quantity AS integer)), 0) FROM {tbl_orders} WHERE pi_number = '{pi_number}' AND status = 'To-be-Printed'"
    else:
        if machine not in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:
            # query = f"SELECT COALESCE(SUM(CAST(po_tot_qty AS integer)), 0) FROM {tbl_orders} WHERE pi_number = '{pi_number}' AND status = 'To-be-Printed' AND ean_number IN ({ean_number})"
            query = f"SELECT COALESCE(SUM(CAST(po_tot_qty AS integer)), 0) FROM {tbl_orders} WHERE pi_number = '{pi_number}' AND ean_number IN ({ean_number})"
        else:
            query = f"SELECT COALESCE(SUM(CAST(po_tot_qty AS integer)), 0) FROM {tbl_orders} WHERE pi_number = '{pi_number}' AND status = 'To-be-Printed'"
    # print(query)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        curr = conn.cursor()
        curr.execute(query)
        rows = curr.fetchone()
        curr.close()
        if rows:
            return rows[0]
        else:
            return rows
    except (Exception, psycopg2.DatabaseError) as error:
        print(error)
    finally:
        if conn is not None:
            conn.close()


def get_local_details_qty(brand, pi_number,machine,ean_number_list):
    tbl_details = orders_Details_Dict.get(brand)
    ean_number= ",".join(f"'{x}'" for x in ean_number_list)
    if machine not in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:
        # query = f"SELECT COUNT(*) FROM {tbl_details} WHERE pi_number = '{pi_number}' AND status = 'To-Print' AND ean_number IN ({ean_number})"
        query = f"SELECT COUNT(*) FROM {tbl_details} WHERE pi_number = '{pi_number}' AND ean_number IN ({ean_number})"
    else:
        query = f"SELECT COUNT(*) FROM {tbl_details} WHERE pi_number = '{pi_number}' AND status = 'To-Print'"
    # print(query)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        curr = conn.cursor()
        curr.execute(query)
        rows = curr.fetchone()
        curr.close()
        if rows:
            return rows[0]
        else:
            return rows
    except (Exception, psycopg2.DatabaseError) as error:
        print(error)
    finally:
        if conn is not None:
            conn.close()

